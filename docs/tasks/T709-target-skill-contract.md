# T709 · 角色治愈指定自有出战宠物的有限契约

2026-12-08；只读基线 `1c7431c8cd10bee1213baff232a62ecbeda5c159`。仅本任务文件可写；没有实服、网络、SQL、浏览器、进程、配置或公共代码操作，没有提交。原程序及反汇编完整 SHA 已重新离线匹配既有 pins；新增关键机器码随本文件归档，不依赖临时目录存活。

**结论：下一可实现范围是角色6/lv5治愈术，选择自己的一只存活出战宠物槽0/1/2。请求、关系、距离、目标状态和 HP/MP/99 成功路径均有原两端证据；不必再研究全部技能，也不需新网络驱动。** 自疗6lv5的公式、70MP、共享4000ms、满HP仍耗MP、无own9A及未决恢复沿T045/T053/T063/T067复用。本次新增的是“不同actor的目标与结果绑定”，不是重复验证自疗。

这是可实施契约，尚无指定宠物实际施放证据，C04仍部分支持。当前slot2只有skill1/2、maxMP15，即使6lv1静态也要16MP；六宠当前均在口袋。因此当前角色不具备此样本前件。root可选择已经拥有6lv5且MP足够的自有角色后正常召唤；若没有，就把真实样本排为明确前件，不占住整体主线。不能重用旧角色历史状态作为fresh许可，不能改技能/MP/数据库制造可用。

## 选择理由与排除

- 治愈6已有完整即时属性公式与实服自疗证据；仅增加自有目标选择、宠物HP观察、目标生命周期守卫。治疗不要求为实验攻击怪物或制造伤害，满HP也有合法同值HP同步。
- 攻击技能8等还需伤害/命中/目标死亡/掉落链的不同归属与表现，本轮没有证据证明比治疗更快；不因通用98就开放攻击族。
- 现有1/2/3/7的ownpet关系位也可为后续候选，尤其当前slot2已持有2lv1/7MP；但本轮没有追完宠物45效果槽、启动/结束/恢复，不把自用三证套到宠物。若root要优先当前角色可用，这是下一条有限研究，而非本报告已完成范围。
- 首批不含其它玩家或其宠物、口袋宠物、死亡宠物、宠物作为施放者、群疗12、其它技能/等级、自动接近、覆盖/复活、PVP。1–4级静态行虽已有归档，开放它们须独立匹配配置与等级；没有必要为本机制先扩五级。

## 原目标与请求

原client `0041cc33–0041ccf2`依次写98、caster3、skill、target.kind、target.entity。`0041cc82–0041ccc5`显式比较三个自有宠物对象及自己，四种目标都从主人对象取私有uid/character-slot；其它对象走远端身份分支。

固定候选请求11B：

`98 03 06 target_active_slot:u8 owner_entity:u16LE private_uid:u32LE private_character_slot:u8`

- `target_active_slot`仅0..2，是出战位置，不是口袋槽、宠物资源编号或序列号。
- `owner_entity`是当前66角色裸实体ID；它不是宠物自己的独立实体ID。目标由 `(target_kind=active_slot, target_id=owner_entity)`标识。
- 最后5B只能从同一GameClient当前入图私有身份取得；HTTP不得提供owner/entity/identity/raw bytes，SSE/日志/fixture不得暴露真实98。
- `HZC_Request_Use_Skill@080dfee0`提取上述字段；`080dff44–080dff5f`对target0..3调用 `CheckClientInfo(target_entity, uid, character_slot)`；失败可能无99。caster3在`080e007d–080e00ab`调用`XHERO::UseSkill`。
- `XHERO::UseSkill@080b3ae8–080b3b4e`按主人实体×0x1da90、宠物槽×0x554找到目标，检查目标非空、状态不为1、主人同图且连接状态4，然后取宠物CreatureBaseInfo。前置失败直接返回，不保证99。

## 原条件、距离和消耗

`GetBattleRelation@08079d90`：同owner且同kind才是关系0；角色3→同owner的宠物0..2返回关系2（`08079dd2–08079dda`）。不能沿自疗关系0跳过目标检查。

原6的`targetClass/pkTargetClass`均为`t1111110`（T053归档property offset220）；loader先跳过`t`，每个字符变一字节mask。relation2对应第三个数字1。`CallSkill@0807c0f7–0807c10b`检查当前mask；两种PK选择均允许此关系，但不代表其它目标全可用。

通过关系后，依次有：

