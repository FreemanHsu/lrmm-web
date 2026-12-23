"""One-way, never-in-place S9-A publication and compatibility rehearsal."""
import json
import os
from pathlib import Path
import re
import socket
import subprocess

from server.acceptance.client11 import lab
from server.acceptance.s8e.run import ARCHIVE, DATABASE, PROFILE
from .evidence import history, revision
from .build import guard, paths, verify, digest, owned, restricted_env, save

PG = Path('/opt/homebrew/opt/postgresql@17/bin')
OLD = 'cf894aff88bdd71aa1c43614d17122ce57067739dec2a4a1a98ae14781fdad48'
NEW = '14cd46abe5f2cb69b36ad941288494454d8b6d457b5a5f12bb5ce7b6645e9682'
READ = 'a4981e314cbff964b6019e08c376ce28c55458d380dc10a52d3808c0ccc9d139'
AUDIT = """SELECT json_build_object('rules',(SELECT count(*) FROM rule_revisions),
'audit',(SELECT count(*) FROM operator_audit),'receipts',(SELECT count(*) FROM operator_requests),
'assets',(SELECT encode(sha256(convert_to(string_agg(state::text,',' ORDER BY character_id),'utf8')),'hex') FROM character_assets),
'values',(SELECT data::json->'values' FROM rule_revisions ORDER BY version DESC LIMIT 1))"""


def load(token, pin):
    guard()
    dirs = paths(token)
    folder = owned(dirs['plan'],directory=True,private=True)
    path = owned(folder/'plan.json',private=True)
    assert digest(path)==pin
    plan = json.loads(path.read_bytes())
    assert plan['token']==token and plan['source']==lab.PINS[plan['candidate']]
    versions = plan['editions']
    assert versions['old']==versions['reject'] and versions['read']['manifest']==READ
    assert versions['old']['manifest']==OLD and versions['new']['manifest']==NEW
    assert len({r['binary'] for r in versions.values()})==3
    return folder,{tag:Site(tag,dirs[tag],data) for tag,data in versions.items()}


class Site(lab.Installation):
    def __init__(self, tag, root, proof):
        self.tag, self.proof = tag,proof
        self.root = owned(root,directory=True,private=True)
        self.profile = root/PROFILE
        self.app, self.control = owned(root/'lrmm'),owned(root/'control')
        self.signatures = {p:digest(p) for p in [self.app,self.control]}
        assert self.signatures[self.app]==proof['binary']
        assert self.signatures[self.control]==digest(lab.ROOT/'server/deploy/control')
        assert digest(owned(root/'prepare'))==digest(lab.ROOT/'server/deploy/prepare')
        self.bin = PG.resolve(strict=True)
        self.psql = self.bin/'psql'
        self.data, self.SOCKET = self.profile/'data',self.profile/'socket'
        verify(root,proof['package'])
        assert not os.path.lexists(self.profile/'network.json')

    def control_output(self,*args):
        assert digest(self.control)==self.signatures[self.control]
        assert digest(self.app)==self.signatures[self.app]
        return subprocess.run([self.control,*args],cwd=self.root,env=restricted_env(),check=True,
                              capture_output=True,timeout=180,text=True).stdout.strip().splitlines()[-1]

    def setup(self, restore=None):
        assert (self.tag=='old')==(restore is None)
        assert not os.path.lexists(self.root/'var')
        subprocess.run([self.root/'prepare',PG],cwd=self.root,env=restricted_env(),check=True)
        if restore:
            self.call('adopt-restored',str(restore))
        else:
            self.call('init')
        owned(self.profile,directory=True,private=True)
        assert not os.path.lexists(self.profile/'network.json')
        path,self.system_id = owned(self.profile/'cluster.id').read_text().split()
        assert path==str(self.root) and self.system_id.isdecimal()
        owned(self.data,directory=True,private=True)
        owned(self.SOCKET,directory=True,private=True)
        self.call('db-start')

    def start(self):
        assert self.tag!='reject'
        for family,host,port in [(socket.AF_INET6,'::1',18974),(socket.AF_INET,'127.0.0.1',18975)]:
            with socket.socket(family) as sock:
                sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
                sock.bind((host,port))
        self.call('start')
        self.pids = self.health()
        self.baseline, = self.query(lab.BASELINE)
        assert self.baseline['schema']==15 and self.baseline['manifest']==self.proof['manifest']
        assert self.baseline['active']==0
        assert self.baseline['rules_digest']==revision(1,self.proof['manifest'])['digest']
        if self.tag=='old':
            assert history(self)==[revision(1,OLD)]

    def archive(self, folder):
        assert self.check()['active']==0
        self.call('stop')
        self.call('db-start')
        counts, = self.query(lab.BASELINE)
        assert counts['active']==0 and counts['manifest']==self.proof['manifest']
        name = self.control_output('backup')
        assert ARCHIVE.fullmatch(name)
        backup = owned(self.profile/'backups'/name,directory=True)
        meta = json.loads(owned(backup/'metadata.json').read_bytes())
        assert meta['sha256']==digest(owned(backup/'database.dump'))
        assert meta['software_sha256']==self.proof['binary'] and meta['database']==DATABASE
        for field in ('manifest','rules_digest','rules_version','accounts','characters','gold','bank'):
            assert meta[field]==counts[field],field
        restore = Path(self.control_output('restore',name))
        assert restore.parent==self.root/'var/s1/restores' and re.fullmatch('r[a-f0-9]{8}',restore.name)
        assert json.loads(owned(restore/'restored.json',private=True).read_bytes())==meta
        self.call('stop')
        save(folder/(self.tag+'-backup.json'),dict(name=name,sha256=meta['sha256'],counts=counts,
             restore=restore.name,cluster=self.system_id))
        return restore,counts

    def change(self, action, prior, failure=''):
        assert not os.path.lexists(self.profile/'server.pid')
        assert digest(self.app)==self.proof['binary']
        env = dict(restricted_env(),LRMM_FROM=prior,LRMM_TO=self.proof['manifest'])
        result = subprocess.run([self.app,action,'candidate'],cwd=self.root,env=env,timeout=90,
                                capture_output=True,text=True)
        if failure:
            assert result.returncode!=0 and failure in result.stderr,(action,result.returncode,result.stderr[-250:])
            return failure
        assert result.returncode==0 and self.proof['manifest'] in result.stdout,(action,result.stderr[-250:])
        return result.stdout.strip()

    def fault(self, enable):
        # Match store.TestInterruptedActivation. Never attach this to the original cluster.
        assert self.tag=='new' and self.proof['manifest']==NEW
        assert not os.path.lexists(self.profile/'server.pid')
        assert self.query(lab.BASELINE)[0]['manifest']==OLD
        ddl = ("ADD CONSTRAINT c11_interrupt CHECK (operator_name<>'offline') NOT VALID" if enable
               else 'DROP CONSTRAINT c11_interrupt')
        stmt = f"""BEGIN;
        SELECT 1/((current_database()='{DATABASE}' AND current_user='lrmm_s1'
            AND inet_client_addr() IS NULL AND current_setting('data_directory')='{self.data}'
            AND current_setting('listen_addresses')='' AND current_setting('port')='55437'
            AND current_setting('unix_socket_directories')='{self.SOCKET}'
            AND system_identifier::text='{self.system_id}'
            AND (SELECT data::json->>'manifest' FROM rule_revisions ORDER BY version DESC LIMIT 1)='{OLD}'
            AND NOT EXISTS(SELECT FROM login_leases WHERE expires_at>now())
            AND pg_try_advisory_xact_lock(18801,57))::int) FROM pg_control_system();
        ALTER TABLE public.operator_requests {ddl}; COMMIT;"""
        subprocess.run([self.psql,'-XqAtw','-v','ON_ERROR_STOP=1','-h',self.SOCKET,'-p','55437',
                        '-U','lrmm_s1','-d',DATABASE,'-f','-'],cwd=self.root,input=stmt,text=True,
                       check=True,capture_output=True,timeout=30,env=restricted_env())


