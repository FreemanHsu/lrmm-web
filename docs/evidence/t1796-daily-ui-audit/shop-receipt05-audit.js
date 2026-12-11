'use strict';
// Offline: production classes through existing synthetic test fixtures. Never sends HTTP.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=path.resolve(__dirname,'../../..');
const baseline=process.argv.includes('--baseline')?Object.fromEntries(['shop-ui.js','shop-sale-ui.js'].map(file=>[file,require('node:child_process').execFileSync('git',['show','23e13667:web/'+file],{cwd:root,encoding:'utf8'})])):null;
const fixtureRequire=name=>name==='node:fs'&&baseline?{...fs,readFileSync(file,...args){return baseline[path.basename(String(file))]??fs.readFileSync(file,...args)}}:require(name);
function fixtures(file,names){
 const text=fs.readFileSync(path.join(root,'tests/js',file),'utf8'),context={require:fixtureRequire,__dirname:path.join(root,'tests/js'),console,setImmediate};
 vm.runInNewContext(text.slice(0,text.indexOf('(async()=>{'))+'\nglobalThis.exports={'+names+'};',context);
 return context.exports;
}
const buy=fixtures('test_shop_ui.js','fixture'),sale=fixtures('test_shop_sale_ui.js','setup,state,receipt');
const results=[];
for(const capture of ['hp-buy03','mp-buy03']){
 const state=JSON.parse(fs.readFileSync(path.join(root,'var/daily-loop',capture,'state.json'))),f=buy.fixture();f.live.epoch=state.epoch;f.ui.sync(state);
 const initial=f.node('purchase-status').textContent;f.ui.event({type:'shop_operation',epoch:state.epoch,operation:state.world.shop_operation});
 results.push({capture,epoch:state.epoch,status:state.world.shop_operation.status,initial,afterSameReceipt:f.node('purchase-status').textContent,calls:f.calls.length});
}
const original=sale.setup();original.choose();original.ui.confirm();const op=sale.receipt(original.calls[0].body,'confirmed'),state=sale.state();state.shop_sale_operation=op;
const fresh=sale.setup(state),initial=fresh.node('status').textContent;fresh.event(op);
results.push({capture:'synthetic sale (not a live sale)',epoch:3,status:op.status,initial,afterSameReceipt:fresh.node('status').textContent,calls:fresh.calls.length});
console.log(JSON.stringify({scope:'offline frozen buy states and synthetic sale only',results},null,2));
if(process.argv.includes('--expect-history'))for(const result of results){if(!result.initial.includes('恢复的')||!result.afterSameReceipt.includes('恢复的')||result.calls!==0)throw Error('Restored receipt provenance missing')}