1. `0807c13a–0807c168`调用目标宠物`chkPrecondSkillToBeApplied@08092040`。目标owner不是连接状态4返回12；目标空或状态1返回7；目标资源运行表`0x825cffc + resource*0x98`的0x80位置位返回5，否则1。外层空/状态1通常已静默拦住。**该资源位的数据库列名与普通可选宠物当前值本轮未映射，不把全部资源都标为可治疗。** 首批以当前正常存活自有宠物提交，服务端保留拒绝权；未知结果维持未确认并同步。
2. `0807c16e–0807c182`要求地图一致；`0807c271`调用`CheckSkillEnabledMap`，角色/宠物路径最终调用`XMAP::IsPossibilityAttack@080bfad0`。这条函数沿两点连线检查地图格记录word+0x1a是否1，有遮挡则false；不是普通寻路是否可达，也不能仅按距离放行。地图/射线不通过为result8。首批不实现自动走近，也不把普通攻击自动导航当技能授权；服务端处理真实射线结果。
3. `0807c27e–0807c2ba`以`xGetTileDistance@08090ee0`对比data.maxTargetDistance。函数返回 `max(abs(x1-x2),abs(y1-y2))`，负坐标返回65535。固定6lv5是**切比雪夫距离≤8（含8）**；不是曼哈顿/欧氏距离。首批只在主人与目标权威静止位置已证且距离≤8时启用；若移动或位置污染，正常停止/恢复位置证明后重新选择，禁止按动画到达时间猜位置。
4. 原施放者预检查与6公式复用T053；MP不足2、共享冷却4、禁止施放6等仍服务器权威。数据固定候选70MP，持续0，共享冷却4000ms。只有通过目标/距离检查才写新的共享冷却并进入公式；公式0仍可能改变冷却，14仍可能扣MP，不能把所有非1都当无消费拒绝。

不扣宠物MP、不扣SP/GP/物品。主人MP由`0807ca02`调用主人SetAsyncSTS(index11)更新，目标HP独立由`0807d01d–0807d059`调用宠物SetAsyncSTS(index10)。数值都由服务器算，网页不推治疗量。

## 回复与确认

|证据|固定目标匹配与边界|
|---|---|
|宠物HP|严格5B `BD slot:u8 0A value:u16LE`，slot=所选0..2；或同slot严格31B BC完整stats中index10。没有owner/事务/serial；须同epoch、owner_pet_context及同一宠物generation|
|主人MP|严格5B `BD 03 0B value:u16LE`，或严格33B BC03的index11。不是目标宠物MP|
|99|8B，packed=`3<<13 \| target_slot<<10 \| owner_entity`、result1、skill6；最后2B仍丢弃/脱敏。只有全局唯一pending才可关联|
|9A|11B，source=`3<<13 \| owner_entity`，target=`target_slot<<13 \| owner_entity`，result/skill/level沿既有parser。此处entity是13位，不套99的10位格式；广播排除施放者，own9A不必也不应成为确认条件|

正常6成功调用顺序为**目标宠物HP BD → 主人MP BD → 本人99 → 排除施放者的9A**。宠物SetAsyncSTS `080931c0–08093291`按宠物maxHP夹取，无“新旧相等不发”的分支，并把5B BD送给宠物owner。同owner目标恰使HP和MP到同一连接；不能推广成他人宠物治疗也在本连接收到HP。满HP沿已证公式最小正量、饱和加法及setter夹取，仍有同值HP，不要求HP增长。

最小确认谓词：`matching99(result1,skill6,caster3,target_slot,owner_entity) AND target_hp_observed AND caster_mp_observed`，三证都须高于发送前RX屏障，属于同client/world/zone/epoch和目标generation。不是把每个自然BD归因为技能；没有事务号，唯一写入/静止及身份绑定共同限定窗口。MP实耗核对在真实证据中比较相邻权威更新并保留自然恢复，不从动画或99.value计算。可复用T456相邻MP扣费工具，但不静默替换自疗旧确认语义。

result2/4/6可沿旧已审拒绝；本次新目标result3/5/7/8/12仅保留raw并按保守未确认处理，直到实现明确纳入各自早退证据/测试。未知0/14、目标失效、部分证据、发送异常/超时均按未确认恢复，不盲重发，不把重登录完整快照倒填旧confirmed。真正无99的静默早退也必须关闭旧窗口后才允许新请求。

## 可复用实现与最小改动

