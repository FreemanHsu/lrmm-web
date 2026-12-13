"""Original quest26 (Boy) and quest28 (synthesis guild), fixed selectors only."""
from quest_action import _integer
from quest_guild_hunt import _first_free

TRACKS = {
    207: {
        132: dict(quest=132, map='057', name='狄默亚', choices={'accept': 32, 'submit': 42}, reads=(1, 2, 12, 22)),
        133: dict(quest=133, map='057', name='狄默亚', choices={'accept': 62, 'submit': 72}, reads=(1, 52)),
    },
    248: {
        143: dict(quest=143, map='057', name='合成员', choices={'accept': 22, 'submit': 32}, reads=(1, 2, 12)),
        144: dict(quest=144, map='057', name='合成员', choices={'accept': 52, 'submit': 62}, reads=(1, 42)),
    },
}
SILENT_ACCEPT = (132, 133, 138)
PET_DELIVERY = (139, 143, 144)

SOURCE_207 = 'd7ad0d16abedf99e4380ef231cede6f08df6554776369d729026cba1a32ef991'
SOURCE_248 = '6d88c9d9f9ec7571f76e439a34aa42d138a51292370ca19d984710faa6110d80'
TRACK_MENUS = {
    (207, 132, False, 1): (' 欢迎光临！你是使用枪作为武器的小精灵。我会介绍一下自己，我的名字叫狄默亚，我是马吉利塔杂货店的老板。', 2, '认识你很高兴。'),
    (207, 132, False, 2): ('我想得到你的帮助。我的一个朋友找到了一个机械系怪物，但他说，那个怪物坏了。', 12, '这件事很奇怪。'),
    (207, 132, False, 12): ('是吧？我检查的时候，我就知道它坏了，所以我一直堆放在那里。你会帮我找到损坏的部分吗？', 22, '我怎么帮你？'),
    (207, 132, False, 22): ('不错。我想我找到了合适的人。首先，我们必须解决控制单元。根据我的研究，你可以到米格瑞塔中部草原猎杀钳子怪，就能得到控制装置固定板 。我们需要6个，让我们开始吧。', 32, '好的'),
    (207, 132, True, 1): ('好了，你找到了控制装置固定板？', 42, '是的，我找到了'),
    (207, 133, False, 1): ('欢迎光临！我等着你。我已经完成了组装控制单元。我们仍然有大量的工作要做，但首先它看起来很不错。', 52, '接下来我该怎么做？'),
    (207, 133, False, 52): ('我需要更多的零件——输入装置。根据我的研究，你可以到罗林克斯平原抓住斯芬克思就能得到，我需要2个。', 62, '好的'),
    (207, 133, True, 1): ('你有没有带来输入装置？', 72, '我带来了'),
    (248, 143, False, 1): ('你好，我是合成工会的的罗伊。我在这里为我们工会收会员呢', 2, '我要怎么才能加入你们工会？'),
    (248, 143, False, 2): ('你要通过我们的考验。@{name} 你知道要怎么才能成为伟大工会的一员吗？', 12, '我要做些什么呢？'),
    (248, 143, False, 12): ('首先，我们会给你一个会员认证书。有一个简单的考验，后来会是困难的，但任务越危险，奖励越丰盛。你想参加考验吗？', 22, '恩'),
    (248, 143, True, 1): ('啊~{name} 你找到达Q拉宠物蛋了？', 32, '是的'),
    (248, 144, False, 1): ('当我遇到问题的时候，你需要过来', 42, '什么问题？'),
    (248, 144, False, 42): ('我只想指派一个人。你要接受本次任务吗？一个简单的任务', 52, '什么任务？'),
    (248, 144, True, 1): ('找到样品了没？', 62, '找到了一个样品'),
}
TRACK_REPLIES = {
    (132, 'submit'): '我要开始装配控制装置固定板了。我准备好下一个任务会通知你的',
    (133, 'submit'): '好。你带来的输入设备虽然不完全一样，但我会搞定的。我准备好下一个任务会通知你的',
    (143, 'accept'): '这是非常明智的选择。好吧，我会提供考验的信息给你。这是常见的合成行会的要求。找一个达Q拉宠物蛋给我。谢谢',
    (143, 'submit'): '哇。您做的很好，对于新人来说，你做到已经很不容易了。@恭喜！{name}，你现在已经是我们工会的一员了。我希望能和你们成为好朋友。这个证书你要保管好，不要把它弄丢了！再见。',
    (144, 'accept'): '此任务来自突变研究所。在欧文草原和古德草原周围发现了一种奇怪的怪物。研究说说它可能是怪物突变形成的一个变种，它们需要采集一个样品回来研究。因为比较危险，所以他们想委托你这个勇士去完成。我们不知道那个怪物叫什么？但是它嘴很大，我们暂且叫它变种大嘴怪吧',
    (144, 'submit'): '呵呵，这确实是一个变种。这个就交给研究所去处理吧，这是给你的奖励',
}
REFUSALS = {
    132: '收集控制装置固定板是一项艰巨的任务。你最好快点！什么？你忘了如何得到它？米格瑞塔中部草原钳子怪，你可以从那得到它。',
    133: '你没有找到2个输入装置，如果你忘了在哪里找到，你可以到罗林克斯平原抓住斯芬克思',
    143: '恩，你还没有达Q拉宠物蛋，虽然我不是一个出色的宠物合成师，但是我都能做到',
    144: '你没有带回来样品',
}


