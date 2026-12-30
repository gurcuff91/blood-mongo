# Performance

Run the benchmarks with `blood bench bson`. Save a baseline with `--save NAME` and check a change
with `--compare NAME`.

Apple M4 Pro, Blood 0.0.25, `-O3`, median time per operation. The 198-byte document is one user
record with a nested address and three tags; the batch holds 1000 of them.

| Operation | Small | User | Batch of 1000 |
|---|---|---|---|
| encode (`Document` to bytes) | 32 ns | 165 ns | 136 µs |
| decode (bytes to `Document`) | 46 ns | 237 ns | 364 µs |
| `from_bson` (`Document` to struct) | | 210 ns | 498 µs |
| `to_bson` (struct to `Document`) | | 288 ns | |

Finding one field by walking the bytes, without building a `Document`, takes about 28 ns on the user
record. That is the room a borrowed reader would have for partial reads; it is not implemented.
