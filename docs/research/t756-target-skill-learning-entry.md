# T756 · 火球/昏迷的正常学习入口

2026-12-09，受托基线8710330；root同期T755正常页改动与本研究无依赖。**原NPC267确有4/8正常前向菜单，两者共用现有LearnSkill；会话/协议无需另造一套。原前置组和学习SP尚未可靠解码，当前部署四列也未由本任务核查，因此本报告不授权直接开放新profile。** 可先实施有界目录与入口，可信provider保持关闭，待下述具体字段阻点解除。没有实服、SQL、网络、Chrome或账号操作。

## 原路径和费用

|skill|原名称/分类|付费确认前完整路径|原Lua标价|原rquireUpdateType / learningSP|
|---|---|---|---:|---|
|4|昏迷术 / 魔法74|1 → 53 → 74 → 85 → 121|30000 GP|未知 / 未知|
|8|火球术 / 攻击73|1 → 53 → 73 → 89 → 121|6000 GP|未知 / 未知|

之后均为201“是”，202为“否”。这里只认完整前向菜单实际请求/回复，不按名称、A7文字或返回上级重建路径。NPC身份沿T418/T700：resource267/type51/map57/(89,118)；实际请求仍取本epoch可见kind5实例id、真实运动证明和16格门禁，不能把resource267写作A6实例索引。

原`quest33_练习技能.lua` child0 offset182/375指令，顶层绑定NPC_QUEST_267。PC20–25创建85→skill4/name昏迷术/price30000，PC44–49创建89→skill8/name火球术/price6000；PC183–199是req73攻击菜单，PC189选择89；PC201–225是req74魔法菜单，PC207选择85。既有PC253–254保存实际选择为nowskill；PC287–307从该表项显示价钱并提供201/202；PC312–317调用`LearnSkill(cnum,skillinfo[nowskill].id)`，两者无独立附加条件函数。

原脚本返回页按选择范围分类的旧不一致同样影响4/8：85按范围返回73，但初选在74；89按范围返回74，但初选在73。保留T700/T703前向链失效重开策略，不修改原脚本，不声称原版不允许回退。

费用证据需区分展示与数据库：T749已归档原完整44B property，4 offset132、8 offset308。两块在相对38:42处分别有LE整数30000、6000，与Lua价钱相同；**这里只记录字节对应，不把它升级为完成了压缩记录的命名字段解码。** root最终的费用来源仍须可信命名字段配置，不能从A7展示解析。

## 原字段的有限阻点

T700同族1/2/3/7模板头为`030027019202`；4为`030026029602`、8为`030026028e02`，相同字节偏移不能直接套用。T045的`static_files`只是原表提取，T692/T700核的是固定模板和已核字段锚点，没有可复用的通用MyISAM零压缩解码器。已检查这些现成工具，不扩展全表研究。

因此本任务明确不把压缩标志或末尾`0000`猜成`rquireUpdateType=0/learningSP=0`，也不以4/8的施放配置已核替代学习四列。**最小剩余原证问题只有这两条44B记录的rquireUpdateType、learningSP，以及learningGold命名字段的可靠映射。** 可复用已有可信布局解释或原静态表的只读命名字段提取解决；无需再研究LearnSkill、31技能或全部施放等级。当前SQL即使返回0/0，也只证明当前部署，不能补写为原静态字段已确认。

LearnSkill原机制沿T418/T700既有两窗口：loader列10/11/12写property+2d/+30/+34；LearnSkill仅当rquireUpdateType非0时检查已有技能的upgradeType和满级，再核GP/SP。成功新项为level0、allocated_sp=learningSP，依次产生46、BE、49，之后Lua结果A7；学习不扣MP。`SkillLearningIntent`明确只接受前置组0，支持可信非负learningSP；若查到非零组，不能删该守卫来开放，应把该项列为另一个机制欠项。原函数无英雄等级/职业/任务/物品门槛的结论复用T418，不新增MP或level学习门槛。

## 最小实施文件和保持项

|文件|有限改动|
|---|---|
|gateway/skill_learning_family.py|新增4/8原菜单候选及各自明确费用/前置证据；未解字段不得用dataclass默认0冒充已证。保持严格四列、唯一行、类型与漂移拒绝。|
|gateway/skill_learning_profiles.py|现固定1/2/3/7的可信paths/profile扩展为已核许可集合；为本批新配置单独绑定报告哈希，不能只扩大original_profile导致未经配置自动获准。|
|gateway/npc_policy.py|普通只读选项仅新增73、85、89；74/121已有。201仍专用学习意图，禁止放进普通choices。basis更新原证来源。|
|web/skill-learning-ui.js|learningNames/supported增加4/8；保留本次skill匹配、已学本次目标排除、level0回执验证和取消零POST。|
|既有学习专项|两新完整路径及共享前缀分叉、错误分类/回退失效、配置未核关闭、错skill49冲突、已学1/2仍可预览4/8、当前provider许可与UI回执匹配。|

