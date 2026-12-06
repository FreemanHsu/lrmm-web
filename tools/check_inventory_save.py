"""Opt-in read-only inventory SELECT through the existing private VM console.

Credentials are extracted in memory from the local original setup document.
Neither credentials nor raw console output are printed, saved, or put in argv.
Run only while holding the game's operation lease and after normal logout.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REMOTE = r'''
import socket,time,re,json,shlex
p=PAYLOAD
s=socket.socket(socket.AF_UNIX);s.settimeout(.3);s.connect('/Users/jun/lrmm-1707/console.sock')
def read_until(pattern, timeout=8):
    end=time.monotonic()+timeout;data=b''
    while time.monotonic()<end:
        try:
            chunk=s.recv(16384)
            if not chunk:raise RuntimeError('Console closed')
            data+=chunk
        except socket.timeout:pass
        text=data.decode(errors='replace')
        if re.search(pattern,text):return text
    stage='query' if 'LRMM_QUERY_DONE' in pattern else 'password_prompt' if 'Password:' in pattern else 'login_or_shell' if 'login:' in pattern else 'shell_prompt'
    raise RuntimeError('Console stage timed out; safe_stage='+stage)
def send(text):s.sendall((text+'\n').encode())
try:
    send('')
    prompt=read_until(r'login:|\[root@[^\r\n]+# ')
    logged_in='login:' in prompt
    if logged_in:
        send(p['system_user']);read_until(r'Password:');send(p['system_password'])
        read_until(r'\[root@[^\r\n]+# ')
    if p.get('operation')=='server_fingerprint':
        command='for LRMM_PID in $(pidof ZoneServer); do sha256sum /proc/$LRMM_PID/exe; done; sha256sum /root/mm2/server/zs1/ZoneServer; printf "\\nLRMM_QUERY_DONE:0\\n"'
        send(command)
    elif p.get('operation')=='login_fingerprint':
        probe="""import os,glob,pipes
for process in glob.glob('/proc/[0-9]*'):
 try:
  name=os.path.basename(os.readlink(process+'/exe'))
  if name not in ('LoginServer','GameManagerServer'): continue
  digest=os.popen('sha256sum '+pipes.quote(process+'/exe')).read().split()[0]
  print('LOGIN_PROCESS %s %s %s' % (name,process.rsplit('/',1)[1],digest))
 except OSError: continue
"""
        command='python -c '+shlex.quote(probe)+'; LRMM_READ_STATUS=$?; printf "\\nLRMM_QUERY_DONE:%s\\n" "$LRMM_READ_STATUS"'
        send(command)
    elif p.get('operation')=='core_configuration':
        # Only the reviewed numeric CORE_RATE key and file hashes are emitted.
        # Config files can contain secrets; never print their other contents.
        probe="""import os,glob,re,pipes
for process in glob.glob('/proc/[0-9]*'):
 try:
  if os.path.basename(os.readlink(process+'/exe'))!='ZoneServer': continue
  root=os.readlink(process+'/cwd')
  for name in ('zs.cfg','event.cfg'):
   path=root+'/'+name
   if not os.path.isfile(path): continue
   digest=os.popen('sha256sum '+pipes.quote(path)).read().split()[0]
   print('CORE_CONFIG_HASH %s %s %s' % (process.rsplit('/',1)[1],name,digest))
   if name=='zs.cfg':
    for value in re.findall(r'(?m)^\\s*CORE_RATE\\s*=\\s*([+-]?[0-9]+(?:\\.[0-9]+)?)\\s*$',open(path,'rb').read()):
     print('CORE_CONFIG_RATE %s %s' % (process.rsplit('/',1)[1],value))
 except OSError: continue
"""
        command='python -c '+shlex.quote(probe)+'; LRMM_READ_STATUS=$?; printf "\\nLRMM_QUERY_DONE:%s\\n" "$LRMM_READ_STATUS"'
        send(command)
    elif p.get('operation')=='npc_deployment':
        probe="""import os,glob,binascii,re,pipes
for process in glob.glob('/proc/[0-9]*'):
 try:
  if os.path.basename(os.readlink(process+'/exe'))!='ZoneServer': continue
  root=os.readlink(process+'/cwd')+'/script'
  for name in sorted(os.listdir(root)):
   if not name.endswith('.lua'): continue
   data=open(root+'/'+name,'rb').read()
   print('NPC_LUA %s %s %s %s %s' % (process.rsplit('/',1)[1],binascii.hexlify(root),binascii.hexlify(name),os.popen('sha256sum '+pipes.quote(root+'/'+name)).read().split()[0],len(re.findall('NPC_QUEST_295',data))))
 except OSError: continue
