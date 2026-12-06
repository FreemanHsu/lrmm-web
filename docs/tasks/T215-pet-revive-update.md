# T215 — 单只 A4 宠物复活归约与状态别名修正

2026-12-07。root 初始分派基线 `48d38eb`，随后明确在 T212 完成并正常退出后给出可写信号，注明当时 HEAD `a0733cf`。本任务未调用 Git 核实或操作版本。T212 进行期间只读研究；之后仅修改 root 批准的文件。root 独占的 NPC policy 改动不属于本任务。

交付为有限生产代码、静态证据及离线检查，待 root 独审、集成和部署；不是实服复活或召唤验收。没有网络、HTTP、SQL、console、Chrome、账号配置、服务进程、缓存构建、旧项目修改或真实宠物操作。测试中的 API 调用是直接调用真实 Python 方法，transport 为内存 mock。

## 实现与公开行为

- `parse_pet_control` 接受严格两字节 `A4 pocket:u8`，槽仅0..19，返回 `{opcode:164, kind:'pocket_revived', pocket_slot}`。不增加9F/C7编码或请求。
- `PetView.revived()` 只接受当前 storage1、variant1。按原版复制 `stats[12/13]→stats[10/11]`，更新 hp 和 variant0；若已有派生 status，则同步为0。后者来自已经证实的状态字节别名，不是构造一条6E。
- 不要求旧HP为0，旧HP/MP已经等于max也适用。max为0仍按收到的值复制；它不会绕过后续召唤hp>0门禁。装备槽未知不影响这一已证状态更新，但后续8F转换及主动召唤的三装备槽限制保持。
- A4保留完整 origin、原record/hash、当前容器generation、stats_current、位置、装备、synergy及其它字段；projection revision加1、provenance为`revive`。它不创建完整67、不升级属性屏障、不创建出战actor、不确认召唤或复活请求、不证明扣款或保存。
- `PetLifecycle.apply` 仅对当前口袋记录归约。空源、源已移除/转出、仅active/retired、非variant1、fresh重复A4均ValueError且原子零变更；既有过期epoch或sequence规则仍先忽略。成功后总revision和last_sequence推进，next_generation不变。
- `standalone.py`只在既有主人宠物opcode路由增加A4。既有OwnerPetSession完成上下文、初始完整屏障、候选状态提交、公开world.pets及owner_pets SSE；没有修改该适配器或PetSnapshot。A4事件不带actors_added/removed或pending取消成员，也不交给CorePickup作为67证据。
- 6E主人状态的派生投影现在同步 `variant=status`。未知u8仍原值保留，动作门禁按既有规则拒绝未知variant；没有增加状态枚举或修改8F/8E转换规则。BC/BD仍不改变状态别名，conversion仍保留状态。

A4没有serial、generation或request ID。同一有序连接及entry context是现有归属边界：新67替换同槽会分配新generation，之后A4只能归约该时刻的当前variant1源，无法辨认一条被外部错误重排到新代后的旧A4；本任务不声称解决无线身份歧义。

## 原版来源与状态别名证据

首先实际运行 `tools/verify_starter_source_archive.py` 默认模式：PASS，59窗口、24直接call、5分派、10语义锚。原源重认证数0，不把这次archive-only称为重新读取原EXE。T206/T213已归档的 `XHERO::ReviveCore@0809c2c0` 证明服务端H+2a置0、HP/MP←max及两字节A4；客户端A4分派到404200，同样写口袋状态和HP/MP，成功路径无67/BC。

root复核发现旧6E派生status保留会阻止死亡宠物再次召唤，随后批准有限同源指针追踪。只读重新认证以下两个精确文件；不搜索替代位置：

|来源|尺寸|SHA256|
|---|---:|---|
|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|1,306,624|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|9,761,426|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|

本轮原ASM仅查看精确上述调用链函数；全文件读取只用于SHA认证。新归档只含原EXE有限机器码，不含完整EXE/ASM。证明链如下：

|环节|原地址及含义|
|---|---|
|67记录落点|402f29把owner base `0x891770`交41d360；storage0/1分别取 `base+0x5668/+0x5c50+slot*0x1f8`。41d487读record30（栈+0x2e），41d4a1写object+0x108|
|8F目标|414018..41402a计算 `0x896dd8+active*0x1f8`，调用413d70复制；414034/414039用owner base调用41bf90建立出战对象|
|同一指针入表|41bfb7/41bfc5把esi算为 `base+0x5668+active*0x1f8`，即8F目标。41c071..41c07d传入本人ID（word[548964]）、active和esi到42d2a0|
|表键与值|42d2b2取入参object指针到ebx；42d34d..42d36a选择 `0x19ec79c+active*12` 表，以本人ID为u16 key。42d39f调用42ce40，后者两分支返回node+0x10；42d3a4把ebx写入该value位置|
|6E定位|opcode6E→表索引51→stub4149de→40db60。40dba3..40dbb8从包拆kind和owner低13位；kind0..2分支40dc74..40dc95用同一个active*12表与owner key查找；40dca8读取node+0x10，即前述同一个出战对象指针|
|6E状态写入|40dcab从body status位置取u8，40dcaf写object+0x108。故6E的status与67的variant在原版是同一字节，不能保持矛盾值|
|收回与复活|8E4140db..4140ff把该active对象复制到 `0x8973c0+pocket*0x1f8`；共享复制器413cb8/413cc0保留+0x108。A4@404212..404232明确清 `0x8974c8+slot*0x1f8`（pocket base+0x108）并恢复HP/MP|

没有以conversion清除status来掩盖问题。额外查看450e50..450eb2的运行字段清理，未见+0x108写入；本修正依赖上表已归档的实际别名写入与复制链，不以完整清理函数的负面断言作准入。

