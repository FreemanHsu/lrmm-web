import pathlib,json,hashlib,sys,struct
sys.dont_write_bytecode=True
R=pathlib.Path('/Users/jun/Repos/lrmm-web');O=pathlib.Path(__file__).resolve().parent
sys.path[:0]=[str(R),str(R/'tools')]
from gateway.pet_revive_price import quote
from research_inventory import virtual_read
sha=lambda b:hashlib.sha256(b).hexdigest()
paths=['docs/tasks/T1108-bulk-pet-revive-contract.md','docs/tasks/T258-pet-revive-fee.md','docs/tasks/T335-revive-math-probe.md','docs/tasks/T335-revive-fee-library.md','docs/tasks/T338-revive-math-probe-runner.md','docs/tasks/T343-pet-revive-price.md','docs/evidence/t338-revive-math-probe-02.json','tests/fixtures/t335-revive-tax-modes/results.json','gateway/pet_revive_price.py']
paths=[R/p for p in paths]+[pathlib.Path('/private/tmp/t1108-bulk-pet-revive')/p for p in ['findings.md','contract-draft.md','source-evidence.json','finite-checks.json']]
sources=[{'path':str(p),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size} for p in paths]
probe=json.loads((R/'docs/evidence/t338-revive-math-probe-02.json').read_text());tax=json.loads((R/'tests/fixtures/t335-revive-tax-modes/results.json').read_text())
assert sha((R/'docs/evidence/t338-revive-math-probe-02.json').read_bytes())=='32230f31c96b8b537b3b67a5d86d290290600d1b99993f095b6175ebf2024f69'
assert sha((R/'tests/fixtures/t335-revive-tax-modes/results.json').read_bytes())=='58c637e5969037e3616f11ac962b4dd6a3b6310618b97dedd70d0944db804178'
assert probe['status']=='probe_observed' and probe['targets_verified'] and probe['libm_before_after_match']
rows=[]
for level,base in ((16,1024),(35,7247),(38,8901)):
 rr=[r for r in probe['targets'] if r['level']==level]
 assert len(rr)==12 and {r['control_word'] for r in rr}==set(probe['control_words'])
 for r in rr:
  bits=int(r['powf_f32_bits'],16); exponent=((bits>>23)&255)-127
  sig=(bits&0x7fffff)|(1<<23); trunc=(sig<<(exponent-23)) if exponent>=23 else(sig>>(23-exponent))
  assert not bits>>31 and trunc==int(r['server_fistp_u64_bits'],16)==r['base_integer']==base
 tr=next(r for r in tax['rows'] if r['historical_level_context_only']==level)
 assert tr['hypothetical_known_base_u32']==base and tr['mode_dependent_tax_bytes']==[]
 assert all(len(v)==1 for v in tr['candidate_fees_by_tax'])
 maxfee=max(v[0] for v in tr['candidate_fees_by_tax'])
 assert quote(level,100)['fee']==base==tr['candidate_fees_by_tax'][100][0]
 assert quote(level,255)['fee']==maxfee
 rows.append({'level':level,'server_base':base,'quote_tax100':base,'max_fee':maxfee,'original_server_samples':rr,'client_actual_integer_proved_by_these_records':False})
e=json.loads(pathlib.Path('/private/tmp/t1108-bulk-pet-revive/source-evidence.json').read_text())
bins={}
for key,pin in e['source_pins'].items():
 p=pathlib.Path(pin['path']);data=p.read_bytes();assert len(data)==pin['size'] and sha(data)==pin['sha256'];sources.append({'path':str(p),'sha256':sha(data),'bytes':len(data)});bins[key]=data
keep={'bulk-submit','base-cost','bulk-handler','shared-revive-core','BE-per-pet','shared-tax'}
windows=[]
for w in e['windows']:
 if w['label'] not in keep:continue
 a=int(w['start'],16);z=int(w['end_exclusive'],16);data=virtual_read(bins[w['source']],a,z-a)
 assert data.hex()==w['hex'] and sha(data)==w['sha256'];windows.append(w)
a,z=0x4fa4f0,0x4fa54e;data=virtual_read(bins['client'],a,z-a)
windows.append({'source':'client','label':'client-unclosed-math-dispatch','start':hex(a),'end_exclusive':hex(z),'hex':data.hex(),'sha256':sha(data)})
for side in ('client','server'):
 lines=bins[side+'_asm'].decode().splitlines();out=[]
 for w in windows:
  if w['source']!=side:continue
  a,z=int(w['start'],16),int(w['end_exclusive'],16);out.append('\n# '+w['label']+' '+w['start']+'..'+w['end_exclusive'])
  for l in lines:
   try:va=int(l.strip().split()[0].rstrip(':'),16)
   except (ValueError,IndexError):continue
   if a<=va<z:out.append(l)
 (O/(side+'-windows.asm')).write_text('\n'.join(out)+'\n')
# Explicit arithmetic examples of the proven recurrence, not original executions.
def example(gold,levels,taxes):
 g=gold;steps=[]
 for slot,(l,t) in enumerate(zip(levels,taxes)):
  fee=quote(l,t)['fee'];paid=fee if fee<=g else 0
  steps.append({'slot':slot,'level':l,'tax':t,'gold_before':g,'fee':fee,'succeeds_balance_gate':fee<=g,'debit':paid,'gold_after':g-paid});g-=paid
 cap=min(gold,sum(quote(l,255)['fee'] for l in levels))
 assert gold-g<=cap
 return {'synthetic_only':True,'gold_before':gold,'provider_base_sum':sum(quote(l,100)['fee'] for l in levels),'ceiling':cap,'debit':gold-g,'steps':steps}
examples=[example(25000,[38,38],[255,255]),example(10000,[38,16],[255,255]),example(8004626,[38,38],[255,255])]
report={'task':'T1109','checks':['36 archived server samples independently integer-decoded','3 provider tax100 identities','3 archived max-fee identities','4 original source hashes','7 original byte windows'],'sources':sources,'levels':rows,'windows':windows,'point1':{'server_base_quote_identity':True,'client_base_quote_identity_established':False,'reason':'T338 executes original server libm kernel and adapter, not the client 4fa4f0 dual implementation. T258 explicitly retains that gap.'},'point2':{'conditional_bound_supported':True,'bound':'D <= min(G0, sum(M_i))','full_maximum_affordability_required':False,'preconditions':['fixed complete candidate set and supported levels','each candidate attempted at most once','each fee is nonnegative and <= its proved M_i','gold G0 matches entry before first debit; no intervening credits or other gold writers','normal original unsigned comparison/subtraction and bounded tax path; no arithmetic wrap','no claim of atomic success or missing packet confirmation']},'examples':examples,'unknowns':['client exact bases on both original math branches','actual current loaded service identity/CW/tax/state','live C7 outcome, transport completeness, persistence']}
report['root_scoped_decision']={'current_admission': 'all candidates supported; gold >= sum(maximum per-candidate fee)', 'classification': 'bounded web admission, not original client baseSum rule', 'representative_two_level38_maximum': 45396, 'deferred': 'original legal low-balance submission entry; client baseSum equivalence remains unclosed', 'model_required': 'non-prefix partial results; no reconstruction of missing ACK from recovery'}
(O/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'checks':report['checks'],'levels':[(r['level'],r['server_base'],r['max_fee']) for r in rows],'report_sha256':sha((O/'report.json').read_bytes())},ensure_ascii=False))
