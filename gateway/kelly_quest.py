"""D003.0.2. Inspecting the potion completes 169. Only the next step spends it."""
import asyncio
from copy import deepcopy
import re
from types import SimpleNamespace

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from gameplay import inventory_delta
from npc import npc_request
from ordinary_pickup import strict_equal
from player_trade import assets
from quest_state import parse_quest_update
from region_travel import _character, _contact, _integer


KELLY = SimpleNamespace(resource=201, npc_cell=(130,95))
# Last read, title and complete options. Final A7 may be a continuation menu.
PAGES = {
    52: (42,'解除诅咒药水。但是它似乎并不容易得到',[(52,'我会找到它的')]),
    62: (1,'你已经得到了药水吗？',[(62,'是的，先生'),(63,'太难了'),(64,'任务信息')]),
    72: (62,'谢谢你带来药水解除了我的诅咒。你可以读懂符文吗？或许你不要读懂，我会翻译给你听的。',[(72,'什么东西？')]),
    82: (72,'我在勇气试炼场发现了一本书，上面说明如何合成强化装备，如果你想要的话，我为你制作一个',[(82,'好的，谢谢')]),
}
REPLIES = {52:('我会等着你。',[]), 62:PAGES[72][1:],
           82:('我要使用药水了。由于诅咒，我都会在这里，你可以任何时候过来。',[])}
WRITES = {52:(169,1), 62:(169,2), 82:(170,1)}
INVALID = (ValueError, KeyError, TypeError, AttributeError, IndexError)


def require(ok):
    if not ok:
        raise ValueError('凯利的测试进度、药水或对话已变化，请核对任务日志。')


def matches(d,title,options):
    return (d and d['resource']==201 and d['text_encoding_valid'] is True and d['text']==title
            and d['options']==[dict(id=i,text=t,text_encoding_valid=True) for i,t in options])


def page(flow,entity,choice):
    d = flow.dialog
    prior,title,options = PAGES[choice]
    return (matches(d,title,options) and d['npc']==entity['id'] and d['revision']==flow.revision
            and getattr(flow,'kelly_page',None)==(d['request_id'],entity['entry_generation'])
            and flow.requests[d['request_id']]['choice']==prior
            and flow.requests[d['request_id']]['status']=='received')


def potion_slot(image):
    found = [(k,v) for k,v in image['inventory']['pocket'].items() if v['item']==8019]
    if not found:
        return None
    require(len(found)==1)
    k,v = found[0]
    require(strict_equal(v,dict(slot=int(k),item=8019,count=1,option=0,option_level=0,
                                duration=0,synergy=0,synergy_level=0)))
    return int(k)


def validate(rows):
    require(type(rows) is list and 1<=len(rows)<=9)
    previous = {}
    for r in rows:
        require(type(r) is dict and set(r)=={'owner','epoch','entry','request','npc','choice','before','status'}
                and _integer(r['epoch']) and _integer(r['entry']) and _integer(r['npc'],0,63)
                and type(r['request']) is str and re.fullmatch('[a-zA-Z0-9_-]{1,80}',r['request'])
                and r['status'] in ('pending','unknown','confirmed'))
        owner = r['owner']
        require(type(owner) is list and len(owner)==3 and _integer(owner[0],0,2)
                and type(owner[1]) is str and owner[1] and _integer(owner[2],0,255))
        choice,before = r['choice'],r['before']
        require(type(choice) is int and choice=={None:52,52:62,62:82}.get(previous.get(tuple(owner)))
                and type(before) is dict and set(before)=={'gold','inventory','quests'})
        previous[tuple(owner)] = choice
        assets(dict(inventory=before['inventory'],player=dict(gold=before['gold'])))
        q = before['quests']
        require(type(q) is dict and all(k.isdecimal() and _integer(v,0,255) for k,v in q.items())
                and '170' not in q and q.get('169')=={52:None,62:1,82:2}[choice]
                and (choice==52 or potion_slot(before) is not None))
        require(r is rows[-1] or r['status']=='confirmed')
    return rows


def image(h):
    require(h._quest_current() and h.world['quests_snapshot_complete'] is True)
    return deepcopy(dict(assets(h.world),quests=h.world['quests']))