## 新有限归档与复验工具

`tests/fixtures/pet-state-alias-evidence.json`为6,212B，17窗口/1,092B原机器码；整档SHA为 `7ca96f9ade1088f48b0f208075d41133f51cd5d054bb28d53abf381b2aac25f0`。独立固定原源SHA、PE .text映射、每窗口manifest/hash及总档SHA都在 `tools/verify_pet_state_alias.py` 内，不从当次归档学习预期。

验证器检查9个E8 rel32目标、6E原分派、23个独立指令锚及owner/active/pocket/状态地址关系。默认仅读仓库内归档；可在只复制工具和fixture的干净目录导入使用，无gateway/研究工具依赖。`--full-source`只认证上述2个精确原源并逐窗口比对；缺源失败，不降级。该工具不执行原机器码、不模拟整个客户端或树实现。

两模式本轮均实际PASS。默认明确 `original_sources_reauthenticated:0`；显式模式为2；二者均 `live_or_deployment_or_persistence_verified:false`。

## 失败到修复的实测记录

最初A4实现保留已有status，且旧T141 `updated_state`只写status/hp。root指出完整循环问题后，先添加真实dispatcher用例 `test_ordinary_death_recall_revive_can_summon_once_then_requires_bc`，从原始active variant0开始，无额外67补状态。

修正前实际运行该用例 **FAIL**：6E死亡后断言期望 `(variant,status,hp)=(1,1,0)`，实际为 `(0,1,0)`，失败在该用例第一个状态断言。此时继续收回还会使A4因variant0被严格拒绝；即使起始强行设variant1，A4保留status1又会被后续召唤门禁拒绝。因此起始variant1测试不能替代正常死亡闭环。

上表同源证据闭合并经root批准后，修正6E同步variant以及A4已有status同步0；旧T141两个完整期待对象增加已证variant字段，其他状态/来源/代际断言保留。现在同一新用例 **PASS**：variant0→真实6E1→53→8E→A4→旧expected拒绝→新expected提交唯一mock 8D→8F仍pending→完整BC confirmed。A4本身零发送，原origin贯穿全链；不存在额外67伪造或降低三装备槽/生命/双证要求。

## 最终实际检查

全部Python使用 `-B`，不创建pyc。以下计数是最终实跑，不把前期重复运行累加：

|命令/检查|结果|
|---|---|
|`python3 -B -m unittest discover -s tests/unit -p '*pet*.py' -q`|240 PASS、0 skipped，含新增复活15项、归档6项及所有既有匹配宠物模块|
|`test_owner_move_plan.py`|19 PASS|
|`test_core_pickup.py`|27 PASS|
|`test_standalone.py`|4 PASS|
|`test_owner_move_session.py`|7 PASS|
|`test_owner_motion_delivery.py`|4 PASS|
|`node tests/js/test_pet_ui.js`|PASS，新增state1不能选、A4派生status0后重新选择并仅一次提交|
|`test_pet_ui_review.js`|15/15 PASS|
|`test_pet_actor_slots.js`、`test_owner_pet_presentation.js`、`test_owner_pet_review_regressions.js`|全部PASS|
|两个静态归档验证器默认模式；新alias验证器显式full-source|全部PASS|

复活测试覆盖错长/非法槽/类型、来源移除/active/retired/variant错误、原HP非0及已满、零/最大u16、不可变origin和视图、fresh重复拒绝/旧seq忽略、同字节新67新generation、converted stats_current=false、六种owner context变化/非online锁存、真实新66与完整屏障、公共state/SSE/无actor及零发送、A4穿插召唤前后不替代8F/BC、完整死亡复活再召唤。

归档6项测试包括默认禁止原源读取、干净目录工具+fixture复制、截断/追加/超预算/缺档、改字节后自算hash及源/offset/manifest变化拒绝、绕过checksum后的call/分派/owner/pointer/state锚破坏拒绝、显式full-source缺源不得静默降级。干净复制测试在同一Python解释器加载副本，不声称另有OS隔离。宠物harness回归中的三条argparse错误输出属于既有负向用例，最终整体OK；没有启动浏览器或联网harness。

## 文件边界与未验范围

修改：`gateway/pet_control.py`、`gateway/pet_view.py`、`gateway/pet_lifecycle.py`、`gateway/standalone.py`（仅A4路由）、`tests/unit/test_pet_control.py`（仅允许opcode集合）、`tests/unit/test_pet_state_projection.py`（两个错误期待）、`tests/js/test_pet_ui.js`。

新增：`tests/unit/test_pet_revive_update.py`、`tests/unit/test_pet_state_alias_archive.py`、`tests/fixtures/pet-state-alias-evidence.json`、`tools/verify_pet_state_alias.py`及本报告。未改web生产代码、召唤session/pure规则、NPC policy、公共文档、配置、浏览器helper。

生产文件本轮最终SHA：pet_control `32895ea1ff579414ef7312b3ec8c03ac6019ccd428ae44116442d5feb6d2492f`；pet_view `41ebf15bbc145e197a50dcafea13cb18e9cf1276da7d7d8f43228e0dfacc50e6`；pet_lifecycle `8100cc59ed8485f4731914dc177b7887ef8ad79cd52d01b65512f4da0461c2cb`；standalone `8f916a94d8933b6991ff5e2eb6900e7d292017f12bc7d8eb1045c4d7e3d138a5`。

仍未实现9F请求、NPC type4/税版本/价格/API/UI、BE+A4请求归因、费用消费许可、真实死亡/收回/复活/召唤、窗口交互、断线乱序及持久化验证。静态来源和合成模型不能当实服验收。全仓默认检查与实际部署由root后续独立执行；本任务完成后停写。
