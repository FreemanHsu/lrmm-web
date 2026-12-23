"""Read-only reconciliation of the review rows and observed UI. No verdicts."""
import csv
import hashlib
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT/'server/acceptance/client11/fixtures'
COUNTS = Counter(延期=72, 取消=3, 局部=74, 待适配=46)
# Snapshot root, required control, observed role (role does not imply eligibility).
SCREENS = {
    'login': ('#entry', '#character-login', '未登录'),
    'create': ('#character-creation', '#remake-create', 'A 空号建角'),
    'select': ('#character-selection', '#character-selection label', 'A 单角色选角'),
    'scene': ('.place', '#world', 'A 出生地 057，无战斗'),
    'peer': ('#player-menu', '#player-menu strong', 'A 右键同屏 B'),
    'battle': ('#battle-panel', '#battle-attack', 'A 安全区，非死亡'),
    'skills': ('#skill-panel', '#skill-list', 'A 初始职业 0，未升级'),
    'music': ('#bgm-controls', '#bgm-enabled', 'A 游戏内'),
    'quest': ('#quest-panel', '#quest-submit', 'A 初始任务簿'),
    'accepted': ('#quest-panel', '#quest-submit', 'A 已接 401，未交付'),
    'pet': ('#pet-panel', '#pet-list', 'A 一只初始宠，无合成副宠'),
    'teamPet': ('#pet-panel', '#pet-team', 'A 一宠出战，未死亡'),
    'inventory': ('#economy-panel', '#gear-list', 'A 已领装备和补给'),
    'shop': ('#economy-shop', '#shop-tier', 'A 057 商品报价，未买卖'),
    'store': ('#economy-storage', '#bank-in', 'A 057 空仓，未存取'),
    'trade': ('#trade-panel', '#trade-close', 'A 未交易，同屏 B'),
    'chat': ('#chat-panel', '#social-channel', 'A 非管理员，未发言'),
    'friends': ('#chat-panel', '#social-friends', 'A 空好友表'),
    'found': ('#guild-panel', '#guild-create', 'A 未建会'),
    'directory': ('#guild-panel', '[data-action=apply]', 'B 未入会'),
    'chief': ('#guild-panel', '#guild-disband', 'A 会长，两人公会'),
    'member': ('#guild-panel', '#guild-body', 'B 普通会员'),
    'lead': ('#party-panel', '#party-title', 'A 两人队长'),
    'mate': ('#party-panel', '#party-title', 'B 队员'),
    'map': ('#minimap-panel', '#minimap-panel button', 'A 同屏队员和出战宠'),
    'chiefAgain': ('#guild-panel', '#guild-disband', 'A 独立重登会长'),
    'memberAgain': ('#guild-panel', '#guild-body', 'B 独立重登普通会员'),
}
GUILD = 'found directory chief member chiefAgain memberAgain'
GROUPS = {
    'pet teamPet': 'B02 B03 B11 B87 B94 B98 B99 B100 B101 B102 B105 B106 B107 B114 B115 B116',
    'skills pet teamPet battle': 'B04 B05 B06 W18',
    'scene battle': 'B07 B08 B16 B18 B26 W28 W16 W17 W20 W13 W22 V07 V09 V10',
    'peer battle lead mate': 'B20 B22',
    'skills battle': 'B33 B37 B38 B39 B40 I19 B50 B56 B60 B61 B62 B65 B66 B67 B68 B69 B70 B71 B72 B73 B74 B75 B76',
    'battle pet': 'B42',
    'pet quest accepted': 'B79',
    'scene battle chat': 'I01 I03 I04 I05 I07 I20 I21 I22 I23',
    'chief shop': 'I06',
    'login music': 'I09 I10 V11 V12 V13',
    'trade': 'I13',
    'friends chat': 'I14 I16 I52 I53 I58',
    GUILD: 'I15 I18 I70 I78 I79 I81 I82 I86 I87 I88 I89 I90 I91 I92 I93 I94 I95 I96 I97 I98 I99 I100 I101 I102 I103 I104',
    GUILD+' shop': 'I105',
    'lead mate': 'I17 I60',
    'battle quest': 'I24 I25 I27',
    'chat': 'I26 I32 I34 I37 I38 I41 I42 I43 I44 I45 I47 I48 I49 I50',
    'peer': 'I28',
    'quest accepted shop inventory': 'I106 I107 I108 I109 I110 I111 I112 K21',
    'inventory battle pet teamPet': 'K14',
    'inventory battle': 'K07 K12 K13 K15 K17 K18 K19 K34 K39 K40',
    'shop inventory': 'K23 K24 K25',
    'store inventory': 'K26',
    'shop trade store inventory': 'K31 K32 K33 K35 K36 K37 K38',
    'login select': 'L02',
    'select create': 'L07 L09 L10',
    'quest accepted': 'V02 W33 W34 W35 W36 W38 W40 W41 W42 W43 W44 W51 W52 W53 W54 W55 W57 W58',
    'select scene': 'V03',
    'select create inventory': 'V06 V14 V15 V16',
    'scene quest': 'W01 W02 W12 W25',
    'map scene': 'W03 W04 W05 W07 W08',
}
# Deliberately broad hints. For example "会长" by itself does not imply a siege.
PATTERNS = dict(
    B20='战斗模式|和平模式|强制攻击|pk.mode', B22='对战|决斗|切磋|攻击玩家|pvp|单挑',
    B37='技能重置|重置技能|洗点|遗忘技能|reset.skill', B94='全体复活|全部复活|一键复活|群体复活|revive.all',
    B98='改名|更名|rename', B99='出售宠物|售宠|卖宠|pet.sell', B100='丢弃|放生|遗弃|discard|release',
    B101='性别|变性|gender', B102='变更类型|改变类型|能力变更|洗宠|改造|转换类型',
    B105='扩槽|开槽|扩充|增加装备槽', B106='时效|有效期|续期|到期|收益', B107='共鸣|共振|resonance',
    B114='保护|辅助合成|合成辅助|保底', B115='随身合成|随地合成|远程合成', B116='合成器|补充次数|补充能量',
    I49='保存记录|保存聊天|导出|聊天存档|export', I50='喇叭|全服|广播|喊话|公告|announcement',
    I70='发起人|集签|联署|联合创立|共同创立|签名', I86='图标预览|预览会标|徽章预览|会徽',
    I87='上传|注册图标|注册会标|会徽', I88='下载|恢复会标|恢复图标|会徽', I89='公会仓库|公会仓储|会库|guild.storage',
    I90='公会资金|公会金币|会费|回收资金|公款', I91='公会经验|贡献奖励|经验奖励',
    I92='城属|所属城|占领公会|占领城', I93='报名攻城|攻城报名|申请攻城', I94='撤销攻城|撤回攻城|取消报名',
    I95='攻守|攻方|守方|攻城名单|守城名单', I96='用兵|佣兵|登记候选', I97='申请同盟|结盟|攻城同盟',
    I98='解除同盟|解盟|退出同盟', I99='攻城|入城战|城战|siege', I100='领取灵魂|灵魂',
    I101='召唤|占城|占领', I102='回迁|城战结束|攻城结束', I103='税率|征税|税收',
    I104='城主|奖励铠甲', I105='攻城期|城战期间|攻城限制|攻城商店',
    I106='活动接待|活动奖励|活动大厅', I107='签到|打卡', I108='万圣|变身商店', I109='集字|文字兑换',
    I110='节日礼物|节日礼包', I111='纪念品|节日纪念', I112='体验道具|试用|体验品',
    K13='时限|续时|续费|续期|延长有效', K14='丢弃|抛弃|扔掉|discard', K15='头发|染发|发色',
    K17='共鸣升级|升级共鸣|共鸣阶', K18='共鸣转移|转移共鸣|共鸣效果', K19='附加属性|转移属性|属性转移',
    K21='活动箱|活动物|活动兑换|节日兑换', K26='扩容|购买仓库|扩建仓库|扩充仓库|增加仓位|扩仓',
    K31='摆摊|收摊|开摊|stall', K32='拍卖|竞拍|auction', K33='商城|mall|点券',
    K34='更换特效|替换特效|更换标志|替换标志', K35='包裹|快递|订单|寄送|邮寄|parcel',
    K36='特殊货币|代币|积分商店|点数商店', K37='逛摊|摊位|摊主|摊店', K38='三格|三栏物品',
    K39='首次共鸣|分系共鸣|赋予共鸣|添加共鸣', K40='去除共鸣|取消共鸣|移除共鸣|清除共鸣',
    L02='选服|选择服务器|服务器列表|换服|切服|server.select', L07='删除|删角|等待删除|恢复角色|delete',
    L10='合服|重名|改名|更名|rename', V14='专属装扮|专属时装|专属外观', V15='变身|变身铠甲',
    V16='染色|衣服颜色|裤子颜色|上下装', W25='跨服|跨区|返回本服|换服',
    W51='神树|神木', W52='树之诅咒|树的诅咒', W53='废墟通行|通行咨询|通行证',
    W54='约定的证据|约定证据|约定之证', W55='废墟出发|前往废墟|出发.*废墟',
)


