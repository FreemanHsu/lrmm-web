# T232 — 复活只读窗口有限离线 Chrome 验收

2026-12-07。分派基线 `378ff24`；未执行 Git 命令，以本次源码 SHA256 清单作为实际运行指纹。独占交付 `tests/browser/test_pet_revive_offline.py`、`tests/unit/test_pet_revive_browser_harness.py` 及本报告。生产代码、公共 UI、缓存、网关与游戏状态未改。已读 README、CURRENT、CONTRACTS、T231/T230/T226 和现有 T210 harness/guard、PetReviveUI/JS 测试。

## 有限结论

**04 轮真实 Chrome 离线合成补验通过，待 root 独立复核新截图/证据。** 03保留为文案修复前行为证据，不能覆盖为修复后通过。 这不是实服服务回复、实际税率、费用、扣款、9F 复活、BE/A4 结果、持久化或原 Windows 视觉验收。没有实际 API、SSH、console、SQL、游戏包或 18800 访问；未操作其他进程。

使用正常 `web/index.html` 加载所有生产脚本，确认实际 `PetReviveUI` 和 `LiveConnection` 实例；保留实际 hydration、事件分派、刷新、互斥和 UI 状态机。仅将 `live.post/get` 和 EventSource transport 替换为内存合成对象。原 world/map 文件仅从本地静态缓存读取；NPC 身份/坐标、世界、收据与服务事件为合成数据，不能当部署位置证据。`9c07007d` 是明确人工合成的 4B 夹具，经实际 `gateway/pet_revive.py` codec 解析为 npc7/mode0/tax125，再投影服务 SSE；没有在浏览器重写 codec 或业务状态机。

截图将原 `pet-revive-panel` 放入显著红框 `OFFLINE / SYNTHETIC — NO ACTUAL GAME` 容器，说明无实际回复/费用/复活。该方式验组件状态与文本，不代表整页布局、NPC 精灵或游戏世界视觉审计。

## 安全边界与 guard

固定 CLI 仅允许 `--output` 指定新的 `var/t232-pet-revive-browser-*`，拒覆盖、目录越界和符号链接逃逸，不提供 URL/live/放宽网络开关。import/--help 不启动进程或服务。仅自有 `127.0.0.1:0` 随机端口 HTTP 静态服务，18800 硬拒；静态路径必须规范化、固定白名单、GET，API/其他 origin/其他方法/编码与穿越路径均拒。

浏览器 init script 硬拒 fetch、XHR、原 WebSocket、原 EventSource、sendBeacon；内存 EventSource 仅允许 `/api/events`，不会调原 transport。context 路由另拒所有非静态网络并关闭 WebSocket，service worker 禁用。合成 POST 仅 open/close 严格字段，GET 仅 state。未发送任何 9F；浏览器成功只证明这些受限传输与断言，不能宣称操作系统全部后台网络流量已审计。

9 项 guard 实际通过：惰性 import、随机 loopback 静态策略、18800/外部 origin 拒绝、输出保留/逃逸、无 live override、哈希覆盖、生产组件/transport 边界、Node 真执行五类 transport 拒绝及 4B codec、mock Chrome launch 失败仍关闭自有 server/driver 并保留不可覆盖报告。mock failure 的标准输出显示 `failed/launch_chrome` 是预期断言，不是 guard 失败。没有启动浏览器、socket 或静态 server 的 guard 测试。

## 03 轮实际场景

1. 正常离线禁用；合成能力只列16/17/28，1348/1420不在下拉框；选择三个候选不发请求。
2. DOM 双击只产生唯一 open POST；HTTP received 本身不能显示税；实际 codec 的4B投影显示 `125%（100% 为基础费用）`。close绑定同request_id并隐藏，player/pets/inventory保持相等。
3. pending关闭继续锁住查询；合成迟包到达仍不重开。
4. 当前服务 SSE 胜过迟到 HTTP error，无额外刷新。
5. 未知 HTTP 通过生产 refresh/openEvents 仅一次 GET state，仍锁住，无重复POST。
6. 新epoch服务保持130%；旧epoch HTTP以及旧epoch/stream SSE不能覆盖。
7. 同epoch真实刷新路径保留旧HTTP在途锁，二次open无POST；旧HTTP结束后再GET权威快照而不重发。
8. 旧close拒绝不能隐藏或重开替换服务。
9. 14个外部锁分别禁止open且无POST：skill、shop、inventory conflict、pet pending、movement pending、combat、pickup、shop pending/uncertain/openFlight/buyFlight/buyUncertain、NPC pending/uncertain。
10. 缺能力、错地图不提供候选；tax=-1/256/字符串/布尔均隐藏并锁住。

