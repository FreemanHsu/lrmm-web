# T243 — 首次奖励正常入口与网关集成

2026-12-07，root；基线 acd3fb2，顺序集成 T241 owner session、T242 UI 与既有 T233/T236/T238。只使用合成数据、内存发送和隔离临时 journal；未运行实服 choice2、复活、SQL、购买或修改现有资产。当前运行网关仍为历史 c4aaff5，不是此代码的实服验收。

## 实现

Standalone 接入唯一 `/api/npc/starter-reward`，顶层状态与严格当前 epoch 的 SSE 收据；普通 npc/select 仍拒绝383 choice2。初始化/登录/退出/交接更新耐久 epoch 水位。失效先封存源记录再撤销 world/owner/quest 上下文；成功 reducer 后采集源证据、实际完整入图屏障与独立目的/重登后态；未知结果不重发，准备与发送标记沿用 T241/T236。

公共商店门禁（覆盖移动、攻击、物品、技能等）、召唤及复活门禁接入奖励锁。变化才发布奖励 SSE，不为每个无关包重复发布。T243 检查发现 session 已本地关闭菜单但 Standalone 的 dialog 镜像和 npc_session SSE 未更新；新增 `_starter_reward_close_menu` host hook，在唯一发送前同步关闭和发布。先以真实 API/dispatcher 测试复现旧菜单残留，再修实现；没有改期望掩盖失败。

正常网页在原 NPC 菜单 choice2 打开本地影响预览，取消零请求，确认唯一专属 POST；独立显示发送边界、可见后态、未知复活点和未核存档。HTTP 成败均不代表结果；SSE/GET 核对并保留离线、切图历史。没有能力字段的旧网关只禁奖励，不锁原玩法。其他操作与奖励预览/飞行/未知结果互斥；InventoryTransferUI 提取 localBusy，避免互查全局锁形成自循环。

## 验证与限制

- T241 27项 + T243 新4项 actual Standalone API/dispatcher，31项通过。新4项覆盖普通路由拒绝/唯一专属发送/同ID只读、菜单关闭发布、反向互斥、四类源 reducer 证据、B0先封存、目的态缺43不落盘、完整匹配与新client重登独立、phase故障仍可查收据。所有奖励物品/六宠均合成，不是真实随机样本。
- T242 UI19组、专属SSE transport组通过；背包37/商店36/治愈44及既有NPC、宠物、复活组件回归通过。实际 Chrome 尚待。
- 构造隔离：root将选角fixture同时patch standalone/bridge.RUNTIME，创建fixture补bridge.RUNTIME；gold/equipment/selfheal/skill临时目录resolve，避免 macOS /var 符号链与严格 NOFOLLOW 存储冲突。73项相应回归通过。T244独立审查其余Probe构造，交付另记。
- 首轮 T243 将测试类直接 import 导致 unittest 重复发现 T240 4项；改为模块引用后新测试数量为4，不能计作8项新增。
- 默认全套、独立复核、实际离线Chrome及实际测试服验收尚待后续记录。配置证据固定归档不是运行内存配置证明；完整目标包括合法重复领取、随机生成/时效/部分失败/持久化，未删减。

## 冻结前完整回归

`sh scripts/test.sh` 退出0：1864项Python（28.157秒）及全部配置JS通过，资源检查没有跳过。日志 `var/t243-integrated-default-01.log`；工作树基线acd3fb2+本文列明T242/T243/T244变更。T244四个recovery fixture差异已由root逐项审查并包含于此默认检查；原45项定向测试和74次构造路径审计见独立T244记录。实际Chrome、独立业务复核、实服仍待，不将离线通过当作领取成功。