def publish(folder, old, new):
    prior = history(old)
    restore,counts = old.archive(folder)
    new.setup(restore)
    assert new.system_id!=old.system_id and new.query(lab.BASELINE)==[counts]
    assert history(new)==prior
    before, = new.query(AUDIT)
    inspect = new.change('inspect',OLD)
    new.fault(True)
    interrupted = new.change('activate',OLD,'c11_interrupt')
    assert new.query(AUDIT)==[before] and new.query(lab.BASELINE)==[counts]
    assert history(new)==prior
    new.fault(False)
    success = new.change('activate',OLD)
    after, = new.query(AUDIT)
    assert after==dict(before,**{k:before[k]+1 for k in ('rules','audit','receipts')})
    activated = revision(counts['rules_version']+1,NEW)
    assert history(new)==prior+[activated]
    new.start()
    assert new.baseline==dict(counts,manifest=NEW,rules_version=counts['rules_version']+1,
                              rules_digest=activated['digest'])
    save(folder/'publication.json',dict(inspect=inspect,interrupted=interrupted,success=success,
                                        before=before,after=after,cluster=new.system_id,revision=activated))


def downgrade(folder, new, reject, read):
    prior = history(new)
    restore,counts = new.archive(folder)
    assert len({s.data for s in (new,reject,read)})==len({s.SOCKET for s in (new,reject,read)})==3
    reject.setup(restore)
    assert reject.system_id!=new.system_id and reject.query(lab.BASELINE)==[counts]
    before, = reject.query(AUDIT)
    codes = {}
    for action in ('inspect','rollback'):
        codes[action] = reject.change(action,NEW,'incompatible companion 232')
        assert reject.query(AUDIT)==[before] and reject.query(lab.BASELINE)==[counts]
        assert history(reject)==prior
    reject.call('stop')
    assert not os.path.lexists(reject.data/'postmaster.pid')
    assert not os.path.lexists(reject.SOCKET/'.s.PGSQL.55437')
    read.setup(restore)
    # adopt-restored copies the same stopped PGDATA twice, preserving its system_identifier.
    assert read.system_id==reject.system_id!=new.system_id and history(read)==prior
    assert read.query(AUDIT)==[before] and read.query(lab.BASELINE)==[counts]
    inspection = read.change('inspect',NEW)
    activation = read.change('activate',NEW)
    assert read.query(AUDIT)==[dict(before,**{k:before[k]+1 for k in ('rules','audit','receipts')})]
    activated = revision(counts['rules_version']+1,READ)
    assert history(read)==prior+[activated]
    read.start()
    assert read.baseline==dict(counts,manifest=READ,rules_version=counts['rules_version']+1,
                               rules_digest=activated['digest'])
    save(folder/'deactivated.json',dict(inspect=inspection,activation=activation,cluster=read.system_id,revision=activated,restore=restore.name,data=str(read.data)))
    save(folder/'downgrade.json',dict(rejected=codes,unchanged=before,cluster=reject.system_id,restore=restore.name,data=str(reject.data)))
