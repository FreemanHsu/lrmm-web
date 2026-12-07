"""T410 root-only single slot2 creation and same-Manager first entry.

Inert import/help/digest. No SQL, credentials/files, retries, journal mutation,
GM, movement, combat, rewards or growth allocation. Unknown means close only.
"""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

def module(name, path):
    spec=importlib.util.spec_from_file_location(name, ROOT/path)
    value=importlib.util.module_from_spec(spec); spec.loader.exec_module(value)
    return value

base=module('t410_base','tools/check_equipment_live.py')
creation=module('t410_creation','tests/browser/test_character_creation_live.py')
selection,helper=base.selection,base.helper
require,digest,copy,safe_error=base.require,base.digest,base.copy,base.safe_error
ORIGIN=base.ORIGIN
NEW=dict(slot=2,name='1707120702',type=0,level=1)
OLD=[dict(slot=0,name='arlen1707',type=0,level=200),dict(slot=1,name='1707120701',type=0,level=1)]
ATTRIBUTES=dict(str=6,dex=5,aim=5,luck=5)
POSTS=['/api/login','/api/characters/templates','/api/characters/create','/api/characters/select','/api/logout']
CANCEL='/api/characters/cancel'
OWN=('tools/check_growth_hero_creation.py','tests/unit/test_growth_hero_creation_driver.py','docs/tasks/T410-growth-hero-creation.md')
STATIC={'/','/character-creation-ui.js','/character-selection-ui.js','/live-connection.js','/gameplay-ui.js','/growth-ui.js'}
ROW_FIELDS={'slot','name','type','level','stats','status','status_time','pets'}


def hashes():
    result=base.hashes()
    paths={ROOT/p for p in (*OWN,'tests/browser/test_character_creation_live.py','tests/browser/test_character_creation_prepare_live.py')}
    paths.update(ROOT.glob('web/*.css'))
    for directory in ('character-creation','character-name-policy','maps/130'):
        paths.update(p for p in (ROOT/'web'/directory).rglob('*') if p.is_file())
    result.update({p.relative_to(ROOT).as_posix():hashlib.sha256(base.read_regular(p)).hexdigest() for p in sorted(paths)})
    return result


def unchanged(source,head):
    require(hashes()==source and selection.commit()==head,'Frozen sources changed')


def journal():
    raw=creation.read_regular(ROOT/'var/character-creation-journal.json',4096,missing=True)
    if raw is None:return None
    value=json.loads(raw,object_pairs_hook=creation.unique_pairs)
    creation.operation(value,value)  # Only positively listed, completed journal.
    return dict(sha256=hashlib.sha256(raw).hexdigest(),record=value)


