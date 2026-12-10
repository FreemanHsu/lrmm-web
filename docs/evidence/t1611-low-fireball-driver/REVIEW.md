# T1611 — 火球驱动显式 level1 候选

基线 `b93a7eba0a5598e91c4cb9a23cdbe6477bdefabc`。仅本目录候选，公共源码未改；无浏览器、HTTP、游戏、SQL、凭据、服务或共享缓存操作。候选及15项纯离线检查已完成，停止待root审核。

当前slot2不是可施放前件：最后完整877仍8lv0/allocated_sp0、SP3、MP9/max15。T749原表与T756明确升至lv1需5SP，随后施放需当前15MP；不得把maxMP15、`level=1`参数或预期值替代真实4A/47已学级。候选不学习、不分配、不补MP。

## 证据与全部等级依赖

有效T752/T753合同已扩生产8lv1..5，但本驱动只显式开放1和既有默认5。使用现`fireball_profiles.profile`，不插值：1→15MP/5500ms，5→65MP/3500ms；两者距离8。T749/T752/T755/T756及当前CONTRACTS已读；C04a仍低级实际待验。配置来源是现provider固定的T752十一行历史核验；本任务没有刷新部署配置。

|原驱动位置|候选处理|
|---|---|
|choose固定8/5、65MP、3500CD|`fireball_mode`仅真int1/5取可信完整profile；`fireball_current_profile`严格核当前cap全部键/类型/值与唯一实际已学8级、真整数现MP，不因传level创建能力|
|cast_ready隐式choose默认5|增加keyword-only `level=5`并传给choose|
|proofs成功99解码实参5|使用本操作冻结level；99不含level，本函数参数不是独立权威来源|
|proofs BD、BC两处相邻扣65|用冻结profile.mp_cost；保留逐实际更新推进last的规则，天然上升后再扣也按相邻值核|
|run expected.level5|keyword-only level，预览valid/mp/level/cost/target全部核同后沿原API确认；目标仍key/resource/entry_generation，不换新目标补ACK|
|原receipt仅kind/epoch/target|增加实际request_id/skill/level/expected.mp/cost真类型绑定；确认仍必须既有MP与成功99证据，不用快照补结果|
|EXTRA只有最高级配置|保留旧T726，增加可信provider、T752配置与复用BC解码helper来源|

文件剩余`SNATCHER_PROFILE`及`(29,2,65)`是既有吸血/加速已学点数，非火球级假设，完全不改。`choose(stun=True)`、90MP/lv6昏迷与所有snatcher函数原文保持。

## 接口与复用边界

候选 `candidate/tests/browser/test_fireball_live.py`；应用补丁 `candidate.patch` 仅修改该公共文件。

- `fireball_mode(level=5) -> dict`：仅1/5。
- `choose(state, *, stun=False, level=5) -> 当前monster`；原静止、活体、距离、目标代际选择不放宽。
- `cast_ready(state, *, level=5) -> bool`。
- `proofs(rows, entry, target, before_mp, *, level=5)`：原输出`alarms/adjacent_mp_debits/target_deaths`保持。
- `fireball_receipt(op, entry, request_id, target, before_mp, *, level=5)`：仅严格绑定实际收据，不创建/改写收据。
- `run(x, raw, *, level=5)`：保留旧slot0/arlen、111/112认证导航路径，转调后半段。
- `run_prepared(x, raw, state, *, level=5)`：仅从真实完整、当前能力与已学级核同的state进入既有取消→单cast→原结果→一次恢复→正常close；沿原report输出和`observed_*_requires_asset_review`结论。没有新CLI、登录或导航栈，`main`原文未改。

root为slot2调用的是未来已合法升级且已完成认证/目标准备后的 `run_prepared(..., level=1)`，不是旧`run`。传入state不会授权发送；root的OwnedSession前写门、角色/地图、全资产和实际源/租约冻结仍必要。此候选未加入新通用callback或偷偷跳过比较。

原`prepare_monster_target`硬编码slot0/arlen及111→112；已原文保留，不能称直接兼容slot2。`stable_assets`和`proofs`本身没有固定八宠数量/角色槽0：前者遍历给定全部pets，后者BC/BD的3是主人协议actor而非角色槽。**但旧stable_assets不是完整资产守卫**：主人MP/cell/entity/budget不在该比较中，宠120B origin和完整生命周期/原尾不在该函数，库存/宠装时效只保留decoded差异；44另列相等布尔，差异保留供root审，未全部强断言。不得以这个候选称slot2六宠/8326/14stats/原120B已闭合。root须用既有合适完整资产observer/原包独审明确接管这些阶段及恢复后自然更新，不能套固定slot0八宠或扩大生命容差。

98未携带level，当前驱动用唯一HTTP和send152计数，不宣称RX捕获outbound98；成功99尾只在当前冻结合法级解码。恢复仍原一次resync、完整ready、fresh只100/105、单cast总数门；不能补旧ACK。目标kind4与原身份不变，未知/0/14保留原unconfirmed处理。没有新增硬刷新或声音验收。

## root指出的原ownerBC长度修正

原`proofs`只认ownerBC31B是错误驱动假设，不是合法owner schema；31B混用了宠长度。MP offset24对应完整14stats index11，位置本身正确。候选复用现`test_self_effect_family_live.haste_bc`：BC03必须完整33B、14stats、free_points和budget尾，核原HP/MP上界与budget1..31；31B ownerBC明确拒绝，不扩到任意长度。BD03/11的既有5B优先分支保持，BC/BD都按原输入顺序推进相邻前像，不允许以later snapshot凑扣费。该修正对默认5也生效，故只声称合法旧5输出兼容，不声称原错误31B行为保持。

原候选修正前像保留`candidate-before-owner-bc.py/.patch`；新增窄测显示原函数可错误接受31B，而候选拒绝，并核33B→BD及BD→33B自然上升后恰扣15两序。

## 有限验证和未闭合风险

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1611/test_fireball_level1.py`：最终`check03.log`15项通过（8新增+7原driver）。新项用真实Fireball模型public与真实codec；控制链仅mock页面/transport/源摘要，不mock选择、成本、原包proof或receipt。合成用空宠列表仅验控制链，明确不是六宠全资产实样。

覆盖：lv0/另一真实级/重复或bool已学行/错cap成本CD/不足MP拒；非法level0/2..4/bool拒；15MP相邻自然更新；0/14尾不解damage；错误代次/request/成本收据拒；模型缺MP保持unconfirmed；正常预览取消零请求、显式level1 body、模型confirmed后原恢复与close；非法准备态在任何页面/写前拒。旧5选择/合法BD proof及昏迷输出相同；walk/导航、main、所有其它技能函数AST原文保持。

首轮`check01.log`仅新合成fixture给lv5误用17−65导致u16打包失败，未进入产品proof；原测试脚本保存`test-before-fixture-fix.py`。修为lv5真实合法合成132→67后`check02.log`14项通过，补ownerBC窄测后15项通过。未修改原失败。

剩余集成风险：slot2合法成长、当前可信配置/现MP满值与现目标/静止位置仍需root fresh；原捕获窗口与完整资产/尾/恢复不能由本候选单独验收；raw读取沿旧offset至文件末的方式，root必须独占并有界归档。旧run对不合格能力的自动approach/resync分支仍是历史行为，slot2不得借它获取准备态。此交付没有降低任何生产session最终写门或改变随机伤害。

已`git apply --check`确认候选可应用，公共driver与本目录原件逐字相同。`sources.json`为本次必要读取源SHA；`sha256.json`为产物清单，不宣称运行闭包/实服/当前保存。
