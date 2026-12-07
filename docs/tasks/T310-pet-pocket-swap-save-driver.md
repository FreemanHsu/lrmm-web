# T310 — 交换后固定九 SELECT driver（实际输入已固定，SQL未执行）

最新状态：已按root提供的真实T308-02/fresh-boot冻结全部pins；完整实际validator、离线正反测试与历史Git核验通过。SQL尚未执行，等待root冻结当前工具并独占执行。前面准备记录按时间保留，最终验证见末节。

2026-12-07，root 分派主库基线 cb128af。仅新增 `tools/check_pet_pocket_swap_save.py`、`tests/unit/test_pet_pocket_swap_save_driver.py`、本文及 `var/t310/`。已读 CURRENT、宠物 CONTRACTS、T300/T302/T308/T309 与既有 T250/T261/T262 控制台链。没有修改公共/旧工具、生产文件或 Git，没有实服 HTTP/SQL/SSH/console、凭据/配置/运行 journal/进程/共享 cache 访问。

## 首次准备与未满足依赖

有限适配方案已送 root。固定历史 T300 `docs/evidence/t300-pet-pocket-save-01.json` SHA `8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302` 与 T304 `docs/evidence/t304-pet-pocket-swap-live-01/report.json` SHA `6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1`。

**尚无成功 T308 实际报告供 root 冻结。** root 通知 T308-01 仅 login 阶段失败，无 select/游戏动作；本任务没有读取运行状态或把失败/合成报告钉为成功。`REENTRY`、SHA、工具 commit、最终 offline/close 常量为 None，`require_ready()` 在来源摘要、报告读取与验证入口拒绝。没有可执行的真实参数，也没有新 SQL/保存结论。

后续必须依据 root 提供的真实成功归档，补固定路径/SHA/commit/实际前后 epochs、完整关闭角色，并测试整份实际公开记录。首次准备继承的前态 Zone1 close 与跨报告 journal SHA 连续校验，现已按下述 root 批准的 T314 fresh 桥接精确适配；最终 SQL 采样仍必须正常 Zone1 close/retry0。

## 已准备的固定控制流

直接复用原 `QUERY_PLAN`、`QUERIES`、`run_console`、credential helper、180秒总 deadline、strict offline 与 T300 的真实 raw `world=null` GET。原响应缺 world 或非 null 立即拒绝，不能用剥离 world 后投影回退。没有 monkeypatch 旧生产 globals 或重写传输。

九查询顺序为 tables、合并 schemas、counts_before、五表 data、counts_after。schema/count 门禁先于 data；每次 dispatch 前消耗预算，异常不重试。首/尾各一次、查询前后各一次，共20离线样本；每次 source 前后核、固定证据/freshness 核、实际 raw world-null/同 epoch/完整有序 close/retry0 核。首组 source/evidence/offline 先于任何凭据读取。schema、数字宽度、NULL、容量和精确 count 完整验证，结果只在全部成功之后发布。

T309 `compare_swap_save` 直接收到真实公开 `reentry_public`（未来来自固定 T308）与实际新 SQL 数值行、固定 T300/T304 bytes；无私有 owner/barrier snapshot。仅允许 SQL serial7716366045677772801 的槽19→3、7716366045677772804 的槽3→19，其余 selected 值与完整公开资产由原纯模型约束。

历史 T304/T308 用各自冻结 Git blobs、原 source start/end/digest、actual static bodies 与 loaded gateway 字节核验；T300 用既有 frozen SQL source helper。当前完整 helper/model/test/doc/static/gateway 另外取完整来源摘要，不要求旧任务文字等于今天磁盘。来源与 loaded provenance 始终包含 root 声明边界，不是运行进程自证。

T261 的48字符片段/192字节 shell 命令、8秒准备/READY/SET、15秒 query、50秒 SSH、2MiB console 与180秒总预算原样保留。未知已存在 shell 不发 SQL、不盲 exit；本次自有查询终态确认后正常 exit。仅白名单诊断进报告，无凭据、原终端正文、命令、密码到 stdout/argv/报告。失败后采样失败也保留先前 console 诊断；凭据 finally 清空。

CLI 继承 T300 明确 root 独占/loaded/只读/source commit+digest/loaded commit/expected offline+close/setup doc/新 output，拒绝重复或缩写 flags、混合 digest、覆盖输出。stdout 成功仅有限状态/read_only/selected_fields_match，异常仅固定错误码。输出永远 `partial_field_observation`，不证明原子快照、保存队列屏障、崩溃耐久、未选列或永久 wire 身份。

## 已做离线验证

`python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_swap_save_driver.py -v`：18项通过（3.839秒，归档复跑日志见 `var/t310/offline-unit-01.log`）。第一轮15项通过；增加历史来源测试后一次测试 fixture 缺 loaded gateway 完整映射导致拒绝，补齐 fixture 后18项通过，没有改生产门禁。

