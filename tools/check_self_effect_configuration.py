"""One fixed SELECT for the 24 original self timed-effect skill configurations.
Root-owned existing private console; no gameplay, credentials output or DB writes.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from skill_family_profiles import original_profile, classify_configuration
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query

DATA = ('skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime')
PROP = ('skillIndex','targetRangeClass','positiveEffect','effectIndex','effectingStat')
STRINGS = ('targetClass','pkTargetClass')
KEYS = [(skill, level) for skill, maximum in ((1,7),(2,7),(3,5),(7,5)) for level in range(1,maximum+1)]
projection = ['COALESCE(d.'+k+',-1)' for k in DATA] + ['COALESCE(p.'+k+',-1)' for k in PROP]
for name in STRINGS:
    projection += ['COALESCE(LENGTH(p.'+name+'),-1)']
    projection += ['COALESCE(ASCII(SUBSTRING(CAST(p.'+name+' AS BINARY),'+str(i)+',1)),-1)' for i in range(1,9)]
projection += ['(SELECT COUNT(*) FROM S_Data.s_SkillData dc WHERE dc.skill_index=d.skill_index AND dc.level=d.level)',
               '(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=p.skillIndex)']
QUERY = ('SELECT '+','.join(projection)+' FROM S_Data.s_SkillData d JOIN S_Data.s_SkillProperty p ON p.skillIndex=d.skill_index '
         'WHERE ((d.skill_index IN (1,2) AND d.level BETWEEN 1 AND 7) OR (d.skill_index IN (3,7) AND d.level BETWEEN 1 AND 5)) '
         'ORDER BY d.skill_index,d.level LIMIT 25;')


def compare(rows):
    if type(rows) is not list or len(rows) != 24 or any(type(r) is not list or len(r) != 33 or any(type(v) is not int for v in r) for r in rows):
        raise ValueError('Exactly 24 complete numeric configuration rows required')
    if sorted(tuple(r[:2]) for r in rows) != KEYS:
        raise ValueError('Missing, duplicate or unexpected skill/level')
    result = []
    for row in rows:
        data, prop = dict(zip(DATA, row[:8])), dict(zip(PROP, row[8:13]))
        for i, name in enumerate(STRINGS):
            size, *codes = row[13+9*i:22+9*i]
            if not 1 <= size <= 8 or any(not 32 <= v <= 126 for v in codes[:size]) or any(v != 0 for v in codes[size:]):
                raise ValueError('Invalid exact target mask bytes')
            prop[name] = bytes(codes[:size]).decode('ascii')
        profile = classify_configuration(data, prop, data_count=row[-2], property_count=row[-1])
        result.append(dict(skill=row[0], level=row[1], matches=profile is not None,
            skill_data=data, skill_property=prop, data_count=row[-2], property_count=row[-1]))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--setup-doc', required=True, type=Path); p.add_argument('--output', required=True, type=Path)
    args = p.parse_args(); out = args.output.resolve()
    if not out.is_relative_to(ROOT/'var') or out.exists(): p.error('Fresh output in repository var required')
    paths = ('tools/check_self_effect_configuration.py','tools/check_inventory_save.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','gateway/skill_family_profiles.py')
    hashes = {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}
    result = run_fixed_query(load_credentials(args.setup_doc), QUERY, allowed_queries=(QUERY,))
    # Always preserve the fixed nonsecret numeric result, even if comparison fails.
    report = dict(read_only=True, actual_game_server=False, query=QUERY, rows=result.get('tabular_rows',[]),
        observed_at_utc=datetime.now(timezone.utc).isoformat(), source_sha256=hashes,
        commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        console_logged_out=result['console_logged_out'], console_diagnostic=result.get('diagnostic'), limitations=['Configuration SELECT only, not server memory or actual skill use'])
    try:
        report['comparisons'] = compare(result.get('tabular_rows',[])); report['matches'] = all(r['matches'] for r in report['comparisons'])
    except ValueError as e: report.update(matches=False, comparison_error=str(e))
    assert hashes == {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'matches':report['matches'],'rows':len(result.get('tabular_rows',[])),'console_logged_out':report['console_logged_out']}))


if __name__ == '__main__': main()
