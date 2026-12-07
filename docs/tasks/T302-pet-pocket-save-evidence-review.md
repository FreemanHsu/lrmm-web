# T302 — 实际口袋移动、被动重登与固定 SQL 证据独立审查

2026-12-07，root 分派冻结基线 `7743a40c2dd12e36939b4623da84264b72162491`。结论：**未发现阻断本次有限字段观察结论的证据矛盾**。实际 T292 唯一空槽0→19、T296 正常被动重登及 T300 固定 SELECT 的归档来源与被选字段一致；只接受 `partial_field_observation`，不升级为完整持久化或宠物管理全范围完成。交付仅待 root 验收。

本任务仅新增 `tests/assets/test_pet_pocket_save_evidence_review.py`、本文和 `var/t302/`。只读 CURRENT、CONTRACTS 宠物契约、T292/T296/T299/T300/T301 任务、实际报告和相关 driver/model/console/parser 代码；只执行本地 Git `ls-tree/show`、文件读取、纯比较及本测试。没有实服、HTTP、SQL、console、SSH、凭据、运行 journal、旧 system.dat、浏览器、进程管理、共享缓存或 Git 写入。没有重登、重新移动或合成新数据库观察。

## 冻结来源核对

T300 报告开始/结束 302 项 hash 全等，规范 JSON digest 为 `0474eb73043dc46714e4822d180eda50bff450fbfdd3f956b5c7ebe00c1915bf`。其中 **133 项逐一对应 7743a40 的 Git blob**；另 **169 项是未入 Git 的 web 生成资源**，逐一只读现存字节核报告 SHA。不能称全部302项都有Git blob。T300 任务文字已由 root 追加执行记录，审查仍使用当时冻结 blob，不要求后续任务文档永远不变。

T292 的282项来源中113项核 `f002a6ab63fdd096348f9d1b01b50c610f0ff525` blob，T296 的285项中116项核 `5cc6d9f19eb6b98d214b850eb608cb7f813b7878` blob；两份 `tool_tracked_tree_sha256` 全等重算结果，余169项生成资源各自逐一核字节。两个报告的64个 loaded gateway hash 均匹配 f002a6a blob，每份54个实际 HTTP 静态 body hash 均匹配各自归档源及 T300 冻结源。没有重新请求静态资源。loaded provenance 仍为 root 独立声明加本地 blob 对比，不是本任务重新证明运行进程内存。

实际冻结 driver SHA `9274220f7fd8c4b9de4ec030f1f5ebfa6786bc9ef605473b5e5c34bcc919c887`；模型 SHA `d5b91e0e575ddd50eec3e3eefb85ec5416fbf64f0dbf0d69726223f740776cb2`。新测试同时确保运行中的四个相关 query/driver/model 源与冻结 blob 一致。调用 `validate_evidence` 时使用真实本地 Git 结果，未 mock 来源；HTTP、凭据、console、socket 明确置为失败哨兵，仅运行归档门禁。

## T292、T296 归属与字节桥接

独立核 T292 实际四 POST login/select/move/logout，取消 `cancel_zero_post=true`；confirmed 收据关联同一请求/epoch15/source0/target19。包计数增量恰83 TX、91 RX、67 RX各1，没有其他增量。`raw_wire_capture=false`：计数不能独立证明先91后67，顺序依据冻结 T287/T289 生产确认器。

从 T292 before/after 各删除源0/目标19后，余下整个公开投影相同；源与目标实际120B头为 `01 00`/`01 13`，其余118B完全相等。T296 的三个POST精确 login/select/logout，epoch17/retry0 的 context、正常 offline16/close15 前态与 offline18/close17 后态、protected slot0 行摘要及专用slot1/name/type均经实际归档门禁重验。T296 无83，完整六宠120B逐只等于 T292 after；只删 epoch、player.entity_id、pets.*.generation 后整个投影相同。

T300 `current_public/reentry_context` 与 T296 原记录全文相同；没有补造当次 owner/barrier 私有快照。原奖励 operation SHA `704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43` 及原 receipt 链保持，journal hash仅来自归档声明，本任务未读取运行 journal。

## 九 SELECT、离线样本与 console 完成

九条查询 SHA 逐项等于冻结 QUERY_PLAN：tables、schemas、counts_before、五张表数据、counts_after；每条为单一结尾分号的固定 SELECT，原65个schema选定字段不扩列。`queries_dispatched=maximum_queries=9`、最终 `query_step=counts_after`、`inspection_complete=true`、`console_logged_out=true`，无失败标记或重试。

报告20个离线样本全文均为 offline18/retry0/connectedfalse/readyfalse、close17 complete、有序 roles login/manager/zone。冻结driver对每条查询前后取样，加总前后各一次：1+9×2+1=20；取样时 source 前后核、归档及freshness核、实际 GET wrapper 先要求原始 `world=null` 再投影。报告20条本身不保存world和单条时间戳，不能冒充20份原始HTTP响应；root另存查询后原始状态明确 world=null，包计数与T296退出前相同。

