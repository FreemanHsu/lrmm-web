'use strict';
// Read frozen files and execute the old shared UI gate only; no network or service.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),cp=require('node:child_process'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../../..'),read=p=>fs.readFileSync(path.join(root,p),'utf8'),sha=p=>crypto.createHash('sha256').update(read(p)).digest('hex');
const tags=['mp-use04','approach04','owner-death04'],states=Object.fromEntries(tags.map(t=>[t,JSON.parse(read(`var/daily-loop/${t}/state.json`))]));
const summary=tags.map(tag=>{const s=states[tag],w=s.world,o=w.inventory_operation;return {tag,epoch:s.epoch,bridge_ms:s.bridge_ms,hp:w.player.hp,mp:w.player.stats[11],status:w.player.status??0,combat_target:w.combat.target,send84:s.packet_counts['zone:send:132'],medicine:Object.values(w.inventory.pocket).filter(r=>[3704,3705].includes(r.item)).map(({slot,item,count})=>({slot,item,count})),operation:{kind:o.kind,item:o.item.item,source_slot:o.source_slot,status:o.status,state_before:o.state_before,observed:o.observed}}});
const owner=states['owner-death04'].world.player.entity_id,rows=read('var/daily-loop/owner-death04/packets.ndjson').trim().split('\n').map(JSON.parse),timeline=[];
for(const r of rows){
 if(r.epoch!==1019)continue;const b=Buffer.from(r.data,'hex');
 if(b[0]===0x85)timeline.push({received_ms:r.received_ms,type:'inventory85',slot:b[1],mode:b[2],item:b[2]===1?b.readUInt16LE(3):null,count:b[2]===1?b.readUInt16LE(5):null,raw:r.data});
 if(b[0]===0xbd&&b[1]===3&&(b[2]===10||b[2]===11&&[13,15,0].includes(b.readUInt16LE(3))))timeline.push({received_ms:r.received_ms,type:'ownerBD',stat:b[2],value:b.readUInt16LE(3),raw:r.data});
 if(b[0]===0x6e&&b.readUInt16LE(1)===(3<<13|owner)&&b[3]===1)timeline.push({received_ms:r.received_ms,type:'ownerDeath6e',status:b[3],raw:r.data});
}
const old=cp.execFileSync('git',['show','22546c3b:web/world-player.js'],{cwd:root,encoding:'utf8'}),start=old.indexOf('const allocationSharedGate='),end=old.indexOf('\n};',start)+3;
const w=structuredClone(states.approach04.world),window={gameplay:{world:w}},context={window,live:{ready:true,pending:new Set()},liveWorld:w};
vm.runInNewContext(old.slice(start,end)+'\nglobalThis.gate=()=>allocationSharedGate();',context);
const idle=context.gate();w.combat.target='synthetic-confirmed-target';const combat=context.gate();w.combat.target=null;context.live.pending.add(0);const movePending=context.gate();context.live.pending.clear();const afterAck=context.gate();
assert.equal(idle,'');assert.match(combat,/停止移动、战斗/);assert.match(movePending,/停止移动、战斗/);assert.equal(afterAck,'');
const result={scope:'Frozen real state/raw packets; shared-gate case is synthetic and uses unchanged 22546c3b source. No claim of F1 event/HTTP timing.',summary,timeline,baseline_gate:{ownerHP:w.player.hp,idle,syntheticConfirmedCombat:combat,movementPending:movePending,afterMovementAck:afterAck},sha256:Object.fromEntries(tags.flatMap(t=>['state.json','packets.ndjson','manifest.json'].map(f=>`var/daily-loop/${t}/${f}`)).map(p=>[p,sha(p)]))};
console.log(JSON.stringify(result,null,2));
