// Exercise the actual browser command and projection helpers without a server.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {castFields, skillDetails} = require('../../../../web/src/gameplay/adventure.js');
const [headers,...lines] = fs.readFileSync(path.join(__dirname,'skills.tsv'),'utf8').trimEnd().split('\n');
const columns = headers.split('\t');
assert.equal(lines.length,18);
for(const line of lines) {
  const cells = line.split('\t');
  const row = Object.fromEntries(columns.map((key,i)=>[key,cells[i]]));
  row.pet = row.target.startsWith('pet');
  row.enemy = row.target.endsWith('enemy');
  row.level = 1;
  row.max_level = 3;
  row.range = Number(row.reach);
  row.required_level = Number(row.levels.split(',')[1]);
  row.cooldown = Number(row.cooldown_ms)/1000;
  row.cost = Number(row.base_gp)*2;
  const expected = {key:row.key};
  const pet = {id:'selected',place:'team',hp:60};
  const mob = {id:'explicit'};
  if(row.pet) {
    expected.other = pet.id;
    assert.equal(castFields(row,mob,{...pet,hp:0}),undefined);
    assert.equal(castFields(row,mob,{...pet,place:'pocket'}),undefined);
  }
  if(row.enemy) {
    expected.target = mob.id;
    assert.equal(castFields(row,null,pet),undefined);
  }
  assert.deepEqual(castFields(row,mob,pet),expected);
  const {button,detail} = skillDetails(row);
  assert.ok(button.includes(String(row.cost)));
  assert.ok(detail.includes(row.description) && detail.includes(String(row.required_level)));
}
console.log('18 skill descriptions, manual target and pet selection validated');
