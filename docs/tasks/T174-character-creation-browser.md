# T174 · 角色创建准备界面离线真实 Chrome 验收

2026-12-07。root 分派，基线 `6ba14872e99e974e8bc87ca1a3e8f0a945f1dd42` 加 root 未提交的 index/world-player/创建预览接线。只新增本任务单与 `tests/browser/test_character_creation_browser.py`，证据写入独占 `var/t174-character-creation-browser-*`。未改生产代码、JS 测试、网关、配置或其他任务文档；未访问真实网关、游戏、SQL、原客户端源资源或配置。

有限离线真实 Chrome 验收已完成。-03 发现 authoritative `creation_templates.status=loading` 时仍可选角的客户端缺口；root 修复后 -04 完整复验通过，loading/unavailable/未知状态均禁角色确认且保留取消，ready 后允许明确选择。原缺口证据保留，不以受控假服务器拒绝冒充防护通过。准备交互、12 原资源预览、未开放提交和旧异步隔离均在 -04 复验；没有真实创建或实服验收结论。

## 验收轮次与证据

|输出目录|结果|说明|
|---|---|---|
|`var/t174-character-creation-browser-01`|环境失败|sandbox 在自有随机 loopback 端口 bind 时拒绝 `Operation not permitted`；未启动 Chrome/监听服务。原报告保留。|
|`var/t174-character-creation-browser-02`|测试时序失败|受控提权启动离线静态测试；完成 12 预览和完整草稿。测试第二次 phase 切换误给更旧 epoch=174，组件正确忽略后断言失败；不是生产缺陷。浏览器/自有 server 关闭，原截图和报告保留。|
|`var/t174-character-creation-browser-04`|修复后完整通过|Chrome `159.0.8154.58`；loading/unavailable/unknown 禁角色确认、取消可用；ready 可明确选角；零 synthetic select 回调。16 图、12 预览，起止源 hash 稳定，所有网络边界和清理通过。|
|`var/t174-character-creation-browser-03`|执行通过，loading 缺口已记录|修正测试使用当前 epoch 后全程执行；Chrome `159.0.8154.58`，16 张截图、12 预览、55 次本地静态 GET。无 pageerror/console error/阻断请求/API/WS/远端页面请求；浏览器和自有 server 全部关闭。|

复跑必须指定新目录，不覆盖证据：

```sh
.venv/bin/python tests/browser/test_character_creation_browser.py --output var/t174-character-creation-browser-NN
```

`report.json` 含起止 UTC、HEAD、所有所列生产/测试源与全部生成预览目录文件的起止 SHA-256、逐张截图 SHA-256、原资源尺寸、实际静态请求清单、白名单摘要、synthetic 回调记录及清理结果。-03 与 -04 各自起止 HEAD 相同，全部源摘要稳定。-04 测试文件已改为严格断言 root 新守卫；-03 哈希对应修复前测试和源码，不能当作当前代码的复验。任务报告写在采样结束后，不进入该次源哈希集；避免自己报告写入制造漂移。root 已在采样结束后收到可解除源码冻结的消息。

## 安全与证据边界

仅创建自己的随机 loopback 静态 server（各轮地址记录于报告，现均已关闭），明确排除 18800。Playwright 路由只允许自身 origin 的 GET 且路径属于启动前已有 web 静态文件白名单；拒绝 `/api`、其他方法、其他 origin，WS 单独关闭并计数；service worker 禁用。服务端另检查路径和解析后的目录边界，POST 拒绝。未调用现有服务的启停操作。

实际原版 index 和脚本先正常初始化，待 `worldPreview.live`、选角 UI、创建 UI、gameplay 都存在后才注入明确 synthetic 公开状态。只替换此页的 `LiveConnection.post` 为受控回调记录器。没有调用真实 HTTP API、SSE 或 Manager。`synthetic_posts` 中的 `/api/characters/templates/select/cancel` 是内存中的回调参数，不是网络请求；无 create 回调挂到正常页面、无 05、无真实角色创建。

模板明确使用 synthetic 基线 `11+type / 21+type / 31+type / 41+type` 和 `2+type` 点，角色为完整 synthetic `Existing0` 记录，非实服账号记录。单独的 `#synthetic-hook` 实例为 pending/unconfirmed 测试提供假 onCreate 回调；这部分截图和回调仅证明组件锁定，不证明真实发送、结果或存档。

