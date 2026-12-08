# T813 · 复用地图实服离线证据核验

2026-12-09，主库 `86fc0a8` 分派后共享集成进行中。只修改 `tools/verify_map113_live.py` 与本记录；没有提交、游戏/API/SQL/Chrome/网络/进程/公共缓存操作。复用 T799 actual03、T810 的 MODES/GATES114、T803 原 gate/layer 依据。没有构造或声称任何114实服成功结果。

## 有限交付

原核验器默认保留 T799 actual03 精确路径：410/111→411/113→412/113→413/111，16 move、两次出口、恢复[127,220]、返回[173,26]及414正常offline。新增 `--map114` 复用同一检查流程：只允许fresh111/113，经113→114、114恢复、114→113，epoch均按本次fresh相对推进，坐标来自新66并严格落在T803原目的layer；没有写死未来epoch或随机落点。

每个move HTTP与按顺序记录的快照、原75/76及当前generation/request_id/target绑定，包括出口前整队反馈。所有原包证明须属于完整archive；每个当前角色的原包时间、cell/target/deadline与快照对应，75/76数量不能藏额外移动。门要求源metadata属性与bbox同时匹配，当前transition、B0/B1、66/69、相对epoch/retry和目的layer均检查。111起步114流程会两次出现`entered_113`（初入和返回），按事件顺序核验，其他快照不可重名。

核验完整HTTP路径/200结果/数量、总120 move/1500秒及40/64/4/12分段上限（113模式保持原预算）；刷新要求零POST标记、epoch/transport/latest/写计数不变；唯一resync位于内侧移动后，只允许64/69，恢复66位置必须等于刷新前实际移动目标；最终普通logout须完整offline、零zone连接和正常close。POST零重放结论依赖已冻结驱动的完整请求guard及报告，没有伪称原接收包能证明HTTP写入。

完整资产在每个在线快照相对fresh检查，并单列往返/恢复差异。允许的变化仅为有界时效递减及活动宠/玩家HP、MP不下降且不超上限；宠装备时效也逐项检查。金钱、经验、背包/装备/宠身份、技能、任务、初始44、合成技巧等任何其他差异均停止；报告内差异摘要还须等于完整快照重算结果。

输出只标有限普通路线/移动/刷新/恢复/资产核验。截图检查存在及hash，视觉审查仍由root完成；不声称Windows、SQL耐久、NPC业务/113NPC、战斗或整图完整验收。

## 完整source与历史兼容

source集合不可删项：T799集合以已归档原report完整SHA锚定（实际239项，并非固定假定233）；114集合与当前共享driver的完整source集合相等。所有文件整文件SHA精确匹配当前文件、显式`--source-root`归档或`git show report.source_commit:path`。114已跟踪源码还必须与明确的完整40位提交对象相等，未冻结修改拒绝。生成缓存只接受既有明确资源范围且仍核完整SHA，不能用忽略source或仅比较已知子集代替。

root明确授权后，历史9个生成文件候选存于`var/t813-review/source-cache`，绝不改web：8个world文件只把当前唯一manifest SHA恢复成历史SHA；npc-assets.js取`var/t809-assets/before/npc-assets.js`。每个候选均匹配actual03原report的完整文件SHA后才写入，恢复方式/hash在`var/t813-review/source-restoration.json`。这不是当前资源hash，也不是新的实服前像。其他已变化源码按原提交对象匹配。该缓存及恢复清单应随必要材料归档，避免清理时丢失。

## 已执行核验与复跑

历史真实actual03通过：239 source、346 raw rows、16移动、两出口、21个在线快照、全部整队原75/76、原资产差异与414退出。结果`var/t813-historical-verification-02.json`；之前01是增加额外一致性检查前的同历史通过结果，以02为准。

20个内存损坏反例全部拒绝：未观测成功、synthetic、额外/拒绝HTTP、刷新重放、恢复业务写/错epoch、缺76、伪造proof、旧generation、错误落点/门属性、金钱异常、时效超界、宠生命下降、不完整close、缺快照、source漏项/改hash，以及113报告冒充114。测试只深拷贝历史实档，不输出改造的成功报告；`var/t813-review/check_corruptions.py`及`corruptions.json`保留复跑材料。Python AST与限定文件`git diff --check`通过。没有114成功fixture，不替代root真实流程。

```sh
# 输出必须不存在；可换新的 var 文件名。
.venv/bin/python -B tools/verify_map113_live.py \
  --input var/t799-map113-actual03 \
  --source-root var/t813-review/source-cache \
  --output var/t813-historical-verification-03.json
.venv/bin/python -B var/t813-review/check_corruptions.py

# 只在root完成冻结提交、真实114流程和原证据归档后执行。
.venv/bin/python -B tools/verify_map113_live.py --map114 \
  --input var/t810-map114-actual01 \
  --output var/t810-map114-root-verification-01.json
```

root审阅重点：新报告必须observed成功、tracked source全部属于报告明确提交；起点使用本轮fresh；三个/两个实际门按起点推导，不把恢复当门；所有自然变化边界、不明差异和失败报告保留。任一缺证会拒绝且不写成功输出。当前driver字段已足够完成上述离线核验，没有要求另造脚本/补造数据。本任务无独立分支/worktree，交付后停止，由root集成、执行实际流程和里程碑归档。
