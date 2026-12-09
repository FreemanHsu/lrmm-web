"""Selected economic-save gate; synthetic cases are not live evidence."""
import _paths
from copy import deepcopy
import sys,unittest
sys.path.insert(0,str(_paths.ROOT/'tools'))
from check_return_scroll_save import expected,matching,QUERY


def report(count=99):
    item=dict(slot=1,item=8593,count=count,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
    after=None if count==1 else dict(item,count=count-1)
    def state(value,epoch):
        return dict(ready=True,phase='online',epoch=epoch,world=dict(player=dict(name='1707120702',type=0,gold=771112),inventory=dict(pocket={}if value is None else {'1':value},equipment={})))
    states={'before_use':state(item,1),'use_result':state(after,2),'recovered':state(after,3),'relogged':state(after,5),'final_assets':state(after,5)}
    return dict(status='observed_confirmed_requires_root_asset_review',actual_game_server=True,synthetic_events=False,ended_offline=True,normal_close_verified=True,source_hashes_stable=True,errors=[],steps=[dict(step=k,state=deepcopy(v))for k,v in states.items()],use_receipt=dict(kind='use_return_scroll',status='confirmed',character='1707120702',epoch=1,source_slot=1,item=item,expected_after={'source':after},observed=dict(transition=True,entry_inventory=True),to={'epoch':2}),requests=[dict(path='/api/inventory/use-return-scroll')],terminal_state=dict(phase='offline',world=None,connected=False,transport=dict(zone_connections=0,last_close=dict(complete=True))))


class ReturnSaveTests(unittest.TestCase):
    def test_partial_and_last_count(self):
        self.assertEqual(expected(report()),[1,2,0,771112,1,1,8593,98,0,0,0,0,0,1,98])
        self.assertEqual(expected(report(1)),[1,2,0,771112,1,0]+[-1]*7+[0,0])
    def test_terminal_unknown_and_synthetic_never_accept(self):
        for field,value in [('status','failed'),('actual_game_server',False),('synthetic_events',True),('ended_offline',False),('source_hashes_stable',False)]:
            r=report();r[field]=value
            with self.assertRaises(ValueError):expected(r)
        for field,value in [('status','unconfirmed'),('prior_session',True),('source_slot',2)]:
            r=report();r['use_receipt'][field]=value
            with self.assertRaises(ValueError):expected(r)
    def test_changed_poststate_gold_duplicate_or_missing_recovery_reject(self):
        for label in ('use_result','recovered','relogged','final_assets'):
            for mutate in (lambda w:w['player'].update(gold=1),lambda w:w['inventory']['pocket']['1'].update(count=97)):
                r=report();w=next(x['state']['world']for x in r['steps']if x['step']==label);mutate(w)
                with self.assertRaises(ValueError):expected(r)
        r=report();r['requests']*=2
        with self.assertRaises(ValueError):expected(r)
    def test_only_strict_complete_selected_row(self):
        want=expected(report());self.assertTrue(matching([want],want))
        for bad in ([],[want,want],[want[:-1]],[[True]+want[1:]],tuple([want])):self.assertFalse(matching(bad,want))
        self.assertEqual(QUERY.count(';'),1)
        for token in ('h.id_idx=1','h.hero_order=2','i.socket_num=1','i.item_idx=8593','LIMIT 2'):self.assertIn(token,QUERY)

if __name__=='__main__':unittest.main()
