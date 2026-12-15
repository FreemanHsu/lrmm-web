"""Reviewed branch coverage, not a replacement for original Lua game rules.

Source: docs/research/npc-dialog.md and t014-npc-deployment/configuration evidence.
The transport/state machinery is generic; only individually evidenced actions
are enabled until economic postconditions for the remaining branches exist.
"""
from hashlib import sha256

from region_travel import CHOICES, DIRECTIONS

# Only the initial dialogue is read-only. Later menu choices can set
# switches, remove items or change map even when two labels look identical.
FIELD_READS = {323: ('057', 162, 105), 324: ('059', 91, 162), 325: ('063', 129, 73),
               331: ('057', 154, 93), 332: ('059', 99, 166), 333: ('063', 134, 106),
               339: ('031', 202, 138), 308: ('035', 167, 65),
               1149: ('035', 203, 98), 235: ('131', 99, 152), 298: ('087', 120, 160),
               309: ('036', 130, 69), 310: ('038', 148, 85), 215: ('057', 92, 196)}
FIELD_BASIS = {215:'D110.0.1 PC 1–18',323:'D092.0.1 PC 1–20',324:'D092.0.2 PC 1–18',325:'D092.0.3 PC 1–18',
               331:'D093.0.1 PC 1–29',332:'D093.0.2 PC 1–29',333:'D093.0.3 PC 1–29',
               1149:'D006.1 lines 1–12',235:'D025.0.11 PC 1–36',298:'D028.0.1 PC 1–30'}
