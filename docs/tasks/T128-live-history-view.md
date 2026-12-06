# T128 自动恢复历史的只读真实浏览器观察 helper

分派基线为 HEAD `3324f24` 加未提交 T124。仅交付 `tests/browser/transfer_history_view.py`、对应纯测试 `tests/unit/test_transfer_history_view.py` 与本任务单；T118 main 的调用钩子由 root 管理。已阅读 CURRENT、CONTRACTS 的 T124、inventory_history、live-connection、world-player、T118 Probe 及 Bridge.http。未运行真实 helper、T118 main、游戏、18800 或 SQL；本任务当前仅准备与离线验证，等待 root 审核和调度。

## 调用与边界

由 root 在 T118 已验证 `automatic_recovery_no_replay` 后、任何手动 logout 前调用：

```python
result = await verify_history_view(probe, output_path)
```

`probe` 必须是原真实、同进程且仍完整就绪的 T118 Probe；helper 不创建或登录 Probe，不操作 TCP、游戏或 SQL。`output_path` 是 root 已建立的仓库 `var/` 子目录。返回 safe dict 供 root 放入总报告，root 必须检查 `status == 'passed'`、`real_browser is True` 和 `cleanup_complete is True`。原始来源哈希、独占操作权与最终资产/SQL 验证仍由 root 负责。