socket、subprocess、HTTP便捷入口与原 credential helper 置失败哨兵。raw GET用假 opener；console原脚本用既有假socket/time harness。固定真实 T300/T304 仅提供历史 bytes；当前公开 epoch21/离线22/close21与交换后 SQL 都明确沿 T309 **OFFLINE SYNTHETIC** 测试向量，不能作为成功T308或新数据库报告。测试没有构造或钉住 `actual_game_server=true` 的合成成功报告。

覆盖九条 SQL 原对象/精确顺序、20 offline/20 evidence/40 source 次数、每采样 source/offline/freshness 拒绝、九处 dispatch前预算消耗、schema/count门禁、NULL/bool/宽度/溢出/count失败、64位十进制保存、有效差异 mismatch、partial failure/后置guard失败诊断、1800秒含边界/未来拒绝、raw world缺失/非空/错误URL、未知已有shell零query零exit、自有正常exit、query失败/超时/超限、import/help/digest/flags惰性、真实T304历史工具变化不影响旧blob核而当前静态/gateway变化拒绝、报告大小/重复键/符号链接拒绝与直接传模型参数。

未运行完整默认回归；成功T308整份validator语义、实际pins与真实模式尚未验证。交付为有限准备，不作冻结完成或实际存档观察声明。

## T314 fresh 恢复接续（已准备，真实成功仍未冻结）

Root 在本任务接续中批准了精确额外 fresh-before 归档接口。本任务已读当前 T314 driver/任务和三个真实失败/关闭归档，逐份只读核固定 SHA：

|归档|SHA256|
|---|---|
|T308-01 login-only failed|`2fcbacb9a8501b2fa2188c22fa07de279fcff067c03330594b3dfaa110df8776`|
|T312 cancel failed-validator|`8faf63db14a69e25b7340351a9b68297a62537341cd91f8845bea39fa869dfd7`|
|T312 read-only closure|`1d5e0113a1cf304c622fe14d9ffe97ef9893402733f491821cd50d69ca32d685`|

三份原始 failed/closure 不改写，直接复用 T314 `pinned_retry_bridge` 与 `historical_retry_sources` 校验原语义/固定历史 Git blobs；额外连结 T304 after、protected旧slot0、首次失败前journal SHA、swap→failed→cancel→closure 完整时间序列及合法 journal hash。成功报告的完整 `historical_tracked_tree_sha256` 必须等于重算旧历史加三桥接的映射，不丢失败或关闭证据。

新成功报告只接受 `recovery_revision=T314`、`start_mode=fresh_after_retry_close`、`fresh_start_attested/root_fresh_process_attested=true` 和精确 `retry_close_bridge_sha256`。初始实际 E>25；`prior_close=null`，`offline_preflight` 必须是实际完整 raw state 经原 `base.fresh_start_preflight` 得出的 `fresh_boot_reward_watermark`。当前工具不创造上一close，成功 context 的 `transport.last_close` 必须为 null。后续 online=E+1、最终 offline=E+2/close=E+1，仍严格 retry0、唯一Zone1、完整三角色有序正常关闭、精确三 POST、完整公开120B及其他资产全等。SQL部分20采样/九查询/180秒/1800秒freshness完全不变。

Root 新 `tools/observe_pet_swap_fresh_boot.py` 只读生成额外固定报告：tool=`T310 root fresh watermark`、status=`observed`、observed_utc、严格int post_count=0、root_fresh_process_attested=true、loaded_gateway_commit/完整loaded_gateway_sha256、实际完整 `/api/state`，以及摘要 journal `{journal_sha256,epoch_high_water,tombstone,operation_sha256}`。Root helper 用真实 `observe.validate_journal` 和 `base.journal_operation(data,E)` 检验实际watermark/原operation；T310不打开运行journal、不保存正文、不造私有snapshot。T310要求 tombstone固定reward ID、watermark严格int等E、operation恒原SHA、journal摘要等成功T308开始摘要；closure时间≤fresh-before时间≤成功T308开始。T304之后失败/取消/新启动推进envelope，因此不再错误要求fresh journal SHA等T304退出；各阶段原operation和实际桥接保持。

`tools/observe_pet_swap_fresh_boot.py` 纳入当前来源冻结，同时 fresh-before 的 `source_sha256` 必须等其 loaded_gateway_commit 下该工具历史 Git blob。当前成功T308的 gateway/static 响应/生成资源与今日完整来源严格相符。历史T304/T300 gateway 使用旧 f002 独立 Git inventory/blobs；不调用会隐含要求旧commit等今日磁盘的 `loaded_gateway_sources`。历史tracked工具/静态仅核其历史blob；历史未入Git生成资源仍严格等当前固定字节，此边界已由 root 明确批准（本批web cache未改变）。

目前 `FRESH_BOOT/FRESH_BOOT_SHA`、`REENTRY/REENTRY_SHA/REENTRY_COMMIT/REENTRY_*EPOCH`、新 `LOADED_COMMIT` 全仍 None。`require_ready` 不放行，尚未读取任何新实际fresh state、重启进程或新重登/SQL；不会从 root 口头告知的候选commit补填成功pin。Root提供并冻结真实fresh-before及成功重登后才能测试整个实际成功validator。

