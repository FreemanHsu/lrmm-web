"""An offline 66-row special shop, with two informational rows next to a potion."""
from argparse import ArgumentParser
import sys

from experience_controls import front, close, SOURCE
from offline_page import ROOT, run_page
from test_world_shell_offline import VIEWPORTS
from test_skills_browser import snapshot

sys.path.insert(0,str(ROOT/'tests/assets'))
from test_market_offers import rows


def verify(page,out,report):
    page.set_default_timeout(3500)
    page.evaluate("""async ([s,items])=>{
      const w=s.world, data=worldPreview.data;
      if(data.map!=='057')throw Error('expected initial map');
      s.entry_generation=1;s.map='057';
      w.map_collision={schema:1,status:'active',map:'057',epoch:s.epoch,entry_generation:1,revision:0,
        profile:MapCollision.PROFILE,map_sha256:data.region_metadata.source_sha256['map/057.xmp'],
        width:256,height:256,flags_b64:data.flags_b64,metadata_b64:data.metadata_b64,
        initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
      w.player.cell=[100,104];w.pets={};w.pet_roster_revision=0;
      for(const m of s.latest)m.cell=m.target=w.player.cell;
      worldPreview.live.get=worldPreview.live.post=()=>{__offlineForbidden.push('API');throw Error('No transport')};
      w.map='057';w.quests={169:1};w.quests_snapshot_complete=true;
      w.inventory.pocket={};w.player.gold=800000;
      w.entities={'5:7':{key:'5:7',kind:5,id:7,resource:57,cell:[97,104]}};
      const potion={item:8019,profile_id:'ordinary-8019-v1',max_count:1,generation:'ordinary-zero-v1'};
      const caps={57:{open:true,map:'057',name:'特殊道具商人',purchase_profiles:{8019:potion}}};
      const catalog={npc:7,resource:57,revision:1,request_id:'fixture',mode:0,tax_ratio:100,items};
      s.shop_capabilities=caps;s.shop_session={catalog,pending:null,uncertain:false};
      await worldPreview.live.sync(s,worldPreview.live.generation);worldPreview.setPaused(true);
    }""",[snapshot(),rows()])
    front(page,'shop-panel')
    listing=page.locator('#shop-items>div')
    assert listing.count()==66
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        for slot,label,price in [(19,'超级摆摊证',100),(20,'摆摊用地毯',250),(21,'解除诅咒药水',500000)]:
            row=listing.nth(slot)
            row.scroll_into_view_if_needed()
            text=row.inner_text()
            assert label in text and '基础价格：'+str(price) in text,(slot,text)
            if slot==21:
                row.get_by_role('button',name='选择购买').click(trial=True)
            else:
                assert '仅可查看报价' in text and not row.locator('button').count()
            assert row.evaluate("""el=>{
              const r=el.getBoundingClientRect(), p=el.closest('.play-panel').getBoundingClientRect();
              return r.left>=p.left&&r.right<=p.right+1&&r.bottom<=p.bottom+1&&r.top>=p.top&&
                r.bottom<=innerHeight&&!scrollY&&el.scrollWidth<=el.clientWidth+1&&
                el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            }"""),(width,slot)
        page.screenshot(path=out/f'{width}-quotes.png')
        report['checks'].append(dict(width=width,height=height,readonly=2,adjacent=1))
    assert not page.evaluate('__offlineForbidden')
    close(page,'shop-panel')
    report.update(synthetic=True,live=False)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'market-offers-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','tests/assets/test_market_offers.py',
        'tools/review_market_offers.py','tests/browser/test_skills_browser.py'),verify))
