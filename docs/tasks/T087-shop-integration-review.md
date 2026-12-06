# T087 · 商店目录集成独立复核
基线b88bcf0 + T080/T084/T086工作树。只读审查，独占本任务单，可运行离线tests，不改实现/公共文件/缓存/提交/联网/SQL/游戏。必读CURRENT/CONTRACTS、T080/T084任务、T075原UI研究；审gateway/shop*.py、standalone.py/skill_session.py本批diff、web/shop-ui.js/live-connection.js/world-player.js及index接线、tests/unit/test_shop*和tests/js/test_shop_ui.js。
重点实际缺陷：共享互斥、pending关闭/晚回复、NPC删除复用、phase/reset66/epoch/client/world/zone归属、HTTP/SSE迟到、读目录只有9B无9D、snapshot无自动请求。结果只目录received不作经济ACK。原版本已确认的业务仍以T075为准，不猜同类游戏。主正补离线Chrome/整合测试，T085只读路线研究，所有实服租约已释放。交付具体可复现发现/严重性/位置，无发现也记录未验边界和SHA，不对真实9C通过作声明。

## 独立复核结果 · 2026-12-07 · 唯一 P2 已修复复核通过

当前结论：下述唯一 P2 已完成限定修复复核并关闭；原发现和原版本 SHA 保留作历史证据。修复后版本、复跑结果与主流程 Chrome 证据核对见文末。本结论仍仅覆盖离线目录集成。

审查 HEAD `b88bcf079849347cda16906eb3c884d9c434e835` 及本批工作树；只修改本任务单。已读 CURRENT、CONTRACTS、T080/T084/T075，审阅 shop codec/state/transport、Standalone/SkillSession 本批 diff、ShopUI、LiveConnection、world-player/index 接线和商店测试。无联网、SQL、游戏、缓存生成、提交或实现修改。

### 发现：P2 · 已有目录再次打开时，快速关闭会错误关闭旧请求

位置：`web/shop-ui.js:24` 的 `active()` 按 `flow.pending || flow.catalog || intent` 取请求；`open():41` 仅保存新 intent，保留旧 catalog；`close():56–61` 因此在新 pending SSE 尚未投影时发送旧 request_id。

可复现顺序（现有 Node fixture，post/refresh 均为离线桩）：

1. 投影已 received 的目录 A（request_id=`old`），选择同一商店，调用 open，生成 B（`uuid-1`）。
2. B 的 HTTP 与 pending SSE 均尚未返回时点击 close。实际 `/api/shop/close` 的 request_id 为 `old`，不是 `uuid-1`。
3. 投影 B pending；按真实网关的 active-ID 校验拒绝旧 close，再投影 B received。
4. 页面显示 B 的目录，用户刚才的关闭没有作用于 B。实际输出：`new open id: uuid-1 close id: old`、`catalog visible after close: true active id: uuid-1`。

影响：打开按钮允许在已有 received 目录时再次读目录；网络/事件延迟窗口内关闭会误指向旧窗口，违反 pending 关闭后晚回复不重开。网关仍拒绝旧 close，未绕过共享锁或产生购买。建议让当前本地新 intent 优先于旧 catalog，并保证新请求期间旧目录显示/关闭归属一致；加“已有 A → open B → 在 B pending SSE 前 close → B 晚回复”回归。发现已即时通知主流程；本独立复核不修改实现。

### 通过的有限检查

- `python3 -B -m unittest discover -s tests/unit -p 'test_shop*.py'`：64 tests PASS（含 5 项 Standalone 集成）；`node tests/js/test_shop_ui.js`：16 组 PASS。上述竞态不在原 16 组覆盖内。
- `node tests/js/test_live_connection.js`、`node tests/js/test_npc_ui.js`：PASS。额外竞态复现以内联 Node 执行，无落盘测试或缓存。
- 共享 request_lock 内商城与移动、普攻/停止、普通/核心拾取、背包、NPC、自疗、resync 互斥；teleporter 路由经 npc_action 同样受锁。pending close 不解锁；收到目录仅 received，不作经济 ACK。
- NPC 删除/换资源调用商城失效；pending 导致受 owner 守护的同步，已 received 仅隐藏；phase 清上下文并锁存，新 66 建新 flow；旧 epoch/client/world/flow/zone 的发送完成和计时器不更改新 flow。客户端读取循环另校验 zone 归属。
- ShopSession 只导入/发送 `shop_catalog_request` 的 9B mode0；既存 `buy_one_request` 纯 codec 没有进入本批 API/UI。snapshot sync 不触发 open，税率与 base_price 保留原字段，不推导成交、税后价或营业状态。
- index DOM、script 顺序与 world-player 同步/事件/退出清理接线静态一致；当前流 shop_session 事件受 LiveConnection epoch/generation 校验；动态目录文字使用 textContent。

