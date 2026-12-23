const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
test('canvas observation forwards exactly once and preserves thrown errors',()=>{
 const calls=[];
 class Canvas {
  constructor(){this.canvas={id:'world',width:800,height:600,dataset:{map:'003'}};}
  fillRect(...args){calls.push(args);return 71;}
  arc(...args){calls.push(args);}
  fillText(...args){calls.push(args);}
  drawImage(...args){if(args[0]===null)throw Error('source'); calls.push(args);}
 }
 const window={},document={hidden:false,querySelector(){return null;},getElementById(){
  return {dataset:{version:'8',casting:'fireball'},textContent:'施法中 · 火球术'};
 }};
 const init=vm.runInNewContext(fs.readFileSync(__dirname+'/observe.js','utf8'),
  {window,document,CanvasRenderingContext2D:Canvas,URL,performance:{now:()=>1}});
 init();
 const ctx=new Canvas();
 assert.equal(ctx.fillRect(0,0,800,600),71);
 ctx.strokeStyle='#9df4ff';ctx.lineWidth=3;
 ctx.arc(0,0,24,0,6.28);
 ctx.fillStyle='#69efbf';ctx.fillRect(2,4,39,5);
 ctx.fillText('-11',90,70);
 ctx.drawImage({src:'http://[::1]/appearance/A.png'},0,0,10,12,5,4,10,12);
 assert.throws(()=>ctx.drawImage(null),/source/);
 assert.equal(calls.length,5);
 const p=window[Symbol.for('client11.visualchecks')],f=p.frames[0];
 assert.equal(p.errors,0);
 assert.equal(f.images[0].path,'/appearance/A.png');
 assert.equal(f.rings[0],24);
 assert.equal(f.numbers[0].text,'-11');
 assert.equal(f.bars[0],39);
 assert.throws(init,/duplicate/);
});
