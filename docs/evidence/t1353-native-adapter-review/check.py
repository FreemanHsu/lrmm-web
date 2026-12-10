"""Source AST only. Never imports bridge/settings or starts any service."""
import ast, hashlib, json
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web'); OUT=ROOT/'var/t1353'
FILES=['gateway/bridge.py','gateway/settings.py','gateway/standalone.py','tests/unit/test_event_stream.py','tests/unit/test_chat_log_privacy.py','tests/unit/test_runtime_isolation.py','tests/unit/test_settings.py','docs/CONTRACTS.md','docs/tasks/T1346-native-passive-observer-contract.md']
sources={p:(ROOT/p).read_bytes() for p in FILES}
sha=lambda b:hashlib.sha256(b).hexdigest()
tree=ast.parse(sources['gateway/bridge.py'])
main=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='main')
bridge=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Bridge')
methods={n.name:n for n in bridge.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
source=sources['gateway/bridge.py'].decode()
listen=[n.lineno for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='start_server']
tries=[n.lineno for n in ast.walk(main) if isinstance(n,ast.Try)]
proxy=ast.get_source_segment(source,methods['proxy'])
settings=ast.parse(sources['gateway/settings.py'])
settings_reads=[]
for n in settings.body:
 if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
  if any(isinstance(a,ast.Call) and isinstance(a.func,ast.Attribute) and a.func.attr=='read_text' for a in ast.walk(n)):
   settings_reads.append(n.name)
result={'scope':'source-only existing entrypoint review, not final new mode acceptance',
 'listener_lines':listen,'main_try_lines':tries,
 'existing_listeners_outside_cleanup_try':bool(listen and tries and max(listen)<min(tries)),
 'proxy_uses_injectable_Session':'Session(self,upstream,port)' in proxy,
 'proxy_registers_connection_handler_in_Bridge_tasks':'self.task(' in proxy,
 'private_vm_host_literal_present':"'192.168.134.1'" in source,
 'allowed_peer_literal_present':"'192.168.134.128'" in proxy,
 'loopback_upstream_literal_present':"open_connection('127.0.0.1',PORTS[port])" in proxy,
 'configuration_read_functions':settings_reads,
 'source_sha256':{p:sha(b) for p,b in sources.items()},
 'read_end_sha256':{p:sha((ROOT/p).read_bytes()) for p in FILES},
 'native_modules_excluded_from_drift_assertion':'root is fixing T1351; no native source executed here'}
assert result['existing_listeners_outside_cleanup_try']
assert result['proxy_uses_injectable_Session'] and not result['proxy_registers_connection_handler_in_Bridge_tasks']
assert settings_reads==['local_config']
(OUT/'source-review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('source_sha256','read_end_sha256')},indent=2))