1. `gateway/skill_cast.py`的99/9A parser无需扩宽；增加固定skill6、caster3、own active0..2的受控encoder。`GameClient._send_self_skill_guarded`已有当前zone/identity绑定、写前guard及异常脱敏；按内部closure绑定slot即可复用，不开放通用raw目标。
2. `gateway/skill_intent.py`当前SelfHeal把主人HP/MP合并且target_kind硬编码3，不能只改一处目标数字。新增或明确参数化“主人MP观察”和“指定目标HP观察”两个通道，99严格匹配target_slot/owner_entity，单pending/全技能共享ID及cooldown/锁继续复用。`gateway/self_evasion_session.py`覆写了部分SkillSession入口与观察器，接线须在此共同分派保持，不能绕过已有self_effect写锁。
3. `gateway/pet_control.py`已经严格解析owner BD5/BC31；`OwnerPetSession`/`PetLifecycle`已有generation、stats_current、projection_revision和完整生命周期。从`standalone.observe_owner_pet`成功应用后的before/after钩子观察目标HP；不要再造一份宠物状态，也不要依赖standalone旧宽len BD分支做归属。主人MP继续走现有`observe_skill_stats`。
4. 目标选择应记录 `{active_slot,generation,resource}`并绑定owner_pet_context/entry_generation；锁内及实际zone写guard重验当前记录仍是同一generation、stats完整、存活、位置可靠、技能已学精确level、MP足够、共同业务无未决。HP自然变化不是永久身份改变，不要求整份历史raw_hash恒等（raw_hash也不是serial）。目标53/8E/8F移除替换、角色换代或目标死亡等使窗口失效；即使同slot立刻放新宠也不能吸收旧BD/99。
5. 正常I面板选择6→选择“自己/当前出战宠物”→显示目标名字/等级/HP、主人70MP和共享冷却→确认或本地取消。已发送后只展示权威结果/未决恢复；不得显示取消退款。首批仅6lv5给宠物，不改既有自疗许可。地图点选/快捷键可以以后复用同意图，不需要本次扩所有交互。

建议HTTP只接 `{epoch,request_id,expected:{skill:6,level:5},target:{active_slot,generation,resource}}`；target不含协议owner/entity/私有身份。pending上下文另私有保存owner_entity、当前位置及generation。具体route命名由root公共接口统一。

## 当前配置的最小固定SELECT（仅计划，未执行）

一条有界join核6lv5的data与6的property即可；复用`owned_console_query.run_fixed_query`及现有数字帧，不新增登录/网络驱动。不查账号/存档，不扫全技能，不查学习费（本范围不实现学习）。两个mask使用binary精确等式及长度输出数字；NULL全部转-1，计数要求每键唯一，总结果必须恰好1行。

```sql
SELECT COALESCE(d.skill_index,-1),COALESCE(d.level,-1),COALESCE(d.consumedMp,-1),COALESCE(d.maxTargetDistance,-1),COALESCE(d.targetRange,-1),COALESCE(d.requireSP,-1),COALESCE(d.continuityTime,-1),COALESCE(d.coolTime,-1),COALESCE(p.skillIndex,-1),COALESCE(p.targetRangeClass,-1),COALESCE(p.positiveEffect,-1),COALESCE(p.effectIndex,-1),COALESCE(p.effectingStat,-1),COALESCE(LENGTH(p.targetClass),-1),COALESCE(CAST(p.targetClass AS BINARY)=CAST('t1111110' AS BINARY),-1),COALESCE(LENGTH(p.pkTargetClass),-1),COALESCE(CAST(p.pkTargetClass AS BINARY)=CAST('t1111110' AS BINARY),-1),(SELECT COUNT(*) FROM S_Data.s_SkillData dc WHERE dc.skill_index=6 AND dc.level=5),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=6) FROM S_Data.s_SkillData d JOIN S_Data.s_SkillProperty p ON p.skillIndex=d.skill_index WHERE d.skill_index=6 AND d.level=5 LIMIT 2;
```

冻结候选19数：`[6,5,70,8,0,70,0,4000,6,0,1,0,10,8,1,8,1,1,1]`。当前DB与运行内存仍不同证据；root沿已有运行二进制/配置来源核验，不以旧T056代替本次目标property匹配。若结果漂移，不自动接受新规则或再试施放。目标资源0x80位是尚未命名的源条件，首批不新增盲查全monster表；如果正常目标实际出现相关拒绝，再针对其resource补唯一字段映射/固定SELECT。

## 下一实施与有限验收

