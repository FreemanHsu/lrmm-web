# T184 · 创建初始配置有限静态研究

2026-12-07；完成限定研究，交 root 主审后停止。分派背景 e545201 后创建接线；未运行Git或确认实际HEAD。

独占交付：

- [研究报告](../research/character-creation-initial-profile.md)：GameDB逻辑连接、s_hero返回列ordinal/位宽/加载与创建使用映射、type0验收已知/未知。
- [复验器](../../tools/research_creation_initial_profile.py)：默认archive-only；`--full-source`仅固定离线镜像唯一Manager成员，9窗加完整源SHA；不提供发送器或SQL执行器。
- 本任务单。

结论：`LoadDefaultSData@0807c150` 构造未限定 `select * from s_hero order by type`，经同一 GameDBSQL 加载 `SHeroData@0863ad80`（type×0x70）。0基返回列3/4为创建出生区/层、25/26/27为三个初始物品；地图复用到复活区。加载29列落+68，创建技能实际读+6e，不能混淆；本加载段未见+6e赋值。u_hero显式skill_point=0但INSERT没有gold列；所见完整建角handler没有新宠物INSERT。所有实际值、schema默认、首入图和耐久保存仍未验证。

逻辑DB：`GameDB@081cd780` 用于加载和创建；ConnectToGameDB及重连将 `DBInfo+0x10` 作为数据库名参数。本任务未读该内容，不能断言实际 schema 为S_Data。root明确要求不再读镜像其他表/配置，实际type0数值由root后续固定只读SQL取证。

## 实际检查

|检查|结果|
|---|---|
|archive-only|PASS；9归档窗及查询立即数/连接调用/列步长/创建关键字段断言|
|full-source|PASS；Manager完整SHA与9窗一致；source_windows_checked=9|
|坏源、越界地址、零长度|3项均明确拒绝|
|AST/文件尾换行/无行尾空格|PASS；三交付文件直接检查，不调用Git|

Manager源SHA：`74c0984ce25221bf8840d5dfc6aaebfdb68e635e3fec714ad9ad5fecfd3babc8`。
归档SHA：`b10e8aea5c889aba9d4ebffb48999f7464bf0d32c2f4a15353ffa9e7c93d9c68`。

仅读固定root-read.raw内GameManagerServer及路径目录元数据；临时成员副本供固定窗objdump静态分析。未读其他镜像成员、配置、账号、system.dat或新SCT；没有HTTP/网络/SQL/实服/进程操作/Git/生产改写。不运行ELF，没有创建/选角/存档测试权限。真实单次05、重登入图与新存档核对继续由root唯一调度；不把该静态交付作为实服通过。
