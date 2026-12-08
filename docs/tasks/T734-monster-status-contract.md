# T734 · 怪物昏迷术4/lv6的有限实施契约

2026-12-08，受托基线e0559d0。只读CURRENT/CONTRACTS、FEATURES C04/C06、T440/T441/T709/T722、T692及固定原件；仅写本任务文件，没有网络、API、SQL、浏览器、原程序运行、服务进程、产品/公共文档/cache修改或提交。原client/server/两份反汇编整文件SHA已匹配既有pins。下文新增原字节全部内嵌，临时原件路径消失不影响本报告复核。

**可以立即实现固定角色4/lv6→当前kind4怪物的单次昏迷流程。成功条件为相邻权威90MP扣费＋匹配99(1)，状态开始来自该99，远端来自9A；不等待45开始、不要求怪物HP BD，也不把99尾当伤害。自然结束来自45 kind4/action1。怪物没有已证全量效果恢复包，重登/重新入场只能重置效果观察为未知，不得以66或怪物空尾冒充“无状态”。** 当前配置仍须root固定核对；此报告不是实服验收。

## 编号与前件纠错

委托中的“skill9群体昏迷lv1”是显示次序误当ID。固定实际证据 `docs/evidence/t728-fireball-actual05/report.json` 的 `steps[2].state.world.skills`（后续steps[3..6]同样）为 **4/lv6/allocated_sp105、11/lv1/allocated_sp20，没有9**。原skillinfo第4/9/11行分别为昏迷术、虚弱术、群体昏迷术；SQL能力目录含9不等于角色已学9。root已收到并确认纠正，不推进9。本报告对11只划清机制差异，不展开群体实现。已有快照仅证明该次历史状态，新施放仍需fresh4A、MP/位置/目标和同连接检查。

## 请求、配置和前置

复用T722怪物身份及T709距离射线原证。内部唯一允许11B：`98 03 04 04 monster_id:u16LE 00 00 00 00 00`，monster_id≤1023。尾5B零是已证kind4 handler忽略身份后的规范化编码，不声称EXE必发零；不填本人的私有身份。HTTP仅传epoch/request_id/expected(skill4,level6,mp)/受控目标key-resource-entry_generation，目标协议字段和原包不可由HTTP提供。

当前地图实体、generation、可信静止位置、本人存活/已学精确等级/MP足够与共享锁沿火球流程；旧epoch和同id换代不得接受。原服务端按角色当前地图取活怪物，目标过期/死亡可静默无99；关系6匹配两mask，同图、射线和切比雪夫距离≤8仍由服务器最终判定。预检查与射线窗口已在T709/T722，不重复归档。

|字段|4/lv6静态候选|依据与限制|
|---|---|---|
|consumedMp / requireSP|90 / 105|MYD offset384完整16B；每次只扣MP，105非施法扣SP|
|maxTargetDistance / targetRange|8 / 0|单目标，含距离8|
|continuityTime / coolTime|5500 / 6500ms|共享角色CD，持续时间不能用于本地清状态|
|targetRangeClass / positiveEffect|0 / 0|单目标负向；须固定当前查询复核|
|effectIndex / effectingStat|4 / 0|持续昏迷，不是HP伤害|
|targetClass / pkTargetClass|t0000001 / t0001111|不据PK宽mask开放玩家目标|
|maxLevel|6|首批只开放实际已学lv6|

Property完整44B在offset132；它与已归档1/8属性块有零压缩字段差异，不能照固定字节下标套全部表。上述为原块/已有loader列序的固定候选，并非新通用MYD解码器或当前运行值。必须由命名字段查询最终核对，漂移关闭能力。

## 原服务器效果链及确认

- 成功公式slot4在0804d3e5绑定GetSuccessRateByStun@0804de60（基础100）。共同CallSkill仍读修正、取随机数；不能称所有状态必成功。初始化未覆写skill4的即时伤害/恢复默认-1函数，经共同公式变为零；因此没有怪物HP扣除或HP BD确认依赖。保留通用99尾不公开契约，不造“0点伤害”反馈。
- 通过前置后先写共享CD，再公式与BreakSkillBlock；效果4通过0807cc5b→0807cd02/0807cdc0进入ApplySkillEffectiveTime。kind4分支0807ae27将目标定位到当前地图monster的16B效果槽。记录active、expiry、skill、level、effect；原expiry大于新tick+duration时返回0且不覆盖。99仍可能result1且扣MP，所以成功只证明服务器处理和原客户端的活动状态指示，**不证明本次一定刷新了完整5500ms**。
- 正常顺序：写效果内存→主人MP BD03/index11→本人99→排除施放者的9A。0807c88a后只有目标kind3才调用SendStartEffectSkillPacket；kind4不发45开始。不要把自用MP/99/45三证移植到怪物。
- 本人99仍严格8B、packed=`3<<13|4<<10|monster_id`、skill u16=4、result1；没有level/请求ID。需唯一pending＋RX发送屏障＋同client/world/zone/epoch＋目标generation。相邻MP工具复用T456，首个权威下降90才锁定，增长不当扣费。确认状态和实时状态归约分开：先来的99可以立即投影原状态，缺MP时收据仍未确认。
- 原client 0041af1a只在result1继续，0041af89写`target[0x5e+skill]=1`；怪物状态指示按**skill编号**保存。本人99和远端9A沿同角色表现入口；远端9A只更新其目标状态，不确认本pending，不等待own9A。9A的source/target是13位实体布局，不套99格式。
- XMOB::Com@080c7140检查IsEffect(4)，生效时绕过080c7440的随机移动/攻击分支，已有运动可广播78停止在当前格；不是死亡status1，也不是客户端凭本地计时冻结怪物。网页照原78/普通攻击事件更新，不能生成停止包、伪造6E或屏蔽后续服务器位置。

|结果|固定4路径处理|
|---|---|
|1|MP相邻扣90＋匹配99确认；状态指示来自99，不等待45开始|
|2/4/6/9、3/5/7/8|T722已证前置早退分类复用；不解读99尾，不自动重试；实现尚未纳入明确分类者仍保守未确认|
|0|共同公式未生效，已进入共享CD但早于MP和效果；不叫免费无状态拒绝，不自动补发|
|14|BreakSkillBlock失败走0807cdd0，跳过效果、仍扣MP并发结果/广播；不标昏迷生效、不算普通拒绝|
|无99/缺MP/部分回复/目标换代/断线|封闭旧关联窗口，保留未确认并恢复，绝不重放98|

99尾在拒绝时无初始化保证；本契约不解释任何4的尾value。0/14的真实样本和更细中文文案列验收欠项，不为追样本循环消耗。

## 45结束与恢复：独立于本人效果槽模型

XMOB::ComSkillEffectTime@080c2da0扫描16槽；active且expiry≤tick时，附加stored skill与扫描effect下标，清内存活动记录，广播 `45 04 entity:u16LE 01 count:u8 (skill:u8,effect:u8)*count`。不排除施法者，无剩余时间。固定4结束对为(4,4)。可复用现有严格45结构parser，不能复用SelfSkillEffects reducer。

原client怪物分支0040d4f3–0040d54b读取两字节时，用**第一个skill**清`monster[0x5e+skill]`，第二个effect不决定该显示槽；它也没用action选择开始/结束。因此原实现不是“任意kind4/action0就开始”。已证server仅本路径action1结束，网页遇kind4未知action保守失效/未知，不把它类比本人45。重复结束幂等，不清别的skill。同effect4的4与11覆盖可能使原客户端显示位与服务器槽不同步，是明确欠项；本轮不把两者合并成一个已完整还原的公共效果模型。

MakeNormalMobPacket@080cea70为6A，MakeMovingMobPacket@080ce890为6C：基础结构后只追加HP、maxHP和byte+AC，没有16槽/skill-effect尾表。它们不是完整效果快照；6B新生包本轮未再展开，也没有已证全量效果来源。66尾是本人，不能恢复monster。安全恢复约定：

1. 每次真实入场/移除/换图/断线推进目标generation或epoch，清旧观察并标`complete=false`，已旧代效果不会污染同id新怪物；沿实际6A/6B/6C入口生成generation，不漏6C。
2. 同一网关/epoch浏览器刷新可从网关SSE快照恢复已观察状态，携带原sequence与generation；不能重新发98、不能重放99造成新动画。
3. 新游戏连接怪物效果未知；缺45不是已结束，6A status0或HP正常也不是无昏迷。用户可看到未知标签；显示配置持续时间可作为说明，但禁止倒计时归零清状态。
4. matching45只确认该技能结束，不把全对象标complete；目标死亡/移除只结束展示生命周期，不补施法ACK。未知包/换代/缺证先恢复，恢复后完整本人资产核对沿既有工具，不以重生怪物HP或停止移动反推旧施法成功。

