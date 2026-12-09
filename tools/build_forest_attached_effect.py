#!/usr/bin/env python3
"""Build pinned 385,422/ef810 assets; explicit source/output, no local configuration."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from forest_attached_effect import SOURCE_SHA256, pack_from_sources, require


def build_pack(client_root):
    return pack_from_sources({name: (Path(client_root)/name).read_bytes() for name in SOURCE_SHA256})


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Fixed 385,422/ef810 sparse RGB565 pixels; generated from pinned sources. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\n'
            'root.LRMM_FOREST_ATTACHED_EFFECT=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_forest_attached_effect(client_root, output_dir):
    source, output = Path(client_root).resolve(), Path(output_dir).resolve()
    require(not output.is_relative_to(source) and not source.is_relative_to(output),
            'Output overlaps original source')
    names = ('forest-attached-assets.js', 'ef810-pack.json', 'manifest.json')
    for name in names:
        path = output/name
        require(not path.is_symlink() and (not path.exists() or path.is_file()), 'Unsafe output file')
    pack = build_pack(source)  # Fail before creating outputs on missing/different input.
    files = {'forest-attached-assets.js': javascript(pack).encode(),
             'ef810-pack.json': (json.dumps(pack, separators=(',', ':'))+'\n').encode()}
    manifest = dict(profile=pack['profile'], source_sha256=dict(SOURCE_SHA256),
                    outputs={name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
                    frames=6, recorded_pixels=23334)
    files['manifest.json'] = (json.dumps(manifest, indent=2)+'\n').encode()
    output.mkdir(parents=True, exist_ok=True)
    staged = []
    try:
        for name, data in files.items():
            fd, temporary = tempfile.mkstemp(prefix='.'+name+'.', dir=output)
            os.close(fd)
            path = Path(temporary)
            staged.append((path, output/name))
            path.write_bytes(data)
        for path, destination in staged:
            os.replace(path, destination)
    finally:
        for path, _ in staged:
            path.unlink(missing_ok=True)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='Explicit output directory')
    args = parser.parse_args()
    print(json.dumps(build_forest_attached_effect(args.client_root, args.output), sort_keys=True))


if __name__ == '__main__':
    main()
