from pathlib import Path
import difflib
R=Path(__file__).resolve().parents[2];D=R/'var/t1513';old=(R/'var/t1489/completed_wrapper.py').read_text();s=old
s=s.replace('after verified882; preserve completed880 and its MP gap','after accepted888 skill7; preserve original ownerMP gap')
s=s.replace('t1489','t1516').replace('T1489','T1516')
s=s.replace("SELF='var/t1516/completed_wrapper.py';ASSET='var/t1482/completed_assets.py'", "SELF='var/t1516_completed.py';ASSET='var/t1513/completed_assets.py'")
s=s.replace("REFERENCE='var/t1516/predecessor.py'", "REFERENCE='var/t1513/predecessor.py'")
s=s.replace('var/t1478-deployment01.json','var/t1507-deployment01.json').replace('T1478 reviewed owner2 level7','T1507 reviewed owner7 level5')
s=s.replace('completed owner2-pet','completed owner7-pet').replace('slot0-owner2-pet','slot0-owner7-pet')
s=s.replace("'docs/tasks/T1484-owner-pet-completed-recovery.md','var/t1516/README.md',*read(PINS)","'docs/tasks/T1499-owner-pet-shield-contract.md','var/t1513/README.md','var/t1482/completed_assets.py','tests/browser/owner_pet_positive_assets.py',*execution_pins")
s=s.replace('def sources():\n extra=', "def sources():\n pins=read(PINS);opaque={p:h for p,h in pins.items()if p.endswith('.tar.gz')}\n require(all(sha(ROOT/p)==h for p,h in opaque.items()),'Opaque historical archives changed; checked but not recursively packed')\n execution_pins=tuple(p for p in pins if not p.endswith('.tar.gz'))\n extra=")
s=s.replace("required=set(reference.EVIDENCE_SHA)|set(reference.CODE_SHA)|{REFERENCE}","required=set(reference.EVIDENCE_SHA)|set(reference.CODE_SHA)|{REFERENCE,'var/t1512/audit.json'}")
s=s.replace('Fixed882 predecessor/helper','Fixed888 predecessor/helper').replace('Reviewed offline883 required','Reviewed offline889 required')
s=s.replace('report=dict(tool=', "report=dict(prior_execution_transitive_import_runtime_pin_verified=False,opaque_evidence_sha256={p:h for p,h in read(PINS).items()if p.endswith('.tar.gz')},tool=")
s=s.replace('effect_observed=False,persistence_verified=False);x.save()', 'effect_observed=False,persistence_verified=False,old_owner_mp_gap_retained=True,global_pet_vital_rollback_resolved=False);x.save()')
# Comparison is canonical on complete snapshots; old strict_equal intentionally rejects floats.
s=s.replace("strict_equal(s[k],r['terminal_state'][k])","reference.equal(s[k],r['terminal_state'][k])")
s=s.replace("strict_equal(s[k],runtime['offline_state'][k])","reference.equal(s[k],runtime['offline_state'][k])")
s=s.replace("extra=tuple(str(p.relative_to(ROOT))for p in(ROOT/'tests/browser').glob('*.py'))+", "extra=tuple(reference.IMPORTED_TOOLS)+tuple(str(p.relative_to(ROOT))for p in(ROOT/'tests/browser').glob('*.py'))+")
s=s.replace(" execution_pins=tuple(p for p in pins if not p.endswith('.tar.gz'))", " for path,digest in reference.IMPORTED_TOOLS.items():\n  require(sha(ROOT/path)==digest and hashlib.sha256(subprocess.check_output(['git','show','HEAD:'+path],cwd=ROOT)).hexdigest()==digest,'Reviewed transitive tool must equal current Git source')\n execution_pins=tuple(p for p in pins if not p.endswith('.tar.gz'))")
(D/'completed_wrapper.py').write_text(s)
(D/'wrapper.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='var/t1489/completed_wrapper.py',tofile='var/t1516_completed.py')))