无需为“缺全量效果”卡住单次正常入口：可以忠实展示服务器成功指示和其结束观察，保持未知的完整性。首批避免已观察到4或11活动的重复施放；这是保守可用范围，不承诺未知对象没有旧槽、不宣称原版禁止覆盖。

## 最小公共接口与接线面

复用 `FireballSession(PetHealSession)` 当前共享skill_intent/context/requests/锁/CD/恢复链，增加固定monster_stun分派，不创建另一套独立pending。目标/相邻MP机制可提取公共helper，成功语义仍分别定义：8伤害、4状态，不由skill名称推断。

```python
monster_stun_request(monster_id: int) -> bytes  # fixed 3/4/4, 11 bytes
# intent: 同火球目标绑定 + MP observer + matching99; public没有value/damage
MonsterStun(request_id, target_generation, barrier, *, profile, mp)
# 状态模型须标观察范围，不能取名完整monster effects snapshot
MonsterSkillObservations(epoch, key, entry_generation,
    complete=False, active_skills=(), ended_skills=())
observe_monster_skill_success(state, event99_or_9A, *, context, sequence)
observe_monster_skill_end(state, parsed45, *, context, sequence)
```

支持开始只固定4/lv6的可信本pending，或已证远端9A skill4/level6/result1；其它技能不开放，真实异常只保留raw观察不假解释。结束含skill4可结束当前代该观察，即使此前未见开始；未知skill不变为已支持技能。所有归约基于原包接收一次执行，HTTP收据只叙述，禁止重复动画/重复状态。已发后死亡不能沿宠疗“必须存活”简单取消；保留旧代只读收据上下文，不能把旧99应用到新代。

`skill_effect_session.py`当前对非本人45仅emit skill_effects_other，需在其旁路路由kind4结束到怪物模型；保留本人原行为。`entry.entity_entry`当前6A/6B/6C只读基础/HP，不伪加尾表。新增状态放在现有entity代际下，目标选择UI、I面板及F栏复用现有正常火球目标入口。预览明确90MP、共享6.5秒CD、持续配置5.5秒但到期以服务器结束为准；发送前取消零POST，发送后无取消退款。拒绝/未确认沿统一恢复。

## 原资源增量

skillinfo4/lv6映射spl135；SCT原文及SHA在归档。spl135两active槽资源170/171，声音92/93；第三数据行2/2是attach，两槽均为attach2（target）；第六数据行0/1是INA action，分别为action0与action1。其余轨迹/触发和持续显示应按原SCT解释，不机械套火球ef021/020或自用ef413。当前actor动作及方向复用T719已证共同调用，但本轮不声称Windows时序或全部blend完成。client skill4的jump-table selector1→0041aeaa已归档；该分支对result14调整脚本模式，不能把抵挡也渲染成成功昏迷；准确持续图标绘制/音效释放时点保留表现欠项，不要求先把全部技能资源做完。

纠错记录：根审指出本任务初稿将第六数据行0/1误标为attach0/1。已按 [T735固定字段表](T735-fireball-visual-contract.md)（复用T064原loader 00436e81–004374d6：第三行+0x40为attach，第六行+0x4c为INA action）对照本文件内嵌spl135原文修正。原SCT归档无需变更；本次只纠正资源字段解释，不改变上述请求、确认、45结束或恢复契约。

## 11群体与9虚弱的不同边界

11lv1静态data为110MP、maxDistance4、targetRange4、4500ms、共享6000ms；原property block offset440长52B，含rangeClass1/effect4和不同PK mask `t0000111`，不是4的单目标配置。CallSkill的rangeClass非0经区域目标收集，结果广播95而非单目标9A；95构造函数080cfe80有数量及每目标记录，不能用单个99/一只怪物推全组成功。首次确认谓词、逐目标结果/生命周期、范围形状/筛选以及本人收到95与99关系须有限补证后再实现。只因它也effect4并不意味着可沿4 sender或状态覆盖完整规则开放。

9为虚弱术，实际快照无该技能。它有独立即时伤害函数slot+148→0804e0e0及effect6等不同配置；本轮只校正编号，未追完整语义，不向其泛化“纯昏迷无伤害”。

## 下一次固定SQL建议（未执行）

只查唯一4lv6 data join唯一skill4 property；字段与T722已用20数字schema一致，NULL用-1、LIMIT2、两个键COUNT唯一，mask长度8及BINARY精确匹配。不要查账户/存档/学习价格，不全表扫，不把SQL表等同运行内存。

```sql
SELECT COALESCE(d.skill_index,-1),COALESCE(d.level,-1),COALESCE(d.consumedMp,-1),COALESCE(d.maxTargetDistance,-1),COALESCE(d.targetRange,-1),COALESCE(d.requireSP,-1),COALESCE(d.continuityTime,-1),COALESCE(d.coolTime,-1),COALESCE(p.skillIndex,-1),COALESCE(p.targetRangeClass,-1),COALESCE(p.positiveEffect,-1),COALESCE(p.effectIndex,-1),COALESCE(p.effectingStat,-1),COALESCE(p.maxLevel,-1),COALESCE(LENGTH(p.targetClass),-1),COALESCE(CAST(p.targetClass AS BINARY)=CAST('t0000001' AS BINARY),-1),COALESCE(LENGTH(p.pkTargetClass),-1),COALESCE(CAST(p.pkTargetClass AS BINARY)=CAST('t0001111' AS BINARY),-1),(SELECT COUNT(*) FROM S_Data.s_SkillData dc WHERE dc.skill_index=4 AND dc.level=6),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=4) FROM S_Data.s_SkillData d JOIN S_Data.s_SkillProperty p ON p.skillIndex=d.skill_index WHERE d.skill_index=4 AND d.level=6 LIMIT 2;
```

候选20数 `[4,6,90,8,0,105,5500,6500,4,0,0,4,0,6,8,1,8,1,1,1]`。字段不符即停止该能力，不接受HTTP profile、不自动改表。目标资源免疫位沿T722服务器拒绝，不额外全怪物调查。

## 有限验收与欠项

首批离线只需有意义增量：无45开始仍能MP＋99确认；99失败不启动；14扣费不标昏迷；45按skill清除及重复结束；旧epoch/同id新generation拒绝；6C入场也清旧状态；刷新只恢复观察、新连接为未知；0/部分证据不重发；共享CD和单pending不分裂；取消零98。测试不能把合成3证或空尾当真实性。

root可在固定配置核准、fresh4A/MP≥90及合法目标后，正常选择/取消，再单次4lv6→怪物，观察MP、99、实际78或运动反馈、45结束、正常退出与完整本人资产恢复。当前成功/自然结束真实证据是第一优先；无需循环追随机0/14。罕见失败、拒绝、MP-only/99-only发送中断、同槽覆盖/群晕交叉、远端9A、在活动状态重新入视野、Windows表现均单列欠项。新连接无法证明旧monster状态结束是已知恢复限制，不把重登成功夸为完整效果恢复验收。

## 归档与复现

内嵌anchors由已匹配原件用 `tools/research_inventory.virtual_read(blob,int(va,16),end-va)`提取；解码原文窄窗同存，不依赖/tmp继续存在。静态表只读 `tools.research_skill_basics.static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))`，按offset/length核bytes。SCT用已有 `protocol.crypt(raw,123,TABLE[500])`→gb18030严格解码。只读辅助曾直接解码加密SCT失败、一次sed终止地址未命中导致过量文本输出，随后改固定VA过滤；均未执行原程序或修改业务，不据此派生驱动。

默认复核可仅解析下方JSON，对每anchor/static_row的hex算SHA，对data行按`<BBBBBHII`解16B首标志之后15B；本轮已离线执行这些检查。已有T045/T053/T441/T709/T722公共98/99/9A/MP/目标/射线窗口直接复用，不重跑生产默认测试。

