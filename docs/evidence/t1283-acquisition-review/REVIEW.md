# T1283 · 878取得根审计最小适配

基线`3261de405b6573ec2a8189918a9cc4ed626d8bb4`。只读T1275/T1279、现wrapper、旧`var/t1201_audit_acquire.py`与CROSS/必要辅助；本次只写本文，不执行导入式审计脚本/runner入口/attest，不访问网络、SQL、凭据、浏览器或服务。当前没有878实际，以下均为待实际后执行的要求，不构造结果。

## 必改旧审计差异

1. **身份和新接口**：旧audit第13、25、31、36行的路径/profile/877改为本次`var/t1279-acquire01`、`refined-strength-stone-878-v1`、material878/phase acquisition。receipt仍严格201→878各一、UUID不同、普通完整八字段/动态首空。第43行quote及第48行prove对象必须同时有`evasion=True, profile=STRENGTH_PROFILE, sources=STRENGTH_SOURCES`，仅旧布尔会漏新依赖。fresh要求精确六能力，legacy875不变。
2. **请求和原包**：第26–27行固定无移动POST列表不能照搬。剔除**已逐笔验证的正常move**后，仍须login/select、两组open/close/open/buy/close、logout的严格顺序；move仅NPC33/57合法接近、总≤24/各≤12、600秒，不能在未决buy或未关闭目录间夹入。游戏send114按实际数，send155=4、157=2；没有C3/return/B0/resync/其它经济动作。心跳单列，不能当业务或丢弃。四份9C逐所属请求时间区间/epoch/实体/revision核完整原目录，不仅全局zip；每笔唯一85→BE、完整body/UUID、真实OrdinaryPurchase与root_transaction_raw全等。全raw须覆盖交易区间之外，不能漏额外85/BE/C4。
3. **GP/旧物**：第62–64行旧起止GP及只保护槽1/15/19须替换。从本次fresh完整金币减两张真实quote（201≤2500、878≤500万、tax100），保留所有中间root arm/dispatch/driver快照的完整asset检查；袋19的option2/1、袋20的4/1均保护，另8593/876/1018/1027、9003/9004及其余全部资产。不能把旧option4的201当新普通目标，不能预定新槽21。原helper仍使用首UI快照差+5门，若实际失败保留并停止；root原68审计不自动授权忽略它继续业务。
4. **移动端点**：第65–66、75行`无75/latest原样/no_moves=True`仅旧样本成立。若实际move=0，以唯一原66证明位置且latest不变；否则逐实际move请求/原75、owner归属、守卫前后及现导航时间语义重放，拒错epoch/远端/未决移动，最终latest的position_valid、cell=target与真实端点一致。不能把75的reported起点直接当终点，也不能从缓存player.cell猜保存点。只有完成这些原证才输出`movement_raw_verified=True`、`saved_endpoint`和准确`saved_endpoint_source`；`no_moves`按实测真假。新wrapper只在比较副本使用已审端点，原快照保持。
5. **尾BD是新增必需字段**：旧第67行“末快照后零包”必须按实际尾段分类，新wrapper `tail_floor`会无条件读取`audit.close_tail`。以唯一`refined_before_close`完整player为起点，审原raw中其后至实际terminal的同epoch包；仅已证owner BD03字段10/11逐包单调有界重放，核完整stats/hp/mp一致，禁止BE/85/C4/BC/45等未解释改变。必须输出`close_tail={raw:<保留原序完整行>,derived_player_after_raw:<完整player>,actual_snapshot_after_tail_available:false}`。**即使尾为空也输出该形状**，derived_player等原末完整player；有尾则只建立生命下界，绝不伪造before_close/完整新快照。新prepared fresh须不低于此尾值。其它尾包若不能精确分类，停止隔离，不宽泛白名单。
6. **新历史映射**：旧第68–71行`reviewed_predecessor/from_876`不能用。按T1279现`predecessor_fresh`的已冻结819 root_failed_current+原68+真实旧尾HP38397/MP915、T1258/T1261/T1265/T1269和11 PINS重算；使用本次报告已保存的UTC/monotonic区间恢复current_end，不拿审计运行时刻扩大计时。原T1255failed保留。prepared另以本次新取得报告/审计/四份目录/两笔收据/完整raw和normalclose建立源槽映射；不能回退到旧877取得证据。
7. **实际关闭和释放**：旧第72–78行的attest/807→808改成root独占fresh现场核与实际本次epoch；核认证metadata、terminal/offline一致、last_close精确当前登录/manager/zone角色完整，不能只改常数。原active租约、runtime/部署/source SHA、预算/时间/拥有者均绑定实际report/raw；完整结束后另写released记录，保留active原件。**审查中发现prepared尚未直接核本次释放记录，已报告root；现第315–319行已补status=released、owner=root、mode=acquire、normal_close_verified、实际offline_epoch及report/raw SHA检查，第60行也将released文件加入prepared源集合。已只读确认修补；11 PINS仍是旧三租约等原证，新释放记录另由prepared闭包冻结。** 正常关闭和租约released是不同证据。

## 源归档和下游必需输出

旧第29行只比当前磁盘不足以形成持久执行源归档。实际冻结`report.source_sha256`全部成员（数量按实际，不写死601），核tracked文件与执行commit/git blob、var/生成资源精确SHA；归档tar成员集合/数量/文件类型/SHA逐项回读，无损保存report/raw、runtime、active/released lease、offline、原截图及审计脚本。不得用后改源码冒充执行源；若确需离线已审修正，单独列原/新SHA与范围，保留原failed，不能直接让旧成功status断言失效后仍出成功审计。

现wrapper下游实际依赖：`status=root_acquisition_verified`、report_sha256/raw_sha256、`acquisition_assets`（真实helper完整重算）、`saved_endpoint`、`movement_raw_verified`、上述完整`close_tail`；保留entry/actual_catalogs/purchases/全部asset_observations/predecessor_fresh_mapping/normal_close_verified/source_count/raw_rows，并补execution_source_archive_sha256及实际movement证据。`selected_sql_verified=False`；取得不等于878施用或保存。出审计后再按fresh完整201/878各采购slot八字段映射，不复用历史材料。

所有适配可在root原审计文件模式有限完成，无需新验证框架。此次不跑测试矩阵，也不对尚未发生的878断言任何计数/GP/尾包或成功。

## 读取源指纹

T1279 wrapper补释放门后SHA `651eac77ebe5a5859ceb67b198013c90b579a68d55900d08731c9e36b54a21f6`；旧audit SHA `d44a148bf75dee69dea50cafd016bf84eae89a9f8d6270227f71bb56d7bdee1b`；CROSS SHA `294523ccffdb11e8ccd0e0847df04a22521da0f62093d48cf47668f5bedb28bf`。T1275合同SHA `ff62516d560969d9a105753ce1afdcc565bf82a3100103e1ecf5639cd8895bee`，T1279任务SHA `3fe2b64af466791953588484d321a13477fcf6d09667a70034777a4bd0a87191`。仅说明适配要求，不变更源冻结状态。完成停止待root。
