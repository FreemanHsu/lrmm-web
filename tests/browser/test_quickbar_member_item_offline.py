"""Normal page F-key item route with synthetic authority; no game network."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import HISTORY,SETUP

SETUP_ITEMS=SETUP.replace('OFFLINE FIREBALL','OFFLINE QUICK ITEM').replace('1725','2051').replace('await __seedFire();', '''
 w.inventory_operation=null;w.inventory_previous=null;w.pet_operation=null;w.combat.target=null;
 w.inventory.pocket[79]={slot:79,item:3705,count:2,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 for(const [slot,row] of Object.entries(w.inventory.pocket))if(row.item===3705&&slot!=='79')delete w.inventory.pocket[slot];
 w.consumable_capabilities={profiles:[{profile_id:'ordinary-character-stat-zero-delay-v1',item:3705,name:'合成测试MP药',target:3,quantity:1,stat:'mp',stat_index:11,maximum_stat:'max_mp',amount:65535}]};
 w.pet_consumable_capabilities={profiles:[{profile_id:'ordinary-own-active-pet-stat-zero-delay-v1',item:3705,name:'合成测试MP药',target:'own_active_pet',quantity:1,stat:'mp',stat_index:11,maximum_stat:'max_mp',amount:65535}]};
 await __seedFire();''',1)

def verify(page,out,r):
 r.update(synthetic_authority=True,actual_game_server=False,limits=['Synthetic owner/pet item results only; no actual84/85/BD or persistence claim.'])
 state=next(q['state'] for q in json.loads((ROOT/HISTORY).read_text())['steps'] if q['step']=='recovered')
 def check(js,label):
  if not page.evaluate(js):
   r['failure_context']=page.evaluate("()=>({selection:memberSelectionUI.snapshot(),roster:worldPreview.memberContext(),note:document.getElementById('quickbar-status').textContent,itemNote:document.getElementById('inventory-status').textContent,calls:__calls.map(q=>({path:q.path,body:q.body})),directBusy:gameplay.statItemBusy,gate:quickbarIntegration.gate()})")
   raise AssertionError(label)
  r['checks'].append(label)
 def seed():
  page.evaluate(SETUP_ITEMS,state);page.wait_for_load_state('networkidle');page.evaluate('worldPreview.render();quickbarIntegration.paint()')
 def key(k):page.evaluate('document.activeElement?.blur()');page.keyboard.press(k)
 def bind():
  page.locator('#quickbar-source').select_option('item:3705:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click();page.locator('#quickbar-bind').blur()
 seed();bind();key('1')
 check("memberSelectionUI.snapshot().actors.length===1&&memberSelectionUI.snapshot().actors[0].slot===0",'normal digit selects sole owner')
 page.locator('[data-quickbar-slot="0"]').click();check('gameplay.inventorySelection?.source_slot===79&&__calls.length===0','pointer previews item with zero request')
 page.locator('#inventory-cancel').click();check('!gameplay.inventorySelection&&__calls.length===0','normal cancel zero request')
 key('F1');check("__calls.length===1&&__calls[0].path==='/api/inventory/use-stat'&&__calls[0].body.source_slot===79&&gameplay.statItemBusy",'normal F1 submits one current owner item through production sender')
 check('worldPreview.liveWorld.inventory.pocket[79].count===2&&worldPreview.liveWorld.player.stats[11]===130','no optimistic inventory or MP')
 page.evaluate("async()=>{__calls[0].resolve({status:'pending',request_id:__calls[0].body.request_id});await Promise.resolve();await Promise.resolve()}");page.wait_for_function('!gameplay.busy')
 key('F1');check('__calls.length===1&&gameplay.statItemBusy','HTTP before SSE preserves local unresolved lock')
 page.evaluate("""async()=>{const q=__calls[0].body;await __fireEvent({type:'inventory_delta',slot:79,item:{...q.expected,count:1}});await __fireEvent({type:'vitals',actor_kind:3,index:11,value:worldPreview.liveWorld.player.stats[13]});await __fireEvent({type:'inventory_operation',operation:{kind:'use_stat',request_id:q.request_id,source_slot:79,item:q.expected,profile_id:'ordinary-character-stat-zero-delay-v1',stat:'mp',stat_index:11,status:'confirmed',state_before:{before:130,maximum:worldPreview.liveWorld.player.stats[13],expected_after:worldPreview.liveWorld.player.stats[13]},observed:{source:true,stat:true,value:worldPreview.liveWorld.player.stats[13]}}})}""")
 check('!gameplay.statItemBusy&&__calls.length===1&&worldPreview.liveWorld.inventory.pocket[79].count===1','only current synthetic two-part authority releases local lock')
 page.locator('#bag-panel').screenshot(path=str(out/'owner-confirmed-synthetic.png'))
 seed();bind();key('Backquote');key('F1');check('__calls.length===0&&!gameplay.inventorySelection','multiple selected members do not default to owner')
 seed();bind();key('1');page.evaluate('memberSelectionUI.toggle(0)');key('F1');check('__calls.length===0&&!gameplay.inventorySelection','none remains zero request')
 seed();bind();key('2');key('F1')
 check("__calls.length===1&&__calls[0].path==='/api/inventory/use-pet-stat'&&__calls[0].body.target.slot===0&&__calls[0].body.target.generation===worldPreview.liveWorld.pets['0:0'].generation",'normal F1 maps member slot1 to current active pet0')
 key('F1');check('__calls.length===1&&petStatItemUI.busy','pet direct flight prevents repeated F')
 page.evaluate("async()=>{__calls[0].reject(Error('synthetic transport loss'));await Promise.resolve();await Promise.resolve()}");page.wait_for_function('__reads===1')
 key('F1');check('__calls.length===1&&petStatItemUI.busy','pet unknown remains owned without resend')
 page.locator('#quickbar').screenshot(path=str(out/'pet-unknown-synthetic.png'))
 seed();bind();key('1');page.locator('#quickbar-source').focus();page.keyboard.press('F1');check('__calls.length===0','editing focus does not consume F')
 page.locator('#quickbar-source').blur();page.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'F1',repeat:true,bubbles:true}))");check('__calls.length===0','repeated key event zero request')
 page.set_viewport_size({'width':430,'height':932});page.locator('#quickbar').screenshot(path=str(out/'quick-item-mobile-synthetic.png'))
 check("document.getElementById('quickbar').textContent.includes('满值仍消耗')",'normal pre-action help states consumption at full vitals')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1051-quick-item-browser-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py','web/quickbar-ui.js','web/quickbar-integration.js','web/member-selection-ui.js','web/gameplay-ui.js','web/pet-stat-item-ui.js','web/world-player.js'),verify))
