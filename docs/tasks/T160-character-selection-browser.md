# T160 · 离线 Chrome 选角面板与主接线验证

状态：限定离线验证通过，待 root 主审；不代表实服选角或创建验收。未修改生产文件、其它测试或提交 Git。

## 范围与隔离

- 新脚本 `tests/browser/test_character_selection_browser.py`；导入 inert，必须显式传入尚不存在的 `var/t160-*` 目录。
- 仅读现有 `web/` 缓存，由自有 `127.0.0.1:0` 静态服务器提供；实际端口 65234，不接触 18800。处理器拒绝 `/api`、POST 和离开 web 根的路径。
- 实际 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`，无头 Chrome **159.0.8154.58**，独立 context、service workers 禁用。context 只允许该 origin 静态 GET，拦截全部 API、其它方法、远程页面请求、WebSocket；任何此类尝试都会使测试失败。
- 页面必须实际加载到 `window.worldPreview.live`、`window.characterSelectionUI` 和 `window.gameplay` 存在，未替换生产组件或入口文件。
- 通过真实 `LiveConnection.sync/event` 注入明确合成快照：standalone/selecting、ready=false、connected=true、metrics/latest 空、world=null；角色数据也是合成。当前 live 实例 `post` 仅记录固定 select/cancel 意图并返回受控 Promise，无 fetch。
- 未读取 config.local、凭据或原客户端，未真实登录、访问实服、SQL、发送 Manager 06/05 或资产操作。finally 仅关闭此脚本自己的 browser/server。

## 浏览器检查

1. 零角色快照恢复三个空槽，没有可选 radio，进入按钮禁用。
2. 两角色仅占槽 0/2，槽 1 明确空槽；实际 radio/check 与进入按钮点击产生精确 `{epoch:160,selection_id:2,slot:2,name:原字符串}`。禁用按钮的 DOM `.click()` 不重复发送。
3. 恶意名字 `<img src=x onerror="window.syntheticXSS=1">` 按字面显示，无 img 节点或执行；此输入故意超过后端名字长度约束，只验证 DOM 安全，不声称后端接受此名字。
4. 模拟 HTTP submitted 后仅显示等待服务器入图、ready 仍 false；同一 lobby 的 waiting 快照不解除已提交锁。独立恢复 submitted 快照也保持等待。
5. 旧 epoch、同 epoch 更小 selection_id 的事件不改当前选择；新 lobby 清理选择，旧提交 HTTP 迟到不能锁新 lobby。
6. 选择 HTTP 未回时通过实际取消按钮发送 `/api/characters/cancel {epoch:164,selection_id:6}`；HTTP await 前撤销 stream/generation、ready=false。仅收到明确模拟取消 HTTP 成功且完全没有 SSE 时，普通登录/选角登录重新启用、退出禁用，面板/world 清理。随后旧选择 HTTP 返回也不恢复面板。
7. 明确模拟拒绝后清选择并允许用户重新选；不明回复锁存 uncertain，提示不会自动重发，进入按钮禁用。
8. 新 lobby 清 uncertain；entering phase 隐藏并清旧面板，不能凭 phase 设置 ready。

## 执行与证据

- 导入检查：`.venv/bin/python -B -c 'import runpy; runpy.run_path("tests/browser/test_character_selection_browser.py", run_name="t160_import_check")'`，通过，未启动服务。
- 经工具审批执行：`.venv/bin/python -B tests/browser/test_character_selection_browser.py --output var/t160-character-selection-browser-01`。
- 时间：2026-12-06 20:44:21–20:44:23 UTC（北京时间 12-07 04:44）。首轮 **PASS**，8 组记录、6 个明确模拟意图；42 次自有静态 GET；真实 API=0、WebSocket=0、远程页面请求=0、blocked_requests=0；pageerror/console error 均为空。
- `var/t160-character-selection-browser-01/report.json` 保存全步骤、实际模拟 body、静态请求路径、Chrome 版本、开始/结束 HEAD 与 10 文件 SHA-256。开始/结束 HEAD 均 `0c491d3e4c813c17f541015456f69c5c129f8465`，所有指纹相同。
- cleanup：browser_closed=true、server_closed=true；server shutdown/close 后线程 join 已结束。
- 同目录 5 张 PNG：`01-empty-offline-synthetic.png`、`02-sparse-literal-name-offline-synthetic.png`、`03-submitted-waits-offline-synthetic.png`、`04-uncertain-no-retry-offline-synthetic.png`、`05-new-lobby-clears-offline-synthetic.png`。已实际逐张视觉查看：文字清晰、状态与按钮一致、恶意名字字面量可见，每张均完整包含红底“离线合成 / OFFLINE SYNTHETIC · 无实服 / 无真实 API”。root 另行主审。
- 脚本/本文 `git diff --check` 通过。默认回归由 root 记录，本文不冒充执行。

## 核心源指纹

| 文件 | SHA-256 |
| --- | --- |
| web/index.html | 5a9f2e0f7705b603eff457927113234bf3416b87cdf8166c95adb741acc50b54 |
| web/world-player.js | 6773b23788a99db7dd21763f409218b92c46c4ced927a3c91ba84474d2448fa3 |
| web/live-connection.js | 515ffa11933ba95adcb68ca94c2038b8148b25be2b5b50433058716355585b47 |
| web/character-selection-ui.js | f25abb9be93d641a466ae87de2bee6eba368cad9033e4fb786b6ba7ad7ee3e68 |
| gateway/client.py | cf7b601860a0403cd3b76ac05a50b3e2523e13dddae3882233413ce41dc7fcc5 |
| gateway/standalone.py | 2954a9507e0fac343524530244596542adffe255a3a1114b85fb29fd41f3e40c |
| gateway/character_selection_session.py | bdec6a2d93b8290a7689613c0d14635571fbc2faa83d98e7bcf58a82bc42698e |
| tests/browser/test_character_selection_browser.py | 15d5671e3840141040db4e76193edc2d06604365a017d26a853b4f4787d127fb |

## 未验证边界

这是实际 Chrome 的 DOM/主 controller 验证；sync 恢复不等于 HTTP reload/真实 SSE 重连。未通过真实选角登录按钮认证，也未调用刷新按钮的 config/state/EventSource 网络路径；相关顺序的独立离线审查见 T159。真实后端校验、Manager 列表/断线/90 秒等待、06 与 Zone、跨标签实际竞态、存档与资产均未在本任务验证。Chrome 页面请求隔离证据不宣称审计了操作系统或浏览器自身的全部后台网络。
