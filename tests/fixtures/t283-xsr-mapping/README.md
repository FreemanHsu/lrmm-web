# T283 bounded XSR mapping evidence

`native-windows.json` contains 11 selected code windows and 7 constants from the
pinned 1707 client and historical server copy. Full programs are not included or
executed. Source identities, virtual addresses, raw bytes, window SHA-256 and
matching historical disassembly are retained. The evidence file itself is pinned
in `tools/research_xsr_mapping.py`.

The client reads each 16-byte XMP name into the resource-table callback. The
callback converts the decimal suffix preceding the last dot into an integer,
requests resource type 8, and formats `ob%03d.ina` under `.\Data\objects\`.
The server's XMAP loader skips the whole name and object tables. This is evidence
about offline resource selection, not map availability on a running server.

The new unit maps are synthesized in `tests/unit/test_xsr_mapping.py`; no original
map, account, packet, game state or decoded image is checked in here. Production
acceptance is narrower than the native suffix extractor: case-insensitive ASCII
`mo|ob`, one through nine decimal digits, `.xsr`. This fits a terminating NUL in
the 16-byte field and avoids the native integer-overflow/buffer boundaries.

Offline verification without original files:

```sh
python3 -B tools/research_xsr_mapping.py
python3 -B -m unittest discover -s tests/unit -p test_xsr_mapping.py -v
```

To compare the fixed windows with their original local source files:

```sh
python3 -B tools/research_xsr_mapping.py --check-sources
```

Optional `--map-root /path/to/data/map` reads each actual XMP, checks every name
declaration and object reference against a bounded model of the native digit
extraction, and reports file hashes. It never builds assets or writes output;
redirect stdout explicitly to a new task report if desired.
