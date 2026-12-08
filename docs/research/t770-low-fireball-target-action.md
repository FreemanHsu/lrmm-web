# T770 · 低级火球目标action4有限核查

2026-12-09，基线cab4166。状态：研究完成，待root验收；不是低级实服/原Windows验收。仅只读原PE、INA/AN、现有导出及源码；新增本报告、只读probe和自有var，更新自身任务。未修改生产文件、共享缓存/配置，未启动原程序、连接实服或创建树/提交。

## 可直接实施的结论

**现有419素材已经完整导出action4，不需要重建图集。** `build_gameplay_assets.py`导出所有action0..5；`gameplay-ui.js:sprite`只允许外部pose.action2才是当前接线缺口。上述两文件、现有gameplay-assets.js及419.png与cab4166无diff，不依赖root未提交接线。

419（雪地狮）→原monster.sct sprite537→mh537：action4含8方向、每方向12步、每步50ms，完整600ms；基础INA frame序列21×3、22×3、23×3、24×3。原stride26/banks5、direction_offsets=[1,0,1,0,1,0,1,0]，由现resolve映射后实际源帧47–50或99–102，并按方向镜像。probe逐项核对96个导出步的帧、镜像、锚点、尺寸与图集RGBA像素；全部等于固定原AN经现普通RGB555解码得到的内容。没有缺帧，也无需把5级action2的13步/650ms套过来。

12步所有五事件字段均为-1、启用层0/flags32，**该419 action4没有action2 step0那条音效10依赖**。粒子87仍由低级效果模块播放。原普通AN有自己的两字节payload头，不是效果资源的0x7531 marker；probe按现普通decoder处理，不改产品解码。

现包33个资源均有action4:0（4–26步），这只是目录覆盖清单。本次只对419做原INA/AN与像素核对；不能据此将全部怪物、NPC、宠物或统一600ms标完整支持。允许下一小实施先限定419，其他目标继续粒子/caster部分支持。

## 原state4节奏、结束与仲裁

PE固定SHA核验；monster两张vtable 51ba88/51bb90的+0c均为416b90、+28均为416a70。probe保留三个有界原代码窗口及hash，不扩到全战斗系统。

- `436531–436589`：目标效果posture2在创建时要求state4。怪物类分支先拒绝state5和8；其它相关类分支也拒绝state5。不是99刚确认就受击，应在命中槽实际创建时启动（1–2级slot2、3–4级slot1）。飞行posture0不动目标姿态。
- `416a70–416b1c`：setter先将timer阈值+44置2、方向+46取当前+8e。请求4而当前2时直接返回，不切到4；当前4再次请求4会清step+3e和timer+42，重新开始。请求2而当前4时可立刻切2并重置计时。不能在攻击结束后把此前拒绝的受击排队补播。
- `416b90–416c81`：action取state，方向每次timer取当前方向；每真实25ms阶段timer+1，到2读当前步事件、step+1。**只有step达到完整INA步数12时**，state2..4通过虚表setter(0)回state0并清step/timer。419的step11应完整显示50ms，600ms结束；不能复用粒子“到最后索引立即归零complete”的550ms逻辑，也不能循环600ms clip。
- state5独立走action5，结束时钳在最后一步，不会回0。setter本身不负责拒绝5→4，所以死亡防覆盖必须保留效果入口/网页权威死亡守卫，不能仅依赖pose分支。普通受击结束不会恢复之前state1，原代码明确回0；网页应释放自己的pose，不篡改服务端位置/运动或强制停步。

实际首个timer阶段相对于同tick槽创建的相位仍复用T766限制，未做Windows逐帧；上述600ms是24个有效timer阶段，不是墙钟定时承诺。移动、重复命中、死亡穿插和高等级效果同时存在时的真实窗口尚未实测，不泛化为全动作仲裁完成。

## 最小接口建议（供root实现，不在本任务改代码）

