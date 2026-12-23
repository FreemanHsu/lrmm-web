const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/observe.js','utf8');
const start='() => ('+source+')()';

function sample(bad){
  let fn,level=1,xp='累计经验 0 / 10',calls=0;
  class CanvasRenderingContext2D {
    constructor(){this.canvas={id:'world'};this.fillStyle='green'}
    fillText(){calls++}
  }
  const original=CanvasRenderingContext2D.prototype.fillText;
  const node=textContent=>({textContent});
  const doc={
    querySelector:key=>key==='#battle-hud .party-card' ?
      {querySelector:k=>node(k==='strong'?(bad?'?':'甲 Lv.'+level):'HP 10 / 10')}:null,
    getElementById:key=>node(key==='game-xp'?xp:'')
  };
  const page=vm.createContext({document:doc,CanvasRenderingContext2D,
    requestAnimationFrame:f=>{fn=f;return 1},
    cancelAnimationFrame:id=>{assert.equal(id,1);fn=null}});
  const handle=vm.runInContext('('+start+')()',page);
  const isolated=vm.createContext({handle});
  assert.equal(vm.runInContext('handle.status().frames',isolated),0);
  fn(100);
  if(bad){
    assert.equal(handle.status().firstError,'level');
    assert.equal(handle.finish().errors,1);
  }else{
    assert.equal(handle.status().events,1);
    const ctx=new CanvasRenderingContext2D();
    ctx.fillText('普通标签',0,0);
    ctx.fillText('-12',2,3);
    level=2;xp='累计经验 12 / 20';
    fn(200);
    const result=vm.runInContext('handle.finish()',isolated);
    assert.equal(result.errors,0);
    assert.equal(calls,2);
    assert.equal(result.frames[1].numeric.length,1);
    assert.equal(result.events[1].level,2);
    assert.equal(result.events[1].xp,12);
  }
  assert.equal(fn,null);
  assert.equal(CanvasRenderingContext2D.prototype.fillText,original);
}
sample(false);
sample(true);
