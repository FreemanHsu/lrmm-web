"""T330 opt-in root-owned normal movement, refresh and one connection recovery.

No synthetic game events, inventory actions, dialogue, combat, SQL or process
control. The existing dedicated slot1 is selected through the normal UI.
Import/help/fingerprint mode does not access the gateway.
"""
import argparse
import base64
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = 'http://127.0.0.1:18800'
NAME = '1707120701'
PROFILE = 'registered-map-regions-static-label-v1'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def sources():
    paths = set((ROOT/'gateway').glob('*.py')) | set((ROOT/'web').glob('*.js'))
    paths.update((ROOT/'web').glob('*.css'))
    paths.update((ROOT/'web').glob('*.html'))
    paths.update((ROOT/'web').glob('maps/*/world-data.js'))
    paths.update((ROOT/'web').glob('maps/*/world.json'))
    paths.update({Path(__file__), ROOT/'web/world.json', ROOT/'tools/map-registered-regions.json',
                  ROOT/'gateway/cipher-table.json', ROOT/'assets-manifest.json'})
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def assets(state):
    world = state['world']
    inventory = copy.deepcopy(world['inventory'])
    # Existing timed items may lose duration naturally; identity/quantity/slot stay exact.
    for rows in inventory.values():
        for item in rows.values():
            item.pop('duration', None)
    return {'gold': world['player']['gold'], 'inventory': inventory,
            'pets': {k: {'storage': p['storage'], 'slot': p['slot'], 'record_hex': p['record_hex']}
                     for k, p in world['pets'].items()}}


