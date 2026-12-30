'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');

// v010 is the static definition. Quests.Journal adds origin to each row,
// and story.OnMap publishes only one topic per person, even at #250.
const shared=[1,2,138,139,104,105,106];
const additions=[3,4,5,6,7,109,132,133,140,141,142,143,144,145];
const people=[210,251,266,270,259,319,295,263,220,217,296,215,207,250,320,268,311,248,206,205];
function published(pack){
 const {catalog}=JSON.parse(fs.readFileSync('server/content/v010.json','utf8'));
 const {stations}=catalog.story;
 assert.equal(catalog.quests.length,94);
 assert.deepEqual(catalog.quests.slice(80).map(q=>q.id),additions);
 assert.equal(new Set(catalog.quests.map(q=>q.id)).size,94);
 assert.deepEqual(catalog.quests.filter(q=>shared.includes(q.id)).map(q=>q.id),shared);
 assert.deepEqual(stations.map(s=>s.person),people);
 assert.equal(catalog.town.length,85);
 assert.deepEqual(JSON.parse(JSON.stringify(pack.town)),Object.fromEntries(catalog.town.map(n=>[n.target,n])));
 const rows=catalog.quests.map(q=>({...q,state:0,origin:additions.includes(q.id)?'story':
  shared.includes(q.id)?'shared':'local'}));
 const topics=stations.map(({topics:[t],...s})=>{
  assert.ok(t.label,s.name);
  assert.ok(pack.people[s.person],s.name);
  const placement=pack.maps[s.map].find(row=>row[0]===s.person);
  assert.deepEqual(Array.from(placement),[s.person,...s.cell],s.name);
  return {...s,id:t.id,label:t.label,key:'story:'+t.id+':'+s.person};
 });
 return {catalog,rows,legacy:rows.slice(0,80),onMap:map=>topics.filter(t=>t.map===map)};
}
module.exports={published};
