# T892 · 5910/311所选只读保存核对模式

有限目标：在现tools/check_enchant_result_save.py沿owned_console_query新增互斥--wear5910模式。仅写该工具、tests/unit/test_enchanted_equipment_save.py、本task；不改driver/公共console/配置/生产。基线为本任务提交。必读CURRENT、T890/T891、T819/T821末纠正、现工具及已有option模式离线测试结构。

只读固定一条数字SELECT：gamedata.u_hero固定id_idx1/hero_order2/type0/BINARY name1707120702 LIMIT2，核唯一hero与携带GP；仅关联同owner u_item 的item_idx5910/311，核5910唯一行的socket_type/socket_num、完整item/count/opt/opt_level/duration/synergy/synergy_level/serial与311行数/总量。查询文本完全静态常量，不插入报告/CLI字段，不读银行/认证/他人，不把历史slot11/13当当前。报告的最终位置来自fresh，不等于SQL过滤只固定位置。serial实读，仅要求合法非负整数，不猜starter5910必为正或等于201规则。

报告契约（T890通过消息已冻结，无未提交代码依赖）：mode=wear5910，actual_game_server true/synthetic_events false、source_hashes_stable true、errors[]、正常ended_offline/normal_close_verified；initial_assets完整资产；steps含initial_assets/recovered/relogged/final_assets，receipts可含random_1_result/equip_result/unequip_result，enchant_branch=null(已1/1跳过)/1/2，enchant_skipped bool，wear_completed bool；terminal_state正常offline，packets.ndjson/raw_sha256。结果1或跳过必须wear_completed且最终5910完整1/1在背包/装备空；result2未穿脱且目标原样、311恰少一件。保留raw文件hash验证，唯一final_assets身份/状态、GP及目标记录/311量一致；完整经济原包独立根审由root负责，别复制整个新驱动。

沿现工具执行前后offline(epoch)与报告/工具hash稳定、限定allowed_queries、共享run_fixed_query及finally控制台正常退出，未完成则如实complete false。不给新任意SQL执行接口。默认导入/help/离线纯测试不读凭据、不联网；异常输出仅类型/脱敏诊断。子agent禁止执行任何SQL/网络/Chrome/API/游戏/进程/凭据/配置/主缓存操作，只做合成输入/固定query/shape/范围/拒绝门禁测试。root实际有报告后再审查运行。

交付有限代码提交、离线检查、最终字段schema、独有var路径/未验证边界并停止。相邻T890驱动仍并行，若必要额外报告字段须消息root协调，不能读它的未提交工作树作为隐含依赖。