def creation_body(body,identity):
    if not selection.cancel_body(identity) or type(body) is not dict:return False
    expected=dict(identity,slot=2,type=0,head=8569,attributes=ATTRIBUTES,name=NEW['name'])
    return (set(body)==set(expected)|{'request_id'} and
        all(type(body[k]) is type(v) and body[k]==v for k,v in expected.items()) and
        all(type(v) is int for v in body['attributes'].values()) and type(body['request_id']) is str and
        re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id'],re.I) is not None)


def permitted(method,url,static,stage,owned,body=None,identity=None):
    try:
        parsed=urlsplit(url)
        if parsed.scheme!='http' or parsed.netloc!='127.0.0.1:18800' or '?' in url or '#' in url:return False
        path=parsed.path
        if method=='GET':return path in helper.READ_API or path in static and not path.startswith('/api')
        if method!='POST' or type(body) is not dict:return False
        if path==POSTS[0]:return stage=='login' and not owned and body=={'select_character':True} and body['select_character'] is True
        if not owned:return False
        if path=='/api/logout':return stage in ('logout','cleanup') and body=={}
        if not selection.cancel_body(identity):return False
        if path==CANCEL:return stage=='cleanup' and selection.cancel_body(body) and body==identity
        if path==POSTS[1]:return stage=='templates' and selection.cancel_body(body) and body==identity
        if path==POSTS[2]:return stage=='create' and creation_body(body,identity)
        expected=dict(identity,slot=2,name=NEW['name'])
        return path==POSTS[3] and stage=='select' and body==expected and all(type(body[k]) is type(v) for k,v in expected.items())
    except (ValueError,TypeError,KeyError):return False


class Budget:
    def __init__(self):self.used=set();self.listed=False
    def claim(self,path):
        require(path in POSTS or path==CANCEL,'Forbidden POST')
        key='close' if path in (CANCEL,'/api/logout') else path
        require(key not in self.used,'Repeated or uncertain POST; never resend')
        if key!='close':require('close' not in self.used and POSTS.index(path)==len(self.used),'POST order differs')
        if path==POSTS[3]:require(self.listed,'Unknown creation forbids selection')
        self.used.add(key)


def owner(state,epoch):
    require(selection.owned_context(state,epoch,0),'Owned epoch/retry changed')
    zones=state.get('transport',{}).get('zone_connections')
    require(type(zones) is int and zones in (0,1),'Unknown Zone ownership')
    world=state.get('world')
    if world:require(world.get('player',{}).get('name')==NEW['name'] and world['player'].get('type')==0,'Owned hero changed')
    return zones


def audit(state,used,*,prepared=False,listed=False,entered=False):
    counts=selection.counters(state)
    allowed={0:1,2:2 if POSTS[2] in used else 1,3:int(POSTS[1] in used),5:int(POSTS[2] in used),6:int(POSTS[3] in used)}
    for key,n in counts.items():
        op=key.rsplit(':',1)[1]
        if key.startswith('manager:send:') and n:require(op.isdecimal() and int(op) in allowed and n<=allowed[int(op)],'Manager send budget exceeded')
        if key.startswith('manager:receive:') and n:
            require(op in {'0','2','3','5','6','7','9'},'Unknown Manager response')
            require(n<=(64 if op=='9' else 1 if op=='7' else allowed[int(op)]),'Manager receive budget exceeded')
        if key.startswith('zone:') and POSTS[3] not in used:require(n==0,'Zone before selected new hero')
        if key.startswith('zone:send:') and n:
            require(op in {'None','100','105'},'Action packet forbidden')
            if op!='None':require(n==1,'Repeated entry packet')
    if prepared or listed or entered:
        for direction in ('send','receive'):
            for op,n in ((0,1),(2,2 if listed or entered else 1),(3,1),(5,int(listed or entered)),(6,int(entered))):
                require(counts.get(f'manager:{direction}:{op}',0)==n,'Complete Manager evidence missing')
        require(counts.get('manager:receive:7',0)==1,'Authentication07 missing')
    if entered:require(counts.get('zone:send:100')==1 and counts.get('zone:send:105')==1,'Initial Zone entry incomplete')
    return counts


def lobby(state,epoch,original=None,*,prepared=False,request=None):
    require(owner(state,epoch)==0 and state.get('phase')=='selecting' and state.get('connected') is True and state.get('ready') is False
        and state.get('world') is None and state.get('latest')==[],'Current Manager-only lobby required')
    row=state.get('character_selection')
    require(type(row) is dict and row.get('epoch')==epoch and row.get('status')=='waiting'
        and type(row.get('selection_id')) is int and row['selection_id']>0,'Invalid selection context')
    require(type(state['transport'].get('manager_login_result')) is int and state['transport']['manager_login_result'] in (1,2),'Authentication missing')
    counts=selection.counters(state)
    require(all(counts.get(f'manager:{d}:2')==(2 if request else 1) and counts.get(f'manager:{d}:0')==1 for d in ('send','receive')) and counts.get('manager:receive:7')==1,'Complete authenticated02 evidence missing')
    rows=row.get('characters');expected=OLD+([NEW] if request else [])
    require(type(rows) is list and len(rows)==len(expected),'Slot2 must be freshly empty or exactly newly listed')
    for current,wanted in zip(rows,expected):
        require(type(current) is dict and set(current)==ROW_FIELDS and all(type(current[k]) is type(v) and current[k]==v for k,v in wanted.items()),'Complete current roster differs')
        require(type(current['stats']) is list and len(current['stats'])==3 and all(type(v) is int and 0<=v<=65535 for v in current['stats'])
            and type(current['status']) is int and 0<=current['status']<=255 and type(current['status_time']) is int and 0<=current['status_time']<=0xffffffff
            and type(current['pets']) is list and len(current['pets'])<=255,'Incomplete public02 row')
        for pet in current['pets']:
            require(type(pet) is dict and set(pet)=={'slot','resource'} and type(pet['slot']) is int and 0<=pet['slot']<=255
                and type(pet['resource']) is int and 0<=pet['resource']<=65535,'Invalid public02 pet')
    require(original is None or digest(rows[:2])==digest(original),'Protected full old02 rows changed')
    require(row.get('creation_previous') is None and row.get('creation_unavailable') is False,'Unknown previous creation or unavailable')
    if request:
        require(row['selection_id']>request['selection_id'],'Creation did not advance selection')
        creation.operation(row.get('creation_last_result'),request)
        require(row.get('creation_operation') is None and row.get('creation_templates') is None,'New lobby not clean')
    else:
        require(row.get('creation_operation') is None,'Existing creation intent')
        if row.get('creation_last_result') is not None:creation.operation(row['creation_last_result'],row['creation_last_result'])
        if prepared:creation.prepare.templates(row.get('creation_templates'))
        else:require(row.get('creation_templates') is None,'Unexpected earlier templates')
    return dict(epoch=epoch,selection_id=row['selection_id'])


def public_assets(state,epoch):
    require(owner(state,epoch)==1 and state.get('phase')=='online' and state.get('ready') is True and state.get('connected') is True
        and state.get('character_selection') is None,'Complete new hero entry required')
    world=state['world'];require(all(world.get(k) is True for k in base.FIELDS[-3:]),'Initial sections incomplete')
    value={k:copy(world[k]) for k in base.FIELDS};value['epoch']=epoch
    player=value['player'];values=player.get('stats')
    require(value['map']=='130' and type(player.get('level')) is int and player['level']==1,'Initial map130/lv1 differs')
    require(type(values) is list and len(values)==14 and all(type(v) is int and 0<=v<=65535 for v in values),'Full player stats missing')
    require(type(player.get('free_points')) is int and 0<=player['free_points']<=65535,'Actual free points missing')
    require(type(player.get('cell')) is list and len(player['cell'])==2 and all(type(v) is int and 0<=v<=255 for v in player['cell']),'Actual cell missing')
    for k,i in (('hp',10),('max_hp',12)):
        if k in player:require(player[k]==values[i],'HP projection differs')
    require(type(value['inventory']) is dict and set(value['inventory'])=={'pocket','equipment'},'Inventory sections missing')
    for container,limit in (('pocket',79),('equipment',14)):
        rows=value['inventory'][container];require(type(rows) is dict and len(rows)<=limit+1,'Invalid inventory')
        for key,row in rows.items():
            require(type(row) is dict and set(row)==base.ITEM_FIELDS and all(type(row[k]) is int for k in base.ITEM_FIELDS)
                and 0<=row['slot']<=limit and key==str(row['slot']) and 0<row['item']<=65535 and 0<row['count']<=65535
                and 0<=row['duration']<=0xffffffff and all(0<=row[k]<=255 for k in ('option','option_level','synergy','synergy_level')),'Invalid item record')
    require(type(value['pets']) is dict and type(value['skills']) is list and type(value['skill_points']) is int and value['skill_points']>=0,'Pet/skill sections invalid')
    return value


def visible_entities(state):
    entities=state.get('world',{}).get('entities',{})
    require(type(entities) is dict and len(entities)<=4096,'Visible entity bound exceeded')
    fields=('kind','id','resource','level','cell','status','hp','max_hp')
    return [{k:copy(row[k]) for k in fields if k in row} for row in entities.values() if type(row) is dict]


def cleanup_owned(opener,read_state,epoch,budget,record):
    current=read_state()
    if helper.is_offline(current):
        roles=(current.get('transport',{}).get('last_close') or {}).get('roles',[])
        require(type(roles) is list and roles.count('zone') in (0,1),'Unexpected closed Zone count')
        return base.validate_closed(current,epoch,roles.count('zone'))
    zones=owner(current,epoch);selected=copy(current.get('character_selection'))
    identity={k:selected.get(k) for k in ('epoch','selection_id')} if type(selected) is dict else None
    path,body=(CANCEL,identity) if selection.cancel_body(identity) and identity['epoch']==epoch and selected.get('status')=='waiting' else ('/api/logout',{})
    require('close' not in budget.used,'Close already attempted; do not retry')
    with opener.open(ORIGIN+'/api/config',timeout=5) as reply:
        require(reply.status==200 and reply.geturl()==ORIGIN+'/api/config','Cleanup config differs');raw=reply.read(4*1024*1024+1)
    require(len(raw)<=4*1024*1024,'Cleanup config too large')
    token=json.loads(raw,object_pairs_hook=creation.unique_pairs).get('token');require(type(token) is str and token,'Cleanup token unavailable')
    latest=read_state();require(owner(latest,epoch)==zones and latest.get('character_selection')==selected,'Cleanup context changed')
    budget.claim(path);record(path)
    request=urllib.request.Request(ORIGIN+path,data=json.dumps(body).encode(),method='POST',headers={'Content-Type':'application/json','X-Bridge-Token':token})
    with opener.open(request,timeout=15) as reply:
        require(reply.status==200 and reply.geturl()==ORIGIN+path,'Cleanup HTTP failed');reply.read(4096)
    return base.validate_closed(read_state(),epoch,zones)


class Run(base.Run):
    def __init__(self,*args):
        super().__init__(*args);self.budget=Budget();self.original=None;self.request=None;self.prior_journal=None
        self.report.update(tool='T410',fixed_target=NEW,limits=[
            'Single normal creation and same-Manager first entry only; no SQL or later-login durability claim.',
            'Complete02 protects both old public rows; no orphan database asset inspection.',
            'Prior known journal archived in report; unknown never authorizes retry or journal removal.',
            'Actual map130/free points/HP/MP/skills/assets and visible entities observed; no historical coordinates prefilled.',
            'PID/cwd/loaded commit independently attested by root; no process probe or credential file access.'])

    def inspect(self,state):
        owner(state,self.epoch);audit(state,self.budget.used)
        require(state.get('phase') not in ('failed','reconnecting'),'Unexpected recovery')
        op=(state.get('character_selection') or {}).get('creation_operation')
        require(not op or op.get('status') in ('prepared','queued','pending','created_unverified'),'Unknown/rejected creation; close only')
        if state.get('ready'):self.report['latest_public']=public_assets(state,self.epoch);self.save()
        return state

    def guard(self,route):
        req=route.request
        try:
            self.bounded();path=urlsplit(req.url).path;body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body,self.identity),'Request outside exact allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error');unchanged(self.source,self.head);state=self.state()
                if path==POSTS[0]:self.preflight(state)
                else:self.inspect(state)
                if path in POSTS[1:4]:
                    require(lobby(state,self.epoch,self.original,prepared=path==POSTS[2],request=self.request if path==POSTS[3] else None)==self.identity,'Fresh lobby changed')
                    audit(state,self.budget.used,prepared=path==POSTS[2],listed=path==POSTS[3])
                if path==POSTS[2]:
                    require(journal()==self.prior_journal,'Journal changed before creation')
                    require(self.prior_journal is None or body['request_id']!=self.prior_journal['record']['request_id'],'Reused UUID')
                self.budget.claim(path)
                if path==POSTS[0]:self.owned=True;self.report['ended_offline']=False
                if path==POSTS[2]:self.request=copy(body);self.report['requested']=copy(body)
                self.post_record(path)
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)));self.save();route.abort()

    def response(self,reply):
        path=urlsplit(reply.url).path
        if path==POSTS[2] and reply.status==409:
            self.report['responses'].append(dict(path=path,status=409,stage=self.stage));return
        if path in (POSTS[1],POSTS[2],CANCEL):self.report['responses'].append(dict(path=path,status=reply.status,stage=self.stage))
        super().response(reply)

    def shot_panel(self,panel,name):
        path=self.out/name;self.page.locator(panel).screenshot(path=str(path),timeout=5000)
        self.report['screenshots'].append(dict(file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest()));self.save()

    def normal(self):
        state=self.state();self.preflight(state);self.report['ended_offline']=True
        self.report['offline_preflight']=copy(self.report['last_terminal_state'])
        self.prior_journal=journal();self.report['journal_before']=copy(self.prior_journal)
        if self.prior_journal:
            old=self.prior_journal['record'];require(old['slot'] in (0,1) and old['epoch']<self.epoch,'Prior journal is not an older other-slot completed creation')
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block');context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.report['browser']=dict(version=self.browser.version,executable='Google Chrome')
        self.page=context.new_page();self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response);self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.characterCreationUI&&!!window.characterSelectionUI&&!!window.growthUI')
        self.stage='login';self.click('#character-login',POSTS[0])
        state=self.wait(lambda s:s.get('phase')=='selecting');self.identity=lobby(state,self.epoch)
        self.original=copy(state['character_selection']['characters']);self.report['protected_full_rows']=copy(self.original)
        self.report['protected_full_rows_sha256']=digest(self.original)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        panel=self.page.locator('#character-creation');self.stage='templates';panel.locator('input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+POSTS[1]) as reply:panel.get_by_role('button',name='准备创建角色',exact=True).click()
        require(reply.value.status==200,'Templates failed')
        state=self.wait(lambda s:((s.get('character_selection') or {}).get('creation_templates') or {}).get('status')=='ready')
        require(lobby(state,self.epoch,self.original,prepared=True)==self.identity,'03 context changed')
        self.report['templates']=creation.prepare.templates(state['character_selection']['creation_templates'])
        self.page.wait_for_function('()=>characterCreationUI.draft!==null&&!characterCreationUI.templateFlight')
        panel.get_by_label('角色类型',exact=True).select_option('0');panel.get_by_label('外观候选',exact=True).select_option('8569')
        for label in ('增加力量','增加敏捷','增加准确','增加幸运','增加力量'):panel.get_by_role('button',name=label,exact=True).click()
        panel.get_by_label('角色名称',exact=True).fill(NEW['name'])
        draft=self.page.evaluate('()=>({slot:characterCreationUI.selectedSlot,type:characterCreationUI.draft.type,head:characterCreationUI.draft.head,attributes:characterCreationUI.draft.attributes,remaining:characterCreationUI.draft.remaining,name:characterCreationUI.draft.name,disabled:characterCreationUI.submitButton.disabled})')
        require(draft==dict(slot=2,type=0,head=8569,attributes=ATTRIBUTES,remaining=0,name=NEW['name'],disabled=False),'Normal DOM draft differs')
        self.report['draft']=draft;self.shot_panel('#character-creation','01-fixed-draft.png')
        self.stage='create';old_id=self.identity['selection_id']
        with self.page.expect_response(lambda r:r.url==ORIGIN+POSTS[2]) as reply:panel.get_by_role('button',name='提交创建请求',exact=True).click()
        require(reply.value.status in (200,409),'Creation HTTP unknown; no retry')
        state=self.wait(lambda s:((s.get('character_selection') or {}).get('selection_id') or 0)>old_id)
        require(self.request is not None,'No guarded creation intent');self.identity=lobby(state,self.epoch,self.original,request=self.request)
        audit(state,self.budget.used,listed=True);self.report['listed_full_rows']=copy(state['character_selection']['characters'])
        self.report['creation_result']=creation.operation(state['character_selection']['creation_last_result'],self.request)
        self.report['journal_after_creation']=journal();creation.operation(self.report['journal_after_creation']['record'],self.request)
        self.budget.listed=True;self.save()
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id&&!characterCreationUI.createFlight',arg=self.identity['selection_id'])
        self.shot_panel('#character-selection','02-three-listed.png')
        self.stage='select';self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+POSTS[3]) as reply:self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Select failed');state=self.wait(lambda s:s.get('ready') is True)
        self.report['entry_public']=public_assets(state,self.epoch);self.report['entry_visible_entities']=visible_entities(state);audit(state,self.budget.used,entered=True)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&growthUI.world===gameplay.world',arg=self.epoch)
        self.page.locator('[data-panel-target="role-panel"]').click()
        self.report['role_view']=self.page.evaluate('()=>({player:structuredClone(growthUI.world.player),free_points:document.getElementById("role-free-points").textContent,vitals:document.getElementById("role-vitals").textContent})')
        require(self.report['role_view']['free_points']==str(self.report['role_view']['player']['free_points']),'Role free points differ')
        self.shot_panel('#role-panel','03-initial-role.png')
        state=self.inspect(self.state());self.report['after_public']=public_assets(state,self.epoch);self.report['final_visible_entities']=visible_entities(state)
        require(STATIC<=self.report['assets'].keys(),'Required actual static responses absent')
        self.stage='logout';self.click('#live-disconnect','/api/logout');ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1));self.owned=False;self.report['ended_offline']=True
        self.report['packet_counts']=audit(ended,self.budget.used,entered=True)
        require([r['path'] for r in self.report['requests']]==POSTS,'Exact normal POST sequence differs')
        require(any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']),'Actual SSE missing')
        self.report['journal_after_close']=journal();creation.operation(self.report['journal_after_close']['record'],self.request)
        self.report['status']='observed'

    def execute(self):
        try:self.normal()
        except BaseException as error:self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage='cleanup';self.end=time.monotonic()+35;self.remaining=8
                try:
                    self.report['closes'].append(cleanup_owned(self.opener,self.state,self.epoch,self.budget,self.post_record))
                    self.owned=False;self.report['ended_offline']=True
                except BaseException as error:self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:getattr(obj,method)()
                    except BaseException as error:self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(base.read_regular(ROOT/('web/index.html' if p=='/' else 'web/'+p.lstrip('/')))).hexdigest()==sha for p,sha in self.report['assets'].items()),'Observed resources changed')
                self.report.update(assets_stable=True,source_sha256_end=self.source,commit_end=self.head,source_hashes_stable=True)
            except BaseException as error:self.report.update(status='failed',source_error=safe_error(error))
            if self.report['errors'] or self.owned:self.report['status']='failed'
            self.report['finished_utc']=datetime.now(timezone.utc).isoformat();self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status']=='observed' else 1


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused')
    parser=base.parser();parser.description=__doc__;args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes()));return 0
    require(args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0 and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
        and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0) or
             (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch==args.expected_offline_epoch-1 and args.expected_zone_connections in (0,1))),
        'Root lease and fresh runtime/offline attestations required')
    source,head=hashes(),selection.commit();require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head);require(set(OWN)<=tracked.keys(),'Committed tool required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    path=ROOT/args.output;require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused');out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t410-growth-hero-creation-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    out.mkdir();run=Run(args,source,head,loaded,out);run.report['tool_tracked_tree_sha256']=tracked
    return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))));raise SystemExit(1)
