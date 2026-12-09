"""Read one frozen journal byte interval only; never import execution scripts."""
from pathlib import Path
from collections import Counter
import ast,json,hashlib
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1086-metadata-review')
paths=['var/t1081-pet18-self-actual02/report.json','var/t1086-runtime01.json','var/t1086-owned-cleanup02/report.json','var/t1086-owned-cleanup02/recovery-state.json','var/t1086-owned-cleanup02/recovery-metadata.json','var/t1060_root_runner_before_t1068.py']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pins={p:sha(ROOT/p) for p in paths}
r=json.loads((ROOT/paths[0]).read_text());cleanup=json.loads((ROOT/paths[2]).read_text())
current=json.loads((ROOT/paths[3]).read_text());expected=json.loads((ROOT/paths[4]).read_text())
before=next(z['state'] for z in r['steps'] if z['step']=='recall_result');bound=cleanup['metadata_bounds']
assert 0<=bound['start']<=bound['end'] and bound['end']-bound['start']==bound['bytes']<=16*1024*1024
with (ROOT/'var/standalone-events.ndjson').open('rb') as f:
 f.seek(bound['start']);data=f.read(bound['bytes'])
assert len(data)==bound['bytes'] and data.endswith(b'\n')
source=ast.parse((ROOT/paths[-1]).read_text());node=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='metadata')
node.args.kwonlyargs.append(ast.arg(arg='max_bytes'));node.args.kw_defaults.append(ast.Constant(value=2*1024*1024))
# Replace only the literal bound expression, retaining every row/event/time/field rule.
class Bound(ast.NodeTransformer):
 def visit_Compare(self,n):
  n=self.generic_visit(n)
  if ast.unparse(n)=='0 <= offset <= size and size - offset <= 2 * 1024 * 1024':raise AssertionError('Unexpected AST shape')
  if ast.unparse(n)=='size - offset <= 2 * 1024 * 1024':n.comparators[-1]=ast.Name(id='max_bytes',ctx=ast.Load())
  return n
node=Bound().visit(node)
node.body.insert(0,ast.parse("require(type(max_bytes) is int and 0 < max_bytes <= 16*1024*1024, 'Invalid finite metadata byte bound')").body[0])
module=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
namespace={'json':json}
def require(ok,message):
 if not ok:raise AssertionError(message)
namespace['require']=require;exec(compile(module,'proposed metadata only','exec'),namespace)
helper=namespace['metadata']
# Use exactly the frozen bounded bytes; avoid rereading growth in the shared journal.
fixture=OUT/'frozen-window.ndjson';fixture.write_bytes(data)
try:helper(fixture,0,before['last_event_id'],current)
except AssertionError as e:default_error=str(e)
else:raise AssertionError('2 MiB should reject this actual window')
rows=helper(fixture,0,before['last_event_id'],current,max_bytes=16*1024*1024)
assert rows==expected
for bad in (True,None,-1,0,16777217,float('inf')):
 try:helper(fixture,0,before['last_event_id'],current,max_bytes=bad)
 except AssertionError:pass
 else:raise AssertionError('Invalid max_bytes accepted')
# Keep original partial trailing-line behavior and never swallow parse corruption.
partial=OUT/'partial.ndjson';partial.write_bytes(data+b'{"partial":')
assert helper(partial,0,before['last_event_id'],current,max_bytes=16*1024*1024)==expected
partial.unlink()
by_type=Counter();count=Counter();before_bytes=after_bytes=0
for line in data.splitlines(keepends=True):
 row=json.loads(line);by_type[row['type']]+=len(line);count[row['type']]+=1
 if row['id']<=before['last_event_id']:before_bytes+=len(line)
 else:after_bytes+=len(line)
result=dict(frozen_bounds=bound,bounded_chunk_sha256=hashlib.sha256(data).hexdigest(),default_2MiB_error=default_error,
 explicit_16MiB_matches_original_25_metadata_rows=rows==expected,retained_rows=len(rows),rows_by_type=dict(count),bytes_by_type=dict(by_type),
 bytes_at_or_before_recall_snapshot=before_bytes,bytes_after_recall_snapshot=after_bytes,
 malformed_limits_rejected=True,partial_tail_behavior_unchanged=True,source_sha256=pins,
 source_files_unchanged=all(sha(ROOT/p)==h for p,h in pins.items()))
assert result['source_files_unchanged']
(OUT/'probe.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(OUT/'proposed_metadata.py').write_text(ast.unparse(module)+'\n')
fixture.unlink() # retain metrics and hashes, not the full unrelated journal payload.
print(json.dumps(result,ensure_ascii=False,indent=2))
