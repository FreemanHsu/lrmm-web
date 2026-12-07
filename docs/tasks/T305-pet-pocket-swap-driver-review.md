# T305 — 单次宠物交换 driver 独立离线审查

2026-12-07，root 指派审查 T304 冻结文件，初始主库 HEAD `778835720b1a2e14aa5953978544ddfa083bc6d5`。审查期间 root 通知准备工具已提交 `82218f6`，两受审代码 SHA 未变；未因公共任务记录追加而重新定义历史 T300 来源。T305 仅新增本记录、`tests/unit/test_pet_pocket_swap_driver_review.py` 和 `var/t305/`，没有修改 driver、生产或公共文件。

结论：此次离线范围内未发现新的阻断缺陷。独立 9 项 mocks、T304 原 22 项 mocks 和 T293 17 项离线 JS 检查通过。结论不构成实服执行授权、真实交换结果或保存证明。交付后停止写入，等待 root 验收。

## 实际审查范围

已读 CURRENT、CONTRACTS 宠物约束及 T304/T294/T296 任务记录；从 T304 实际导入和调用点核查 T296、T292、T266、T251、T248、T216、T212、T193 与选角/创建 helper。重点核对 `state`、`click`、`wait`、`packet_row`、公开资产投影、`lobby`、`offline_preflight`、请求白名单、单次预算、关闭证明、`cleanup_owned`、奖励 journal 纯 validator 入口及当前/历史 source 核验。

生产侧阅读 `PetPocketMove`、`PetPocketMoveSession`、继承的 summon/recall 发送/确认路径、Standalone 的 owner 观察 hook 及 PetUI 收据处理。没有把任务文档叙述代替真实代码。原归档 T292/T296/T300/T250 由原单测的明确公开仓库白名单读取并纯重算；未读取运行 journal 或执行新 SQL。

## 核查结果

- 固定源19/resource208、占用目标3/resource341。新入图先与 T296 全公开资产比对，跨会话只移除 epoch、player.entity_id、pet generation；槽0仍须为空，六宠完整120B和其他资产不变。同会话比较保留上述字段。源/目标限制、精确六字段及双方完整当前预像在转发前再核；不进入旧0→19、旧 normal、领取383、消费806、召唤、复活、恢复原槽或重登补证入口。
- 当前实际 lobby 经原完整 validator 核 slot1/type0/name1707120701，旧 slot0 全行 hash 受保护；选择 POST 前再读并重验 selection_id 和实际列表。初始正常 closed 要求 epoch/retry/world/ordered roles/close attempt 全匹配，失败在 journal 和 Chrome 启动前停止。uid1仍为 root 账号归属声明，不伪称工具独立读取。
- UI 取消须明确禁用/取消文字，零新增 POST、零83并保留全部资产。确认前源/目标再次完整比较，原奖励 ID、旧 T292 ID及当前 ID不得复用。唯一发送预算在 `continue_` 前消耗；投递异常后既不能重试，也不能补偿。正常 POST 路径严格 login/select/move/logout。
- 允许的等待资产只有原态、源19收到原目标3的完整新记录、双方完整交换；目标先变、任意缺槽、其他宠变动都拒绝。成功要求源/目标各118个非地址字节严格一致，两新 generation 严格递增且大于原集合；同时要求当前精确 confirmed 收据、唯一83、两67/零91增量和其余资产不变，退出后再核计数。确认后的完整后态不得回退或刷新 generation。
- 双证顺序依赖已核生产纯确认器和实际 owner hook：源67携带旧目标，再目标67携带旧源；写前包、跳过 lifecycle、旧上下文、超时/未知不能补成确认。计数不独立证明顺序，报告 `raw_wire_capture=false`。HTTP body只记录并严格绑定本意图，不写 world 或替代最终公开收据/记录；迟到 pending HTTP不会降级 world 的 confirmed，错误身份使整次失败。生产 PetUI 旧请求 SSE、迟到 HTTP及同epoch旧快照保护由 T293 离线17项复验。
- cleanup实际走 T296 的逐次 owner wrapper → T292 的有界 close capture → T248 的一次关闭 helper。config前后每次读取重查 epoch/retry/角色/selection，Zone0→1仅在捕获当前同一尝试时可接受，1→0或config后数量改变拒绝。logout/cancel共用先消费的单次预算。已完整关闭零config/POST；未知登录投递保留本次 ownership，只有可证明同一尝试时才能关闭。未知关闭不重发，无法证明则 `root_action_required`。
- 固定原奖励 operation hash、墓碑、watermark和历史 destination/reentry 保持原校验链。在线原 receipt仅排除允许推进的 envelope journal_revision。新交换报告不制造私有 owner/barrier snapshot，也不把历史 SQL 选定字段当成本次新保存观察。
- 当前工具、helper、生产、静态文件及固定证据使用当前 source/tree冻结；实际HTTP200 body hash独立记录。loaded gateway commit/文件是 root声明，不能独立证明进程来源。历史 T300报告先核 start/end/digest与固定旧commit，再按当时Git blobs核验，不要求当前已追加的 T300任务文档等于旧report。此次历史Git接口只用mocks验证，无真实Git blob调用；一次只读 `git rev-parse HEAD` 用于初始基线确认，没有Git写入。