`gateway/skill_learning_session.py`已经按可信paths追踪连续pending→received，唯一完整路径绑定skill，再调用通用Intent；HTTP shape、A6/201、共享资产锁、写guard、全资产前像、RXfloor、46/BE/49及对应A7齐证、断线恢复不重发全部复用。无需新API、单技能session或driver链。`gateway/skill_allocation_profiles.py`已有4/8全部阈值，I面板分配也不需要新机制。

原后端并未把1/2/3/7硬编码在通用学习会话，硬编码位于候选目录、可信paths和UI名录；默认PATH只用于无覆盖provider的旧兼容。root生产provider已覆盖，不能因为新增路径另改默认fallback放宽权限。

## root一次当前核对与可玩验收前置

以下只是待root执行的最小读取建议，本任务未执行；保留NULL哨兵、有界三行、精确两键且各一次，拒绝重复/缺失/额外/类型漂移：

```sql
SELECT COALESCE(skillIndex,-1),COALESCE(rquireUpdateType,-1),
       COALESCE(learningGold,-1),COALESCE(learningSP,-1)
FROM S_Data.s_SkillProperty
WHERE skillIndex IN (4,8)
ORDER BY skillIndex LIMIT 3;
```

无须重查T752已经核过的11行施放配置，也不查账号/存档。当前结果与原字段确认分别记录；若非零group或费用/学习SP与确认后的原值不合，关闭对应项，不能把当前值反写成原版规则。当前表一致亦不等于进程内存或学习成功。

验收按两个玩家流程分开推进：

1. **先交付合法学习0级**：fresh角色完整4A/46/GP/非目标资产、目标确实未学、当前NPC和前向五菜单、费用预览/取消零请求；确认仅一次201，实际46/BE/49+对应A7齐全，检查精确新skill/level0/allocated_sp、GP/SP与全非目标资产；完成后沿共享工具恢复，核保存并确认零业务重放。原T704强击学习/分配/恢复证据和共享工具复用，勿原样重跑已学skill2的旧driver。
2. **低级施放另核自然成长条件**：T749/T412已有4阈值30/55/75/90/100/105，8阈值5/13/25/42/65，均累计allocated_sp；若学习SP经核为0，0→1分别需30和5可用SP。4lv1需40MP，8lv1需15MP。分配需原47/46，施放只使用服务器当前真实已学等级；98不含level，不得用已学最高级角色伪填低级expected。

slot2历史T704/334仅1lv2、2lv1、GP2810212/SP3、maxMP15；本任务未确认这些仍是当前状态。**即使采用learningSP0条件，历史SP3不足8升1，更不足4升1，maxMP15不足4lv1施放。** 能学习0级不代表已具备低级施放条件；root可以先完成学习入口，低级代表样本与自然成长排后续，不改库/降技能/GM或重复追稀有分支。第二账号缺失不阻塞该自有角色学习机制。

最低新增验证覆盖应落两种菜单分支和当前费用归属；无需每个等级重复全部学习经济验收。拒绝、partial-cut、更多随机结果和低级原表现保持欠项；缺少这些不得标完整验收，但不阻塞正常入口的有限交付。

## 可复现小提取与结果

仅新增两份文档，无独有var。以下脚本在仓库根以`python3 -B`执行，只读原Lua、已有归档和原静态表；不执行Lua、不写文件。原临时Lua若迁移须指定相同SHA的来源，不用同名未知脚本代替。完整原件SHA和原字节在既有归档，新增窄窗输出用于复核。

```python
import hashlib, json, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, 'tools')
from research_npc_dialog import Lua51Reader
from research_skill_basics import static_files
sha = lambda b: hashlib.sha256(b).hexdigest()
a = json.loads(Path('docs/evidence/t700-skill-learning-family.json').read_text())
b = json.loads(Path('docs/evidence/t749-original-source/source.json').read_text())
raw = Path('docs/evidence/t756-learning-source/quest33.luac').read_bytes()
assert sha(raw) == a['script']['sha256']
r = Lua51Reader(raw); top = r.prototype(); f = top['children'][0]
assert r.pos == len(raw) and top['constants'] == a['script']['top_constants']
assert top['code'] == a['script']['top_code'] and f['offset'] == 182
assert sha(struct.pack('<375I', *f['code'])) == a['script']['code_sha256']
k = f['constants']
def ins(pc):
    w = f['code'][pc-1]
    return w & 63, (w >> 6) & 255, w >> 23, (w >> 14) & 511
def setk(pc, key, value):
    op, reg, x, y = ins(pc)
    assert (op, reg) == (9, 3) and k[x-256] == key and k[y-256] == value
for start, skill, name, gold, choice in ((20,4,'昏迷术',30000,85),(44,8,'火球术',6000,89)):
    setk(start+1, 'name', name); setk(start+2, 'id', skill); setk(start+3, 'price', gold)
    op, reg, x, y = ins(start+5)
    assert (op, reg, y) == (9, 2, 3) and k[x-256] == choice
for pc, value in ((189,89),(207,85),(264,121),(301,201)):
    assert ins(pc)[0] == 1 and k[f['code'][pc-1] >> 14] == value
assert ins(184)[0] == 23 and k[ins(184)[3]-256] == 73
assert ins(202)[0] == 23 and k[ins(202)[3]-256] == 74
tables = static_files(Path(b['static_source']))
assert {n:sha(v) for n,v in tables.items()} == b['table_sha256']
for p in b['properties']:
    q = bytes.fromhex(p['hex'])
    assert tables[p['source']][p['offset']:p['offset']+len(q)] == q
    assert sha(q) == p['sha256']
    assert int.from_bytes(q[38:42], 'little') == {4:30000,8:6000}[p['skill']]
windows = []
for first,last in ((20,25),(44,49),(183,210)):
    q = struct.pack('<'+'I'*(last-first+1), *f['code'][first-1:last])
    windows.append(dict(first=first,last=last,hex=q.hex(),sha256=sha(q)))
print(json.dumps(dict(paths={'4':[1,53,74,85,121],'8':[1,53,73,89,121]},
    lua_gold={'4':30000,'8':6000}, original_group_sp_verified=False,
    current_configuration_verified=False, windows=windows), ensure_ascii=False))
```

