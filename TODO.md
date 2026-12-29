# Pending work

Tracked here so nothing depends on anyone's memory. Move an item to `CHANGELOG.md` when done.

## BSON (`mongo.bson`)

- [ ] **Unsupported element types.** The codec knows 12 of the 21 BSON types. Reading any other
      tag fails with `BsonError.UnknownTag`. Missing: `Decimal128` (0x13), `Regex` (0x0B),
      `JavaScript` (0x0D), `JavaScript with scope` (0x0F), `MinKey` (0xFF), `MaxKey` (0x7F),
      `DBPointer` (0x0C, deprecated), `Symbol` (0x0E, deprecated), `Undefined` (0x06, deprecated).
- [ ] **`Timestamp` has no oracle vector.** The writer implements it; add a pymongo-generated
      vector and cover it in the round-trip tests.
- [ ] **`Double` special values.** `NaN`, `+Inf`, `-Inf` and `-0.0` are untested.
- [ ] **UUID binary subtypes** (0x03 legacy, 0x04 standard): helpers over `Binary`.
- [ ] **Extended JSON** (canonical and relaxed) for debugging and logs.
- [ ] **Typed encoding.** A `@derive`-style way to turn a struct into a `Document` and back, like
      `@derive(std.Json)`. Needs a look at how `@derive` is authored.
- [ ] **Property-based round-trip tests** with `pkg/verify` (random documents, `decode(encode(x)) == x`).
- [ ] **Duplicate keys.** Decide whether the reader rejects them or keeps both; `Document.get_view`
      returns the first.
- [ ] **Strict mode for the reader.** Option to reject non-minimal or non-canonical input.
- [ ] **Benchmarks** with `blood bench`; the writer copies each string once.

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
