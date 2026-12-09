'use strict';
const fs=require('node:fs');
const dir='/Users/jun/Repos/lrmm-web/tests/js';
let fixture=fs.readFileSync(dir+'/test_pet_positive_other_ui.js','utf8').split('const tests=[],test=')[0];
fixture=fixture.replace('epoch:3,generation:1','epoch:s.epoch,generation:1');
const checks=String.raw`
return (async()=>{
 const data=JSON.parse(fs.readFileSync('/tmp/t1089-integration-review/backend-shapes.json','utf8'));
 function current(){
  const x=choose(setup(copy(data.state)));
  x.live.motion=new Map(Object.entries(data.motion).map(([key,value])=>[Number(key),{...value,slot:Number(key)}]));
  assert.equal(x.ui.select(),true);
  assert.deepEqual(copy(x.ui.preview.target),data.pending.target);
  return x;
 }
 let x=current();x.ui.world.pets['0:1'].stats[11]++;
 assert.equal(x.ui.previewValid(),true);
 let promise=x.ui.confirm(),request=x.calls[0];
 const pending={...copy(data.pending),request_id:request.body.request_id};
 const success={...copy(data.success),request_id:request.body.request_id};
 assert.deepEqual(request.body.caster,data.pending.caster);assert.deepEqual(request.body.target,data.pending.target);
 x.event(pending);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.operation.mp_observed,false);
 x.event(success);request.resolve({});await promise;
 assert.equal(x.ui.operation.status,'result_observed');assert.equal(x.ui.operation.effect_observed,false);
 console.log('PASS actual backend third capability/6-field target and pending/success receipts round-trip through current UI');
 x=current();promise=x.ui.confirm();request=x.calls[0];x.event({...copy(data.pending),request_id:request.body.request_id});
 x.ui.world.pets['0:1'].generation++;
 x.event({...copy(data.success),request_id:request.body.request_id});assert.equal(x.ui.operation.status,'pending');
 x.event({...copy(data.pending),request_id:request.body.request_id,status:'unconfirmed'});
 assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.refreshes,1);
 x.event({...copy(data.success),request_id:request.body.request_id});assert.equal(x.ui.operation.status,'unconfirmed');
 request.resolve({});await promise;assert.equal(x.calls.length,1);
 console.log('PASS replacement rejects old target success; matching unconfirmed stays locked and refreshes once');
})()
`;
new Function('require','__dirname',fixture+checks)(require,dir).catch(error=>{console.error(error);process.exitCode=1});