## 已验收的实际 DOM 行为

1. 正常 index 同时初始化两组件；初始隐藏，selecting 显示两者。已有槽不能准备创建，空槽无默认选择；真实 radio/check 后点击准备才一次读取模板，参数精确 epoch/id。
2. loading 时重复准备禁用。返回后迟到模板 HTTP 和 synchronized ready 都不自动重开；再次明确选择空槽可使用缓存，不重复读取。
3. 逐一实际选择四类 type 和三种 head，共 12 组合。新类型重置属性、预算、外观、名称；选项值是实际 u16 head，不是索引。
4. 真实 plus/minus 按模板基线和点数预算加减；基线处减号禁用、预算用尽加号禁用，最终 `str11/dex22/aim32/luck41` 且 remaining=0。
5. 名称 input 保留大小写和前后空格，通过 aria-invalid 明确格式状态；空格/中文/下划线/单字符/13 字符无效，`AbC123` 有效。说明仍要求后端过滤和重名检查。未宣称浏览器单行 input 会保留换行；该项既有 JS 测试另覆盖。
6. 正常页面 `onCreate` 严格为 undefined；即使全部点数分完、名称有效，仍显示“创建尚未开放”，提交禁用；DOM disabled click 不产生调用。
7. entering/offline 清理并隐藏两面板及旧草稿，不伪称 ready。新 epoch 对旧模板响应无效；真实 cancel 按钮经现有回调立即清理，迟到模板不重开。
8. 独立 fake onCreate 的 DOM 点击只记录一次请求；pending 和 unconfirmed 均锁输入/返回/重复提交，不重发。错误文字不含回调异常原文。

## loading 选角缺口

-03 复现：同步 selecting/epoch174/id1 → 空槽1准备 → 同步同身份 `creation_templates:{status:'loading'}` → 已有槽0 radio 可选 → “进入游戏”enabled → 点击调用 synthetic `/api/characters/select`。

-03 仅另外验证将受控回调 reject 为 `serverRejected=true` 后，选角 UI 清选中、显示“选择未完成”，不进入 uncertain；没有真实服务端拒绝证据。该轮没有 loading guard。

root 随后修复 `web/character-selection-ui.js`；-04 测试改为严格断言 loading 下 radio/Enter 禁用，Cancel 启用，disabled DOM click 不调用 synthetic select。模板 ready 后实际选择已有槽，Enter 启用；unavailable/unknown 再次禁确认并保留取消。全程 synthetic select=0，报告 `selection_during_template_loading.client_guard_status` 和 `selection_unavailable_unknown_guard` 均通过。服务端守卫由 root 独立审查/验收，本任务未实测。

## 原资源、完整显示与样式

读取的仅是仓库已生成 `web/character-creation/character-creation-preview.json` 和 RGB565 PNG，不回读 manifest 指向的原源路径。12 PNG 逐个 SHA-256 与 manifest.output_sha256 一致，任何缺文件会直接失败、不造占位图。

Chrome 中逐项等待 `complete && naturalWidth>0`，匹配当前源文件；natural 尺寸与 manifest.crop 的宽高一致，实际 display 尺寸等于 natural，图片边界完整位于预览父容器，`image-rendering:pixelated`，无资源不可用提示。四类尺寸依次 `41×95 / 39×90 / 43×84 / 46×73`。12 张资源截图均有明确 OFFLINE SYNTHETIC 横幅。目视抽检完整草稿及四类各一图，头脚完整，原像素角色较小但清楚，无伪装满屏原客户端布局。

名称输入实测黑字白底、`13.3333px Arial`、153×21px；与深色页面其他控件风格不同，但文字清楚，不作为输入故障。root 已收到该结果供样式评估。

- `01-loading-offline-synthetic.png`：模板读取阶段（创建面板）。
- `02-preview-type*-head*-offline-synthetic.png`：12 原资源选项。
- `03-complete-draft-unopened-offline-synthetic.png`：预算分完、名称有效，提交尚未开放。
- `04-hook-only-pending-offline-synthetic.png` / `05-hook-only-unconfirmed-offline-synthetic.png`：仅 isolated fake callback 的状态锁。

没有真实 03、05、创建成功、存档、原 Windows 对照、移动端或完整游戏验收结论。
