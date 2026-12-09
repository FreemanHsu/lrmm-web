# T935 · 虚弱术9的实际高级学习入口

基线 `b9e66831`，2026-12-09；隔离树 `codex/t935-owner-weaken-learning`。原证确认：**9不在NPC267初级石碑菜单，而在NPC256“选择之镜”的高级菜单。实际链为1→3→22，付费确认202、取消203；原学习四列为9/group2/70000GP/SP0。** root接报后将任务有限调整为独立高级候选与前置模型；不伪造267五段路径，不扩其它高级技能。

本交付仅候选、离线源证与测试。没有SQL/API/游戏/账号/Chrome/网关/共享缓存/公共Session/UI/provider修改。root通知当前部署9学习四列与四种前置已核同，报告将归档T937；本子任务没有执行或独立认证该查询，fixture仍明确 `current_configuration_verified=false/live_verified=false`。

## 原菜单、NPC与前置

原归档 `docs/evidence/t756-learning-source/quest33.luac` 完整SHA `69be2f9a03f083cd2ca2749b8e0cc9f90b3fe6239ef26175eb408582509870b1`。top PC5 CLOSURE child1、PC7 SETGLOBAL NPC_QUEST_256；child1 offset5809/248指令。完整字节码已在Git，不复制整反汇编或创建另一认证工具。

|节点|原指令/结果|
|---|---|
|打开1|PC52–62，提供3“学习高级技能”|
|选择3|PC78–100，提供22“学习虚弱术”|
|选择22|PC122–146，PC129将选择保存upvalue；表22在PC2–8固定id9/name虚弱术/price70000/need四种前置；显示202是、203否、3返回|
|确认202|PC148–156，唯一 `LearnSkill(cnum,skillinfo[selected].id)`，相同原学习函数；没有额外等级/职业/物品条件|
|取消203|PC236–242仅返回文字，无LearnSkill；返回3不是付费，不得恢复旧完整链|

NPC原表 `s_npc.MYD` SHA `8920ce8cba7fc502ef6c9ee002de486d31c7ab656d84123e5bdb19e276fd1aed`，十字段payload offset7282给出resource256/type51/map57/(85,118)。原表名称编码异常原样保留，显示名来自客户端 `data/script/N0256.sct`：`256 选择之镜 57 5 0 51 0`，加密原文件SHA `4c3f6020b38e7135c0922a571219aac397c669afe86d9d7c52c3ae2a5445d31c`。这是离线静态位置，不是当前可见实体/菜单权限；A6仍用当前kind5实例id，不能发送资源256作为实例。

125个原脚本的既有manifest SHA `7db0a0d984eb415f387e4cdb2b0b95b288e8a10995fd5e11426d38578e8c8cb9` 已复核；仅按LearnSkill/UpdateSkill字面符号索引命中quest33，再有限解其两个子函数。该索引不是任意动态重绑定、运行目录或其它版本入口的穷尽证明。267的15项精确为1..8、23..29；choice90是23施毒术，不能按显示位置推为9。256实际入口已找到，无需扩全系统研究。

原9 Property offset352/44B，完整十六进制：

```text
0300280006020909e8999ae5bcb1e69caf087430303030303031087430303031313131060a05030270110100
```

复用T894 `property_row` 按原13列和零值mask解码，输出 `skillIndex9/rquireUpdateType2/learningGold70000/learningSP0`，自身`upgradeType3/maxLevel5`。本次不存在T756早期“学习字段尚未解”的限制；不能把自身upgradeType3错当学习前置2。五行原块、完整解码、表SHA、解码器SHA和NPC原payload均在 `tests/fixtures/advanced_skill_learning_family.json`，与原只读磁盘镜像逐字复核。

前置候选如下；学习只需任意一项达到配置的**精确最高级**，不要求四项全满，也不消费旧技能：

|skill|原名|upgradeType|maxLevel|Property offset|
|---|---|---:|---:|---:|
|1|回避术|2|7|0|
|2|强击术|2|7|44|
|5|抢夺术|2|7|176|
|7|遮蔽术|2|5|264|

T418/T700已归档的 `LearnSkill@080b91a0–080b93c0` 和loader `08083f27–08083f7f` 与固定原ELF再次逐字核同；无需新反汇编。前置循环 `080b9368–080b93b8` 遍历活动已学槽，比较配置upgradeType和已学level==maxLevel；任何匹配满级直接进入GP/SP检查，遇未满继续查其它槽。不存在匹配组返回3、只有未满返回4；学习后仍新9/level0/allocated_sp0、实际46/BE/49及对应A7，学习不扣MP。**现学会0级不等于可施放**，分配/施放由其它任务处理。

T933既有完整历史535/539/539列表均包含1lv7/SP60、2lv7/SP60、5lv7/SP75、7lv5/SP50且没有9；候选返回四个匹配ID。这只证明历史符合原前件，不是当前连接、现配置或已学权限。

## 候选接口与主线最小接续

新增 `gateway/advanced_skill_learning_family.py`，不改原family。所有返回字典是副本、profile冻结，只有9候选：

