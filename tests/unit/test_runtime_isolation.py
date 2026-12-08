"""Offline process namespaces; no game login or socket is opened."""
import _paths
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]


class RuntimeIsolationTests(unittest.TestCase):
 def run_instance(self,directory,port):
  env=dict(os.environ,LRMM_RUNTIME=str(directory),LRMM_HTTP_PORT=str(port),
           LRMM_CONFIG=str(directory/'not-configured.json'),PYTHONDONTWRITEBYTECODE='1')
  code='''
import sys,json,socket
from unittest.mock import patch
sys.path.insert(0,'gateway')
with patch.object(socket,'socket',side_effect=AssertionError('No network in offline instance test')):
 import settings,bridge,standalone
 b=standalone.StandaloneBridge()
 assert b.phase=='offline' and b.client is None
 assert settings.RUNTIME==bridge.RUNTIME==standalone.RUNTIME
 assert b.log==settings.RUNTIME/'standalone-events.ndjson'
 assert b._starter_reward_registry._directory==settings.RUNTIME/'starter-reward-characters'
 b.epoch=9;b.advance_starter_reward_epoch()
 b.emit('phase',phase='offline')
 print(json.dumps(dict(runtime=str(settings.RUNTIME),port=settings.HTTP_PORT,epoch=b.starter_reward_epoch_high_water)))
'''
  result=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,env=env,
                        text=True,capture_output=True,check=True,timeout=15)
  return json.loads(result.stdout)
 def test_distinct_instance_logs_and_durable_epoch_do_not_cross(self):
  with tempfile.TemporaryDirectory() as tmp:
   a,b=Path(tmp)/'a',Path(tmp)/'b'
   one=self.run_instance(a,18801)
   saved={str(p.relative_to(a)):p.read_bytes() for p in a.rglob('*') if p.is_file()}
   two=self.run_instance(b,18802)
   self.assertEqual(one,dict(runtime=str(a.resolve()),port=18801,epoch=9))
   self.assertEqual(two,dict(runtime=str(b.resolve()),port=18802,epoch=9))
   self.assertEqual(saved,{str(p.relative_to(a)):p.read_bytes() for p in a.rglob('*') if p.is_file()})
   for directory in (a,b):
    rows=(directory/'standalone-events.ndjson').read_text().splitlines()
    self.assertEqual(len(rows),1)
    self.assertEqual(json.loads(rows[0])['epoch'],9)
 def test_default_paths_and_port_are_preserved_without_opening_bridge(self):
  env={k:v for k,v in os.environ.items() if k not in ('LRMM_RUNTIME','LRMM_HTTP_PORT','LRMM_CONFIG')}
  result=subprocess.run([sys.executable,'-B','-c',
   "import sys;sys.path.insert(0,'gateway');import settings;assert settings.RUNTIME==settings.ROOT/'var';assert settings.HTTP_PORT==18800;assert settings.CONFIG==settings.ROOT/'config.local.json'"],
   cwd=ROOT,env=env,text=True,capture_output=True,timeout=10)
  self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':unittest.main()
