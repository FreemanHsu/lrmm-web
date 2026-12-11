// In-memory candidate only. Never modifies the delivered production module.
const fs=require('node:fs'),path=require('node:path'),{createRequire}=require('node:module');
const base=require('./full-route-audit.js'),original=path.resolve(__dirname,'../../../web/daily-route.js');
let source=fs.readFileSync(original,'utf8');
const needle="if(!pathsValid(r,p))return null;\n // Root dispatches";
if(!source.includes(needle))throw Error('Candidate anchor changed');
source=source.replace(needle,"if(!pathsValid(r,p)||!same(p.target,goal))return null;\n // Root dispatches");
const mod={exports:{}};new Function('require','module','exports',source)(createRequire(original),mod,mod.exports);
const out={scope:'OFFLINE IN-MEMORY CANDIDATE ONLY; exact A* prefix target required; unchanged native/mask/fresh guards',
 change:'checked rejects a native-shortened target rather than silently substituting it for selected A* prefix goal',
 cases:base.cases.map(args=>base.simulate(...args,mod.exports))};
console.log(JSON.stringify(out,null,2));
