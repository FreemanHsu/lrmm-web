"""T360: attach to the fixed confirmed T354 session and close it once.

No login, consumption or game operation except own logout. Actual normal UI.
The immutable failed T354 report remains failed; this is separate continuation.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time
import urllib.request
from urllib.parse import urlsplit
import test_pet_revive_scroll_live as prior

ROOT=prior.ROOT
REPORT=ROOT/'var/t354-pet-revive-scroll-live-01/report.json'
REPORT_SHA='045a3e72ddc0e35ffc045903921050051b3ef166139098e4fd8ee78700cd318d'
LOADED='60693f5b7ae298b5ba7170d01f8ecdd17bde1dce'
require=prior.require


def sources():
    return {**prior.hashes(),str(Path(__file__).relative_to(ROOT)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def predecessor():
    require(hashlib.sha256(REPORT.read_bytes()).hexdigest()==REPORT_SHA,'Original report changed')
    r=json.loads(REPORT.read_text())
    require(r['status']=='failed' and r['failed_stage']=='refresh' and r['source_hashes_stable'] is True
            and r['loaded_gateway_commit']==LOADED and r['synthetic_events'] is False
            and r['actual_game_server'] is True and r['confirmation_evidence']['receipt']['status']=='confirmed'
            and r['scroll_intent']['epoch']==35,'Fixed observed operation required')
    return r


def owned(s,r):
    require(s.get('phase')=='online' and s.get('ready') is True and s.get('epoch')==35
            and s.get('retry')==0 and s.get('connected') is True,'Owned online session required')
    proof=prior.confirmed(s,r['before_public'],r['scroll_intent'],r['counts_before'])
    require(prior.digest(prior.reward.public_snapshot(s))==prior.digest(r['after_public']),'Confirmed assets changed')
    require(prior.digest(prior.base.original_receipt(s))==prior.digest(r['original_receipt_before']),'Reward receipt changed')
    return proof


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    ap.add_argument('--exclusive-root-lease',action='store_true')
    ap.add_argument('--source-commit');ap.add_argument('--source-digest')
    ap.add_argument('--output');ap.add_argument('--print-source-digest',action='store_true')
    args=ap.parse_args()
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Mixed digest')
        print(prior.digest(sources()));return 0
    frozen=sources();head=prior.selection.commit()
    require(args.exclusive_root_lease and head==args.source_commit and prior.digest(frozen)==args.source_digest,'Frozen root execution required')
    out=ROOT/(args.output or '')
    require(out.parent==ROOT/'var' and out.name=='t360-scroll-attach-close-01' and not out.exists()
            and not any(p.is_symlink() for p in (out,*out.parents)),'Fresh fixed output required')
    r=predecessor();out.mkdir()
    result=dict(tool='T360',status='running',actual_game_server=True,synthetic_events=False,
        predecessor_sha256=REPORT_SHA,predecessor_status='failed',consumption_repeated=False,
        source_commit=head,loaded_gateway_commit=LOADED,loaded_is_root_attestation=True,
        source_sha256_start=frozen,requests=[],assets={},screenshots=[],errors=[],ended_offline=False,
        started_utc=datetime.now(timezone.utc).isoformat(),limits=['Same epoch35 attach only; no new login/C3/9F or asset operation.',
        'Does not change predecessor status or prove reentry/SQL persistence.'])
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    end=time.monotonic()+90;used=False;browser=None;pw=None
    def save():
        (out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    def fresh_sources():
        require(sources()==frozen and prior.selection.commit()==head,'Source changed')
    def read(path):
        require(path in ('/api/state','/api/config') and time.monotonic()<end,'Read scope/deadline')
        with opener.open(prior.ORIGIN+path,timeout=5) as reply:
            require(reply.status==200 and reply.geturl()==prior.ORIGIN+path,'Read response')
            raw=reply.read(4*1024*1024+1)
        require(len(raw)<=4*1024*1024,'State/config bound')
        return json.loads(raw,object_pairs_hook=prior.creation.unique_pairs)
    def current():
        s=read('/api/state');owned(s,r)
        result['last_public']=prior.reward.public_snapshot(s)
        result['last_receipt']=s['pet_revive_scroll_operation'];result['packet_counts']=prior.selection.counters(s);save()
        return s
    static=prior.helper.static_paths()
    def guard(route):
        nonlocal used
        req=route.request;path=urlsplit(req.url).path
        try:
            require(req.url==prior.ORIGIN+path and time.monotonic()<end,'URL or deadline')
            if req.method=='GET':require(path in prior.reentry.READ_API or path in static and not path.startswith('/api'),'GET allowlist')
            else:
                require(req.method=='POST' and path=='/api/logout' and req.post_data_json=={}
                        and result.get('stage')=='logout' and not used,'Only one own logout')
                fresh_sources();current();used=True
            if path.startswith('/api/'):
                result['requests'].append(dict(method=req.method,path=path));save()
            route.continue_()
        except Exception as e:
            result['errors'].append(dict(source='blocked_request',error=prior.safe_error(e)));save();route.abort()
    def response(reply):
        path=urlsplit(reply.url).path
        if reply.status==200 and path in static and path!='/favicon.ico':
            name='web/index.html' if path=='/' else 'web'+path
            h=hashlib.sha256(reply.body()).hexdigest();result['assets'][path]=h
            if frozen.get(name)!=h:result['errors'].append({'source':'static_changed'})
    try:
        fresh_sources();s=current();result['before_public']=prior.reward.public_snapshot(s)
        from playwright.sync_api import sync_playwright
        pw=sync_playwright().start();browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking'])
        result['browser_version']=browser.version
        context=browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        context.route('**/*',guard);context.route_web_socket('**/*',lambda ws:ws.close())
        page=context.new_page();page.set_default_timeout(15000)
        page.on('response',response);page.on('pageerror',lambda e:result['errors'].append({'source':'pageerror','error':prior.safe_error(e)}))
        page.goto(prior.ORIGIN+'/');page.wait_for_function('()=>!!window.petReviveScrollUI&&!!window.worldPreview')
        result['stage']='attach';page.locator('#live-refresh').click()
        page.wait_for_function('()=>worldPreview.live.ready&&worldPreview.live.epoch===35&&petReviveScrollUI.operation?.status==="confirmed"')
        page.locator('[data-panel-target="pets-panel"]').click()
        s=current();result['confirmation_evidence']=owned(s,r)
        view=page.evaluate(prior.UI_VIEW)
        require(view['operation']==s['pet_revive_scroll_operation'] and view['busy'] is False
            and prior.digest(view['pets'])==prior.digest(s['world']['pets'])
            and prior.digest(view['inventory'])==prior.digest(s['world']['inventory']),'Actual attached UI differs')
        result['attached_view']=view;result['after_public']=prior.reward.public_snapshot(s)
        image=out/'01-attached-confirmation.png';page.locator('#pet-revive-scroll-panel').screenshot(path=str(image))
        result['screenshots'].append({'file':image.name,'sha256':hashlib.sha256(image.read_bytes()).hexdigest()})
        result['attach_zero_consumption_post']=not any(x['method']=='POST' for x in result['requests']);save()
        require(result['attach_zero_consumption_post'] and not result['errors'],'Attach scope failed')
        result['stage']='logout'
        with page.expect_response(lambda reply:reply.url==prior.ORIGIN+'/api/logout') as response_event:
            page.locator('#live-disconnect').click()
        require(response_event.value.status==200,'Logout transport failed')
        closed=read('/api/state');result['close']=prior.reward.validate_closed(closed,35,35,1)
        result['final_offline']=closed;result['ended_offline']=True
        require([x['path'] for x in result['requests'] if x['method']=='POST']==['/api/logout'],'POST scope changed')
        result['status']='observed'
    except Exception as e:
        result.update(status='failed',error=prior.safe_error(e))
    finally:
        if not result['ended_offline'] and not used:
            try:
                current();config=read('/api/config');token=config.get('token')
                require(type(token) is str and token,'Cleanup token');current();used=True
                result['requests'].append(dict(method='POST',path='/api/logout',cleanup=True));save()
                request=urllib.request.Request(prior.ORIGIN+'/api/logout',data=b'{}',method='POST',headers={'Content-Type':'application/json','X-Bridge-Token':token})
                with opener.open(request,timeout=5) as reply:require(reply.status==200,'Cleanup response')
                token=None;config.clear();closed=read('/api/state')
                result['close']=prior.reward.validate_closed(closed,35,35,1);result['final_offline']=closed;result['ended_offline']=True
            except Exception as e:result['cleanup_error']=prior.safe_error(e)
        if browser:browser.close()
        if pw:pw.stop()
        try:fresh_sources();result['source_hashes_stable']=True
        except Exception:result.update(status='failed',source_hashes_stable=False)
        if result['errors'] or not result['ended_offline']:result['status']='failed'
        result['root_action_required']=not result['ended_offline'];result['finished_utc']=datetime.now(timezone.utc).isoformat();save()
        print(json.dumps({k:result.get(k) for k in ('status','ended_offline','root_action_required')}))
    return 0 if result['status']=='observed' else 1


if __name__=='__main__':raise SystemExit(main())
