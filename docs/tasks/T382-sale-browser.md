# T382 · 普通单件出售离线 Chrome 操作闭环

2026-12-07；在主集成工作区对 root 已接线的生产页面执行。仅新增 `tests/browser/test_shop_sale_offline.py` 与本记录，不改生产代码、不提交。独占产物位于 `var/t382-sale-browser-01`、`var/t382-sale-browser-02`。

## 结果与可复现命令

```sh
.venv/bin/python -B tests/browser/test_shop_sale_offline.py --output var/t382-sale-browser-03
```

输出必须是尚不存在的 `var/t382-sale-browser-*` 目录；默认读取本工作区 `web`，可用 `LRMM_WEB_ROOT` 指向已有完整只读页面资源。本次成功记录：`var/t382-sale-browser-02/report.json`；Chrome `159.0.8154.58`，8组通过，3.624秒。读取的60个脚本/样式/资源及测试文件SHA在执行前后稳定，console error/pageerror与被拦截请求均为空，浏览器和独立静态服务均正常关闭。

初次系统 `python3` 缺 Playwright，随后使用项目 `.venv`。沙箱内随机 loopback bind 被 `Operation not permitted` 阻止，`-01` 留存失败记录；经工具许可只对该离线浏览器命令使用本地网络权限，`-02` 一次完整通过。没有产品代码修改或以重跑掩盖断言失败。

## 覆盖

1. 实际 `index.html` 商店导航与商店选择框选择 resource90、对象 `5:7`；点击出售服务，真实 `LiveConnection`/`world-player` 分发合成 `shop_sale_session` 的9C投影报价。槽3普通5904预览显示数量1、收入275 GP；取消预览零额外POST。
2. 预览时关闭服务只清选择，合成close事件与HTTP finally释放锁；重新打开取得不同服务request ID，并恢复候选。
3. 实际确认按钮双击只生成一个 `/api/shop/sell/one` 请求，十字段与完整源记录/报价/金币准确回显；未收到资产事件前背包和金币不变。共享商店按钮禁用；收起外层面板仍锁住，不新增POST或撤销。
4. 合成 `inventory_delta` 清源槽与 `gold` 入账通过生产reducer投影；即使HTTP声称confirmed仍显示pending。错误request ID的完整收据不解锁，匹配 `shop_sale_operation` 收据才显示服务器确认并恢复共享按钮。
5. 合成快照中的报价正常恢复；390×844视口实测document scrollWidth=390，选择/确认/取消/服务关闭按钮均在横向边界内且可滚动到达。确认SSE优先迟到HTTP错误；收据本身不虚构背包或金币变化。
6. 新epoch替换后，旧HTTP、旧epoch服务/操作事件、旧generation操作事件不更改新入口或报价，也不触发补发/刷新。
7. 未知HTTP结果仅一次只读 `/api/state` 刷新，合成unconfirmed历史恢复后保留共享锁，不重发。
8. 兄弟NPC关闭的SSE先于HTTP返回时，出售选择框继续禁用；实际HTTP finally完成即恢复，无需额外事件或测试手动paint。以上流程没有console/pageerror或paint递归错误。

共8次内存POST：3次服务操作（open/close/open）、4次不同场景出售、1次兄弟NPC close；全部Promise已结算。一次内存快照读取与一次内存EventSource恢复。报告保存全部合成请求、事件和每组断言名称。

## 截图

- `var/t382-sale-browser-02/01-desktop-preview.png`：正常商店出售预览。
- `var/t382-sale-browser-02/02-assets-http-still-pending.png`：资产已投影且HTTP成功，仍待操作确认。
- `var/t382-sale-browser-02/03-authoritative-receipt-confirmed.png`：匹配合成收据后确认并解锁。
- `var/t382-sale-browser-02/04-narrow-snapshot-preview.png`：390px快照报价及可达按钮，已目视检查。
- `var/t382-sale-browser-02/05-narrow-unconfirmed.png`：未知结果保持只读恢复状态。

## 真实性与权限边界

这是真实本机Chrome、正常生产HTML、生产出售模块、LiveConnection、dispatcher和共享UI的**合成协议投影离线测试**，不是实际9B/9C/9E/85/BE网络交互或真实成交。全部背包、金币、NPC、报价、snapshot、SSE、HTTP结果均为明确合成；截图增加红色 `OFFLINE / SYNTHETIC / NO ACTUAL SALE` 横幅，未修改原布局规则。未验证真实NPC距离、服务器拒绝、真实保存、重新登录或TCP恢复，不替代root的实服验收。

仅随机 `127.0.0.1` 端口静态GET；浏览器route和服务器双重限制静态资源，拦截API/非GET/外部请求，WebSocket、fetch、XHR、beacon和未配置EventSource禁止；这是本测试范围隔离，不宣称全操作系统网络审计。未访问18800、真实TCP、SQL、凭据，未登录或控制既有进程；仅关闭本测试创建的Chrome和静态服务。

任务完成后停止写入，交root验收。没有独立worktree或临时分支可清理；必要证据已在主库独占var目录，里程碑清理时保留本报告及截图/源码hash，不影响活跃任务。
