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
