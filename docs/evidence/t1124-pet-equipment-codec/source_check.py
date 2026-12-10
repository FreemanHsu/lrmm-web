"""Read-only original-byte recheck; no SQL, network or native execution."""
import hashlib
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tools'))
from research_inventory import virtual_read
archive_path = ROOT / 'docs/evidence/t1120-pocket-equipment-source/source-evidence.json'
archive = json.loads(archive_path.read_text())
paths = {'client': Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe'),
         'server': Path('/Users/jun/Repos/lrmm-web/var/research-sources/ZoneServer')}
blobs = {name: path.read_bytes() for name, path in paths.items()}
for name, path in paths.items():
    assert hashlib.sha256(blobs[name]).hexdigest() == archive['source_hashes'][str(path)]
for window in archive['windows']:
    raw = virtual_read(blobs[window['source']], int(window['start'], 16),
                       int(window['end_exclusive'], 16) - int(window['start'], 16))
    assert raw.hex() == window['bytes_hex']
    assert hashlib.sha256(raw).hexdigest() == window['sha256']
print(json.dumps({'status': 'passed_static_only', 'windows': len(archive['windows']),
                  'archive_sha256': hashlib.sha256(archive_path.read_bytes()).hexdigest(),
                  'sources': {str(paths[name]): hashlib.sha256(data).hexdigest()
                              for name, data in blobs.items()}}, indent=2))
