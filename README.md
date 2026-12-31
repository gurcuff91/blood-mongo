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
    Dep { name: "mongo", source: .Git { url: "https://github.com/gurcuff91/blood-mongo.git", tag: "v0.13.0", path: "mongo" }, caps: [.Net, .Clock, .Random, .Fs] }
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
blood pkg add github:gurcuff91/blood-mongo@v0.13.0 --path bson --name mongo.bson --caps Clock,Random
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

A `Client` pools connections. Databases and collections are made from it, and a collection has the
operations:

```blood
@derive(mongo.bson.Bson)
struct User {
    @mongo.bson.Bson(rename: "_id")
    id: i32,
    name: str,
    age: i32,
}

priv fn demo(client: mongo.Client)
    needs { std.sys.Net, std.sys.Dns, std.sys.Poll, std.sys.Clock, std.sys.Random, std.sys.TlsRoots, mongo.bson.ObjectIds }
    fails { mongo.ClientError, mongo.bson.ExtJsonError }
{
    let users: mongo.Collection<User> = client.db("shop").collection("users")

    let _ = users.insert_one(User { id: 1, name: "Ada", age: 36 })?
    let ada: Option<User> = users.find_by_id(mongo.bson.Value.Int32(1))?

    let adults = users.find(mongo.bson.Document.from_json("{\"age\":{\"$$gte\":18}}")?)
        .sort(mongo.bson.Document.from_json("{\"name\":1}")?)
        .limit(10u64)
        .to_list()?

    let older = mongo.bson.Document.from_json("{\"$$inc\":{\"age\":1}}")?
    let _ = users.update_one(mongo.bson.Document.from_json("{\"name\":\"Ada\"}")?, older)?
}
```

`mongo.Collection.of(client, "shop", "users")` makes the same collection. A collection borrows its
client, so the compiler refuses to close the client while one is still used. It is shared by tasks
like the client.

The type of a collection is any with `@derive(mongo.bson.Bson)`, or `mongo.bson.Document` for free
form documents. Filters, updates and pipelines are always documents.

| On a `Collection` | |
|---|---|
| Write | `insert_one`, `insert_many`, `update_one`, `update_many`, `replace_one`, `delete_one`, `delete_many`, `bulk_write` |
| Read | `find_one`, `find_by_id`, `find`, `count_documents`, `estimated_document_count`, `distinct`, `aggregate` |
| Change and return | `find_one_and_update`, `find_one_and_replace`, `find_one_and_delete` |
| Follow changes | `watch` |
| Manage | `create`, `drop`, `create_index`, `list_indexes`, `drop_index` |

`client.list_database_names()`, `db.list_collection_names()`, `db.command(...)` and `db.drop()`
complete it.

### Queries and cursors

