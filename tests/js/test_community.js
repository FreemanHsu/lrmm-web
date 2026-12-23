const test=require('node:test'),assert=require('node:assert/strict');
const Community=require('../../web/src/social/community.js');
test('an old page, a previous entry and an earlier read cannot repaint a new identity',async()=>{
 const pages=[],pending=[];
 const client={connected:true,generation:1,request:(path,body)=>path==='social'?Promise.resolve(body):
  new Promise(resolve=>pending.push(resolve))};
 const panel=new Community({},client,()=>({show:page=>pages.push(page?.self??null)}));
 const state=name=>({epoch:1,entry_generation:1,ready:true,features:['social'],world:{player:{id:name,name}}});
 const flush=()=>new Promise(done=>setImmediate(done));
 panel.sync(state('A'));
 panel.sync(state('B'));
 pending[0]({self:'A'});
 await flush();
 assert.deepEqual(pages,[null,null]);
 const cmd=panel.command({action:'clear'});
 await flush();
 pending[2]({self:'B'});
 await cmd;
 pending[1]({self:'B'});
 await flush();
 assert.deepEqual(pages,[null,null,'B']);
 panel.sync({...state('B'),entry_generation:2});
 panel.sync(null);
 pending[3]({self:'B'});
 await flush();
 assert.deepEqual(pages,[null,null,'B',null,null]);
});
