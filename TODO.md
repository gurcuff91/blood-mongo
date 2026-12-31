# Pending work

Tracked here so nothing depends on anyone's memory. Move an item to `CHANGELOG.md` when done.

## BSON (`mongo.bson`)

- [ ] **Typed encoding: untagged enums** (no variant name in the document; try each variant in
      order). Rare: ambiguous variants can be picked silently and errors cannot say why nothing
      matched. A `Value` field covers mixed-type data meanwhile. Also: storing a unit-only enum as
      an integer.
- [ ] **Typed encoding: remaining field types.** `Rc`/`Shared`, `std.Redacted<T>`, tuples longer
      than eight, map keys other than `str`, `u64` and `i64`, and `Vec<u8>` as `Binary` (the impls
      overlap: `ambiguous_impl`). Fixed-size arrays `[T; N]` can only be implemented one written
      length at a time: Blood has no generic length.
- [ ] **Borrowed reader** (`view`) for partial reads, such as `ok` and `cursor` in a server
      reply. Measured: walking the bytes is about 8x cheaper than a full decode (28 ns vs 237 ns).
      Decide when the driver shows it matters.
## Driver (`mongo`)

- [ ] Connection follow-ups: integration tests against a real server in CI, and investigate reads of
      very large replies: 116 MB from Atlas took 20.6 s against 15.7 s for `mongosh` (one sample). A
      poller is opened for every wait, which may be why.
- [ ] CRUD options still missing, next up: collation, hint, `let`, comment, `maxTimeMS` and pipeline
      updates, across all operations.
- [ ] CRUD still missing: array filters on `update_one`/`update_many`, bypass of validation, a write
      concern and read preference per call, `bulkWrite`, database-level `aggregate`, `explain`.
      `command` covers them meanwhile.
- [ ] Logical sessions (`lsid`): needed for transactions and retryable writes.
- [ ] A typed cursor, so each document decodes into a struct as it is read.
- [ ] Authentication follow-ups: SASLprep for non-ASCII passwords, `SCRAM-SHA-1` for old users,
      mechanism negotiation, X.509, AWS and OIDC.
- [ ] Client: a waiting task keeps a carrier thread (about 254 in flight on a 12-core Mac).
- [ ] Client: waiting tasks are not served in arrival order. With 50 tasks claiming 1000 jobs on 10
      connections, 36 waited over 1 s for their first one. Likely a returning task takes the permit
      again before the waiter wakes.
- [ ] Client: monitor the cluster (SDAM) instead of looking for the
      primary only when connecting, read preferences, retryable reads and writes, `maxPoolSize=0`.
- [ ] DNS: TCP fallback for truncated answers, Windows (no `resolv.conf`), and Punycode names.
- [ ] A `Mongo.Stub` layer so users can test without a server.
- [ ] TLS follow-ups: client certificates (X.509), TLS 1.2 if a server needs it (`tls` has only
      1.3), and a test against MongoDB Atlas.
- [ ] Wire compression (snappy, zstd) and OP_COMPRESSED.
- [ ] Transactions, change streams, GridFS, aggregation helpers, index management.
- [ ] Retryable reads and writes, server selection, replica sets and sharded clusters.

## Project

- [ ] CI (GitHub Actions) running `blood check` and `blood test`.
- [ ] Decide the Blood version policy: `.Blood` deps follow the compiler tag; pin `toolchain`.
- [ ] Document the cap cost (accepted: generators and UUID helpers stay in `mongo.bson`, as in the
      official drivers, even though the BSON standard does not define them): `mongo.bson` declares `.Clock` and `.Random` only for `ObjectIds.Live`.
- [ ] Windows: untested.