helper 没有 main/CLI；导入仅定义常量、类和函数。Playwright 延迟导入。Chromium 通过 `LRMM_CHROME` 或 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` 启动，使用 `--disable-background-networking`、`--disable-component-update`、`--no-first-run`，报告记录实际 `browser.version`。禁用 service worker 与下载接受。

## 只读 HTTP 与浏览器请求隔离

同一事件循环中建立独立 `127.0.0.1:0` HTTP 表面，动态获取端口；不实例化 Bridge、不调用 `probe.api_post`，不改 `bridge.HTTP_PORT`、settings、配置或文件中的端口。只允许精确 `/api/state`、`/api/events` 与 WEB 内受限静态文件 GET。state 直接 JSON 序列化当时 `probe.state()`；不构造假状态、不删改响应来制造通过。

服务器在读请求体前无条件拒绝所有 POST；其他非 GET、外部 Host/Origin、绝对 URL、query/fragment、Upgrade、传输编码与 GET body 同样拒绝。静态文件经 URL 解码、隐藏/上级路径拒绝、resolve 与 WEB 范围检查，限网页、JS/CSS、图片、字体及音频后缀。`/api/config` 和 JSON 文件不在白名单，不提供 token。不存在的 favicon 仅返回204。

浏览器 context 的 route 再独立限制同 origin GET，只放静态、state、events 与 favicon；POST、其他 API、外网、query/fragment 均 abort，WebSocket 独立关闭。任何被阻止请求、HTTP错误或页面错误都会让验收失败，报告仅保存数量、HTTP状态码或异常类名，不保存 URL/请求头/响应体/错误详情。没有 console、HAR、trace、完整页面 HTML 或完整 state 报告。

SSE 仅订阅传入 Probe 的既有 listeners，传输已有事件或协议心跳，不生产 snapshot/phase/资产事件。**当前 T118 Probe.emit 仅归档、不向 listeners 广播**，因此该观察可证明真实 EventSource 建连与真实 state hydrate，不能作为 SSE 增量投递验收。三个阶段都明确调用生产 `worldPreview.live.refresh()`，由该实现建立 EventSource 并真实 GET state；没有 connect/config/login。

## 验收步骤与白名单证据

进入浏览器前及每次页面采样时，都验证真实 Probe 为 online/connected/ready、宠物和技能完整快照；历史必须是 prior_session 的 unconfirmed split，`original_epoch < current_epoch`，与 Probe 原归档 operation 完全一致，且严格对应既有 `18→79×1` 意图。真实普通3704必须为槽18×985、槽79×1；旧 bound operation 仍 unconfirmed 且只观察到18，当前 inventory_intent/world.inventory_operation 为空、旧 ID 未进入当前 requests，实际83计数为1且原发送epoch匹配。

1. 加载真实 web，调用 refresh，等待生产 `live.ready` 与 transfer UI 的完整 ready 屏障。校验真实 world 历史和独立 UI previous 一致、当前 operation/flight 为空、没有锁、真实与 UI 两槽数量一致。DOM 必须包含“上次记录”“此前操作未完整确认；当前背包已重新同步，请核对后重新选择”与“不会自动重发，也不表示操作成功”，源槽可选。
2. 仅通过 DOM 选择79→18、填写数量1，断言形成可确认的新 merge 选择。**不点击确认**，随后点击取消并断言选择清空、确认按钮禁用、operation/flight 仍为空。检查零 POST、83仍为原来的1。
3. 再次生产只读 refresh，重验历史、数量、空当前操作与 DOM。
4. 完整 `page.reload()` 后再次生产 refresh，从真实快照重建同样历史；不依赖旧页面对象或 localStorage。

每次 checkpoint 仅返回白名单历史公开字段、epoch/phase/ready、两槽数量、当前操作/flight 是否为空、选择状态和 transfer 面板 DOM。`page.evaluate` 仅调用生产 refresh 或读取字段；没有注入 state、events、ready、world、UI.operation 等数据，也没有调用 UI.sync/event 来伪造观察。

截图仅截取转移面板，避免输出整页角色信息：

- `history-view-initial.png`
- `history-view-refresh.png`
- `history-view-reload.png`

拒绝覆盖这三张既有截图；helper 不单独写 JSON，返回结果由 root 保存。报告明确原 TCP split/断线恢复由 Probe 执行，浏览器只有只读观察与本地选择/取消；不将旧意图倒填为成功，也不声称浏览器发起原83。

## 错误与清理

所有主流程异常仅保存类名和固定 stage，返回 failed；不输出异常原文或完整 state。finally 独立关闭 context、browser、Playwright，然后停止临时 server、关闭并等待所有 writer、取消并等待 HTTP/SSE handler，清除仅本 helper 创建的 listeners；一个关闭步骤失败仍执行后续步骤。不会取消 Probe 的任务、调用 logout 或改动其期望连接状态。清理后再次检查真实 Probe 历史和83数未变。

没有模块端口覆盖，因此连失败路径也无需恢复共享端口；返回 `bridge_http_port_modified=False`。任何清理错误、剩余 handler/writer/queue、仍服务的 listener 或观察期间出现的禁用请求均使结果 failed。

## 离线验证

```text
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_transfer_history_view.py -v
8 tests PASS
```

纯测试使用内存 StreamReader/假 Writer 与 SimpleNamespace，**不建立 socket、不调用 verify_history_view、不启动 Playwright、不导入/构造真实 Probe**。覆盖静态路径和空 query/fragment、所有 POST 无条件拒绝、其他方法/外部Host/Origin/WS/非白名单 API 拒绝、state 委托、历史证据不一致拒绝、SSE取消与所有 owned handler 清理。源码 compile 与范围内空白检查通过。

尚未执行真实浏览器观察，不能据此宣布 T124 实服历史显示通过；交 root 逐段审查后，由其未来 T118 调用返回结果与真实三张截图提供证据。

## root真实执行
abd24c5 root独占角色，旧PID2490确认offline19后停止并由自身脚本清理，新的HTTP PID8446/parent8440/工具87910加载abd24c5，仅127.0.0.1。T118 --verify-recovery-ui实际单83拆1源85后中断，自动恢复epoch2通过；真实Chrome159首次读取/refresh/reload全部从当前Probe GET state，3 state GET/3 SSE建立/88静态GET，0POST/WS/error，清理完整。截图reload已root目视。没有浏览器发送经济请求，也没有SSE增量验收。

此次初始epoch1→自动恢复2→显式logout3→正常relogin4→offline5，无额外认证重试。自动恢复world.inventory_previous=旧unconfirmed，显式logout后历史按契约清空。T120 split只读32行保存通过；root独立审查后T121新merge一次83/双85，同ID/旧epoch409/refresh/正常重登通过；最终T120 merged31行、原31物品serial/稳定字段、8宠serial/位置及gold4172224835保持。HTTP最终offline epoch4（独立于Probe计数），操作权已释放，普通3704槽18×986/79空，806槽17×1未动。

证据docs/evidence/t128-history-live、t128-merge-live、t128-split-save.json、t128-merged-save.json。新源码与旧T118实验分开，未改历史证据。T130独立审查通过。
