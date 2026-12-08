#!/usr/bin/env python3
"""T700 offline verification; reads archives/originals, never executes Lua/SQL."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'gateway'), str(ROOT/'tools')]
from skill_learning_family import original_profile, profile_for_path

ARCHIVE = ROOT/'docs/evidence/t700-skill-learning-family.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(full_source=False, script_file=None):
    a = json.loads(ARCHIVE.read_text())
    for path, digest in a['references'].items():
        require(sha((ROOT/path).read_bytes()) == digest, 'Reference drift: '+path)
    for w in a['code'] + a['script']['windows']:
        require(sha(bytes.fromhex(w['hex'])) == w['sha256'], 'Window integrity')
    schema = bytes.fromhex(a['schema']['hex'])
    require(sha(schema) == a['schema']['window_sha256'], 'Schema integrity')
    names = schema[13*17:].split(b'\xff')[1:-1]
    require(names[10:] == [b'rquireUpdateType', b'learningGold', b'learningSP'], 'Column names')
    require([schema[i*17+13] for i in (0,10,11,12)] == [1,1,3,2], 'Column types')
    require([schema[i*17+8] for i in (0,10,11,12)] == [10,10,26,18], 'Unsigned widths')
    constants = a['script']['constants']
    words = {}
    for w in a['script']['windows']:
        raw = bytes.fromhex(w['hex'])
        require(len(raw) == 4*(w['last_pc']-w['first_pc']+1), 'Lua window length')
        words.update(zip(range(w['first_pc'],w['last_pc']+1), struct.unpack('<'+'I'*(len(raw)//4),raw)))
    def instruction(pc):
        w=words[pc]
        return w&63, (w>>6)&255, w>>23, (w>>14)&511
    def load(pc, value):
        require(instruction(pc)[0] == 1 and constants[words[pc]>>14] == value, 'LOADK at '+str(pc))
    def settable(pc, register, key, value):
        op,reg,b,c=instruction(pc)
        require((op,reg)==(9,register) and b>=256 and c>=256
                and constants[b-256]==key and constants[c-256]==value, 'Entry SETTABLE')
    for p,row,start in zip(map(original_profile,(1,2,3,7)), a['skill_property'], (2,8,14,38)):
        require(p.skill == row['skill'], 'Candidate ordering')
        raw=bytes.fromhex(row['hex'])
        require(len(raw)==44 and raw[:6]==bytes.fromhex('030027019202'), 'Exact compressed template')
        require(raw[6]==p.skill and raw[7]==9 and raw[8:17].decode()==p.name
                and raw[17]==raw[26]==8 and raw[43]==0, 'Property identity/layout')
        require(int.from_bytes(raw[39:43],'little')==p.learning_gold, 'Original gold')
        settable(start+1,3,'name',p.name)
        settable(start+2,3,'id',p.skill)
        settable(start+3,3,'price',p.learning_gold)
        op,reg,b,c=instruction(start+5)
        require((op,reg,c)==(9,2,3) and constants[b-256]==p.path[3], 'Selector entry')
        require(profile_for_path(p.path)==p, 'Profile menu')
    for pc,value in ((101,53),(127,72),(129,73),(131,74),
                     (173,82),(175,84),(177,88),(209,83),(264,121),(301,201),(303,202)):
        # Root and category offsets below are decoded from pinned bytecode.
        load(pc,value)
    require(instruction(254)==(8,3,1,0), 'nowskill assignment')
    require(instruction(312)[0]==5 and constants[words[312]>>14]=='LearnSkill'
            and instruction(313)==(0,4,0,0) and instruction(314)==(4,5,1,0)
            and instruction(315)==(6,5,2,5) and instruction(316)==(6,5,5,259)
            and constants[3]=='id' and instruction(317)==(28,3,3,2), 'Shared LearnSkill arguments')
    # Preserve the original return-page discrepancy; do not infer category from it.
    for pc,value in ((239,72),(248,73),(251,74)):
        load(pc,value)
    expected=[dict(skill=p.skill,name=p.name,path=list(p.path),configuration=p.configuration())
              for p in map(original_profile,(1,2,3,7))]
    require(a['candidates']==expected, 'Candidate archive drift')
    old=json.loads((ROOT/'docs/evidence/t420-first-skill-configuration-01.json').read_text())
    require(all(old['configuration'].get(k)==v for k,v in original_profile(1).session_parameters().items()),
            'Skill1 reference configuration')
    if full_source:
        from research_inventory import SERVER, HASHES, virtual_read
        from research_skill_basics import static_files
        from research_npc_dialog import Lua51Reader
        from research_hp_item import RawExt
        from research_basic_shop import static_member
        server=SERVER.read_bytes()
        require(sha(server)==a['server_sha256']==HASHES['server'], 'ELF fingerprint')
        for w in a['code']:
            raw=bytes.fromhex(w['hex'])
            require(virtual_read(server,int(w['va'],16),len(raw))==raw, 'Original code window')
        image=Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
        tables=static_files(image)
        for name,digest in a['table_sha256'].items():
            require(sha(tables[name])==digest, 'Original table fingerprint')
        for row in a['skill_property']:
            raw=bytes.fromhex(row['hex']); at=row['offset']
            require(tables['s_SkillProperty.MYD'][at:at+len(raw)]==raw, 'Original property block')
        at=a['schema']['offset']
        require(tables['s_SkillProperty.frm'][at:at+len(schema)]==schema, 'Original schema')
        fs=RawExt(image)
        try:
            npc=static_member(fs,'s_npc.MYD'); raw=bytes.fromhex(a['npc']['hex']); at=a['npc']['offset']
            require(sha(npc)==a['npc']['table_sha256'] and npc[at:at+len(raw)]==raw, 'Original NPC identity')
        finally:
            fs.f.close()
        raw=Path(script_file or a['script']['path']).read_bytes()
        require(sha(raw)==a['script']['sha256'], 'Original Lua fingerprint')
        reader=Lua51Reader(raw); top=reader.prototype(); fun=top['children'][0]
        require(reader.pos==len(raw) and top['code']==a['script']['top_code']
                and top['constants']==a['script']['top_constants'], 'Original NPC binding')
        require(fun['offset']==182 and fun['constants']==constants
                and sha(struct.pack('<375I',*fun['code']))==a['script']['code_sha256'], 'Original NPC function')
        require(all(fun['code'][pc-1]==w for pc,w in words.items()), 'Original Lua windows')
    return dict(candidates=4,code_windows=2,lua_windows=9,
                original_sources_verified=full_source,current_configuration_verified=False,
                live_learning_verified=False)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source',action='store_true')
    parser.add_argument('--script-file',type=Path,help='Optional relocated original Lua; SHA must match')
    args=parser.parse_args()
    if args.script_file and not args.full_source:
        parser.error('--script-file requires --full-source')
    print(json.dumps(verify(args.full_source,args.script_file),sort_keys=True))
