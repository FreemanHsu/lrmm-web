# T314 — 失败重登关闭后的 fresh 入口与有限清理

2026-12-07，隔离基线 `185d7fd6899af93e6298f64832d208e310de8d76`，分支 `codex/t314-passive-reentry-fresh`。root 已同意具体 proposal。仅修改 T308 driver、其单测和本任务记录/`var/t314`。没有修改 gateway/web、T266/T292/T296 工具或原证据；没有执行真实模式、HTTP、Chrome、进程操作、SQL、console、配置、凭据、运行 journal 或共享 cache 读取。

## 固定桥接与入口

新增显式 `--fresh-after-retry-close --root-fresh-process-attested`，泛化 `--fresh-start` 仍拒绝。默认 normal_closed 保持原 offline≥20、close=offline−1、历史 Zone1、实际 retry0 的门禁；不能拿当前 offline25/retry3 冒充它。

fresh 必须同时满足：root 新自有进程/loaded 来源独立声明，当前实际 GET 的 offline epoch>25（不硬编码26），close 参数缺省、Zone0；调用既有 `base.fresh_start_preflight` 证明真实空连接、空计数、空 world/选择/意图、固定 creation watermark，并由原 journal helper 检验实际相同 epoch_high_water、墓碑及原 operation SHA。只读原 operation 的 live journal 校验属于未来 root 执行步骤，本次不读取。报告写 `start_mode=fresh_after_retry_close`、`fresh_start_attested=true`、`root_fresh_process_attested=true`、`prior_close=null`；不伪造上一关闭。

固定三个不可改写的报告：

- T308-01 failed：`2fcbacb9a8501b2fa2188c22fa07de279fcff067c03330594b3dfaa110df8776`；唯一 login，原离线20，未入图。
- T312 原 cancel failed-validator：`8faf63db14a69e25b7340351a9b68297a62537341cd91f8845bea39fa869dfd7`；唯一 epoch24/selection7 取消实际已完成，保留 failed。
- T312 独立零 POST closure：`1d5e0113a1cf304c622fe14d9ffe97ef9893402733f491821cd50d69ca32d685`；offline25/retry3/完整 close24，roles login+manager。

除了 SHA，桥接逐项核对 login-only、T312 唯一投递、前后同角色和 selection、实际累计 retry、完整关闭、固定 creation watermark/原 reward operation。T304 after 与失败报告内 prior_after_public、旧 slot0 hash 必须相符，T304 原 receipt/资产的既有链保持。fresh 启动后的 journal、选角后的原 receipt 和最终 journal 都保持原门禁。

历史源码按固定 commit 的 Git blobs 独立核验：失败 T308 的 cb128af source start/end/digest/完整 tracked 覆盖，以及 T312 两个 helper 在185d7fd的实际 blob SHA。当前新工具/单测/三个桥接报告加入当前 fingerprint；当前 gateway/静态源码与实际 HTTP body 独立记录。历史旧 HTTP body 不要求与后续集成代码相等；源码一致不能自证正在运行的进程来源。

## 有限失败关闭

正常成功路径完全保留，只 login → characters/select → logout 三 POST。retry 不进入成功路径、不自动重登、不允许 select 追随新 epoch。

新增 `retry_chain` 纯门禁和 `cleanup_retry`，仅失败清理使用：

- 本工具 owned；唯一使用的操作预算为 login（关闭已投递时只能只读确认），完整已记录 POST 同样只能是 login 或 login+本次 cancel；尚无 identity、close_observation、baseline。这比“曾见过选择窗口但未发送”更窄，不能认领任何已捕获的其他会话。
- retry 为严格整数1..5；当前 epoch=本次初始 attempt+retry，完整上次 close=epoch−1/roles login+manager；当前 authenticated/waiting、固定 creation watermark、零 world/map/pending/transition/Zone/handoff。
- 完整旧 slot0 hash 和固定 slot1 的所有公开字段都相同，顶层 characters 与 lobby.characters 全等。仅固定 login/manager 被动包白名单，任何 Zone 键（即使0）、manager select/create 或未知包均拒绝。
- config 后再次核验相同 epoch/retry/selection 和完整角色列表。严格一次带 `{epoch,selection_id}` 的 cancel 与 logout 共用 close 预算；预算与请求记录先保存，再投递。未知投递不重试；不回退全局 logout。
- 已 offline 且同链实际 retry/完整 close 时零 config/零 POST 记录关闭；config 后自然关闭也只读确认。使用专用闭合门禁，绝不复制 state 把 retry 改成0再调用旧 validator。
- 报告保留 `status=failed`，另记 `retry_cleanup_close` 的初始 attempt、实际 retry、offline epoch 和完整 ordered close。未知身份、曾 select/资产意图/Zone、retry/选择漂移等拒绝清理，由 execute 记录 `root_action_required`。清理仍受35秒/8非浏览器请求预算约束。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_swap_reentry_driver.py -v`：45项/1.513秒通过，包含原30项全部保留及15新增。`var/t314/offline-unit-02.log` 是最终日志；01为先前44项通过。新增覆盖三桥接SHA/语义漂移、fresh参数互斥/显式声明、epoch26/29/101、空状态/creation/reward/watermark、fresh正常三POST完整UI模拟、retry1..5/不同初始attempt、完整关闭零POST、失败cancel的retry3实际闭合、config后各类身份/Zone/包漂移和未知投递一次预算。所有运行依赖均 synthetic；未将缺配置/cache视为回归。最初新增测试错误地要求失去owned后的重复cleanup成功，已修为拒绝且不重复POST；生产行为未为该断言放宽。

另实际离线读取三份公开归档并核验128个历史 Git blobs（T308 126 + T312两工具各1），记录 `var/t314/frozen-bridge-verification.json`。不执行完整当前 source-digest，因为工作树没有共享生成 cache，也不使用缺缓存结果评价生产。未跑全仓库回归。

## Root 后续审查入口（未执行）

```text
python3 -B tests/browser/test_pet_pocket_swap_reentry_live.py
  --exclusive-root-lease --allow-passive-reentry
  --fresh-after-retry-close --root-fresh-process-attested
  --source-commit <集成后冻结工具40位commit>
  --source-digest <root核验当前完整64位digest>
  --loaded-gateway-commit <root独立确认新自有进程loaded40位commit>
  --expected-offline-epoch <root重启后实际GET的epoch，不硬写26>
  --expected-zone-connections 0
  --output var/t308/pet-pocket-swap-reentry-NEW
```

不得传 expected-close-epoch。实际操作权仍唯一属于 root；本交付不启动/停止任何进程，也不授权他人运行。T310 仍需新的成功重登报告，不能 pin 本失败桥接当成功。新工具通过不等于真实重登、SQL或崩溃持久性已证明。交付后停写，等 root 主审。

## Root 集成检查

root已逐行审查driver与复用preflight/owner/cleanup链；主库45项/1.488秒通过，三报告原SHA与128历史Git blobs重新验证，日志var/t314-root-unit-01.log、var/t314-root-bridge-01.json。仅代码/测试/任务纳入主库，原worktree提交中的var输出保留本机但不进入主库Git。

新增root只读tools/observe_pet_swap_fresh_boot.py，用新自有进程实际GET与现存journal生成T310所需fresh-before报告；不启动/停止进程、不login、不POST、不写journal。root必须先独立确认进程与loaded来源；报告保存公开state、实际watermark/固定tombstone/operation与journal摘要，禁止journal原文。已离线help验证，真实观察尚未执行。
