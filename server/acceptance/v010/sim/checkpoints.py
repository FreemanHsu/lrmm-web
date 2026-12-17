"""Instrument only the temporary v010sim driver. Never patch the candidate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from run import HERE, ROOT, VAR, inputs

REFERENCE='276d5fa5b956ffd1c85d785860822150c65e037ff403d139283c0a67d54c9d00'
MARK = 'p.r.Reached[l] = s.active + p.r.Time.active()'
OUTPUT = """
                    if err:=enc.Encode(map[string]any{"Milestone":l,"Seed":s.seed,
                        "Class":p.Hero.Type,"Time":p.r.Time,"Active":p.r.Reached[l],
                        "Kills":p.r.Kills,"Used":p.r.Used,"Casts":p.r.Casts,
                        "Deaths":p.r.Deaths,"GP":p.Hero.Gold}); err!=nil {s.Fatal(err)}
"""
# The alternate policy changes decisions between fights only, not hit points,
# loot, movement speed, XP, prices or the production action handlers.
POLICY = """
    if !full {
        if h.Stats.HP*100 >= 58*combat.MaxHP(*h) {return}
        kind:=4338
        if p.item(kind).ID=="" && p.item(8344).ID!="" {kind=8344}
        if p.item(kind).ID=="" {
            s.home(p)
            s.sell(p)
            price:=s.unit(kind)
            if price<=0 || p.coins()<price+120 {s.Fatal("cannot fund HP supply")}
            before:=p.coins()
            s.buy(p,kind,min(40,(p.coins()-120)/price))
            p.r.GP.Potions+=before-p.coins()
        }
        s.act(p,economy.Command{Action:"use",Target:p.item(kind).ID})
        s.consume(p,kind)
        p.r.Time.Supply+=s.Use
        return
    }
"""


def build(target,policy):
    driver=target/'internal/session'
    route=driver/'v010sim_route_test.go'
    world=driver/'v010sim_world_test.go'
    def insert(path,key,suffix):
        src=path.read_text()
        if src.count(key)!=1:
            raise ValueError('unexpected driver')
        path.write_text(src.replace(key,key+suffix))
    insert(route,MARK,OUTPUT)
    if policy=='hp':
        insert(world,'func (s *simRun) heal(p *simActor, full bool) {\n\th := &p.Hero',POLICY)
    return hashlib.sha256(route.read_bytes()+world.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('policy',choices=('standard','hp'))
    ap.add_argument('out',type=Path)
    ap.add_argument('--trial',action='store_true')
    args=ap.parse_args()
    if args.out.exists():
        ap.error('use a fresh file')
    with tempfile.TemporaryDirectory(dir=VAR) as temp:
        target,digest=inputs(Path(temp),None)
        if digest!=REFERENCE:
            raise ValueError('unrecognised simulation input tree')
        driver=build(target,args.policy)
        out=Path(temp)/'trace.jsonl'
        params=json.loads((HERE/'web.json').read_bytes())
        seeds=[41] if args.trial else list(range(41,802,40))
        env=dict(os.environ,GOENV='off',GOWORK='off',GOPROXY='off',GOMAXPROCS='3',
                 GOPATH=str(ROOT/'var/s1/go'),GOCACHE=str(VAR/'balance-buildcache'),
                 LRMM_SIM_PRESET='standard',LRMM_SIM_EXPANDED='yes',LRMM_SIM_INTRO='',
                 LRMM_SIM_OUT=str(out),LRMM_SIM_SEEDS=','.join(map(str,seeds)),
                 LRMM_SIM_CLASSES='0,1,2,3',LRMM_SIM_PARAMS=json.dumps(params))
        env.pop('S1_TEST_DSN',None)
        subprocess.run(['go','test','-count=1','-v','-timeout=6h','-tags=v010sim',
                        '-run','^TestV010SimCampaign$','./internal/session'],cwd=target,env=env,check=True)
        with out.open() as src, args.out.open('x') as dst:
            meta=json.loads(next(src))
            meta.update(policy=args.policy,source_sha256=digest,driver_sha256=driver,seeds=seeds)
            print(json.dumps(meta,sort_keys=True),file=dst)
            for line in src:
                row=json.loads(line)
                if 'Milestone' in row or row['Mode']=='solo':
                    dst.write(line)


if __name__=='__main__':
    main()