已读冻结 console 控制流：每次只接受固定QUERY_PLAN；未知已有shell拒绝；确认本次登录后执行一条查询，读到 QUERY_DONE 和 shell，再发送exit并等login prompt才返回 `console_logged_out=true`；非零query退出码不走成功。driver逐条要求read_only/logout同时为true，任一失败不会发布完成比较。因此归档成功状态与九次正常退出控制流一致。**归档没有逐条原始 console transcript、原始表类型行、hero name-match marker或逐查询时间；不能宣称本审查独立重读数据库或逐条原始终端输出。** retained `stored` 是执行器规范化结果，后续纯重建只用于核其内部一致性。

## 时间与非阻断发现

归档时间严格有序：旧T250 SQL→T292 03:49:04.365886–03:49:07.927129UTC→T296 03:59:18.326583–03:59:21.123668UTC→T300前态04:12:49.702524UTC→查询04:13:11.011595–04:13:36.955757UTC→后态04:14:59.514711UTC。查询耗时25.944162秒，开始/结束距T296完成829.887927/855.832089秒，均小于1800秒门禁。

唯一非阻断发现：before报告 `reentry_age_seconds=808.579026`，而其 `observed_utc` 减T296完成时间为808.578856，相差 **170微秒**，符合独立取时诊断差异。首轮新测试按完全同一取时断言导致1项失败，保留 `var/t302/independent-unit-01.log`（9项、8过1失败、11.834秒）。仅将该诊断年龄核对改为1ms容差，时间排序、180秒执行界限、1800秒freshness仍严格使用原归档时间戳；没有改动原证据。root已确认保留该发现。

## 选定 SQL 差异与120B映射

独立按SQL serial索引hero/pet、按socket_type/socket_num索引item，逐字段对比T250旧值与T300实际保留值；所有选定列中恰三处变化：

|表/内部序号|字段|旧值|T300值|
|---|---|---|---|
|u_hero / 7716319698333339649|now_zone_x|93|107|
|u_hero / 7716319698333339649|now_zone_y|111|108|
|u_hench_1 / 7716366045677772801|hench_order|0|19|

五表行数1/12/6/0/0，前后counts一致。原槽0宠物serial未换给另一只208，其他五宠serial与字段全等；item各地址serial/count/duration等全等，8326仍10800。直接从每只实际120B独立按偏移解析地址、resource、sex/state、mixnum、level、64位exp、14 stats中的HP/MP、growth/enchant、开放槽数与三装备ID/duration，逐项等于SQL保留值；六宠raw SHA与origin核一致。

另从本次实际 `stored` 重建数值行，调用原metadata/count/rows validator及纯T299模型，结果全文等于实际 `comparison`（不限于match布尔）。这一步恢复的name-match=1和固定marker只表达已成功执行器的规范化前提，不是重新获得遗失的原始SQL输出。pet raw92/96与SQL duration分别保留，仍标 `interpretation=unresolved`，不解释单位。SQL base stats/race/max level守恒不代表其public变换已闭合。

## 验证、证据 SHA 与交付边界

迁移前精确运行单文件：**10/10通过，11.686秒**，`var/t302/independent-unit-final.log`。覆盖实际来源、旧报告、轨迹、时间、九查询、20样本、三SQL差异、完整120B、独立字段映射和完整比较结果；没有再次跑实服或无关回归。

Root指出本专项依赖169项生成资源和完整本地历史Git，不适合作为默认unit测试；已按新授权移至 `tests/assets/`，沿用其 `_paths`，不修改test.sh，不通过skip伪装验证。原unit新建文件已移除。迁移后专项命令为 `python3 -B -m unittest discover -s tests/assets -p test_pet_pocket_save_evidence_review.py -v`，**10/10通过，13.505秒**，最终日志 `var/t302/independent-assets-final.log`。

|归档|SHA256|
|---|---|
|T300 save-01|`8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302`|
|T300 before|`420a111caaf8d6222b425bd55448669269b3fddc4a5a82349ea9f6554f3ff9a7`|
|T300 after|`6b84b1a1390cae5be0df9b2f8f628a71efb958509d102452c245ddd7d49b3d79`|
|T250-04|`5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e`|
|T292-01|`bb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96`|
|T296-01|`72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e`|

来源/时间是归档和root操作权声明的证据链，非密码学运行认证。分离SELECT不是原子快照、保存队列屏障或崩溃耐久性；未选列、其他角色/宠物/时效规则、永久wire身份、交换/拒绝/断线恢复、召唤/收回/复活等未验证。不得为了本审查重跑0→19、恢复旧槽或再次重登取相同正常样本。交付后停止写入，root独立验收与集成。

Root读实际审查代码后复跑10项：11.821秒通过，var/t302/root-review-01.log；接受选定字段有限证据链。生成缓存/历史Git依赖已移出unit，不改变默认无资源检查。170微秒诊断差保留，不修改历史报告。
