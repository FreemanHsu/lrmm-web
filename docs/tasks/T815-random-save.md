# T815 · 311 随机结果所选存档验收

2026-12-09，root分派基线dcbab4d。仅改 `tools/check_enchant_result_save.py`、本记录及 `var/t815-review/`；无提交、工作树或实际查询。root唯一实服/API/SQL/Chrome/进程/凭据/配置/缓存操作者。代理只读指定实际报告并执行纯离线检查；没有连接网关或读取凭据。

## 已核真实输入及实现

输入 `var/t811-random-enchant-actual01/report.json` 的五次结果为1/2/2/2/3。实际confirmed快照、三证收据、各次购买、完成态恢复、重登和final_assets相互核同：旧强化201槽12保留，311槽13余1，新强化201槽14，普通201槽15/16/17，销毁槽18缺失；携带GP783712−12500=771212。报告终态428offline、last_close427 complete。历史仓库4196989900在原报告明确非本次新读。

复用现有工具增加 `--material311`；默认875的QUERY/expectation和18列形状保留。311分支仅接受此已审五次/固定12..18布局，从报告实际字段生成预期，并逐项核初始保护、唯一独立目标、材料递减、confirmed三证收据、购买扣款、全部背包和恢复后像；不从报告生成任意SQL，不接受其它owner。完整原包的独立审查仍归root，此工具不冒充重新解码原包。

固定单SELECT为10803 bytes/75整数字段，限制id_idx1、hero_order2、hero_type0、BINARY name1707120702，LIMIT2且必须唯一行/唯一角色。选定name匹配、GP、唯一仓库及store_gold；槽12..18逐槽行数和item/count/opt/opt_level/duration/synergy/synergy_level/serial；311与201在此角色全部位置的行数及总量。槽12..17必须各一行且serial>0；槽18必须零行且八字段缺失哨兵−1；预期311行数/总量1/1，201行数/总量5/5。位置由固定socket_type0/socket_num条件约束。

复用报告hash、工具及传输依赖source hashes、查询前后同epoch offline、console logout，执行结束复核输入字节和代码hash未变。输出 `selected_new_read` 单独记录实际携带GP、新读取shared_bank_gold、历史bank值及是否相等；不能把历史值冒充新读。完成仅表示正常退出后上述所选字段匹配，不扩展为完整数据库/崩溃持久性/完整随机验收。

## 有限纯检查

`PYTHONDONTWRITEBYTECODE=1 python3 var/t815-review/check.py` 通过。复用真实T800 actual02验证默认875期望，真实T811报告推导75列；核查询仅SELECT、固定owner/slots、无写SQL和transport长度；纯内存matcher拒绝错GP/仓库/零serial/销毁槽再现/总量错误及行数维度错误。七个损坏报告反例（未完成、材料错量、未决收据、金币冲突、销毁槽再现、异角色、未offline）均拒绝。

首次纯检查把槽18原本为0的行数“改成0”，错误地期待拒绝，断言失败；仅修正测试输入为不同值后通过。这是测试假设问题，无产品变更或实际操作。证据 `var/t815-review/offline-check.json`、完整查询 `query.sql` 和可复跑脚本 `check.py`；均明确offline_only/未执行查询。

## root后续执行

root复核冻结后，保持相同428offline，使用既有setup文档执行唯一查询：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_enchant_result_save.py --material311 --setup-doc <existing-private-setup-doc> --report var/t811-random-enchant-actual01/report.json --output var/t815-random-save-01.json
```

代理已交付并停止，无待清理任务分支/worktree。root实际SQL结果另记，不能将上述纯检查作为SQL通过。

## 实际SELECT01及serial规则纠正

root随后唯一实际SELECT已返回75列，console_logged_out/source_hashes_stable均true；`var/t811-random-save-01.json` 保持原 `complete=false` 不覆盖。全部原expected非空值均相等，唯一失败是初版把可堆叠311的serial也要求正数。本次槽13实际serial=0；五个201序列均为正。上方“六个正serial”仅描述初版错误规则，已由以下原证纠正，不代表服务器存档缺陷。

先向root报告依据后才改工具，未再API/SQL：

- T798 `docs/evidence/t798-enchant-shop-generation.json` 原MakeNew：`08064e08`检查maxCnt，非零时`08064e12/08064e19`将serial低/高双字清0；只有maxCnt0经`08064e60..08064e83`调用 `CSerial::getSerial`写新serial。BuyItem `080c85a2`调用此MakeNew。
- 同归档AddMyPocketItem：堆叠首空`080a418f`调用Set复制完整记录；已有堆`080a41b3`只更新count，不生成新serial。make_new/buy_initialize_and_capacity/pocket_nonstack_and_stack三窗原hex SHA均已重算核同，未读取配置或新增区域研究。
- T804 `docs/evidence/t804-random-enchant-source.json`原表311 maxCnt999、201 maxCnt0，确定适用上述两个分支。
- `docs/evidence/t128-split-save.json`为既有实际passed/console退出，普通3704槽18×985和79×1均serial字符串0；T120/T507已有一致的堆叠规则。此历史证据只是同机制旁证，不冒充本次311新查询。

修正仅移除槽13的正数规则并把该列expected从None改为严格0；五个201仍必须正serial。75列查询完全未变，default875维持原形状。旧SQL执行时工具全文归档 `var/t815-review/original-check-enchant-result-save.py`，hash与原SQL报告记录一致。有限纯检查再次通过（含311非零serial拒绝）；未扩展测试范围。

`var/t815-review/review-captured-save.py` 只使用已捕获75字段，核原报告失败/console退出/源稳定、实际报告hash、原QUERY精确相等、旧工具归档和其它传输依赖hash；先复现旧规则失败，再断言仅expected第25列None→0且正serial列移除25。重验原证hash及历史3704记录后，用修正规则离线比对全部75字段，保存 `var/t815-review/captured-save-review-01.json`：selected_fields_match=true、new_sql_queries=0、original_complete=false。原失败报告与实际报告原字节再次核同。

离线复核确认已捕获GP771212、新读shared_bank4196989900与历史相等，311总量1、201总量5及相关槽全部匹配；不是当前新实时核对、未补造新offline守卫、未重查SQL，也未将原报告改成成功。代理再次冻结工具并停止；root可继续114流程。
