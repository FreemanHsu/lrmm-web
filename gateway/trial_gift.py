"""D020.0.1 only. Acknowledgement text alone is never proof of delivery."""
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
from region_travel import _character, _contact, _integer


SPEAKER = SimpleNamespace(resource=290, npc_cell=(71,90))
TITLE = '请记住。每样物品，你只能领取一次！'
LABELS = ('技能术','智高无上','狂击','爆走','无敌','速攻','急攻','圣光')
SUCCESS = '体验道具 Q版技能术 已成功领取，右击背包的物品查看物品功能'
REFUSALS = ('背包空间不够','每样物品，你只能领取一次！')
INVALID = (ValueError, TypeError, KeyError, IndexError, AttributeError)


def require(ok):
    if not ok:
        raise ValueError('请核对当前角色、体验道具菜单、背包和领取记录。')


def delivered(before, after, slot):
    require(_integer(slot,0,79) and str(slot) not in before['inventory']['pocket'])
    copy = deepcopy(after)
    row = copy['inventory']['pocket'].pop(str(slot),None)
    expected = dict(slot=slot,item=897,count=1,option=0,option_level=0,duration=300,
                    synergy=0,synergy_level=0)
    require(strict_equal(row,expected) and strict_equal(copy,before))


def validate(r):
    require(type(r) is dict and set(r)=={'owner','epoch','entry','request','npc','before','status','after','slot'}
            and type(r['owner']) is list and len(r['owner'])==3
            and _integer(r['owner'][0],0,2) and type(r['owner'][1]) is str and r['owner'][1]
            and _integer(r['owner'][2],0,255) and _integer(r['epoch']) and _integer(r['entry'])
            and _integer(r['npc'],0,63) and type(r['request']) is str
            and re.fullmatch('[a-zA-Z0-9_-]{1,80}',r['request'])
            and r['status'] in ('pending','delivered','refused','unknown'))
    for image in (r['before'], r['after']):
        if image is not None:
            require(type(image) is dict and set(image)=={'inventory','gold'})
            assets(dict(inventory=image['inventory'],player=dict(gold=image['gold'])))
    require(r['before'] is not None)
    pocket = r['before']['inventory']['pocket']
    require(len(pocket)<80 and all(v['item']!=897 for v in pocket.values()))
    if r['status']=='delivered':
        require(r['after'] is not None)
        delivered(r['before'],r['after'],r['slot'])
    elif r['status']=='refused':
        require(r['slot'] is None and strict_equal(r['before'],r['after']))
    else:
        require(r['slot'] is None and r['after'] is None)
    return r


