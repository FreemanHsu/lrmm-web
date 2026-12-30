"""Offline scope checks. No endpoint calls, server, or guest VM."""
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ROUTES = set('guild trade party social/view social game move login characters/templates '
             'characters/create characters/select characters/cancel logout'.split())
GUILD = set('create apply withdraw accept decline notice intro leave disband invite approve reject '
            'revoke kick promote demote transfer'.split())
CLOSED = re.compile(
    r'删(?:除)?角色|删角|角色改名|合服改名|重命名角色|选择服务器|角色更名|删除人物|'
    r'战斗模式|攻击玩家|攻击角色|玩家对战|决斗|切换阵营|\b(?:pvp|pk)\b|'
    r'公会(?:资产|仓库|仓储|资金|金库|经验奖)|公款|攻城|占城|同盟|村庄税|城主奖励|'
    r'活动领奖|活动奖励|摆摊|收摊|开摊|逛摊|拍卖|商城|寄售|包裹快递|'
    r'出售宠物|丢弃宠物|宠物(?:出售|丢弃|转换|扩槽|寄售)|性别转换|扩充槽位|装备槽扩|'
    r'宠物饰品|宠物共鸣|装备时效|共鸣|合成保护|保护材料|'
    r'取消任务|放弃任务|任务取消|废墟出发|神树后续|树之诅咒|'
    r'(?:character|hero)-(?:delete|rename)|quest-(?:cancel|abandon)|pet-(?:sell|drop|discard|expand|gender)|'
    r'guild-(?:bank|fund|siege|vault)|auction|marketplace', re.I)


def controls(rows):
    assert rows
    for row in rows:
        assert not CLOSED.search(row), row


def section(source, begin, end):
    assert begin in source and end in source.split(begin, 1)[1]
    return source.split(begin, 1)[1].split(end, 1)[0]