1. 保留当前live confirmed/raw1/MP+success、原target三字段、epoch/world/stream、真实actor引用、非prior和请求去重门禁。binding针对419附加`targetAction4Steps:12`与当前可见动作/死亡信息；不要把API开放成任意action。
2. 命中槽创建时，若同代目标存活且当前动作不是2/5，记录独立目标pose `{action:4, step:0, ticks:0}`；若2则此次不创建pose。root可复用现`gameplay.action(key, actor.action)`取得普通攻击显示层信息，但现450ms攻击启发不是完整原state2生命周期，必须明示为网页有限仲裁；不能称全原状态模型等价。已在播4遇到新2或权威死亡须撤pose，不能待2结束再恢复旧4。
3. 建议网页明确选择：命中创建阶段记录`createdLogicTick`并呈现step0/ticks0；该阶段不再消耗新pose的timer，从下一个实际新logicTick开始计数。沿T768实际单调logicTick每次只推进一个25ms阶段，同/旧号忽略，跳号不追补。第2个后续阶段进入step1，第22个进入step11，第24个清pose回正常展示；方向取绑定actor当前方向。这是可验收的网页相位选择，原Windows创建同tick是否已有一次actor timer仍未证实，不能声称该起始相位精确等价。目标pose必须独立于粒子列表：3–4级命中粒子350ms结束，目标受击仍需600ms；1–2级粒子750ms结束时目标pose已结束。不能用active slot存活条件截断/延长pose。
4. `targetPose(binding)`仅返回仍同对象/同代的action4当前步。GameplayUI可有限接纳action4覆盖，仍严格验证所选方向clip和step；status1、普通攻击action2须优先。不要改变旧action2覆写的高等级/治愈行为。释放/取消只影响展示，不写actor.action、HP、receipt或网络事件。
5. 首批离线检查足够聚焦：命中时才触发；24阶段/12步含末步；350ms粒子结束后pose仍活；state2拒绝且不补播；中途攻击/死亡/换代清理；同tick幂等和历史快照不播。低风险素材已复核，不需要为此重跑已验经济/最高级全套。完整原移动仲裁、其它资源/真实低级施放仍保留欠项。

## 复现、hash与限制

运行（只向调用方stdout输出；所有源和共享缓存均只读）：

```sh
mkdir -p var/t770-research
.venv/bin/python -B tools/research_low_fireball_target_action.py > var/t770-research/source.json
```

通过：4原文件固定SHA、两现缓存固定SHA、固定asm、三有界PE窗口与两vtable、原419映射、96步引用/时长/镜像/锚点/逐像素相等、12步事件全无。source.json 25448 bytes，SHA256 `ccad40c8237884f1f7de33820876dd52f348cd8b6899ab105c98b88d40c404be`；probe SHA256 `d102d109a42953e5f94915c0e9cf1116545bf7bf84da8eaf732afda84801201a`。

主要输入hash：

|文件|SHA256|
|---|---|
|MixMaster.exe|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|monster.sct|accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820|
|mh537.ina|a3e54ee7ace7fa5e38d2f9380e2a961c6ccf9d3caba4df792fdc1eabe87131e7|
|mh537.an|49817f78ae4012acc652ab39b6175e50250a8bbcb1b0176918f59155323f4e35|
|web/gameplay-assets.js|2a1847df46d3e555871fa0189aa57fcd259260795dd53d2670d1b6fa7694e057|
|web/gameplay/419.png|b2dd66b8199ac1994314f65e6468f8d3843c27aa44b99874552a68210ef7c744|

首轮系统Python无Pillow，改用仓库既有.venv；第二轮研究工具误把效果marker假设施加给普通AN，按现decoder修正后通过。没有安装依赖或改变生产代码，这两次不是产品缺陷。输出可由固定输入和probe完全重建，var无唯一未保存成果；无分支/worktree/连接/进程遗留。完成后停止，不扩研其它资源或全技能。