def rows():
    def read(file):
        with (DATA/file).open(encoding='utf-8') as f:
            items = list(csv.DictReader(f, delimiter='\t'))
        assert len(items) == len({r['id'] for r in items}) == 352
        return {r['id']: r for r in items}

    matrix, review = read('matrix/items.tsv'), read('review/review.tsv')
    assert matrix.keys() == review.keys()
    mapping = {}
    for screens, keys in GROUPS.items():
        assert set(screens.split()) <= SCREENS.keys()
        for key in keys.split():
            assert key not in mapping, key
            mapping[key] = screens.split()
    assert mapping.keys() == {k for k,v in matrix.items() if v['finding'] in COUNTS}
    assert PATTERNS.keys() == {k for k,v in matrix.items() if v['policy'] in ('延期','取消')}
    assert Counter(matrix[k]['finding'] for k in mapping) == COUNTS
    sources, result = {}, []
    for key, r in review.items():
        if key not in mapping:
            continue
        m = matrix[key]
        assert all(m[col] == r[col] for col in ('name','policy','finding','case','expected')), key
        path, anchor = r['code'].split(' @ ', 1)
        if path not in sources:
            assert (ROOT/path).resolve().is_relative_to(ROOT)
            sources[path] = (ROOT/path).read_text()
        s = sources[path]
        assert s.count(anchor) == 1, key
        line = s[:s.index(anchor)].count('\n') + 1
        row = {col:r[col] for col in ('id','name','policy','finding','case','entry','code','expected',
                                       'static_scope','real_action','check','publication')}
        row.update(file=f'{path}:{line}', sha256=hashlib.sha256(s.encode()).hexdigest(),
                   screens=mapping[key], pattern=PATTERNS.get(key, re.escape(r['name'])),
                   server=m['go'], cases=m['cases'])
        result.append(row)
    return result


def observe(row, snapshots):
    """Only classify observations. Never derive scope decisions from a text search."""
    query = re.compile(row['pattern'], re.I)
    out = []
    for label in row['screens']:
        root, anchor, role = SCREENS[label]
        snap = snapshots[label]
        skill = re.search(r'按新键 (\w+)', row['expected'])
        quick = [i for i,x in enumerate(snap['controls']) if skill and x['id']=='quick-'+skill[1]]
        matches = {kind:[] for kind in ('enabled','disabled','hidden')}
        for index, item in enumerate(snap['controls']):
            if query.search(item['label']+' '+item['id']+' '+item['action']):
                matches[item['state']].append(index)
        out.append(dict(screen=label, role=role, root=root, anchor=anchor,
                        file=label+'.json', matches=matches, publishedQuick=quick,
                        copy=[i for i,t in enumerate(snap['lines']) if query.search(t)],
                        hints=[i for i in snap['hints'] if query.search(snap['lines'][i])]))
    return dict(row, observations=out, review='待人工逐项核对，未测未开放动作的后端拒绝')
