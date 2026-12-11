'use strict';
// Frozen production snapshot plus a synthetic preceding live state/event envelope.
// No transport calls; baseline is read from Git without checkout or mutation.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),cp=require('node:child_process');
const root=path.resolve(__dirname,'../../..'),testDir=path.join(root,'tests/js');
const source=process.argv.includes('--baseline')?cp.execFileSync('git',['show','63952acb:web/hero-revival-ui.js'],{cwd:root,encoding:'utf8'}):fs.readFileSync(path.join(root,'web/hero-revival-ui.js'),'utf8');
const fixture=fs.readFileSync(path.join(testDir,'hero-revival-ui.test.js'),'utf8').split('const tests=[];')[0];
const scope={require:name=>name==='node:fs'?{...fs,readFileSync:(p,...args)=>String(p).endsWith('/web/hero-revival-ui.js')?source:fs.readFileSync(p,...args)}:require(name),__dirname:testDir};
vm.runInNewContext(fixture+'\nglobalThis.setup=setup;',scope);
const frozen=JSON.parse(fs.readFileSync(path.join(root,'var/daily-loop/owner-death05/state.json'))),clone=x=>JSON.parse(JSON.stringify(x));
const snapshot=scope.setup(clone(frozen));
assert.equal(snapshot.node('select').disabled,false,'original frozen snapshot permits preview');
const before=clone(frozen);before.world.player.hp=before.world.player.max_hp;before.world.player.status=0;before.hero_revival.eligible=false;before.hero_revival.death_revision=1;before.last_event_id-=2;
const x=scope.setup(before);Object.assign(x.view.liveWorld.player,clone(frozen.world.player));
x.ui.event({type:'hero_revival',epoch:frozen.epoch,id:frozen.last_event_id,state:clone(frozen.hero_revival)});
console.log(JSON.stringify({mode:process.argv.includes('--baseline')?'baseline':'current',snapshotEnabled:!snapshot.node('select').disabled,eventEnabled:!x.node('select').disabled,revision:x.ui.state.death_revision,eligible:x.ui.state.eligible,history:x.ui.previousOperation?.prior_session,activeOperation:x.ui.operation,flight:x.ui.flight,postCount:x.calls.length}));
assert.equal(x.node('select').disabled,false,'same authoritative death via event must permit preview');
assert.equal(x.ui.state.death_revision,2);assert.equal(x.ui.operation,null);assert.equal(x.ui.flight,null);assert.equal(x.calls.length,0);
console.log('PASS frozen death eligibility via snapshot/event, historical receipt only; zero transport.');
