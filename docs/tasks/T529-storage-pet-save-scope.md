# T529 宠物存档查询复用与唯一缺口

短agent两次有限只读研究，root已核8个ELF窗口及静态FRM完整SHA，evidence/t529-storage-pet-save-schema.json。没有新数据库/网络/凭据或镜像写入。

现有T505/T520十一SELECT仅覆盖u_store/u_store_item/u_hero/u_item，不能作宠物保存。T300/T310/T370的口袋SQL/model硬编码旧角色槽1，不能原样用于当前1707120702槽2。复用storage_save_model的固定TARGET/ACCOUNT（账号ID在子查询中，不输出）、严格数字行/metadata约束，以及check_storage_save.run_console(query_plan,stream_factory)、现有REMOTE_RUNNER与完整帧/正常退出。不得复写固定旧模型常量。

口袋u_hench_{id_idx%10}，WHERE账号AND hero_order=2，不筛position以显露异常；最低serial/position/hench_order/monster_type，最多23行、LIMIT24，地址为0/<3或1/<20，非零唯一u64 serial/唯一地址。已有48列映射可按需要复用，不为最小身份布局重复全奖励模型。

仓库已补唯一静态未知：u_store_hench_{id_idx%10}，WHERE仅账号，无hero_order或position。原Load SELECT VA81298ac/522B末尾from u_store_hench_%d where id_idx=%u；Save格式VA812ac0c/495B与表名812ae0c/17B一致。load/save分别806208c..620be与806a814..a83d验证账号模10；806aacb..ab0a核serial/hench_order/monster_type来源。离线frm10378B、列连续块9961起前四列id_idx/serial/hench_order/monster_type，4120不是列名块。root证据有完整8窗SHA。

最小库查询serial,hench_order,monster_type，ORDER BY hench_order,serial LIMIT61；全自有账号0..59，唯一槽/非零唯一u64serial、与口袋不能重复。先固定身份/账号模10=1门禁再用_1，不扫描其它分片。当前部署schema仍需有限元数据，静态FRM不替代实际DDL。

下一真实SQL必须绑定最新实际正常close/offline及public/目录；T527现已close136/offline137，不能复用T520离线134。raw120不含永久serial，读取只能将当前SQL位置/资源与当前权威容器核对；需要跨容器serial保持结论时必须有两个独立真实SQL样本，不从raw_hash或旧槽1SQL制造。只在整轮取回后查库不能证明中间库0持久化。所有结论保持所选字段范围，非原子快照或崩溃耐久。
