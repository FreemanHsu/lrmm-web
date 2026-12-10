# T1203 · 877首次所选保存模式设计（未实现／未查询）

建议只在现`tools/check_enchant_result_save.py`追加互斥`--material877`及独立`evasion_expectation/evasion_matching_rows/evasion_main`，复用现有限文件、原包、资产、当前offline与console运输组件。**固定SQL19列，正常恰4行，LIMIT5**；返回每条完整记录，通过实际收据映射动态新目标，不把新槽写入SQL，也不按option4过滤后假定正确。无需再次读取旧876 SELECT。旧875/311/319/876/5910的QUERY、RANDOM_QUERY、OPTION_QUERY、REFINED_QUERY、WEAR_QUERY、默认行为及旧41列结果结构保持原字节／语义；不要重构其旧函数来容纳877。

SQL草案`selected877-query.sql`为一条1209字节固定SELECT（末尾换行仅文件排版，实际constant去末换行），`columns.json`完整列序；仅gamedata.u_hero/u_item，不读账户密码、银行、其他主人或其他物品。

## 固定身份、列与限定

外层：`FROM gamedata.u_hero h JOIN gamedata.u_item i ON i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx IN (201,876,877,8593)`。

唯一身份where：`h.id_idx=1 AND h.hero_order=0 AND h.hero_type=0 AND BINARY h.name=BINARY 'arlen1707'`。

排序`ORDER BY i.item_idx,i.socket_type,i.socket_num,i.serial LIMIT 5`，分类不依赖DB排序。5是期望4行后的第一溢出行，不允许收5行后截成4行；更大的异常数由selected_rows精确发现。无动态ID、slot、owner、SQL输入，未来报告只能决定Python中的expected映射。

|列号（1起）|字段|必须满足|
|---|---|---|
|1–4|owner_id,hero_order,hero_type,carried_gold|每行精确1/0/0/实际finalGP|
|5|hero_count|id1/order0总行数1，防同角色重复或其他name/type行被where隐藏|
|6|selected_rows|该主人四个选定item全部socket总行数4，不用SUM替代明细|
|7–8|item877.rows,total_count|恰0、0；不存在任何877行，连count0残留行也不接受|
|9|socket_rows|同owner、当前行socket_type/socket_num的所有item总行数恰1，防未知item与选定记录重叠地址|
|10–11|socket_type,socket_num|实际保存地址；四条均pocket type0，slot与已审public记录精确映射|
|12–19|item_idx,count,opt,opt_level,duration,synergy,synergy_level,serial|完整八个存储值，NULL以−1返回后拒绝|

第12–18加socket_num对应网页完整八字段；socket_type和serial为额外存储证据。逐行必须list且19个**Python真int**，禁止bool、float、str、NULL；老serial7717507879908483079超过JS安全整数，不能经浮点或JS Number转换比较。

## 唯一四条完整映射

T1188既有保存报告 `docs/evidence/t1188-selected-save01/t1188-selected-save01.json` SHA `cd00a5e326cca1b0ea43079c32fc2d70caa412690c4e494ddf6decc2f6077b49`：complete/console_logged_out/source_hashes_stable/evidence_stable均true。原保存值：

- socket(0,1)：8593、count93、option/level/duration/synergy/level全0、serial0。
- socket(0,15)：876、count9、五aux全0、serial0。
- socket(0,19)：201、count1、option2/level1、duration/synergy/level0、serial **7717507879908483079**。
- 本次新目标：socket(0,`actual purchase201 receipt.slot`)；item201/count1/option4/level1/duration/synergy/level0，新serial为本次实际读取的正整数，且不得等于上述旧201串号。不得固定20/23或推测serial；应明确`new_serial_observed_no_wire_preimage`，不声称其与购买85前像或全库串号唯一性已核同。当前原MakeNew证据仅支持stack serial0、非stack正serial，沿旧保存规则，不扩大内部编码研究。

新slot须真int0..79，不与1/15/19冲突，且真实purchase→prepared fresh68→C3 target→恢复68→final均绑定同一完整记录；最终四地址集合逐项全等，禁止仅比item totals。从4行自然得到8593行数1/量93、876行数1/量9、201行数2/总量2；这是明细核同的附加描述，不替代逐记录/地址/serial检查。item877的总量0与行数0互证清空，不能只SUM0忽略残留行。

T1188这些值不是对新entry的猜测：后续877首次准入必须通过实际fresh/取得/prepared/恢复/final证明选定旧三条一直完整不变；若前像与T1188不同，模式停止，不能自动改预期或再次查询旧SELECT。槽19原串号只有T1188提供的存储前像，不从网络伪造；新查询与该有SHA历史值精确核同。

最终GP必须来自完整已审final.world.player.gold，并等于实际取得freshGP−201当次9C总价−877当次9C总价；两单价各≤2500/5000000且数量1，施用/恢复不扣款。若整个新链fresh也与T1188 GP4169082335精确映射，则final=4169082335−两真实价；不能无条件预填4164079835（那仅是两笔恰取上限的例子）。本次没有actual结果，尚无真实expected向量／新slot／新serial。

## 先完成全部离线审计，才可读取凭据

