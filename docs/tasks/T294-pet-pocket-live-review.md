# T294 — 有限口袋移动工具独立离线审查

2026-12-07。审查目标为 root 指派的主库 3e25802 基线、并行 root 修改及 T292 新文件。阅读 README、CURRENT、T292 记录、实际 browser 工具与 25 项测试，并沿真实导入链检查 T266/T251/T248/T216/T212/T193 的归属、预算、资产、墓碑、来源和关闭 helper；未以文档描述代替实现。

结论：本次范围内未发现新的阻断缺陷。T292 的 25 项离线测试复跑通过；新增 7 项独立边界测试通过。本结论仅覆盖工具的离线门禁与 mock 控制流，不构成 live 授权或实服验收。T293 的 UI 迟到状态问题由 root 独立处理，不在本记录中宣告已修复。

## 边界与证据

- 仅 uid1 的 root 账号归属声明、固定 slot1/type0/name1707120701；运行时从普通登录后的实际选角列表验证固定角色及旧 slot0 完整行 hash，再通过正式 radio/进入游戏按钮选择。uid 不伪称已由此工具读取或独立认证。
- 首次 state 必须离线；完整 ordered close 与 fresh-start 是互斥路径，fresh-start 还要求完整空启动投影及当前 journal watermark。未知现有会话在 Chrome/journal 前停止。正常流程仅 login/select/move/logout 四个 POST。
- 移动请求必须为精确六字段、当前 epoch、源0完整当前行、空目标19、唯一请求 ID。guard 在转发前重新核前态、空闲状态及取消证明，并先消费预算。转发本身抛异常仍不能重试，也没有补偿、恢复原槽、第二次移动、重登或 SQL 路径。
- 本地取消必须反映按钮禁用和取消文字，观察期间零额外 POST/零83，并保持完整资产。唯一83之外，Zone TX 仅准许 heartbeat/必要64与69；普通移动、召唤、复活、交换、奖励及消费不在 allowlist。
- 初始六宠从实际120B重新解析，核 hash、generation、原始来源和全部投影；后态源0必须缺席、目标19必须有新 generation，118个非地址字节全部一致。其余五宠、12物品、player（含位置）、skills/skill_points/quests及完整标志不变。源消失只能算 pending；必须当前权威 confirmed 收据及各恰一个91/67增量。没有原始 wire 捕获，不把计数当包顺序证明。
- 固定奖励 request_id、唯一 may_have_sent operation、永久 tombstone 和历史 destination/reentry 由真实 journal 验证器检查。登录前及正常关闭后核 operation 不变；在线公开 receipt 仅排除允许推进的 envelope journal_revision。工具只读 journal。
- 清理只针对已发自有登录的同 epoch/retry、专用角色/选角上下文；0→1 Zone 扩展有界，不能倒退。关闭后必须确认为对应 attempt/public epoch、login→manager→zone 有序完整关闭。未知关闭结果不重发，无法证明则 failed/root_action_required。
- source digest、tool tracked-tree 字节和 root 声明的 loaded gateway commit/逐文件字节分开记录。main 核必需工具/UI/后端文件在冻结提交中且 blob 字节一致。实际静态 HTTP response body 的 SHA 单独与冻结源比较，并要求根页面、pet-ui.js、live-connection.js、map-object-renderer.js；不是拿磁盘 hash 冒充已加载响应。工具不自行证明进程加载来源，root 仍需独立确认已加载版本。

## 本次实际验证

```text
python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_move_live_harness.py -v
Ran 25 tests in 0.174s — OK

python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_live_review.py -v
Ran 7 tests in 0.039s — OK
```

新增测试仅复用 T292 的 synthetic fixture 构造与禁止真实 IO fence，不继承其测试方法；新增断言覆盖：

1. route.continue_ 抛出未知投递异常后，预算已消费且第二次移动不转发。
2. GET/PUT、query/fragment、别名 host 和 HTTPS 的移动 URL 在读取 state 前拒绝。
3. 清理读取 config 后 epoch/retry/角色名变化，关闭 POST 为零。
4. 清理读取 config 后 selection_id 变化，取消 POST 为零。
5. cancel/logout 在两个顺序下都共享单次关闭预算。
6. offline 状态的关闭角色顺序错误，不能算 ended_offline，不再次读 config 或 POST。
7. confirmed 收据多字段或额外91/67计数不被当成成功。

测试用 socket/urllib/process/runtime-read 拦截与 mock transport，未读取配置、凭据、真实 journal、HTTP18800、SQL、console、进程信息或共享缓存。未启动真实 Chrome，未调用 live/help/digest 入口，未运行全套回归。仅新建本记录与指定独立测试文件，无生产/T292/helper 修改、Git commit 或实服操作。

审查时源 SHA-256（不是进程或实服字节声明）：

- `tests/browser/test_pet_pocket_move_live.py`：`cd7fc9a61ee809883b27813151d897d76b2d9cf6e3e1777c26986d6e83f12eda`
- `tests/unit/test_pet_pocket_move_live_harness.py`：`3b35260338ebb68a073d07d85e25c8e3f62916c7febbb68ab304bc02c9646035`
- `tests/unit/test_pet_pocket_live_review.py`：`c10a993a7b816614a2fd45a536d7aa1ee19587b722e0c9e71833a195e8da1d5e`

root 后续必须在共享修改完成后重新冻结并核完整 source/tree/loaded 来源，再决定是否执行一次有限验收。服务端真实83/91/67、时效字段是否保持、真实中断/拒绝、保存/重登、SQL及 Windows 视觉仍未验证。到此交付并停写。
