"""T211 fixed 125-file static inventory. Parse data only; never execute Lua.

Explicit bindings and dynamic-risk sites are different evidence. This is not a
Lua interpreter, source compiler, loader-order proof, or a dump of VM globals.
"""
import collections
import hashlib
import json
from pathlib import Path
import re

from research_npc_dialog import Lua51Reader, SCRIPT_ROOT

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'docs/evidence/t014-npc-deployment.json'
MANIFEST_FILE_SHA = 'cd7b748e9edd5c152662d9f575078de2a984ffd1bcc25cdc5c745a9fa24f8ebf'
REFERENCE = '7db0a0d984eb415f387e4cdb2b0b95b288e8a10995fd5e11426d38578e8c8cb9'
TARGET = 'NPC_QUEST_383'
TARGET_FILE = 'quest534_新手村传送猪.lua'
TARGET_SHA = '0c7798617daed15bc46063c96d64b811096370b86390b1ff9eb41986b68bb33b'
HEADER = bytes.fromhex('1b4c75615100010404040800')
DYNAMIC = frozenset(('_G', 'getfenv', 'setfenv', 'rawset', 'setmetatable',
                     'load', 'loadstring', 'loadfile', 'dofile', 'require',
                     'module', 'debug', 'package'))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(rows):
    return hashlib.sha256(''.join(r['file'] + '\0' + r['sha256'] + '\n'
                                 for r in sorted(rows, key=lambda r: r['file'])).encode()).hexdigest()


def reference_files():
    require(not any(p.is_symlink() for p in (MANIFEST, *MANIFEST.parents)), 'Manifest symlink refused')
    raw = MANIFEST.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_FILE_SHA, 'Manifest file changed')
    servers = json.loads(raw)['servers']
    require(len(servers) == 2 and all(server['files'] == servers[0]['files']
                                    for server in servers), 'Unexpected reference server inventory')
    rows = [{'file': r['file'], 'sha256': r['sha256']} for r in servers[0]['files']]
    require(len(rows) == 125 and len({r['file'] for r in rows}) == 125, 'Invalid manifest cardinality')
    require(digest(rows) == REFERENCE, 'Manifest differs')
    for row in rows:
        require(Path(row['file']).name == row['file'] and row['file'].endswith('.lua')
                and re.fullmatch('[0-9a-f]{64}', row['sha256']), 'Invalid manifest row')
    return sorted(rows, key=lambda r: r['file'])


def source_tokens(data):
    """Lexical audit only. Strip comments/strings, retaining string placeholders.

    GB18030 is decoded strictly before tokenizing, so a multibyte trailing byte
    cannot be mistaken for an ASCII quote/backslash. No syntax validity claim.
    """
    text = data.decode('gb18030')
    tokens, pos = [], 0
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        comment = text.startswith('--', pos)
        begin = pos + 2 if comment else pos
        long = re.match(r'\[(=*)\[', text[begin:])
        if long:
            end = text.find(']' + long[1] + ']', begin + len(long[0]))
            require(end >= 0, 'Unterminated long string/comment')
            if not comment:
                tokens.append('<string>')
            pos = end + 2 + len(long[1])
        elif comment:
            end = text.find('\n', begin)
            pos = len(text) if end < 0 else end + 1
        elif text[pos] in ('"', "'"):
            quote = text[pos]
            pos += 1
            while pos < len(text) and text[pos] != quote:
                pos += 2 if text[pos] == '\\' else 1
            require(pos < len(text), 'Unterminated string')
            pos += 1
            tokens.append('<string>')
        else:
            match = re.match(r'[A-Za-z_][A-Za-z_0-9]*|==|~=|<=|>=|\.\.', text[pos:])
            value = match[0] if match else text[pos]
            tokens.append(value)
            pos += len(value)
    return tokens