def contracts(root=ROOT, *, head=False):
    files = {}
    def source(name):
        content = (root/name).read_bytes()
        files[name] = hashlib.sha256(content).hexdigest()
        return content.decode()
    api = source('server/internal/httpapi/api.go')
    routes = section(api, 'var fields =', 'var retired =')
    expected = ROUTES | {'npc'} if head else ROUTES
    assert set(re.findall(r'"/api/([^"]+)"\s*:', routes)) == expected
    if head:
        npc = re.search(r'"/api/npc":\s*\{([^}]+)\}', routes)
        assert npc and re.findall(r'"([^"]+)"', npc[1]) == [
            'epoch', 'entry_generation', 'action', 'target', 'branch', 'contact_revision']
        assert routes.count('"contact_revision"') == 2
        assert '"contact_revision"' in section(routes, '"/api/game":', '}')
        actions = source('server/internal/session/actions.go')
        dispatch = section(actions, 'if path == "/api/npc" {', 'if path == "/api/game" {')
        assert dispatch.index('result := l.npc(r)') < dispatch.index('l.contactSeq != seq')
        assert dispatch.index('l.contactSeq != seq') < dispatch.index('l.project("world", "")') < dispatch.index('return result')
        dialog = source('server/internal/session/npc.go')
        assert 'case "open":' in dialog and 'case "choose", "close":' in dialog
        assert 'n.Target != target || n.Branch != branch' in dialog
        assert 'n.Revision != revision' in dialog and 'case !n.Near:' in dialog
        projection = source('server/internal/session/projection.go')
        drop = section(projection, 'func (l *lease) drop(', 'func (l *lease) disconnect(')
        assert 'l.clearContact()' in section(drop, 'if len(l.streams) == 0 {', '}')
        clear = section(dialog, 'func (l *lease) clearContact()', 'func (l *lease) refreshContact()')
        assert 'l.replaceContact(nil)' in clear
        replace = section(dialog, 'func (l *lease) replaceContact(', 'func (l *lease) clearContact()')
        assert all(k in replace for k in ('l.townPasses = nil', 'l.service.contactSeq.Add(1)',
                                         'l.contact = next', 'l.dirty = true'))
    retired = section(api, 'var retired =', 'func decode(')
    for key in ('npc300-guidance', 'tree-handoff'):
        assert '"/api/quests/'+key+'": true' in retired
    assert 'reject(w, 501, "UNAVAILABLE")' in api and 'if retired[path]' in api
    guild = source('server/internal/store/guild.go')
    validator = section(guild, 'switch c.Action {', 'if c.Target != "" {\n\t\t_, err := guildID')
    cases = re.findall(r'case ([^:]+):', validator)
    assert set(re.findall(r'"([a-z]+)"', ' '.join(cases))) == GUILD
    assert 'default:\n\t\treturn rejection("INVALID_REQUEST")' in validator
    social = source('server/internal/store/social.go')
    assert re.search(r'case "announcement":\s*return rejection\("SOCIAL_DENIED"\)', social)
    game = source('server/internal/session/game.go')
    if head:
        submit = section(game, 'func (l *lease) game(', 'func (s *Service) commit(')
        assert submit.index('s.db.Lookup(') < submit.index('l.checkService(r)') < submit.index('s.commit(')
    assert 'case "quest_start", "quest_finish":' in game
    attack = 'case "attack", "hero_attack":' if head else 'case "attack":'
    assert re.search(re.escape(attack) + r'\s*solo = ""\s*if !s.arena.CanAttack\(ch.Hero, r.Target\) {\s*return failure\(409, "INVALID_TARGET"\)', game)
    if head:
        assert 'solo = combat.HeroOnly' in section(game, attack, 'case "stop":')
        pet = section(game, 'case "pet_attack":', 'case "pet_follow":')
        assert '!s.arena.InView(ch.Hero, r.Other) || !s.arena.CanStrike(pet, r.Other, l.attackReach(r.Target))' in pet
    combat = source('server/internal/combat/arena.go')
    target = section(combat, 'func (a *Arena) target(', 'func (o *Outcome) say(')
    roster = ('group := a.zone(c.Map)', 'for i := range group', 'm := &group[i]') if head else ('for i := range a.mobs',)
    assert all(k in target for k in ('return a.inRange(c, id, Reach)', *roster,
         'm.ID == id && m.HP > 0 && c.Map == m.zone', 'a.line(m.zone, c.Cell, m.Cell)', 'return a.target(c, id) != nil'))
    if head:
        assert 'return a.inRange(c, id, reach) != nil' in combat
        assert '!s.arena.CanStrike(origin, r.Target, l.attackReach(r.Members[0]))' in game
    quest = source('server/internal/quests/quests.go')
    assert re.search(r'action != "quest_start" && action != "quest_finish"\) {\s*return "INVALID_TARGET"', quest)
    pets = source('server/internal/pets/pets.go')
    equip = section(pets, 'case "pet_equip":', 'func move(')
    assert all(k in equip for k in ('return "PET_EQUIPPED"', 'TakeOne(a, 1330)', 'case "pet_unequip":',
           'return "INVALID_ACTION"', 'p.Gear = gear'))
    assert equip.index('ReturnSingle(a, p.Gear)') < equip.index('return "FULL"') < equip.index('p.Gear = store.Item{}')
    assert 'if p.Gear.Kind == 1330 {' in pets and 'return 3' in section(pets, 'func GearBonus(', 'return 0')
    inventory = source('server/internal/economy/inventory.go')
    assert re.search(r'case "buy", "sell", "deposit", "withdraw", "bank_in", "bank_out":\s*return trade\(a, ch, cmd\)\s*default:\s*return "INVALID_ACTION"', inventory)
    travel = source('server/internal/session/adventure.go')
    assert 'if zone == "057" {\n\t\treturn 40' in travel
    charge = section(travel, 'func travel(', 'func needsMaterial(')
    assert charge.index('return "PRICE_CHANGED"') < charge.index('!cash(&ch.Hero, -cost)') < charge.index('ch.Hero = at(ch.Hero, dst)')
    return files
