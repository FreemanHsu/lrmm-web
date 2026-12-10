'use strict';
// Pure DOM substitute + real archived public state. No browser or transport.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto'),path=require('node:path');
const root=path.resolve(__dirname,'../..'),source=fs.readFileSync(path.join(root,'web/skill-learning-ui.js'),'utf8');
const report=JSON.parse(fs.readFileSync(path.join(root,'var/t1422-learning01/report.json'),'utf8'));
const one=label=>{const rows=report.steps.filter(x=>x.step===label);assert.equal(rows.length,1);return rows[0].state};
const before=one('before_learning_7'),after=one('learning_result_7');
assert.equal(crypto.createHash('sha256').update(source).digest('hex'),report.source_sha256['web/skill-learning-ui.js']);
const nodes=new Map(['preview','details','confirm','cancel','status'].map(id=>[id,{textContent:'',hidden:false,disabled:false}]));let calls=0;
const context=vm.createContext({window:{},document:{getElementById:id=>{const n=nodes.get(id.replace('skill-learning-',''));assert.ok(n);return n}},crypto:{randomUUID:()=>{throw Error('No request intended')} }});
vm.runInContext(source,context);const live={epoch:before.epoch,generation:1,ready:true,lastId:before.last_event_id,post:()=>{calls++;throw Error('No transport')},refresh:()=>{calls++;throw Error('No refresh')}};
const UI=context.window.SkillLearningUI,ui=new UI({live,skillLearningGate:()=>''});
ui.sync(before);assert.equal(ui.preview(before.npc_session.dialog),true);
const preview=nodes.get('details').textContent;
assert.match(preview,/费用 4000 GP、0 SP/);assert.match(preview,/金币 7982624 → 7978624 GP/);assert.match(preview,/技能点 8 → 8 SP/);
assert.equal(before.skill_learning.candidate.expected.gold-before.skill_learning.candidate.cost.gold,7978624);
ui.sync(after);const confirmed=nodes.get('status').textContent;
assert.match(confirmed,/服务器已确认学会遮蔽术/);assert.match(confirmed,/金币 7982624 → 7978624 GP/);
assert.equal(ui.operation.observed.gold,7978624);assert.equal(calls,0);
// Confirmation remains receipt-owned if unrelated later world GP changes.
ui.world.player.gold=1;ui.paint();assert.equal(nodes.get('status').textContent,confirmed);
const result={status:'existing_rendering_correct',preview,confirmed,post_refresh_calls:calls,source_sha256:report.source_sha256['web/skill-learning-ui.js'],scope:'pure real public state replay, no screenshot regeneration or live action'};
fs.writeFileSync(path.join(__dirname,'rendered-text.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
