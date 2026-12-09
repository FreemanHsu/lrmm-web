# T954 · 既有有限实服工具增加技能10模式

状态：离线工具与专项验证完成，待root审查；本任务没有真实游戏行为。基线`aeeb81b3b10c23f610f368576532b6859b0bd267`，独占分支`codex/t954-bind-live-mode`、工作树`/Users/jun/.codex/worktrees/t954/lrmm-web`。只改两个既有browser文件、对应两份unit及本记录；验证副本仅`var/t954`。未改gateway/web/共享缓存/配置/凭据，未联网、调用API、启动Chrome、控制进程、执行SQL、push或清理。

已读适用祖先AGENTS（空）、CURRENT、CONTRACTS当前索引、T953任务、T949研究及已核配置`docs/evidence/t949-bind-configuration/profiles.json`。以当前六项group2勘误覆盖旧四项清单；现9的actual07唯一真实施放与独立恢复保留，不重放。其XP保护停止是预期root审核边界，不改写为driver全通过。

## 固定模式与分段

`tests/browser/test_owner_weaken_live.py`新增`--skill {9,10}`，默认9。既有函数入口默认9、`PATHS`、9的菜单1/3/22、ownerWeakenUI及输出前缀保持。10显式选择`owner_bind_capability`、`ownerBindUI`、`owner-bind-*`、`/api/skill/owner-bind`及`kind=owner_bind`；输出目录必须是根`var/t954-bind-actual*`下的全新目录。类型不是int或值不是9/10均拒绝，不能回退9。

同一Flow复用普通UI预览/取消、一次请求预留、收据、发送预算、资产检查、恢复及重登：

- fresh未学10完整前像：若不在057，最多一次普通8593槽1回城；实际目的地不是057即停止，不绕路重试。fresh057直接用当前入场，零回城。
- NPC256当前实例，路径1→3→23，正常202确认学习70000GP/0SP；49必须是10，46/BE/A7和当前修订必须核同。
- 普通5SP分配仅接受当前10lv0/allocated0，46/47证明10lv1/allocated5；不操作既有9。
- `--skill 10 --stop-after allocation`在分配后走既有恢复/重登并退出，零施放。若守卫因跨entry宠vital等停止，仍是停止，需root独立审查，不能称完整恢复通过。
- 后续`--skill 10 --prepared-cast`必须重新fresh核完整唯一10lv1/allocated5，禁止回城、学习、分配。`--stationary-only`仍仅prepared使用，最多30秒等待当前静止主人及范围内静止怪，零接近/施放前resync。不能把旧003/[35,163]当新目标。
- 施放保持单次正常UI确认、精确10请求、一次98预算及同epoch匹配99(1)+相邻40MP双证。不读99尾为伤害，不造发送包或成功proof；原RX捕获过滤边界不变。0/14/未知/冲突/缺证停止且不重发。

未调整有界移动、静止目标规则、观察窗口或恢复次数；没有新增自动resync循环。root可按当前真实状态选择分段，本文不授予代理实服操作权。

## 资产边界

`owner_weaken_assets.check(..., skill=9)`新增严格9/10选择；累计expected只添加所选技能及对应70000GP/5SP，普通8593仅凭returned阶段减一。原六项group2任一精确满级：1lv7、2lv7、3lv5、5lv7、7lv5、27lv3。prepared不能带returned/learned/allocated；未学、已学0级、已学1级三种前像不能混用。

原全数量/归属、所有其它技能（包含9）、GP/SP、宠原始身份及装备、时效/新鲜67、HP/MP、XP守卫保持。`reviewed_assets`没有改动：只沿已有严格时效与同次精确40MP规则；XP差异仍safe=false，跨entry宠vital仍必须停止root审。未容忍删9、改9等级/分点，也未自动认可战斗经验。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p 'test_owner_weaken*py'`：100项通过（原87项保留，新增13项）。覆盖严格模式类型、10与9能力/候选/49/47/99/kind隔离、一次请求与错误路径拒绝、正常10 UI、非057一次卷轴、1/3/23分配后零施放、prepared前像及禁止经济重放、六项前置、9及全资产保护、XP/vital/时效拒绝。模拟UI流程用Mock且收据为合成包，不属于实服验证。资产测试只读已有actual539存档并明确合成新变化，不把历史当当前前像。

`python3 -B tests/browser/test_owner_weaken_live.py --help`离线成功，列出新参数；`git diff --check`通过。日志：`var/t954/owner-weaken-unit.log`、`var/t954/live-driver-help.txt`。最初创建日志目录受文件沙箱限制，按本任务独占目录授权重试后成功；此前没有执行测试或写入日志，不涉及产品失败。

完成最小提交后停止待root审，无push。真实10学习、分配、施放、保存与恢复结果尚待root独立取得；本任务不宣称其通过，也不修复现有宠HP/MP恢复问题。

## root集成与首次实际回城

703a35ce经审查顺序集成3a6261a5。actual01 fresh576003→577057的唯一普通8593完整85/B0/66/68收据成立，槽1×95→94；GP4169154835、SP85、19项技能与全部其它保护资产相同。宠0HP10516→10526跨入图触发守卫，原stopped状态保留，正常offline578；没有10学习、分配或施放。root独立核原包SHA与代码指纹，见evidence/t954-bind-actual01/root-review.json。自然HP变化不等于宠保存修复。

继续已有driver增加`--no-return`：非prepared必须fresh057，先于资产/移动检查拒绝其它地图，绝不再消耗回城卷轴；057沿原正常学习分配流程。47项driver/资产检查通过。初次新测试用历史地图collision前像导致旧complete检查先拒绝，原失败日志保留；将明确地图禁令提前，验证003及111零业务并保留057正向流程，未放宽资产检查。三份日志随本次证据归档。下一次必须fresh057并使用该标志，不能重放返回或技能9。

actual02 sourcea6aea1ff：fresh579057，普通菜单学习10仅一次49/46/BE/A7，GP4169154835→4169084835；普通分配46/47仅一次，SP85→80、10lv1 allocated5。卷轴94、既有9及其它全保护资产保持。恢复580仍匹配，但宠0HP10546→10556、宠1/2MP750→731触发原守卫，原停止保留；正常offline581，租约02释放。root重跑纯收据核对并核SHA及全资产报告，仅接受学习/分配与该次恢复的保护资产；不是完整宠保存通过，尚无10施放。后续只能prepared10，不重学/分配/回城。

actual03/04 fresh确认10已保存；057→003和两段当前目标接近后分别因宠vital停止，零98。actual05取消预览截图后目标移动，前置选择拒绝，零业务。证据及一次编排断言导致04继续沿root lease03执行的记录均保留；同一root授权目的，无其它执行者。后续编排依赖必须明确失败停止。

驱动取消预览后现重新读取并选择当前目标，必要时最多10秒纯观察，不能沿用已取消身份/MP；仍保留完整资产、发送预算、freshUI preview和唯一一次确认。48项相关检查通过，专项验证取消后新实例被重新选择，未增加移动/经济重放。

actual06 sourceb19ba5c3、fresh590003/[30,171]，唯一正常10lv1目标4:51/resource2/generation3 POST/98，MP915→875、99(1)、同目标死亡6E；三项B6各+300。原XP守卫停止保留，root独立纯收据/全资产/原包核对有限接受，不重施放。独立零业务fresh592/恢复593/正常offline594，全保护资产（除精确同次B6）与fresh67经验字节核同；原fresh时效边界通过，不掩盖宠vital欠项。详actual06与cast-observe01根审。T954树已验补丁703a35ce→3a6261a5，bundle及2个独有var归档后清理。
