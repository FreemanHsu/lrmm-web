from pathlib import Path
p=Path(__file__).with_name('check.py');s=p.read_text()
addition=''' def test_actual_battle_identity_damage_restored_and_death(self):
  # Production 7C uses battle kind:owner entity, never storage 0:0.
  fixture,m,a=setup();initial=deepcopy(fixture.s);owner=initial['world']['player']['entity_id']
  wire=b'\\x7c'+struct.pack('<HHBHH',(4<<13)|9,owner,0,2,0)
  self.assertEqual(g.attack_event(wire,owner)['target'],'0:'+str(owner))
  fixture.add(wire);fixture.add(b'\\xbd\\x00\\x0a'+struct.pack('<H',75))
  self.assertEqual(fixture.s['world']['pets']['0:0']['hp'],75)
  with self.assertRaisesRegex(AssertionError,'Recall-only owned damage stop'):a.check('recall_eligibility',initial,fixture.s,None,fixture.rows,fixture.events)
  def gate(path):
   tree=ast.parse(path.read_text())
   node=next(n for n in ast.walk(tree)if isinstance(n,ast.If)and ast.unparse(n.test)=='self.recall_only'and any(isinstance(q,ast.Name)and q.id=='recall_bc_count'for q in ast.walk(n)))
   fn=ast.FunctionDef(name='gate',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=x)for x in('self','logical','recall')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=node.body,decorator_list=[])
   ns=dict(require=g.require,equal=g.equal,parse_pet_control=g.parse_pet_control,attack_event=g.attack_event)
   exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'exact recall-only gate','exec'),ns);return ns['gate']
  old=gate(D/'fireball_growth_assets.pre-battle-id-fix.py');new=gate(D/'fireball_growth_assets.py')
  death=b'\\x6e'+struct.pack('<H',owner)+bytes([1,20,20])+bytes(5)
  raw=lambda b:dict(epoch=initial['epoch'],received_ms=initial['bridge_ms']+1,data=b.hex())
  for kind,body in [('7C',wire),('7B',b'\\x7b'+struct.pack('<HBHH',(4<<13)|owner,0,2,0)),('6E',death)]:
   with self.subTest(kind=kind):
    old(a,[raw(body)],None)
    with self.assertRaisesRegex(AssertionError,'Recall-only owned (damage|death) stop'):new(a,[raw(body)],None)
  # B8 and owner BC are not a permitted way to hide post-fresh mutations.
  ownerbc=b'\\xbc\\x03'+struct.pack('<14H',*initial['world']['player']['stats'])+bytes(3)
  for body in (b'\\xb8\\x00',b'\\xb6\\x03',b'\\x46\\x03\\x00',ownerbc):
   with self.assertRaises(AssertionError):new(a,[raw(body)],None)
  (D/'battle-identity-correction.json').write_text(json.dumps(dict(synthetic=True,owner_entity_id=owner,production_target=g.attack_event(wire,owner)['target'],old_gate_missed=['7C','7B','6E'],corrected_gate_rejects=True,final_hp_restored=75),indent=2)+'\\n')
 def test_actual942_same_value_BC_counterexamples_use_new_gate(self):
  old=load('t1734_bc942',R/'var/t1715/check.py')
  tree=ast.parse((D/'fireball_growth_assets.py').read_text())
  node=next(n for n in ast.walk(tree)if isinstance(n,ast.If)and ast.unparse(n.test)=='self.recall_only'and any(isinstance(q,ast.Name)and q.id=='recall_bc_count'for q in ast.walk(n)))
  fn=ast.FunctionDef(name='gate',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=x)for x in('self','logical','recall')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=node.body,decorator_list=[])
  ns=dict(require=g.require,equal=g.equal,parse_pet_control=g.parse_pet_control,attack_event=g.attack_event)
  exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'current candidate exact gate','exec'),ns)
  old.ns=ns;old.candidate=g;old.ledger=l;old.D=D
  old.Tests('test_exact_gate_rejects_unbound_duplicate_changed_and_outside_BC').test_exact_gate_rejects_unbound_duplicate_changed_and_outside_BC()
'''
assert " def test_actual_battle_identity" not in s
s=s.replace(" def test_original_actual942_complete_proof_identical(self):",addition+" def test_original_actual942_complete_proof_identical(self):")
p.write_text(s)
