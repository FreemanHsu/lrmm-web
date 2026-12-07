# T472 仓库存档归属与只读核对字段

只读原件调查，未联网、无SQL、未修改进程或缓存。root已审对应ASM、核完整ELF SHA并归档13个窗口462字节及3条原SQL常量于evidence/t472-storage-ownership-source.json，不依赖临时原映像持续存在。

## 账号归属（原机制已确认，非实服跨角色实验）

原登录HZC_Login080e15ef–080e1603把认证账号号写ZC_CLIENT_DATA+4，角色槽单独+8；HGMS_GMS_ZS_Chk_Login0808cbe5–0808cbf6核账号一致，0808ccdc–0808cd12将账号DWord及独立槽Byte送DB队列。DB_Handle_MyGameData08087338–08087396分别ExtractWord连接槽、DWord账号、Byte角色槽，HeroLoad第二参数是账号号。

HeroLoad传同账号给SelectMemberInfo（Player WHERE id_idx）、U_Hero_Load（u_hero WHERE id_idx AND hero_order）、U_Store_Load及U_Store_Item_Load（两者仅WHERE id_idx，无hero_order）。U_DB_USER_DATA::SetUserSaveData08056bae–08056bb8反向将客户端+4账号写保存结构+0，角色槽另+4；SaveGameDB080835c1–080835d4及08083678–0808368b均用结构+0保存仓库。

因此同gamedata库内同账号各角色共享仓库。不要把兄弟角色存入的行判为外来资产，也不要用当前角色serial替代id_idx或加hero_order条件。UI的当前角色receipt历史隔离是客户端操作归属要求，不表示仓库内容角色专属。

## 表与公开记录映射

原u_store列：id_idx/store_gold/store_state/last_store_time。
原u_store_item列：id_idx/serial/item_idx/socket_num/count/opt/opt_level/duration/last_check_time/synergy/synergy_level，无socket_type/hero_order。

MakeUStoreItemQuery08069f20：U_DB_ITEM+4/+8为u64 serial，+0xc物品、+1槽、+0x10数量、+0x12/+0x13附加、+0x14时效、+0x18检查时间、+0x1c/+0x1d协同。记录映射slot←socket_num、item←item_idx、count、option←opt、option_level←opt_level、duration、synergy、synergy_level。serial及last_check_time没有wire字段，不可从F8猜；serial归档为十进制字符串。

本地root-read.raw原u_store.frm 8702B SHA7aede73b61dd7133ae785ba7947d0220b3c56eae884c47703af9e100d2b11391（列名块8654）；u_store_item.frm 8952B SHA38d99b2ec9f249aa3303d31a832aa94ba8752463f8d2694d33d1a6215af1e4ed（列名块8849）。仅读两个FRM，未读账号MYD；当前部署类型/NULL约束尚未验证。

## 后续最小只读查询范围

正常退出并确认同一离线epoch后，root复用既有console helper。只允许固定1707120702/hero_order2/hero_type0的u_hero子查询解析账号（不输出账号键），唯一账号后读取u_store最多2行、u_store_item按slot/serial最多61行；异常多行/重复槽拒绝，不能静默截断或假定SQL字段数字排序。

完整slot0..59与当前目录及详情比较；last_store_time/last_check_time使用UNIX_TIMESTAMP并独立保留IS NULL标记，不能把COALESCE的0冒充实际时间。必要时元数据只读information_schema.COLUMNS，限定这两表15列加一溢出行。此记录尚未执行查询，不证明当前仓库状态、持久化成功或事务原子性。
