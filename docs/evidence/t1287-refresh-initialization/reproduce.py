"""T1287 bounded offline normal-page reload race; no game endpoint or transport."""
from pathlib import Path
import ast,hashlib,json,sys,types
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/browser'))
import offline_page as original
# Reuse the unchanged static/network isolation harness. Only redirect its fresh
# artifact directory under the task's exclusive var/t1287; no source file edit.
source=Path(original.__file__).read_text()
assert source.count("out.parent!=ROOT/'var'")==1
source=source.replace("out.parent!=ROOT/'var'", "out.parent!=ROOT/'var'/'t1287'",1)
harness=types.ModuleType('t1287_offline_page');harness.__file__=original.__file__
exec(compile(source,original.__file__,'exec'),harness.__dict__)
r=json.loads((ROOT/'var/t1279-prepared01/report.json').read_text())
state=next(x['state']for x in r['steps']if x['step']=='root_failed_current')
assert state['epoch']==824 and state['world']['inventory_operation']['status']=='confirmed'
checks={}
def verify(page,out,report):
    # All network constructors remain denied by offline_page.GUARD. This only
    # delays native Image onload, which production's async IIFE awaits.
    script=r'''(()=>{
 const NativeImage=window.Image;
 window.Image=function(...args){const image=new NativeImage(...args);let fn=null;
  Object.defineProperty(image,'onload',{configurable:true,get(){return fn},set(value){fn=value;image.addEventListener('load',event=>setTimeout(()=>value.call(image,event),700),{once:true})}});
  return image;
 };
 window.__t1287Sync={started:false,ready:false,error:null};
 const poll=setInterval(async()=>{
  if(!window.worldPreview?.live||!window.equipmentEnchantUI)return;
  clearInterval(poll);__t1287Sync.started=true;
  try{
   const live=worldPreview.live;live.close();
   const state=STATE;live.offset=state.bridge_ms-performance.now();
   await live.sync(state,live.generation);worldPreview.setPaused(true);__t1287Sync.ready=live.ready;
  }catch(e){__t1287Sync.error={name:e.name,message:e.message}}
 },10);
 })()'''.replace('STATE',json.dumps(state,ensure_ascii=False))
    page.add_init_script(script)
    page.reload(wait_until='domcontentloaded')
    try:
        page.wait_for_function('()=>worldPreview?.live?.ready&&window.equipmentEnchantUI',timeout=5000)
        checks['old_predicate']={'threw':False}
    except Exception as error:
        message=str(error)
        checks['old_predicate']={'threw':True,'python_type':type(error).__name__,
            'worldPreview_reference_error':'ReferenceError: worldPreview is not defined' in message,
            'safe_message':'ReferenceError: worldPreview is not defined' if 'ReferenceError: worldPreview is not defined' in message else 'other error (suppressed)'}
    try:
        page.wait_for_function('()=>window.worldPreview?.live?.ready&&window.equipmentEnchantUI',timeout=15000)
        checks['window_predicate']={'wait_succeeded':True}
    except Exception as error:
        checks['window_predicate']={'wait_succeeded':False,'python_type':type(error).__name__}
    checks['production_sync']=page.evaluate('()=>window.__t1287Sync')
    checks['state']=page.evaluate('()=>({epoch:window.worldPreview?.live?.epoch,ready:window.worldPreview?.live?.ready,status:window.equipmentEnchantUI?.operation?.status,item:window.equipmentEnchantUI?.operation?.material?.item})')
    checks['pageerrors']=list(report['errors'])
    checks['forbidden']=page.evaluate('__offlineForbidden')
    checks['expected_failure_reproduced']=checks['old_predicate'].get('worldPreview_reference_error')is True
    checks['pageerror_same_signature']=any('worldPreview is not defined' in x for x in report['errors'])
    (out/'diagnosis.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n')
    report['checks'].extend(['Original predicate evaluated during delayed production initialization','Window-qualified predicate evaluated against production live.sync of archived valid confirmed state'])
    assert checks['expected_failure_reproduced']and checks['window_predicate']['wait_succeeded']
    assert checks['production_sync']['ready']and checks['state']==dict(epoch=824,ready=True,status='confirmed',item=878)
    assert not checks['forbidden']
exitcode=harness.run_page('var/t1287/browser-02','browser-',('var/t1287/reproduce.py','var/t1279-prepared01/report.json'),verify)
# The reused harness intentionally records the expected pageerror as failed.
print(json.dumps(dict(harness_exit=exitcode,diagnosis=checks),ensure_ascii=False))
