"""Reviewed branch coverage, not a replacement for original Lua game rules.

Source: docs/research/npc-dialog.md and t014-npc-deployment/configuration evidence.
The transport/state machinery is generic; only individually evidenced actions
are enabled until economic postconditions for the remaining branches exist.
"""
from region_travel import CHOICES, DIRECTIONS

# Only the initial dialogue is read-only. Later menu choices can set
# switches, remove items or change map even when two labels look identical.
FIELD_READS = {339: ('031', 202, 138), 308: ('035', 167, 65),
               1149: ('035', 203, 98), 235: ('131', 99, 152), 298: ('087', 120, 160),
               309: ('036', 130, 69), 310: ('038', 148, 85)}
FIELD_BASIS = {1149:'D006.1 lines 1–12',235:'D025.0.11 PC 1–36',298:'D028.0.1 PC 1–30'}
# Tree quest chain. A safe question can lead to a menu containing a write.
# Keep exact first-page option lists separate from the permitted replies.
INQUIRIES = {
    266: (('031',96,191), 'D118.1', (2,), (((2,'金梳子？'),),)),
    270: (('002',153,156), 'D119.1', (2,), (((2,'好吧，请继续'),),)),
    259: (('060',75,58), 'D115.1', (3,), (((3,'是的'),),)),
    319: (('050',138,98), 'D125.1', (2,), (((2,'全家福的信息'),),)),
    202: (('066',170,171), 'D108.1', (3,), (((3,'我要去狂风地牢'),),)),
    224: (('015',168,123), 'D113.1', (2,), (((2,'关于权杖'),),)),
    286: (('052',45,39), 'D120.1', (2,3,12),
          (((12,'我怎样才能找到它呢？'),),
           ((2,'更多关于黄金玻璃瓶'),(3,'魔法的镜子'),(4,'如何得到魔法的镜子')))),
    314: (('021',191,194), 'D123.1', (), ()),
}
SPECIAL_READS = {229: ('057', 162, 96), 290: ('057', 71, 90)}
TRIAL_MENU = ('我带来了好消息。我给你们带来了免费的装备', '体验道具一', '体验道具二', '体验道具三')


def trial_page_current(flow, entity):
    """Only the original first menu can lead to one category, never an award."""
    d = flow.dialog
    if (not d or d['resource'] != 290 or entity['resource'] != 290 or d['npc'] != entity['id']
            or getattr(flow, 'trial_speaker', None) != (d['request_id'], entity.get('entry_generation'))
            or flow.requests.get(d['request_id'], {}).get('choice') != 1):
        return False
    expected = [dict(id=i, text=t, text_encoding_valid=True) for i, t in zip((0,2,3,4), TRIAL_MENU)]
    return d.get('items') == expected and d['options'] == expected[1:]


def field_read_current(world, entity, generation):
    resource = entity.get('resource')
    location = ('057',130,95) if resource==201 else FIELD_READS.get(resource) or SPECIAL_READS.get(resource)
    if resource in INQUIRIES:
        location = INQUIRIES[resource][0]
    if location is None:
        return True
    zone, x, y = location
    return (world.get('map') == zone and type(generation) is int and generation > 0
            and type(entity.get('entry_generation')) is int and entity['entry_generation'] == generation
            and entity.get('cell') == [x, y] and all(type(n) is int for n in entity['cell']))


def inquiry_choices(flow, entity):
    """Bind a single read-only follow-up to this speaker's original first reply."""
    d = flow.dialog
    if (not d or d['resource'] not in INQUIRIES or d['resource'] != entity.get('resource')
            or entity.get('id') != d['npc']
            or getattr(flow, 'inquiry_speaker', None) != (d['request_id'], entity.get('entry_generation'))
            or flow.requests.get(d['request_id'], {}).get('choice') != 1
            or not d['items'] or d['items'][0]['id'] != 0 or not d['text']
            or any(not item['text_encoding_valid'] for item in d['items'])):
        return []
    _, _, safe, menus = INQUIRIES[d['resource']]
    options = tuple((o['id'], o['text']) for o in d['options'])
    return [i for i, _ in options if i in safe] if options in menus else []


