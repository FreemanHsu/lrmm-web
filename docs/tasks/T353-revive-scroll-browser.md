# T353 — 卷轴复活正常界面实际Chrome离线验证

2026-12-07，主库 `/Users/jun/Repos/lrmm-web`，基线 `b93f9b879cbfc692a2706d7724e4bc612d806efb` 加当前root集成工作树。独占新增 `tests/browser/test_pet_revive_scroll_offline.py`、本记录和 `var/t353-*` 输出；没有修改生产文件、既有测试或共享缓存。正常web来源均由报告逐文件SHA固定，root在最终执行窗口冻结web。

## 方法与边界

复用T342/T346已验证的隔离静态server、Playwright→本机Chrome、生产index/UI/LiveConnection/world-player dispatcher及证据报告方法。真实Chrome **159.0.8154.58** headless；DOM操作使用实际select_option/click/双击。仅HTTP/SSE运输为内存替身，物品、宠物、金币、NPC会话、A4/85投影和结果全部为 **synthetic**，不能当作真实C3、消费、复活或持久化证据。截图在卷轴section注入红色OFFLINE / SYNTHETIC横幅。

自有ThreadingHTTPServer只监听127.0.0.1随机端口，禁止18800；只允许web内普通静态GET。浏览器路由同样限制静态origin/方法，阻断API及外部请求；fetch/XHR/WebSocket/sendBeacon被守卫，EventSource为内存替身。测试仅允许合成 `/api/pets/revive/scroll` 和一个NPC close请求；没有真实API、实服、SQL、凭据、资产或服务进程操作。本守卫不等同操作系统全流量审计。浏览器与自有server均已关闭。

```sh
.venv/bin/python tests/browser/test_pet_revive_scroll_offline.py --output var/t353-pet-revive-browser-05
```

输出目录必须不存在；在本环境本地监听/Chrome须使用已批准的sandbox escalation。工具SHA256 `5d4082553e14c4a95b51d72e3bcc7e7f6b5057657afbd418e291257970b47633`。

## 最终结果

`var/t353-pet-revive-browser-05/report.json` **passed**；9场景，3.585秒；59源码SHA全部起止稳定、58静态请求；5卷轴内存POST、1NPC close内存POST、1内存GET/1内存SSE重开；所有卷轴HTTP已settled。零页面错误、零blocked requests、零forbidden transports；browser/server清理成功。

报告SHA256：`3201b708b720f9a07f70191475cf0554c3144fda8938da4da8f8185d27dee28f`。

1. NPC close：先收到closed SSE但HTTP仍在途时卷轴保持禁用；HTTP finally结束后不增加任何事件或手动paint，入口立即可选，覆盖root T352修复。
2. 正常宠物面板选择物品槽23、目标口袋槽1，0GP/满HP预览“10→9/无需金币”，取消零卷轴POST。
3. 确认双击仅一次完整七字段请求，完整源物品/宠物前像一致；无本地数量/宠物修改。实际petReviveUI/shop/inventory/pet共享锁保持；收起不撤销待确认操作。
4. 通过生产LiveConnection和world-player分发合成owner_pets及inventory_delta，variant0/数量9/GP0正确投影，但状态仍pending，不能把合成A4/85画面自行归因成功。
5. 精确权威receipt confirmed才解锁，晚到HTTP pending不降级；变为可召唤的合成宠物出现在正常召唤select，未发送召唤。
6. 390×844布局`scrollWidth=390/innerWidth=390`、越界元素空；confirmed SSE优先晚到HTTP错误，无额外刷新。
7. 不明HTTP只读refresh一次，正常snapshot恢复权威unconfirmed并保留锁，无重发。
8. 旧epoch HTTP/SSE及旧stream SSE不写替换后的世界，不发额外刷新。
9. 正常snapshot hydration先从列表精确找回漏掉的A终态再显示另一标签B pending；确切B receipt解锁，仍仅原A请求。

## 截图检查

最终6张截图，SHA均在report.json；已实际打开目视桌面confirmed、390px预览和unconfirmed三张。控件、消耗提示、红色合成标记及未确认说明可读；未见裁切或横向滚动。390px预览完整包含选择、数量10→9、无需GP、满HP仍消耗、确认与取消按钮。

- `01-desktop-preview.png`：正常桌面预览。
- `02-desktop-assets-still-pending.png`：资产投影已变但操作仍pending。
- `03-desktop-confirmed.png`：确切receipt结果。
- `04-narrow-before-check.png`：390px预览及布局断言前截图。
- `05-narrow-unconfirmed.png`：不明结果恢复后的锁与说明。
- `06-narrow-other-tab-pending.png`：多标签A/B恢复。

## 保留的失败与修复

所有原报告保留，不覆盖失败、不把合成结果混作实服。

- 01：sandbox禁止本地socket bind，`Operation not permitted`，0秒，未启动Chrome或服务器。SHA `a062ae23e424cac6ee5e3308077612727b31c63d8dbad44f9aa6949fe8c105c5`。后续使用既有授权的隔离测试权限执行，没有自动审批拒绝。
- 02：前4场景通过，390px检查发现page scrollWidth400。SHA `920fef402cf60d47b4186b5297f113ca19cb8b5d2b07b0db82af161569b8320f`。
- 03：只针对02具体未知追加DOM边界诊断，确定既有`#pet-move-source`及其label宽371/right400造成10px溢出。SHA `7a7da985b3c5371ea47a0ddc2e525a26ee1d2461230c2b610b7e88df2d30d5db`。root据此局部限制pets-panel label max-width/min-width；不是子agent修改生产CSS。02/03源码起止稳定、browser/server均关闭。
- 04：新增NPC close时序场景已通过；工具随后误点已经打开的pets面板toggle把它隐藏，下一次select等待超时。SHA `049e102cf452d415f9d8cecd92b5315a9e8802ee98ae4b60d154da08a21ebd87`。只修测试为隐藏时才打开；生产逻辑未因此修改。源码稳定与清理通过。
- 05：在root paint传播及局部窄屏修复后，全部9场景最终通过。仅为已发现阻断作必要重验，没有扩展原规则/区域/经济重复研究。

这份交付是正常UI与恢复接线的实际浏览器离线证据，不是D09整体或实服卷轴复活验收。root保留后续真实资产授权判断与唯一操作权。