- 可立即按上面范围实现codec、目标身份/生命周期、分actor三证与正常UI；无需继续通读所有技能。离线有意义的检查是：错slot/旧generation/换宠、主人HP不能代宠物HP、宠物MP不能代主人MP、同值目标HP可确认、无own9A可确认、部分后重登零重发、去重及写前目标替换零98。
- 实际只需root在正常已授权会话取得fresh6lv5/MP≥70和一只存活出战宠物，站定无战斗后确认/取消各一条，一次施放核宠物HP/主人MP/匹配99，正常退出/重登核完整资产与目标状态；可以满HP，不必额外制造伤害。重登HP/MP允许自然恢复，不能把恢复数值差异误判回滚或倒填ACK。
- 新目标真实成功、距离/遮挡/目标状态拒绝、未决切点及原Windows目标表现仍为验收欠项，不能因实现完成标完整验收。本轮不申请额外权限，不操作实服，报告交付即停止研究。

## 离线证据与复验

重新核对原PE/ELF/ASM整文件SHA；阅读上文有限函数与既有T045/T053/T692归档、当前skill/pet实现。11个机器码窗口共1477B逐VA及SHA匹配；另用既有`skill_alarm/skill_broadcast/parse_pet_control`离线核对三个槽的合成99/9A/BD，目标kind/id/index均匹配（合成owner_entity22，不含身份、未发送）。未运行全默认测试、未重新验证已通过自疗业务、没有独有var。下面机器码从同SHA原件用`tools/research_inventory.virtual_read`直接提取；可以用相同helper对照VA和hex，不需要执行原程序。客户端/服务端原表证据复用已归档报告，不拷贝整张表。

