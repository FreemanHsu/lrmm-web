# T1363 · 单3实际学习后的纯保存期望

状态：**actual_expected_prepared_not_selected_save**。只完成真实结果→固定所选查询期望的离线准备，未查询SQL/console、未读取凭据、未使用网络/浏览器/服务。T1362完整独审仍待root接受，本报告不替代它，也不宣称新存档已核。

`expected.json`为从真实report唯一recovered快照、经原checker的AST提取纯`expected_rows`得到的6×5完整表：

|marker|GP或skill|SP或level|reserved或allocated_sp|唯一计数|
|---|---:|---:|---:|---:|
|0|7982824|8|0|1|
|1|1|2|8|1|
|1|2|1|3|1|
|1|3|0|0|1|
|1|4|0|0|1|
|1|8|0|0|1|

实际fresh848 GP7986824/SP8，唯一学习后7982824/SP8，新增且仅新增3/0/0；恢复849全技能一致，正常退出850的last_close为849/login+manager+zone完整。所有期望来自真实快照，没有预测槽位、余额或技能数量；SP成本0不等于余额0。

metadata.json固定绑定：report `61c5a04b…`、raw `34c356a2…`、root-audit `bea1af46…`、released lease `5e9c9de0…`的完整SHA，另钉原checker及T1359查询草案。验证实际唯一/api/skills/learn、request/epoch/revision/npc绑定、同一真实receipt及前后快照；原结果窗口保留两条同时间46捕获、BE、49、A7共五行，不将其改为两次SP响应或广义去重。49 offset5..8的原redaction保持，不拿这些未定义字段作存档值。原raw窗口与完整packets中真实时界筛选逐行相等。

新技能、GP/SP及全部旧技能严格真int与合法范围；skill唯一且1..31，level0..9，allocated_sp/SP0..65535，GP0..2^32-1。纯matcher要求完整有序5列表、精确行数、每记录唯一计数1、所有字段逐项等于已固定expected；bool/float/数字字符串、缺行/多行/重复/错余额/旧技能改动/新技能升级均不得通过。没有从SQL选目标3子集来替代全技能证明。

`query.sql`沿T1359的固定5列UNION ALL、ORDER BY1,2、LIMIT34，QUERY正文SHA `32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3`；相对旧checker仅增加hero_type0和将首行hero_count改为uid1/order2所有记录计数，防同槽其它name/type重复被过滤。唯一固定拥有者uid1/order2/BINARY1707120702，所有技能heroIndex1/heroSocketNum2，输出上限34，合法上限32。无任意查询参数，无新增transport。

`matcher.py`只含无IO纯函数`valid_expected(rows)`、`matching_rows(rows, expected)`；调用者仍必须固定expected SHA及本次实际证据，不能传任意合成expected冒充本次结果。`prepare.py`只做本地证据读取、纯函数核验与var/t1363产物写入，未import原工具或调用load_credentials/main/attest/run_fixed_query。root后续应在T1362接受、fresh同850离线/所有权及源码证据稳定后，沿已审外壳执行唯一console查询；本轮没有执行权限。

15项有限检查通过。保留`check-01.log`及`prepare.failed01.py`：首轮探针错误要求root/driver收据前像整体相同，真实唯一差是bridge_ms（driver2322560012.68425，root写前2322560194.854），所有其它字段完全相同，均早于首46的2322560360.405625。修正为非clock完整字段严格相同、真实时序约束，后像/body/receipt/raw仍完整相等，check-02通过；未改原件或放宽生命/资产条件。

本任务只是所选GP/SP/全技能映射准备，不重复581执行源/六宠/全资产独审，不证明技能施放、全数据库、崩溃持久性或活动宠回退修复。全部原证前后SHA保持；只写var/t1363，无提交。完成停止。