### 工作树 SHA256 与边界

本次已审版本（主流程可继续修改，以下锁定独立复核对象）：

| 文件 | SHA256 |
| --- | --- |
| gateway/shop.py | e69f731f0c15c2024a13b53fa8d366235fc2decabe1e0302ad1587ee7ad69c5c |
| gateway/shop_catalog_session.py | 8853101dd76fd643fe1a90c535c89a739acce6740f3a2728cef41bcae8273886 |
| gateway/shop_session.py | a76fff816e65a3c8635c3ce1ecb408600da0b9a905e876a8afca19c00e635fd3 |
| gateway/standalone.py | 3f040bed4c9c83639903a167eae97ba50b063c44213bc78b7af9aa1d14ea7851 |
| gateway/skill_session.py | 23ed7877ff91b06724d0a333dc7f71bfe45ff432e5c10364d2e25b277cf1a4e4 |
| web/shop-ui.js | 2ef3159c3c6a8924abbd8a9499070df4c0e74ca31c23bcaaf384c9512a4957a4 |
| web/live-connection.js | 6f2ad9c1da6e57c65fdbe9a34fb390e2a088f1babe40e8831c0194a824905902 |
| web/world-player.js | ae84195297ae18aee28c7ffc70bd8e5a86a4e44bf213272403cdbe9b2fccba8c |
| web/index.html | 8b97c7a80e37b766755a4c53a929eef8849050f014a20038480b6c532297c6a6 |
| tests/unit/test_shop_integration.py | 1b2bf15e0dea7ed5991a8a3eae952bdcf549ef267cf8f05d6405bc841f9cef1f |
| tests/unit/test_shop_session.py | a3c70b24b0e818fe670ed84a8a9806d351270f87e17671f16ce94c4358aa28fe |
| tests/js/test_shop_ui.js | b92723cfef669b61f2c8d32ddf3fd3836a3801e1616d555acf86b74bbe98b62f |

未验：本发现修复后的新版本、主流程正在补充的 Chrome 浏览器测试、真实 9C/52/营业/税率、Windows 并排、任意购买/卖出。合成包通过不表示真实 9C 已通过；此报告不扩大 T075 原版 UI 已证范围。

## 唯一 P2 修复复核 · 2026-12-07

按主流程追加任务，仅复查“已有 A → open B → pending SSE 前 close”的发现，不扩大范围。源码现在 `active()` 优先本地 `intent`，且仅显示 request_id 与 active 一致的 catalog。新 B 发起立即隐藏旧 A；关闭请求绑定 B，B 的 pending/received/closed 晚事件不能移除本地隐藏标记。该修改覆盖原发现原因。

本次独立复跑 `node tests/js/test_shop_ui.js`：17 组 PASS。新增组覆盖 B pending SSE 前实际 close 编号为 B、旧 A 立即隐藏、B 的 received/closed 两种晚回复继续隐藏，随后迟到 HTTP 不重新显示，pending 期间不放开新 open。

只读核对主流程已生成的 `var/shop-browser/report.json` 与 `tests/browser/test_shop_browser.py:57` 起的回归断言：真实 Chrome DOM 按钮在已有 A 时连续 open/close、未插入 pending SSE；第 4/5 个合成 POST 分别是 open/close，request_id 同为 B；晚 received 后断言目录隐藏。报告状态 passed、API 请求 0、errors/forbidden 均空、source_hashes_stable=true，浏览器版本 159.0.8154.58。当前 ShopUI 与浏览器脚本 SHA 均精确匹配报告。此次复核未重新启动浏览器或生成产物。

修复后 SHA256：

| 文件 | SHA256 |
| --- | --- |
| web/shop-ui.js | 671d71904d32399439b8fa7ffcf9f3d4a1390dba2431c39816ca153275c80765 |
| tests/js/test_shop_ui.js | 6a6d43311d860a23486552a0f89cf74493314614881cd8d538e1381426ea07d5 |
| tests/browser/test_shop_browser.py | 43d59d521ba5ae3d0bfd149768df1bd4c66995e5725be7837b93b12d43a5d9b1 |
| var/shop-browser/report.json | 43f3f00536d94cd633816669f866ce1d5b44b2ae010c6ca23be4bd2638596049 |

结论：本项 P2 已修复、复核通过，无此发现的剩余阻塞。上节“修复后版本/Chrome 待验”已由本次限定复核及主流程证据核对补齐；真实 9C/52/营业/税率、Windows 并排和任意购买/卖出仍未验。仅更新本任务单，未改源码、联网、实服、SQL、缓存或提交。