接续离线覆盖26项：原18项保留，加三份真实桥接/源helper调用、完整失败时间/身份/operation链，纯synthetic fresh结构E26/29/101、双flags/bridge/old close拒绝、raw world字段/empty packets/Zone/retry/creation watermark、journal epoch/type/tombstone/op/hash/额外正文拒绝、前后时间、bool/int严格projection、旧与新loaded/static分离及完整历史gateway inventory。新测试只在内存使用明确synthetic结构片段；没有actual_game_server成功标记，没有合成成功T308报告或pin，没有真实Git命令、网络或运行文件读取。最新日志 `var/t310/fresh-offline-unit-01.log`。全量默认回归与成功报告整体验证仍待root，完成本轮准备后停写。

## 实际 T308-02 输入冻结与最终离线验证

Root提供并已独立核验的新实际成功报告在 `docs/evidence/t308-pet-pocket-swap-reentry-live-02/`：

|固定输入|SHA256|
|---|---|
|report.json|`2b4f27217198bd70da49a48ce7820a6bb0624fa95c5a45bd5b74ac5b3f1a6def`|
|fresh-boot.json|`933755c5afcaf8db65c767aef55da6a4c1935c4d8fc8e6d0b2a926e39e582249`|

工具和新loaded commit均为 `ccb2f2c21d13cdfa33b93c6b254b965837dad84b`，实际fresh E26/closeNone、online27、最终offline28/close27/roles login+manager+zone/retry0；report结束 `2026-12-07T05:14:33.687546+00:00`。此轮仅填固定真实常量，未改变三桥接、完整公开120B、正常close、九查询、20采样或1800秒时效门禁。root附带after-closed JSON SHA `3d15784540c37e7e553acaafae649cf907d630ddedb8455ea0b65abcc791180a` 已只读核字节；它不是新SQL输入或重登替代。

最终单测31项，日志 `var/t310/pinned-offline-unit-final.log`。完整实际报告作为成功validator输入；当前source freeze和历史Git lookup在默认unit中为mock，避免将完整Git/cache依赖加入默认单测。负例包括每个固定报告字节变化，结束前/freshness超过1800秒/错误最终epoch，实际T308整份报告24类语义变更（身份、轨迹、retry、正常close、fresh flags、历史map、context prior_close、完整资产、operation、journal、source、loaded/static），实际fresh-boot9类变更（工具blob、POST计数、loaded、raw world/retry、journal水位/operation/hash、时间）。负例仅内存改造并临时重钉测试SHA，不保存为新实服归档。测试时间显式取实际结束+1秒；真实运行时钟与1800秒期限未改，恰1800秒可过、超过1微秒拒绝。

main全流程另用真实报告/current_public与明确synthetic SQL/HTTP/credential/console mocks，核offline28/close27的20样本、9查询、选定字段有限match、输出/异常白名单、凭据清空、失败不发布局部比较及输出不可覆盖。临时输出被移除，没有把模拟查询归档为实服SQL。

专项实际历史Git只读验证也通过：`var/t310/actual-historical-validation.json`，1206次仅 `git show/ls-tree`、13.876秒；整份实际validator与所有历史helper使用真实Git blobs，唯一prospective current T310 freeze因尚未提交而用独立替身，current generated资源hash沿root实际报告而未重读共享cache。socket/HTTP/credential/console均失败哨兵，没有配置/运行journal/进程/实服操作。没有把这一限定检查冒称当前完整来源冻结；该最后步骤仍由root在提交后完成。

最终driver/test/task与验证日志SHA见 `var/t310/pinned-delivery-sha256.json`。本轮完成停写，待root主审/当前source冻结和独占唯一九SELECT。此任务本身没有新SQL观察，不能称交换存档、原子性或崩溃耐久已验证。

Root已读最终完整driver、复用console链与T318独立审查；主库31项/5.646秒通过。准备提交后以当前完整320源及真实Git冻结无mock再验证，之后独占执行固定九SELECT。当前仍没有新数据库结果。

## Root实际只读执行

已在4ef010c执行唯一T310-01，root当前完整320源/151Git blobs无mock预检通过（var/t310-root-frozen-preflight-01.json），真实九SELECT/20离线样本、console退出及选定字段match通过。2026-12-07T05:22:12.728348至05:22:43.475175UTC。两serial对应order19→3与3→19，其余selected字段一致；root另核当前offline28/retry0/close27和source start/end。报告docs/evidence/t310-pet-pocket-swap-save-01.json SHA5e02ab1f23900ff0c4c782bb3237f63215f9fb5a41dd9dfdeb0aeadf55e9e991。报告中工具历史source以4ef010c Git blobs为准，本追加文字不是该执行时的源。只接受partial_field_observation，结束操作权，无需重复查询。