原件定位与复用证据：

- Lua路径`/private/tmp/lrmm-pets.a88Xku/script/quest33_练习技能.lua`，SHA256 `69be2f9a03f083cd2ca2749b8e0cc9f90b3fe6239ef26175eb408582509870b1`；child0机器字SHA256 `4d09e0339a3877742359dca770b60dc5b5f7b4138e5d87886fab30688509ac44`。
- `docs/evidence/t700-skill-learning-family.json`保存完整常量、旧共同Lua窗口、LearnSkill `080b91a0–080b93c0`与loader `08083f27–08083f7f`、FRM13列名/类型、原NPC身份。`docs/tasks/T418-first-skill.md`保存函数语义及失败码限制；不重新反汇编。
- `docs/evidence/t749-original-source/source.json` SHA256 `50a4ce9c185731af066cb05b479c783b60adc7d7fdf5a9ec4e549c9e850ad5e8`：4原property SHA256 `ff6d23486d216c2f1581444ae492712065496c6dc53735a5a8666247da308435`，8为`5c2da6d07f8edfb64342644d993031d6b48e677dd0062a9870213c7a72e17b69`；容器`/Users/jun/Documents/lrmm/server-test/run/root-read.raw`，表`s_SkillProperty.MYD` SHA256 `412ff925becf4b2eaf231577a8010a6d890b8f8efa10dc5dfc21d304918afea9`。
- `docs/tasks/T703-learning-family-integration.md`和`docs/evidence/t703-learning-config-01.json`仅为旧四技能可信配置/会话集成；`docs/tasks/T704-learning-playable-live.md`及`t704-learning-playable-actual02`是skill2实际完整流程与恢复。它们不证明4/8已学成功。
- `docs/research/t749-target-skill-level-family.md`、`docs/evidence/t752-target-skill-family-config-01.json`和现`skill_allocation_profiles.py`复用等级、SP/MP与施放能力证据；均不能代替本批学习配置。

本报告内嵌脚本已实际运行通过：原Lua完整SHA/child0机器字、原四静态表SHA、两property完整字节和两分支选择断言相符。输出`original_group_sp_verified=false/current_configuration_verified=false`。新增窄窗完整原字节如下，避免临时Lua消失后丢失本次提取：

```json
[
  {"first":20,"last":25,"hex":"ca000100c900c580c940c581c980c582c9c0c58389c08089","sha256":"b0d4b239c6a798150e78e23fe93710bd4aad4bf79cd8987e94d53ba5b9ea2ba9"},
  {"first":44,"last":49,"hex":"ca000100c9c0c980c900ca81c900c882c940ca8389c00093","sha256":"b362692bc17f824d7f72a6af7c3cab96418d0c2dffa9dcf2fcab40e2c08bab32"},
  {"first":183,"last":210,"hex":"c50012001780d60116800380c1c00700014112004141180081810900c1411900010206004182190081820a00c1c2190001c30b0041031a0081431300c1831500de00000716402b80c50012001700d70116800580c1401a00014112004141180081c10400c1811a000142020041c21a00","sha256":"b6c50373da073f64ca2ce7a682f576db4dde6cf39956a1981a9878b8fe364db8"}
]
```

没有新增生产代码/测试，不跑无关全回归，不改root未提交正常页。一次读取T704猜测文件名未命中，随后按rg得到真实文件名并读到原证；没有据此派生产品缺陷。

root接续归档：精选原编译Lua已保存docs/evidence/t756-learning-source/quest33.luac（完整SHA与上述原件一致），避免依赖历史/tmp。可复现工具tools/research_target_learning_entry.py，输出原菜单与字段未确认边界；历史来源路径保留，不修改T700原报告。当前服务器配置是1707原函数实际读入的规则来源，后续可以用原通用LearnSkill代码/原菜单加部署命名字段建立适用条件；不得把该部署字段冒称已解出原MYD字段。
