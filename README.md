# blood-mongo

MongoDB for the [Blood](https://github.com/anomalyco/blood) programming language.

| Package | What it is | Status |
|---|---|---|
| `mongo.bson` (`bson/`) | BSON codec, typed mapping, Extended JSON, ObjectId, UUID, Decimal128 | usable |
| `mongo` (`mongo/`) | the MongoDB driver | **early**: CRUD, aggregation, `SCRAM-SHA-256`, TLS 1.3 (unaudited), `mongodb+srv://`, pooling, retries and transactions |

Blood is pre-alpha and so is this library: APIs may change before 1.0. Developed with Blood 0.0.25.

## Install

The driver, which brings `mongo.bson`, `tls` and `tls.io` with it. Add this to your
`package.blood`, then run `blood pkg lock`:

```blood
deps: [
    Dep { name: "mongo", source: .Git { url: "https://github.com/gurcuff91/blood-mongo.git", tag: "v0.9.0", path: "mongo" }, caps: [.Net, .Clock, .Random, .Fs] }
]
grants: [
    Grant { via: ["mongo", "mongo.bson"], caps: [.Clock, .Random] }
    Grant { via: ["mongo", "tls"], caps: [.Fs] }
    Grant { via: ["mongo", "tls.io"], caps: [.Fs, .Net] }
]
```

`Fs` is used to read the system's root certificates for TLS, the `tlsCAFile` of a connection string and
`/etc/resolv.conf` for `mongodb+srv://`.

Only the codec:

```sh
blood pkg add github:gurcuff91/blood-mongo@v0.9.0 --path bson --name mongo.bson --caps Clock,Random
```

In `mongo.bson`, `Clock` and `Random` are only used by `ObjectIds.Live`, the ObjectId generator.

## Example

<!-- example -->
```blood
namespace app

@derive(mongo.bson.Bson)
@mongo.bson.Bson(rename_all: "camelCase")
pub struct User {
    @mongo.bson.Bson(rename: "_id")
    id: mongo.bson.ObjectId,
    first_name: str,
    login_count: i32 = 0,
    @mongo.bson.Bson(omit_empty)
    tags: Vec<str>,
}

pub fn main() needs { std.sys.Stdio }
    fails { std.sys.IoError, std.os.Errno, mongo.bson.BsonError, mongo.bson.ConvertError }
{
    provide { std.sys.Host, mongo.bson.ObjectIds.Live } {
        let user = User { id: mongo.bson.ObjectIds.next(), first_name: "Ada", tags: ["admin"] }

        // struct -> document -> bytes, and back
        let value = mongo.bson.Bson.to_bson(user)?
        if value is .Document(doc) {
            let bytes = doc.to_bytes()?
            let read = mongo.bson.Document.from_bytes(bytes)?
            std.sys.Stdio.write_out("${read.to_relaxed_json()}\n")?

            let back: User = mongo.bson.Bson.from_bson(mongo.bson.Value.Document(read))?
            std.sys.Stdio.write_out("${back.first_name}\n")?
        }
    }
}
```

Documents can also be built by hand or read from Extended JSON:

```blood
let filter = mongo.bson.Document.new().with("age", mongo.bson.Value.Int32(36))
let query = mongo.bson.Document.from_json("{\"age\":{\"$$gt\":21}}")?   // `$$` is a literal `$`
```

## Driver

The driver has CRUD, aggregation, cursors, `SCRAM-SHA-256` authentication, TLS and `command` for
anything else:

```blood
provide { std.sys.Host } {
    let c = mongo.Connection.open(mongo.Options { host: "127.0.0.1" })?
    defer c.close()
    let reply = c.command("admin", mongo.bson.Document.new().with("ping", mongo.bson.Value.Int32(1)))?
}
```

To try it against a local server:

To sign in, pass a credential. `source` is the database where the user was created:

```blood
let credential = mongo.Credential { username: "app", password: secret, source: "admin" }
let c = mongo.Connection.open(mongo.Options { credential: .Some(credential) })?
```

Only `SCRAM-SHA-256` is supported (MongoDB 4.0 or later). Passwords are used as UTF-8 without
SASLprep, because `std` does not have it.

### Connection strings and pooling

`Client` takes a `mongodb://` or `mongodb+srv://` string and reuses connections:

```blood
let client = mongo.Client.connect(uri, mongo.ClientOptions {})?
defer client.close()
let users = mongo.Collection.of("shop", "users")
let found: Result<u64, mongo.Error> = client.with({ mut c => try c.count_documents(users, mongo.bson.Document.new()) })?
```

`+srv` turns TLS on. Supported options: `authSource`, `appName`, `replicaSet`, `tls`/`ssl`,
`tlsCAFile`, `connectTimeoutMS`, `socketTimeoutMS`, `maxPoolSize`, `waitQueueTimeoutMS`, `serverSelectionTimeoutMS`,
`retryWrites`, `retryReads` and `directConnection`. An option
this driver does not implement is **refused**, not ignored.

The client looks for the primary when it opens a connection, and replaces a broken one. It does not
monitor the cluster or read from secondaries by itself.

### Sharing a client between tasks

One `Client` serves many tasks. Each `with` takes a connection, opening one if fewer than
`maxPoolSize` (10 by default, at most 10000) exist, and waits for one when all are in use. Waiting tasks are served in the order they asked. After
`waitQueueTimeoutMS` (10000 by default, `0` waits without limit) it fails with
`ClientError.PoolExhausted`. Provide `std.tasks.PoolTasks` to run the tasks:

```blood
provide { std.sys.Host, std.tasks.PoolTasks } {
    let client = mongo.Client.connect(uri, mongo.ClientOptions {})?
    scope {
        let running: Vec<std.tasks.Task<u64, std.tasks.NoError>> = []
        for _ in 0..100u64 { running.push(fork { count_users(client) }) }
        for t in move running { let _ = t.join_ok() }
    }
    client.close()
}
```

Here `count_users` is your function calling `client.with`. Finish any cursor inside `with`, and do
not call `with` again from inside it: with a small pool, every task could end up waiting for another.

Blood runs each waiting task on its own thread, a few hundred at most (about 254 on a 12-core Mac).
Tasks forked beyond that do not start until a thread is free, and `waitQueueTimeoutMS` only counts
from the moment a task asks for a connection. To handle many requests, bound them with
`scope(max_concurrency = N)`.

### Sessions and retries

The operations are also on `Client`. Called there, each takes a connection by itself, carries a
server session and, if it fails for a passing reason such as a change of primary, is tried once more:

```blood
let orders = mongo.Collection.of("shop", "orders")
let id = client.insert_one(orders, mongo.bson.Document.from_json("{\"total\":3}")?)?
let found = client.find_one(orders, mongo.bson.Document.new().with("_id", id))?

let cursor = client.find(orders, mongo.bson.Document.new())?
defer cursor.close(client)
let all = cursor.all(client)?
```

A failure of the operation is `ClientError.Failed { error }`.

| | Tried again |
|---|---|
| `insert_one`, `insert_many`, `update_one`, `replace_one`, `delete_one`, `find_one_and_*` | once, and the server applies it only once |
| `find`, `find_one`, `count_documents`, `estimated_document_count`, `distinct`, `aggregate` | once |
| `update_many`, `delete_many`, `aggregate` with `$$out` or `$$merge`, fetching more from a cursor | never |

During an election there is no primary for a few seconds: the client looks for one for up to
`serverSelectionTimeoutMS` (30000 by default). `retryWrites=false` and `retryReads=false` turn
retries off. Writes are only retried against a replica set or a sharded cluster.

A cursor keeps a connection of the pool until it is closed. Operations run through `with` or on a
`Connection` carry no session and are never retried.

### Transactions

`with_transaction` runs a function on a connection that is inside a transaction. If it returns
`Ok`, everything it did is committed; if it returns `Err`, nothing is, and you get your error back.
The error type is yours:

```blood
enum Refused {
    NoFunds,
    Driver { error: mongo.Error },
}

priv fn take(mut tx: mongo.Connection, accounts: mongo.Collection) -> Result<(), Refused>
    needs { std.sys.Net, std.sys.Poll, std.sys.Clock }
{
    let filter = mongo.bson.Document.new().with("_id", mongo.bson.Value.Int32(1))
        .with("balance", mongo.bson.Value.Document(mongo.bson.Document.new().with("$$gte", mongo.bson.Value.Int32(50))))
    let change = mongo.bson.Document.new()
        .with("$$inc", mongo.bson.Value.Document(mongo.bson.Document.new().with("balance", mongo.bson.Value.Int32(-50))))
    let taken: Result<mongo.WriteResult, mongo.Error> = try tx.update_one(accounts, filter, change)
    match taken {
        .Ok(r) => if r.matched == 0u64 { Result.Err(Refused.NoFunds) } else { Result.Ok(()) },
        .Err(e) => Result.Err(Refused.Driver { error: e.clone() }),
    }
}

priv fn pay(client: mongo.Client) -> Result<(), Refused>
    needs { std.sys.Net, std.sys.Dns, std.sys.Poll, std.sys.Clock, std.sys.Random, std.sys.TlsRoots }
    fails { mongo.ClientError }
{
    let accounts = mongo.Collection.of("shop", "accounts")
    client.with_transaction({ mut tx => take(mut tx, accounts) })?
}
```

- **The function may run more than once**, when the failure is one that passes: a conflict with
  another transaction, a change of primary, a lost connection. Do nothing in it that cannot be
  repeated outside the database, such as sending a message.
- **Use `tx` inside it.** An operation called on `client` there is not part of the transaction, and
  the compiler cannot tell. Close cursors before returning.
- If an operation fails, the server will not commit. Return `Err`; if you return `Ok` anyway, the
  call fails with `ClientError.Failed` and that first error.
- **`ClientError.CommitUnknown` means the changes may or may not be there.** The commit is sent
  again while that can settle it. Check the data before running the transaction again.
- No attempt starts after `timeout_ms` (120 s). `TransactionOptions` also sets `read_concern`,
  `write_concern` and `max_commit_time_ms`.

Transactions need a replica set or a sharded cluster and MongoDB 4.0 or later. Create collections
before writing to them in a transaction. Sharded clusters are untested.

### TLS

Without `tls`, everything travels in the clear. With it, the server's certificate is always
verified:

```blood
let options = mongo.Options { host: "db.example.com", tls: .Some(mongo.TlsOptions {}), credential: .Some(credential) }
```

`TlsOptions.ca_pem` trusts a private CA instead of the system's roots, and `server_name` sets the
name the certificate must carry when it differs from `host`. Only TLS 1.3 is spoken, and there are
no client certificates.

> **Blood's TLS is early pre-alpha and unaudited. Do not rely on it to protect real data.**

| On a `Connection` | |
|---|---|
| Write | `insert_one`, `insert_many`, `update_one`, `update_many`, `replace_one`, `delete_one`, `delete_many` |
| Read | `find`, `find_one`, `count_documents`, `estimated_document_count`, `distinct`, `aggregate` |
| Change and return | `find_one_and_update`, `find_one_and_replace`, `find_one_and_delete` |

`find` and `aggregate` return a `Cursor` (`next`, `all`, `close`). `mongo.to_document` and
`mongo.from_document` turn your `@derive(mongo.bson.Bson)` types into documents and back. Inserting
needs `provide { mongo.bson.ObjectIds.Live }`, which creates the missing `_id` values.

```blood
let users = mongo.Collection.of("shop", "users")
let pipeline: Vec<mongo.bson.Document> = [
    mongo.bson.Document.from_json("{\"$$group\":{\"_id\":\"$$city\",\"n\":{\"$$sum\":1}}}")?,
]
let cursor = c.aggregate(users, pipeline, mongo.AggregateOptions {})?
defer cursor.close(mut c)
let totals = cursor.all(mut c)?
```

The `find_one_and_*` operations change one document and return it in a single step, so two tasks
cannot take the same one. `find_one_and_update` returns the document as it was unless you ask for
`.After`:

```blood
let job = c.find_one_and_update(jobs, waiting, take, mongo.FindOneAndUpdateOptions {
    sort: .Some(oldest_first),
    return_document: .After,
})?
```

### Options

Every operation takes its options as a last argument that can be left out. Each has its own struct,
so the compiler rejects an option that does not apply:

```blood
let people = mongo.Collection.of("shop", "people")
let caseless = mongo.bson.Document.from_json("{\"locale\":\"en\",\"strength\":2}")?
let ana = mongo.bson.Document.from_json("{\"name\":\"ana\"}")?
let seen = mongo.bson.Document.from_json("{\"$$set\":{\"seen\":true}}")?

let total = c.count_documents(people, ana, mongo.CountOptions { collation: .Some(caseless) })?
let found = c.find_one(people, ana, mongo.FindOneOptions {
    hint: .Some(mongo.Hint.Name { name: "by_name" }),
    max_time_ms: 500,
})?
let changed = c.update_one(people, ana, seen, mongo.UpdateOneOptions { upsert: true })?
```

Most operations accept `collation`, `hint`, `comment` and `variables` (the server's `let`, which is a
keyword in Blood). Reads and `find_one_and_*` also take `max_time_ms`. A field left at its default is
not sent, and the server refuses what its version does not support: `sort` on `update_one` and
`replace_one` needs MongoDB 8.0.

`update_one`, `update_many` and `find_one_and_update` also take an aggregation pipeline, so the new
values can be computed from the document. Declare it as a `Vec`:

```blood
let stages: Vec<mongo.bson.Document> = [
    mongo.bson.Document.from_json("{\"$$set\":{\"total\":{\"$$multiply\":[\"$$price\",\"$$quantity\"]}}}")?,
]
let priced = c.update_many(mongo.Collection.of("shop", "orders"), mongo.bson.Document.new(), stages)?
```

To try it against a local server:

```sh
docker run -d --name blood-mongo-dev -p 127.0.0.1:27017:27017 mongo:8
blood run examples.ping.main
blood run examples.crud.main   # drops and recreates the blood_examples database collections
```

## Typed mapping

`@derive(mongo.bson.Bson)` works on structs and enums, generic ones included.

**Field types**

| Blood | BSON |
|---|---|
| `bool`, `str`, `std.text.Char` | Boolean, String |
| `i8` `i16` `i32` `u8` `u16` | Int32 |
| `i64` `u32` `u64` | Int64 (`u64` above `i64::MAX` is refused) |
| `f32` `f64` | Double |
| `Vec<T>`, `Set<T>`, tuples of 2 to 8 | Array |
| `Map<str \| u64 \| i64, T>`, `std.OrderedMap<str, T>` | Document |
| `Option<T>` | omitted when `None` |
| `Box<T>` | its content |
| `ObjectId`, `DateTime`, `Timestamp`, `Decimal128`, `Regex`, `Binary`, `Bytes`, `Document`, `Value` | the matching BSON type |
| `std.time.Timestamp` | DateTime (milliseconds) |
| `std.time.Duration` | Int64 (nanoseconds) |

A `Vec<u8>` is an array of integers; use `Bytes` for binary data.

**Attributes** follow `std.Json`: `rename`, `alias`, `rename_all`, `rename_all_fields`, `skip`,
`default`, `omit_empty`, `deny_unknown_fields`, `flatten`, `transparent`, `tag`, plus `content`.

**Enums** are externally tagged by default (`{ "Name": data }`), internally tagged with `tag`
(`{ "type": "Name", ... }`) and adjacently tagged with `tag` and `content`. Untagged enums are not
supported.

Conversion errors say where they happened, such as `type mismatch at lines[1].qty`.

## Reading untrusted data

`Document.from_bytes` checks every length and limits size (16 MiB) and depth (100).
`Document.decode(bytes, Limits.strict())` also refuses duplicate keys and bad array keys.

## Development

```sh
blood check && blood test && blood lint
blood bench bson
```

Performance figures are in [PERFORMANCE.md](PERFORMANCE.md), pending work in
[TODO.md](TODO.md).

## License

MIT. The test data in `bson/corpus/` is MongoDB's BSON corpus, under CC BY-NC-SA 3.0; see its
[NOTICE](bson/corpus/NOTICE).
