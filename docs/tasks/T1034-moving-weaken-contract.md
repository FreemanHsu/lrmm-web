# T1034 · 角色9移动怪专用合同审查

## 范围、基线与结论

只读主库HEAD `544116fac7b2d36b5c0e1b7e78091c5881ac6337`，首次检查工作区干净；产品部署 `aa052276` 是root提供的信息，本次未访问服务验证。已读T975、T1003、CONTRACTS当前覆盖/有效索引、9共享后端/UI、5的motion revision先例、固定9发送器与相关测试。没有网络/实服、产品修改、共享缓存写入或子agent。只写本报告。

**可在现有两个共享实现内精确扩9，不需要新API、新sender、新意图模型或新实体投影。** 首批新增的是“主人权威静止、当前移动怪物的一次9请求”；原9对静止怪物（包括T970已支持的主人移动包络分支）保留。4/10不扩，主人和目标同时运动不扩。不要用新的全局 `skill==9 && owner C==T` 门把既有T970技能9能力回退。

## 原1707证据及其限度

来源：`docs/evidence/t975-moving-monster-contract/{report.md,source.json,root-review.json}`，本次重新读关键ASM窗口并离线核验26个归档摘录SHA，26/26相符；原client反汇编仍存在，其全文SHA相符。source.json记录的临时完整ZoneServer.asm路径已不存在，本次**没有重核服务器完整原文件SHA**；服务器判断依据是已核哈希的归档函数窗口及原root审查，不冒称28项全文重新核同。

- 原客户端：`client-00434ba0-monster_hit_selection.asm`按精灵命中选择怪物，`client-00433340-selected_skill_dispatch.asm`的433454关系检查后怪物路径到433533→41cbc0。`client-0041cbc0-skill_send.asm`发送98/caster3/skill/target，没有目标静止或双方8格选择门，也不先Stop怪物。鼠标命中使用当前绘制位置，不是技能范围证明。
- 原服务器：`080b39a0.asm`的80b3bd5–80b3c22检查kind4 ID/存在/存活；`080c10c0.asm`完整函数只核存在、死亡、资源属性，未读moving。`0807a460.asm`取主人与怪物current；`0807bb70.asm`按执行时current、同图/射线/关系/range决定结果。移动本身不是拒绝条件，其他原前件全部仍有效。
- `080c3db0.asm`80c4107–80c4127在已移动时只写queued标志和目标并返回，不发78；6C/78也无queued或服务端运动代次。因此本地revision只能撤销已收到变化的旧选择，不能保证98执行时目标仍在8格、原T或可攻击射线上。
- `docs/tasks/T1003-snatcher-moving-target.md`已经确立技能5的同类请求语义和实施先例；actual04 reported近距离而结果3拒绝，正说明不能用报告位置承诺成功。其后驱动双端点筛选只是实测候选筛选，不能移植成新原协议要求。

现行CONTRACTS 25–27、65–73、87起有效索引和1074–1076共同适用。下面历史“9尚无真实施放”等措辞已被顶部actual记录覆盖。

## 现有拒绝层与复用位置

|层|精确位置|当前行为与本次处理|
|---|---|---|
|HTTP固定路由|`gateway/standalone.py:1408`|`/api/skill/owner-weaken`直接调用固定9；无运动判定，保留。|
|当前可信配置|`gateway/standalone.py:213`、`gateway/owner_weaken_verified.py`、`gateway/owner_weaken_profiles.py`|仅当前可信完整已学等级；现有1..5配置不扩。实际本角色等级仍须fresh，不硬编码历史lv1。|
|HTTP形状|`gateway/monster_stun_session.py:289`，尤其300行|当前expected严格三字段skill/level/mp，故直接加入revision会被拒。只对skill9要求四字段；4/10维持三字段。|
|服务器选择门|同文件170–238行，尤其187–191|目标cell与target必须相等（静态无target/deadline则用cell），直接拒运动。这是主要后端改点。|
|主人运动|同文件195–214行|静止直接核距离；非静止使用当前命令证明与T970包络。本次新移动目标分支要求主人C=T；静止目标仍走旧逻辑，不把怪物运动送进主人包络。|
|最终write门|同文件344–358行|再次执行selection与完整冻结前像比较；目标全像已经含motion_revision。同值78可撤销**预约之后**的排队写，但当前HTTP无法核浏览器更早的revision，须补expected字段。|
|正常UI|`web/monster-stun-ui.js:27`、93–95|`stationaryMonster(m)`直接拒运动；94行主人包络必须只保留给静止目标。|
|预览/确认|同文件77–104、137–143|positionStamp有目标C/T/deadline却无目标motion_revision；同值78和最终相等ABA无法仅靠此戳识别。select需冻结目标revision、previewValid核同、confirm发送冻结值。|
|正常页面接线|`web/world-player.js:312`、336、812|entity先upsert再给UI event，OwnerWeakenUI已接I/快捷栏/共享操作门；无新面板或选择器需要。|
|收包投影|`gateway/standalone.py:640`、655、668|kind4入场revision0；每78/6E递增含同值，越界后消费者拒绝/再包转None。已有完整entity SSE，不应再造前端计数。|
|固定发送|`gateway/client.py:448`、468；`Connection.send:35`|9固定原98，捕获当前zone/私有上下文，Connection锁下同步guard到write无await。没有静止门，原零尾编码和锁顺序保留。|

