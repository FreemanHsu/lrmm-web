const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};const images=[];
global.Image=class{constructor(){images.push(this)}set src(value){this.path=value}};
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/avatar.js','utf8'));
(async()=>{
 const pack={supported:true,atlas:'actual.png',tile_width:164,tile_height:160,atlas_columns:10,anchor:[82,120],clips:[{action:0,direction:0,duration_ms:50,steps:[{tile:11,ms:50}]}]};
 const avatar=new window.AvatarRenderer({'0:9315:9001':pack});
 const world={player:{type:0},inventory:{equipment:{1:{item:9315},3:{item:9001}}}};
 let valid=true;const pending=avatar.select(world,()=>valid);valid=false;avatar.clear();images[0].onload();await pending;
 assert.equal(avatar.current,null,'late art must not enter a replacement world');
 await avatar.select(world);assert.equal(avatar.current,pack);
 const draws=[],ctx={drawImage:(...args)=>draws.push(args)};
 avatar.draw(ctx,{pos:{x:100,y:200},direction:0,elapsed:0},{x:10,y:20},0);
 assert.deepEqual(draws[0].slice(1),[164,160,164,160,8,60,164,160],'expanded tile and anchor must both affect rendering');
 await avatar.select({...world,player:{type:1}});
 assert.equal(avatar.current,null,'unsupported combinations cannot inherit previous real art');
 assert.match(avatar.reason,/尚未导出/);
 console.log('Avatar: exact equipment match, variable tile bounds, stale-load isolation and unsupported fallback passed');
})().catch(e=>{console.error(e);process.exitCode=1});