没有为通过而修改生产行为或放宽断言。测试没有证明能力本身来源可信、实际范围检查或真实服务端互斥；这些属于 T230/T231 后端测试及后续实服验收范围。T226同NPC发后迟包缺wire ID歧义仍保留。

## 执行记录与失败保留

- guard 初版遇 macOS 临时目录 `/var`→`/private/var` 的 resolve 差异，mock ROOT 已改为resolve；随后 platform.platform的系统探测在禁进程mock内导致预检失败，已给环境元数据提供固定mock。最终9项通过；真实运行仍记录实际OS。
- `var/t232-pet-revive-browser-01/report.json`：沙箱内随机 loopback bind 被拒（PermissionError/static_server），未打开Chrome，源码稳定，报告保留。按已明确授权的有限离线任务申请 require_escalated 后执行02/03；自动审核未拒绝。
- `var/t232-pet-revive-browser-02/report.json`：真实Chrome通过前8组后在外部锁夹具失败。原合成操作只有status，缺request_id；跨组件inventory锁判断遇 `undefined === undefined` 后访问空operation。该夹具不是合法生产操作收据，补明确 `synthetic-lock` 身份后重跑；无生产改动，计数和禁重复断言保持。02有9图，源稳定，browser/server都正常关闭。02未记录异常message，仅类型和栈；03起新增有界异常文本，失败不抹去。
- `var/t232-pet-revive-browser-03/report.json`：**passed**；Chrome `159.0.8154.58`，macOS `27.0.1 arm64`，Python `3.14.4`。49静态请求、48实际加载缓存文件、196个源码/静态文件前后SHA一致。10组、10截图；9个合成POST（6 open、3 close）和3个合成GET，所有mock POST已结清，真实网络API尝试/WS/page error/console error/HTTP error均0。自有browser/server清理均true。

03报告SHA256：`3de52debed6233ce7548aa1c58602e047b29c4b258f04b3984c414b510f24fcd`。详细源码、缓存及截图摘要均在report.json。已本人查看04税率、06迟包关闭、07未知GET及09同epoch锁截图；全部有清楚合成标记，关键UI文本/隐藏状态与断言一致，待root独立查看。

复现（每轮使用新目录，明确离线授权后运行）：

```sh
python3 -B -m unittest discover -s tests/unit -p test_pet_revive_browser_harness.py -v
.venv/bin/python -B tests/browser/test_pet_revive_offline.py --output var/t232-pet-revive-browser-NEW
```

本子任务到此交付；实际网关未重启、未登录、未发复活查询或消费。本轮不替代默认全仓回归，root按顺序集成并独立验收。


## 04 轮：root 文案修复后的独立补验

root独立复算03的196个源码指纹和报告SHA一致，并从06截图发现：窗口虽然隐藏，提示仍是“已收到服务费率”。原03断言只覆盖隐藏与请求计数，没有覆盖这条文本；此前“关键UI文本与断言一致”不意味着该文案已被验证。03及其10张截图原样保留，其报告SHA仍为上述 `3de52deb…fcd`。

root在拥有的 `web/pet-revive-ui.js` 为hidden request增加“窗口已关闭；先前查询已结束。”分支，并报告10组JS通过。子任务没有改生产，仅在harness既有pending-close迟包场景增加**完整文本严格相等断言**，同时保留窗口hidden和4次累计POST断言；对应场景名称明确closed/completed status。9项guard再次通过。

实际执行新输出 `var/t232-pet-revive-browser-04`：**passed**，10组/10图、196源码及静态文件前后稳定、49静态请求/48实际缓存、9内存POST+3GET；真实API尝试、WS、page/console/HTTP error均0，mock POST全部结清。Chrome159.0.8154.58/macOS27.0.1/Python3.14.4，全部自有browser/server清理完成。未访问18800或任何实际服务，未覆盖03。

04报告SHA256：`26f31e59c56e57492ab97564e0c78c727272bbcb2532e40b8922a6baf759a103`。本人已查看 `04/06-synthetic-pending-close-late.png`（完整路径在上述输出目录），红色OFFLINE/SYNTHETIC标记清晰、税率窗口隐藏，状态明确显示“窗口已关闭；先前查询已结束。”；随后独立复算04全部源码及截图指纹均匹配，并核03报告SHA未变。交root最终独立验收，04仍仅为离线合成UI证据。