## 实际离线验证

```text
python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_swap_driver_review.py -v
Ran 9 tests in 0.075s — OK

python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_swap_live_driver.py -v
Ran 22 tests in 0.397s — OK

node tests/js/test_pet_pocket_move_review.js
T293: 17/17 passed
```

日志分别为 `var/t305/offline-review-01.log`、`offline-driver-01.log`、`offline-ui-review-01.log`。新测试只复用原 synthetic builders/禁止IO fence，不继承原测试方法。9项独立断言覆盖：初始完整关闭先于journal/browser；真实lobby validator保护旧全行/新角/selection；config后selection变化；Zone回退/config后扩张；未知login投递不重试但保留正确关闭归属；迟到pending HTTP及错误metadata；HTTP confirmed不能替代world双证；当前来源漂移在state前阻断；历史source envelope漂移在Git调用前阻断。

Python套件有socket/urllib/subprocess/runtime读取fence，HTTP和Chrome全mock；JS套件为内存transport/DOM。没有真实HTTP/API、Chrome、实服、SQL、console、进程管理、配置/凭据/运行journal读取、原客户端或共享cache操作。未执行driver真实/help/digest入口，未跑默认全套回归。

## 冻结 SHA 与边界

- `tests/browser/test_pet_pocket_swap_live.py`：`273c56dfc100b5299dc92d7b98ebba17ef4e37e3cda5e08c5999542c29b54de4`
- `tests/unit/test_pet_pocket_swap_live_driver.py`：`c18e8b95ea63a519a459abc152e6d0b24b72b151273155f14148500b0e7ee90f`
- `tests/unit/test_pet_pocket_swap_driver_review.py`：`32d01de5647b761297c0d27598f1fd37b95bed85fd8b5ec550f5553af3a80dd5`

审查相关源文件、公开归档及日志SHA列表为 `var/t305/review-sha256.json`。以上是磁盘审查字节声明，不是实际已加载进程/浏览器响应声明。

root执行前仍需独占、重新GET当前正常offline/有序close、核当前角色/双方完整record、当前工具冻结及实际loaded来源和全新输出目录。历史offline18/close17不是新检查。旧0→19已经完成，禁止重跑。服务器合法时效变化仍可能保守失败；实际交换、真实拒绝/断线恢复、SQL/重登保存、事务/崩溃持久性、永久宠物身份与Windows视觉均不由本次离线审查证明。

Root读全部九独立测试及实际调用链并复跑9项/0.080秒通过；受审driver/unit原SHA复核不变。本批默认2456 Python/48.550秒+全部配置JS通过，无资源跳过，var/t302-305-integrated-default-01.log。T306研究测试当次尚未纳入发现，不在本回归结论内。root后续单次实服核验另记，当前尚未发送83。
