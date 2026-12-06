"""T212 root-only passive reentry of the already initialized fixed slot1.

Preparation is offline. This module never calls T193 main or any SQL tool.
"""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
ENTRY_HELPER = Path(__file__).with_name('test_created_character_entry_live.py')
_spec = importlib.util.spec_from_file_location('t212_entry', ENTRY_HELPER)
entry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(entry)
creation, selection, helper = entry.creation, entry.selection, entry.helper
require, digest, safe_error = entry.require, entry.digest, entry.safe_error
ORIGIN, NEW, EXPECTED_MAP = entry.ORIGIN, entry.NEW, '130'
READ_API, POST_API = entry.READ_API, entry.POST_API
Once, permitted_request = entry.Once, entry.permitted_request
audit_packets, lobby, safe_state = entry.audit_packets, entry.lobby, entry.safe_state
validate_closed, cleanup_owned = entry.validate_closed, entry.cleanup_owned
pinned_creation = entry.pinned_creation
VIEW, validate_view = entry.VIEW, entry.validate_view
SAVE_REPORT = ROOT / 'docs/evidence/t200-created-character-entry-save-01.json'
SAVE_SHA = '7ca5527da66b88d64a4bc76d3d2d415a3b10b05c3d3db7adddf35aa772d6082b'
ENTRY_REPORT = ROOT / 'docs/evidence/t193-created-character-entry-live-01/report.json'
ENTRY_SHA = '9b815deda1b8f59b938add894b1e7c2d19a87e8dac573589f683e23bffc8fc9a'
ASSET_SHA = 'ff4103795673f4a800c26d609eaf32d0a51eacf4b517e595a9a934914e4bb02c'


