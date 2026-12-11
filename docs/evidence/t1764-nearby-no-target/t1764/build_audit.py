from pathlib import Path
R=Path.cwd();s=(R/'var/t1760/root-replay/audit.py').read_text().split('# Root full captured-asset/motion review;')[0].replace('t1760','t1764').replace('T1760','T1764').replace('t1759','t1764')
s=s.replace("for item in r['root_asset_checks']:assert route.c.raw_equal(route_guard.observe(item['state'],rows),item['proof'])",'''moves=[]
for item in r['root_asset_checks']:
 p=item['proof']
 if p.get('kind')=='ordinary_route72':
  actual=route_guard.accept_move(item['state'],p['body'],r['requests'],rows,p['geometry']);moves.append(actual)
 else:actual=route_guard.observe(item['state'],rows)
 assert route.c.raw_equal(actual,p)
assert route.c.raw_equal(moves,r['route_proofs'])and len(moves)==len(r['dispatch_moves'])==2
assert len(r['move_prewrite_checks'])==4
for i,d in enumerate(r['dispatch_moves']):
 assert d['budget_moves']==i+1 and d['final_gate']is False and route.c.raw_equal(d['body'],moves[i]['body'])
 for q in r['move_prewrite_checks'][2*i:2*i+2]:
  route.intent(q['before'],q['body'],q['geometry'],allow_terminal_interior=True);assert route.c.raw_equal(q['body'],d['body'])
 assert route.c.raw_equal(r['move_prewrite_checks'][2*i+1]['before'],d['before'])
''')
s=s.replace("deepcopy(r['requests'][:2])","deepcopy(r['requests'][:4])")
s=s.replace("paths={'summon'", "for d in r['dispatch_moves']:o.batch_budget.reserve_move(d['before']['bridge_ms'])\npaths={'summon'")
s+=(R/'var/t1764/completion.py').read_text();(R/'var/t1764/root-replay/audit.py').write_text(s)
