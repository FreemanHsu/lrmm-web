"""Report candidate kill-counter evidence from the local S0-D indexes. No live I/O."""
from collections import Counter
import csv
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1] / 'research/s0/d'
TITLE = re.compile('击杀|消灭|打倒|击败|猎杀|击退|杀死|怪物|狩猎|打败|讨伐|战斗|杀掉|打怪')
# Split CamelCase to distinguish Kill from Skill.
ACTION = re.compile(r'\b(kill|kills|slay|hunt|death|defeat|monster|mob)\b', re.I)


def rows(table):
    with (ROOT / (table+'.tsv')).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def review():
    quests = rows('quests')
    calls = rows('calls')
    dynamic = rows('dynamic')
    print('Index only. Neither a kill nor a drop implies a quest increment.')
    print('Quests',len(quests),dict(Counter(q['status'] for q in quests)))
    print('Named APIs to inspect:')
    for api in rows('interfaces'):
        name = re.sub(r'(?<=[a-z])(?=[A-Z])',' ',api['api']).replace('_',' ')
        if ACTION.search(name):
            print(api['api'],api['category'])
    for q in quests:
        if not TITLE.search(q['title']):
            continue
        end = set(filter(None,q['end'].split(',')))
        end.update(r['id'] for r in dynamic if r['api']=='EndQuest'
                   and q['id'] in r['candidates'].split(','))
        print(q['id'],q['title'],q['status'],','.join(sorted(end)) or 'no indexed end')
        for location in sorted(end):
            fn,stop = location.split('@')
            # Proximity is for review only. It does not establish branch reachability.
            for call in calls:
                if call['function']!=fn:
                    continue
                for pc in map(int,call['positions'].split(',')):
                    if -25<=pc-int(stop)<=10:
                        print(' ',pc,call['api'],call['args'])


if __name__=='__main__':
    review()
