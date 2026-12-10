"""T1597 fixed original two-WAV incremental pack; explicit local output, no network."""
from pathlib import Path
import argparse,hashlib,io,json,sys,wave,os,tempfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'gateway'))
from protocol import crypt,TABLE
PINS={
 'MixMaster.exe':'666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
 'data/script/Sound.sct':'8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872',
 'data/effect/0051.wav':'e8c6cfa908deae75941a0a553ba47e954ec4a18f6f2d1402ac5fa2c31b888d08',
 'data/effect/0159.wav':'9300734c18f8120cb72f14bf7eb22eb0108dedd43c4418b94e0c94ecb58bf365'}
EVIDENCE={'docs/evidence/t1596-battle-feedback-source/REVIEW.md':'a18231c632dd7e77b8fd9ea4fdea937e6876c5637f6845e39abcaea1941a3548',
 'docs/evidence/t1596-battle-feedback-source/evidence.json':'a8b9b33125f92e46b9cf41089e864b9b1c1bdddfa6c288f450d0346b5e793cd7'}
EXPECTED={51:(2,2,44100,115200,'NONE'),159:(2,2,22050,14715,'NONE')}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(v,m):
 if not v:raise ValueError(m)
def build_pack(client_root):
 source=Path(client_root);data={}
 for name,pin in PINS.items():
  b=(source/name).read_bytes();require(sha(b)==pin,'Original source SHA differs: '+name);data[name]=b
 for name,pin in EVIDENCE.items():require(sha((ROOT/name).read_bytes())==pin,'Frozen T1596 evidence differs')
 rows=[list(map(int,line.split()))for line in crypt(data['data/script/Sound.sct'],123,TABLE[500]).decode('gb18030').splitlines()if line.strip()]
 chosen=[r for r in rows if len(r)==2 and r[1]in(51,159)]
 require(chosen==[[40,51],[121,159]],'Exact original loaded sound slots')
 sounds={};files={}
 for n in(51,159):
  b=data[f'data/effect/{n:04}.wav']
  with wave.open(io.BytesIO(b))as w:
   shape=(w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes(),w.getcomptype());require(shape==EXPECTED[n],'Original PCM shape differs')
   pcm=w.readframes(w.getnframes());require(len(pcm)==shape[0]*shape[1]*shape[3],'Complete original PCM')
  name=f'{n:04}.wav';files[name]=b
  sounds[str(n)]=dict(id=n,file=name,sha256=sha(b),pcm_sha256=sha(pcm),bytes=len(b),channels=shape[0],sample_width=shape[1],sample_rate=shape[2],sample_frames=shape[3],duration_ms=1000*shape[3]/shape[2],loaded_sound_row=next(r for r in chosen if r[1]==n))
 pack=dict(schema_version=1,profile='original1707-drop-notice-5f-two-sounds-v1',source_sha256=dict(PINS),evidence_sha256=dict(EVIDENCE),sounds=sounds,trigger=dict(opcode=95,exact_length=3,item_drop_return_equal_1=159,core_drop_return_equal_1=51),limitations=['Original907 payload absent; never reconstruct actual flags','Browser playback and Windows mixer not measured','Notification is not inventory/GP/pet/XP or pickup proof'])
 js='(function(root){const p='+json.dumps(pack,separators=(',',':'))+';root.DROP_NOTICE_ASSETS=p;if(typeof module==="object"&&module.exports)module.exports=p;})(typeof window==="object"?window:globalThis);\n'
 files['drop-notice-assets.js']=js.encode()
 return pack,files
OUTPUT_NAMES={'0051.wav','0159.wav','drop-notice-assets.js','manifest.json'}
def checked_output(client_root, output):
 source=Path(client_root).resolve();requested=Path(output).absolute()
 require(not requested.is_symlink() and requested.resolve()==requested,'No symlink or alias output')
 out=requested;publish=out==ROOT/'web/drop-notice'
 require(publish or (out.is_relative_to(ROOT/'var/t1600') and out!=ROOT/'var/t1600'),'Explicit cache or isolated T1600 output only')
 require(publish or not out.exists(),'Fresh isolated output only')
 require(not out.is_relative_to(source) and not source.is_relative_to(out),'No source overlap')
 require(not out.exists() or out.is_dir(),'Directory required')
 if out.exists():require(set(p.name for p in out.iterdir()).issubset(OUTPUT_NAMES),'Unrelated output entries')
 for n in OUTPUT_NAMES:require(not (out/n).is_symlink() and (not (out/n).exists() or (out/n).is_file()),'Unsafe output file')
 return out,publish

def build(client_root,output):
 out,publish=checked_output(client_root,output)
 pack,files=build_pack(client_root)
 manifest=dict(profile=pack['profile'],source_sha256=dict(PINS),evidence_sha256=dict(EVIDENCE),outputs={n:dict(bytes=len(b),sha256=sha(b))for n,b in files.items()},audio_transcoded=False)
 files['manifest.json']=(json.dumps(manifest,indent=2)+'\n').encode()
 if publish and out.exists() and all((out/n).is_file() and (out/n).read_bytes()==b for n,b in files.items()):return pack
 out.parent.mkdir(parents=True,exist_ok=True)
 stage=Path(tempfile.mkdtemp(prefix='.drop-notice-',dir=out.parent))
 try:
  for n,b in files.items():(stage/n).write_bytes(b)
  checked_output(client_root,output)
  if publish and out.exists():
   for n in OUTPUT_NAMES:os.replace(stage/n,out/n)
  else:stage.rename(out)
 finally:
  if stage.exists():
   for p in stage.iterdir():p.unlink()
   stage.rmdir()
 return pack
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--client-root',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();build(a.client_root,a.output_dir)
