# T394 普通装备穿脱后的只读保存核对

仅离线实现；root 独占真实 SQL/console。固定证据 T392-02 SHA `e5e8f86bbc5d828943c07af0f406092aa4ef4771478da6db069cc4e8238fc14c`；角色 arlen1707/slot0/type0/lv200，正常 offline52/close51。不能复用旧奖励角色 serial 或 slot1 假设。

新工具只接受固定八条 SELECT 顺序：按二进制姓名、至多两行聚合身份；两张 base table；所选字段 schema；固定 uid1/slot0 两表计数；角色一行；全部物品最多96行；复核计数；复核姓名身份。身份必须唯一且 uid1/slot0/type0/lv200，serial 从真实首查询取得后与角色及末查询一致，不预猜。物品完整地址覆盖背包0–79、装备0–14；本次要求31行，重复/NULL/错误类型/错误归属、其它容器或缺失记录均拒绝，不把普通操作槽1–10误作库存范围。

比较字段：角色类型、等级、GP、HP、MP、称号、地图坐标、技能点；物品归属/容器/槽位/物品号/数量/option及等级/synergy及等级。装备6的9004与背包19空由完整地址和字段比较确认。角色 serial 与首尾唯一身份相等，物品 serial 仅观察，无先前SQL serial连续性证明。复用 `starter_reward_save_model.STATIC_WINDOWS` 已归档原服load/save SQL，925352/927792均含hp/mp，范围仅当前HP/MP；不把maxHP或装备加成派生值当保存列。

每件物品duration原值和当前公开原值全部保留。仅目标(2,6)9004结合T387普通无时效配置、既有u_item保存列映射和本次前后公开duration0，严格比较SQL duration==0，非零为mismatch。其余时效字段无通用映射，不比较；尤其时效装备11及其它时效物品绝不裁掉。宠物字段、maxHP及其它派生属性、timestamp、技能/任务保存不在本次SQL验证内。没有查询宠物表。分别SELECT不是原子快照、保存队列屏障或崩溃耐久证明；页面刷新也不是正常重登证明。

使用现有 T250/T261 有界、拒用他人shell、每次正常logout的只读console脚本与凭据helper；本工具独立固定SQL allowlist，未改共享模块。凭据仅helper内存/SSH stdin，结果不记录凭据或原始console输出。任一步源漂移、证据漂移、offline异常或console未正常退出即失败，不重试。每条查询前后都fresh读取本机state，全部查询外额外首尾采样；root仍须独立核当前PID/cwd/loaded与唯一操作权，CLI声明不是运行进程自证明。

root先审查提交三个新文件、确认源freeze和自有PID80279/loaded2f19f8560649cf1941a542b849235f69803d6bbc，再用离线`--print-source-digest`取得摘要。实际执行参数：`--exclusive-root-lease --loaded-source-attested --read-only --source-digest <64hex> --source-commit <当前40hex> --loaded-gateway-commit 2f19f8560649cf1941a542b849235f69803d6bbc --gateway-owner-pid 80279 --expected-offline-epoch 52 --expected-close-epoch 51 --setup-doc <既有私有路径> --output var/t394-equipment-save-01.json`。没有SQL/目标/报告替换参数。输出必须新的T394 var JSON；操作全过程不登录游戏角色。

离线验证：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_equipment_save_driver.py -v` 最终25项通过/0.252秒；覆盖8查询/18采样、两端身份歧义/变化、完整slot11、GP/HP/MP、9004 duration非零、其他timed值未映射保留、各附加/数量差异、重复/NULL/越界、源漂移/离线漂移、console诊断及不重试、stdin凭据与输出脱敏、非法CLI/任意SQL拒绝。首遍20项中2项失败仅因为测试误期待ValueError而既有离线守卫抛HarnessFailure(AssertionError)，修正测试异常类型后通过；守卫未放宽。离线digest模式亦通过。额外只读核313个源指纹，实际报告115个原源全部未变；loaded Python范围76项与固定报告完全一致。共享freeze另含cipher-table.json，仍保留源冻结，但不扩充历史loaded Python清单；此边界另有专项回归。未执行真实查询，未读取setup凭据，未修改生产/既有报告/cache，未提交。

## root运行前守卫修正

首轮03151ec在首个offline sample即拒绝，queries_dispatched=0，未读取凭据/未访问console，原失败报告evidence/t394-equipment-save-01.json保留。原因是复用的transport.offline_state已裁成旧summary，丢失实际world/zone_connections/handoffs，而本工具随后要求这些实际字段；单元夹具提供了完整字段，未暴露适配问题。root改为本工具固定有界GET，在legacy summary前核实际world=null/zone0/handoffs=[]，再只返回脱敏选字段；缺字段仍拒绝，不取消守卫。新增真实GET适配测试含缺world/活跃Zone/缺handoffs反例。后续新输出执行，不覆盖01、不重发已发SQL（首轮零查询）。

Root实际02：baff88f，8SELECT/18offline样本、313开始结束源SHA核验，所选字段一致，console正常退出；docs/evidence/t394-equipment-save-02.json。原01 failed不变，02为部分字段保存观察，不证明整个数据库耐久性。
