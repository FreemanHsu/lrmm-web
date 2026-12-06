# T170 · 独立角色创建准备组件

2026-12-07；root 分派基线 `6ba1487`，共享工作目录 `/Users/jun/Repos/lrmm-web`。有限组件实现和离线测试已交付，等待 root 主审与公共入口接线。仅新增 `web/character-creation-ui.js`、`tests/js/test_character_creation_ui.js` 和本任务单；未改公共入口、样式、网关、配置、缓存或 Git。

已读 CURRENT、CONTRACTS T165、T162/T165 任务、`gateway/character_creation_draft.py`、`gateway/character_selection_session.py`、既有选角组件及测试、`docs/research/character-options.md`。没有网络、HTTP、浏览器、游戏连接、数据库或原客户端资源读取。本任务没有完整客户端或真实创建成功结论。

## 接口与准备流程

组件同时导出 `window.CharacterCreationUI` 和 CommonJS，构造参数 `{container,onTemplates,onCreate?}`，用 `setState({phase,epoch,character_selection,creation_operation?})` 同步。DOM 仅用 `createElement/textContent`；不使用 `innerHTML`，错误也不回显回调异常原文。

- 三槽显示来自当前完整公开角色列表。已有角色只能显示，不能准备；空槽无默认选择。公开记录验证字段包括 slot/name/type/level/stats/status/status_time/pets，当前 02 的 stats 为三项。JS 不实现既有角色名的完整 GB18030 编解码；后端仍是最终校验者。
- 明确选择空槽并点击“准备创建角色”才调用 `onTemplates({epoch,selection_id})`。同一 lobby 请求至多一次；结果须为 `{status:'ready',templates}`。同身份同步状态 `selection.creation_templates` 的 loading/ready/unavailable 也可驱动结果。已有 ready 缓存的再次明确准备不重发模板读取。
- 模板严格四条、到达顺序 `[0,1,2,3]`、仅 type/str/dex/aim/luck/points 六键；四属性与 points 严格 u16。缺项、重排、多项、未知字段或无效数值不合成默认值。读取失败或坏模板不可盲目重试，提示取消当前选角。
- 类型按原索引显示迪特、简、芬莉、波伊。外观显示三个实际 u16 候选，分别为 `[8569,23017,22176]`、`[10719,23938,32736]`、`[5624,19848,19008]`、`[605,21928,24288]`。未命名颜色或性别，不把 0/1/2 索引当提交值。
- 四属性按实际模板加减，每次一步；不低于对应模板基线、不高于 65535，剩余点不负；`sum(final-base)+remaining=template.points`。未硬编码实服观察到的基线 4 / 点数 5。每次切换类型，包括再次选择同类型，重置属性、点数、外观与名称。
- 名称输入保留原值及大小写，不 trim、不 casefold；仅本地放行 2–12 位 ASCII 字母数字，拒绝空格、中文、下划线、末尾换行及其他字符。明确说明后端仍须执行实际过滤和重名检查。输入格式通过不是创建许可或成功。
- `ui.preview` 留出预览容器，当前只显示“原角色预览资源尚未接入。”；无假图片，也不依赖 T169 未提交结果。root 可后续接入原资源。

## 创建意图与结果

未提供 `onCreate` 时，明确显示“创建尚未开放；当前仅可准备角色草稿。”，提交按钮禁用。提供回调后仍须分完全部点数、有效本地名称、当前上下文和 `crypto.randomUUID()` 可用；缺失、抛错、非 UUID v4 或复用已结束请求 ID 均不提交，不使用弱随机后备。

提交一次且只传：

```js
{epoch, selection_id, slot, type, head,
 attributes: {str, dex, aim, luck}, name, request_id}
```

点击后同步锁定；回调 resolve 仅表示 HTTP 调用结束，不宣称已创建、存档成功或进入地图。回调异常置为本地 unconfirmed，并等待正常状态同步，不自动重试。

