# T514 仓库金币正常网页四意图验收工具

2026-12-08；基线 `8f12125`，任务树 `/Users/jun/.codex/worktrees/t514/lrmm-web`，分支 `codex/t514-storage-gold-browser`。只新增本记录、`tools/check_storage_gold_live.py`、`tests/unit/test_storage_gold_live.py`。复用 T499 实际 Chrome/移动与 T508/T510 最新资产证据，不扩大区域、账号或原客户端研究；生产接口依 CONTRACTS 和 root 确认的 T513 字段。

## 固定执行范围

**本任务只交付工具及离线检查，未运行实服。** root 独占账号、普通网关、运行目录和 loaded commit 审查，相关生产回归及审查通过后方可执行。工具不启动/停止网关、forward 或服务，不读取账号/密钥，不 SQL，不注入故障。import/help/digest 无网络；`--execute` 加 root 排他租约、精确 source HEAD/digest、loaded gateway commit/PID/cwd、新输出目录及 fresh-start attestations 才能进入 HTTP/browser。

历史固定完整 T508 `terminal_state`：offline129、close128 三连接正常关闭、retry1、zone_connections0；report/rootproof/T510review 三 SHA 固定并归档入本次报告。新普通网关为另一个进程，实际启动必须 epoch129、retry0、last_close=null、zone_connections0；两者分开核对，不改写历史 retry。新登录一次，真实 roster 选择 slot2/1707120702，恰一组66/六67/68。初始 [75,91]、GP9000、bag2 普通8115×10、12背包/六口袋宠、空60/60库/库金4200000000 必须匹配；完整其他资产复用 T508 前像。NPC84 实体及当前 motion/collision near16 另核，不额外移动。

页面现有仓库入口打开一次，随后严格四个唯一 request_id、各一次 DOM 确认 POST：

1. deposit1：原 F80503 拒绝，P9000/S4200000000 不变。
2. withdraw4200000000：原 F80504 拒绝，两余额不变。
3. withdraw100：真实 BE/F80B 双域收据，P9100/S4199999900。
4. deposit100：真实双域收据，P9000/S4200000000。

所有未知、缺 ACK、冲突、非计划拒绝或前像变化立即停止，只有一次正常下线清理许可；不重发、不自动补偿或额外金额尝试。四次原始 budget 在代码冻结，前一步严格验收后才开放下一步。拒绝3/4须 observed 双false、transfer_possible=false、expected_after双null、原码、原文可见且全资产保持，不能把 HTTP200 当拒绝证据。成功须双true、正确当前 epoch/session/generation/NPC/revision/request、精确金额前后像、守恒、唯一 BE/F8 增量。完整同entry public 只允许目标金币与已证自然本人MP，库详情/容量/其他域保持。

## 玩家路径与证据

两个方向都检查初始空金额、MAX精确填源、0/超4200000000/小数/负数/指数/空文本禁发、取消零 POST/零游戏包。实际确认操作只点正常 DOM；不直接调用UI交易方法，不伪造页面/服务器资产。保留每动作前像和完整后快照、request/receipt、opcode计数、原始公开 SSE、源 SHA/current HEAD/loaded gateway attestation、HTTP静态源指纹和三张关键截图（存1拒绝、取100、存100）。明确公开 SSE+计数没有保存原始包字节或额外证明网络包序，实际双域语义由被冻结生产 observer 收据支持，不抓认证流量。

四步后一次硬 reload，只允许 GET config/state/SSE，连接/两余额/全部旧收据/完整目录必须不变，不能补旧确认。正常本地仓库关闭不发游戏包，最终显式下线核完整 close 与 offline，保存终态及最终预算。F7总量恰5（open1+gold4），69恰1；不允许任何移动或其他经济发送。

源不足9未实服覆盖：当前 P+S 超过单域上限，制造源不足金额会先触发目的上限拒绝。不能为覆盖9制造消费降资产。本工具也不证明经济断线恢复、SQL持久化、服务端崩溃原子性或Windows视觉，相关必要恢复由 root 另安排完整功能闭环。

## 离线验证与交付

专项命令 `PYTHONPATH=tests/unit:gateway python3 -m unittest test_storage_gold_live`；检查四步预算/拒绝后推进、未知禁止继续、金额类型与精确请求、非目标原像、旧/单域收据、BE/F8计数、源与历史终态 pins、禁止移动/其他路由、codec畸形字节边界、无授权模式零网络与新输出保护。12 项专项通过，`git diff --check`通过；未跑全量、未浏览器或实服执行。

所有必要成果为这三个跟踪文件；无只留子树 var 的必要材料。交付后停止写入，等待 root 集成与验收。最近里程碑由 root 核补丁等价/实际集成、任务停止、无未保存独有成果、归档证据后安全清理此工作树及临时分支；保留活跃、待验、用户/main/当前主集成分支，不推送、改写历史或覆盖改动。
