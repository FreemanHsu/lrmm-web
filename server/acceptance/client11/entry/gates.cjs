// Execute the production dispatcher without browser, credentials, sockets or HTTP.
'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const src=fs.readFileSync('web/world-player.js','utf8');
async function gate(url, expected, installed=true) {
  let result='none';
  const window={location:new URL(url)};
  if(installed)window.startRemake=()=>{result='remake'};
  const document={
    querySelector(sel){
      assert.equal(sel,'main');
      return {set textContent(msg) {
        assert.equal(msg,'重制版请通过独立本机入口打开。');
        result='blocked';
      }};
    },
    getElementById(id){assert.equal(id,'world'); throw Error('preview bootstrap')}
  };
  try {await vm.runInNewContext(src,{window,document,URLSearchParams})}
  catch(e){if(e.message!=='preview bootstrap')throw e;result='legacy'}
  assert.equal(result,expected,url);
}
(async()=>{
  await gate('http://localhost:18800/','legacy',false);
  await gate('http://localhost:18800/?mode=remake','blocked');
  await gate('http://[::1]:18975/?mode=remake','blocked');
  await gate('http://127.0.0.1:18974/?mode=remake','blocked');
  await gate('http://[::1]:18974/','remake');
  await gate('http://[::1]:18974/?mode=remake','remake');
  await gate('http://[::1]:18974/','blocked',false);
  await gate('https://192.168.1.7:18976/?mode=remake','remake');
  await gate('http://192.168.1.7:18976/?mode=remake','blocked');
  await gate('https://example.invalid:18976/?mode=remake','blocked');
  console.log('10 offline dispatch checks passed');
})().catch(e=>{console.error(e);process.exitCode=1});
