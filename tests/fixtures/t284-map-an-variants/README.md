# T284 finite evidence

`evidence.json` is the deterministic stdout of `tools/research_map_an_variants.py`
against the pinned 1707 sources with `--verify-exe`. It contains only:

- Four AN identities, first 64 bytes each (ob902 is only 20 bytes), complete
  container metadata, record statistics and decoded-stream hashes. The first
  three full payloads are **not** included. The ob902 20-byte prefix is its whole
  source file and is explicitly preserved as a zero-sized marked frame.
- Six PE machine-code windows totalling 487 bytes, their VA/file offsets and
  SHA-256, plus the executable's whole-file identity. No executable is included.

Default unit tests use synthetic bytes and these finite samples; they do not
access original resources. Header tests cannot independently attest the omitted
payloads. The documented CLI rereads only the four AN files and optionally the
one EXE to verify complete records and source identities. It prints JSON only;
no config, web/cache, images, sockets or original files are written.

The report's archived JSON SHA-256 is
`f0f3a8a54c08d80af2ab951d58ac064c0103dff470602fd535d76ab4beedefe6`.
Source paths are deliberately omitted from the report.
