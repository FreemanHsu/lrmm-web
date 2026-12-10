# T1190：T1188所选保存只读验收

结论：20项有限审计通过，无具体异常。仅接受自有角色三物品与GP的正常退出后所选保存读取；原T1176 prepared02报告仍为failed，不转写成整流程成功。

结果文件 `var/t1188-selected-save01.json` SHA256：`cd00a5e326cca1b0ea43079c32fc2d70caa412690c4e494ddf6decc2f6077b49`。

## 固定查询与结果

查询精确等于当前工具REFINED_QUERY及单项allowed_queries，5167 UTF-8字节、41列、单语句分号。SHA256 `1dc81ee82f44a9ea72ec4c4d790f4939cfe51fe12c1d36109563f8330d98210a`，与执行lease一致。外层只选owner1/hero_order0/hero_type0且BINARY name arlen1707；hero_count要求该owner/slot仅1行。36个物品子查询均按i.id_idx=h.id_idx AND i.hero_order=h.hero_order关联，仅item8593/876/201；无银行、认证表、其他owner或任何写SQL。LIMIT1与COALESCE缺行哨兵不是任意选择放宽：每物品rows必须1、数量及完整字段必须等原前件，缺行/重复均不能匹配。

实际结果为1行×41个真整数，独立从原root_failed_current完整记录重建期望，与工具和lease全同：

|所选|行数/总数量|socket_type/num|完整业务字段|
|---|---|---|---|
|角色|hero_count1|owner1/slot0/type0|GP4169082335|
|8593|1/93|0/1|item8593/count93；opt、opt_level、duration、synergy、synergy_level均0；serial0|
|876|1/9|0/15|item876/count9；五附加字段均0；serial0|
|201|1/1|0/19|item201/count1；opt2/opt_level1；duration/synergy/synergy_level0；serial7717507879908483079|

201 serial大于JS安全整数范围，本审计使用Python精确整数，与原JSON十进制值逐字数值对应，未经浮点转换。该数值只验证原非堆叠生成的正serial规则，不冒称与未读取的SQL前像相同或全局唯一。逐一破坏41字段、bool/float/null/string类型、空/多行/缺列/多列均被现validator拒绝。没有放宽任何字段。

## 实际业务与原失败尾段绑定

禁用工具main/refined_main/offline/run_fixed_query/load_credentials后，只调用本地纯refined_expectation，重新读原report/raw/root-audit及取得/loading链：580份去重证据集合和每份SHA严格等于实际查询结果冻结表。803唯一C3材料85/C4/目标85、恢复804、完整旧资产及45/BC精确尾段全部沿实际模型重放；未从数据库结果倒填游戏ACK。

原report SHA `7497568a2bc037899967d5c1573db93f2cfd3d7b2b9c53d876583248dbd6146d`；raw SHA `b21083aab052e77f4dcd4dff75c93b46d4c080163f296125379f71b43482ff17`。原状态failed、原错误AssertionError/Protected asset list changed、final_step=root_failed_current完整保留，无refined_before_close伪造。结果accepted_tail严格等于原根审并通过重新计算：owner22/action1/29:14结束、BC stats/free_points不变且budget7→5、整world/latest精确重放。只在独立比较副本处理这条已证明效果差异，不修改原报告或通用资产helper。

## 源、console与租约

61执行源码与结果冻结SHA表逐项核同，工具SHA `1e9f6844b8d6c3f3b946b6634922d9d59f376523795a39c5d60cc9ed546796cf`，源commit `f5457b354ed736947e3de4c4de1d3c00b2caac6f`，active/released租约一致。全部580证据也在本审计开始/结束核同。实际日志仅一条脱敏JSON，complete/console_logged_out/source_hashes_stable/evidence_stable皆真、error_type空。

固定refined_main只有一个run_fixed_query调用，无重试循环；实际lease为maximum_console_sessions1/retries0/game_actionsfalse。原executor按精确SELECT白名单执行，只有query完成且退出码0、console执行exit并读到login prompt后才返回成功及console_logged_out true。本审计使用保存的结构化结果及冻结执行器语义，没有再次访问console；结果未保存完整console transcript，不虚构额外会话证据。

lease-active原件保持active，完成副本status=released，除完成字段/status外原字段全相同；released结果SHA绑定正确，console_logged_out和offline_unchanged为真。root独立offline-after与lease.before及原游戏terminal在mode/epoch/entry_generation/retry/phase/ready/connected/world/pending/latest/transport/packet_counts上逐项相同：offline805、last_close804完整login/manager/zone、零zone连接。未见期间游戏动作或RX计数变化。

结果actual_game_server=false表明此工具没有游戏操作，不表示SQL是合成；本次审计自身未作任何SQL、网络、凭据、HTTP、浏览器、进程或服务访问，未改主库。所选保存匹配不外推为全库保存、崩溃持久化、Windows验收或全局宠物生命债解决。

可复现：`audit.py`（所有live入口显式封禁）、`audit01.log`、`audit.json`。原件/源码/产物指纹见`sha256.json`。审计到此停止。
