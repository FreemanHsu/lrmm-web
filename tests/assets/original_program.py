"""Read the S0-B reference image and verify the program digest before static checks."""
import _paths
import csv
import hashlib
import re
import subprocess
import sys

BASE = _paths.ROOT/'research/s0/b'
sys.path.insert(0,str(BASE))
from schema import IMAGE, read


def table(name):
    with (BASE/name).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream,delimiter='\t'))


def verified_bytes(name):
    program, = [r for r in table('programs.tsv') if r['id']==name and r['status']=='verified']
    raw = read('cat '+program['source'].split(':',1)[1])
    if hashlib.sha256(raw).hexdigest()!=program['sha256']:
        raise ValueError('Unrecognized snapshot')
    return raw


def code(name):
    raw = verified_bytes(name)
    asm = subprocess.check_output(['/usr/bin/objdump','-d','-C','--no-show-raw-insn','-'],
                                  input=raw).decode('ascii','replace')
    return {int(m[1],16):' '.join(m[2].split()) for m in
            re.finditer(r'^ +([a-f0-9]+):[ \t]+([^\n]+)',asm,re.M)}
