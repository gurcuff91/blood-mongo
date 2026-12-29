# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
