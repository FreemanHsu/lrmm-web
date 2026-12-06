# T210 · 宠物召唤真实 Chrome 离线验收工具

2026-12-07。任务上下文基线 `98181f2` 加 root 正在集成的 PetUI 工作树；不钉旧 HEAD。交付只有 `tests/browser/test_pet_summon_offline.py`、`tests/unit/test_pet_summon_browser_harness.py` 和本任务单。没有修改 web、gateway、缓存、配置、Git 或其他测试。

## 当前交付结论

**工具准备完成；本子任务没有启动 Chrome 或静态服务，没有浏览器 PASS 证据。** 已运行纯离线守卫 **7/7 PASS**，并用 Node `--check` 验证两段嵌入 JavaScript 语法。首次守卫运行的 hash 测试错误来自测试夹具把 ROOT 改成 `/` 后查找不存在的测试文件，已改成 mock hash 输入集合；最终七项通过。没有运行游戏 API、外联、SQL 或真实召唤。

root 审查后使用独立新输出目录运行：

```text
.venv/bin/python tests/browser/test_pet_summon_offline.py --output var/t210-pet-summon-browser-01
```

重复验收必须换一个不存在的新目录后缀，不能覆盖旧证据。无 `--live`、任意 URL 或复用网关模式。工具不会访问 18800、停止已有进程或复用已有浏览器。有限执行完即关闭本次 Chrome 和静态服务。

## 隔离与生产实现边界

读取正常 `web/index.html` 及其全部真实脚本，等待其自然构建 `worldPreview`、`petUI`、`gameplay`。直接使用页面创建的 `worldPreview.live` 和 `PetUI` 实例，不复制组件、liveEvent 或 owner reducer，不提取改写生产源码。合成完整快照通过真实 `LiveConnection.sync` → `hydrateLive`，事件通过真实 `LiveConnection.event` → `liveEvent`。实际 select/change 与 confirm/cancel 按钮由 Playwright 操作。

仅替换 transport：`live.post` 记录内存对象并返回可延后完成的 Promise；`live.get` 仅接受 `/api/state` 并返回合成快照；内存 `EventSource` 调用生产 `openEvents` 的 onopen。异常恢复仍执行实际 `refresh/close/openEvents/sync`，可检测重复刷新。模拟 POST/GET 不调用 fetch，也不产生任何 HTTP/API 请求。SSE 名称指合成事件分发，不代表真实浏览器 EventSource 网络实现。

只有本次随机 `127.0.0.1` 端口可服务白名单静态 GET，显式拒绝 18800；白名单复用 T198 canonical URL 守卫，任何 API、外部 URL、其他动词、路径编码/穿越都拒绝。浏览器 route 和服务端均守卫。service worker 禁用；WebSocket route 全拒绝；页面 fetch/XHR/WebSocket/sendBeacon 入口拒绝并计数。真实正常脚本与资源仍通过浏览器资源加载器读取。此隔离不等于全操作系统网络审计。

截图把实际召唤面板移动到独立包装区，持续保留红色 **OFFLINE / SYNTHETIC — 合成 UI 验收 — NO ACTUAL GAME** 标题及中文边界说明，裁剪只含该包装区。没有克隆面板或重绑生产事件。截图是组件可操作性证据，不是原页面整体布局验收；页面的其他“服务器”文字不改变其合成性质。

## 有限验收清单

|场景|期望|
|---|---|
|正常离线初始态、合成完整空宠物态|确认按钮禁用，零模拟 POST|
|variant0 存活源、空目标真实 select，未发送 cancel|选中可确认；取消清选择，零模拟 POST|
|真实按钮连续两次点击、模拟 pending 收据|仅一次模拟 POST；expected_source 全量等于选中行，expected_target=null；HTTP 不改 roster|
|合成 owner_pets 源移走/目标出现，随后合成 pet_operation confirmed|只 owner 变化仍 pending；相关 confirmed 后显示已确认，解除 busy|
|同槽源 generation 增长|生产 owner reducer 清选择并禁用确认|
|合成 confirmed 事件先到、HTTP pending 后到|终态不降级，不触发刷新|
|模拟未知错误|显示 unconfirmed；真实 refresh 路径仅一次，只有一个模拟 GET `/api/state`，不重 POST|
|新 epoch 快照后旧 HTTP、旧 epoch 事件、旧 stream 事件|旧结果不污染新 world|

全部通过预期报告为 8 个场景、7 张截图、4 次合成 POST、1 次合成 GET；未模拟任何真实游戏包或 SQL。源 `origin:{synthetic:true}`、名称及所有展示宠物均为人为构造，不是实际宠物资产。confirmed 仅验证 UI 收到合成终态后的行为，不证明 8D/8F/BC 双证或后端正确性。

## 证据与收尾

`report.json` 包含 Chrome 实际版本、启动/结束 UTC、正常加载脚本清单、静态请求路径、所有被拦请求计数、页面/控制台/HTTP/WS 错误、合成请求正文及事件列表、7 张截图 hash、启动前/结束后全 web 静态文件及工具/守卫文件 SHA256、实际加载缓存资源 hash、browser/server 关闭状态。

只要发生禁止网络尝试、页面错误、响应错误、资源/源码 hash 前后变化、未关闭本次服务/浏览器，验收失败。执行期间 root 应暂停修改相关源文件和缓存；只钉本次执行前后实际文件，不依赖提交基线。fresh output 与静态资源/请求/报告/截图预算限制沿 T198 风格；不提供恢复实服模式。失败时尽量保留已完成检查与模拟请求清单，不覆盖旧输出。

纯守卫复核命令：

```text
python3 -m unittest discover -s tests/unit -p test_pet_summon_browser_harness.py -v
```

本子任务有限交付结束；root 后续负责运行 Chrome、检查截图和判定生产集成结果。

## root实际Chrome验收
实际Chrome159.0.8154.58，01/02两轮均8个合成场景通过、7截图、4内存POST+1内存GET；零API/外部/WS/page/console/response错误，浏览器/随机静态服务关闭，源hash稳定。root复算192源文件、47加载缓存和7截图，查看选择/未确认画面。01发现未确认后仍附“正在等待”文案及浅色测试底板，root改为“请同步当前连接并核对宠物状态”及深色测试底板，Node原用例+15独审复验，02再次通过。两报告均按原工作树指纹归档evidence/t210-pet-summon-browser-01/02，不改写01。
合成origin/宠物/HTTP/SSE仅演示生产UI和同步路径；不证明8D/8F/BC实际发生，更不是宠物存档。网关后端仍未重启，真实召唤待合法新样本。
