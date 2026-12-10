# T1277 · 既有RefinedFlow的878有限适配

共同基线a8448c7d，独立分支codex/t1277-refined-strength-flow。按T1275/T1273/T1266/T1269，仅改现 `test_equipment_enchant_live.py`、新增strength窄测试、必要旧T1198纯fixture及本文。无新CLI/认证/transport，公开flow/proof签名和默认876保持；未改资产helper、产品、公共文档或缓存。所有检查纯离线，无HTTP、SQL、浏览器、凭据、服务或游戏操作。

新增封闭STRENGTH_PROFILE=`refined-strength-stone-878-v1`/878/8/1、STRENGTH_SOURCES（201/NPC33≤2500，878/NPC57≤5000000）及STRENGTH_EXTRA原证/测试闭包。`fixed_refined_profile`只接受876/877/878三个精确字符串。抽取私有能力门供selection与每次check共用，878严格完整六能力，876允许4/5/6、877允许5/6，旧legacy875完整核同；未知/乱序/重复/第七能力拒绝。acquisition初始化返回前及后续首业务检查均核能力，不需先拥有材料才核。

沿原877双采购分支（保留root私有evasion标志，878也为true），实际材料取完整封闭profile。acquisition只允许057、无普通201/任何878、两空槽/足额预算，严格201→878两笔、各一次、动态首空、完整两轮当前9C及真实OrdinaryPurchase 85/BE、唯一UUID/原收据；600秒、24移动/每商人12、open/close各4、总额5002500不变，禁止回城/切图/施用/恢复。prepared仅唯一普通201/878、零采购/移动、一次材料85→C4 kind0/result1→目标85 8/1，然后硬刷新零写和一次完成态恢复。原有report/四键receipt/回调顺序不变，新增材料元数据沿原字段。

root独立quote/prove复用对象需赋：`evasion=True`、`profile=deepcopy(STRENGTH_PROFILE)`、`sources=deepcopy(STRENGTH_SOURCES)`；其它last_result/rows/x.report等既有prove依赖不变。quote严格核已知877或878完整profile与相应固定sources，sources保留原int键/tuple值形状，逐字段真类型核对；不能只凭evasion=True扩大材料/价格。实例使用来源副本，避免本地修改污染常量。旧876报价路径保持。

所有旧非普通201由原完整记录保护，包括本批option2/1和4/1两件；源8593/876/1018/1027、装备9003/9004等其它资产由真实helper全量核对。原68/时效门、_normalize/T1174、owner/原entry/恢复正文均不改，不伪造bridge_ms。首业务未知、缺BE、目录非选中行变化、固定结果2/3/4或缺/乱/重原包均停止，不进入下一购买或resync；cleanup和实际前像/加载/租约由root负责。

离线验证：复用T1198假Owned/Page及真实OrdinaryPurchase/EquipmentEnchant，旧fixture仅增加默认仍877的材料/profile参数供新子类复用；旧无效profile断言改879，避免把现在合法878误称未知。9新+8旧877+13旧876共30项通过于 `var/t1277/tests-frozen-03.log`。覆盖双phase、首业务能力、两旧201、动态首空/报价槽、单件/多件、完整UUID/原85/C4/85、cancel/reload/恢复、异常不续、旧前缀、24/12/600/GP与禁止路径。entry/source-attestation和NPC查找沿既有离线边界模拟；资产门和生产模型不mock，不称正常Chrome或实服已验。

最终通过root复制的冻结依赖：`var/t1276-dependency/refined_attack_assets.py` SHA `f4ac9e580cfa23ffe400ddc6cb7b4a84f2c490bca2dce49998e04adecca85727`；真实fixture SHA `6a3865024c0f40f221ac360bcd7ca272f49464d13b80e779a00fc6126e19dae3`。`var/t1277/run_frozen.py`先逐SHA核同，再显式注册真实helper模块，防_paths回到旧helper；同时对冻结fixture的acquired/prepared/enchant再作两phase真实资产证明。副本不提交。

原失败保留：`tests-dependency-before-01.log`为旧helper不识别878及新quote把tuple误交JSON strict_equal（已改严格结构比较）；其中异常路径断言被更早依赖拒绝打断，未冒称通过。`tests-frozen-01.log`唯一失败为动态首空测试误删除九timer之一的槽4，真实helper正确拒绝；改为非时效槽2，未放宽门。02与最终03均30通过。全部旧非Refined流程及CLI、wear_raw/原entry证明/恢复方法、公开签名的AST保留检查见 `var/t1277/preservation.json`。交付源/日志/原证SHA见sha256.json；单提交后停止待root集成。T1269实际配置核同不是878实际取得/施用/收益/保存，活动宠HP/MP等欠项保持。
