# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.13.0] - 2026-12-31

Reading from secondaries.

### Added
- `mongo`: `ReadPreference` with its five modes, tag sets and `max_staleness_seconds`, on databases
  and collections with `with_options`, and the `readPreference`, `readPreferenceTags`,
  `maxStalenessSeconds` and `localThresholdMS` connection string options. Reads from secondaries
  choose among the members, each with its own pool.

### Changed
- `maxPoolSize` is per member.
- A connection made with `directConnection=true` to a secondary now asks to be read.
- When no member named by the connection string answers, a read starts over from it.

## [0.12.0] - 2026-12-31

Change streams.

### Added
- `mongo`: change streams. `watch` on `Collection`, `Database` and `Client`, with `ChangeStream`,
  `ChangeEvent`, `WatchOptions` and `FullDocument`, resuming by itself after a passing failure.

## [0.11.0] - 2026-12-31

Several writes at once, and read and write concerns.

### Added
- `mongo`: `Collection.bulk_write`, with `WriteModel` and `BulkWriteOptions`.
- `mongo`: `WriteConcern`, `ReadConcern` and `with_options` on databases and collections.
- The `w`, `journal`, `wtimeoutMS` and `readConcernLevel` connection string options.
- `WriteResult.upserted_ids`.

### Changed
- An unordered `insert_many` inside a transaction stops at the first rejected batch, since the
  server ends the transaction there.
- `w=majority` in a connection string is now sent with each write instead of being assumed.

## [0.10.0] - 2026-12-31

A collection-based API, in the style of the other drivers.

### Changed (breaking)
- The operations moved from `Client` to typed collections:

  | Before | Now |
  |---|---|
  | `mongo.Collection.of("shop", "users")` | `client.db("shop").collection("users")` or `mongo.Collection.of(client, "shop", "users")` |
  | `client.find_one(users, filter)` | `users.find_one(filter)` |
  | `client.find(users, filter)` then `cursor.close(client)` | `users.find(filter).to_list()` or `.cursor()` then `cursor.close()` |
  | `client.with_transaction({ mut tx => ... })` returning `Result<T, E>` | `client.try_transaction({ => ... })`, using the collections |

- The names-only `Collection` used with a `Connection` is now `Namespace`.
- Inside a transaction, the operations of the task join it by themselves.
- `Error.Command` and `Error.WriteConcern` carry the server's `labels`, and `Error` has a new
  variant, `Convert`.
- `ClientCursor` is gone.

### Added
- `Client.with_transaction` takes a `try` block, so `?` works inside, and returns its value.
- `Database`, and `Collection<T>` for any `@derive(mongo.bson.Bson)` type.
- Queries built step by step, `aggregate(...).returning()`, and `find_by_id`.
- `list_database_names`, `list_collection_names`, `Database.command` and `drop`, and
  `Collection.create`, `drop`, `create_index`, `list_indexes` and `drop_index`.
- `is_duplicate_key`, `is_timeout`, `has_label`, `code` and `error` on failures.

## [0.9.0] - 2026-12-30

Transactions.

### Added
- `mongo`: `Client.with_transaction` and `TransactionOptions`, following the transactions and
  convenient API specifications, with their retries of the whole function and of the commit.
- `ClientError.CommitUnknown`.

### Changed
- `ClientError` has a new variant, so an exhaustive `match` on it needs a case for
  `CommitUnknown`.

## [0.8.0] - 2026-12-30

Sessions and retries.

### Added
- `mongo`: every CRUD operation on `Client`, with `ClientCursor` for `find` and `aggregate`.
- `mongo`: implicit server sessions, ended when the client closes, and `$clusterTime` gossip.
- `mongo`: writes of one document and reads made through `Client` are tried once more after a network
  failure or a change of primary. The server applies a repeated write once.
- `retryWrites`, `retryReads` and `serverSelectionTimeoutMS`, and the matching `ClientOptions`.
- `ServerInfo.session_timeout_minutes` and `ServerInfo.retryable_writes`.
- `ClientError.Failed`.

