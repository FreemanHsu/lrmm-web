'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {appearanceText}=require('../../web/src/gameplay/economy.js');
test('only published alternative weapon groups advertise their own appearance',t=>{
 const saved=global.GEAR_MOTION;
 t.after(()=>{if(saved)global.GEAR_MOTION=saved;else delete global.GEAR_MOTION});
 const weapon={part:'weapon',level:52},armor={part:'armor',level:52};
 global.GEAR_MOTION={weapons:{195:[0,2],192:[0,1]}};
 assert.equal(appearanceText(weapon,195),'按职业武器图组显示');
 assert.equal(appearanceText(armor,195),'沿用职业基础造型');
 assert.equal(appearanceText(weapon,192),'沿用职业基础造型');
 assert.equal(appearanceText(weapon,199),'沿用职业基础造型');
 delete global.GEAR_MOTION;
 assert.equal(appearanceText(weapon,195),'沿用职业基础造型');
});
