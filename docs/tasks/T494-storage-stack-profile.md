# T494 固定8115普通堆叠可存配置核验

仅新增本记录、`tools/check_storage_stack_profile.py`、`tests/unit/test_storage_stack_profile.py`。子任务只做有限离线实现；root 独占实服/API/SSH/SQL/凭据/进程操作权。没有消费、出售、存取物品，没有接生产或数量UI，也没有当前服务器资格成功声明。

## 固定资格与依据复用

复用 T469 的 `IsStored` 08064370：restrict_type 的 bit3 (`&8`) 为0才可存。T372 已归档8115行（s_item.MYD offset420591，SHA256 `5c8f9b42081dc28ccfc0df6b7666d146ce07b1248c056295e2ff880c2d51b556`），原值是 `idx8115/type4/maxCnt999/duration0/duration_type0/restrict262/make_synergy_type0/make_synergy_level0`；type4不改写成type2，262的其他bit不构成仓库禁存。此行是原镜像静态证据，**不是当前数据库值**。

T225 原加载器固定列序为1/6/7/44/47/48/49/50（SQL一基），字段宽度依次u16/u8/u16/u16/u8/u16/u8/u8；T372加载器080813b0–080813d0给出restrict映射，T378复用后两项协同字段。T490 已归档899B四个窄窗；AddMyStoreItem与AddMyPocketItem读取maxCnt并选首个完整可容纳同ID堆，无合适堆才选首空。type60在不够容纳的同ID堆走特殊-2，duration_type2走AddDuration。直接复用这些证据，不重做区域反汇编。

当前配置通过条件为maxCnt999、duration0、duration_type0、restrict&8==0、非type60且type与已证原8115的4一致、两协同字段均0。额外type4一致性是本profile保守范围，不声称原版只允许type4堆叠。全部实际八字段、静态对照及逐项判断均保留；合法范围的差异返回configuration_observed但不擅自补零，未满足资格返回非零退出码。NULL、非整数字面量、越原加载宽度、重复或缺失行直接拒绝。合格也不自动开放生产；调用者还须核当次普通零附加记录及真实双域结果。

## 三步只读边界与正常退出

同一个fresh console仅最多三条固定SELECT：

1. `information_schema.TABLES`精确S_Data/s_item，LIMIT2，要求唯一BASE TABLE。
2. `information_schema.COLUMNS`仅八个所需字段，LIMIT9，要求完整唯一tag、原列序及白名单类型。
3. `SELECT idx,type,maxCnt,duration,duration_type,restrict_type,make_synergy_type,make_synergy_level FROM S_Data.s_item WHERE idx=8115 LIMIT 2;` 要求恰一行。

数字metadata标记避免输出未知字段字符串；T225已经明确原数据可用varchar/text存储数字，因此白名单允许tinyint/smallint/mediumint/int/bigint、char/varchar/tinytext/text/mediumtext/longtext，不推测真实DDL。允许nullable声明，实际NULL拒绝；浮点、decimal、enum、blob、未知类型或原列序错位在第三SELECT前停止。实际值不使用CAST或COALESCE掩盖异常；数字条件匹配到的多行/畸形行均拒绝。没有SELECT *、用户表、任意SQL/ID参数或追加查询。

复用T475/T488已验`ConsoleStream(credentials, remote=固定生成script)`和`run_console(..., query_plan=固定三步, stream_factory=...)`，不重绑定共享全局。每步dispatch前先记消耗并checkpoint；接收后先存有界脱敏观测再校验；每步前后核source/Git HEAD冻结。正常logout和末次源码核对前所有观测均provisional；未知logout留root_action_required，不重试、不exit未知他人shell。凭据仅实际执行时由原loader内存读取，finally清空，报告无凭据、原console或账号内容。

这是静态配置SQL，不依赖HTTP在线网关或角色资产前像，不新启网关、不读registry/账号。root独占声明和明确固定SELECT授权不是自动获取锁。数据库行不能证明运行进程已加载，也不证明实际存取、持久化或恢复。

## root单次执行模板

集成并提交后，root在实际集成树读取完整HEAD和当次source digest；setup doc使用root已有明确路径，输出选择不存在的新var/*.json。不把本子树提交SHA当集成HEAD，不输出或读取账号作预检。

```sh
python3 -B tools/check_storage_stack_profile.py --help
T494_SOURCE_COMMIT=$(git rev-parse HEAD)
T494_SOURCE_DIGEST=$(python3 -B tools/check_storage_stack_profile.py --print-source-digest)
python3 -B tools/check_storage_stack_profile.py \
  --read-only --exclusive-root-lease --execute-fixed-query --preflight-only \
  --source-commit "$T494_SOURCE_COMMIT" --source-digest "$T494_SOURCE_DIGEST" \
  --setup-doc "$T494_SETUP_DOC" --output var/t494-storage-stack-profile-01.json
```

import/help/digest/preflight-only不访问网络、不读取凭据/账号、不创建输出；digest和preflight只读本地源码/Git及输出路径元数据。root实际单次只读执行使用上述完整命令去掉`--preflight-only`。根级`inspection_complete=true`、`configuration_eligible=true`、`console_logged_out=true`、`observations_provisional_until_normal_logout=false`四项须同时满足才是完整当前配置核验；内嵌qualification只表示已收到行的临时判断。

## 离线验证与里程碑交接

专属测试覆盖固定只读三步及实际生成remote在模拟socket中的完整单fresh登录/查询/正常退出，metadata字符数值兼容/NULL/未知schema/列序/缺漏拒绝，八字段严格类型边界/重复/差异保存，原8115静态行逐字段核对，source/HEAD漂移、每步checkpoint、正常和未知logout、离线入口无账号/网络/输出、禁止任意SQL/ID、传输参数不影响旧默认计划。复用原T475/T461/T488传输回归，不泛化重开传输研究。

已执行专属16项、旧T475 27项、T461 16项、T488 18项，共77项通过；真实help/digest离线入口及`git diff --check`通过。均为离线验证，不是当前配置SQL成功。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_stack_profile.py'
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_save.py'
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_configuration.py'
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_expansion_save.py'
git diff --check
```

实际SQL尚未执行，生产数量入口/8115存取/双域响应/保存/恢复仍由后续功能里程碑验收。本任务全部独有成果在三个跟踪文件，无仅保存在var或临时目录的必要产物。提交后停写，root在验收集成后核cherry-pick补丁等价或实际集成记录、无活跃使用/未保存成果，再清理本任务树及临时分支；阶段报告不是审批节点。