def inspect_source(data):
    tokens = source_tokens(data)
    sites = []
    for index, token in enumerate(tokens):
        if token == TARGET and ((index and tokens[index - 1] == 'function')
                                or tokens[index + 1:index + 2] == ['=']):
            # A lexical candidate may be local/shadowed; do not call it a proven global.
            sites.append({'token': index, 'kind': 'source_binding_candidate'})
    return dict(kind='source_lexical_only', explicit_bindings=sites,
                dynamic_names=sorted(set(tokens) & DYNAMIC),
                table_write_analysis='not_parsed', target_literal=data.count(TARGET.encode()),
                prototype_count=0, settable_count=None)


def inspect_bytecode(data):
    reader = Lua51Reader(data)
    top = reader.prototype()
    require(reader.pos == len(data), 'Trailing bytecode data')
    sites, dynamic, stores = [], set(), 0
    prototypes = 0

    def visit(proto):
        nonlocal stores, prototypes
        prototypes += 1
        for pc, word in enumerate(proto['code'], 1):
            op, bx = word & 63, word >> 14
            require(op < 38, 'Unknown Lua opcode')
            if op in (1, 5, 7):
                require(bx < len(proto['constants']), 'Invalid constant reference')
            if op in (5, 7):
                name = proto['constants'][bx]
                require(isinstance(name, str), 'Invalid global name')
                if name in DYNAMIC:
                    dynamic.add(name)
                if op == 7 and name == TARGET:
                    sites.append(dict(prototype_offset=proto['offset'], pc=pc,
                                      kind='SETGLOBAL'))
            if op == 9:
                stores += 1
        for child in proto['children']:
            visit(child)
    visit(top)
    return dict(kind='lua51_bytecode', explicit_bindings=sites, dynamic_names=sorted(dynamic),
                settable_count=stores, prototype_count=prototypes,
                target_literal=data.count(TARGET.encode()))


def audit():
    rows, files = reference_files(), []
    # Exact manifest members only. No glob, traversal, fallback or directory discovery.
    for row in rows:
        path = SCRIPT_ROOT / row['file']
        require(not any(p.is_symlink() for p in (path, *path.parents)), 'Symlink refused')
        data = path.read_bytes()
        require(hashlib.sha256(data).hexdigest() == row['sha256'], 'Script hash differs')
        if data.startswith(HEADER):
            parsed = inspect_bytecode(data)
        else:
            require(not data.startswith(b'\x1bLua'), 'Unsupported Lua bytecode ABI')
            parsed = inspect_source(data)
        files.append(dict(row, **parsed))
    bindings = [dict(file=f['file'], **site) for f in files for site in f['explicit_bindings']]
    unique = (len(bindings) == 1 and bindings[0]['file'] == TARGET_FILE
              and bindings[0]['kind'] == 'SETGLOBAL'
              and next(f['sha256'] for f in files if f['file'] == TARGET_FILE) == TARGET_SHA)
    return dict(tool='T211-static', read_only=True, manifest_sha256=REFERENCE,
                manifest_file_sha256=MANIFEST_FILE_SHA, files=files,
                kinds=dict(collections.Counter(f['kind'] for f in files)),
                explicit_bindings=bindings, unique_explicit_binding=unique,
                dynamic_names=sorted({name for f in files for name in f['dynamic_names']}),
                dynamic_override_excluded=False, vm_binding_verified=False,
                choice1_enabled=False, choice2_enabled=False,
                limits=['Source files receive lexical analysis, not compilation or scope resolution.',
                        'SETTABLE counts do not resolve environment aliases or indirect writes.',
                        'Native callbacks, loader order, aliases and runtime mutations remain unproved.',
                        'Choice1 has no audited asset effects but writes Lua globals name and req.',
                        'Manifest equality proves current file bytes only, never loaded Lua globals.'])


def main():
    try:
        result = audit()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result['unique_explicit_binding'] else 1
    except Exception:
        print(json.dumps({'tool': 'T211-static', 'status': 'refused', 'error': 'static_audit_failed'}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
