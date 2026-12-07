# T342 — 单宠复活 UI 实际 Chrome 离线验收

有限任务：新增 `tests/browser/test_pet_revive_payment_offline.py` 与本记录。未修改 UI、网关、共享缓存或既有测试文件。工作树 `/Users/jun/.codex/worktrees/t339-revive-ui/lrmm-web`，分支 `codex/t339-revive-ui`，本任务起点为 T339 提交 `2a4a3d2`。实际加载 root 已集成且冻结的 `/Users/jun/Repos/lrmm-web/web`，通过 `LRMM_WEB_ROOT` 只读指定；不把工作树旧 UI 当作实际受测代码。

最终受测 `web/pet-revive-ui.js` SHA256：`b931c8104362b14b7e1f1f1556aa496225e7956fe6d6fca52107e4eb31f42b84`，包括 root 的 T341 当前 entry 收据数组恢复修复。每次报告记录所有实际静态文件和测试脚本 SHA，并在结束核对稳定；root 在浏览器执行窗口冻结 web。

## 浏览器与执行边界

使用 T334 相同的 Playwright→本机 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` 入口，实际 Chrome **159.0.8154.58**、headless，真实 DOM `select_option` / `click` / 双击触发原处理器。正常 `index.html`、全部生产组件、`LiveConnection.sync/event`、`world-player` dispatcher 和兄弟组件共享锁均实际执行。

仅 transport 被内存替身替换；报价、状态快照、HTTP 收据、SSE、金币和宠物为明确 **synthetic** 数据。加载当前只读缓存的 flags/metadata 时，地图投影 envelope 也是合成的，不代表实际服务器碰撞事件。截图的原复活面板内追加红色 OFFLINE / SYNTHETIC 横幅，其余面板位置、CSS、处理器保持原样。

自己的 `ThreadingHTTPServer` 仅监听 `127.0.0.1` 随机端口，不使用 18800，只放行 web 内的普通静态文件 GET；浏览器 route 同样阻止 API/外源/非 GET，WebSocket、XHR、fetch、sendBeacon 有阻断；模拟 EventSource 不发网络。所有输出只进本工作树 `var`，浏览器和 server 均已关闭。此守卫不是操作系统所有流量的审计，不宣称实服请求、费用、扣款、9F/BE/A4 或保存通过。

执行命令（必须选择新的输出目录）：

```sh
LRMM_WEB_ROOT=/Users/jun/Repos/lrmm-web/web /Users/jun/Repos/lrmm-web/.venv/bin/python tests/browser/test_pet_revive_payment_offline.py --output var/t342-pet-revive-browser-03
```

## 最终实际结果

`var/t342-pet-revive-browser-03/report.json`：**passed**，10 场景，3.546 秒；57 静态请求、58 文件 SHA 全部稳定；6 次内存 POST 全部 settled，1 次内存 GET / 1 次内存 SSE 重开；零 blocked_requests、零 page errors、零 forbidden transports。报告 SHA256：`5f450c25fcb8d6920c12536b0e9a2e80b58a0b067375dd9dec8ecf7e8213282c`。

1. 未报价时查询服务可见，源选择及确认禁用，零 POST。
2. 余额不足明确显示并禁用源选择及确认。
3. 真实选择和取消预览零 POST，预览含等级、1024 GP 费用与 5000 GP 金币（全部合成）。
4. 真实确认双击只有一次精确七字段 POST，完整 source 回显；真实 ShopUI、InventoryTransferUI 和 PetUI 共锁，UI 不改宠物资产。
5. 生产 SSE dispatcher 的 confirmed 终态优先于迟到 pending HTTP，零 refresh / 重发。
6. confirmed SSE 优先于迟到 HTTP transport error，零 refresh / 重发。
7. 旧 epoch HTTP/SSE 以及旧 stream SSE 均不影响新世界。
8. prior_session 只读历史不锁新选择；同 epoch 刷新中的历史不能 ACK 新 flight，新的确认收据才能解锁。
9. 网络不明只作一次只读恢复，接受合成权威 unconfirmed，保持锁且无重复 POST。
10. T341 修复：A 的 pending 已到但 terminal SSE 遗漏；同 epoch 快照 `pet_revive_operations=[A confirmed,B pending]` 先匹配 A 释放旧请求，再展示另一页面 B pending，随后 B confirmed 解锁；内存 POST 仍只有原 A，不重发。报告包含该精确恢复快照的公开收据数组。

## 截图目视

最终目录 `var/t342-pet-revive-browser-03` 保存 7 张截图和各自 SHA。已实际打开目视桌面预览、窄屏历史预览、另一页面 B pending 与 confirmed 四张截图；文字与按钮可读，SYNTHETIC 横幅明确。390px 时自动检查 `scrollWidth <= innerWidth+1` 且面板宽度≤390，通过。

- `01-desktop-preview.png`，1440×1000，原面板付款预览与确认/取消。
- `02-desktop-confirmed.png`，1440×1000，权威合成结果。
- `03-narrow-history-preview.png`，390×844，上次记录与新操作可选择。
- `04-narrow-confirmed.png`，390×844，迟到 HTTP 后保持 confirmed。
- `05-narrow-unconfirmed.png`，390×844，未知恢复提示与禁用操作。
- `06-narrow-other-tab-pending.png`，390×844，A 已恢复且 B 保持待确认。
- `07-narrow-other-tab-confirmed.png`，390×844，B 已确认、无可支付报价提示。

截图为真实浏览器离线界面，不是原客户端视觉对照，也不是游戏实际消费画面。

## 原失败与此前通过报告保留

- `var/t342-pet-revive-browser-01/report.json`：failed，1.913 秒，SHA `fdba7776b453be0bd8c486b9f8efeac6c3d2c78228926b6faff08979b815d008`。初版测试复用旧 T210 合成快照时遗漏现在必需的 `map_collision` 投影，被生产 Store 正确拒绝；支付步骤尚未开始、零实际 API。修正的是测试夹具，不是 UI，原报告未覆盖或改写。
- `var/t342-pet-revive-browser-02/report.json`：passed，9 场景 / 3.05 秒，SHA `6da3073587b573e69d5b4ac462dc96a26b015c8cddc3007911734bcad03d18b4`；5 内存 POST、1 GET、5 截图。随后 root 新增 T341 收据数组修复，才运行最终 03 的必要回归，未把旧版本结果充当最终结果。

本任务不能标记 D09 实服复活完成，可信费用、资金授权、实际服务器效果与长期保存仍由 root 后续处理。已完成闭环验证不重启，本记录不是审批节点。
