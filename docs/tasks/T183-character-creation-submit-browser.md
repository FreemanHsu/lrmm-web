# T183 · 创建提交离线真实 Chrome 验收

2026-12-07。root 分派，仅新增 `tests/browser/test_character_creation_submit_browser.py`、`tests/unit/test_creation_submit_browser_harness.py` 与本任务单。基线 HEAD `e545201b646f5c24502f7d185fa1b70f694af7fc` 加当前未提交 T178–182 接线；root 确认三个前端 JS 冻结、权威 unconfirmed 终态锁存补正已完成。没有修改生产文件、旧证据、根总文档或 Git。

## 结果与证据

`var/t183-creation-submit-browser-03` 完整通过。Chrome `159.0.8154.58`；正常 index、原 `onCreate`、原 `LiveConnection.post` 和浏览器 fetch 全部保留。输入、radio、下拉、加点、提交、返回与取消使用真实 DOM。对禁用按钮使用原生 DOM `click()` 检查没有调用；没有替换 UI 方法、回调、fetch 或连接方法。

|轮次|结果|边界|
|---|---|---|
|`-01`|环境失败|沙箱拒绝绑定随机 loopback 端口；未启动 Chrome/监听服务。报告保留，cleanup=false 表示未创建，非残留进程。|
|`-02`|工具时序失败|获准提权，仅启动隔离静态服务与 Chrome。not_submitted、queued/pending、取消已通过；工具看到面板隐藏就注入下一 epoch，但正常取消尚在异步完成，随后 offline 正常清面板，导致下一准备超时。未归为生产缺陷。浏览器/自有服务关闭，源稳定。该轮 failure 截图视口未包含顶端横幅，仅文件名标明 synthetic；不能将其用于实服证据。|
|`-03`|完整通过|工具等正常 `disconnectOnline` 完成文案后再注入下一场景。13 张局部图均含 OFFLINE SYNTHETIC 横幅；174 个源/静态文件起止 SHA 相同，HEAD 起止相同。|

通过轮报告 SHA-256：`361cf9c5e69392a33b6c1398de82cdea067c0c3bd4b106f616a87aa3468458d6`。报告收录逐张截图 SHA-256，已全部独立复算并抽查未提交保稿、新列表、权威未知三张图；画面完整且标识明确。48 次本地静态 GET、13 次本地拦截 API（6 create、6 templates、1 cancel）；6 个 create UUID 全为不同 v4 UUID；0 select、0 blocked request、0 WebSocket、0 pageerror。唯一 console error 是刻意拦截返回的 HTTP 409。浏览器连接已断开、自有 server shutdown/server_close 且线程已结束；不关闭其他服务。

源码集合覆盖工具自身和 `web` 下全部 173 个实际静态文件，包括正常页面执行的所有 JS、内联 HTML/CSS、资源 manifest、预览图片等；不只散列三份修改 JS。没有导入旧 live helper 或读取配置/原始客户端源。任务单在采样完成后编写，不进入浏览器运行源摘要。已通知 root 可解除前端/静态源冻结。

## 请求隔离与证明范围

只创建自己的 `127.0.0.1:随机端口` 静态 HTTP server，明确拒绝 18800。浏览器路由仅允许精确自身 origin、无 query/fragment/编码绕过、启动前静态白名单 GET；服务端二次检查白名单、解析后 web 目录边界，并拒绝所有 POST/API。service worker 被禁用，WS 路由单独拒绝并计数。其他 origin、localhost 别名、任何未知路径以及 login/config/state/events/select/delete/move 等均禁止。

仅 `/api/characters/templates`、`/api/characters/create`、`/api/characters/cancel` 的 POST 允许进入 Playwright 本地拦截，记录合成 body 并 `route.fulfill` 或暂存至晚到响应场景；它们从不 `continue` 到任何服务器。HTTP 409 是真实浏览器 fetch 看到的合成 HTTP 拒绝，**不是网关/Manager 真实拒绝**。合成 name_taken/created_unverified/0+listed 等权威状态通过原 `LiveConnection.sync` 注入，不使用真实 SSE。没有账号配置、真实 config、游戏连接、SQL、05、实际创建或保存验证，也不宣称 fullHTTP/SSE/后端端到端通过。