- `original_profile(9)` → `AdvancedLearningProfile`；`.configuration()` 为四列；`.session_parameters()` 保留group2，绝不能置零冒充普通学习。
- `service(9)` → `{resource:256,map:'057',path:(1,3,22),confirm_choice:202,cancel_choice:203}`；未知或宽松类型返回None。这里的服务仅候选，不是trusted provider。
- `matching_paths(prefix)` / `profile_for_path(path)`只认完整连续三步，付费202、取消203、跳页/返回/267路径一律不是前向路径。不存会话、不补历史。
- `classify_configuration(row,row_count=...)` 只收唯一严格int四列及精确值；`classify_prerequisites(rows,row_count=...)` 只收四个唯一严格int `(skillIndex,upgradeType,maxLevel)` 精确行，任意顺序，缺失/重复/额外/漂移关闭。来源由可信调用者独立证明。
- `prerequisite_ready(skills, *, complete)` → bool，complete必须显式True；`profile.matching_prerequisites(skills,snapshot_complete=...)` 返回匹配ID tuple。全列表每行严格skill/level/allocated_sp、唯一ID/范围；任何非法/不完整或已学9均关闭。输入必须是当前完整4A，不能用静态目录或历史JSON替代。

root已决定沿现SkillLearningSession有限绑定 `(resource,path,paid_choice)`，共用原收据/锁/恢复，不复制第二Session。原接口的267/五步/末尾121/201、UI supported名单、普通NPC policy、纯Intent group0守卫不能只改某一处就称接通；root统一处理可信服务绑定、四行前件核验、菜单代际、全资产前像、共享锁、写前二次核对、202唯一经济出口、取消零写与所有原46/BE/49+A7证据。普通NPC选择不能放开256的202。旧267仍201确认、202取消；两服务choice202语义相反，必须按当前服务归属。

原Lua拒绝文案不能当权威收据。256返回1/2/3/4分别有已学/不符合/缺组/未满文案；SP不足6没有专门分支。GP不足5分支PC217–219读取 `skillinfo[req].price`，当前req为202而表键22..28，存在原nil索引风险；这是静态疑点，未运行Lua、不声称实服已触发。不能修改原脚本或承诺正常A7拒绝，必须保留未确认/恢复且不重发。正常预览只允许余额充足，真实拒绝另排，不阻塞新增流程。

## 部署读取与离线复核

root唯一部署查询，本任务未执行。9唯一四列期望 `[9,2,70000,0]`，最多两行判重复；四个前置行期望 `[1,2,7],[2,2,7],[5,2,7],[7,2,5]`，最多五行并检查唯一键。NULL用−1，不按展示文本推费用：

```sql
SELECT COALESCE(skillIndex,-1),COALESCE(rquireUpdateType,-1),COALESCE(learningGold,-1),COALESCE(learningSP,-1)
FROM S_Data.s_SkillProperty WHERE skillIndex=9 LIMIT 2;
SELECT COALESCE(skillIndex,-1),COALESCE(upgradeType,-1),COALESCE(maxLevel,-1)
FROM S_Data.s_SkillProperty WHERE skillIndex IN (1,2,5,7) ORDER BY skillIndex LIMIT 5;
```

只读源复验实际执行：原script目录manifest、quest33与归档全文相同；`research_skill_basics.static_files(root-read.raw)` 的Property FRM/MYD SHA与T700完全相同；五44B原块逐字匹配并复用 `research_owner_poison.decoder()`；原ZoneServer SHA与T700相同且两已有机器码窗口逐字匹配；NPC256十字段payload与原表一致。所有新增原证都在上述小fixture（无认证信息）；机器码与完整Lua复用已有Git档案，无独有var或/tmp产物依赖。

可用现有工具和fixture重新做相同有限核对：

```python
import hashlib, json, sys
from pathlib import Path
sys.path[:0] = ['tools', 'gateway']
from research_skill_basics import static_files
from research_owner_poison import decoder
from research_inventory import virtual_read
from research_hp_item import RawExt
from research_basic_shop import static_member
sha = lambda b: hashlib.sha256(b).hexdigest()
a = json.loads(Path('tests/fixtures/advanced_skill_learning_family.json').read_text())
image = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
tables = static_files(image)
for name, h in a['table_sha256'].items(): assert sha(tables[name]) == h
for row in a['properties']:
    raw = tables['s_SkillProperty.MYD'][row['offset']:row['offset']+44]
    assert raw.hex() == row['hex'] and decoder()(raw) == row['decoded']
server = Path('/Users/jun/Repos/lrmm-web/var/research-sources/ZoneServer').read_bytes()
assert sha(server) == a['server_sha256']
old = json.loads(Path('docs/evidence/t700-skill-learning-family.json').read_text())
for w in old['code']:
    assert virtual_read(server, int(w['va'],16), len(bytes.fromhex(w['hex']))).hex() == w['hex']
fs = RawExt(image)
try: npc = static_member(fs, 's_npc.MYD')
finally: fs.f.close()
r = a['npc']; raw = bytes.fromhex(r['hex'])
assert sha(npc) == r['table_sha256'] and npc[r['offset']:r['offset']+len(raw)] == raw
```

验证：新增5项unit全部通过（原Lua/字段绑定、任一满级条件与完整快照、服务分离、严格四列与前置四行漂移/类型/唯一性）；既有 `test_skill_learning*.py` 105项全部通过，包含family/纯意图/provider/真实会话适配的合成回归。`git diff --check`通过。均离线，未做实际学习、资产恢复/保存、原Windows或拒绝验证；这些由root当前流程承担。无需全项目回归或重复其它技能真实消耗。