class KellyQuest:
    def __init__(self,path):
        self.store = AtomicJSONStore(path,validate,max_bytes=512*1024)
        self.rows = self.store.value or []
        self.active = self.offer = None

    def check_idle(self):
        if self.store.faulted or self.rows and self.rows[-1]['status']!='confirmed':
            raise ValueError('凯利的测试结果待核，请保留存档，不要再次提交。')

    def previous(self,owner):
        return next((r for r in reversed(self.rows) if r['owner']==owner),None)

    def allow_read(self,h,entity,choice):
        if choice!=72:
            return True
        row = self.previous(list(_character(h)))
        return (row and row['choice']==62 and row['status']=='confirmed' and row['epoch']==h.epoch
                and page(h.dialog_session,entity,72) and row['request']==h.dialog_session.dialog['request_id'])

    def capture(self,h):
        self.check_idle()
        h.check_skill_idle()
        h.check_shop_idle()
        owner,f = list(_character(h)),h.dialog_session
        w,d = h.world,f.dialog
        require(w['map']=='057' and 0x68 in h.seen and w['pets_snapshot_complete']
                and w['skills_snapshot_complete'] and not f.pending and not f.uncertain and d)
        prior = self.previous(owner)
        choice = {None:52,52:62,62:82}[prior and prior['choice']]
        key = '5:'+str(d['npc'])
        require(page(f,w['entities'][key],choice) and h.latest[0]['cell']==h.latest[0]['target'])
        generation = f.kelly_page[1]
        contact = _contact(h,KELLY,key,generation)
        before = image(h)
        slot = potion_slot(before)
        candidate = dict(epoch=h.epoch,entry=h.entry_generation,npc=d['npc'],menu=d['request_id'],
                         revision=d['revision'],choice=choice,slot=slot)
        record = dict(owner=owner,epoch=h.epoch,entry=h.entry_generation,npc=d['npc'],choice=choice,
                      request='preview',before=before,status='pending')
        validate(self.rows+[record])
        return candidate,record,contact,generation

    def snapshot(self,h,state):
        if not self.rows and (h.dialog_session.dialog or {}).get('resource')!=201:
            return state
        try:
            row = self.previous(list(_character(h)))
            if row and row['status']!='confirmed':
                state['kelly'] = dict(status='pending' if self.active else 'unknown',choice=row['choice'])
            elif (h.dialog_session.dialog or {}).get('resource')==201:
                if row:
                    if row['choice']==62 and h.dialog_session.dialog['request_id']!=row['request']:
                        state['kelly'] = dict(status='interrupted')
                    else:
                        state['kelly'] = dict(status='confirmed',choice=row['choice'])
                snap = self.capture(h)
                if not self.offer or self.offer[0]['menu']!=snap[0]['menu']:
                    self.offer = snap
                if strict_equal(snap,self.offer):
                    state['kelly'] = dict(status='available',candidate=deepcopy(snap[0]))
        except INVALID:
            pass
        return state

    def finish(self,h,status):
        if not self.active:
            return
        self.active.timer.cancel()
        self.active = None
        rows = self.rows[:-1]+[dict(self.rows[-1],status=status)]
        try:
            self.store.write(rows)
            self.rows = rows
        except (OSError,ValueError):
            self.rows[-1]['status'] = 'unknown'
        h.emit('npc_session',state=self.snapshot(h,h.dialog_session.view()),result=None)

    def observe(self,h,body):
        a = self.active
        if not a:
            return
        r = self.rows[-1]
        choice,npc = r['choice'],r['npc']
        q,state = WRITES[choice]
        try:
            require(list(_character(h))==r['owner'] and a.flow is h.dialog_session
                    and (h.epoch,h.entry_generation)==(r['epoch'],r['entry'])
                    and a.contact==_contact(h,KELLY,'5:'+str(npc),a.generation))
            if body[0]==0x42:
                require(not a.quest and parse_quest_update(body)==dict(quest=q,state=state))
                a.quest = True
                a.expected['quests'][str(q)] = state
            elif body[0]==0x85:
                require(choice==82 and not a.spent and inventory_delta(body)==(a.slot,None))
                a.spent = True
                del a.expected['inventory']['pocket'][str(a.slot)]
            elif body[0]==0xa7:
                d = a.flow.dialog
                require(not a.reply and matches(d,*REPLIES[choice]) and d['npc']==npc
                        and d['request_id']==r['request'])
                a.reply = True
            require(strict_equal(image(h),a.expected))
            if a.quest and a.reply and (choice!=82 or a.spent):
                self.finish(h,'confirmed')
        except INVALID:
            self.finish(h,'unknown')

    async def submit(self,h,obj):
        async with h.request_lock:
            require(type(obj) is dict and set(obj)=={'request_id','epoch','expected'} and self.offer
                    and _integer(obj['epoch']) and obj['epoch']==h.epoch
                    and strict_equal(obj['expected'],self.offer[0]) and strict_equal(self.capture(h),self.offer))
            offer = self.offer
            c,r,contact,generation = offer
            f,rid = h.dialog_session,obj['request_id']
            require(type(rid) is str and re.fullmatch('[a-zA-Z0-9_-]{1,80}',rid)
                    and rid not in f.requests and len(f.requests)<256
                    and all(row['request']!=rid for row in self.rows))
            ticket = SimpleNamespace(flow=f,contact=contact,generation=generation,slot=c['slot'],
                                     expected=deepcopy(r['before']),quest=False,spent=False,reply=False)

            def guard():
                if self.offer is not offer or not strict_equal(self.capture(h),offer):
                    return False
                rows = self.rows+[dict(r,request=rid)]
                self.store.write(rows)
                self.rows,self.active,self.offer = rows,ticket,None
                ticket.timer = asyncio.get_running_loop().call_later(10,self.finish,h,'unknown')
                result,send = f.request(rid,c['npc'],201,c['choice'],c['revision'])
                require(send)
                f.kelly_page = rid,generation
                h.publish_dialog(result)
                return True

            try:
                await asyncio.wait_for(h.client.send_guarded(npc_request(c['npc'],c['choice']),guard),3)
            except (ProtocolError,OSError,TimeoutError,asyncio.CancelledError,*INVALID) as error:
                if self.active is ticket:
                    self.finish(h,'unknown')
                if isinstance(error,asyncio.CancelledError):
                    raise
                if not self.rows or self.rows[-1]['request']!=rid:
                    raise ValueError('本次操作未能核实，请先核对任务和背包。') from error
            return dict(status=self.rows[-1]['status'])