<!-- T709-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "server_asm": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea"
  },
  "existing_evidence": [
    "docs/research/skill-basics.md",
    "docs/research/selfheal-confirmation.md",
    "docs/evidence/t692-skill-family.json"
  ],
  "anchors": [
    {
      "source": "client",
      "va": "0x41cc68",
      "end_exclusive": "0x41cced",
      "label": "target kind/entity and own three pet identity selection",
      "hex": "8b462c508d4c2410e84b4903008b4628508d4c2410e85e4903008d8f685600003bf174398d97605800003bf2742f8d87585a00003bf074253bf774218b86d8000000508d4c2410e84c4903008a8edc000000884c24088b54240852eb1f8b87d8000000508d4c2410e82b4903008a87dc000000884424088b4c2408518d4c2410e8d3480300",
      "sha256": "ad155ea0eec36d92b25a597829e5185e3119e45f9be123b234ef1188fa93bf60"
    },
    {
      "source": "server",
      "va": "0x80b3ae8",
      "end_exclusive": "0x80b3b53",
      "label": "hero use skill validates selected owner pet",
      "hex": "0fb7c73b05240410097ded69d090da01000fb6c169c0540500000315dc0510098945d001d080b8840200000074ca80b8ae0200000174c18b45080fb78a88000000663b481c75b1807a010475ab8b4dd08d45d8894424048d841180020000890424e8a2e4fdffe9ddfeffff",
      "sha256": "1e294989db1361481d37ac9bc57423c6d1604d93121f629e0d3ef1a850eae240"
    },
    {
      "source": "server",
      "va": "0x8079d90",
      "end_exclusive": "0x8079e02",
      "label": "own pet relation is 2 not self relation 0",
      "hex": "55b90700000089e583ec280fb655148975f80fb6450c897dfc0fb77518895df40fb77d1080fa0477246639fe0f94c384db752d3c04743180fa04742c84db6690743031c980fa030f95c183c1018b5df489c88b75f88b7dfc89ec5dc38d74260030c938c275cdebe5b9060000008d7600ebdb",
      "sha256": "4c7637cd52cc7a5173b5fb41b33d768d0f574f5b78abe17eb004c90a5c6fd166"
    },
    {
      "source": "server",
      "va": "0x8092040",
      "end_exclusive": "0x809208e",
      "label": "target pet preconditions and resource 0x80 bit",
      "hex": "55ba0c00000089e58b4d088b81b404000080780104752a80790400742880792e0174220fb7411269c0980000000fb680fccf250883e0803c0119d283e2fc83c2055d89d0c35dba0700000089d0c3",
      "sha256": "c08cf5a06d6ca0bdf7abd5f172b61ff667f45da3cc4f1976d0d4b4813799eb34"
    },
    {
      "source": "server",
      "va": "0x807c13a",
      "end_exclusive": "0x807c182",
      "label": "target condition and same map",
      "hex": "0fb7956eeeffff698570eeffff5405000069d290da01000315dc0510098d841080020000890424e8da5e01003c010f8534fdffff0fb785dcfeffff66398564ffffff0f8499000000",
      "sha256": "70bb0fe81471b6614f9518326c05e1acc3471b66e4ae639f8f34c597e0441f6c"
    },
    {
      "source": "server",
      "va": "0x807c271",
      "end_exclusive": "0x807c2c0",
      "label": "map check then distance comparison",
      "hex": "e84ae5ffff84c00f8404ffffff8b85d8feffff0fb65dc88944240c8b85d4feffff894424088b8560ffffff894424048b855cffffff890424e8324c0100660fb6d3be030000006639d00f87e7f9ffff",
      "sha256": "a264ed2b58668e8e3623ce24e1863e830edecd03527d9631a2c009cbb826729d"
    },
    {
      "source": "server",
      "va": "0x8090ee0",
      "end_exclusive": "0x8090f38",
      "label": "Chebyshev tile distance",
      "hex": "5589e5538b45088b4d0c8b55108b5d1485c0783c85c9783885d2783485db6690782e29c289d0c1f81f31c26629c289d829c889c1c1f91f31c86629c889c10fb7c26639ca770f5b0fb7c15dc38d742600b8ffff00005b5dc3",
      "sha256": "cab5766e5239bc475c750d90855fd683e0d90813ca28b2f840acf819450f86af"
    },
    {
      "source": "server",
      "va": "0x807d01d",
      "end_exclusive": "0x807d05e",
      "label": "positive stat dispatch to selected pet",
      "hex": "0fb7c289f2894424080fb6c20fb7956eeeffff89442404698570eeffff5405000069d290da01000315dc0510098d841080020000890424e867610100e99ffbffff",
      "sha256": "6a8681c91d65cf0001cc0432fbc002af9b4f48609a953d88febd4aac019f69ff"
    },
    {
      "source": "server",
      "va": "0x80931c0",
      "end_exclusive": "0x8093293",
      "label": "pet HP clamp and unconditional owner BD5",
      "hex": "5589e583ec180fb6450c8975f80fb77510897dfc8b7d08895df43c0a0f84a20000003c0b0f84860000000fb6d86689745f62c7042480e92408e892950300c7442404bd000000c7042480e92408e8be9503000fb64711c7042480e9240889442404e8aa950300895c2404c7042480e92408e89a9503000fb7c689442404c7042480e92408e817a203008b5df4c7450c80e924088b87b40400008b75f88b7dfc0fb7400289450889ec5de95215050066900fb7577c6639d60f866dffffff89d6e966ffffff0fb7577a6639d60f8659ffffffebea",
      "sha256": "4e465c375d4dc94f4e2d72a8542b68b358d09329baab594672fb6519d2a12688"
    },
    {
      "source": "server",
      "va": "0x807a820",
      "end_exclusive": "0x807a867",
      "label": "map condition calls line test",
      "hex": "0fb6c28b15dc051009894424100fb6c18944240c0fb645ec894424080fb645f0894424040fb745ea69c090da01008b84106cda0100890424e87352040084c00f95c00fb6c0eba6",
      "sha256": "4526fc60d0e9d55db9f58f50c63e282ca07df41745bf76e8f67188dfebf222e0"
    },
    {
      "source": "server",
      "va": "0x80bfad0",
      "end_exclusive": "0x80bfc9b",
      "label": "line test checks map tile word 1",
      "hex": "5589e557565383ec188b55148b450c0fb65d188955dc0fb64ddc89c28945e40fb6451038ca8845e30f84620100000fb6c20fb6f929c70fb645e30fb6f329c60fb645e438ca8845eb0f87a00000000fb645e338d80f87a900000039f70f8fad00000057db0424893424db042483c40485f6def9786ad97df2660fb6c8660fb67deb31db0fb745f2b40c668945f08d760053db042483c404d8c9d96df0db5decd96df28b45ec01f8663dff0077286681f9ff0077210fb7c00fb7d18d0440c1e00a8d14528d14908b450866837c021a010f84ea00000083c30183c10139de7db1ddd8b80100000083c4185b5e5f5dc30fb645e3f7df0fb655dc38d88855eb0f8657fffffff7de89d839f70f8e53ffffff56db0424893c24db042483c40485ffdef978bdd97df2660fb6f0660fb64deb31db0fb745f2b40c668945f08db60000000053db042483c404d8c9d96df0db5decd96df28b45ec01f06681f9ff007723663dff00771d0fb7d00fb7c18d0440c1e00a8d14528d14908b450866837c021a01743e83c30183c10139df7db5e94fffffff38d80f8596feffff0fb645e30fb6d28d1452c1e20a8d04408d04828b550866837c101a010f95c00fb6c0e927ffffffddd883c41831c05b5e5f5dc3",
      "sha256": "444523018d5dc0d4d2f7253c63fa2bd113e42c67884256828a0abe56df7a3736"
    }
  ]
}
```