<!-- T734-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "server_asm": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea"
  },
  "anchors": [
    {
      "source": "server",
      "va": "0x804d3de",
      "end_exclusive": "0x804d3ec",
      "label": "skill4 success formula pointer",
      "hex": "c7412400000000c7412060de0408",
      "sha256": "a848f712bc089ac3a9f5edcae5743fd4e4123c2cdae023fdf46ece73d5316121",
      "disassembly": [
        "804d3de:      \tmov\tdword ptr [ecx + 0x24], 0x0",
        "804d3e5:      \tmov\tdword ptr [ecx + 0x20], 0x804de60"
      ]
    },
    {
      "source": "server",
      "va": "0x804de60",
      "end_exclusive": "0x804de6a",
      "label": "stun base success100",
      "hex": "55b86400000089e55dc3",
      "sha256": "7208a2ecb23a630d376f008d892c50195fc618d7084c8e0107403d9c657bbac5",
      "disassembly": [
        "804de60:      \tpush\tebp",
        "804de61:      \tmov\teax, 0x64",
        "804de66:      \tmov\tebp, esp",
        "804de68:      \tpop\tebp",
        "804de69:      \tret"
      ]
    },
    {
      "source": "server",
      "va": "0x807ae27",
      "end_exclusive": "0x807ae68",
      "label": "monster effect slot",
      "hex": "0fb7c00fb7d30fb68800c0250869d22405000089f00fb6c08945f0c1e00469c95ca22b00030de00510098d841040e610008d9c0a72e410008d740104e9befeffff",
      "sha256": "f6a00a78bacbc23489e58ef0ff45563a3eddf7e925c7d0b0e22ee053a61fb76f",
      "disassembly": [
        "807ae27:      \tmovzx\teax, ax",
        "807ae2a:      \tmovzx\tedx, bx",
        "807ae2d:      \tmovzx\tecx, byte ptr [eax + 0x825c000]",
        "807ae34:      \timul\tedx, edx, 0x524",
        "807ae3a:      \tmov\teax, esi",
        "807ae3c:      \tmovzx\teax, al",
        "807ae3f:      \tmov\tdword ptr [ebp - 0x10], eax",
        "807ae42:      \tshl\teax, 0x4",
        "807ae45:      \timul\tecx, ecx, 0x2ba25c",
        "807ae4b:      \tadd\tecx, dword ptr [0x91005e0]",
        "807ae51:      \tlea\teax, [eax + edx + 0x10e640]",
        "807ae58:      \tlea\tebx, [edx + ecx + 0x10e472]",
        "807ae5f:      \tlea\tesi, [ecx + eax + 0x4]",
        "807ae63:      \tjmp\t0x807ad26 <CSkillDriver::ApplySkillEffectiveTime(unsigned short, unsigned char, unsigned short, unsigned int, unsigned char, unsigned char, unsigned char, unsigned short*, bool)+0x76>"
      ]
    },
    {
      "source": "server",
      "va": "0x807ad71",
      "end_exclusive": "0x807adc0",
      "label": "expiry comparison and stored fields",
      "hex": "8b451801d83946047615e8d04d000031c083c42c5b5e5f5dc38db6000000008946040fb645ec897e08c606018846010fb64de8884e0c0fb645f088460de89d4d000083c42cb8010000005b5e5f5dc3",
      "sha256": "7571fc11c11c4781d831ea3f0303a9c8dbdeec3612bad14487c70e44e6c01023",
      "disassembly": [
        "807ad71:      \tmov\teax, dword ptr [ebp + 0x18]",
        "807ad74:      \tadd\teax, ebx",
        "807ad76:      \tcmp\tdword ptr [esi + 0x4], eax",
        "807ad79:      \tjbe\t0x807ad90 <CSkillDriver::ApplySkillEffectiveTime(unsigned short, unsigned char, unsigned short, unsigned int, unsigned char, unsigned char, unsigned char, unsigned short*, bool)+0xe0>",
        "807ad7b:      \tcall\t0x807fb50 <noop()>",
        "807ad80:      \txor\teax, eax",
        "807ad82:      \tadd\tesp, 0x2c",
        "807ad85:      \tpop\tebx",
        "807ad86:      \tpop\tesi",
        "807ad87:      \tpop\tedi",
        "807ad88:      \tpop\tebp",
        "807ad89:      \tret",
        "807ad8a:      \tlea\tesi, [esi]",
        "807ad90:      \tmov\tdword ptr [esi + 0x4], eax",
        "807ad93:      \tmovzx\teax, byte ptr [ebp - 0x14]",
        "807ad97:      \tmov\tdword ptr [esi + 0x8], edi",
        "807ad9a:      \tmov\tbyte ptr [esi], 0x1",
        "807ad9d:      \tmov\tbyte ptr [esi + 0x1], al",
        "807ada0:      \tmovzx\tecx, byte ptr [ebp - 0x18]",
        "807ada4:      \tmov\tbyte ptr [esi + 0xc], cl",
        "807ada7:      \tmovzx\teax, byte ptr [ebp - 0x10]",
        "807adab:      \tmov\tbyte ptr [esi + 0xd], al",
        "807adae:      \tcall\t0x807fb50 <noop()>",
        "807adb3:      \tadd\tesp, 0x2c",
        "807adb6:      \tmov\teax, 0x1",
        "807adbb:      \tpop\tebx",
        "807adbc:      \tpop\tesi",
        "807adbd:      \tpop\tedi",
        "807adbe:      \tpop\tebp",
        "807adbf:      \tret"
      ]
    },
    {
      "source": "server",
      "va": "0x807c88a",
      "end_exclusive": "0x807c8d5",
      "label": "45 start only target kind3",
      "hex": "80bd68eeffff00740980bd93eeffff03740d893c24e8bc0d0500e92afeffff0fb6855eeeffff8b9538eeffff8b4d088944240c8b853ceeffff89542404890c2489442408e86dd3ffffebc7",
      "sha256": "08dc6d35e3c6c531d88e1049b11dce5c568573560fe88e8d0c32174c3225a679",
      "disassembly": [
        "807c88a:      \tcmp\tbyte ptr [ebp - 0x1198], 0x0",
        "807c891:      \tje\t0x807c89c <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd2c>",
        "807c893:      \tcmp\tbyte ptr [ebp - 0x116d], 0x3",
        "807c89a:      \tje\t0x807c8a9 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd39>",
        "807c89c:      \tmov\tdword ptr [esp], edi",
        "807c89f:      \tcall\t0x80cd660 <XPACKET::~XPACKET()>",
        "807c8a4:      \tjmp\t0x807c6d3 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xb63>",
        "807c8a9:      \tmovzx\teax, byte ptr [ebp - 0x11a2]",
        "807c8b0:      \tmov\tedx, dword ptr [ebp - 0x11c8]",
        "807c8b6:      \tmov\tecx, dword ptr [ebp + 0x8]",
        "807c8b9:      \tmov\tdword ptr [esp + 0xc], eax",
        "807c8bd:      \tmov\teax, dword ptr [ebp - 0x11c4]",
        "807c8c3:      \tmov\tdword ptr [esp + 0x4], edx",
        "807c8c7:      \tmov\tdword ptr [esp], ecx",
        "807c8ca:      \tmov\tdword ptr [esp + 0x8], eax",
        "807c8ce:      \tcall\t0x8079c40 <CSkillDriver::SendStartEffectSkillPacket(unsigned short, unsigned char, unsigned char)>",
        "807c8d3:      \tjmp\t0x807c89c <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd2c>"
      ]
    },
    {
      "source": "server",
      "va": "0x807cb5b",
      "end_exclusive": "0x807cb75",
      "label": "block failure bypasses effect",
      "hex": "e8201afdff84c00f84680200000fb74dee6685c90f8488000000",
      "sha256": "eacdce961a1c7665fb1ec8371058620c2a319ffccee54e0b18463f5226b2231b",
      "disassembly": [
        "807cb5b:      \tcall\t0x804e580 <CActiveSkillFormula::BreakSkillBlock(unsigned char, unsigned short*, unsigned short, unsigned char, st_SkillVariables*, unsigned short, unsigned char)>",
        "807cb60:      \ttest\tal, al",
        "807cb62:      \tje\t0x807cdd0 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1260>",
        "807cb68:      \tmovzx\tecx, word ptr [ebp - 0x12]",
        "807cb6c:      \ttest\tcx, cx",
        "807cb6f:      \tje\t0x807cbfd <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x108d>"
      ]
    },
    {
      "source": "server",
      "va": "0x807cdd0",
      "end_exclusive": "0x807cde9",
      "label": "result14 skips effect",
      "hex": "66c745f00000c68565eeffff0ec68568eeffff00e986feffff",
      "sha256": "6c8e386dfdbf2f9b0285c0b796cb960daa81bd7c30893ff46f0aa951fdead314",
      "disassembly": [
        "807cdd0:      \tmov\tword ptr [ebp - 0x10], 0x0",
        "807cdd6:      \tmov\tbyte ptr [ebp - 0x119b], 0xe",
        "807cddd:      \tmov\tbyte ptr [ebp - 0x1198], 0x0",
        "807cde4:      \tjmp\t0x807cc6f <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10ff>"
      ]
    },
    {
      "source": "server",
      "va": "0x80c2dc8",
      "end_exclusive": "0x80c2ef9",
      "label": "monster expiry clear and45 kind4 end",
      "hex": "8b5d0831ff31f6eb0b83c60183c31083fe10746f80bb340200000074ec8b83380200003b05f405100977de0fb6833502000083c701894424048d85e6efffff890424e8c19900008d95e6efffff89742404891424e8af99000083c601c7833802000000000000c6834002000000c6833402000000c683350200000083c31083fe10759185ff0f84ed000000c70424202a2508e831990000c744240445000000c70424202a2508e85d990000c744240404000000c70424202a2508e8499900008b55080fb702c70424202a250889442404e8c3a50000c744240401000000c70424202a2508e81f99000089fa0fb6c289442404c70424202a2508e80a9900008d85e6efffff890424e88c9800008d95e6efffff0fb7d8891424e85b980000895c240889442404c70424202a2508e8b7a40000",
      "sha256": "c636fd07910e6ef908381c26faab76ce6a65a8d6228885279dd6e03f59801b66",
      "disassembly": [
        "80c2dc8:      \tmov\tebx, dword ptr [ebp + 0x8]",
        "80c2dcb:      \txor\tedi, edi",
        "80c2dcd:      \txor\tesi, esi",
        "80c2dcf:      \tjmp\t0x80c2ddc <XMOB::ComSkillEffectTime()+0x3c>",
        "80c2dd1:      \tadd\tesi, 0x1",
        "80c2dd4:      \tadd\tebx, 0x10",
        "80c2dd7:      \tcmp\tesi, 0x10",
        "80c2dda:      \tje\t0x80c2e4b <XMOB::ComSkillEffectTime()+0xab>",
        "80c2ddc:      \tcmp\tbyte ptr [ebx + 0x234], 0x0",
        "80c2de3:      \tje\t0x80c2dd1 <XMOB::ComSkillEffectTime()+0x31>",
        "80c2de5:      \tmov\teax, dword ptr [ebx + 0x238]",
        "80c2deb:      \tcmp\teax, dword ptr [0x91005f4]",
        "80c2df1:      \tja\t0x80c2dd1 <XMOB::ComSkillEffectTime()+0x31>",
        "80c2df3:      \tmovzx\teax, byte ptr [ebx + 0x235]",
        "80c2dfa:      \tadd\tedi, 0x1",
        "80c2dfd:      \tmov\tdword ptr [esp + 0x4], eax",
        "80c2e01:      \tlea\teax, [ebp - 0x101a]",
        "80c2e07:      \tmov\tdword ptr [esp], eax",
        "80c2e0a:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80c2e0f:      \tlea\tedx, [ebp - 0x101a]",
        "80c2e15:      \tmov\tdword ptr [esp + 0x4], esi",
        "80c2e19:      \tmov\tdword ptr [esp], edx",
        "80c2e1c:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80c2e21:      \tadd\tesi, 0x1",
        "80c2e24:      \tmov\tdword ptr [ebx + 0x238], 0x0",
        "80c2e2e:      \tmov\tbyte ptr [ebx + 0x240], 0x0",
        "80c2e35:      \tmov\tbyte ptr [ebx + 0x234], 0x0",
        "80c2e3c:      \tmov\tbyte ptr [ebx + 0x235], 0x0",
        "80c2e43:      \tadd\tebx, 0x10",
        "80c2e46:      \tcmp\tesi, 0x10",
        "80c2e49:      \tjne\t0x80c2ddc <XMOB::ComSkillEffectTime()+0x3c>",
        "80c2e4b:      \ttest\tedi, edi",
        "80c2e4d:      \tje\t0x80c2f40 <XMOB::ComSkillEffectTime()+0x1a0>",
        "80c2e53:      \tmov\tdword ptr [esp], 0x8252a20",
        "80c2e5a:      \tcall\t0x80cc790 <XPACKET::Clean()>",
        "80c2e5f:      \tmov\tdword ptr [esp + 0x4], 0x45",
        "80c2e67:      \tmov\tdword ptr [esp], 0x8252a20",
        "80c2e6e:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80c2e73:      \tmov\tdword ptr [esp + 0x4], 0x4",
        "80c2e7b:      \tmov\tdword ptr [esp], 0x8252a20",
        "80c2e82:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80c2e87:      \tmov\tedx, dword ptr [ebp + 0x8]",
        "80c2e8a:      \tmovzx\teax, word ptr [edx]",
        "80c2e8d:      \tmov\tdword ptr [esp], 0x8252a20",
        "80c2e94:      \tmov\tdword ptr [esp + 0x4], eax",
        "80c2e98:      \tcall\t0x80cd460 <XPACKET::AddWord(unsigned short)>",
        "80c2e9d:      \tmov\tdword ptr [esp + 0x4], 0x1",
        "80c2ea5:      \tmov\tdword ptr [esp], 0x8252a20",
        "80c2eac:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80c2eb1:      \tmov\tedx, edi",
        "80c2eb3:      \tmovzx\teax, dl",
        "80c2eb6:      \tmov\tdword ptr [esp + 0x4], eax",
        "80c2eba:      \tmov\tdword ptr [esp], 0x8252a20",
        "80c2ec1:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80c2ec6:      \tlea\teax, [ebp - 0x101a]",
        "80c2ecc:      \tmov\tdword ptr [esp], eax",
        "80c2ecf:      \tcall\t0x80cc760 <XPACKET::GetBodySize()>",
        "80c2ed4:      \tlea\tedx, [ebp - 0x101a]",
        "80c2eda:      \tmovzx\tebx, ax",
        "80c2edd:      \tmov\tdword ptr [esp], edx",
        "80c2ee0:      \tcall\t0x80cc740 <XPACKET::GetBodyData()>",
        "80c2ee5:      \tmov\tdword ptr [esp + 0x8], ebx",
        "80c2ee9:      \tmov\tdword ptr [esp + 0x4], eax",
        "80c2eed:      \tmov\tdword ptr [esp], 0x8252a20",
        "80c2ef4:      \tcall\t0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>"
      ]
    },
    {
      "source": "server",
      "va": "0x80c7131",
      "end_exclusive": "0x80c7248",
      "label": "effect4 suppresses normal AI and broadcasts stop movement",
      "hex": "8b450880782e018898d40400007418c744240404000000893424e850cefcff84c00f84e80200008b7d080fb687cd0400003a87cb0400000f84b50200008b4d08a1f40510090fb691cc04000089cb8981e00400000fb689cb040000894424208954241c894c241889542414894c24100fb683d40400008944240c0fb703c744240404000000c70424202a250889442408e81a740000c744241802000000c744241402000000c7442410ffffffff0fb683d80400008944240c0fb683d7040000c7442404202a2508894424088b83c4040000890424e8a69100008b7d08c687d504000000c687d604000000c687d304000000a1f4051009c687c804000000c687c9040000008987dc0400008b450880782e010f8438020000",
      "sha256": "34e87eb67adcf5e69a7d8b8becfd5d05b061e1e5a1aed5c9a919a276a096f152",
      "disassembly": [
        "80c7131:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80c7134:      \tcmp\tbyte ptr [eax + 0x2e], 0x1",
        "80c7138:      \tmov\tbyte ptr [eax + 0x4d4], bl",
        "80c713e:      \tje\t0x80c7158 <XMOB::Com()+0x58>",
        "80c7140:      \tmov\tdword ptr [esp + 0x4], 0x4",
        "80c7148:      \tmov\tdword ptr [esp], esi",
        "80c714b:      \tcall\t0x8093fa0 <XHENCH_INFO::IsEffect(int)>",
        "80c7150:      \ttest\tal, al",
        "80c7152:      \tje\t0x80c7440 <XMOB::Com()+0x340>",
        "80c7158:      \tmov\tedi, dword ptr [ebp + 0x8]",
        "80c715b:      \tmovzx\teax, byte ptr [edi + 0x4cd]",
        "80c7162:      \tcmp\tal, byte ptr [edi + 0x4cb]",
        "80c7168:      \tje\t0x80c7423 <XMOB::Com()+0x323>",
        "80c716e:      \tmov\tecx, dword ptr [ebp + 0x8]",
        "80c7171:      \tmov\teax, dword ptr [0x91005f4]",
        "80c7176:      \tmovzx\tedx, byte ptr [ecx + 0x4cc]",
        "80c717d:      \tmov\tebx, ecx",
        "80c717f:      \tmov\tdword ptr [ecx + 0x4e0], eax",
        "80c7185:      \tmovzx\tecx, byte ptr [ecx + 0x4cb]",
        "80c718c:      \tmov\tdword ptr [esp + 0x20], eax",
        "80c7190:      \tmov\tdword ptr [esp + 0x1c], edx",
        "80c7194:      \tmov\tdword ptr [esp + 0x18], ecx",
        "80c7198:      \tmov\tdword ptr [esp + 0x14], edx",
        "80c719c:      \tmov\tdword ptr [esp + 0x10], ecx",
        "80c71a0:      \tmovzx\teax, byte ptr [ebx + 0x4d4]",
        "80c71a7:      \tmov\tdword ptr [esp + 0xc], eax",
        "80c71ab:      \tmovzx\teax, word ptr [ebx]",
        "80c71ae:      \tmov\tdword ptr [esp + 0x4], 0x4",
        "80c71b6:      \tmov\tdword ptr [esp], 0x8252a20",
        "80c71bd:      \tmov\tdword ptr [esp + 0x8], eax",
        "80c71c1:      \tcall\t0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>",
        "80c71c6:      \tmov\tdword ptr [esp + 0x18], 0x2",
        "80c71ce:      \tmov\tdword ptr [esp + 0x14], 0x2",
        "80c71d6:      \tmov\tdword ptr [esp + 0x10], 0xffffffff",
        "80c71de:      \tmovzx\teax, byte ptr [ebx + 0x4d8]",
        "80c71e5:      \tmov\tdword ptr [esp + 0xc], eax",
        "80c71e9:      \tmovzx\teax, byte ptr [ebx + 0x4d7]",
        "80c71f0:      \tmov\tdword ptr [esp + 0x4], 0x8252a20",
        "80c71f8:      \tmov\tdword ptr [esp + 0x8], eax",
        "80c71fc:      \tmov\teax, dword ptr [ebx + 0x4c4]",
        "80c7202:      \tmov\tdword ptr [esp], eax",
        "80c7205:      \tcall\t0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>",
        "80c720a:      \tmov\tedi, dword ptr [ebp + 0x8]",
        "80c720d:      \tmov\tbyte ptr [edi + 0x4d5], 0x0",
        "80c7214:      \tmov\tbyte ptr [edi + 0x4d6], 0x0",
        "80c721b:      \tmov\tbyte ptr [edi + 0x4d3], 0x0",
        "80c7222:      \tmov\teax, dword ptr [0x91005f4]",
        "80c7227:      \tmov\tbyte ptr [edi + 0x4c8], 0x0",
        "80c722e:      \tmov\tbyte ptr [edi + 0x4c9], 0x0",
        "80c7235:      \tmov\tdword ptr [edi + 0x4dc], eax",
        "80c723b:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80c723e:      \tcmp\tbyte ptr [eax + 0x2e], 0x1",
        "80c7242:      \tje\t0x80c7480 <XMOB::Com()+0x380>"
      ]
    },
    {
      "source": "server",
      "va": "0x8093fa0",
      "end_exclusive": "0x8093fcb",
      "label": "IsEffect uses expiry",
      "hex": "5589e583ec088b450cc1e0040345088b803402000089442404a1c0ae2508890424e8ea5bfeffc90fb6c0c3",
      "sha256": "5ead18d8fafe1f276ba5197ddfe8cc58a303307f462b8b58edbe0f14a55f53ee",
      "disassembly": [
        "8093fa0:      \tpush\tebp",
        "8093fa1:      \tmov\tebp, esp",
        "8093fa3:      \tsub\tesp, 0x8",
        "8093fa6:      \tmov\teax, dword ptr [ebp + 0xc]",
        "8093fa9:      \tshl\teax, 0x4",
        "8093fac:      \tadd\teax, dword ptr [ebp + 0x8]",
        "8093faf:      \tmov\teax, dword ptr [eax + 0x234]",
        "8093fb5:      \tmov\tdword ptr [esp + 0x4], eax",
        "8093fb9:      \tmov\teax, dword ptr [0x825aec0]",
        "8093fbe:      \tmov\tdword ptr [esp], eax",
        "8093fc1:      \tcall\t0x8079bb0 <CSkillDriver::IsPESkillTimeRemained(unsigned int)>",
        "8093fc6:      \tleave",
        "8093fc7:      \tmovzx\teax, al",
        "8093fca:      \tret"
      ]
    },
    {
      "source": "server",
      "va": "0x80ce890",
      "end_exclusive": "0x80ce9a6",
      "label": "moving monster entry no effect tail",
      "hex": "5589e557565383ec3c8b5d0c0fb683cc0400000fb67b2e0fb6b3cb0400000fb68bd40400008945d00fb683cd0400000fb75312660fb6c98945cc0fb683ce040000c1e20509ca8945c80fb743328945c40fb703668955e2660d0080668945e089f88845e489f08845e50fb645d08845e60fb645cc8845e70fb645c88845e88b83e00400008945e90fb745c4668945edc745ef000000008b4508c645f300890424e85bdeffff8b4508c74424046c000000890424e888deffff8d45e0894424048b4508c744240814000000890424e84eeaffff0fb74376894424048b4508890424e8ebeaffff0fb7437a894424048b4508890424e8d8eaffff0fb683ac000000894424048b4508890424e832deffff83c43c5b5e5f5dc3",
      "sha256": "0a22c4295864237dde0ffc33ed52c833f5e191b2f53f62598179123d64bd39a5",
      "disassembly": [
        "80ce890:      \tpush\tebp",
        "80ce891:      \tmov\tebp, esp",
        "80ce893:      \tpush\tedi",
        "80ce894:      \tpush\tesi",
        "80ce895:      \tpush\tebx",
        "80ce896:      \tsub\tesp, 0x3c",
        "80ce899:      \tmov\tebx, dword ptr [ebp + 0xc]",
        "80ce89c:      \tmovzx\teax, byte ptr [ebx + 0x4cc]",
        "80ce8a3:      \tmovzx\tedi, byte ptr [ebx + 0x2e]",
        "80ce8a7:      \tmovzx\tesi, byte ptr [ebx + 0x4cb]",
        "80ce8ae:      \tmovzx\tecx, byte ptr [ebx + 0x4d4]",
        "80ce8b5:      \tmov\tdword ptr [ebp - 0x30], eax",
        "80ce8b8:      \tmovzx\teax, byte ptr [ebx + 0x4cd]",
        "80ce8bf:      \tmovzx\tedx, word ptr [ebx + 0x12]",
        "80ce8c3:      \tmovzx\tcx, cl",
        "80ce8c7:      \tmov\tdword ptr [ebp - 0x34], eax",
        "80ce8ca:      \tmovzx\teax, byte ptr [ebx + 0x4ce]",
        "80ce8d1:      \tshl\tedx, 0x5",
        "80ce8d4:      \tor\tedx, ecx",
        "80ce8d6:      \tmov\tdword ptr [ebp - 0x38], eax",
        "80ce8d9:      \tmovzx\teax, word ptr [ebx + 0x32]",
        "80ce8dd:      \tmov\tdword ptr [ebp - 0x3c], eax",
        "80ce8e0:      \tmovzx\teax, word ptr [ebx]",
        "80ce8e3:      \tmov\tword ptr [ebp - 0x1e], dx",
        "80ce8e7:      \tor\tax, 0x8000",
        "80ce8eb:      \tmov\tword ptr [ebp - 0x20], ax",
        "80ce8ef:      \tmov\teax, edi",
        "80ce8f1:      \tmov\tbyte ptr [ebp - 0x1c], al",
        "80ce8f4:      \tmov\teax, esi",
        "80ce8f6:      \tmov\tbyte ptr [ebp - 0x1b], al",
        "80ce8f9:      \tmovzx\teax, byte ptr [ebp - 0x30]",
        "80ce8fd:      \tmov\tbyte ptr [ebp - 0x1a], al",
        "80ce900:      \tmovzx\teax, byte ptr [ebp - 0x34]",
        "80ce904:      \tmov\tbyte ptr [ebp - 0x19], al",
        "80ce907:      \tmovzx\teax, byte ptr [ebp - 0x38]",
        "80ce90b:      \tmov\tbyte ptr [ebp - 0x18], al",
        "80ce90e:      \tmov\teax, dword ptr [ebx + 0x4e0]",
        "80ce914:      \tmov\tdword ptr [ebp - 0x17], eax",
        "80ce917:      \tmovzx\teax, word ptr [ebp - 0x3c]",
        "80ce91b:      \tmov\tword ptr [ebp - 0x13], ax",
        "80ce91f:      \tmov\tdword ptr [ebp - 0x11], 0x0",
        "80ce926:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ce929:      \tmov\tbyte ptr [ebp - 0xd], 0x0",
        "80ce92d:      \tmov\tdword ptr [esp], eax",
        "80ce930:      \tcall\t0x80cc790 <XPACKET::Clean()>",
        "80ce935:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ce938:      \tmov\tdword ptr [esp + 0x4], 0x6c",
        "80ce940:      \tmov\tdword ptr [esp], eax",
        "80ce943:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80ce948:      \tlea\teax, [ebp - 0x20]",
        "80ce94b:      \tmov\tdword ptr [esp + 0x4], eax",
        "80ce94f:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ce952:      \tmov\tdword ptr [esp + 0x8], 0x14",
        "80ce95a:      \tmov\tdword ptr [esp], eax",
        "80ce95d:      \tcall\t0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>",
        "80ce962:      \tmovzx\teax, word ptr [ebx + 0x76]",
        "80ce966:      \tmov\tdword ptr [esp + 0x4], eax",
        "80ce96a:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ce96d:      \tmov\tdword ptr [esp], eax",
        "80ce970:      \tcall\t0x80cd460 <XPACKET::AddWord(unsigned short)>",
        "80ce975:      \tmovzx\teax, word ptr [ebx + 0x7a]",
        "80ce979:      \tmov\tdword ptr [esp + 0x4], eax",
        "80ce97d:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ce980:      \tmov\tdword ptr [esp], eax",
        "80ce983:      \tcall\t0x80cd460 <XPACKET::AddWord(unsigned short)>",
        "80ce988:      \tmovzx\teax, byte ptr [ebx + 0xac]",
        "80ce98f:      \tmov\tdword ptr [esp + 0x4], eax",
        "80ce993:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ce996:      \tmov\tdword ptr [esp], eax",
        "80ce999:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80ce99e:      \tadd\tesp, 0x3c",
        "80ce9a1:      \tpop\tebx",
        "80ce9a2:      \tpop\tesi",
        "80ce9a3:      \tpop\tedi",
        "80ce9a4:      \tpop\tebp",
        "80ce9a5:      \tret"
      ]
    },
    {
      "source": "server",
      "va": "0x80cea70",
      "end_exclusive": "0x80ceb66",
      "label": "normal monster entry no effect tail",
      "hex": "5589e557565383ec2c8b5d0c0fb683cc0400000fb67b2e0fb6b3cb0400000fb74b128945e00fb74332c1e1058945dc0fb703660fb693ca040000c1e0036681ca008009c2668955e6660fb683d4040000c745ef00000000c645f30009c189f88845ea89f08845eb0fb645e066894de88845ec0fb745dc668945ed8b4508890424e89bdcffff8b4508c74424046a000000890424e8c8dcffff8d45e6894424048b4508c74424080e000000890424e88ee8ffff0fb74376894424048b4508890424e82be9ffff0fb7437a894424048b4508890424e818e9ffff0fb683ac000000894424048b4508890424e872dcffff83c42c5b5e5f5dc3",
      "sha256": "d9552c1a1ec019824b38e0e03fc83778ed3f452eb0910deacecaa55ed52a07e3",
      "disassembly": [
        "80cea70:      \tpush\tebp",
        "80cea71:      \tmov\tebp, esp",
        "80cea73:      \tpush\tedi",
        "80cea74:      \tpush\tesi",
        "80cea75:      \tpush\tebx",
        "80cea76:      \tsub\tesp, 0x2c",
        "80cea79:      \tmov\tebx, dword ptr [ebp + 0xc]",
        "80cea7c:      \tmovzx\teax, byte ptr [ebx + 0x4cc]",
        "80cea83:      \tmovzx\tedi, byte ptr [ebx + 0x2e]",
        "80cea87:      \tmovzx\tesi, byte ptr [ebx + 0x4cb]",
        "80cea8e:      \tmovzx\tecx, word ptr [ebx + 0x12]",
        "80cea92:      \tmov\tdword ptr [ebp - 0x20], eax",
        "80cea95:      \tmovzx\teax, word ptr [ebx + 0x32]",
        "80cea99:      \tshl\tecx, 0x5",
        "80cea9c:      \tmov\tdword ptr [ebp - 0x24], eax",
        "80cea9f:      \tmovzx\teax, word ptr [ebx]",
        "80ceaa2:      \tmovzx\tdx, byte ptr [ebx + 0x4ca]",
        "80ceaaa:      \tshl\teax, 0x3",
        "80ceaad:      \tor\tdx, 0x8000",
        "80ceab2:      \tor\tedx, eax",
        "80ceab4:      \tmov\tword ptr [ebp - 0x1a], dx",
        "80ceab8:      \tmovzx\tax, byte ptr [ebx + 0x4d4]",
        "80ceac0:      \tmov\tdword ptr [ebp - 0x11], 0x0",
        "80ceac7:      \tmov\tbyte ptr [ebp - 0xd], 0x0",
        "80ceacb:      \tor\tecx, eax",
        "80ceacd:      \tmov\teax, edi",
        "80ceacf:      \tmov\tbyte ptr [ebp - 0x16], al",
        "80cead2:      \tmov\teax, esi",
        "80cead4:      \tmov\tbyte ptr [ebp - 0x15], al",
        "80cead7:      \tmovzx\teax, byte ptr [ebp - 0x20]",
        "80ceadb:      \tmov\tword ptr [ebp - 0x18], cx",
        "80ceadf:      \tmov\tbyte ptr [ebp - 0x14], al",
        "80ceae2:      \tmovzx\teax, word ptr [ebp - 0x24]",
        "80ceae6:      \tmov\tword ptr [ebp - 0x13], ax",
        "80ceaea:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ceaed:      \tmov\tdword ptr [esp], eax",
        "80ceaf0:      \tcall\t0x80cc790 <XPACKET::Clean()>",
        "80ceaf5:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ceaf8:      \tmov\tdword ptr [esp + 0x4], 0x6a",
        "80ceb00:      \tmov\tdword ptr [esp], eax",
        "80ceb03:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80ceb08:      \tlea\teax, [ebp - 0x1a]",
        "80ceb0b:      \tmov\tdword ptr [esp + 0x4], eax",
        "80ceb0f:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ceb12:      \tmov\tdword ptr [esp + 0x8], 0xe",
        "80ceb1a:      \tmov\tdword ptr [esp], eax",
        "80ceb1d:      \tcall\t0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>",
        "80ceb22:      \tmovzx\teax, word ptr [ebx + 0x76]",
        "80ceb26:      \tmov\tdword ptr [esp + 0x4], eax",
        "80ceb2a:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ceb2d:      \tmov\tdword ptr [esp], eax",
        "80ceb30:      \tcall\t0x80cd460 <XPACKET::AddWord(unsigned short)>",
        "80ceb35:      \tmovzx\teax, word ptr [ebx + 0x7a]",
        "80ceb39:      \tmov\tdword ptr [esp + 0x4], eax",
        "80ceb3d:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ceb40:      \tmov\tdword ptr [esp], eax",
        "80ceb43:      \tcall\t0x80cd460 <XPACKET::AddWord(unsigned short)>",
        "80ceb48:      \tmovzx\teax, byte ptr [ebx + 0xac]",
        "80ceb4f:      \tmov\tdword ptr [esp + 0x4], eax",
        "80ceb53:      \tmov\teax, dword ptr [ebp + 0x8]",
        "80ceb56:      \tmov\tdword ptr [esp], eax",
        "80ceb59:      \tcall\t0x80cc7d0 <XPACKET::AddByte(unsigned char)>",
        "80ceb5e:      \tadd\tesp, 0x2c",
        "80ceb61:      \tpop\tebx",
        "80ceb62:      \tpop\tesi",
        "80ceb63:      \tpop\tedi",
        "80ceb64:      \tpop\tebp",
        "80ceb65:      \tret"
      ]
    },
    {
      "source": "server",
      "va": "0x807c760",
      "end_exclusive": "0x807c77b",
      "label": "rangeClass selects area broadcast branch",
      "hex": "e87b0f050080bd5deeffff000f856301000080bd87eeffff04745d",
      "sha256": "d7a923978de0be206d118fe429c36f3bb00e08364dd3807ffdab27547ab0c995",
      "disassembly": [
        "807c760:      \tcall\t0x80cd6e0 <XPACKET::XPACKET()>",
        "807c765:      \tcmp\tbyte ptr [ebp - 0x11a3], 0x0",
        "807c76c:      \tjne\t0x807c8d5 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd65>",
        "807c772:      \tcmp\tbyte ptr [ebp - 0x1179], 0x4",
        "807c779:      \tje\t0x807c7d8 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xc68>"
      ]
    },
    {
      "source": "server",
      "va": "0x807c8dd",
      "end_exclusive": "0x807c981",
      "label": "area95 broadcast including caster",
      "hex": "8d45d48b953ceeffff894424200fb68558ffffff8b8d38eeffff893c24895424188b9548eeffff8944241c0fb68565eeffff894c24108b8d44eeffff89542408894424148b8554eeffff894c24048944240ce84c3505008b8d4ceeffff0fb6c389f28944240c0fb6c289442408c7442418020000000fb68100c02508c744241402000000c7442410ffffffff897c240469c05ca22b000305e0051009890424e82f3a0500",
      "sha256": "c916527ba944ebd665322444e57ab2b48d388c0ecb2c4b131e9e39221ddbf05a",
      "disassembly": [
        "807c8dd:      \tlea\teax, [ebp - 0x2c]",
        "807c8e0:      \tmov\tedx, dword ptr [ebp - 0x11c4]",
        "807c8e6:      \tmov\tdword ptr [esp + 0x20], eax",
        "807c8ea:      \tmovzx\teax, byte ptr [ebp - 0xa8]",
        "807c8f1:      \tmov\tecx, dword ptr [ebp - 0x11c8]",
        "807c8f7:      \tmov\tdword ptr [esp], edi",
        "807c8fa:      \tmov\tdword ptr [esp + 0x18], edx",
        "807c8fe:      \tmov\tedx, dword ptr [ebp - 0x11b8]",
        "807c904:      \tmov\tdword ptr [esp + 0x1c], eax",
        "807c908:      \tmovzx\teax, byte ptr [ebp - 0x119b]",
        "807c90f:      \tmov\tdword ptr [esp + 0x10], ecx",
        "807c913:      \tmov\tecx, dword ptr [ebp - 0x11bc]",
        "807c919:      \tmov\tdword ptr [esp + 0x8], edx",
        "807c91d:      \tmov\tdword ptr [esp + 0x14], eax",
        "807c921:      \tmov\teax, dword ptr [ebp - 0x11ac]",
        "807c927:      \tmov\tdword ptr [esp + 0x4], ecx",
        "807c92b:      \tmov\tdword ptr [esp + 0xc], eax",
        "807c92f:      \tcall\t0x80cfe80 <MakeCreatureUseAreaSkillPacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned short, unsigned char, unsigned short, unsigned char, std::list<PACKET_CREATURE_EFFECT, std::allocator<PACKET_CREATURE_EFFECT>>&)>",
        "807c934:      \tmov\tecx, dword ptr [ebp - 0x11b4]",
        "807c93a:      \tmovzx\teax, bl",
        "807c93d:      \tmov\tedx, esi",
        "807c93f:      \tmov\tdword ptr [esp + 0xc], eax",
        "807c943:      \tmovzx\teax, dl",
        "807c946:      \tmov\tdword ptr [esp + 0x8], eax",
        "807c94a:      \tmov\tdword ptr [esp + 0x18], 0x2",
        "807c952:      \tmovzx\teax, byte ptr [ecx + 0x825c000]",
        "807c959:      \tmov\tdword ptr [esp + 0x14], 0x2",
        "807c961:      \tmov\tdword ptr [esp + 0x10], 0xffffffff",
        "807c969:      \tmov\tdword ptr [esp + 0x4], edi",
        "807c96d:      \timul\teax, eax, 0x2ba25c",
        "807c973:      \tadd\teax, dword ptr [0x91005e0]",
        "807c979:      \tmov\tdword ptr [esp], eax",
        "807c97c:      \tcall\t0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>"
      ]
    },
    {
      "source": "client",
      "va": "0x41aab7",
      "end_exclusive": "0x41aae6",
      "label": "skill index copied for display bit",
      "hex": "0fb74424380fb74c244c8944240c6bc03203c18b04858ccbd20085c0c6442430010f8ce80400008bd869db78020000",
      "sha256": "5e25c8f2c5e3598bd10198750c7477e0ffb29410c901a366ba45f7ff6a9716b3",
      "disassembly": [
        "0041aab7 movzx eax, word ptr [esp + 0x38]",
        "0041aabc movzx ecx, word ptr [esp + 0x4c]",
        "0041aac1 mov dword ptr [esp + 0xc], eax",
        "0041aac5 imul eax, eax, 0x32",
        "0041aac8 add eax, ecx",
        "0041aaca mov eax, dword ptr [eax*4 + 0xd2cb8c]",
        "0041aad1 test eax, eax",
        "0041aad3 mov byte ptr [esp + 0x30], 1",
        "0041aad8 jl 0x41afc6",
        "0041aade mov ebx, eax",
        "0041aae0 imul ebx, ebx, 0x278"
      ]
    },
    {
      "source": "client",
      "va": "0x41af1a",
      "end_exclusive": "0x41af92",
      "label": "success only sets target skill bit",
      "hex": "80fb0175738a467584c0668b44243c7412663d19007406663d1e007506c6467500eb558a4e7884c9740c663d1d007506c6467800eb428a4e7984c9740c663d1c007506c6467900eb2f8a4e7b84c9740c663d1a007506c6467b00eb1c8a4e7a84c9740c663d1b007506c6467a00eb098b442410c644305e01",
      "sha256": "4dde4e345cddb0261955f43defc3e5255f3e90e148908019be340bb62afbd0af",
      "disassembly": [
        "0041af1a cmp bl, 1",
        "0041af1d jne 0x41af92",
        "0041af1f mov al, byte ptr [esi + 0x75]",
        "0041af22 test al, al",
        "0041af24 mov ax, word ptr [esp + 0x3c]",
        "0041af29 je 0x41af3d",
        "0041af2b cmp ax, 0x19",
        "0041af2f je 0x41af37",
        "0041af31 cmp ax, 0x1e",
        "0041af35 jne 0x41af3d",
        "0041af37 mov byte ptr [esi + 0x75], 0",
        "0041af3b jmp 0x41af92",
        "0041af3d mov cl, byte ptr [esi + 0x78]",
        "0041af40 test cl, cl",
        "0041af42 je 0x41af50",
        "0041af44 cmp ax, 0x1d",
        "0041af48 jne 0x41af50",
        "0041af4a mov byte ptr [esi + 0x78], 0",
        "0041af4e jmp 0x41af92",
        "0041af50 mov cl, byte ptr [esi + 0x79]",
        "0041af53 test cl, cl",
        "0041af55 je 0x41af63",
        "0041af57 cmp ax, 0x1c",
        "0041af5b jne 0x41af63",
        "0041af5d mov byte ptr [esi + 0x79], 0",
        "0041af61 jmp 0x41af92",
        "0041af63 mov cl, byte ptr [esi + 0x7b]",
        "0041af66 test cl, cl",
        "0041af68 je 0x41af76",
        "0041af6a cmp ax, 0x1a",
        "0041af6e jne 0x41af76",
        "0041af70 mov byte ptr [esi + 0x7b], 0",
        "0041af74 jmp 0x41af92",
        "0041af76 mov cl, byte ptr [esi + 0x7a]",
        "0041af79 test cl, cl",
        "0041af7b je 0x41af89",
        "0041af7d cmp ax, 0x1b",
        "0041af81 jne 0x41af89",
        "0041af83 mov byte ptr [esi + 0x7a], 0",
        "0041af87 jmp 0x41af92",
        "0041af89 mov eax, dword ptr [esp + 0x10]",
        "0041af8d mov byte ptr [eax + esi + 0x5e], 1"
      ]
    },
    {
      "source": "client",
      "va": "0x40d4f3",
      "end_exclusive": "0x40d54f",
      "label": "monster45 clears by skill and ignores action",
      "hex": "80fb04884424120f85e70000008d442414508d4c241c51b978c19e01e8acfcffff8b003b057cc19e010f84720100008b78108a44241284c076220fb6e88bcee8894104008bce8ad8e8804104004d0fb6d3c6443a5e0075e58b6c2414",
      "sha256": "5c3b1d12b4d24b98579a6b0d94cfedb3d31ce8e6fd66d24dbe2c34a2b0a54a15",
      "disassembly": [
        "0040d4f3 cmp bl, 4",
        "0040d4f6 mov byte ptr [esp + 0x12], al",
        "0040d4fa jne 0x40d5e7",
        "0040d500 lea eax, [esp + 0x14]",
        "0040d504 push eax",
        "0040d505 lea ecx, [esp + 0x1c]",
        "0040d509 push ecx",
        "0040d50a mov ecx, 0x19ec178",
        "0040d50f call 0x40d1c0",
        "0040d514 mov eax, dword ptr [eax]",
        "0040d516 cmp eax, dword ptr [0x19ec17c]",
        "0040d51c je 0x40d694",
        "0040d522 mov edi, dword ptr [eax + 0x10]",
        "0040d525 mov al, byte ptr [esp + 0x12]",
        "0040d529 test al, al",
        "0040d52b jbe 0x40d54f",
        "0040d52d movzx ebp, al",
        "0040d530 mov ecx, esi",
        "0040d532 call 0x4516c0",
        "0040d537 mov ecx, esi",
        "0040d539 mov bl, al",
        "0040d53b call 0x4516c0",
        "0040d540 dec ebp",
        "0040d541 movzx edx, bl",
        "0040d544 mov byte ptr [edx + edi + 0x5e], 0",
        "0040d549 jne 0x40d530",
        "0040d54b mov ebp, dword ptr [esp + 0x14]"
      ]
    },
    {
      "source": "client",
      "va": "0x41b02a",
      "end_exclusive": "0x41b02b",
      "label": "skill4 jump-table selector",
      "hex": "01",
      "sha256": "4bf5122f344554c53bde2ebb8cd2b7e3d1600ad631c385a5d7cce23c7785459a",
      "disassembly": []
    },
    {
      "source": "client",
      "va": "0x41b000",
      "end_exclusive": "0x41b004",
      "label": "skill4 selector1 target41aeaa",
      "hex": "aaae4100",
      "sha256": "f84f815f50a39efd15fca72a6f28cca2b194f28efa8552bbbb68b23c4462b082",
      "disassembly": []
    },
    {
      "source": "client",
      "va": "0x41aeaa",
      "end_exclusive": "0x41aef6",
      "label": "skill4 result14 toggles script mode before visual playback",
      "hex": "807c24480e8b8314779800751183f801752bc7831477980000000000eb1f85c0751bc7831477980001000000eb0f6a016a006a0156578bcde829ca01008bcd6a016a006a015657e81aca0100",
      "sha256": "0c74208739f3e8cdf3ceee16ce0c26a8cb2f02115ceb3a875448a41271d8e1c7",
      "disassembly": [
        "0041aeaa cmp byte ptr [esp + 0x48], 0xe",
        "0041aeaf mov eax, dword ptr [ebx + 0x987714]",
        "0041aeb5 jne 0x41aec8",
        "0041aeb7 cmp eax, 1",
        "0041aeba jne 0x41aee7",
        "0041aebc mov dword ptr [ebx + 0x987714], 0",
        "0041aec6 jmp 0x41aee7",
        "0041aec8 test eax, eax",
        "0041aeca jne 0x41aee7",
        "0041aecc mov dword ptr [ebx + 0x987714], 1",
        "0041aed6 jmp 0x41aee7",
        "0041aed8 push 1",
        "0041aeda push 0",
        "0041aedc push 1",
        "0041aede push esi",
        "0041aedf push edi",
        "0041aee0 mov ecx, ebp",
        "0041aee2 call 0x437910",
        "0041aee7 mov ecx, ebp",
        "0041aee9 push 1",
        "0041aeeb push 0",
        "0041aeed push 1",
        "0041aeef push esi",
        "0041aef0 push edi",
        "0041aef1 call 0x437910"
      ]
    }
  ],
  "table_sha256": {
    "s_SkillData.frm": "9f4bf2563f0bf8269510253dc9993031daaade0ff3ae376fbe3ebc32900c0835",
    "s_SkillData.MYD": "5d1e9b9d12dd39de495010fcc305ea26f8399567246d8c2ffd408a127dfac9fd",
    "s_SkillProperty.frm": "3cf2b4ec7c827d37cd1ec66daec5b8824086071c7418fdd8fc0e5136dcecdb60",
    "s_SkillProperty.MYD": "412ff925becf4b2eaf231577a8010a6d890b8f8efa10dc5dfc21d304918afea9"
  },
  "static_rows": [
    {
      "source": "s_SkillData.MYD",
      "offset": 384,
      "length": 16,
      "hex": "ff04065a080069007c15000064190000",
      "sha256": "f29031c3236bdcc3a8891649d42c4243a123112ae71a8ac9b5416add5449fa99"
    },
    {
      "source": "s_SkillData.MYD",
      "offset": 912,
      "length": 16,
      "hex": "ff0b016e040414009411000070170000",
      "sha256": "0448f5a7cf7848947eae3f62d68cc2b8b61d23f1fe0a77f26a380fdf193e7665"
    },
    {
      "source": "s_SkillData.MYD",
      "offset": 752,
      "length": 16,
      "hex": "ff090128080005007c15000070170000",
      "sha256": "14ff1199ae74a211a6d90b96f5a94b7cbfe5ba394672c81457514b590257bd82"
    },
    {
      "source": "s_SkillProperty.MYD",
      "offset": 132,
      "length": 44,
      "hex": "0300260296020409e6988fe8bfb7e69caf087430303030303031087430303031313131040604307500000000",
      "sha256": "ff6d23486d216c2f1581444ae492712065496c6dc53735a5a8666247da308435"
    },
    {
      "source": "s_SkillProperty.MYD",
      "offset": 440,
      "length": 52,
      "hex": "03002e0214020b0fe7bea4e4bd93e6988fe8bfb7e69caf0874303030303030310874303030303131310104010304a08601000000",
      "sha256": "1784ec0f2f18022ca93ab1b3dd40fb61e2dd1f3f74bb38b61accefe51d64c649"
    },
    {
      "source": "s_SkillProperty.MYD",
      "offset": 352,
      "length": 44,
      "hex": "0300280006020909e8999ae5bcb1e69caf087430303030303031087430303031313131060a05030270110100",
      "sha256": "f1830acd39b02cb8b020b69f325fcb53e7da98844a1a4e3e08a8e8f97cdcf704"
    }
  ],
  "sct": [
    {
      "source": "data/script/skillinfo.sct",
      "sha256": "ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899",
      "plaintext": "4\t昏迷术\t6\t130\t131\t132\t133\t134\t135\t-1\t0\t0\t0\t1\t1\t0\t0\t0\t0\t1\t使对方陷入昏迷状态的技能\n9\t虚弱术\t5\t180\t181\t182\t183\t184\t-1\t-1\t0\t0\t0\t1\t1\t0\t0\t0\t0\t1\t减弱攻击力的技能\n11\t群体昏迷术\t1\t210\t-1\t-1\t-1\t-1\t-1\t-1\t0\t0\t0\t1\t1\t0\t0\t0\t0\t1\t使对象周边的敌人陷入昏迷状态"
    },
    {
      "source": "data/script/spl135.sct",
      "sha256": "10117e67138531c9ec18109aa800fc1d6c2e58200205dbb73455866614f05750",
      "plaintext": "135\t胶畔\t170\t1\t1\t1\t1\t8\t15\t1\t0\t90\t105\t0\t6500\r\n1\t1\t0\t0\t0\t0\r\n1\t2\t0\t0\t0\t0\r\n2\t2\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n1\t1\t0\t0\t0\t0\r\n0\t1\t0\t0\t0\t0\r\n2\t2\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n1\t1\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n92\t93\t0\t0\t0\t0\r\n170\t171\t0\t0\t0\t0\r\n惑措甫 老沥矫埃 扁例矫虐绰 扁贱\t惑措甫 老沥矫埃 扁例矫虐绰 扁贱\r\n"
    }
  ],
  "actual_skill_evidence": {
    "path": "docs/evidence/t728-fireball-actual05/report.json",
    "sha256": "0edb56f8ed2536f3e884d5853abe2cab9916c86690cb671d85d1cf0816a3dd08",
    "json_path": "steps[2].state.world.skills",
    "skills": [
      {
        "skill": 1,
        "level": 7,
        "allocated_sp": 60
      },
      {
        "skill": 2,
        "level": 7,
        "allocated_sp": 60
      },
      {
        "skill": 3,
        "level": 5,
        "allocated_sp": 45
      },
      {
        "skill": 4,
        "level": 6,
        "allocated_sp": 105
      },
      {
        "skill": 5,
        "level": 7,
        "allocated_sp": 75
      },
      {
        "skill": 6,
        "level": 5,
        "allocated_sp": 70
      },
      {
        "skill": 7,
        "level": 5,
        "allocated_sp": 50
      },
      {
        "skill": 8,
        "level": 5,
        "allocated_sp": 65
      },
      {
        "skill": 11,
        "level": 1,
        "allocated_sp": 20
      },
      {
        "skill": 12,
        "level": 2,
        "allocated_sp": 45
      },
      {
        "skill": 13,
        "level": 2,
        "allocated_sp": 45
      },
      {
        "skill": 23,
        "level": 3,
        "allocated_sp": 75
      },
      {
        "skill": 24,
        "level": 3,
        "allocated_sp": 75
      },
      {
        "skill": 25,
        "level": 3,
        "allocated_sp": 63
      },
      {
        "skill": 26,
        "level": 2,
        "allocated_sp": 65
      },
      {
        "skill": 27,
        "level": 3,
        "allocated_sp": 63
      },
      {
        "skill": 28,
        "level": 3,
        "allocated_sp": 63
      },
      {
        "skill": 29,
        "level": 2,
        "allocated_sp": 65
      }
    ]
  }
}
```
