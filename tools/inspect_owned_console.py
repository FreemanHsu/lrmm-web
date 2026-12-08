"""Reuse the bounded prompt classifier for a recorded root-owned console lease.
No credentials or SQL; optional exit only with a prior and fresh shell prompt.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lease',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--close-owned-shell',action='store_true');p.add_argument('--prior-prompt',type=Path)
    a=p.parse_args();lease=json.loads(a.lease.read_text());out=a.output.resolve()
    if lease.get('holder')!='root' or lease.get('state')!='held' or not out.is_relative_to(ROOT/'var') or out.exists():p.error('Held root lease and fresh private output required')
    if a.close_owned_shell:
        if not a.prior_prompt:p.error('Prior shell classification required')
        old=json.loads(a.prior_prompt.read_text())
        if old['lease_sha256']!=hashlib.sha256(a.lease.read_bytes()).hexdigest() or old['prompt']['prompt_kind']!='shell':p.error('Matching owned shell evidence required')
    source=ROOT/'tools/inspect_reward_console.py'
    tree=ast.parse(source.read_text());remote=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='REMOTE' for t in n.targets))
    result=subprocess.run(['ssh','-o','BatchMode=yes','mini','python3','-'],input=remote.replace('CLOSE_OWNED',str(a.close_owned_shell)),text=True,capture_output=True,timeout=15)
    if result.returncode or len(result.stdout)>1024:raise RuntimeError('Bounded classifier failed; console text suppressed')
    prompt=json.loads(result.stdout)
    report=dict(prompt=prompt,lease_sha256=hashlib.sha256(a.lease.read_bytes()).hexdigest(),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),raw_console_retained=False)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(prompt))


if __name__=='__main__':main()
