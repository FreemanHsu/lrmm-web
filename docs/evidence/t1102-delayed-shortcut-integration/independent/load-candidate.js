'use strict';
const fs=require('node:fs'),path=require('node:path');
const root='/Users/jun/.codex/worktrees/t1096/lrmm-web';
const candidate='/private/tmp/t1099-shortcut-review/candidate';
const changed=new Set(['web/pet-stat-item-ui.js','tests/js/test_quickbar_item_dispatch.js']);
const original=fs.readFileSync;
fs.readFileSync=function(file,...args){
 const full=typeof file==='string'?path.resolve(file):null;
 const relative=full&&path.relative(root,full);
 return original.call(this,changed.has(relative)?path.join(candidate,relative):file,...args);
};