def track_stage(resource, quests):
    first, second = TRACKS[resource]
    if resource == 207 and any(str(q) in quests for q in range(134, 138)):
        raise ValueError('当前英雄任务阶段未开放')
    if type(quests.get(str(first))) is int and quests.get(str(first)) == 2:
        q = second
    elif str(second) not in quests:
        q = first
    else:
        raise ValueError('任务记录顺序不符')
    if str(q) in quests and (type(quests[str(q)]) is not int or quests[str(q)] != 1):
        raise ValueError('任务状态不符')
    return q


def source_pet(snapshot):
    """The script selects by species. Refuse ambiguous or equipped sources."""
    rows = [rec['projection']['view'] for rec in snapshot['records'].values()
            if rec['projection']['view']['resource'] == 61]
    if (len(rows) != 1 or rows[0]['storage'] != 1 or any(rows[0]['equipment_items'])
            or any(rows[0]['equipment_durations'])):
        raise ValueError('请仅保留一只未出战、无装备的达Q拉')
    return {k: rows[0][k] for k in ('slot', 'name', 'resource', 'level', 'variant', 'sex')}


def pet_slot(quest, expected):
    roster = expected['roster']
    free = _first_free(roster, removing=quest == 143)
    if quest == 144:
        return free
    source = expected['source']
    if (type(source) is not dict or set(source) != {'slot', 'name', 'resource', 'level', 'variant', 'sex'}
            or type(source['name']) is not str or '\ufffd' in source['name']
            or type(source['resource']) is not int or source['resource'] != 61):
        raise ValueError('请核对达Q拉身份')
    for key, maximum in (('slot', 19), ('variant', 255), ('sex', 1), ('level', 65535)):
        _integer(source[key], maximum, key)
    if not source['level'] or f"1:{source['slot']}" not in roster['slots']:
        raise ValueError('达Q拉不在原宠物口袋')
    return source['slot']


def project_removal(snapshot, body, sequence):
    source = source_pet(snapshot)
    if bytes(body) != bytes((0x91, source['slot'])):
        raise ValueError('未收到目标达Q拉移除记录')
    records = dict(snapshot['records'])
    del records[f"1:{source['slot']}"]
    return dict(snapshot, records=records, last_sequence=sequence, revision=snapshot['revision'] + 1)
