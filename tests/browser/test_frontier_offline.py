"""All expansion maps in Chrome, real static assets with synthetic world snapshots."""
import argparse
import json
from offline_page import ROOT, run_page
from test_skills_browser import snapshot


def verify(page,out,report):
    ids=[key for file in ('map-frontier.json','map-travel.json')
         for key in json.loads((ROOT/'tools'/file).read_text())['maps']]
    assert len(set(ids))==len(ids)==25
    page.set_viewport_size(dict(width=1366,height=768))
    assert page.evaluate('Object.keys(MAP_WORLDS).length===15 && mapBGMUI.packValid')
    assert page.locator('#daily-destination option').evaluate_all('a=>a.map(n=>n.value)').count('015')==1
    seed=snapshot()
    seed['world']['player']['name']='静态地图核验'
    seed['world']['entities']={}
    page.evaluate('s=>window.frontierSeed=s',seed)
    report['maps']={}
    for i,key in enumerate(ids):
        folder=ROOT/'web/maps'/key
        world=json.loads((folder/'world.json').read_text())
        start=world['spawn']
        info=page.evaluate("""async ([id,seq,cell,hash,flags,meta])=>{
          const s=structuredClone(frontierSeed),v=worldPreview,live=v.live;
          s.epoch+=seq;s.entry_generation=seq;s.map=s.world.map=id;
          s.world.map_collision={schema:1,status:'active',map:id,epoch:s.epoch,entry_generation:seq,revision:0,
            profile:MapCollision.PROFILE,map_sha256:hash,width:256,height:256,flags_b64:flags,metadata_b64:meta,
            initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
          for(const m of s.latest)m.cell=m.target=cell;
          await live.sync(s,live.generation);
          v.setPaused(true);v.render();
          return {ready:live.ready,map:v.data.map,collision:live.collision.status,
            resident:Object.keys(MAP_WORLDS).filter(Frontier.has).length,
            label:v.data.label,track:mapBGMUI.maps[id],objects:v.data.objects.length,
            hints:MINIMAPS.maps[id].hints.length};
        }""",[key,i+1,start,world['region_metadata']['source_sha256'][f'map/{key}.xmp'],world['flags_b64'],world['metadata_b64']])
        report['maps'][key]=info
        if key in ('183','184'):
            assert info['track']==4 and info['hints']==0,info
        if key=='115':
            assert info['track']==8 and info['hints']==1,info
        assert info['map']==key and info['ready'] and info['collision']=='active' and 1<=info['resident']<=3,info
        assert info['label']==world['label'] and info['objects']==len(world['objects'])
        page.wait_for_function("id=>document.getElementById('minimap-map-name').innerText.includes(id)",arg=key)
        if key in ('015','060','084','161','115','183','184'):
            page.screenshot(path=out/(key+'.png'))
    report['checks'].append('25 synthetic entries with collision, map textures, minimap and music bindings')
    assert page.evaluate("""async()=>{
      const v=worldPreview;
      const a=v.switchMap('015'),b=v.switchMap('021');
      await Promise.all([a,b]);
      return v.data.map==='021'&&Object.keys(MAP_WORLDS).filter(Frontier.has).length<=3;
    }""")
    report['checks'].append('last requested map wins over a concurrent previous atlas load')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'t1802-frontier-',
        ['tests/browser/test_frontier_offline.py','tools/map-frontier.json','tools/map-travel.json'],verify))
