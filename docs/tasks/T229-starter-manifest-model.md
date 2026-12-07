# T229 — NPC383 配置派生奖励清单纯模型

2026-12-07；root 分派基线 `54154c3`（本任务未运行 Git）。已读 README、CURRENT、CONTRACTS、T221/T225 最终报告、T201 语义与 T213 归档说明。仅新增 `gateway/starter_reward_manifest.py`、`tests/unit/test_starter_reward_manifest.py` 和本文，未接生产路由、UI、领取意图、费用或存档。实际配置行仍未读取；全部测试行是合成数据，不是新角色、现服或宠物样本。

## 接口与严格输入

`derive_expected_manifest(item_rows, monster_rows) -> dict` 是无 I/O、无时间／随机依赖的纯函数，仅导入标准库 hashlib/json。输入必须是两个原生 list，每行原生 dict，键集合精确匹配下表；每值为严格 `type(value) is int`，拒绝 bool、float、字符串、NULL、负数和越界，不模仿加载器的宽松转换。

|数组|精确字段及范围|完整身份集合|
|---|---|---|
|item_rows|idx/maxCnt/duration：u16；type/duration_type：u8|5904、5905、5906、5907、5908、5909、5910、8115、8326、8423、8593|
|monster_rows|type/start_base_level/duration：u16；restrict_type/sp/sexratio/duration_type：u8|208、278、327、341|

每行身份唯一且集合完整，不依赖数组顺序或字典键顺序。错误输入统一抛 ValueError，无部分返回且不修改输入。调用者必须先完成 SQL 文本严格解析；本接口不读 SQL、工具证据或任意文件，不宣称传入行已被独立认证。

## 冻结返回结构

顶层为纯 JSON 数据，schema 固定 `lrmm-starter-configuration-manifest-v1`，state 固定 `configuration_derived`。

|字段|内容与后续使用边界|
|---|---|
|configuration_status|supported / unsupported；仅表示此网页首版配置 profile 可否采用，不是原 Lua 返回值、实际领取成功或执行许可|
|unsupported_reasons|按固定调用顺序记录 `{script_call,resource,reason}`；同资源多次调用分别保留|
|item_calls|12 次正 AddItemCount 原顺序；每项 `{script_call,resource,requested_quantity,expected_quantity,configuration_outcome,configuration}`；configuration 是该行原字段独立副本|
|item_totals|按数值 resource 升序的10项 `{resource,expected_quantity}`；配置拒绝保留0，8423不在其中；不要求特定槽数|
|negative_item_call|独立第4调用8423/-999；baseline_quantity0、expected_quantity0、configuration_outcome=no_change、notification_expectation=no_85_required，原行完整保留|
|pet_calls|6次 AddHench 原顺序208/208/208/341/327/278；逐项含 script_call/resource/lua_argument1/configuration/candidate_values/candidate_count/level_parameters/configuration_status/unsupported_reasons|
|policy / limits|空前态、按调用数量条件、unsupported政策、无槽位预测、无非空特殊合并模拟；80/20容量、12/6调用、u8/u16字段、sp位和等级运算常数等，均参与摘要|
|evidence_limits|输入来源未认证、运行加载未观察、实际生成／随机字段未观察、实际数量／计时未观察、完整领取／持久化未观察|
|digest|除digest字段外整个返回对象的SHA256；具体规范见下文|

`script_call` 是原25调用中的一基序号，故 items 为5、6、7、14..22，pets 为8..13，负数为4。它不是包序号、ACK、槽位或实际成功序号。

SHA256 输入为 `json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')`，body 为完整返回数据去掉 digest。digest 包含全部原字段、派生结果、政策和限制，输入排序不影响它。它认证配置派生对象的内容，不认证外部来源、存档、Lua VM 或运行内存。返回对象可修改，但修改后必须重新核摘要；未来后置模型不能信任调用者仅提交的 digest 字符串。

## 数量与宠物边界

物品按 T201/T225：maxCnt0每次正调用预期1；0<M<q 时整次预期0并明确 configuration_reject；M>=q 预期q。12次调用均保留；5908、5909各两次1分别累计，非堆叠与容量1也累计2，不错误合成单次请求2。type60原值保留，不模拟非空背包特殊合并。时效原字段完整保留，不预测计时记录。

物品调用 configuration_reject 令网页首版 configuration_status=unsupported，理由 item_call_configuration_reject。这是首版保守准入政策；不表示原脚本停止、其它调用不执行、已生成资产回滚，也不表示原环境不支持该功能。后续调用和六宠配置仍完整输出。

宠物 sp 仅按0x02/04/08/10/20依次展开候选1..5，忽略其它位；空候选明确 empty_candidate_set / unsupported，绝不恢复加载器早先的默认候选。未执行 GetRandom；sexratio仅保留配置值，不推概率或实际0/1字段。

level_parameters 包含 current_level_u16=B、maximum_level_u16、b_plus_25_untruncated、addition_overflow、restricted_to_base。最大等级参数按原加载器16位语义为 `(B+25)%65536`；restrict_type含0x10时后续覆写为B。两参数是生成函数输入，不是随机等级区间，也不是六条实际record35/33。未新增封包上限、Refresh或属性预测。

任何 B+25>65535 都保留原B、未截断加法及真实u16结果，并以 web_profile_intermediate_overflow 标 unsupported；不猜合理等级、不夹到200或65535。restrict位成立时最终最大参数虽回到B，仍因已发生中间溢出保守拒绝首版profile；**这是网页策略，不声称原服务器会拒绝生成**。即使状态supported，也没有实际六宠record、性别、随机候选结果、成长、属性、槽位、时效或领取完整性证明。

## 离线检查与停止边界

已实际运行 `python3 -B -m unittest discover -s tests/unit -p test_starter_reward_manifest.py -v`，14项全部通过，包含全部256个sp值的候选展开，以及各字段多个类型／范围破坏子例。覆盖99/10可堆叠、非堆叠、低容量整次拒绝、重复调用不丢失、负数独立、空候选、restrict与u16溢出边界、schema多余／缺失字段、bool、ID缺失／重复／未知、乱序稳定摘要、policy/limits摘要覆盖、输入输出及重复实例隔离。没有把合成参数或这些测试称作实服结果。

受测工作树文件SHA256：实现 `0f5ee97c3eebc7c0af36979fcf3f413a3e9a1f3e825761a52adaa81e5aeaf58c`；测试 `d69eabe878f061ada4c2209ae8faccd6276db4aba08c9e91762bfdf7e14c27d8`。仅归档这两个具体文件，不声称整个共享工作树固定。

未访问网络、console、SQL、游戏、凭据、缓存或原始客户端；未操作网关／服务进程、Git 或既有证据。未运行全系统／资源／浏览器检查；该纯模块尚无生产引用。完成后停止写入，待 root 验收和后续独立接线。