`find` returns a query that is sent when its results are asked for. It takes `sort`, `skip`,
`limit`, `project`, `batch_size`, `hint`, `collation`, `comment`, `max_time_ms` and `variables` (the
server's `let`). `to_list` returns everything; `cursor` reads one by one and must be closed:

```blood
let cursor = users.find().batch_size(100u64).cursor()?
defer cursor.close()
while true {
    let next: Option<User> = cursor.next()?
    if next is .None { break }
}
```

`aggregate` works the same way and yields documents; `returning` reads them as your own type:

```blood
let grouped: mongo.Aggregation<Total> = orders.aggregate(pipeline).returning()
let totals = grouped.to_list()?
```

### Errors

An operation fails with `ClientError`. Ask it instead of matching codes:

```blood
let done = try users.insert_one(user)
if done is .Err(e) && e.is_duplicate_key() {
    // the id was taken
}
```

`is_duplicate_key`, `is_timeout` and `has_label` answer for every operation. `error()` gives the
underlying `mongo.Error`.

### Options

Operations take their options as a last argument that can be left out, each with its own struct, so
the compiler rejects one that does not apply:

```blood
let _ = users.update_one(filter, change, mongo.UpdateOneOptions { upsert: true })?
let total = users.count_documents(filter, mongo.CountOptions { limit: 100, max_time_ms: 500 })?
```

`update_one`, `update_many` and `find_one_and_update` also take an aggregation pipeline, declared as
a `Vec<mongo.bson.Document>`. The server refuses what its version does not support: `sort` on
`update_one` and `replace_one` needs MongoDB 8.0.

### Several writes at once

`bulk_write` sends a list of different writes, consecutive ones of a kind in the same command:

```blood
let result = users.bulk_write([
    .InsertOne { document: User { id: 9, name: "Eva", age: 30 } },
    .UpdateOne { filter: ada.clone(), change: older.clone(), upsert: true },
    .DeleteMany { filter: inactive },
])?
```

The writes are `InsertOne`, `UpdateOne`, `UpdateMany`, `ReplaceOne`, `DeleteOne` and `DeleteMany`;
`change` is a document of operators, not a pipeline. The list keeps what it is given, so `.clone()`
a filter you want to use again.

- **It is not atomic.** Put it inside `with_transaction` for all or nothing.
- It stops at the first rejected write. With `mongo.BulkWriteOptions { ordered: false }` the rest are
  still tried, except inside a transaction, which the server ends at the first rejection.
- A rejection is `Error.Write`: each `index` is the position in your list, and `result` says what was
  applied. `result.upserted_ids` gives the position and `_id` of every upsert.
- A network or write concern failure part way through does not say what earlier commands did.
- A command holding an `UpdateMany` or `DeleteMany` is not retried.

### Read and write concerns

How many members must have a write, and how settled the data a read sees, are inherited from the
connection string, then the database, then the collection. `with_options` returns a copy and leaves
the original as it was:

```blood
let critical = users.with_options(mongo.CollectionOptions {
    write_concern: .Some(mongo.WriteConcern.majority()),
    read_concern: .Some(mongo.ReadConcern.majority()),
})
let _ = critical.update_one(ada, older)?
```

`mongo.WriteConcern` has `nodes`, `mode` (`"majority"` or a tag set), `journal` and `wtimeout_ms`.
The connection string takes `w`, `journal`, `wtimeoutMS` and `readConcernLevel`. Writes without
acknowledgement (`w=0`) are refused.

A transaction ignores the concerns of the collections: it uses those of its `TransactionOptions`, or
else the connection string's. A `mongo.Connection` uses none unless its `Namespace` carries them, and
managing operations and `command` send none.

### Reading from secondaries

Reads go to the primary unless a read preference says otherwise, in the connection string or with
`with_options`:

```blood
let reports = users.with_options(mongo.CollectionOptions {
    read_preference: .Some(mongo.ReadPreference.secondary_preferred()),
})
let rows = reports.find().to_list()?
```

| Mode | Reads from |
|---|---|
| `primary` (default) | the primary |
| `primary_preferred` | the primary, or a secondary while there is none |
| `secondary` | secondaries only |
| `secondary_preferred` | a secondary, or the primary if there is none |
| `nearest` | whichever member answers soonest |

`mongo.ReadPreference` also takes `tag_sets`, tried in order, and `max_staleness_seconds` (90 or
more). The connection string takes `readPreference`, `readPreferenceTags`, `maxStalenessSeconds` and
`localThresholdMS` (15 by default: how much slower than the quickest a member may be).

- **A secondary may not have what you just wrote.** There is no causal consistency.
- Writes and transactions always use the primary. So do `command` and the managing operations.
- `maxPoolSize` is per member.
- The members are looked at when a read finds the knowledge older than 10 s or something failed:
  that read pays for it, and waits up to `connectTimeoutMS` for a member that does not answer. No
  thread watches in the background.
- A `mongos` receives the preference and chooses itself.

### Change streams

`watch` tells of the writes as they happen, on a collection, a database (`db.watch()`) or every
database (`client.watch()`). It needs a replica set or a sharded cluster.

```blood
let changes = users.watch()?
defer changes.close()

let _ = users.insert_one(User { id: 7, name: "Lin", age: 29 })?

let next: Option<mongo.ChangeEvent<User>> = changes.next()?
if next is .Some(change) {
    // change.operation is "insert", change.document_key is { "_id": 7 }
    let name: str = if change.full_document is .Some(u) { u.name.clone() } else { "" }
}
```

`next` waits for a change as long as it takes, and gives `None` once the server has closed the
stream, as after the collection is dropped. `try_next` asks once and gives `None` if there is nothing
yet; to stop a watcher from elsewhere, call it in a loop that checks your own signal.

`mongo.WatchOptions` has `pipeline` (server-side filtering, which must keep `_id`), `full_document`
(`.UpdateLookup` to get the document with updates), `resume_after`, `start_after` and
`max_await_time_ms`.

- After a network failure or a change of primary the stream **opens itself again** where it was.
- To go on after a restart of your program, store `changes.resume_token()` once an event is handled
  and pass it as `resume_after`. You may then see that event again, never miss one.
- A stream keeps a connection of the pool until it is closed.
- A document that cannot be read as the collection's type fails that call of `next`; the stream goes
  on with the event after it.
- It cannot be opened inside a transaction.

### Sharing a client between tasks

One `Client` serves many tasks. Each operation takes a connection, opening one if fewer than
`maxPoolSize` (10 by default, at most 10000) exist, and waits for one when all are in use. Waiting
tasks are served in the order they asked. After `waitQueueTimeoutMS` (10000 by default, `0` waits
without limit) it fails with `ClientError.PoolExhausted`. Provide `std.tasks.PoolTasks` to run the
tasks. A cursor keeps its connection until it is closed, so with a small pool do not wait for other
work while one is open.

Blood runs each waiting task on its own thread, a few hundred at most (about 254 on a 12-core Mac).
Tasks forked beyond that do not start until a thread is free, and `waitQueueTimeoutMS` only counts
from the moment a task asks for a connection. To handle many requests, bound them with
`scope(max_concurrency = N)`.

### Sessions and retries

Each operation carries a server session and, if it fails for a passing reason such as a change of
primary, is tried once more:

| | Tried again |
|---|---|
| `insert_one`, `insert_many`, `update_one`, `replace_one`, `delete_one`, `find_one_and_*` | once, and the server applies it only once |
| `find`, `find_one`, `count_documents`, `estimated_document_count`, `distinct`, `aggregate` | once |
| `update_many`, `delete_many`, `aggregate` with `$$out` or `$$merge`, fetching more from a cursor, managing | never |

During an election there is no primary for a few seconds: the client looks for one for up to
`serverSelectionTimeoutMS` (30000 by default). `retryWrites=false` and `retryReads=false` turn
retries off. Writes are only retried against a replica set or a sharded cluster.

### Transactions

Inside `with_transaction`, **every operation the task does with the client or its collections is part
of the transaction**, however deep the call. If the function succeeds, everything is committed and
you get its value; if it fails, nothing is. Write it as a `try` block, so that `?` works inside:

```blood
priv fn order(client: mongo.Client, orders: mongo.Collection<mongo.bson.Document>, stock: mongo.Collection<mongo.bson.Document>) -> mongo.bson.Value
    needs { std.sys.Net, std.sys.Dns, std.sys.Poll, std.sys.Clock, std.sys.Random, std.sys.TlsRoots, mongo.bson.ObjectIds }
    fails { mongo.ClientError, mongo.bson.ExtJsonError }
{
    let item = mongo.bson.Document.from_json("{\"_id\":\"book\"}")?
    let take_one = mongo.bson.Document.from_json("{\"$$inc\":{\"left\":-1}}")?
    client.with_transaction({ => try {
        let id = orders.insert_one(mongo.bson.Document.new())?
        let _ = stock.update_one(item, take_one)?
        id
    } })?
}
```

When the function also gives up for reasons of its own, use `try_transaction` with a function that
returns your `Result`: `Ok` commits, and `Err` aborts and comes back to you as it is.

```blood
enum Refused {
    NoFunds,
    Mongo { error: mongo.ClientError },
}

priv fn take(accounts: mongo.Collection<Account>, amount: i32) -> Result<(), Refused>
    needs { std.sys.Net, std.sys.Dns, std.sys.Poll, std.sys.Clock, std.sys.Random, std.sys.TlsRoots }
{
    let filter = mongo.bson.Document.new()
        .with("_id", mongo.bson.Value.Int32(1))
        .with("balance", mongo.bson.Value.Document(mongo.bson.Document.new().with("$$gte", mongo.bson.Value.Int32(amount))))
    let change = mongo.bson.Document.new()
        .with("$$inc", mongo.bson.Value.Document(mongo.bson.Document.new().with("balance", mongo.bson.Value.Int32(-amount))))
    let done: Result<mongo.WriteResult, mongo.ClientError> = try accounts.update_one(filter, change)
    match done {
        .Ok(r) => if r.matched == 0u64 { Result.Err(Refused.NoFunds) } else { Result.Ok(()) },
        .Err(e) => Result.Err(Refused.Mongo { error: e.clone() }),
    }
}

priv fn pay(client: mongo.Client) -> Result<(), Refused>
    needs { std.sys.Net, std.sys.Dns, std.sys.Poll, std.sys.Clock, std.sys.Random, std.sys.TlsRoots }
    fails { mongo.ClientError }
{
    let accounts: mongo.Collection<Account> = client.db("shop").collection("accounts")
    client.try_transaction({ => take(accounts, 50) })?
}
```

- **A task forked inside the function is not part of the transaction.** Its operations happen at
  once, whatever becomes of the transaction.
- **The function may run more than once**, when the failure is one that passes: a conflict with
  another transaction, a change of primary, a lost connection. Do nothing in it that cannot be
  repeated outside the database, such as sending a message.
- If an operation fails, the server will not commit. Let the failure out; if the function succeeds
  anyway, the call fails with `ClientError.Failed` and that first error.
- **`ClientError.CommitUnknown` means the changes may or may not be there.** The commit is sent
  again while that can settle it. Check the data before running the transaction again.
- A cursor opened inside must be used and closed inside. A transaction inside another is refused.
- No attempt starts after `timeout_ms` (120 s). `TransactionOptions` also sets `read_concern`,
  `write_concern` and `max_commit_time_ms`.

Transactions need a replica set or a sharded cluster and MongoDB 4.0 or later. Create collections
before writing to them in a transaction. Sharded clusters are untested.

### Connection strings

`mongo.Client.connect` takes a `mongodb://` or `mongodb+srv://` string. `+srv` turns TLS on.
Supported options: `authSource`, `appName`, `replicaSet`, `tls`/`ssl`, `tlsCAFile`,
`connectTimeoutMS`, `socketTimeoutMS`, `maxPoolSize`, `waitQueueTimeoutMS`,
`serverSelectionTimeoutMS`, `retryWrites`, `retryReads`, `w`, `journal`, `wtimeoutMS`, `readConcernLevel`,
`readPreference`, `readPreferenceTags`, `maxStalenessSeconds`, `localThresholdMS` and `directConnection`. An option this driver
does not implement is **refused**, not ignored. Only `SCRAM-SHA-256` authentication is supported
(MongoDB 4.0 or later). Passwords are used as UTF-8 without SASLprep, because `std` does not have it.

The client looks for the primary when it opens a connection, and replaces a broken one. It does not
monitor the cluster in the background.

### TLS

Without `tls`, everything travels in the clear. With it, the server's certificate is always
verified. A private CA is given with `tlsCAFile`.

> **Blood's TLS is early pre-alpha and unaudited. Do not rely on it to protect real data.**

### A single connection

`mongo.Connection` is one socket without sessions or retries. Its operations take a
`mongo.Namespace`, and `command` covers what the driver has no method for:

```blood
provide { std.sys.Host } {
    let c = mongo.Connection.open(mongo.Options { host: "127.0.0.1" })?
    defer c.close()
    let n = c.count_documents(mongo.Namespace.of("shop", "users"), mongo.bson.Document.new())?
}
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