页面主区域和两个验收组件都明确显示 `T183 · OFFLINE SYNTHETIC · 无实服 / 无真实创建`。角色 `Existing0`、`SynthNew1`、所有模板、属性和结果均为工具内构造的合成数据。异常报告只保留类型、阶段和文件 basename/行号，不保留 URL、错误原文、请求 headers 或潜在 secrets；成功请求记录也仅来自工具允许的合成数据。Chrome 使用临时隔离上下文和禁后台网络参数；网络结论限于受路由约束的页面请求，不把它扩大为对操作系统全流量的审计。

## 实际 DOM 断言

1. 准备空槽1时，正常 `onTemplates` 经原 post/fetch 取得合成四类模板。正常 `onCreate` 的 create body 精确包含 epoch/selection_id/slot/type/head/attributes/name/request_id，实测 `slot1/type0/head8569/str11,dex23,aim31,luck41`、安全随机 v4 UUID；不会改造回调制造通过。
2. HTTP `not_submitted` 退休原 UUID，完整草稿 JSON 不变、名称可编辑、提交恢复可用。validator 的 `<b>` 文字按 textContent 原样呈现，没有 HTML 标签注入；再次提交换新 UUID。
3. 注入 queued/pending 后，创建表单/返回/重复提交及已有角色确认禁用，取消可用。迟到 not_submitted 不能清掉权威 pending；正常取消发出唯一合成 cancel fetch，完成后两面板隐藏。
4. 本地拦截 HTTP409 先产生本地 unconfirmed；随后注入 name_taken 可以选择旧角色，但同 epoch/selection_id 的创建意图仍禁止再准备/提交，即使先点返回也不解锁。此项验证客户端处理，不验证真实服务端拒绝。
5. 合成 `created_unverified/result=0/listed=true` 后旧列表锁定；新 selection_id 显示 `SynthNew1` 且没有默认选中、`live.ready=false`。明确点击新角色 radio 才启用进入按钮；从未点击进入或发 select。文案保留“存档尚未核验”；同 epoch lastResult 禁止再次创建。
6. 旧 epoch 的 HTTP not_submitted 晚于新 epoch 完整草稿抵达，不能改变新草稿、operation 或提示。
7. creation_previous 与 creation_unavailable 只禁止创建，已有角色仍可明确选择。同 epoch creation_last_result 禁建，跨 epoch 只展示历史未核验提示并允许准备新草稿。
8. 权威 unconfirmed 后同 UUID 的 created_unverified/name_taken/slot_occupied/cancelled 均不能覆盖两个 UI 的 unknown 终态，也不能解开选角锁。

本轮只抽查三种预览组合 `(type0,8569)/(type1,23938)/(type3,24288)`，逐项核对生成 PNG hash、natural/display 尺寸、父容器完整边界和 pixelated 样式，并由实际下拉控件切换。没有重新宣称 12 资源全量或 Windows 动画/显示模式一致；历史 12 预览范围仍见 T174。

## 独立守卫检查与复跑

`python -m unittest discover -s tests/unit -p 'test_creation_submit_browser_harness.py' -v`：5 项通过。覆盖 inert import、精确自有 origin/静态/API 边界、18800/远端/config/WS/未知操作禁行、新输出目录拒绝覆盖/符号链接越界、body/UUID 形状、完整脚本源哈希范围。测试不启动浏览器/网络。

复跑必须使用新的目录：

```sh
.venv/bin/python tests/browser/test_character_creation_submit_browser.py --output var/t183-creation-submit-browser-NN
```

本机沙箱无法 bind 时，需要仅为该工具启动自有随机 loopback 静态 server 和 Chrome 的权限；两次实际提权调用均获自动审核允许。没有绕过拒绝或申请访问真实网关。旧失败目录和通过目录均保留，由 root 审查后归档。