### Changed
- `ClientError` has a new variant, so an exhaustive `match` on it needs a case for `Failed`.
- `Client.close` also needs `std.sys.Poll` and `std.sys.Clock`.
- A connection whose server says it is no longer the primary is closed instead of being reused,
  together with the client's other idle connections.

## [0.7.0] - 2026-12-30

Options on every operation.

### Changed (breaking)
- `update_one`, `update_many` and `replace_one` no longer take `upsert` as an argument, nor
  `insert_many` `ordered`. Both moved into the options:

  | Before | Now |
  |---|---|
  | `c.update_one(coll, filter, change, false)` | `c.update_one(coll, filter, change)` |
  | `c.update_one(coll, filter, change, true)` | `c.update_one(coll, filter, change, mongo.UpdateOneOptions { upsert: true })` |
  | `c.insert_many(coll, documents, true)` | `c.insert_many(coll, documents)` |
  | `c.insert_many(coll, documents, false)` | `c.insert_many(coll, documents, mongo.InsertManyOptions { ordered: false })` |

- `AggregateOptions` is no longer `Copy`.

### Added
- `mongo`: an optional options argument on every CRUD operation, with `collation`, `hint`,
  `variables` (the server's `let`), `comment` and `max_time_ms` where the server accepts them.
- `mongo`: `sort` and `array_filters` on updates, `skip` and `limit` on `count_documents`.
- `mongo`: `update_one`, `update_many` and `find_one_and_update` accept an aggregation pipeline.
- A cursor repeats its `comment` on every `getMore`.

## [0.6.1] - 2026-12-30

### Fixed
- `mongo`: tasks waiting for a connection are now served in the order they asked. A task that gave a
  connection back could take it again before the waiting task woke up, so under load a few tasks kept
  the whole pool and the others could fail with `PoolExhausted`.

## [0.6.0] - 2026-12-30

Change a document and get it back. `mongo.bson` has no API changes since 0.1.0.

### Added
- `mongo`: `find_one_and_update`, `find_one_and_replace` and `find_one_and_delete`, with `sort`,
  `projection`, `upsert`, `return_document` and `array_filters`.
- `mongo`: `distinct` and `estimated_document_count`.

## [0.5.0] - 2026-12-30

One `Client` for many tasks. `mongo.bson` has no API changes since 0.1.0.

### Added
- `mongo`: one `Client` can be shared by many tasks.
- `waitQueueTimeoutMS` and `ClientOptions.wait_queue_timeout_ms` (default 10000, `0` waits without
  limit).

### Changed
- When every connection is in use, `Client.check_out` and `with` now wait for one instead of failing
  at once with `PoolExhausted`.
- `maxPoolSize` must be from 1 to 10000.

### Removed
- The dependency on Blood's `pool` package.

## [0.4.0] - 2026-12-30

Connection strings, `mongodb+srv://` and a connection pool. `mongo.bson` has no API changes since 0.1.0.

### Added
- `mongo`: `Client`, a connection pool built from a `mongodb://` or `mongodb+srv://` string
  (`check_out`, `check_in`, `with`), and `Uri.parse`.
- `mongo`: a DNS client for the `SRV` and `TXT` records of `+srv`, with the seedlist specification's
  checks on the returned hosts.
- `Options.replica_set`.

## [0.3.0] - 2026-12-30

The driver gains TLS. `mongo.bson` has no API changes since 0.1.0.

### Added
- `mongo`: TLS 1.3 (`Options.tls`, `TlsOptions`, `NetError.Tls`), over Blood's unaudited `tls` and
  `tls.io` packages. The certificate is always verified.
- `examples/tls.blood`.

### Changed
- `mongo` now depends on `tls` and `tls.io` and needs the `Fs` capability (to read the system's
  root certificates), so installing it asks for more approvals.

## [0.2.0] - 2026-12-30

First release of the `mongo` driver. It has no TLS yet: use it only on a network you trust.
`mongo.bson` has no API changes since 0.1.0.

### Added
- `mongo`: the `OP_MSG` wire format (`Message.encode`, `Received.decode`, `Header.decode`) with
  document sequences, CRC-32C and size limits.
- `mongo`: `Connection.open` (TCP and `hello`), `command`, `ping`, `server` and `close`, with a
  deadline per operation.
- `mongo`: `insert_one`, `insert_many` (split by the server's limits), `find`, `find_one`,
  `update_one`, `update_many`, `replace_one`, `delete_one`, `delete_many`, `count_documents`,
  `aggregate` and `Cursor`, with `Error.Write`, `WriteConcern` and `InvalidArgument`.
- `mongo`: `SCRAM-SHA-256` authentication (`Options.credential`, `Credential`, `Error.Auth`). The
  server must prove it knows the password too. `Connection.open` now needs `std.sys.Random`.
- `examples/auth.blood`, for a server with authentication on.
- `examples/ping.blood` and `examples/crud.blood`, to run against a real server.

### Removed
- The `mongo.double_tag` placeholder.

## [0.1.0] - 2026-12-30

First release: the `mongo.bson` package. The `mongo` driver is not implemented yet.

### Added
- Initial Blood library scaffold (`blood new --lib`).
- MIT license.
- Monorepo layout: `mongo` (driver) and `mongo.bson` (codec) packages in one workspace,
  installable from GitHub with `blood pkg add`.
- `mongo.bson` types: `Value`, `Document` (ordered), `ObjectId`, `Binary`, `BsonError`, `Limits`
  and the element tag constants.
- `ObjectId.from_bytes`, `to_hex` and `parse` (`ObjectIdError`).
- `ObjectIds` service with `ObjectIds.Live` (clock + system random) and `ObjectIds.Sequential`
  (deterministic, for tests); `ObjectId.assemble`, `timestamp` and `counter`.
- BSON encoder: `Document.encode(limits)` and `Document.to_bytes()`, covering every `Value`
  variant, with depth and size limits. Verified against bytes from the official `bson` package.
- BSON decoder: `Document.decode(bytes, limits)` and `Document.from_bytes(bytes)`. Every length
  prefix is checked against the bytes left before allocating, nesting and total size are capped, and
  trailing bytes are rejected. Tested with pymongo-generated vectors, hostile inputs, and writer
  round trips.
- All 21 BSON element types: `Decimal128` (kept as its 16 wire bytes), `Regex` (options written
  sorted), `JavaScript`, `JavaScriptWithScope`, `Symbol`, `Undefined`, `DbPointer`, `MinKey`, `MaxKey`.
  `BsonError.KeyHasNul` is now `NulInCString` because regex parts are cstrings too.
- Property tests over random documents (round trip, size prefix, array keys) and random or
  corrupted bytes (no crash, truncation, trailing bytes, wrong sizes), drawn from `std.Tape`.
- UUID helpers over `Binary`: standard (`0x04`) and legacy (`0x03`, with `Plain`, `Java` and `CSharp`
  layouts), plus canonical text conversion.
- `Bson` trait with `to_bson` and `from_bson`, and `@derive(mongo.bson.Bson)` for structs, with
  `@mongo.bson.Bson(rename: ..., skip)` field attributes. Impls for `i32`, `i64`, `u32`, `u64`,
  `f64`, `bool`, `str`, `ObjectId`, `Binary`, `Document`, `Value`, `Vec<T>` and `Option<T>`.
  A `None` option is left out of the document and a missing field decodes to `None`. A `u64`
  above `i64::MAX` fails `OutOfRange`; decoding accepts any numeric BSON type that holds the value
  exactly. New errors: `MissingField`, `TypeMismatch`, `OutOfRange`.
- Typed conversion errors now say where they happened. `Bson.to_bson` and `Bson.from_bson` fail with
  `ConvertError { kind, path }`, where `kind` is `MissingField`, `TypeMismatch` or `OutOfRange` and
  `path` reads like `lines[1].qty`. `BsonError` is back to describing only the binary format, so
  `MissingField`, `TypeMismatch` and `OutOfRange` moved to `ConvertKind`.
- `@derive(mongo.bson.Bson)` on enums, externally tagged like the official Rust driver. A variant
  without fields is the string of its name, one unnamed field is `{ "Name": value }`, several
  unnamed fields are `{ "Name": [a, b] }` and named fields are `{ "Name": { ... } }`.
  `@mongo.bson.Bson(rename: ...)` works on variants and on their fields, and `skip` on fields.
  Errors carry a path, such as `Pair.1` or `Rect`.
- More `Bson` field types: `i8`, `u8`, `i16`, `u16` (written as `Int32`), `f32` (widened to `Double`,
  and only read back from a `Double` that narrows exactly), `DateTime`, `Timestamp`, `Bytes`
  (generic `Binary`), `Decimal128`, `Regex`, `()`, `std.OrderedMap<str, T>` (a document, in order),
  tuples of two to four elements (an array of exactly that length) and `Box<T>` (its content), so
  recursive types work.
- `@mongo.bson.Bson(..)` attributes now match `std.json.Attrs`: `rename`, `alias`, `rename_all`
  (`snake_case`, `camelCase`, `kebab-case`, `lowercase`, `UPPERCASE`, `PascalCase`,
  `SCREAMING_SNAKE_CASE`, spelled exactly as `std.Json` spells them), `rename_all_fields` on enums,
  `skip`, `default`, `omit_empty` and `deny_unknown_fields`. A value declared in the struct
  (`port: i32 = 80`) is used when the key is missing. Misplaced or unknown attributes, unknown
  conventions, and keys or aliases that collide are refused when deriving.
- `NameCase`, the naming conventions, and `impl Default for Value` (`Null`).
- `flatten`, `transparent` and `tag`, completing the `std.json.Attrs` set (`raw` has no BSON meaning).
  `flatten` inlines a struct's keys, `transparent` encodes a one-field struct as that field, and
  `tag` writes enums as `{ tag: "Name", ...fields }`, with `"0"`, `"1"` for unnamed fields.
- `Bson` for `Set<T>` (an array), `Map<str, T>`, `Map<u64, T>` and `Map<i64, T>` (a document;
  integer keys as canonical decimal text) and `std.text.Char` (a one-character string).
- Generic structs and enums (`Page<T>`) work with `@derive(mongo.bson.Bson)`, now covered by tests.
- `Limits.reject_duplicate_keys`, `Limits.strict_array_keys` and `Limits.strict()`, with the errors
  `BsonError.DuplicateKey` and `BadArrayKey`.
- The official MongoDB BSON corpus (`bson/corpus`) runs with `blood test`; all its binary `valid`
  and `decodeErrors` cases pass.
- Benchmarks (`blood bench bson`) and `PERFORMANCE.md`.
- Encoding no longer copies each key and string: up to 2.1x faster. `from_bson` of large batches
  is about 28% faster.
- `content`, with `tag`, for adjacently tagged enums: `{ tag: "Name", content: data }`, matching
  serde.
- `Bson` for `std.time.Timestamp` (a `DateTime`, rounded down to the millisecond),
  `std.time.Duration` (nanoseconds as `Int64`) and tuples of five to eight elements.
- Extended JSON: `Document.to_canonical_json`, `to_relaxed_json` and `from_json` (`ExtJsonError`).
- `Decimal128.to_text` and `Decimal128.parse` (`DecimalError`), exact: it never rounds.
- The official corpus now runs in full: binary, Extended JSON and Decimal128 string cases.

### Fixed
- A missing field inside an enum variant now takes the value declared in the variant.
- Binary subtype `0x02` (old generic) now checks and strips its inner length, and writes it back.
- The reader reports `Truncated` for incomplete input and `MissingNul` for a wrong terminator,
  instead of `BadLength`.
- A tuple enum variant now refuses an array with extra values instead of ignoring them.
