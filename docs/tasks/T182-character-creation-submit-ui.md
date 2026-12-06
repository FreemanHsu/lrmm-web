# T182 · 正常角色创建提交 UI

2026-12-07。root 指定基线 e545201 加当前后端接线。仅修改 `web/character-creation-ui.js`、`web/character-selection-ui.js`、`web/world-player.js`、两个对应 JS 单测及本任务单。没有浏览器、HTTP、实服、网络、SQL、配置、原资源、进程管理或 Git 操作；没有实际 05 授权或真实创建验收。

## 提交与状态边界

正常 world-player 为创建组件提供 `onCreate`，检查当前 `live.epoch` 且 `!live.ready` 后将既有完整 body 原样交给 `live.post('/api/characters/create', body)`。HTTP 普通成功不表示已创建；HTTP 普通拒绝也不能证明未提交，保持未知且不可重发。

只有返回 `status: 'not_submitted'`、请求令牌仍属当前 generation/epoch/selection_id、同 UUID 的本地操作仍为 pending、且尚无任何权威 operation 时，才清本地 pending，退休 UUID，保留完整可修改草稿并展示 validator message。使用 textContent，不能执行消息 HTML。任何权威 prepared/queued/pending/终态均胜过迟到 not_submitted；换代后的旧 HTTP 也不改写界面。

接收 prepared / queued / pending / created_unverified / name_taken / slot_occupied / unconfirmed / cancelled。权威 operation 只匹配当前 epoch/selection_id/UUID；prepared→pending→终态正常推进，sent 与 listed 只增不退，created_unverified 后可补 listed 证据。首次权威状态清 HTTP flight，普通旧回调不覆盖。当前 Manager 一经接受意图便禁止再次创建，已知重名、槽占用、取消也不能借“返回角色选择”解锁；文案明确选择旧角色或取消选角并重新登录。

选择组件在当前创建操作除 name_taken / slot_occupied / cancelled 外均禁止选择和确认，取消选角始终可用。旧状态缺省不清锁；新 selection_id 自动清旧操作选择锁，可手动选择新列表角色，无自动入图。

## 恢复提示

从 state 或 selection 接收 creation_previous / creation_last_result / creation_unavailable，缺字段的事件保留已知恢复信息：

- creation_previous 表示旧未知结果，跨 epoch 禁创建，允许新 lobby 选择已有角色。
- creation_unavailable 为 true 时提示“创建记录暂不可用，请先核对本地记录”，禁止准备/提交，不制造假 operation，不限制新 lobby 旧角色选择。
- creation_last_result 的 created_unverified + listed 单独显示“服务器已列出角色…，存档尚未核验”，不宣称保存成功或自动入图；同 epoch 禁再次创建，跨 epoch 只显示历史结果。独立提示节点不会遮住新草稿的 validator 修改原因。

分点未完成、名称未合法、草稿就绪有各自提示，修正完整分点/合法名仍显示“请分配全部…”的缺陷。12 张原 PNG 路径、四类型/原外观值、原生控件和本地预算语义保持；未提供 onCreate 的独立离线组件仍显示创建未开放。

## 离线验证

- `node tests/js/test_character_creation_ui.js`：32 个 synthetic 组通过。
- `node tests/js/test_character_selection_ui.js`：26 个 synthetic 组通过。
- 三个改动 JS 的 `node --check`：通过。

新增覆盖纯 validator 回应保稿/退休 UUID、SSE 优先于 not_submitted、普通 HTTP 拒绝未知、prepared/queued 刷新恢复及 sent/listed 推进、旧 HTTP 换代不污染、同 Manager 已知拒绝不重试、previous 与 unavailable 跨 epoch 只禁创建、last_result 同 epoch 禁建/跨 epoch 展示、创建选择锁和取消、新列表解锁，以及用 VM 捕获正常 onCreate 回调并以 fake live 验证路径/body/epoch/ready 守卫。首轮新增 callback 提取测试的正则多捕获一个括号，已收窄提取并重跑，未改业务预期。

这些是离线 DOM/Promise/VM 检查，不是布局、截图、真实 HTTP 或游戏验收。T175 的 no-submit 工具和既有证据仅适用于历史创建准备版本；当前正常入口已提供 onCreate，不能宣称仍能通过旧的“禁止提交”验收。由 root 负责后端联审、总回归及未来明确授权后的实际验收。

## root 主审补正：权威未知终态

服务端同步的 `authoritative=true, status=unconfirmed` 作为终态锁存，同 UUID 后到 created_unverified / name_taken / slot_occupied / cancelled 不能替换或解开选择锁。只有本地 HTTP 异常产生、尚无权威证据的 unconfirmed 可以被后续真实权威结果覆盖。两个 UI 与两组新增分支测试分别验证这一区别；新 selection_id 仍能使用新列表选择已有角色。补正仅改两 UI、两 JS 单测与本任务单，未改 world-player 或其他文件。