# Tree quest chain. A safe question can lead to a menu containing a write.
# Keep exact first-page option lists separate from the permitted replies.
INQUIRIES = {
    271: (('111',154,106), 'D071.0.2', (2,3,12,34), ()),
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
# D020.0.1–5 share the first three categories. This grants no delivery.
TRIAL_READS = {290: ('057',71,90), 291: ('059',126,123), 292: ('060',93,145),
               293: ('063',66,147), 294: ('067',212,142)}
SPECIAL_READS = {229: ('057',162,96), 230: ('059',91,153), 231: ('060',75,74),
                 232: ('063',130,64), 233: ('067',93,169), **TRIAL_READS,
                 742: ('057',108,119), 981: ('057',118,93)}
TRIAL_MENU = ('我带来了好消息。我给你们带来了免费的装备', '体验道具一', '体验道具二', '体验道具三')


def trial_page_current(flow, entity):
    """Only the original first menu can lead to one category, never an award."""
    d = flow.dialog
    if (not d or entity['resource'] not in TRIAL_READS or d['resource'] != entity['resource'] or d['npc'] != entity['id']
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


# Source, request choice and exact decoded reply (SHA-256, UTF-8).
# The value identifies an existing walking landmark, never an NPC action.
INQUIRY_ROUTES = {
    (266, 1, 'c207effd8ac76e7d3761e0b47e9c49cb668b4dfb40ca1b079f346992e59ab556'): 'odin',  # D118:12
    (270, 1, '7f1e82f880c0ad3497f77e627a66499499730da768052c0d59f62bc8d2b9e1e5'): 'shira',  # D119:11
    (259, 1, '536620704689d7ddd1462a5d45cc9be65aaba7d25496807707b6883fe4ef9ee8'): 'heri',  # D115:28
    (259, 1, 'a3c3be073d9e4060a1d901e1f5b7e19744f2cbf08f61de6503b8558d5c276fb5'): 'manpis',  # D115:35
    (259, 1, 'fb21ec8ef22e4d78836aa74b2d85490d82ddf3f4525dca8e478337ff94c28b5b'): 'elder',  # D115:53
    (259, 3, 'e47daf4179f6f38fa761cf666919ace4322463f9a978d0407ebef4deaa9019cd'): 'odin',  # D115:58
    (319, 1, 'c860aa8d44e494796632171cc940992a3bcc1b8d7b12c04c25139e921fea1448'): 'gordon',  # D125:15
    (319, 2, '57dfcbe97077eac1d14cda442ec2bd77a0ba6e7412de09a9acc4af37cffa81c9'): 'shira',  # D125:20
    (224, 1, '717a3b235b74dc97644ab6b12f5d612ad476cb43cc758737c8cba17a3c2d044c'): 'shira',  # D113:12
    (286, 1, 'bf38aa4e6f0c9fd0cbf774dc7c96747dee56891afa321a7bfbc16bd3f07f4e43'): 'preda',  # D120:20
    (314, 1, 'bba48d6ffebaf8b5d167c76e17d2cf7921612d667cfd3751ae331cf7eba1f901'): 'elder',  # D123:7
}


def _inquiry_step(flow, entity):
    """Identify the exact request and speaker for one matched reply."""
    d = flow.dialog
    if (not d or d['resource'] not in INQUIRIES or d['resource'] != entity.get('resource')
            or entity.get('id') != d['npc']
            or getattr(flow, 'inquiry_speaker', None) != (d['request_id'], entity.get('entry_generation'))
            or not d['items'] or d['items'][0]['id'] != 0 or not d['text']
            or any(not item['text_encoding_valid'] for item in d['items'])):
        return None
    return flow.requests.get(d['request_id'], {}).get('choice')


def inquiry_route(flow, entity, world):
    """Only a terminal reply at the current source can offer a walking preview."""
    step = _inquiry_step(flow, entity)
    d = flow.dialog
    if (step is None or d['options'] or len(d['items']) != 1
            or not d['text_encoding_valid'] or d['items'][0]['text'] != d['text']
            or not field_read_current(world, entity, entity.get('entry_generation'))):
        return None
    digest = sha256(d['text'].encode('utf8')).hexdigest()
    return INQUIRY_ROUTES.get((d['resource'], step, digest))


# D071.0.2 can return a write after a question. Bind even the second
# question to the entire preceding page. Choices 22 and 32 are never reads.
FRIENDSHIP_PAGES = (
    (1, '咦？你想要什么？我现在很忙，没有时间跟你这样的孩子玩，离开我的视线',
     ((2,'你知道友谊的信物吗？'),), 2),
    (1, '你又是来这里拿友谊的信物的吗？', ((3,'是的'),), 3),
    (1, '你找到了所有的碎片了吗？', ((32,'是的，找到了'),(33,'没有'),(34,'任务信息')), 34),
    (2, '你怎么知道的？我的朋友卡勒尼给我的一份礼物。我不能给你，但如果你真的需要它，你一定要帮我',
     ((12,'什么？'),), 12),
)


def inquiry_choices(flow, entity):
    """Only return reviewed questions for the current speaker and reply."""
    step = _inquiry_step(flow, entity)
    if step is None:
        return []
    d = flow.dialog
    if d['resource'] == 271:
        for previous, title, options, choice in FRIENDSHIP_PAGES:
            if step != previous or d['text'] != title or d['text_encoding_valid'] is not True:
                continue
            expected = [dict(id=i, text=t, text_encoding_valid=True)
                        for i,t in ((0,title), *options)]
            if d['items'] == expected and d['options'] == expected[1:]:
                return [choice]
        return []
    if step != 1:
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
    229:{'open':'read_only','choices':{},'basis':'D025.0.2 PC 1–36. Fare preview separate. No PK.'},
    230:{'open':'read_only','choices':{},'basis':'D025.0.5 PC 1–36. Fare preview separate. No PK.'},
    231:{'open':'read_only','choices':{},'basis':'D025.0.3 PC 1–36. Fare preview separate. No PK.'},
    232:{'open':'read_only','choices':{},'basis':'D025.0.4 PC 1–36. Fare preview separate. No PK.'},
    233:{'open':'read_only','choices':{},'basis':'D025.0.6 PC 1–36. Fare preview separate. No PK.'},
    742:{'open':'read_only','choices':{},'basis':'D106.0.1 PC 1–250. Qualification only.'},
    981:{'open':'read_only','choices':{},'basis':'D107.0.1 PC 1–540. Qualification only.'},
    **{r:{'open':'read_only','choices':{i:'read_only' for i in (2,3,4)},
         'basis':f'D020.0.{r-289} PC 1–74. Categories only. Choices 12–31 can award an item and write a switch.'} for r in TRIAL_READS},
    269:{'open':'restricted','choices':{},'basis':'D008.0.1: other classes return at PC 13. Ditt can read active 115. No generic hand-in.'},
    322:{'open':'restricted','choices':{},'basis':'D010.0.1: non-Finn returns at PC 13. Finn requires preview even for choice 1.'},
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
