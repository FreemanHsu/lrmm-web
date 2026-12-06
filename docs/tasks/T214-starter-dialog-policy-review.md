# T214 — NPC383 choice1 接入通用对话的有限审查

2026-12-07；root 分派基线 `1f0ce564f1e5891ce6ede10312937df41d76733a`（声明值，本任务未运行 Git）。只写本文；已读 README、CURRENT、CONTRACTS、T199/T201/T206/T211、两份 T211 归档证据及当前对话代码。未运行 HTTP、SQL、console、游戏、Chrome、进程控制、Lua、资源构建或测试；未读配置秘密、旧重要资产或广搜原始资料。本文为代码及归档证据审查，不能视为实服 choice1 验收。

## 结论

**固定脚本的 choice1 与现有通用 open → A7 展示 → 本地 close 语义匹配，可准备一条 `383/open/choices={}` 的最小生产补丁及离线验证；本次不实施。** 不需要新协议、奖励结果状态机或新 UI 入口。现有 UI 和后端都能阻止选择菜单中的 ID2。choice2 是复合写操作，绝不可标为 `transition` 或借用283权限。

root已明确采用资源级范围：只开放383 choice1，不要求一次性或map130硬编码；首验用存活新角。T211部署一致、显式绑定唯一，再结合当次权威可见实体和A7，足以安排正常菜单验证；**无需因未dump运行VM而持续阻塞菜单**。VM绑定和加载中NPC配置仍是推断边界，不能宣称直接证明。后续首开须与T212被动重登分开，不得把T212零NPC操作冻结变成打开测试，也不得把本文当作新实服操作权。

`read_only` 只能解释为“该审核分支没有资产/任务/地图写调用”。脚本在分支判断前写 Lua 全局 `name` 与 `req`，因此不是无内存副作用；当前本地会话锁也不保证其它玩家或脚本无法访问这些全局。

## 原分支与部署证据

|证据与精确定位|结论及限制|
|---|---|
|`docs/tasks/T199-map130-routes.md:61–70`；函数 prototype `0x89`，PC1..14，源调试行2..5|PC3调用 `GetHeroName(cnum)`，PC4/5写 `name`/`req`；choice1返回两项：正文ID0和选项ID2“传送至 马吉利塔.”。正文提到礼物不代表打开已发奖。此分支不检查等级/金币/任务/背包。|
|`docs/research/npc-dialog.md:155`|已归档 `GetHeroName@080746d0` 静态语义为复制角色名并 `lua_pushstring`，不是资产操作。本任务未重新读或执行原二进制。|
|`docs/tasks/T211-starter-npc-deployment.md:30–36`；`docs/evidence/t211-static-binding-01.json:649–662,1283–1306`|固定125文件中唯一显式 `NPC_QUEST_383` 绑定来自 `quest534_新手村传送猪.lua`，SHA `0c7798617daed15bc46063c96d64b811096370b86390b1ff9eb41986b68bb33b`，顶层offset12/PC2。106字节码+19源码；动态覆盖未排除，VM未验证。|
|`docs/evidence/t211-starter-npc-deployment-01.json:27–43,200–205,1216–1234,1250–1251`|归档真实只读检查：两Zone各125项、manifest相同、配置 `[383,51,130,134,151]`、两进程映像与固定Zone SHA相同；三次console读取并退出。仅磁盘/数据库/映像观察，`loaded_npc_configuration_verified=false`、`vm_binding_verified=false`，choice1/2均未启用。|
|`docs/tasks/T201-starter-grant-semantics.md:28–43,107–127`|choice2依次任务结束、8423负变更、物品与六宠奖励、称号、传送及复活点写入，丢弃返回值，无整体回滚/成功ACK；不能通过空包、A7或切图判断全部完成。|
|`docs/tasks/T206-starter-pet-variant.md:7–11,81–94`|即使将来领取成功，奖励宠物状态1仍需独立复活前置；本次打开不应创建奖励样本、放宽variant0召唤或消费旧资产。|

本次仅解析两份已归档 JSON 复核：servers=2，各files=125；static files=125；三处manifest摘要一致；deployment/config matches均true；两份VM字段均false。没有再次连接现服，也没有读取125份Lua正文。T211的同名显式绑定唯一，不能消除别名表写、原生回调、载入顺序、运行中修改及函数依赖被替换的边界。

## 与当前接口逐项对应

