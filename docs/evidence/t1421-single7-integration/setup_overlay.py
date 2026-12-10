from pathlib import Path
import hashlib,json
p=Path(__file__).resolve().parent
source=p.parent/'t1420/counter_learning_assets.py'
data=source.read_bytes();expected='027092d0c4229599c5d59af9099c7e9402b130ea8ebb1f3e3170b335b122d4a2'
assert hashlib.sha256(data).hexdigest()==expected
(p/'dependency').mkdir(exist_ok=True);(p/'dependency/counter_learning_assets.py').write_bytes(data)
(p/'dependency.json').write_text(json.dumps({'tests/browser/counter_learning_assets.py':dict(copy='dependency/counter_learning_assets.py',sha256=expected)},indent=2)+'\n')
f=p/'test_learning_playable_live_driver.py';s=f.read_text();start=s.index('class SevenLearningFlowTests')
prefix=s[:start];tail=s[start:]
tail=tail.replace('fixture.prepare(skill=7)','self_test.prepare7(fixture)').replace('fixture.learned(self.s,self.rows,skill=7)','self_test.learned7(fixture,self.s,self.rows)')
tail=tail.replace('        from contextlib import ExitStack\n','        self_test=self\n')
helper='''    @staticmethod
    def prepare7(fixture):
        s,rows=fixture.prepare();s['skill_learning']['candidate']['skill']=7;return s,rows

    @staticmethod
    def learned7(fixture,before,rows):
        # Synthetic wire evidence, actual production intent and archived complete entry.
        import counter_learning_assets as assets
        s=deepcopy(before);rows=deepcopy(rows)
        body={k:deepcopy(v)for k,v in before['skill_learning']['candidate'].items()if k!='cost'}
        body['request_id']='synthetic-seven'
        model=fixture.SkillLearningIntent(body['request_id'],7,body['expected'],assets.profile(7),sequence=0)
        packets=[b'\\x46'+struct.pack('<H',s['world']['skill_points']),b'\\xbe'+struct.pack('<I',s['world']['player']['gold']-4000),b'\\x49\\x07\\x00\\x00\\x00'+bytes(4),b'\\xa7\\x02\\x00\\x01\\x00\\x00learned\\x00']
        for seq,b in enumerate(packets,1):fixture.append(s,rows,b);model.observe(b,sequence=seq)
        s['world']['player']['gold']-=4000;s['world']['skills'].append(dict(skill=7,level=0,allocated_sp=0))
        s['skill_learning']=dict(candidate=None,operation=dict(model.public(),epoch=s['epoch'],npc_key=body['npc_key'],revision=body['revision']))
        s['npc_session']['dialog']=dict(assets.npc_dialog(packets[-1]),resource=267,revision=6,request_id=body['request_id'])
        s['packet_counts']['zone:send:166']=s['packet_counts'].get('zone:send:166',0)+1
        return s,body,rows

'''
tail=tail.replace('class SevenLearningFlowTests(unittest.TestCase):\n','class SevenLearningFlowTests(unittest.TestCase):\n'+helper)
f.write_text(prefix+tail)
