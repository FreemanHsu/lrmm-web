"""Select a cache comparison pair without changing the sealed main.py sampler."""
import argparse
import json
import os
from pathlib import Path
import traceback

from .. import compare
from . import main as probe


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('name',choices=compare.INSTALLATIONS,nargs='?')
    action.add_argument('--compare',nargs=2,type=Path)
    parser.add_argument('--candidate',choices=compare.CANDIDATES)
    args=parser.parse_args()
    if bool(args.compare)!=bool(args.candidate):
        parser.error('--compare and --candidate must be used together')
    if not __debug__ or Path.cwd()!=probe.lab.ROOT:
        parser.error('run from client-11 worktree with assertions enabled')
    for k in list(os.environ):
        if k.startswith(('PG','DEBUG','PWDEBUG','S1_','LRMM_')):
            del os.environ[k]
    if args.name:
        probe.collect(args.name)
        return
    a,x=probe.replay(args.compare[0],'base2')
    b,y=probe.replay(args.compare[1],args.candidate)
    probe.same_machine(a,b)
    assert a['system_id']!=b['system_id']
    print(json.dumps(dict(chrome=a['chrome'],baseline=x,candidate=y),indent=2))


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        for frame in traceback.extract_tb(error.__traceback__):
            if frame.filename.startswith(str(probe.lab.ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(error).__name__) from None