|检查项|当前代码与评价|
|---|---|
|打开及索引|`gateway/standalone.py:652–664` 从当前kind5实体核资源，open强制choice=1、revision=None；`gateway/npc.py:9–15` 限索引0..63并编码 `<BHH>`。383是资源号，不能放进NPC索引。即使open body额外带choice2，现实现仍发送1；select才读取choice。|
|会话及防重|`gateway/dialogs.py:22–62` 初始必须1、单pending/uncertain、256ID、同ID同意图不重发；前置校验在去重之前，若当前可见性/范围已变，重复HTTP可拒绝而不是返回旧收据，但不会重发。ID账本仅本会话，不是跨重登一次性任务账本。|
|实际范围|`gateway/standalone.py:641–669` 共享锁、ready/world/client、资源身份、技能/商店/召唤/资产/移动/战斗互斥、motion_proof及16格范围；`gateway/movement_guard.py:8–30` 验权威cell/target和可通行范围包络，绝非按时间或预测终点判到达。允许有证据的范围内移动段，不等于必须cell==target。|
|战斗污染|`web/npc-ui.js:34–37` 首次点击只resync，恢复后重选；`gateway/standalone.py:739` 使motion_proof=false。不能用截图距离或T193旧位置代替当次条件。|
|收到结果|`gateway/npc.py:18–58` 完整有界A7解析、保留ID/文本/编码标记；`gateway/standalone.py:365–369` 与 `gateway/dialogs.py:64–80` 仅当前pending NPC索引和当前资源匹配时发布，状态仅received。预期count2、items IDs `[0,2]` 是首验核对条件，当前接收器不强制特定菜单文案或数量。合法错误文本A7也只会received，不能说奖励/传送成功。|
|显示与禁止选择|`web/npc-ui.js:5–8,79–84` textContent安全显示，合法编码时展开@；只有capability含ID且ID>0且唯一才可选。`gateway/standalone.py:660` 再按policy choices拒绝，故空字典下ID2、1及其它ID一律不能经select发送；不能只依赖按钮disabled。|
|取消/关闭|`gateway/standalone.py:647–651` close绑定active request_id；`gateway/dialogs.py:82–98` 只清本地菜单、保留pending锁并标closed。迟到匹配A7收据closed且不重开；不发choice0或9B，不等待取消ACK，也不宣称撤回已发送的1。与原关闭分派 `docs/research/npc-dialog.md:48` 一致。|
|明确本地拒绝|旧epoch、不可见/资源变、未审核选择、冲突/范围失败都在 `standalone.py:643–664` 发送前抛错，零A6。服务器内部active/type/其它状态过滤仍可静默，不把它们冒充浏览器可直接核验字段。|
|静默与F3|`standalone.py:360–362` F3仅提示；`docs/research/npc-dialog.md:62–80` 无A7可因过滤、缺函数、脚本返回0/错误等产生。不能把F3、沉默或超时映射成明确拒绝，不能自动换9B或补发choice1。|
|发送不明/超时|`standalone.py:666–683` guard绑定epoch/client/world/zone/flow和pending；发送3秒超时或后续3秒等A7超时标unconfirmed，只在仍拥有该请求时恢复。终态A7优先于迟到发送错误；`dialogs.py:89–99` uncertain锁住新请求。`standalone.py:544–547` 恢复会中断自身zone并重取权威状态，不重发A6。|
|切图/重连/实体变化|`standalone.py:125–135,170–177,245,267–271,635–640` 新epoch重建flow；移除/同key换资源使旧菜单失效，pending失效则恢复。`web/npc-ui.js:17–23,51–59` 清选中和菜单；快照sync只投影，不发open。旧菜单不会作为choice2授权。|

补充限度：`npc_action` 没有独立HP/status存活校验，也没有显式map、角色或部署指纹校验；“通用NPC门禁已证明alive”是不准确的。静态原A6审核也未证明某个内部过滤字节就是死亡条件（`docs/research/npc-dialog.md:74`），因此不猜游戏规则，不建议本次添加alive条件。按root要求首验使用当次权威存活新角色；资源级开放符合本次实施范围。

## 最小补丁建议（尚未应用）

`gateway/npc_policy.py:7–11` 增加如下条目，并在模块来源说明引用T199/T201/T211/T214：

```python
383: {
    'open': 'read_only',
    'choices': {},
    'basis': 'T199/T201/T211: NPC_QUEST_383 choice1 GetHeroName/menu; '
             'writes Lua globals name/req; VM binding remains unverified; '
             'compound choice2 disabled',
},
```

`capabilities()` (`npc_policy.py:12–13`) 自动公开 `"383":{"open":true,"choices":[]}`；现有通用UI可显示完整原菜单而禁用唯一选项2。协议、DialogSession、NPC美术缓存和资源构建无需因这一条策略改动。无需新增“领取”“传送”按钮，也不应改写服务器正文来假装已领取或无成本。

注意 `open:'read_only'` 当前是说明性字段：`capabilities()`对所有policy项硬编码open=true，后端也只检查policy是否存在；写 `open:false`或更严格basis文字都不会禁用请求。要保持未启用，必须不加入383条目；要撤回，移除条目并按root正常运行流程加载。本次不添加map、角色、次数或alive规则。

一行补丁是**按资源号开放该分支**，不是部署/角色/次数限权机制。root已接受此资源级范围，可以按上述最小补丁实施并定向验证；保留运行绑定未证说明即可。本文不要求为无状态机变化的新条目重写通用逻辑，不要求VM dump或额外权限机制，也不建议调用私有send绕过正常页面/API。

## 验证要求（本次均未运行）

