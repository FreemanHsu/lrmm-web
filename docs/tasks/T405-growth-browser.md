# T405 正常角色页面离线 Chrome 验收

执行者仅新增 `tests/browser/test_growth_offline.py` 与本文；base `ce4f4db9ff5466a1bb92b3e4e54475823f8270ee`，分支 `codex/t405-growth-browser`。没有修改生产文件，未发现本次范围内的生产阻断。任务交付后停止，等待 root 验收、集成和里程碑清理。

## 实际执行及结果

在 `/Users/jun/.codex/worktrees/t405/lrmm-web` 执行：

```sh
LRMM_WEB_ROOT=/Users/jun/Repos/lrmm-web/web /Users/jun/Repos/lrmm-web/.venv/bin/python tests/browser/test_growth_offline.py --output var/t405-growth-browser-01
```

首轮执行 passed，Chrome `159.0.8154.58`，3.669 秒，9 组场景、5 张截图，页面/console 错误 0，禁止访问尝试 0。随机回环静态服务及自有 Chrome 已关闭。390px 视口的文档 scrollWidth=390，六个成长按钮的边界均在视口内。五张截图已人工通过 image viewer 检视，合成标记、数值、待确认/确认/不明文案可见；窄屏预览与不明状态可读。

原正常 `index.html`、`GrowthUI`、`LiveConnection`、`world-player.js` dispatcher、共享 paint 与 `GameplayUI` reducer 均实际运行。只替换 `live.post/get` 和 EventSource 为内存 fixture；所有用户选择/确认/取消/面板开关均使用真实 DOM 控件。未直接调用 `GrowthUI.confirm/paint/sync` 冒充正常接线。

1. 正常角色 toolbar 打开并聚焦面板；Y 关闭并归还 toolbar 焦点；真实 INPUT 焦点保留 Y；Shift+Y 打开角色。零传输。
2. 四标签与按钮为力量/敏捷/准确/幸运，实际展示 `stats[1..4]=21/32/43/54`，以 `stats[0]=999` 排除错位。HP/MP 实际14字段显示正确。free_points=0 和缺失分别显示0与待同步，全部禁分配。
3. 四属性逐项预览正确当前值与消耗1点，取消全部零 POST；预览锁住商店/背包转移/装备，取消通过生产共享 paint 解除。
4. 双击确认只产生一个精确 `{epoch,request_id,attribute,expected}` 内存 `/api/player/allocate`；expected 含完整14值。发送/收起面板不预测属性、不撤销。合成 BC 的非单纯+1实际数值先投影但仍等待；错误 request_id 不确认；匹配 SSE 收据先于迟到 HTTP 错误，终态保持 confirmed、无多余 refresh、共享按钮恢复。
5. 合成 B6/B8 使用正常事件分派，无 BC 即更新 level/free_points/stats/vitals；u64 经验字符串和旧 budget 保留；下一次幸运预览实际引用新 level8/points5/luck404。390px 无横向溢出。
6. 新 epoch 隔离旧 HTTP、旧 epoch 收据/BC、旧 stream 收据；新角色状态不受污染，无刷新或重放。
7. 未知 HTTP 只触发一次真实 `LiveConnection.refresh` 流程（内存 EventSource/state），同 epoch history 优先找本请求，忽略 latest 其它标签页请求；unconfirmed 锁存且矛盾 confirmed 不覆盖，零重发。
8. 新 entry 的 prior_session 收据仅显示上次操作历史，不确认当前操作、不继承旧锁、不重发。
9. 兄弟 NPC close 的 SSE 先于 HTTP 时，成长按钮仍被 flight 锁住；HTTP finally 经生产共享 paint 自动释放，无额外事件或手工 paint。

完整运行共3次合成成长请求（首次成功、旧上下文隔离、未知恢复）和1次合成 NPC close；每次点击意图仅一次请求，均 `actual_network:false`，全部 Promise 已结束。不能将“4次内存 POST”说成实际网关调用。

## 证据与可复现材料

工作树内证据目录 `var/t405-growth-browser-01/`（ignored，清理工作树前 root 必须先归档）：

- `report.json` SHA256 `2d1896fe9bbaf31136b3cdc546fe5c476ec1070374f53ed301fbb3aef047bcc8`。
- `01-desktop-growth-preview.png`、`02-bc-before-receipt-pending.png`、`03-matching-receipt-confirmed.png`、`04-narrow-b8-next-preview.png`、`05-narrow-unconfirmed-readonly.png`，逐图 SHA 在报告内。
- 报告记录62份 source SHA（测试自身+61实际静态文件）、61份实际 HTTP response-body SHA，与磁盘源逐一相等；执行结束全部 source SHA 未变。测试 SHA256 `f25d434c0008192d7db875b06568cea67e77fc21f7c59169b5271ddce8c9209e`。
- 另只读比较27份实际加载的 tracked web 文件与本工作树 base 源，全部一致，涵盖正常 HTML/GrowthUI/LiveConnection/dispatcher/共享门禁相关模块。
- `git diff --check` 通过。本任务不重复 root 已完成的3294 Python及全部JS/地图默认回归。

## 隔离范围与限制

复用 T391 的隔离方案：只启动自有随机 `127.0.0.1:0` 静态服务器并断言非18800；server层只允许同源无query的GET已存在文件、拒绝 `/api`/路径逃逸及写方法；browser层仅允许同一静态白名单并独立阻断 WebSocket，禁 service worker；页面初始化阻断 fetch/XHR/WebSocket/sendBeacon，EventSource 只由内存 fixture 接管。生产 web 目录只读，产物仅写本任务 var。未访问实服18800、游戏、SQL、凭据，也未写共享进程/cache。此为应用层多重阻断和零访问记录，并非OS全局网络审计。

角色属性、快照、SSE、HTTP全部明确合成。B6/B8/BC名称仅表示与其对应的公开投影事件，本测试没有生成或解析真实原包，也不验证服务器会话、分配消费、真实升级、保存或实服断线。正常页面前端恢复通过不替代这些证据。实际有点前件、真实成功/保存等由 root 单一操作权安排；不为补截图重复真实经济操作。

按用户当前推进重心，仅验本完整可玩入口与关键异常闭环，复用已通过研究/单元回归。按用户里程碑清理规则，本任务停写后先将上述必要 var 证据归档并核SHA，再由 root 核验集成等价、无独有成果后清理任务树与临时分支；保留当前主集成分支、main、活跃及待验收成果。
