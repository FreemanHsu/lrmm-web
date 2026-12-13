"""Compare a normalized offline behavior capture with five historical observations."""
import argparse
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
POLICY = 'q1-text-v1'
ALLOWED = ('quest-1','events',1,'promised_gp')


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate field: ' + key)
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError('not JSON: ' + value)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique_fields,
                      parse_constant=reject_constant)


def compare(candidate, policy=None):
    """Exact structural comparison. Renaming is bijective within each case and namespace."""
    if policy not in (None, POLICY):
        raise ValueError('unknown policy')
    expected = load(HERE/'historical.json')
    unexpected, planned = [], []
    bindings = {}

    def mismatch(path, reason):
        unexpected.append({'path':'/'.join(map(str,path)), 'reason':reason})

    def ref(path, left, right):
        field = path[-1]
        if field in ('actor_ref','target_ref'):
            if not re.fullmatch('[0-9]+:[0-9]+',right) or left.split(':')[0]!=right.split(':')[0]:
                mismatch(path,'entity type or identifier')
                return
            group = 'entity'
        else:
            if right < 0:
                mismatch(path,'negative identifier')
                return
            group = field
        direct, reverse = bindings.setdefault((path[0],group), ({},{}))
        if direct.setdefault(left,right)!=right or reverse.setdefault(right,left)!=left:
            mismatch(path,'inconsistent or merged reference')

    def walk(path,left,right):
        if type(left) is not type(right):
            mismatch(path,'type')
        elif isinstance(left,dict):
            for key in sorted(left.keys() | right.keys()):
                child = path+(key,)
                if key not in left or key not in right:
                    mismatch(child,'unexpected field' if key in right else 'missing field')
                else:
                    walk(child,left[key],right[key])
        elif isinstance(left,list):
            if len(left)!=len(right):
                mismatch(path,f'length {len(left)} -> {len(right)}')
            for i,(a,b) in enumerate(zip(left,right)):
                walk(path+(i,),a,b)
        elif path[-1] in ('actor_ref','target_ref','session_ref','drop_ref'):
            ref(path,left,right)
        elif left!=right:
            if policy==POLICY and path==ALLOWED and left==3000 and right==0:
                planned.append({'path':'/'.join(map(str,path)), 'policy':policy, 'old':left, 'new':right})
            else:
                mismatch(path,'value')
    walk((),expected,candidate)
    return dict(status='fail' if unexpected else 'expected_difference' if planned else 'match',
                expected_differences=planned, unexpected=unexpected)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('candidate',type=Path)
    ap.add_argument('--policy',choices=[POLICY])
    args = ap.parse_args()
    try:
        result = compare(load(args.candidate),args.policy)
    except (ValueError,OSError) as error:
        ap.error(str(error))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return int(bool(result['unexpected']))


if __name__=='__main__':
    raise SystemExit(main())
