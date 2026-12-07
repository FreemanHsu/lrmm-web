# T316 — fresh 重登入口与有限 retry 清理独立审查

2026-12-07，root 授权仅离线静态审查/合成测试。审查对象是隔离 worktree `/Users/jun/.codex/worktrees/t314-passive-reentry-fresh/lrmm-web` 的 `f6334a8e9b951e29013ddf7d04357605d6fecd35`，差异基线 `185d7fd6899af93e6298f64832d208e310de8d76`。期间 root 已把 T314 三份代码/测试/任务文件集成到主库；最终独立测试默认加载主库 helper，其三文件 SHA 与原 worktree 完全相同。验证时主库 HEAD 是 `3fec7bd916ff15bf798e9b0e2ca6b023f98c7850`，T314 为 root 暂存修改，不声称它已经包含于该 HEAD。

只新增本任务、`tests/unit/test_pet_swap_fresh_recovery_review.py`、root 后续另授的 `tests/assets/test_pet_swap_fresh_history_review.py` 和 `var/t316/`。未修改 T314、公共文件或 Git。已读 CURRENT、CONTRACTS 的宠物/关闭/恢复/奖励约束、T308、T312、T314 任务和完整 T314 driver 差异，追读其 T266/T292/T304/T308 所复用的 preflight、journal、owner、Once、HTTP budget、counter、close/cleanup 与 loaded-source helpers。

## 审查结论

在上述固定源码和独占 root 操作前提下，未发现阻断性的进程/角色/关闭/证据误认或重复发送缺陷。此结论只覆盖审查与离线边界测试，不是实际重登通过，也不授予真实操作权。

- fresh 必须同时具有显式 fresh-after-retry-close 与 root-fresh-process-attested；actual epoch 必须严格大于 25，close 参数为空、Zone0。复用 fresh_start_preflight 实际拒绝 retry 非零/布尔、world/角色列表/选择/计数/意图/旧 close/hand-off 非空，并先于 journal 拒绝不合格状态；通过后要求同 epoch journal watermark 和固定原奖励 operation。normal 模式仍拒绝 offline25/retry3 与空 fresh boot，没有把 retry3 清零或伪造 Zone1。
- 三固定 SHA 先验证原字节，再核失败 login-only、唯一已投递 cancel、独立零 POST offline25/close24/retry3/roles login+manager 和原奖励 operation。T308 的 126 个历史 tracked blobs 与两份 T312 helper blobs 按各自历史 commit 实际读取并核验，总计 128 个；没有用当前任务文档替代旧源码。
- retry cleanup 只接受本次 owned login、未捕获 identity/baseline/close、未 select 的预算与请求轨迹。完整两角色公开行（包含旧 slot0 全行 hash）逐字段保护，顶层与 lobby 必须一致；严格 retry1..5 和初始 attempt 算术、完整有序前 close、manager 已认证、空 world/意图和零 Zone。任何 Zone 计数键即使为零、select/create/未知包都被拒绝。
- config 之后重新验证 epoch/retry/selection、完整角色列表和前 close。一次 cancel 与 logout 共用 close 预算，先落预算/请求证据再投递；投递未知不重发，证据写入失败也不释放预算。随后若真实状态已完整关闭，只有零 POST 观察路径，不会将 failed 改成 observed。当前 retry3 是累计值，本审查没有再次取消原 T312 连接。
- 原 T304 交换、T292 移动和 reward operation 的历史保护未被本变更改写；该工具不存在再次发送原交换/奖励的授权入口。

## 独立测试与证据

默认单测命令：`python3 -B -m unittest discover -s tests/unit -p test_pet_swap_fresh_recovery_review.py -v`。

历史 Git 专项命令：`python3 -B -m unittest discover -s tests/assets -p test_pet_swap_fresh_history_review.py -v`。

最终结果：`var/t316/independent-unit-04.log` **19 unit / 0.353 秒 / OK**；`var/t316/independent-assets-01.log` **1 asset / 1.546 秒 / OK**。01 为初版 17 项通过；02/03 为分离前 20 项通过，保留历史日志。root 指出默认 unit 不得依赖完整 Git 后，实际 128 blobs 核验移至 assets，source-envelope 反例改为纯合成 Git 输出。默认 unit 的全部真实 subprocess 均被 fence 禁止，不依赖 Git、外部 worktree 或跳过测试。

测试独立构建内存 transport 和 Run 状态，不导入 T314 原单测 fixture；默认 helper ROOT 为实际主库，可由专用 `LRMM_T316_REVIEW_CHECKOUT` 显式指定另一真实 checkout。unit 的真实输入仅公开归档原字节。assets 专项另用只读历史 Git，白名单仅 `ls-tree`/固定 commit 的 `show`，cwd 保留实际主库。两者均拒绝所有 HTTP、socket、runtime/cache read；合成测试不冒称 live。

覆盖包含：

- 三原报告 SHA 及语义；语义突变测试按依赖顺序重新计算并连接全部合成 SHA，排除因为无关旧链接 hash 断开而错误通过的测试。
- 128 个真实历史 blobs；即使 source start/end/digest/tracked map 同时被一致修改，也不能覆盖历史 blob 字节。
- fresh epoch26/41/1001、拒绝 ≤25/布尔、显式 attestation、全部空连接门禁；无效 loaded commit 在输出目录、Run 或浏览器之前终止。
- normal 门禁保持；两角色每个现存公开字段在 config 前后逐一突变；整型计数、未知/零 Zone 键、有限 retry、前 close 完整性/顺序/额外键和身份漂移。
- 唯一 cancel 的发送前证据/预算、未 select 归属、未知投递、证据写入失败、已经关闭/读取 config 后自然关闭、迟后仅观察关闭以及错误关闭响应拒绝。

精确证据在 `var/t316/review-evidence.json`，主要 SHA：

| 对象 | SHA256 |
| --- | --- |
| T314 driver（主库与 worktree 同字节） | `dafec5a8cde3c266c36d4b852bbe9a54f1ee0c5acd214e1284261f41dffb92a5` |
| T316 独立 unit/asset 测试及最终日志 | 见 `var/t316/delivery-sha256.json` 与 `var/t316/review-evidence.json` 的逐文件完整 SHA |

## 明确未验证边界

没有真实 HTTP、SSH、SQL、浏览器、游戏、进程启动/停止/检查、凭据/配置/运行 journal 读取或 shared cache 写入；没有发送任何 login/select/cancel/logout/资产操作。测试的 HTTP 形状完全在内存，当前游戏状态仍以 root 最新真实观察为准。

源码 SHA 不能独立证明某个运行进程实际加载了它，uid1 的进程/账号归属也不是公开状态可自证内容；新进程来源与 loaded commit 仍由 root 独立确认后声明。本审查没有核验实际运行 journal、当前完整 source digest/静态 HTTP body 或真实重登资产，也未运行全仓库回归。跨多次自动 retry 的归属以单一 root 操作权、本工具仅 login 的轨迹和严格当前链条件为前提，不声称有完整 raw wire 或私有历次连接记录。

T308 原 failed、T312 原 validator-failed 与独立 closure 证据保持原状；T310 仍需要新的成功被动重登报告，不能拿此桥接或本审查当成功存档/SQL/崩溃持久性证据。交付后停写，最终由 root 验收。

Root已审查独立测试与报告，并在主库分别复跑19项纯unit与1项实际历史assets，均退出0；日志var/t316-root-unit-01.log及var/t316-root-history-01.log。真实Git依赖已移出默认unit，未以skip掩盖。接受有限无阻断结论，实际新进程/重登仍待。
