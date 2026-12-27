/* Exercise real Web validators and pathfinding without running a server or claiming a browser visit. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const root = path.resolve(__dirname, '../../..');
const overlay = path.resolve(process.argv[2] || path.join(root, 'web/assets'));
const manifest = require('./manifest.json');
const plans = require('./data/batches.json');
const atlas = fs.readFileSync(path.join(root, 'server/internal/maps/atlas.json'));
const digest = data => crypto.createHash('sha256').update(data).digest('hex');
assert.equal(digest(atlas), manifest.atlas);
const { zones } = JSON.parse(atlas);
global.window = {};
require(path.join(root, 'web/src/world/objects.js'));
const { Navigation, gridToWorld } = require(path.join(root, 'web/src/world/navigation.js'));
function load(file) {
  const full = path.join(overlay, file);
  assert.equal(digest(fs.readFileSync(full)), manifest.files[file], file);
  require(full);
}
load('gameplay-assets.js');
load('remake-frontier.js');
const fields = require('./data/atlases.json').field_atlases;
const installed = require('../../../assets-manifest.json');
const baseSprites = require('../../content/inventory/assets.json').atlases;
const spritePins = require('../../content/sprites.json');
const cores = window.FIELD_ITEM_ASSETS;
assert.equal(cores.atlas, 'gameplay/cores.png');
assert.equal(cores.frames.length, 24);
assert.deepEqual(cores.frames[8], {sx:0,sy:40,dx:4,dy:4,w:32,h:31});
assert.equal(cores.races[1], 0);
assert.equal(cores.races[2], 1);
assert.equal(new Set(fields).size, 68);
assert.equal(Object.keys(window.GAMEPLAY_ASSETS).length, 321);
assert.equal(Object.keys(installed).filter(k => /^gameplay\/\d+\.png$/.test(k)).length, 318);
for (const kind of fields) {
  const pack = window.GAMEPLAY_ASSETS[kind];
  const file = 'gameplay/' + kind + '.png';
  assert.equal(pack.atlas, file);
  assert.equal(Object.keys(pack.clips).length, 48);
  assert.ok(Number.isInteger(cores.races[kind]) && cores.races[kind] >= 0 && cores.races[kind] < 8);
  assert.match(installed[file], /^[a-f0-9]{64}$/);
  assert.equal(installed[file], spritePins[file] || baseSprites[kind], file);
  // The 22 base PNGs are supplied separately when checking a staged overlay.
  if (!process.argv[2] || manifest.files[file]) {
    assert.equal(digest(fs.readFileSync(path.join(overlay, file))), installed[file], file);
  }
}
for (const file of ['gameplay-assets.js', cores.atlas]) {
  assert.equal(installed[file], spritePins[file], file);
  assert.equal(digest(fs.readFileSync(path.join(overlay, file))), installed[file], file);
}
console.log(fields.length, 'additional wild species,', cores.frames.length, 'core frames');
const pt = ([x,y]) => ({x,y});
let count = 0, spawns = 0;
for (const band of plans) {
  for (const row of band.zones) {
    const id = row.map;
    load('maps/'+id+'/world-data.js');
    const world = window.MAP_WORLDS[id];
    window.MapObjectRenderer.validateWorld(world);
    const bits = Buffer.from(zones[id].ground,'base64');
    const flags = Uint8Array.from({length:65536}, (_,i) => bits[i>>3] & (1<<(i%8)) ? 0 : 7);
    const nav = new Navigation(256,256,flags);
    const start = pt(row.station);
    const p = gridToWorld(start.x,start.y);
    const u = Math.trunc(p.x*278/16384), v = Math.trunc(p.y*139/8192)+68;
    const [[left,top,right,bottom,label]] = window.REMAKE_FRONTIER.maps[id].hints;
    assert.ok(left<u && u<right && top<v && v<bottom && label.includes(band.hub));
    for (const [kind,x,y] of row.spawns) {
      assert.equal(Object.keys(window.GAMEPLAY_ASSETS[kind].clips).length,48);
      for (const [from,to] of [[start,{x,y}],[{x,y},start]]) {
        const result = nav.find(from,to);
        assert.equal(result.status, 'ok', id+'/'+kind);
        for (let j=1; j<result.path.length; j++)
          assert.ok(nav.edge(result.path[j-1],result.path[j]));
      }
      spawns++;
    }
    count++;
    delete window.MAP_WORLDS[id];
  }
}
assert.equal(count,34);
assert.equal(spawns,167);
console.log(count,'map validators,',spawns,'bidirectional walks');
