# T1402 · 808 所选保存准备（未绑定）

已准备固定自有 slot2 的单 SELECT、恰1×24列、LIMIT2模板及纯matcher。只写var/t1402，未读T1400实际结果，未绑定expected或执行SQL。颜色固定22176；GP、实际消费源槽及8326完整八字段全部保留待实际后像填写，未沿用旧100报价、袋13或旧GP。

## 复用及固定范围

直接沿T1382纯模板和T1390实际保存的schema：u_hero.avatar_head→player.color，gold；u_item.socket_type=0为袋，socket_num/item_idx/count/opt/opt_level/duration/synergy/synergy_level对应完整八字段。T1390实际档案complete/matched/console退出为真，仅证明旧807这次所选数据已核，不充当808结果。解压报告SHA `ac994afc076a3f46744427206a5b80d8f43bd9b8cf0ba7d723aec12d756ee54e`。

查询只固定owner1/order2/type0/BINARY name1707120702。原22列布局保留，19–20改为808全角色COUNT/SUM；末尾加807全角色COUNT/SUM两列，二者均要求0。没有新SQL语法/运输/CLI，不读取账户表、其它角色、serial或全库明细。

|列|内容|
|---|---|
|1–6|固定身份1/2/0、颜色22176、实际最终GP、该owner/order全部hero行数1|
|7–15|8326 socket0及完整八字段，来自真实完整恢复后像|
|16–18|8326实际地址全部物品行数1、全角色8326行数1与数量总和|
|19–20|全角色所有socket中808行数/数量均0|
|21–22|真实已消费源槽固定字面量、该袋槽任何物品行数0|
|23–24|全角色所有socket中807行数/数量均0|

hero计数不按type/name过滤，避免同owner/order异名或异type重复被隐藏；8326 LEFT JOIN配合全角色及同地址计数拒重复/跨socket/槽冲突。NULL→-1不被当零接受；零count残留仍被COUNT拒绝。LIMIT2和恰1行matcher拒遗漏/重复，多行不会被任取首行。

## 未绑定接口与未来实际前件

selected_save_draft.py只有常量和纯函数，无import/IO/main/query builder/运输。`expected_rows(expected)`输入精确三键final_gold/source_slot/protected8326，完整真整数与u8/u16/u32/槽边界检查；`matching_rows(rows,expected)`仅接受恰1×24真int并逐字段完全相同。两函数校验选定值，不认证其实际来源。EXPECTED=None、expected-rows.json=null；expected-template.json的所有待绑定值为null，不能通过matcher。

query.sql现含两处同名{ACTUAL_SOURCE_SLOT}，不是可执行SQL。root需从T1400唯一已审染色收据取真实0..79源槽，与实际购入85、染色85清槽互证；将两处替成同一个十进制固定字面量，单独冻结新query及SHA。没有任意账号/商品/SQL输入接口。

final_gold只能取T1400完整恢复后像，核同当前9C真实报价、购买BE与唯一支出，不能从旧100报价计算填入；8326八字段必须取同次完整后像并与fresh保护项核同。实际808/807均不存在，消费袋槽为空。actual report/raw、唯一购买和染色原包/实际收据、取消刷新零POST、一次完整恢复、root与独审接受、正常关闭/released、完整执行源/档案SHA全部冻结后，才可绑定expected/query/pins。若实际failed/缺恢复，不能用纯matcher接受合成值替代审计或自行执行。

root执行外壳可沿T1390的已审顺序：离线证据/全部source SHA先于动态import；fresh自有offline/来源/租约核验；只在唯一SELECT前加载原凭据；现run_fixed_query(credentials, query, allowed_queries=(query,))、retry0；正常console退出、source/pins文件本身/现场前后稳定才释放，匹配另决定complete。本任务没有实现外壳或读取任何凭据。

## 有限检查与界限

4组synthetic纯测试首轮通过，日志test-01.log：旧查询最小差分/固定身份/未绑定拒绝，24列每列错值拒绝及808/807零数量残行拒绝，缺多行/列/NULL/bool/float/字符串拒绝，源槽/GP/完整8326边界与输入隔离。夹具特意用GP543210、源17/29、8326槽4，均明确合成，不冒充T1400或旧实际。没有测试失败需要保留，没有数据库语法执行或配置/游戏操作。

本模板只核所选字段，不证明整个库存、宠物、技能、全库、serial、保存队列ACK、崩溃耐久或活动宠生命修复。当前配置核同不是保存证据。来源和全部产物SHA随目录保留；完成停止待root审阅及未来实际绑定。