class TrialGift:
    """One opt-in character per runtime. No repeat of a previous reservation."""
    def __init__(self,path):
        self.store = AtomicJSONStore(path,validate)
        self.row = self.store.value
        self.name = self.offer = self.active = self.timer = None

    def check_idle(self):
        if self.store.faulted or self.row and self.row['status'] in ('pending','unknown'):
            raise ValueError('体验道具领取结果待核，暂停相关操作，请勿重复领取。')

    def capture(self,h):
        self.check_idle()
        owner = _character(h)
        f,w = h.dialog_session,h.world
        require(not self.row and owner[1]==self.name and w['map']=='057'
                and 0x68 in h.seen and w['pets_snapshot_complete'] and w['skills_snapshot_complete']
                and not f.pending and not f.uncertain and f.dialog)
        h.check_skill_idle()
        h.check_shop_idle()
        d = f.dialog
        req = f.requests[d['request_id']]
        require(req['choice']==2 and req['status']=='received' and d['resource']==290
                and d['revision']==f.revision and d['text']==TITLE and d['text_encoding_valid'] is True
                and d['options']==[dict(id=i,text='Q版'+s,text_encoding_valid=True)
                                    for i,s in enumerate(LABELS,12)])
        key = '5:'+str(d['npc'])
        page,generation = f.trial_page
        require(page==d['request_id'])
        contact = _contact(h,SPEAKER,key,generation)
        require(h.latest[0]['cell']==h.latest[0]['target'])
        image = deepcopy(assets(w))
        pocket = image['inventory']['pocket']
        require(len(pocket)<80 and all(v['item']!=897 for v in pocket.values()))
        candidate = dict(epoch=h.epoch, entry=h.entry_generation, revision=f.revision,
                         menu=page, npc=d['npc'], item=897, count=1, free=80-len(pocket))
        return candidate,contact,image,list(owner)

    def view(self,h):
        if self.row:
            try:
                if list(_character(h))==self.row['owner']:
                    status = self.row['status']
                    if self.store.faulted or status=='pending' and not self.active:
                        status = 'unknown'
                    return dict(status=status)
            except INVALID:
                pass
            return None
        if not self.name:
            return None
        try:
            snapshot = self.capture(h)
        except INVALID:
            return None
        if not self.offer or self.offer[0]['menu']!=snapshot[0]['menu']:
            self.offer = snapshot
        if strict_equal(self.offer,snapshot):
            return dict(status='available',candidate=deepcopy(snapshot[0]))

    def finish(self,h,status,after=None,slot=None):
        if not self.active:
            return
        self.active = None
        if self.timer:
            self.timer.cancel()
            self.timer = None
        result = dict(self.row,status=status,after=after,slot=slot)
        try:
            self.store.write(result)
            self.row = result
        except (OSError,ValueError):
            self.row = dict(self.row,status='unknown')
        h.emit('npc_session',state=self.snapshot(h),result=None)

    def snapshot(self,h):
        state = h.dialog_session.view()
        trial = self.view(h)
        if trial:
            state['trial'] = trial
        return state

    def observe(self,h,body):
        a = self.active
        if not a:
            return
        try:
            r,f = self.row,h.dialog_session
            require(a.flow is f and list(_character(h))==r['owner']
                    and a.contact==_contact(h,SPEAKER,'5:'+str(r['npc']),a.generation))
            image = deepcopy(assets(h.world))
            if body[0]==0x85:
                slot,item = inventory_delta(body)
                require(a.slot is None and item and strict_equal(item,image['inventory']['pocket'][str(slot)]))
                delivered(r['before'],image,slot)
                a.slot = slot
            if a.slot is None:
                require(strict_equal(image,r['before']))
            else:
                delivered(r['before'],image,a.slot)
            if body[0]==0xa7:
                d = f.dialog
                require(not a.success and d and d['request_id']==r['request'] and d['npc']==r['npc']
                        and d['resource']==290 and d['text_encoding_valid'] is True and not d['options'])
                if d['text'] in REFUSALS and a.slot is None:
                    self.finish(h,'refused',image)
                    return
                require(d['text']==SUCCESS)
                a.success = True
            if a.success and a.slot is not None:
                self.finish(h,'delivered',image,a.slot)
        except INVALID:
            self.finish(h,'unknown')

    async def submit(self,h,obj):
        async with h.request_lock:
            require(type(obj) is dict and set(obj)=={'request_id','expected','epoch'} and self.offer
                    and _integer(obj['epoch']) and obj['epoch']==h.epoch
                    and strict_equal(obj['expected'],self.offer[0]) and strict_equal(self.capture(h),self.offer))
            offer = self.offer
            c,contact,image,owner = offer
            rid = obj['request_id']
            f = h.dialog_session
            require(type(rid) is str and re.fullmatch('[a-zA-Z0-9_-]{1,80}',rid)
                    and rid not in f.requests and len(f.requests)<256)
            ticket = SimpleNamespace(flow=f,contact=contact,generation=f.trial_page[1],success=False,slot=None)

            def guard():
                if self.offer is not offer or h.dialog_session is not f or not strict_equal(self.capture(h),offer):
                    return False
                row = dict(owner=owner,epoch=c['epoch'],entry=c['entry'],request=rid,npc=c['npc'],
                           before=image,status='pending',after=None,slot=None)
                self.store.write(row)
                self.row,self.active,self.offer = row,ticket,None
                result,send = f.request(rid,c['npc'],290,12,c['revision'])
                require(send)
                self.timer = asyncio.get_running_loop().call_later(10,self.finish,h,'unknown')
                h.publish_dialog(result)
                return True

            try:
                await asyncio.wait_for(h.client.send_guarded(npc_request(c['npc'],12),guard),3)
            except (ProtocolError,OSError,TimeoutError,asyncio.CancelledError,*INVALID) as error:
                if self.active is ticket:
                    self.finish(h,'unknown')
                if isinstance(error,asyncio.CancelledError):
                    raise
                if not self.row or self.row['request']!=rid:
                    raise ValueError('领取未能核实，请检查记录，不能重复提交。') from error
            return dict(trial=self.view(h))