1. **最小离线新增用例**：在 `tests/unit/test_npc_session.py:8–24` 的mock session模式加入当前map130/kind5/resource383、合法本地索引和范围；open只写一次 `a6 <index:u16LE> 01 00`。注入合成count2/IDs `[0,2]`、含角色名和@的菜单，只得到received；显式验证 `capabilities()['383']=={'open':True,'choices':[]}`。合成数据标明非实服包。
2. **choice2绝不发送**：在已收到菜单且正确revision下直调select choice2仍抛错、发包数不变；缺/旧revision、choice1/0/任意其它值同样不获授权。open body带choice2时应明确断言现实现固定发送1（或未来严格schema拒绝），绝不能发送2。原283 choice2子范围及281/295不受影响。
3. **身份/范围**：同索引错资源、不可见、索引64/383、旧epoch、16/17格、pending移动/战斗污染及相关资产/商店/技能/召唤冲突零发送；静止 `(134,157)` 与NPC `(134,151)`可作合成六格正例，不能称现服坐标验证。资源级策略不应新增map130或存活拒绝规则的测试断言。
4. **保持已有恢复覆盖**：定向回归 `test_npc.py`、`test_dialogs.py`、`test_npc_session.py`、`test_npc_pickup_cancellation.py`。现有测试已包含pending关闭/迟到A7、ID复用、256上限、资源替换、F3不归因、超时零重发和旧发送不关新会话（例 `test_npc_session.py:25–94`、`test_dialogs.py:130–201`）；383新条目应至少复用关键参数化正/负例，不编造已执行通过数字。
5. **后续离线UI**：扩展 `tests/browser/test_npc_ui.py:15–36` 的合成菜单用例为383；正常选择并open、菜单原文纯文本、ID2可见但disabled、local close仅一个HTTP close、phase清菜单/快照恢复不自动open、迟到HTTP不改SSE终态。只能由后续获准任务运行；本文禁止Chrome/HTTP故未运行该现有离线浏览器脚本。
6. **独立真实首开，非T212被动重登**：root在当次正常ready新角/map130、完整权威资产/宠物/技能快照、当前可见383实体及权威范围核验后，冻结实际加载版本和策略，使用正常页面只打开一次。归档唯一A6 choice1及匹配完整A7、原始ID/文本和菜单禁用状态；本地关闭后A6计数不增。资产/地图/称号等可观察前后态无意外变化只是本次旁证，不证明Lua全局无写或所有未来调用安全。全程choice2=0、奖励/召唤/复活/旧资产操作=0。
7. **异常即停止**：无A7、异常菜单、意外资产或地图变化时不再次打开、不点击选项、不自动重试，只按既有恢复观察并由root核定后续。新会话ready不能倒填旧received或证明未执行。首次正常路径通过也不代表真实拒绝、断线、长时/多人及Windows对照完成。

实际代码检查无须为了本文运行全系统测试；实现上述补丁时再运行相应定向回归。测试清单是要求，既有测试源码的存在不是本次通过记录。

## 冻结指纹与交付边界

本任务只读复算以下当前文件SHA256，便于root识别后续生产漂移；没有将磁盘hash当已加载代码证明：

|文件|SHA256|
|---|---|
|`gateway/npc_policy.py`|`58ba1a3fa0b70c3295949029fe3aea2ba1850be8d74f49e3ab8dfb9b1f3566aa`|
|`gateway/npc.py`|`a78a94dfd1ccc5fece3f6e3f14320f383ff60205f3072e56106bc394d95d6e32`|
|`gateway/dialogs.py`|`2dadb8e45b8907fc4d01310ad26c7cab503678bef31dba7dce370dc27758735a`|
|`gateway/standalone.py`|`da8a8f432ec76ffcd8f6fb7d940c25cf5be3a38f3969daba4dba84464f1d6546`|
|`gateway/movement_guard.py`|`f1c5b414bd6e8fd2f93e238cc9cac4eeae0ab653c6313f60c619366679bca79e`|
|`web/npc-ui.js`|`3c8bdac940510be2ad1b5a555572e939c5c1fa20732220daf263ad024dca5a70`|
|`web/live-connection.js`|`4229fb6183da2c45a0a1ddf60d7faeaa10dae2d741c38f91bc374b4c96eb2488`|
|`docs/evidence/t211-starter-npc-deployment-01.json`|`63a2f640bc45137ea03aad8e3e65f41c841eba3602f611426b42be847829f4a9`|
|`docs/evidence/t211-static-binding-01.json`|`071832ba76638152e20501a1dcc95bb7663744ffe923eafb5ec0e677e63c2408`|

没有发现阻断本次资源级choice1最小补丁的结构或协议问题。当前尚不能说“实服菜单已验”，因为本任务没有发送choice1；后续应按root确认的部署+显式绑定+当次实体/A7证据完成正常菜单验证。运行绑定/加载配置未直接观察、Lua全局跨脚本影响、实时部署漂移、多人行为、死者交互、真实异常恢复、Windows原界面一致性仍未验证，但不新增VM dump或其它范围门禁作为本次前置。本文交付root后停止写入。
