# T554 · 普通购买后选定存档只读观察

本树仅离线准备，不运行游戏、HTTP、SSH、console、SQL，不读取凭据、registry或进程。当前已验真实状态仍 T552 正常152→offline153；T553 的合堆购买/85单证断线/155恢复/正常156是待 root 实跑的计划，不在此声明发生。本任务不改生产规则；工具和专项测试可先交付，最终绑定以 root 传入实际最新报告与完整终态为准。

复用 T548 单次安全 console 运行器及其有限 Python import closure，没有继承 T541/538/535 的递归证据链。固定11条 SELECT：六个必要 base table、三组选定字段 metadata、唯一身份/owner shard、hero钱包、同账号store GP/state、全部13条背包（含装备域检测）、六宠、仓库物品/宠物空计数、末尾身份。每次同一新console；身份门禁先于资产读取；无任意SQL、无重试、无写入。owner按 name1707120702/slot2/type0解析，唯一serial7716523971272904706、shard1，不硬编码账号ID或旧主角。

最新实际报告必须 passed、actual_game_server、synthetic_events=false、ended_offline、normal_close_verified、source_hashes_stable、root_action_required=false，并有唯一 `steps.before_normal_close.state` 与完整 `terminal_state`。root正常关闭后的额外GET可能只改变bridge_ms，已用真实T552两份终态核实；仅排除此有限非负观察时间，其余终态字段逐项严格相等，两文件原字节SHA仍分别绑定。显式 `--expected-count 2|3` 只选择已发生实际结果；不会重写快照。count2对应T552 wallet9100，count3仅接受实际快照wallet4100。原12槽全部已观察字段与T552保持（包括8326 duration10800），新增槽12普通3704以实际count核对；装备空。六宠位置/resource和永久serial与T541实际SQL/root验收保持。item serial输出十进制字符串，允许0/重复，不将其误当唯一身份。

仓库期望沿T552实际F8：GP4199989900、capacity60/60、SQL store_state5、空物品/宠物；T553无需新开库，绝不声称其新观察仓库目录。只核所列选定字段，不声称全成长/全raw宠物、永久item serial连续性、事务原子、存档队列屏障或崩溃持久。正常console退出且最终本地源/输入/registry字节门禁通过才解除provisional。未知或任何失败停止、root_action_required；禁止重发SQL。

root实际执行前先核自有gateway已停止、五端口及独占状态；传完整 source commit/digest，实际报告和offline文件SHA，活动lease及SHA。运行期在凭据前/每次dispatch前/console结束后核这些本地字节、当前registry ready/epoch和Git提交。lease是只读授权声明，工具不声称获得进程锁。凭据仅existing helper内部读取，不输出；报告只保留脱敏数字字段与本地SHA。输出必须新 `var/t554-*/report.json`，dispatch预留先落盘。

lease字段：owner=root、status=active、character=1707120702、slot=2、purpose含T554、source_commit、offline_epoch、offline_state_sha256、live_report_sha256、expected_count与CLI一致；account_ref="configured test account (not emitted)"、非空expected_end。此约定不自动产生lease或未来实跑证据。

```text
python3 -B tools/check_stack_purchase_save.py --help
python3 -B tools/check_stack_purchase_save.py --print-source-digest
python3 -B tools/check_stack_purchase_save.py --preflight-only \
  --read-only --exclusive-root-lease --gateway-stopped \
  --source-commit <HEAD> --source-digest <digest> \
  --live-report <实际报告> --live-report-sha256 <SHA> \
  --offline-state <实际完整offline> --offline-state-sha256 <SHA> \
  --offline-epoch <实际epoch> --expected-count <实际2或3> \
  --root-lease <活动lease> --root-lease-sha256 <SHA> \
  --setup-doc <existing-helper凭据路径> --output var/t554-新编号/report.json
```

预检无凭据/registry/网络读取、无输出目录；仅验证setup-doc路径不读取内容。root正式运行将 `--preflight-only` 换为 `--execute-fixed-queries`。实际T553报告如出现未知字段形状，先停止并有限适配，不能合成报告、根证或pins以绕过门禁。

专项：`python3 -B -m unittest discover -s tests/unit -p test_stack_purchase_save_driver.py`。测试使用真实T552/T541选定数据；SQL envelope/schema为明确合成fixture，不当成SQL执行证据。覆盖金额/count/slot/字段、角色/owner shard、宠serial、u64精度与serial0、正常console退出、身份失败停止及未知退出。未重复默认全量或低风险无关核验。

每里程碑由root在实际验收/集成后核停工、补丁等价/独有成果，先归档必要证据，再清本任务worktree和临时分支；不等待整个项目结束，不影响活跃树。当前不自删，不触main或对外推送。

离线交付结果：12项专项通过（0.494s），help/import/digest及git diff --check通过。真实T552/T541读取仅限仓库内已归档证据。执行期11 SELECT和console流程只用内存假stream测试，没有SQL或网络运行。最终T553真实报告尚未到达，本交付属于待实际绑定/实跑验证的准备完成，不能标作存档已验。
