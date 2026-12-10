# T1447 完成态单7所选保存纯投影候选

本目录仅准备纯投影/匹配器和固定查询副本，没有导入root保存外壳、凭据loader或console transport，没有SQL/网络/登录/现场动作。未读取未来T1444实际报告。所有新报告和SQL行检查都是明确synthetic；它们不是“保存已读”。

## 调用

`expected_candidate.expected_completed_seven(completed_report, original874_report) -> list[7×5]`

`expected_candidate.matching_rows(actual_sql_rows, expected) -> bool`

模块无文件IO、网络或传输副作用。`expected_rows`与`valid_rows`逐AST复用`var/t1424/expected_candidate.py`原函数；新入口只替换原“学习新行/扣4000GP”验收为“已完成单7、零业务重登恢复”的准入。

预期投影仅在未来实际report满足条件时从其真实recovered状态产生；固定约束如下，不能预填为actual：

```
0 7978624 3 0 1
1 1 2 8 1
1 2 1 3 1
1 3 0 0 1
1 4 0 0 1
1 7 1 5 1
1 8 0 0 1
```

要求原874报告仍failed及原明确停止原因，五POST仅login/select/allocate/cast/logout、两原收据confirmed且与请求绑定。未来报告须passed、无errors/failure/归档错误、真实来源标记、完整正常关闭与源稳定；completed reentry/recovery/zero_business/refresh_zero_POST均true。唯一fresh_entry/recovered/completed_before_close三状态都是slot2/name1707120702/type0/map057，完整六技能/7行GP-SP投影严格一致；必须有原874→fresh完整映射。

未来仅四个成功POST按序login/select/resync/logout；select固定slot2/current epoch、resync精确fresh epoch、无额外body字段；一段前向恢复和完整offline=最终entry+1、last_close精确login/manager/zone。bool/float/NULL/缺行/重复/额外技能/错误同索引计数、旧技能被改、SP/GP变化均拒绝。

## 唯一固定查询

`query.sql`逐字节复制原`var/t1424/query.sql`，含末换行文件SHA为`6879f451a909efbd49c628ace5c8b16babb8ce682d5ff42ac3846fdb97a15b22`；旧外壳使用的`.strip()`查询SHA仍为：

`32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3`

这是原一条SELECT/UNION ALL、5列、ORDER BY1,2、LIMIT34，固定owner1/socket2/type0/BINARY角色名与完整技能/重复计数范围。没有新增SQL、字段、账户域、schema探测或传输栈。

## root最小接线

1. 复用`var/t1428_selected_save.py`的单次`run_fixed_query(..., allowed_queries=(query,))`、正常console logout/finally、错误仅类型、fresh offline前后不变、source/pins/lease和结果保存流程。不要直接执行旧main：其硬编码学习7lv0/0、−4000GP验收已不适用于本次。
2. root需先完成未来T1444真实report/raw/完整资产/认证关闭/root与独审、source archive逐成员和released lease核验，再调用上述纯投影。候选不替代全资产/原包/认证/保存验收；输入“actual”标记本身不证明真实。
3. 必须同时固定原874报告/raw/root与独审/原611源tar及正常875关闭，保持原failed。未来重登恢复另有自己的执行源闭包。历史874源应按原tar+members核验，不因之后授权修helper要求历史所有磁盘路径仍等原SHA。
4. 只允许一条既有查询；返回行先真整数/形状/顺序/范围/计数核再匹配expected。query成功不能替代console正常logout、证据/源稳定或相同offline；这些仍是root现有外壳的最终complete条件。
5. 实际未来文件/审计status/归档SHA尚未提供，本候选没有虚构它们、没有可执行CLI或凭据导入。

## 验证

`check01.log`首轮6组通过（多分支）：原query bytes+strip SHA与复用函数AST一致；正确投影/输入不变；未来failed/缺恢复/重复阶段/额外施放/错epoch/选择bool/不完整关闭拒绝；三个阶段逐技能/GP/SP类型及值改变拒绝；原failed不能改标passed或把原unconfirmed收据当完成；SQL缺行/额外行/乱序/NULL/bool/float/重复计数/错误7阶或分配值拒绝。

`check-result.json`明确`SQL_executed=false`、`actual_future_read=false`。只有原874是真实既有输入；新future report flags为测试schema合成，未落为actual报告。任务完成停止，不推断保存、减伤收益、原Windows或活动宠生命修复。
