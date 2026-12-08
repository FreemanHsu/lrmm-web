# T820 · actual03失败报告的有限独立只读审查

2026-12-09，按root明确授权，只读审查`var/t810-map114-actual03`，只写本记录及`var/t820-review/`。未改共享driver/verifier、原report、快照、原包或截图；未重跑游戏/API/SQL/Chrome/网络/进程/凭据操作。复用`verify_map113_live`的source、current、assets、differences、writes、GATES114、map_entry和decode_update，并用既有pet_entry/parse_pet_control重算原67/BC/BD。不是另一套实服驱动，也未造observed成功报告。

## 可据现证有限接受

实际source提交`9a13c027c67374ea25006db728f348f59480e91a`，245个完整source指纹通过当前文件/记录提交精确校验。原report SHA `8b5e79277022405eb5eb6f27376b729d8a7d7dfc95a80df1e9c36afa71bae56c`；原包SHA `0025f68b0fde9ed0dfbaefb0b11809a055bd83c30af37bb0c493455b0a5f0e39`，288行。请求**12个HTTP**全部200：8 move，login/select/resync/logout各1。早期消息中13是审查者口误，实际脚本按12严格断言。

| 原记录 | epoch/地图/实际坐标 | 已有权威证据 |
|---|---|---|
| fresh_assets | 435 / 113 / [210,90] | 新登录/自有角色选择、66、完整8宠/资产 |
| entered_114 | 436 / 114 / [31,199] | 113 attr152真实格、B0、新跨zone握手、66落原layer范围 |
| move_6及刷新前后 | 436 / 114 / 实际目标[37,199] | 主人75、三宠76、当前request_id/generation，刷新零POST及transport/epoch/latest/write不变 |
| recovered_assets | 437 / 114 / [37,199] | 唯一显式resync、仅64/69、完整close、新66与实际移动终点一致 |
| **原failed_current** | 438 / 113 / [224,59] | 114 attr101真实格、B0、新跨zone握手、新66落原layer范围、完整返回state |
| terminal_state | 439 / offline | 普通logout、complete close、零zone连接，无额外业务写 |

8个整队请求均与时间窗内唯一主人75及三宠76绑定（共8/24包）；六个普通移动还与原plan/reply/request_id/generation/目标及实际cell/deadline对应。两个门均按实际源metadata+bbox和原目的layer核验，返回门直接引用**已存在的failed_current.transition及transitions**，不向report补最后transition。113接近5步、114内侧1步、返回2步；fresh至failed_current约14.2715秒，低于既有分段/总预算。

两向是20167↔20168跨zone：实际`new_zone_connection=true`，transport handoff的from/to port、接收/认证/完成时序及zone连接增量一致，门期间64/69/72/66/B0分别增1。T813普通核验器原`delta64==0`是假定同zone门，仅历史113符合；本次按真实跨zone握手核验，未硬套或暗改共享verifier。显式resync仍严格只有64/69。

12个在线原快照均通过完整当前状态和相对fresh全资产检查。额外逐原67及后续BC/BD重算每个快照8宠，96次身份/14项stats对照全部相等。最终`failed_current`相对fresh仅九时效项递减：3装备各12秒，6口袋各14秒，均在实际14.2715秒+3秒核验余量内；金钱、经验、宠身份/位置域之外的完整资产、技能、任务、初始44、合成技巧等投影字段相等。恢复前后完整差异与原report摘要也相等。

据此可有限接受**本轮113→114、普通整队内侧移动、刷新无重放、显式恢复、实际返回113、后续完整资产与正常退出**。此结论来自原失败报告的独立审查，不等于驱动全部预定验收步骤完成。

## 失败解释与必须保留的限制

原`status=failed`及`Pet vitals decreased; stop for root review`保持不变。driver在新图`self.check(after)`之后才append transition、截返回图和写final_assets；本轮这些后续步骤没有发生。抛错所用的瞬时state未保存，不能声称精确重建其字段或把后来的failed_current改叫final_assets。

原包直接显示四次入图67的活动宠0 HP/MP均41289/334，随后首个绝对BD给41301/346；宠1/2 MP712随后731。返回438这四个BD分别在对应67后44.42、45.80、46.36、47.12ms到达，最终原failed_current已与这些BD一致。其余entry的延迟范围约40.85–61.17ms。该重复时序与“完整列表已到，但后续stats尚未到时严格比较fresh会误停”的解释一致；因为抛错瞬时state缺失，应称**强支持的时序解释**，不能把推断改称直接捕获。

另有独立资产语义边界：move_4宠0已41313/358，宠1/2 MP750；进入114后回到fresh的41301/346和731，原包也呈现这次重入基线。更晚的435/436 BD还有进一步回复。最终相对fresh没有额外损失，不证明**所有途中自然回复增量跨zone/恢复持久保留**；不能把这些下降一概写成自然回复单调不变，也不据此臆造Windows/服务器故障原因。

仍未验/不可补造：返回113截图、原driver最终final_assets标签与末次transition append、成功终态及`source_hashes_stable`完成标记、抛错瞬间state、长时/SQL或崩溃耐久、Windows对照、114战斗/NPC/完整地图。原四张114截图仅核文件存在/hash；root另行目检，本文不替root声明视觉通过。仅按本次已核原包闭环收束，不因driver时序假定重跑整路。

## 复现与归档

```sh
.venv/bin/python -B var/t820-review/review.py > var/t820-review/review-02.json
```

脚本固定原report完整SHA，拒绝不同/被改动输入；结果状态为`limited_independent_review_of_failed_actual03`，明确携带`original_status=failed`和限制。复用source检查，因此相关源码/生成资源若未来改变，需保存明确提交及原245项生成资源以精确复现，不允许忽略source集合或hash。

已运行`review-01.json`，检查通过；Python AST与本记录`git diff --check`通过。`var/t820-review/archive-manifest.json`列复现脚本及结果的大小/SHA。root归档时一并保留原actual03 report/packets/四张截图、source提交与必要生成资源、此复现脚本/结果。没有改造成功fixture、没有重复驱动或新实服运行。交付后停止，由root统一接入可用覆盖与验收欠项队列。
