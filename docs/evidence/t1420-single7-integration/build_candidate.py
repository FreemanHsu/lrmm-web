from pathlib import Path
import difflib,hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1420'
p=ROOT/'tests/browser/counter_learning_assets.py';old=p.read_text();s=old
s=s.replace('T1357 single skill3 learning:', 'T1420 explicit single skill3/7 learning:')
s=s.replace('def entry(state, rows, learned=False, moves=()):\n    current(state);', 'def entry(state, rows, learned=False, moves=(), *, skill=3):\n    added = learned_skill(skill)\n    current(state);')
s=s.replace('if learned: skills.append(NEW_SKILL)', 'if learned: skills.append(added)')
s=s.replace('def learning_proof(before, after, body, rows):\n    current(before);', 'def learning_proof(before, after, body, rows, *, skill=3):\n    learned_skill(skill)\n    current(before);')
s=s.replace("'Current skill3 candidate required'", "'Current selected skill candidate required'")
s=s.replace("equal(candidate['skill'],3)","equal(candidate['skill'],skill)")
s=s.replace("'Exact current skill3 request required'", "'Exact current selected skill request required'")
s=s.replace("SkillLearningIntent(body['request_id'],3,body['expected'],profile(3),sequence=0)","SkillLearningIntent(body['request_id'],skill,body['expected'],profile(skill),sequence=0)")
s=s.replace('def __init__(self, state, rows):\n        self.initial', 'def __init__(self, state, rows, *, skill=3):\n        learned_skill(skill); self.skill = skill\n        self.initial')
s=s.replace("r['skill'] == 3 for r in state['world']['skills']", "r['skill'] == self.skill for r in state['world']['skills']")
s=s.replace("'Fresh unlearned3 and sufficient GP required'", "'Fresh unlearned selected skill and sufficient GP required'")
s=s.replace('self.fresh = entry(state,rows)', 'self.fresh = entry(state,rows,skill=self.skill)')
s=s.replace("self.receipt['body'],rows)","self.receipt['body'],rows,skill=self.skill)")
s=s.replace('learned=bool(self.receipt) and same,moves=moves)', 'learned=bool(self.receipt) and same,moves=moves,skill=self.skill)')
s=s.replace("expected['skills'].append(NEW_SKILL)","expected['skills'].append(learned_skill(self.skill))")
s=s.replace('\ndef clock(value):', '''\ndef learned_skill(skill):
    require(type(skill) is int and skill in (3, 7), 'Only explicit single skill3/7 permitted')
    return dict(skill=skill, level=0, allocated_sp=0)


def clock(value):''')
(OUT/'counter_learning_assets.py').write_text(s)
(OUT/'counter_learning_assets.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/tests/browser/counter_learning_assets.py',tofile='b/tests/browser/counter_learning_assets.py')))
(OUT/'base-source.json').write_text(json.dumps({'base_commit':'d7afe983dae4c9f1fbd204ce8a56c7fce32791aa','path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()},indent=2)+'\n')