def collision(state):
    require(state['world']['player']['name'] == NAME, 'Dedicated character required')
    c = state['world']['map_collision']
    require(c['schema'] == 1 and c['status'] == 'active' and c['map'] == state['world']['map']
            and c['map'] in ('057','111','112','130') and c['epoch'] == state['epoch']
            and c['profile'] == PROFILE and c['complete'] is False
            and c['scope'] == 'static_regions_and_observed_npc_primary', 'Active collision identity mismatch')
    require((c['width'],c['height']) == (256,256), 'Unexpected collision dimensions')
    require(len(base64.b64decode(c['flags_b64'],validate=True)) == 65536 and
            len(base64.b64decode(c['metadata_b64'],validate=True)) == 131072, 'Incomplete collision grid')
    return c


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Unexpected local redirect')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--exclusive-root-lease', action='store_true')
    p.add_argument('--allow-move-and-recovery', action='store_true')
    p.add_argument('--loaded-source-digest')
    p.add_argument('--output')
    p.add_argument('--print-source-digest', action='store_true')
    args = p.parse_args(argv)
    source = sources()
    asset_manifest = json.loads((ROOT/'assets-manifest.json').read_text())['files']
    if args.print_source_digest:
        require(not any((args.exclusive_root_lease,args.allow_move_and_recovery,args.loaded_source_digest,args.output)),
                'Fingerprint mode is offline only')
        print(digest(source)); return 0
    require(args.exclusive_root_lease and args.allow_move_and_recovery and
            args.loaded_source_digest == digest(source) and args.output, 'Explicit root lease and loaded fingerprint required')
    out = Path(args.output).resolve()
    require(out.is_relative_to(ROOT/'var') and not out.exists(), 'Fresh output under var required')
    out.mkdir(parents=True)
    head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    report = dict(tool='T330',status='running',actual_game_server=True,synthetic_events=False,
        started_utc=datetime.now(timezone.utc).isoformat(),commit=head,source_sha256=source,
        source_digest=digest(source),loaded_source_attested_by_root=True,
        steps=[],requests=[],static_response_sha256={},errors=[],ended_offline=False,
        limitations=['Actual EE is reported only when received; no injected EE.',
                    'Current registered-map primary counters only; full client collision remains incomplete.',
                    'Timed inventory duration excluded, other item fields and full pet records compared.',
                    'No SQL or asset-changing action; movement/reentry is not a general persistence audit.'])
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    page = browser = None
    owned = False
    stage = 'preflight'
    posted = set()
    baseline = None
    def save():
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    def state():
        with opener.open(ORIGIN+'/api/state',timeout=5) as response:return json.load(response)
    def frozen():
        require(sources() == source and subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==head,
                'Frozen code or resources changed')
    def record(label):
        s=state(); world=s.get('world')
        row={k:copy.deepcopy(s.get(k)) for k in ('phase','ready','epoch','retry','map','latest','transport','packet_counts','starter_reward')}
        row['step']=label
        if world:
            row.update(player=copy.deepcopy(world['player']),assets=assets(s),collision=copy.deepcopy(collision(s)))
            if baseline is not None:require(assets(s)==baseline,'Protected assets changed')
        report['steps'].append(row);save();return s
    def wait(predicate, timeout=55):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            s=state()
            if predicate(s):return s
            require(s['phase']!='failed','Gateway failed during bounded wait')
            page.wait_for_timeout(100)
        raise ValueError('Timed out waiting for authoritative state')
    def select_current():
        s=wait(lambda s:s['phase']=='selecting' and s.get('character_selection'))
        rows=s['character_selection']['characters']
        require(any(r['slot']==1 and r['name']==NAME and r['type']==0 for r in rows),'Dedicated slot not present')
        page.wait_for_function('characterSelectionUI?.visible && characterSelectionUI.valid')
        page.locator('#character-selection input[type="radio"][value="1"]').check()
        page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        wait(lambda s:s['phase']=='online' and s['ready'])
        page.wait_for_function('worldPreview.live.ready && worldPreview.liveWorld?.map_collision?.status === "active"')
    def matching_view():
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            s=state();c=collision(s)
            result=page.evaluate('''c=>{const w=worldPreview,bytes=Uint8Array.from(atob(c.flags_b64),x=>x.charCodeAt(0));
              return {flags:bytes.length===w.nav.flags.length&&bytes.every((v,i)=>v===w.nav.flags[i]),
                source:w.data.region_metadata?.source_sha256['map/'+c.map+'.xmp']===c.map_sha256,
                ready:w.live.ready&&w.live.epoch===c.epoch,name:w.liveWorld?.player.name,
                projection:w.liveWorld?.map_collision,cell:[w.sim.player.cell.x,w.sim.player.cell.y]};}''',c)
            if result['flags'] and result['source'] and result['ready'] and result.get('name')==NAME and result.get('projection')==c:
                return {k:v for k,v in result.items() if k!='projection'}
            page.wait_for_timeout(100)
        raise ValueError('Browser did not receive the current authoritative collision projection')
    def click_cell(cell):
        xy=page.evaluate('''c=>{const p=worldPreview.screen({x:c[0],y:c[1]}),canvas=document.getElementById('world'),r=canvas.getBoundingClientRect();
          return {x:p.x*r.width/canvas.width,y:p.y*r.height/canvas.height};}''',cell)
        page.locator('#world').click(position=xy)
    def move_to(cell):
        count=state()['packet_counts'].get('zone:send:114',0)
        click_cell(cell)
        wait(lambda s:s['packet_counts'].get('zone:send:114',0)==count+1 and
             any(u['slot']==0 and u['target']==cell for u in s['latest']))
        page.wait_for_function('''c=>{const w=worldPreview,a=w.sim.player;
          return !w.live.pending.size&&a.cell.x===c[0]&&a.cell.y===c[1]&&!a.route.length&&!a.action;}''',arg=cell)
        require(state()['world']['map']==report['initial_map'],'Unexpected map transition')
        matching_view()
    def guard(route):
        request=route.request;u=urlsplit(request.url);path=u.path
        allowed=False
        if u.scheme=='http' and u.netloc=='127.0.0.1:18800':
            if request.method=='GET':
                candidate=(ROOT/'web'/path.lstrip('/')).resolve() if path!='/' else ROOT/'web/index.html'
                allowed=path in ('/api/state','/api/config','/api/events') or (
                    not path.startswith('/api') and candidate.is_relative_to(ROOT/'web') and candidate.is_file())
            elif request.method=='POST':
                expected={'login':'/api/login','select':'/api/characters/select','move_out':'/api/move',
                          'move_back':'/api/move','fault':'/api/fault','recover_select':'/api/characters/select',
                          'logout':'/api/logout'}.get(stage)
                allowed=path==expected and stage not in posted
                if allowed:
                    body=request.post_data_json
                    if path=='/api/login':allowed=body=={'select_character':True}
                    elif path=='/api/characters/select':
                        s=state();sel=s.get('character_selection') or {}
                        allowed=body=={'epoch':s['epoch'],'selection_id':sel.get('selection_id'),'slot':1,'name':NAME}
                    elif path=='/api/move':
                        s=state();owner=next(u for u in s['latest'] if u['slot']==0)
                        allowed=body=={'epoch':s['epoch'],'actors':[{
                            'slot':0,'generation':owner['generation'],'target':report['move_target']}]}
                    elif path=='/api/fault':allowed=body=={'outage_ms':800}
                    elif path=='/api/logout':allowed=body=={}
                    if allowed:posted.add(stage);report['requests'].append({'stage':stage,'path':path});save()
        if allowed:route.continue_()
        else:report['errors'].append({'blocked_request':path,'method':request.method,'stage':stage});route.abort()
    def response(r):
        path=urlsplit(r.url).path
        if r.status==200 and not path.startswith('/api'):
            observed=hashlib.sha256(r.body()).hexdigest()
            relative='index.html' if path=='/' else path.lstrip('/')
            expected=source.get('web/'+relative) or asset_manifest.get(relative,{}).get('sha256')
            if expected is not None and expected!=observed:
                report['errors'].append({'static_response_mismatch':path})
            report['static_response_sha256'][path]=observed
    try:
        before=state()
        require(before['phase']=='offline' and before['world'] is None and not before['connected'] and not before['ready'],
                'Exclusive idle gateway required')
        report['offline_before']={k:before[k] for k in ('epoch','retry','transport')}
        frozen()
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            browser=playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                headless=True,args=['--disable-background-networking'])
            report['browser']=browser.version
            context=browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
            context.route('**/*',guard)
            context.route_web_socket('**/*',lambda ws:ws.close())
            page=context.new_page();page.set_default_timeout(20000)
            page.on('pageerror',lambda error:report['errors'].append({'pageerror':type(error).__name__}))
            page.on('response',response)
            page.goto(ORIGIN+'/');page.wait_for_function('!!window.worldPreview && !!window.characterSelectionUI')
            stage='login';owned=True;page.locator('#character-login').click()
            wait(lambda s:s['phase']=='selecting' and s.get('character_selection'))
            stage='select';select_current()
            first=state();baseline=assets(first)
            require(len(first['latest'])==1 and all(p['storage']==1 for p in first['world']['pets'].values()),
                    'This bounded movement test requires no active pets')
            report['initial_map']=first['world']['map'];report['assets_before']=baseline
            initial_cell=list(first['world']['player']['cell']);report['initial_cell']=initial_cell
            record('online_before');matching_view()
            # Choose a nearby clear destination from current actual navigation, away from entities and exits.
            target=page.evaluate('''()=>{const w=worldPreview,p=w.sim.player.cell,entities=Object.values(w.liveWorld.entities);
              for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){const c={x:p.x+dx,y:p.y+dy};
                if(c.x<3||c.y<3||c.x>252||c.y>252||!w.nav.walkable(c)||entities.some(e=>Math.max(Math.abs(e.cell[0]-c.x),Math.abs(e.cell[1]-c.y))<3))continue;
                if(w.nav.findNative(p,c).status==='ok')return [c.x,c.y];}return null;}''')
            require(target is not None,'No nearby safe visible target; do not invent a route')
            stage='move_out';report['move_target']=target;move_to(target);record('adjacent_move_confirmed')
            stage='move_back';report['move_target']=initial_cell;move_to(initial_cell);record('returned_confirmed')
            # Normal UI rejection. No protocol injection and no direct API movement bypass.
            stage='blocked';before_move_count=state()['packet_counts'].get('zone:send:114',0)
            rejected=page.evaluate('''()=>{const w=worldPreview,p=w.sim.player.cell;
              for(let dx=-12;dx<=12;dx++)for(let dy=-12;dy<=12;dy++){const c={x:p.x+dx,y:p.y+dy};
                if(c.x>=0&&c.y>=0&&c.x<256&&c.y<256&&!w.nav.walkable(c))return {cell:c,result:w.command(c).status};}return null;}''')
            require(rejected and rejected['result']=='blocked','Nearby blocked target required')
            require(state()['packet_counts'].get('zone:send:114',0)==before_move_count,'Blocked UI unexpectedly sent movement')
            report['blocked_feedback']={'selection':rejected,'text':page.locator('#status').text_content()}
            page.screenshot(path=str(out/'movement.png'))
            before_refresh=state();prior=copy.deepcopy(collision(before_refresh));stage='refresh'
            page.reload();page.wait_for_function('!!window.worldPreview');page.locator('#live-refresh').click()
            page.wait_for_function('worldPreview.live.ready');matching_view()
            after_refresh=state();current=collision(after_refresh)
            require((current['epoch'],current['entry_generation'])==(prior['epoch'],prior['entry_generation'])
                    and current['revision']>=prior['revision'],'Refresh changed entry or rolled back counters')
            if current['revision']==prior['revision']:
                require(current==prior,'Same revision changed during refresh')
            else:
                received=lambda s:sum(s['packet_counts'].get(k,0) for k in ('zone:receive:106','zone:receive:238'))
                require(received(after_refresh)>received(before_refresh),'Refresh advanced without a relevant server event')
            record('refresh_replaced_same_projection')
            old_epoch=state()['epoch'];old_retry=state()['retry'];stage='fault'
            page.evaluate('worldPreview.live.fault(800)')
            wait(lambda s:s['epoch']>old_epoch and (s['phase']=='selecting' or s['phase']=='online'))
            if state()['phase']=='selecting':stage='recover_select';select_current()
            else:wait(lambda s:s['ready'])
            require(state()['retry']==old_retry+1,'Unexpected extra retry during one controlled recovery')
            require(state()['world']['player']['cell']==initial_cell,'Reentry server coordinate differs')
            recovered_view=matching_view()
            require(recovered_view['cell']==initial_cell,'Recovered displayed coordinate differs from server entry')
            record('new_entry_recovered')
            page.screenshot(path=str(out/'recovered.png'))
            require(not report['errors'],'Browser errors or disallowed requests')
            frozen();report['status']='observed'
            stage='logout';page.locator('#live-disconnect').click()
            closed=wait(lambda s:s['phase']=='offline' and not s['connected'] and s['world'] is None)
            close=closed['transport']['last_close']
            require(close['complete'] and close['roles']==['login','manager','zone'],'Incomplete owned connection closure')
            report['offline_after']={k:closed[k] for k in ('epoch','retry','transport')};report['ended_offline']=True;owned=False
            report['source_hashes_stable']=sources()==source;save();browser.close();browser=None
    except Exception as error:
        report.update(status='failed',failure_type=type(error).__name__,failed_stage=stage)
        if isinstance(error,ValueError):report['failure']=str(error)
        raise
    finally:
        # Scope is this sole root-owned session. Never issue another login or movement on failure.
        if owned:
            try:
                s=state()
                if s['phase']!='offline' and s['epoch']>report['offline_before']['epoch']:
                    require(s.get('world') is None or s['world']['player']['name']==NAME,'Lost owned role')
                    with opener.open(ORIGIN+'/api/config',timeout=5) as r:token=json.load(r)['token']
                    req=urllib.request.Request(ORIGIN+'/api/logout',data=b'{}',method='POST',
                        headers={'Content-Type':'application/json','X-Bridge-Token':token})
                    with opener.open(req,timeout=25) as r:r.read()
                    report['requests'].append({'stage':'failure_cleanup','path':'/api/logout'})
                s=state();report['ended_offline']=s['phase']=='offline' and s['world'] is None and not s['connected']
                report['cleanup_state']={k:s.get(k) for k in ('phase','epoch','retry','transport')}
            except Exception as error:report['cleanup_error']=type(error).__name__
        report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    print(json.dumps({'status':report['status'],'ended_offline':report['ended_offline']}));return 0


if __name__=='__main__':raise SystemExit(main())
