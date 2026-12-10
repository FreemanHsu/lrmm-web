# T1424 · 首次7所选保存纯准备

结论：固定五列全技能查询可原样复用；`tools/check_learning_result_save.py:15` 的 `expected_rows(report)` **没有技能3硬编码**，保持原函数即可。未来真实7尚无，本目录没有生成expected.json、未来actual/root-audit/reference/pins/租约；没有导入或执行旧wrapper/工具main/attest/loader，没有SQL、网络、游戏或凭据动作。

## 查询和原实现差异

`query.sql`逐字复制既有 `var/t1363/query.sql`。去末尾换行后的SQL正文SHA为 `32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3`。固定uid1/slot2/type0/BINARY姓名1707120702；首行owner+slot全部角色COUNT，后续全部技能行及同skill重复COUNT，ORDER BY1,2、LIMIT34。无skill7过滤、SQL插值或任意账号参数。五列分别为 `[0,GP,SP,0,hero_count]` / `[1,skill,level,allocated_sp,same_skill_count]`。合法最多32行，因此上限34能显露额外行；本次未来真实六技能才形成七行。

不要直接复用工具中的旧 `QUERY` 常量：T1359/T1363已将hero_count收紧为同uid/slot所有记录计数，并增加hero_type0条件；旧工具QUERY没有这两项改进。本次复用的是已实际T1364使用并由T1365最终审查的固定SQL，而不是修改旧工具。

`var/t1364_selected_save.py` 特定3内容包括历史路径/审核status/新增 `[1,3,0,0,1]`、fresh未学3、仅新增3及唯一学习request3；新7外壳需显式替换为本次真实证据与单7，不能原样执行T1364。`var/t1363/matcher.py` 的valid_expected末句也固定要求新3零级行，不能用该条件代替新7验证；本次candidate保留通用五列/严格范围规则，以expected_seven验证真正新增7，同时要求原五技能完整保持。

## 纯候选接口

`expected_candidate.expected_rows(report)` 是原工具函数逐字抽取，AST片段SHA在sources.json；未导入原工具及其console/credentials依赖。`expected_seven(report)`先调用原投影，再补：唯一fresh/recovered、slot2角色名/type0与057完整技能、原五技能集合1/2/3/4/8、只新增7/0/0、GP严格减4000/SP不变、唯一skill7学习请求、真实整数及范围、恢复epoch增长、offline=recovered+1、login/manager/zone完整正常关闭。返回未来实际恢复快照导出的七行，不预设GP或SP余额。

`matching_rows(rows,expected)`只核真int五列、范围/升序/唯一count与完整逐行相等。所有三函数均无IO/transport。它们是所选期望投影门，不是认证或原包审计器；传入synthetic-shaped字典能运行测试，不能由此声称该字典为真实记录。

## root实际后必须提供的前件

延续T1365 FINAL-ADDENDUM的必需pins和状态语义：本次真实学习report/raw及完整执行源码tar/members；根审和独审明确接受且绑定对应SHA/source_count/offline_epoch；真实正常退出与released记录；本次expected/query/metadata、checker/candidate/最终wrapper及当前加载证据。未来root审核状态字符串和文件名以实际冻结产物为准，本候选不伪造它们。

根审必须先证明取消/刷新零重发、唯一原46/BE/49/A7与请求/收据、六宠/全资产及一次完成态恢复；candidate不替代这些。独占fresh同一offline/操作权、pins和执行源前后稳定后，复用旧run_fixed_query唯一固定SELECT、allowed_queries=(query,)、retry0/一console、正常console退出及离线稳定后释放。匹配失败仍失败，不能以释放冒充保存成功。没有要求新查询框架或新认证。

## 有限检查

命令：`PYTHONDONTWRITEBYTECODE=1 python3 var/t1424/check.py`。首轮6组通过，含正常synthetic、失败/未关闭/source drift/重复恢复、已学7/旧技能变更/费用或SP错/错目标或重复请求、bool/float/越界、缺多行/乱序/COUNT错等有限子例。内存fixture使用虚构epoch10/12/13与GP12345→8345/SP12，仅测试数据，未写未来report或expected文件。原projection片段、固定query逐字及所有只读来源SHA核同；无失败日志需补造，首轮log保留。

范围仅主人GP/SP及全技能所选保存；不证明全数据库、崩溃持久性、技能7施放收益或活动宠生命回退。公共文件未修改、未提交；完成停止。