## 拟定接口与选择合同

复用 `POST /api/skill/owner-weaken`：

```json
{
  "epoch": 123,
  "request_id": "new-explicit-intent",
  "expected": {"skill": 9, "level": 1, "mp": 100, "target_motion_revision": 7},
  "target": {"key": "4:27", "resource": 419, "entry_generation": 42}
}
```

示例数值仅说明形状，不是当前权限。9的revision对静止/移动目标均必填，避免由缺字段走旧旁路；旧三字段9请求应明确拒绝。完整同ID原intent缓存比较自然包含revision：同intent重复返回缓存而不重发，改revision复用同ID拒绝。4/10字段不变。receipt仍target三字段、expected仅MP/cost；revision不进原98，也不追加到已发收据身份。

9选择在HTTP获得request_lock后及实际write前均核：

1. 保留既有完整角色/技能/资产/主人效果快照、共享pending/冷却、可信profile、完整唯一已学等级、当前MP、存活目标与kind4身份/观察上下文、已观察9活动拒绝等门。
2. target revision须严格int（拒bool）、0..9007199254740991并等当前entity.motion_revision。目标C为两个0..255整数；有T则也合法；有deadline不得缺T。静态无T且无deadline合法。复用 `gateway/owner_snatcher_session.py:142–158` 的有限判定语义，不复制HP吸取/伤害收据逻辑。
3. 若当前目标非静止：主人必须真实已报告C=T，`motion_proof is True`、`motion_attack_tainted is False`、position_valid及原owner代次条件保持；当前reported主人C与怪物C的Chebyshev距离<=当前profile.max_distance（现8）。不能使用显示插值到达、T替换C、deadline/墙钟或Sleep授予资格。
4. 若目标静止：保留既有主人静止或T970主人包络。明确同时运动拒绝；这是本批产品范围，不能说成原1707限制。
5. 从预约至write仍冻结完整既有前像，包括目标revision及owner_motion命令代次。received_ms和独立partial observations继续按原代码排除，避免浮点诊断时间导致错误失败。UI必须使用预览冻结revision，不能confirm时取新值让旧选择自动获得许可。

建议9预览补一句“按当前报告位置发起请求，服务器最终判定距离与施放结果”；UI不显示“保证在范围内”。新逻辑不得读控制组作为技能目标集合，普通移动成员选择和技能目标保持现有独立来源。

## 写前与写后归属

**写前。** `_cast_monster_target`仍一次shared request_lock，调用既有sender，由Connection自己的锁最终运行guard。不能在外层先拿Connection.lock再调用其send。HTTP前像revision用于撤销浏览器至后端预约的旧选择；完整frozen比较用于撤销预约至实际write的变化。无新ACK协议或“停止怪物”调用。对等待锁期间78/6E/换代/主人新命令造成失败，维持现有保守unconfirmed/自有恢复行为，不为本次扩展重做整个错误分类。

**写后。** `gateway/monster_stun_session.py:151–168` 的 `_monster_stun_current`只核原context/entry/ownercontext/角色/技能profile和目标身份、目标观察会话，**不核冻结目标位置/revision**；380–443的观察链也没有重新执行selection。这正是需要保留的分界。写后78/6E的合法位置变化不能抹掉原9的MP/99；同代死亡继续作为可选death evidence，不复活、不强造效果。移除/同key新entry、换图/换owner或观察会话撤销仍未决，不把新代际99给旧目标。

