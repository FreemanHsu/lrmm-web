"""Six-hour scheduler without launchd changes. No production path or arbitrary command."""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

ROOT = Path('/Users/jun/lrmm-v010')
PROFILE = ROOT/'var/s1/candidate'
ARCHIVES = PROFILE/'backups'
INTERVAL = 21600
NAME = re.compile(r'b-\d{8}T\d{6}Z-[0-9a-f]{16}')
ENV = {'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LC_ALL':'C','HOME':'/Users/jun'}


def check(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    check(path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'file')
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def verify(folder,software):
    check(folder.resolve()==folder and NAME.fullmatch(folder.name) and
          folder.stat().st_uid==os.getuid() and folder.stat().st_mode&0o077==0,'folder')
    info,dump = folder/'metadata.json',folder/'database.dump'
    for f in (info,dump):
        check(f.is_file() and f.resolve()==f and f.stat().st_uid==os.getuid() and
              f.stat().st_mode&0o077==0 and f.stat().st_nlink==1,'unsafe file')
    check(info.stat().st_size<=16384,'metadata length')
    data = json.loads(info.read_bytes())
    check(data['database']=='lrmm_s1_candidate' and data['name']==folder.name and
          data['software_sha256']==software and data['completed_at']>=data['at']>0 and
          data['bytes']==dump.stat().st_size>0 and data['sha256']==digest(dump),'integrity')
    return data


def rotation(entries,now):
    """Keep every snapshot for 7 days, then the newest per UTC day through day 30.
    Return a plan only. Removal requires a separately verified external copy."""
    seen,keep,older = set(),[],[]
    for m in sorted(entries,key=lambda x:x['at'],reverse=True):
        at = m['at']/1000
        day = dt.datetime.fromtimestamp(at,dt.timezone.utc).date()
        check(at<=now+5,'future archive')
        if len(keep)<2 or now-at<7*86400 or (day not in seen and now-at<30*86400):
            keep.append(m['name'])
        else:
            older.append(m['name'])
        seen.add(day)
    return dict(retain=keep,review=older)


def emit(event,**data):
    record = dict(event=event,ts=time.time(),**data)
    print(json.dumps(record,sort_keys=True),flush=True)


def backup(software):
    check(shutil.disk_usage(PROFILE).free>=20*1024**3,'space')
    result = subprocess.check_output([ROOT/'control','scheduled'],env=ENV,timeout=1250,text=True).strip()
    check(NAME.fullmatch(result),'archive name')
    data = verify(ARCHIVES/result,software)
    delta = time.time()-data['at']/1000
    check(0<=delta<1300,'snapshot time')
    return data


def run(cycles):
    check(ROOT==Path.cwd()==ROOT.resolve() and PROFILE==PROFILE.resolve(),'root')
    check(subprocess.check_output(['sysctl','-n','hw.model'],text=True).strip()=='Mac16,10','machine')
    check((PROFILE/'cluster.id').read_bytes()==(ROOT/'var/s7/fixture.id').read_bytes(),'cluster')
    check((PROFILE/'cluster.id').read_text().startswith(str(ROOT)+' '),'profile')
    software = digest(ROOT/'lrmm')
    with (PROFILE/'cycle.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        start = time.monotonic()
        emit('start',software=software,pid=os.getpid(),cycles=cycles,interval=INTERVAL)
        for n in range(cycles+1):
            due = start+n*INTERVAL
            while time.monotonic()<due:
                if (PROFILE/'STOP-BACKUPS').exists():
                    emit('stopped')
                    return
                time.sleep(min(30,max(0,due-time.monotonic())))
            for attempt in range(3):
                try:
                    check(digest(ROOT/'lrmm')==software,'software changed')
                    record = backup(software)
                    emit('initial' if n==0 else 'scheduled',cycle=n,elapsed=time.monotonic()-start,
                         delay=time.monotonic()-due,archive=record['name'],at=record['at'],
                         completed_at=record['completed_at'],size=record['bytes'],sha256=record['sha256'])
                    break
                except Exception as exc:
                    emit('alert',cycle=n,attempt=attempt+1,error=type(exc).__name__)
                    if attempt==2:
                        raise
                    time.sleep(60)
        entries = [verify(p,software) for p in ARCHIVES.iterdir() if NAME.fullmatch(p.name)]
        emit('rotation',**rotation(entries,time.time()))
        emit('complete')


if __name__=='__main__':
    os.umask(0o077)
    ap = argparse.ArgumentParser()
    ap.add_argument('--cycles',type=int,choices=range(1,29),default=4)
    run(ap.parse_args().cycles)
