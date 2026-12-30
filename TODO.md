# Pending work

Tracked here so nothing depends on anyone's memory. Move an item to `CHANGELOG.md` when done.

## BSON (`mongo.bson`)

- [ ] **Typed encoding: untagged enums** (no variant name in the document; try each variant in
      order). Rare: ambiguous variants can be picked silently and errors cannot say why nothing
      matched. A `Value` field covers mixed-type data meanwhile. Also: storing a unit-only enum as
      an integer.
- [ ] **Typed encoding: remaining field types.** `std.Duration`, `std.time.Timestamp`,
      `Rc`/`Shared`, `std.Redacted<T>`, tuples longer than four, map keys other than `str`, `u64`
      and `i64`, and `Vec<u8>` as `Binary` (the impls overlap: `ambiguous_impl`). Fixed-size arrays
      `[T; N]` can only be implemented one written length at a time: Blood has no generic length.
- [ ] **Extended JSON (canonical and relaxed), lives in `bson/`.** NOT part of the BSON standard
      (separate `extended-json` specification), but Go (`extjson_*`), Rust (`extjson`) and JS
      (`EJSON`) all ship it inside their BSON package. Low priority. Oracle behaviour for both
      modes was captured from `pymongo.json_util`.
- [ ] **Borrowed reader** (`view`) for partial reads, such as `ok` and `cursor` in a server
      reply. Measured: walking the bytes is about 8x cheaper than a full decode (28 ns vs 237 ns).
      Decide when the driver shows it matters.
- [ ] **Corpus `parseErrors` and Extended JSON cases** run only the binary `valid` and
      `decodeErrors` sections; the string-parsing sections wait for Extended JSON and Decimal128 text.

## Driver (`mongo`)

- [ ] Phase 2: `OP_MSG` framing.
- [ ] Phase 3: TCP transport over `std.sys.Net`, with deadlines.
- [ ] Phase 4: `hello` handshake and `ping`.
- [ ] Phase 5: CRUD (`insert`, `find`, `update`, `delete`), cursors and `getMore`.
- [ ] Phase 6: SCRAM-SHA-256 authentication.
- [ ] Phase 7: TLS, connection pool, `mongodb://` and `mongodb+srv://` URIs, `Mongo.Stub` layer
      for tests without a server.
- [ ] `mongo/client.blood` is a placeholder (`double_tag`); replace it in phase 3.
- [ ] Wire compression (snappy, zstd) and OP_COMPRESSED.
- [ ] Transactions, change streams, GridFS, aggregation helpers, index management.
- [ ] Retryable reads and writes, server selection, replica sets and sharded clusters.

## Project

- [ ] README with installation (`blood pkg add ... --path mongo --name mongo --caps ...`) and examples.
- [ ] First real tag `v0.1.0` once BSON is complete. Tags `v0.0.6` is a throwaway: delete it then.
- [ ] CI (GitHub Actions) running `blood check` and `blood test`.
- [ ] Decide the Blood version policy: `.Blood` deps follow the compiler tag; pin `toolchain`.
- [ ] Document the cap cost (accepted: generators and UUID helpers stay in `mongo.bson`, as in the
      official drivers, even though the BSON standard does not define them): `mongo.bson` declares `.Clock` and `.Random` only for `ObjectIds.Live`.
- [ ] Windows: untested.
