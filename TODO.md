# Pending work

Tracked here so nothing depends on anyone's memory. Move an item to `CHANGELOG.md` when done.

## BSON (`mongo.bson`)

- [ ] **Typed encoding: other enum representations.** The default is externally tagged, like the
      official Rust driver. Add attributes for internally tagged (`{ "type": "Rect", ... }`),
      adjacently tagged and untagged forms, and for storing a unit-only enum as an integer.
- [ ] **Typed encoding: remaining field types.** `Set<T>`, `Map` with non-string keys (integers as
      stringified keys, like serde), `char`, `std.Duration`, `std.time.Timestamp`, `Rc`/`Shared`,
      `std.Redacted<T>`, fixed-size arrays `[T; N]`, and `Vec<u8>` as `Binary` (needs an attribute
      because `Vec<T>` and `Vec<u8>` impls overlap in Blood: `ambiguous_impl`).
- [ ] **Typed encoding: remaining attributes from `std.Json`.** Supported: `rename`, `alias`,
      `rename_all`, `rename_all_fields`, `skip`, `default`, `omit_empty`, `deny_unknown_fields`.
      Missing: `flatten`, `transparent` (a single-field struct encoded as its field) and `tag`
      (internally tagged enums). `raw` has no BSON meaning. Also `skip_serializing_if`, `with` and
      per-direction skips, which `std.Json` does not have either.
- [ ] **Typed encoding: generic structs** (`struct Page<T>`) are untested.
- [ ] **Extended JSON (canonical and relaxed), lives in `bson/`.** NOT part of the BSON standard
      (separate `extended-json` specification), but Go (`extjson_*`), Rust (`extjson`) and JS
      (`EJSON`) all ship it inside their BSON package. Low priority. Oracle behaviour for both
      modes was captured from `pymongo.json_util`.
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
- [ ] Document the cap cost (accepted: generators and UUID helpers stay in `mongo.bson`, as in the
      official drivers, even though the BSON standard does not define them): `mongo.bson` declares `.Clock` and `.Random` only for `ObjectIds.Live`.
- [ ] Windows: untested.