"""
        command='python -c '+shlex.quote(probe)+'; LRMM_READ_STATUS=$?; printf "\\nLRMM_QUERY_DONE:%s\\n" "$LRMM_READ_STATUS"'
        send(command)
    else:
        # Bash read -s prevents the database password from being echoed or recorded.
        command='read -s LRMM_DB_PASSWORD; export MYSQL_PWD="$LRMM_DB_PASSWORD"; mysql -u'+shlex.quote(p['db_user'])+' --batch --skip-column-names -e '+shlex.quote(p['query'])+'; LRMM_DB_STATUS=$?; unset MYSQL_PWD LRMM_DB_PASSWORD; printf "\\nLRMM_QUERY_DONE:%s\\n" "$LRMM_DB_STATUS"'
        send(command);time.sleep(.3);send(p['db_password'])
    output=read_until(r'LRMM_QUERY_DONE:[0-9]+',15)
    match=re.search(r'LRMM_QUERY_DONE:([0-9]+)',output)
    console_logged_out=False
    if logged_in or p.get('logout_existing',False):
        send('exit');read_until(r'login:');console_logged_out=True
    if not match or match.group(1)!='0':raise RuntimeError('Read-only query failed; sql_codes='+','.join(sorted(set(re.findall(r'ERROR ([0-9]+) \([A-Z0-9]+\)',output))))+'; categories='+','.join(sorted(set(re.findall(r'(?:^|\n)(ImportError|SyntaxError|NameError|TypeError|IOError|OSError|AttributeError):',output)))))
    rows=[list(map(int,line.strip().split('\t'))) for line in output.splitlines() if re.fullmatch(r'\d+\t\d+\t\d+\t\d+',line.strip())]
    fingerprints=[{'sha256':match[0],'path':match[1]} for match in re.findall(r'(?m)^([a-f0-9]{64})\s+(/(?:proc/[0-9]+/exe|root/mm2/server/zs1/ZoneServer))\s*$',output)]
    login_fingerprints=[{'process':name,'pid':int(pid),'sha256':digest} for name,pid,digest in re.findall(r'(?m)^LOGIN_PROCESS (LoginServer|GameManagerServer) ([0-9]+) ([a-f0-9]{64})\s*$',output)]
    npc_columns=[{'ordinal':int(a),'name':b} for a,b in re.findall(r'(?m)^([0-9]+)\tNPC_COL_([A-Za-z0-9_]+)\s*$',output)]
    tabular_rows=[list(map(int,line.strip().split('\t'))) for line in output.splitlines() if re.fullmatch(r'-?\d+(?:\t-?\d+)+',line.strip())]
    npc_scripts=[{'pid':int(a),'root_hex':b,'name_hex':c,'sha256':d,'candidate_295_literals':int(e)} for a,b,c,d,e in re.findall(r'(?m)^NPC_LUA ([0-9]+) ([a-f0-9]+) ([a-f0-9]+) ([a-f0-9]{64}) ([0-9]+)\s*$',output)]
    core_config_hashes=[{'pid':int(a),'file':b,'sha256':c} for a,b,c in re.findall(r'(?m)^CORE_CONFIG_HASH ([0-9]+) (zs.cfg|event.cfg) ([a-f0-9]{64})\s*$',output)]
    core_config_rates=[{'pid':int(a),'configured_core_rate':b} for a,b in re.findall(r'(?m)^CORE_CONFIG_RATE ([0-9]+) ([+-]?[0-9]+(?:\.[0-9]+)?)\s*$',output)]
    print(json.dumps({'rows':rows,'tabular_rows':tabular_rows,'npc_columns':npc_columns,'npc_scripts':npc_scripts,'fingerprints':fingerprints,'login_fingerprints':login_fingerprints,'core_config_hashes':core_config_hashes,'core_config_rates':core_config_rates,'read_only':True,'console_logged_out':console_logged_out}))
finally:s.close()
'''


def load_credentials(setup_doc):
    text = subprocess.check_output(['textutil', '-convert', 'txt', '-stdout', str(setup_doc)]).decode()
    system = re.search(r'系统登录账号为([^，。\s]+)，密码(?:为)?([^，。\s]+)', text)
    database = re.search(r'数据库(?:登录|链接)账号为([^，。\s]+)，密码(?:为)?([^，。\s]+)', text)
    if not system or not database:
        raise ValueError('Unable to locate setup credentials; no values displayed')
    return dict(system_user=system[1], system_password=system[2], db_user=database[1], db_password=database[2])


def run_console(payload):
    script = REMOTE.replace('PAYLOAD', repr(payload), 1)
    process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'], input=script,
                             text=True, capture_output=True, timeout=50)
    if process.returncode:
        categories=re.search(r'categories=([A-Za-z,]*)',process.stderr)
        sql_codes=re.search(r'sql_codes=([0-9,]*)',process.stderr)
        stage=re.search(r'safe_stage=(query|password_prompt|login_or_shell|shell_prompt)',process.stderr)
        raise RuntimeError('Private read-only query failed; safe categories: '+(categories[1] if categories else 'unknown')+'; sql_codes='+(sql_codes[1] if sql_codes else 'unknown')+'; stage='+(stage[1] if stage else 'unknown')+'; console output suppressed')
    return json.loads(process.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--setup-doc', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True, help='Passed live inventory report to compare')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.report.read_text())
    if report.get('status') != 'passed' or not report.get('ended_offline'):
        raise ValueError('Expected a passed test ending with normal logout')
    expected = next(step['inventory'] for step in reversed(report['steps']) if step['inventory'])
    credentials = load_credentials(args.setup_doc)
    query = (ROOT / 'docs/inventory-check.sql').read_text().strip()
    expected_query = 'SELECT item_idx,socket_type,socket_num,count FROM gamedata.u_item WHERE id_idx=1 AND hero_order=0 ORDER BY socket_type,socket_num;'
    if query != expected_query:
        raise ValueError('Inventory query differs from the reviewed read-only query')
    result = run_console({**credentials, 'query': query})
    rows = sorted(result['rows'])
    wanted = sorted([item['item'], kind, int(slot), item['count']]
                    for name, kind in [('pocket', 0), ('equipment', 2)]
                    for slot, item in expected[name].items())
    result.update(query=query, matches_live_inventory=rows == wanted,
                  expected_rows=len(wanted), actual_rows=len(rows),
                  live_report_sha256=hashlib.sha256(args.report.read_bytes()).hexdigest())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('read_only', 'matches_live_inventory', 'expected_rows', 'actual_rows')}))
    if rows != wanted:
        raise ValueError('Persisted inventory differs; inspect the sanitized result')


if __name__ == '__main__':
    main()