`gateway/owner_weaken_intent.py`可原样复用：相邻本人MP扣费+匹配caster3/skill9/kind4/id的99(1)双证；0/14/9/未知仍当前未完整确认语义，2..8拒绝与矛盾conflict保持。不可抄技能5的99伤害尾、HP BD第三证或向怪物HP投影的逻辑。

恢复保留 `_recover_monster_stun:263–270`：先核operation自身epoch/client/world/zone、character与entry，再设reconnecting，仅对仍属于该operation的zone abort；旧operation不能关闭替换连接。set_phase会递增entry，现有后续`_monster_stun_owned`只核context/character而非entry，不能把第二次检查误改成 `_monster_stun_current`造成自有连接漏关。UI `applyOperation/confirm/refreshOnce`保留事件先HTTP、终态不降级、旧epoch/stream响应不触发新恢复、历史不补ACK；不要在同目标后续运动事件中清flight。

## 最小实现文件与有限验证

**预期产品改动只有两处。**

- `gateway/monster_stun_session.py`：9专属expected形状/revision核验、目标合法报告判定、新增分支主人静止限定，保留静止目标老分支。
- `web/monster-stun-ui.js`：9专属目标报告门、预览revision冻结/戳/确认字段和有限文案。4/10共享工厂必须显式隔离。

`standalone.py`、`client.py`、`owner_weaken_intent.py`、`owner_weaken_verified/profiles.py`、`owner_motion_envelope.py/js`、`owner_snatcher_*`、`live-connection.js`和`world-player.js`原则上无需改。发布端脚本摘要/manifest若仓库构建要求更新，由root按已有发布流程处理；本审查没运行缓存。CONTRACTS新增顶部有效补充、FEATURES分列新增范围与未实服，另写有限任务单。

建议验证，不执行任何实服：

1. **后端真实Connection离线夹具**：扩 `tests/unit/test_owner_weaken_session.py` / `test_owner_weaken_host.py`。静止owner+移动monster合法只写一帧固定9；旧/缺/额外/浮点/bool/负/超safe revision拒绝。range8边界允许、9拒绝；C合法但T畸形/deadline无T拒绝。owner动+monster动零帧；原静止monster+T970 owner包络仍可发；4/10移动目标仍零帧。
2. **两个等待窗口**：HTTP排队request_lock期间同值78及ABA使旧expected失败；HTTP已预约、Connection.lock被占用时同值78/ABA、6E、目标换代或主人命令变更使实际写零帧。可借 `test_owner_snatcher_session.py:156–197` 的真实dispatch helper，别直接改dict假装收包。验证重复request_id不同revision拒绝、原相同intent缓存只一帧。
3. **写后终态**：write后运动/同值78/同代死亡，MP与99两顺序仍可完成；预write旧99不补ACK；移除/复用、替换连接、超时/中断只影响自有操作。0/14/3、缺MP保留原未决/拒绝语义，不重发。现成9生命周期测试应继续覆盖。
4. **纯Node UI**：扩 `tests/js/test_owner_weaken_ui.js`，entity fixture加revision；同值78、ABA、6E改变revision即清未发预览，即使C/T/deadline全相同。确认只发冻结值；写后movement事件保留flight，ACK先HTTP、迟HTTP、旧stream不能解锁新操作。静止/移动目标分支及4/10不扩均验证。`tests/js/test_owner_motion_ui.js`保留原9主人移动路径，按新9请求形状补fixture。
5. **正常页面有限离线验收**：复用 `tests/browser/test_owner_motion_cast_offline.py` 对实际共享脚本做9新候选/取消/一次确认、4/10拒绝、旧9移动后静态目标、硬刷新零POST。初选/确认与服务器报告目标状态均应可见，不仅测constructor。

本次只实施了只读源码/证据核验及SHA检查；未执行上述测试，也未声明新功能已实现或实际可成功。后续实服如由root安排，仍是独立fresh前态上的唯一显式9尝试，成功/拒绝/未知如实留证，不重复直到成功；不追加学习、分点、复活或通用运行器。
