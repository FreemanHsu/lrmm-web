"""Reuse T250's bounded chunked, echo-safe, fresh-login-only SELECT transport.
Local trusted callers supply an exact query allowlist; no arbitrary shell API.
"""
import ast
import json
from pathlib import Path
import subprocess
SOURCE=Path(__file__).with_name('check_starter_reward_save.py')


def run_fixed_query(credentials, query, *, allowed_queries):
    fields={'system_user','system_password','db_user','db_password'}
    if type(credentials) is not dict or set(credentials)!=fields or any(type(v) is not str or not v or len(v)>1024 or any(c in v for c in '\n\r\0') for v in credentials.values()):
        raise ValueError('Invalid private transport fields')
    if type(query) is not str or query not in allowed_queries or not query.startswith('SELECT ') or len(query.encode())>12000 or any(c in query for c in '\n\r\0'):
        raise ValueError('Only exact reviewed SELECT permitted')
    tree=ast.parse(SOURCE.read_text())
    remote=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='REMOTE' for t in n.targets))
    script=remote.replace('PAYLOAD',repr(dict(credentials,query=query)),1)
    process=subprocess.run(['ssh','-o','BatchMode=yes','mini','python3','-'],input=script,text=True,capture_output=True,timeout=50)
    if process.returncode or len(process.stdout.encode())>2*1024*1024:raise RuntimeError('Owned console transport failed; output suppressed')
    result=json.loads(process.stdout)
    if type(result) is not dict or result.get('read_only') is not True:raise RuntimeError('Unexpected console result; output suppressed')
    return result