接受顶层 `creation_operation`，或 `character_selection.creation_operation`，形状为 `{epoch,selection_id,request_id,status}`；可带其他后端字段，组件不提交它们。状态严格识别 pending / created_unverified / name_taken / slot_occupied / unconfirmed。同 epoch/id 的刷新初始 operation 可用于恢复锁定；已有请求只接受相同 request_id，旧上下文、旧 ID、已退回的请求和 pending 回退均忽略。收到明确终态后，迟到 HTTP 不得覆盖它。unconfirmed 可由后续实际终态解除不确定性。

pending、unconfirmed、created_unverified 均禁止重新提交和用本地返回按钮清锁。created_unverified 明确提示存档尚未核验、不重复创建、不自动入图。name_taken / slot_occupied 显示后端拒绝结果，允许用户核对后明确“返回角色选择”并重新准备新意图；旧请求 ID 退休，不能覆盖新请求。slot_occupied 对应槽另保持同 lobby 禁选，旧 02 空列表与 HTTP 成功不能解锁；只在新 epoch/selection_id 解除。刷新恢复的拒绝若携带 slot 则锁该槽，若无法确定槽则保守锁全部槽。root 确认真正重新读取 02 会换 selection_id，故不增加模糊的刷新标记。

“返回角色选择”在未提交时仅清本地草稿，不调用任何回调、不发 05/04，也不冒充原客户端取消后 02 刷新。模板请求仍由后端会话拥有；返回后迟到 HTTP 或同步 ready 只可更新可用缓存，不自动重开表单。

## 生命周期与接线责任

不同 epoch/id、退出 selecting、完整角色列表内容变化、模板内容变化均撤销旧草稿。待提交操作的锁独立于草稿，不能借同 lobby 角色列表变化绕过。离开 selecting 清草稿并撤销旧异步，但同身份已提交操作和拒绝槽锁保留；若相同身份意外重现，也不能借退出/重入绕过锁。新身份才清会话锁。模板请求令牌带 generation/epoch/selection_id，迟到的成功或失败不污染新上下文。模板同步 ready 优先于旧 HTTP 结果。setState 忽略更小 epoch / 同 epoch 更小 selection_id。

root 适配器仍须按真实 SSE/HTTP 身份和流代际顺序分发状态。没有服务端版本序号的同身份乱序整份快照，不能单凭此 UI 重建因果顺序。组件不拥有网络连接、不独立核空槽关联资产、不提供完整名称策略、不编码 05、不解开服务端门禁；当前 02 未占槽也不证明没有遗留资产。

## 离线验证

全部数据明确 synthetic；模板用 11/21/31/41 等基线和 2–5 点，非复制实服 4/5。使用轻量 DOM 事件桩，实际调用 input/change/button 处理器；桩禁止 innerHTML，不是完整浏览器布局、焦点或可访问性验收。

|命令|结果|
|---|---|
|`node --check web/character-creation-ui.js`|PASS|
|`node tests/js/test_character_creation_ui.js`|23 组 PASS|
|`node tests/js/test_character_selection_ui.js`|既有 20 组 PASS|

覆盖实际名称输入/加减按钮/切类型/切外观、基线与 u16 饱和、零预算、点数守恒、未开放提交、安全 UUID 缺失与抛错、一次意图和精确请求形状、全部终态、已知拒绝后新意图、拒绝占用槽保守锁、退出后同身份重现仍锁定、网络不明不重发、旧模板与 HTTP、退回/换代/退出/角色列表和模板改变、完整记录拒绝、同步结果覆盖迟到 HTTP、状态恢复锁。

首轮测试捕获模板失败后提示未重绘：失效草稿递增 generation 后 finally 的旧令牌检查阻止绘制。已在当前归属的结果处理分支立即重绘并重跑通过，未修改预期掩盖失败。另自审修正 `<select>` 外观候选先更新 option 再设置 value，防止真实 DOM 在切类型时丢掉新选择；名称检查额外覆盖末尾换行，避免 JS `$` 对末尾换行的宽松语义。

没有全仓默认回归、浏览器截图或实服验收；由 root 负责主审、公共接线与真实验收。
