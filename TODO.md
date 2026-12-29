# Pending work

Tracked here so nothing depends on anyone's memory. Move an item to `CHANGELOG.md` when done.

## BSON (`mongo.bson`)

- [ ] **Extended JSON** (canonical and relaxed) for debugging and logs. Low priority: it is NOT part
      of the BSON standard (bsonspec.org never mentions it), but a separate MongoDB specification
      (`mongodb/specifications`, `extended-json.md`) that the official drivers bundle (js-bson
      `EJSON`, Go `bson/extjson_*`, bson-rust `extjson`). The server protocol never uses it.
      Oracle behaviour for both modes was already captured from `pymongo.json_util`.
- [ ] **Typed encoding.** A `@derive`-style way to turn a struct into a `Document` and back, like
      `@derive(std.Json)`. Needs a look at how `@derive` is authored.
- [ ] **Duplicate keys.** The reader keeps them (round trip preserves them) and `Document.get_view`
      returns the first. Decide whether a strict mode should reject them.
- [ ] **Strict mode for the reader.** Option to reject non-minimal or non-canonical input.
- [ ] **Benchmarks** with `blood bench`; the writer copies each string once.

- [ ] **Reader error precision.** An unterminated document reports `BadLength` rather than
      `Truncated`; consider more specific errors if drivers need to tell them apart.
- [ ] **Reader allocates each key and string.** A borrowed (`view`) decoder would avoid copies.
- [ ] **Pre-validation of array keys.** The reader ignores array index keys (`"0"`, `"1"`...) like
      the reference decoders; a strict mode could verify they are sequential.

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
- [ ] Document the cap cost: `mongo.bson` declares `.Clock` and `.Random` only for `ObjectIds.Live`.
- [ ] Windows: untested.