1. 新取得与prepared均显式877固定profile/phase，actual_game_server=true、synthetic_events=false、源码和原包SHA稳定、正常close/无errors/无cleanup债；独立root审计绑定各report/raw/执行源和部署T1191配置证据。配置报告SHA6b056c7c0c52eab1b3eab8a9c87a048d67fb19d2aa9fdea4c40a4abd02f23989核同，不能仅报告complete字样。root将冻结实际路径与审计status，新模式不能沿T1176 801 loading或回城失败前缀。
2. 取得阶段恰201后877两purchase receipt；每笔receipt.request_id绑定唯一真实POST、完整before catalog、85/BE原包、after公开receipt及真实OrdinaryPurchase重放。四open/四close、各商人≤12/全≤24move、2buy、≤5002500GP、600秒；无return/enchant/resync。raw当前epoch/时钟与真实snapshot前缀严格，错包／多余经济包拒绝。
3. prepared从根审取得normalclose后新fresh映射，唯一ordinary201/877均与两purchase receipt.slot及完整八字段相同；旧附加201/876/8593全保护。固定877一件，唯一C3 body与`refined_selection(...,profile_id=877ID)`核同，原材料85清槽→C4成功→目标85 option4/1三包有序，调用现`refined_enchant_proof(...,profile_id=877ID)`重放。仅未来正常首次一件清空分支，不能放宽为任意877原堆或随机分支。
4. 硬刷新零POST，完成后一次resync，只100/105认证；`refined_entry_proof`完整66/八67/68/43/44/4A/46、fresh/恢复完整资产、九timer/旧原始120B边界继续；恢复不能补业务ACK。final正常logout与terminal.last_close完整匹配，实际offline与租约保持，由root执行前后独立核。
5. 新mode显式调用`asset_observation(...,mode='acquisition'/'prepared',profile_id=877ID)`，按已确认record列表核所有实际中间快照和rootarm/dispatch。保存源不是只有最终选物；遗漏根前写快照、缺epoch、部分收据不能换成SQL正确即成功。
6. 不直接复用旧`_refined_steps/_refined_requests/_refined_selected/_refined_loading_reference`：它们分别限制单purchase、唯一item201、单买预算、旧876加载失败链。新取得同名`refined_purchase_confirmed`与`refined_cancelled`会各恰两次、不同真实快照；只能逐记录/请求ID/顺序与201和877对应，不能字典覆盖、广义去重或要求全相等。prepared旧`refined_before_resync`恰两份完整JSON相等的既有形状可按同限定接受；其它重复label不泛化。
7. 45/BC效果结束仍独立精确原包审计。现`_refined_tail`只验证T1181旧实例和失败形状，不自动适用877；没有后续正式合同前，新模式先只接受完整正常成功报告。若实际完成交易后因tail failed，保留原failed并停止本次保存入口，root先另审新真实owner/epoch/45/BC/完整world/latest，再明确最小兼容，不忽略effects或budget、不重施用。旧876尾段支持不改。

## 最小实现位置与执行约束

新增固定`EVASION_QUERY/EVASION_COLUMNS/EVASION_ALLOWED_QUERIES=(EVASION_QUERY,)`；`evasion_expectation(src)`只做本地审计，返回expected_by_socket、new_target_slot、finalGP、报告和全部证据SHA；`evasion_matching_rows`核恰4×19真实int及完整map，不套旧len(rows)==1的matching_rows。新增`evasion_main`沿旧refined_main的先离线审计→refined_offline→唯一run_fixed_query→finally再offline→源/证据稳定→写结果，无重试、不扩大查询权限。互斥`--material877`无新account/item/slot/query CLI。

返回应封存全部4行/列名、old201 serial锚及源SHA、新serial实读值、地址逐行映射和selected invariants。通用0/1结果不能掩盖console未退出、SQL错误、来源漂移；异常仅记类型、不输出凭据。租约、部署、freshoffline及执行root登记保持现做法。current配置核验不意味着已加载，实际保存须待新游戏交易完成。

动态slot只存在Python期望中，SQL字符串从不随report、slot或报价变化。外层LIMIT5和selected_rows=4都固定，不能让实际多行被挑选／排序过滤而通过。无银行保存声明、无全DB快照、无crash durability、无实际穿戴收益、无活动宠生命债解决结论。

## 本地结构核验（不等于保存通过）

`design_check.py`只生成本目录SQL草案和列名、用**明确合成**slot20/23/79及示例serial做行形状正反例，不导入transport、凭据或现保存工具，不执行查询。核19列、固定两表/身份/单SELECT/LIMIT5/1209B；错旧串号、新serial0或同旧、错option/地址/容器、socket重叠、隐藏额外行、877 count0残留行、错误GP、float精度和bool均拒。51个有限本地断言通过；只是结构证据，不产生实际expected/complete保存结果。

本任务没有修改现工具、docs、git或旧工作树，所有产物仅var/t1203。源码与引用SHA见sha256.json；旧工具源完整SHA用于后续精确不变比较。没有HTTP/SQL/网络/服务/凭据读取，不重跑T1188查询。完成停止待root冻结实施合同。