POLICY={
    **{r: {'open':'read_only','choices':dict.fromkeys(choices, 'read_only'),
           'basis':script+' first page and reviewed questions only'}
       for r, (_,script,choices,_) in INQUIRIES.items()},
    201:{'open':'read_only','choices':{i:'read_only' for i in (2,12,22,32,42,63,64,72)},
         'basis':'D003.0.2. No generic 52, 62, 82, or enchantment.'},
    229:{'open':'read_only','choices':{},'basis':'D025.0.2 PC 1–36. No city or PK transfer.'},
    290:{'open':'read_only','choices':{i:'read_only' for i in (2,3,4)},
         'basis':'D020.0.1 PC 1–74. Categories only. Choices 12–31 can award an item and write a switch.'},
    269:{'open':'restricted','choices':{},'basis':'D008.0.1: active 115 may read choice 1 only. No generic pet hand-in.'},
    322:{'open':'restricted','choices':{},'basis':'D010.0.1: even choice 1 requires the profession preview.'},
    **{r: {'open':'read_only','choices':{},
           'basis':FIELD_BASIS.get(r,'D050.0.1 and D009.0.2–4')+', initial dialogue only'} for r in FIELD_READS},
    265:{'open':'restricted','choices':{},'basis':'D009.0.1: only non-Jane refusal. Jane requires a separate preview even for choice 1.'},
    **{r: {'open':'read_only',
           'choices':{i:('transition' if any(d.resource==r and d.candidate==i for d in DIRECTIONS)
                         else 'read_only') for i in ids},
           'basis':'D060, D062, D063 require the original menu and same speaker at write time'}
       for r,ids in CHOICES.items()},
    263:{'open':'read_only','choices':{},'basis':'NPC_QUEST_263 reads the switches on open. 12 and 2 require quest 104 intent.'},
    220:{'open':'read_only','choices':{},'basis':'NPC_QUEST_220 reads the switches on open. 12 and 2 require quest 105 intent.'},
    217:{'open':'read_only','choices':{},'basis':'NPC_QUEST_217 reads the switches on open. 12 and 2 require quest 106 intent.'},
    250:{'open':'read_only','choices':{n:'read_only' for n in (2,12,22,32,82,112,142)},'basis':'Guild menu pages only. Accept, gather and deliver require quest intent.'},
    207:{'open':'read_only','choices':{n:'read_only' for n in (2,12,22,52)},'basis':'Quest26 type3 introduction only. 32/42 and 62/72 require bound intents.'},
    248:{'open':'read_only','choices':{n:'read_only' for n in (2,12,42)},'basis':'Quest28 synthesis guild. Pet consumption and award require a bound roster.'},
    206:{'open':'read_only','choices':{2:'read_only'},'basis':'Quest 145 farm. Granting a fruit box requires a bound acceptance.'},
    205:{'open':'read_only','choices':{},'basis':'Quest 145 recipient. Choice 2 consumes the fruit box.'},
    320:{'open':'read_only','choices':{},'basis':'Quest 140 tree. Picking one fruit needs a separate gather intent.'},
    268:{'open':'read_only','choices':{2:'read_only'},'basis':'Quest 141 stone. Only page progression, never switch 299.'},
    311:{'open':'read_only','choices':{2:'read_only'},'basis':'Quest 142 recipient. Delivery consumes the box and requires intent.'},
    300:{'open':'read_only','choices':{12:'read_only'},'basis':'T1053/T817 quest54: open1 and12 only read menus;2/32 require bound NPC300 intent;22/116 not enabled'},
    256:{'open':'read_only','choices':{n:'read_only' for n in (3,22,23,203)},'basis':'T935/T949 NPC_QUEST_256 original advanced9/10 paths; paid202 requires bound learning intent and group2 prerequisite'},
    251:{'open':'quest_menu','choices':{n:'quest_menu' for n in (2,33)},'basis':'T598 quest251; stage guard excludes completed hidden-switch10 write;101/32 require consumption intent'},
    210:{'open':'read_only','choices':{n:'read_only' for n in (2,3,4,5)},'basis':'T558 original quest210 menu reads; final6/12 require separate quest action intent'},
    # T418/T700/T756 original267 forward learning branches. Economic201 is separately guarded.
    267:{'open':'read_only','choices':{n:'read_only' for n in (53,72,73,74,82,83,84,85,88,89,121,202)},'basis':'T418/T700/T756 NPC_QUEST_267 original skill1/2/3/4/7/8 forward paths; final201 requires bound learning intent'},
    281:{'open':'read_only','choices':{},'basis':'NPC_QUEST_281 req1: GetHeroName and menu only'},
    295:{'open':'read_only','choices':{},'basis':'NPC_QUEST_295 req1: literal text only'},
    283:{'open':'read_only','choices':{2:'transition'},'basis':'Existing real 057 to 111 free transfer evidence'},
    # T211 current deployment + T213 original bytecode: req1 reads the name
    # and returns a menu (also writes Lua globals name/req). Req2 grants assets
    # and changes map/revive point; it is NOT an ordinary free transfer.
    383:{'open':'read_only','choices':{},'basis':'T211/T213 NPC_QUEST_383 req1: name and menu only; no asset/task/map effects'},
}
def capabilities():
    return {str(resource):{'open':True,'choices':list(policy['choices'])} for resource,policy in POLICY.items()}
