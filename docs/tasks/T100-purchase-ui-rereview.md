# T100 · 购买UI修复独立复核与离线Chrome回归

日期：2026-12-07。范围为 T096 指出的关闭目录与购买HTTP交错，以及 pending 请求ID防御补强；独占本任务单。已读 CURRENT、CONTRACTS、T096/T094/T097 记录，检查实际实现和测试。未改实现或测试、未提交；未访问18800、账号、真实API、游戏、SQL，也未检查或改变现有网关状态。

结论：本次有限复核通过，未发现新的具体缺陷。T096 的明确拒绝被吞掉问题已修复；unknown恢复及不同ID pending防御均通过独立重放。此结论仅覆盖指定代码和离线行为，不代表真实经济成交或完整客户端完成。

## 修复审查与独立交错重放

`web/shop-ui.js:123` 已发购买HTTP使用 generation/epoch/world/request_id/flight token/buyVersion 守卫，不再依赖目录 stateVersion。目录closed事件仍清选择，但不会丢弃已发购买的明确拒绝或unknown；相同请求终态SSE递增buyVersion并清flight，继续使迟到HTTP失效。`web/shop-ui.js:81` 增加非prior_session pending请求ID约束，覆盖HTTP已结束且后续pending进度清掉buyUncertain的窗口。

执行 `node tests/js/test_shop_ui.js`：**36组PASS**，原32组与新增4组均通过。另通过 Node stdin 仅复用测试fixture定义，独立运行以下交错，未新增或修改测试文件：

| 重放顺序 | 实测结果 |
|---|---|
| confirm → close → closed SSE → close HTTP → buy明确拒绝 | `buyFlight=null`、`buyUncertain=false`、购买锁释放；显示“范围不足”，目录及确认保持隐藏，不恢复choice；refresh 0 |
| 同上，buy网络异常 | 购买锁保留，choice为空，仅refresh 1；显示不会自动重发 |
| 同上，buy HTTP unconfirmed | 购买锁保留，choice为空，仅refresh 1；显示不会自动重发 |
| 同上，buy HTTP pending | 购买锁保留，choice为空，refresh 0；继续等待双证 |
| pending SSE → HTTP pending完成 → 同ID pending进度 → 其他ID confirmed/conflict/unconfirmed | 当前ID与pending保持，锁未释放；随后同IDconfirmed可正常解锁 |

前四种重放各仅记录一条buy与一条目录close；最后一种仅记录一条buy。均为fake live recorder，不是HTTP或经济发送。新增既有用例还覆盖有/无pending SSE的关闭后unknown，以及新snapshot/new buy隔离旧HTTP；本次全部通过。

## 实际离线Chrome回归

先审阅既有 `tests/browser/test_shop_purchase_browser.py`，确认无CLI参数、OUT固定。按root指示通过 `python -B` 惰性import该模块，仅在进程内设置 `test.OUT = test.ROOT / 'var/t100-shop-purchase-browser'` 后调用 `test.main()`，保持脚本及原 `var/t097-shop-purchase-browser` 不变。

首次普通沙箱运行在随机loopback bind处收到 `Operation not permitted`，未启动浏览器；其后使用限定权限启动自有随机静态HTTP和headless Chrome，完成后脚本关闭浏览器及自有服务。成功运行源为 `http://127.0.0.1:56341`，Chrome **159.0.8154.58**，43次本源静态GET，**9组步骤PASS、API网络请求0、被阻断请求尝试0、WebSocket尝试0、pageerror0**。页面route拒绝所有API、非本源及非GET请求；service worker禁用，`live.post`/`live.refresh`只为显式synthetic recorder。

报告：[report.json](../../var/t100-shop-purchase-browser/report.json)。覆盖实际 `LiveConnection.sync/event → world-player → ShopUI` 链路的重复slot0/13选择与取消、精确固定buy body、字面HTML安全、明确拒绝、pending/partial、旧/未来epoch拒绝、pending关闭、终态先于HTTP异常、库存/金币独立投影、断线与prior_session快照、能力/余额门禁及unknown只refresh。四条synthetic命令来自三个独立测试购买意图和一次目录关闭，不是网络POST或自动补买。

7张截图在 `var/t100-shop-purchase-browser/`，保留原测试内嵌的 **T097 OFFLINE / SYNTHETIC** 标识（运行归档为T100，不修改脚本或图像）：

- `01-confirmation-offline-synthetic.png`：已目视，数量1、费用100GP、买入不使用、确认/取消及重复目录行清晰。
- `02-explicit-rejection-offline-synthetic.png`
- `03-partial-pending-offline-synthetic.png`
- `04-closed-pending-offline-synthetic.png`：已目视，目录已隐藏且独立购买待确认提示仍可见。
- `05-confirmed-offline-synthetic.png`
- `06-prior-session-offline-synthetic.png`
- `07-unknown-offline-synthetic.png`

既有Chrome脚本没有专门执行“closed SSE先于明确拒绝/unknown”两种新交错；这两种通过上述Node独立重放及新增回归证明。Chrome提供当前修复版的既有整合覆盖，不扩大其用例结论。

## 指纹与证据边界

HEAD起止均 `dc79bc597e51bf91dce0e07a966bac900b4b9d91`，含T093–T095及T094修复工作树。Chrome报告记录的19个源码/测试/fixture/历史目录输入SHA256起止完全一致。

| 文件 | SHA256 |
|---|---|
| web/shop-ui.js | `9d0fbf01904eff1984664055be92470cc3d219a08d1fca4a75fdc69c6a2cbb4b` |
| tests/js/test_shop_ui.js | `d893e4f04e0138e5541e5abe91d3c7d31d1384dd0e06d04befbd9a33f4fb799a` |
| tests/browser/test_shop_purchase_browser.py | `5244498630d8f89f27c71cd0b2430561fa65e1261a3f8a2f73099a3b24ae38b7` |

输入目录为已落盘T090历史21行，快照来自无认证fixture；地图/NPC/金币及购买事件明确synthetic。未验证真实9D/85/BE与partial切断、SSE实际网络传输、服务端经济结果、SQL serial/原资产存档、Windows原版表现、其他浏览器或移动布局；没有真实成交或资产不变的新证明。本轮只写本任务单及授权T100测试输出目录。交付后停止编辑，待root验收。
