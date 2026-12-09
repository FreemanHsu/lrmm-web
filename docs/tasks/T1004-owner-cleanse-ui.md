# T1004 · 主人25解毒正常界面独立模块

基线 `336a062e`，任务工作树 `t1004/lrmm-web`，仅新增 `web/owner-cleanse-ui.js`、专项 JS 测试及本报告。已读 CONTRACTS 当前索引、T999 原合同、T1000 审查、`OwnerCleanse.public()` 与原三级 profiles，以及 owner-snatcher/pet-heal UI 和 live 自宠 roster 模式。无网络、SQL、Chrome、凭据、账号、实服、服务进程、原 EXE、子代理或共享缓存操作。

## 接口与选择

`OwnerCleanseUI(view)` 以 `view.live`、`view.ownerCleanseGate()` 接入；提供 `busy`、`getProfile()`、`bound()`、`clear()`、`sync(state, stream)`、`event(event, stream)`、`select()`、`confirm()`、`cancel()`、`paint()` 和 `selected()`。`getProfile()` 只读当前完整唯一已学与严格能力，不调用共享门，供 host 标题及 F1 使用。host 独占正常页面、快捷栏与 session 接线。

DOM 必需 `owner-cleanse-target`（select）及 `owner-cleanse-select`、`owner-cleanse-confirm`、`owner-cleanse-cancel`、`owner-cleanse-preview`、`owner-cleanse-status`。选项值为 `self`、`pet0`、`pet1`、`pet2`，默认本人。模块不写标题。选中宠失效不静默回退本人，取消不发送。

能力精确支持25三级，40/50/60 MP、距离8、duration0、3000/4000/5000ms共享冷却。需 fresh 完整唯一级别、完整存活主人stats、MP充足、权威静止motion（含revision）、无pending/普通攻击及共享fail-closed门。宠须当前 `world.pets` 与 `live.ownerPets` 的活动槽、generation/resource一致，variant0、完整存活stats及同代静止motion，距主人不超过8。口袋、死亡、旧代或不完整宠不可选择。

按 root 接口澄清，本人效果投影不完整显示未知并关闭提交；当前可信本人表已知占10也关闭有限流程。自宠缺完整效果表不因此一概关闭，始终预览部分未知；不把未知10视为已证空槽。本人完整无8/15仍可消费，预览明确“无已知可清毒槽，仍会消耗 MP”。

唯一 HTTP 为 `/api/skill/owner-cleanse`，body 精确 `{epoch, request_id, expected:{skill:25, level, mp}, target:{kind,id,generation,resource}}`。本人kind3、当前owner entity、generation/resource0；自宠kind0..2、同owner entity、正generation/resource。无私有UID或尾字节。模块不改HP/MP/effects，不退款、不移动、不自动施法或重发；未知只有限读取同步。

## 收据与文字

验证精确 public shape、三级费用、本人/自宠身份及布尔交叉关系。只有MP+匹配99(1)为confirmed；结束集合与前像交集必须真实相等，非空前像全结束标记必须正确，因果证明固定false，自宠complete不得true。99尾不读取。

pending仅能单调增加证据；confirmed只允许原固定身份/expected/started_ms/MP/成功证据不变的合法结束集合追加，不退回pending、不缩减或篡改。跨多原45累计集合不受单包255行限制。重复confirmed或合法追加不会清掉后续尚未发送的预览。新请求退休旧收据；换epoch/map/owner、旧stream/id、迟HTTP及历史恢复不触发重放。换宠不归属旧结束；发后运动不抹去同代已确认收据。

文字分开“施放已确认”和“写后精确前像毒槽结束已观察”；明确自然到期仍可能、25:10不是清毒、效果9不清。自宠和其它不完整表不能称全清；完整无毒分支只记消费成功。所有DOM内容使用textContent，无HTML插入。

## 检查

- `node tests/js/test_owner_cleanse_ui.js`：22组合成测试通过，日志 `var/t1004/ui-tests.log`。
- `node --check web/owner-cleanse-ui.js`：通过。
- 覆盖三级与本人/三个宠槽、无毒/未知/占10、完整门/距离/普通攻击/共享锁、取消零请求、精确body、缺证/0/9/14/拒绝、confirmed后45追加及非法倒退、异skill同槽/25:10、旧代与迟HTTP、历史恢复、重复收据与新预览、累计256结束对和无权威状态写入。

首轮新增语法测试发现 `currentTarget` 多余括号，修正；次轮发现不完整但已有部分毒槽时缺少“其余未知”文案，补齐。之后专项通过。没有将这些初始失败改记为通过；最终日志仅记录最终运行。

此交付是独立JS实现及纯合成验证，不代表正常页面/浏览器、当前配置、真实施放、有毒解除、原表现或Windows验收。正常接线、缓存source pins与后续验收由root负责。
