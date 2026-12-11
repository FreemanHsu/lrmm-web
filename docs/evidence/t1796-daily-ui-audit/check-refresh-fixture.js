'use strict';
// Preserve original failure; only update the stale fixture's opaque shape locally.
const fs=require('node:fs'),path=require('node:path'),Module=require('node:module');
const filename=path.resolve(__dirname,'../../../tests/js/test_member_refresh_selection.js');
const original=require('node:child_process').execFileSync('git',['show','1dc5f096bd1f3801ac7511a0d4fea96c19d4b023:tests/js/test_member_refresh_selection.js'],{cwd:path.resolve(__dirname,'../../..'),encoding:'utf8'});
const updated=original.replaceAll("{ready:false}","{ready:false,identity:''}");
if(updated===original)throw Error('Fixture source changed; review required');
const unit=new Module(filename,module);unit.filename=filename;unit.paths=Module._nodeModulePaths(path.dirname(filename));
unit._compile(updated,filename);