def hashes():
    result = entry.hashes()
    # Pin current production and generated resources before any network access.
    paths = {Path(__file__), ENTRY_HELPER, SAVE_REPORT, ENTRY_REPORT}
    paths.update(p for p in (ROOT/'web').rglob('*') if p.is_file()
                 and p.suffix in {'.png','.json','.js','.css','.html','.jpg','.webp'})
    for path in sorted(paths):
        result[path.relative_to(ROOT).as_posix()] = hashlib.sha256(creation.read_regular(path,128*1024*1024)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Source or HEAD changed')


def archive_preflight():
    reports = []
    for path, expected in ((SAVE_REPORT,SAVE_SHA),(ENTRY_REPORT,ENTRY_SHA)):
        raw = creation.read_regular(path,2*1024*1024)
        require(hashlib.sha256(raw).hexdigest() == expected, 'Fixed archived evidence bytes differ')
        reports.append(json.loads(raw,object_pairs_hook=creation.unique_pairs))
    save, prior = reports
    require(save.get('tool') == 'T200' and save.get('status') == 'stored_entry_observed'
            and all(save.get(k) is True for k in ('read_only','console_logged_out','entry_fields_match','empty_assets_match'))
            and save.get('inspection_stage') == 'complete' and save.get('entry_report_sha256') == ENTRY_SHA,
            'Archived T200 successful observation missing')
    expected = dict(id_idx=1,hero_order=1,serial=7716319698333339649,hero_type=0,avatar_head=8569,
                    baselevel=1,str=6,dex=5,aim=5,luck=5,now_zone_idx=130,now_zone_x=134,now_zone_y=157,
                    init_pos_layer=0,revive_zone_idx=130,speed_move=4,skill_point=0,gold=0)
    hero = save.get('hero',{})
    require(hero.get('name_exact_match') is True and all(type(hero.get(k)) is int and hero[k] == v for k,v in expected.items()),
            'Archived initialized fixed role differs')
    require(save.get('counts') == {t[0]:int(t[0]=='u_hero') for t in creation.TABLES}, 'Archived assets differ')
    require(prior.get('tool') == 'T193' and prior.get('status') == 'passed'
            and prior.get('actual_game_server') is True and prior.get('synthetic_events') is False
            and prior.get('fixed_target') == NEW and prior.get('ended_offline') is True
            and prior.get('source_hashes_stable') is True, 'Archived first entry incomplete')
    require(prior['initial_public']['asset_sha256'] == ASSET_SHA
            and prior['before_logout_public']['asset_sha256'] == ASSET_SHA, 'Archived asset anchor differs')
    static=validate_static_map(json.loads(creation.read_regular(ROOT/'web/maps/130/world.json',8*1024*1024),object_pairs_hook=creation.unique_pairs))
    return dict(static_map=static,t200_sha256=SAVE_SHA,t193_sha256=ENTRY_SHA,stored_cell=[134,157],stored_map='130',
                init_layer=0,serial_matched_in_archive=True,sql_reexecuted=False,
                historical_only=True,current_runtime_equivalence_claimed=False)


def validate_static_map(world):
    require(world.get('map') == '130' and world.get('width') == 256 and world.get('height') == 256,
            'Fixed130 static grid missing')
    flags=base64.b64decode(world['flags_b64'],validate=True)
    require(len(flags) == 65536 and flags[134*256+157] & 1 == 0,'Stored cell is not statically walkable')
    return dict(map='130',cell=[134,157],walkable=True,source='exported_static_grid_not_live_state')


# Exact public result in the byte-pinned T186 archive. This is NOT a journal read.
CREATION_WATERMARK = dict(active=True,epoch=1,head=8569,listed=True,name='1707120701',
    phase='completed',request_id='deb012e1-81f9-43d5-80d6-5fa6cd480fe1',selection_id=1,
    sent=True,slot=1,status='created_unverified',type=0)


def exact_fields(actual, expected):
    return (type(actual) is dict and set(actual) == set(expected)
            and all(type(actual[k]) is type(v) and actual[k] == v for k,v in expected.items()))


def fresh_creation_watermark(state):
    require(state['epoch'] == 1 and exact_fields(state.get('creation_last_result'),CREATION_WATERMARK),
            'Fresh startup creation watermark differs from fixed T186')
    transport=dict(last_close=None,manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
    require(exact_fields(state.get('transport'),transport),'Fresh startup transport has connection evidence')
    empty=dict(world=None,map=None,characters=[],character_selection=None,creation_operation=None,
               creation_previous=None,creation_unavailable=False,packet_counts={},latest=[],pending=None,
               transition=None,transitions=[],dialog=None,dropped_old_updates=0)
    require(all(k in state and type(state[k]) is type(v) and state[k] == v for k,v in empty.items()),
            'Fresh startup contains game activity or ambiguous creation state')
    return dict(kind='fresh_boot_fixed_creation_watermark',epoch=1,creation_record_matches_t186=True,
                empty_packet_counts=True,no_connection_evidence=True)


def offline_preflight(state, expected_epoch):
    require(type(expected_epoch) is int and expected_epoch >= 0 and helper.is_offline(state)
            and state['epoch'] == expected_epoch and type(state.get('retry')) is int and state['retry'] == 0,
            'Expected root-attested offline epoch/retry0 required')
    if expected_epoch:
        close=state.get('transport',{}).get('last_close')
        if close is None:
            return fresh_creation_watermark(state)
        require(type(close) is dict and close.get('complete') is True,'Previous close incomplete')
    return dict(kind='offline_prior_close' if expected_epoch else 'offline_zero',epoch=expected_epoch)


def initial_snapshot(state, epoch):
    row = entry.initial_snapshot(state,epoch)
    require(row['map'] == '130' and row['cell'] == [134,157] and row['player']['cell'] == [134,157],
            'Actual66 differs from archived stored map/cell')
    require(row['pets'] == {} and row['inventory'] == {'pocket':{},'equipment':{}}
            and row['skills'] == [] and row['skill_points'] == 0 and row['gold'] == 0
            and row['asset_sha256'] == ASSET_SHA, 'Fixed empty assets changed')
    return row


PET_VIEW = '''()=>{const p=petUI,s=document.getElementById('pet-summon-source'),t=document.getElementById('pet-summon-target');
 return {same_world:p.world===gameplay.world,selection_empty:p.selection===null,busy:!!p.busy,
 operation_empty:p.world?.pet_operation==null,source_values:[...s.options].map(o=>o.value),
 target_values:[...t.options].map(o=>o.value),confirm_disabled:document.getElementById('pet-summon-confirm').disabled,
 cancel_disabled:document.getElementById('pet-summon-cancel').disabled,
 source_disabled:s.disabled,target_disabled:t.disabled,pocket_slots:document.querySelectorAll('#pet-pocket-grid [data-slot]').length,
 pocket_occupied:document.querySelectorAll('#pet-pocket-grid canvas.core-icon').length}}'''


def validate_pet(view):
    require(view['same_world'] is True and view['selection_empty'] is True and view['busy'] is False
            and view['operation_empty'] is True and view['source_values'] == ['']
            and view['target_values'] == ['', '0','1','2'] and view['confirm_disabled'] is True
            and view['cancel_disabled'] is True and view['pocket_slots'] == 20 and view['pocket_occupied'] == 0,
            'Empty PetUI or disabled submit differs')


# Read current renderer inputs only. Export an isolated frame from its already
# loaded image, not the world canvas (which could contain other players/names).
NPC_VIEW = '''()=>{const v=worldPreview,g=gameplay,canvas=document.getElementById('world');
 const es=Object.values(g.world.entities).filter(e=>e.kind===5&&e.resource===383);
 const e=es.find(e=>v.drawOrder.some(d=>d.id===e.key));
 if(!e)return {status:'not_visible',partial:true};
 const key=g.actorResourceKey(e.resource,e.kind),pack=g.actorAssets[key],im=g.images[key],p=g.pos(e.key),c=v.camera;
 if(!pack||!im?.complete||!im.naturalWidth)return {status:'image_not_ready',partial:true};
 const a=v.remoteActors.get(e.key)?.player||{pos:p,direction:e.direction};
 const action=e.status===1?5:performance.now()-(g.attacks.get(e.key)||-1e6)<450?2:a.action||0;
 const clip=pack.clips[`${action}:${a.direction||0}`]||pack.clips['0:0'];
 let t=(Number.isFinite(a.elapsed)?a.elapsed:performance.now())%clip.duration,frame=clip.steps.at(-1);
 for(const f of clip.steps){if(t<f.ms){frame=f;break}t-=f.ms}
 const f=pack.textures[frame.texture],x=Math.round(p.x+f.dx-c.x),y=Math.round(p.y+f.dy-c.y);
 if(x<0||y<0||x+f.w>canvas.width||y+f.h>canvas.height)return {status:'not_visible',partial:true};
 const crop=document.createElement('canvas');crop.width=f.w;crop.height=f.h;
 crop.getContext('2d').drawImage(im,f.sx,f.sy,f.w,f.h,0,0,f.w,f.h);
 return {status:'observed',partial:false,kind:e.kind,resource:e.resource,cell:e.cell,key,source:pack.source,
 atlas:pack.atlas,profile:pack.profile,loaded:true,texture:frame.texture,width:f.w,height:f.h,
 crop_kind:'loaded_renderer_image_frame_not_world_screenshot',png:crop.toDataURL('image/png')};}'''


def validate_npc(value, state, assets):
    require(type(value) is dict and value.get('status') in ('not_visible','image_not_ready','observed'), 'Invalid NPC evidence')
    if value['status'] != 'observed':
        require(value == {'status':value['status'],'partial':True}, 'Unexpected partial NPC fields')
        return None
    require(value.get('kind') == 5 and value.get('resource') == 383 and value.get('key') == 'npc:383'
            and value.get('source') == 'np028' and value.get('atlas') == 'npc/383.png'
            and value.get('profile') == '1707-npc-original-rgb555-v1' and value.get('loaded') is True
            and value.get('partial') is False and '/npc/383.png' in assets,
            'Actual NPC resource mapping differs')
    require(any(e.get('kind') == 5 and e.get('resource') == 383 and e.get('cell') == value.get('cell')
                for e in state['world'].get('entities',{}).values()), 'NPC absent from actual server snapshot')
    require(type(value.get('texture')) is int and 0 <= value['texture'] < 4
            and all(type(value.get(k)) is int and 0 < value[k] <= 512 for k in ('width','height')),
            'NPC frame dimensions invalid')
    png = value.pop('png')
    require(type(png) is str and png.startswith('data:image/png;base64,') and len(png)<2*1024*1024, 'NPC image export invalid')
    raw = base64.b64decode(png.split(',',1)[1],validate=True)
    require(raw.startswith(b'\x89PNG\r\n\x1a\n'), 'NPC image signature invalid')
    return raw


def parser():
    result=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for flag in ('exclusive-root-lease','allow-passive-reentry','print-source-digest'):
        result.add_argument('--'+flag,action='store_true')
    for flag in ('loaded-source-digest','source-commit','output'):
        result.add_argument('--'+flag)
    result.add_argument('--expected-offline-epoch',type=int)
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    flags=(args.exclusive_root_lease,args.allow_passive_reentry,args.loaded_source_digest,args.source_commit,args.output)
    if args.print_source_digest:
        if any(flags) or args.expected_offline_epoch is not None:
            parser().error('Digest-only mode cannot execute')
        print(digest(hashes()))
        return 0
    if not all(flags) or args.expected_offline_epoch is None or args.expected_offline_epoch < 0:
        parser().error('Root lease, passive reentry permission, loaded digest, commit, offline epoch and fresh output required')
    require(re.fullmatch('[0-9a-f]{40}',args.source_commit) is not None,'Full frozen commit required')
    source=hashes()
    require(args.loaded_source_digest == digest(source),'Loaded source attestation differs')
    head,old_hash=selection.commit(),pinned_creation()
    require(head == args.source_commit,'Root-attested frozen commit differs')
    archive=archive_preflight()
    out=helper.fresh_output(args.output)
    require(not any(p.is_symlink() for p in (ROOT/args.output,*(ROOT/args.output).parents)),'Output symlink refused')
    require({'web/maps/130/world.json','web/maps/130/world-data.js','web/npc-assets.js','web/npc/383.png'} <= set(source),'Required generated cache missing')
    out.mkdir(parents=True,exist_ok=False)
    report=dict(tool='T212',status='running',actual_game_server=True,synthetic_events=False,
        started_utc=datetime.now(timezone.utc).isoformat(),source_sha256_start=source,commit_start=head,
        source_digest=digest(source),fixed_target=NEW,archived_save=archive,
        protected_full_public_row_sha256=old_hash,exclusive_root_lease_attested=True,
        loaded_source_attested_by_root=True,expected_offline_epoch=args.expected_offline_epoch,
        natural_initialization_authorized=False,first_entry=False,sql_reexecuted=False,
        steps=[],requests=[],responses=[],screenshots=[],errors=[],assets={},closes=[],ended_offline=False,
        limits=['One normal login/select/logout; no repeat login or automatic retry.',
                'No movement, NPC dialogue, summon, asset action, SQL or first initialization.',
                'Archived T200 is historical evidence, not a new-code SQL observation.',
                'Own HUD and empty PetUI crops only; optional isolated NPC renderer image frame.',
                'NPC missing/not ready is partial coverage, never fabricated.'])
    stage,owned,epoch,identity = 'preflight',False,None,None
    budget,static = Once(),helper.static_paths()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),helper.NoRedirect())
    browser = playwright = page = None

    def save():
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')

    def state():
        with opener.open(ORIGIN+'/api/state',timeout=5) as reply:
            require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/state','State response differs')
            raw_state=reply.read(4*1024*1024+1)
        require(len(raw_state)<=4*1024*1024,'State size bound exceeded')
        return json.loads(raw_state,object_pairs_hook=creation.unique_pairs)

    def record(label,current):
        report['steps'].append(dict(step=label,**safe_state(current)))
        save()

    def wait_for(predicate):
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            require(not report['errors'],'Browser/route error; no retry')
            current=state()
            record_map=current.get('world',{} ) or {}
            if record_map:
                report['entry_observed']=safe_state(current)
                save()
                require(record_map.get('map') == EXPECTED_MAP,'Observed map differs from130; no guessing')
            require(type(current.get('retry')) is int and current['retry']==0,'Retry prohibited')
            require(current.get('epoch') in ((epoch-1,epoch) if stage=='login' else (epoch,)),'Owned epoch changed')
            require(current.get('phase') not in ('failed','reconnecting'),'Session failed; no retry')
            # Offline counters belong to the prior round until our login epoch starts.
            if current.get('epoch') == epoch:
                audit_packets(current,selected=stage=='select',complete=False)
            if predicate(current):
                return current
            page.wait_for_timeout(100)
        raise helper.HarnessFailure('Timed out; outcome unknown, never resend')

    def click_ui(field):
        node=page.evaluate_handle('(field)=>characterSelectionUI[field]',field).as_element()
        require(node is not None,'Selection button missing')
        node.click()

    try:
        before=state()  # First network action, before Chrome/config.
        report['offline_preflight']=offline_preflight(before,args.expected_offline_epoch)
        epoch=before['epoch']+1
        report['ended_offline']=True
        record('offline_before',before)
        from playwright.sync_api import sync_playwright
        playwright=sync_playwright().start()
        browser=playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking'])
        context=browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        report['browser']={'version':browser.version,'channel':'actual Chrome executable'}

        def guard(route):
            nonlocal owned
            req=route.request
            try:
                body=req.post_data_json if req.method=='POST' else None
                require(permitted_request(req.method,req.url,static,stage,owned,body,identity),'Request outside fixed allowlist')
                path=urlsplit(req.url).path
                if req.method=='POST':
                    require(not report['errors'],'Earlier error blocks POST')
                    unchanged(source,head)
                    current=state()
                    if path=='/api/login':
                        require(helper.is_offline(current) and current['epoch']+1==epoch and current.get('retry')==0,'Login ownership changed')
                        offline_preflight(current,args.expected_offline_epoch)
                        archive_preflight()
                    else:
                        require(selection.owned_context(current,epoch,0),'POST ownership changed')
                    if path=='/api/characters/select':
                        require(lobby(current,epoch,old_hash)==identity,'Selection identity changed')
                    budget.claim(path)
                    report['requests'].append(dict(method='POST',path=path,stage=stage))
                    if path=='/api/login':
                        owned=True
                        report['ended_offline']=False

                    save()
                elif path in READ_API:
                    report['requests'].append(dict(method='GET',path=path,stage=stage))
                route.continue_()
                return
            except Exception:
                report['errors'].append(dict(source='blocked_request',stage=stage))
            route.abort()

        def response(reply):
            path=urlsplit(reply.url).path
            if path in READ_API|POST_API:
                report['responses'].append(dict(path=path,status=reply.status,stage=stage))
            if reply.status>=400 and path!='/favicon.ico':
                report['errors'].append(dict(source='http_status',status=reply.status,stage=stage))
            if reply.status==200 and path in static and path not in ('/','/favicon.ico'):
                try:
                    file=ROOT/'web'/path.lstrip('/')
                    report['assets'][path]=hashlib.sha256(creation.read_regular(file,128*1024*1024)).hexdigest()
                except Exception:
                    report['errors'].append(dict(source='asset_fingerprint',stage=stage))

        context.route('**/*',guard)
        context.route_web_socket('**/*',lambda ws:(report['errors'].append(dict(source='blocked_websocket',stage=stage)),ws.close()))
        page=context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror',lambda e:report['errors'].append(dict(source='pageerror',stage=stage,**safe_error(e))))
        page.on('response',response)
        page.goto(ORIGIN+'/')
        page.wait_for_function('!!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        stage='login'
        page.locator('#character-login').click()
        current=wait_for(lambda s:s.get('phase')=='selecting' and s.get('character_selection') is not None)
        identity=lobby(current,epoch,old_hash)
        record('actual02_old_and_new',current)
        page.wait_for_function('''id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id&&characterSelectionUI.confirmButton.disabled''',arg=identity['selection_id'])
        stage='select'
        page.locator('#character-selection input[type="radio"][value="1"]').check()
        require(page.evaluate("()=>characterSelectionUI.selectedSlot===1&&characterSelectionUI.selectedName==='1707120701'&&!characterSelectionUI.confirmButton.disabled"),'Explicit fixed slot selection failed')
        with page.expect_response(lambda r:urlsplit(r.url).path=='/api/characters/select') as reply:
            click_ui('confirmButton')
        require(reply.value.status==200,'Select HTTP failed; no resend')
        online=wait_for(lambda s:s.get('phase')=='online' and s.get('ready') is True)
        report['initial_public']=initial_snapshot(online,epoch)
        record('initial_online',online)  # Saved BEFORE any appearance/HUD failure.
        page.wait_for_function('worldPreview.live.ready&&worldPreview.liveMode&&gameplay.world?.pets_snapshot_complete&&gameplay.world?.skills_snapshot_complete&&worldPreview.liveWorld===gameplay.world')
        stage='presentation'
        page.wait_for_function('liveAvatar.current?.supported===true&&liveAvatar.image?.complete&&liveAvatar.image.naturalWidth>0')
        page.locator('#skills-toggle').click()  # Only opens local read-only panel.
        view=page.evaluate(VIEW)
        report['presentation']=view
        save()
        validate_view(report['initial_public'],view,report['assets'])
        report['pet_ui']=page.evaluate(PET_VIEW)
        validate_pet(report['pet_ui'])
        current=state()
        initial_snapshot(current,epoch)
        npc=page.evaluate(NPC_VIEW)
        png=validate_npc(npc,current,report['assets'])
        report['npc']=npc
        if png:
            file=out/'npc383-renderer-frame.png'
            file.write_bytes(png)
            report['screenshots'].append(dict(file=file.name,sha256=hashlib.sha256(png).hexdigest(),kind='isolated_loaded_renderer_frame'))
        report['npc_coverage']='observed' if png else 'partial_unverified'
        save()
        for label,selector in (('own-status','#session-status'),('own-position','#position'),('own-gold','#gold-balance'),('empty-pet-ui','#pet-summon-panel'),('empty-pet-pocket','#pet-pocket-grid')):
            current=state()
            require(selection.owned_context(current,epoch,0) and current.get('world',{}).get('player',{}).get('name')==NEW['name'],'Screenshot owner changed')
            file=out/(label+'.png')
            page.locator(selector).screenshot(path=str(file))
            report['screenshots'].append(dict(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
        current=state()
        report['before_logout_public']=initial_snapshot(current,epoch)
        require(report['initial_public']['asset_sha256']==report['before_logout_public']['asset_sha256'],'Assets changed during reentry')
        stage='logout'
        with page.expect_response(lambda r:urlsplit(r.url).path=='/api/logout') as reply:
            page.locator('#live-disconnect').click()
        require(reply.value.status==200,'Normal logout HTTP failed')
        ended=state()
        report['closes'].append(validate_closed(ended,epoch,['login','manager','zone']))
        audit_packets(ended,selected=True)
        page.wait_for_function("document.getElementById('network-status').textContent.includes('已退出在线预览并释放独立游戏会话')")
        owned=False
        report['ended_offline']=True
        record('normal_closed',ended)
        require([r['path'] for r in report['requests'] if r['method']=='POST']==['/api/login','/api/characters/select','/api/logout'],'Unexpected POST sequence')
        require(any(r['path']=='/api/events' and r['method']=='GET' for r in report['requests'])
                and any(r['path']=='/api/events' and r['status']==200 for r in report['responses']),'Actual Chrome SSE GET/200 missing')
        require(not report['errors'],'Browser/request error')
        report['status']='passed'
        report['passive_reentry_passed']=True
    except BaseException as error:
        report.update(status='failed',failed_stage=stage,error=safe_error(error))
    finally:
        if owned:
            stage='cleanup'
            try:
                record('failure_before_cleanup',state())
                def cleanup_record(path):
                    report['requests'].append(dict(method='POST',path=path,stage='cleanup'))
                    save()
                report['closes'].append(cleanup_owned(opener,state,epoch,budget,cleanup_record))
                report['ended_offline']=True
                record('failure_closed',state())
            except BaseException as error:
                report['cleanup_error']=safe_error(error)
                report['root_action_required']=True
        for obj,method in ((browser,'close'),(playwright,'stop')):
            if obj:
                try:
                    getattr(obj,method)()
                except BaseException as error:
                    report['errors'].append(dict(source='browser_cleanup',stage=stage,**safe_error(error)))
        try:
            report['source_sha256_end'],report['commit_end']=hashes(),selection.commit()
            report['source_hashes_stable']=source==report['source_sha256_end'] and head==report['commit_end']
            report['assets_stable']=all(hashlib.sha256(creation.read_regular(ROOT/'web'/p.lstrip('/'),128*1024*1024)).hexdigest()==h for p,h in report['assets'].items())
        except BaseException as error:
            report['source_hashes_stable']=False
            report['source_error']=safe_error(error)
        if not report['ended_offline'] or not report['source_hashes_stable'] or not report.get('assets_stable') or report['errors']:
            report['status']='failed'
        report['passive_reentry_passed']=report['status']=='passed'
        report['finished_utc']=datetime.now(timezone.utc).isoformat()
        save()
        print(json.dumps({k:report.get(k) for k in ('status','failed_stage','error','ended_offline','npc_coverage','source_hashes_stable')}))
    return 0 if report['status']=='passed' else 1


def cli():
    try:
        return main()
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        return 1


if __name__=='__main__':
    raise SystemExit(cli())
