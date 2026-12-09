# T892 · 5910/311所选只读保存核对模式

有限目标：在现tools/check_enchant_result_save.py沿owned_console_query新增互斥--wear5910模式。仅写该工具、tests/unit/test_enchanted_equipment_save.py、本task；不改driver/公共console/配置/生产。基线为本任务提交。必读CURRENT、T890/T891、T819/T821末纠正、现工具及已有option模式离线测试结构。

只读固定一条数字SELECT：gamedata.u_hero固定id_idx1/hero_order2/type0/BINARY name1707120702 LIMIT2，核唯一hero与携带GP；仅关联同owner u_item 的item_idx5910/311，核5910唯一行的socket_type/socket_num、完整item/count/opt/opt_level/duration/synergy/synergy_level/serial与311行数/总量。查询文本完全静态常量，不插入报告/CLI字段，不读银行/认证/他人，不把历史slot11/13当当前。报告的最终位置来自fresh，不等于SQL过滤只固定位置。serial实读，仅要求合法非负整数，不猜starter5910必为正或等于201规则。

报告契约（T890通过消息已冻结，无未提交代码依赖）：mode=wear5910，actual_game_server true/synthetic_events false、source_hashes_stable true、errors[]、正常ended_offline/normal_close_verified；initial_assets完整资产；steps含initial_assets/recovered/relogged/final_assets，receipts可含random_1_result/equip_result/unequip_result，enchant_branch=null(已1/1跳过)/1/2，enchant_skipped bool，wear_completed bool；terminal_state正常offline，packets.ndjson/raw_sha256。结果1或跳过必须wear_completed且最终5910完整1/1在背包/装备空；result2未穿脱且目标原样、311恰少一件。保留raw文件hash验证，唯一final_assets身份/状态、GP及目标记录/311量一致；完整经济原包独立根审由root负责，别复制整个新驱动。

沿现工具执行前后offline(epoch)与报告/工具hash稳定、限定allowed_queries、共享run_fixed_query及finally控制台正常退出，未完成则如实complete false。不给新任意SQL执行接口。默认导入/help/离线纯测试不读凭据、不联网；异常输出仅类型/脱敏诊断。子agent禁止执行任何SQL/网络/Chrome/API/游戏/进程/凭据/配置/主缓存操作，只做合成输入/固定query/shape/范围/拒绝门禁测试。root实际有报告后再审查运行。

交付有限代码提交、离线检查、最终字段schema、独有var路径/未验证边界并停止。相邻T890驱动仍并行，若必要额外报告字段须消息root协调，不能读它的未提交工作树作为隐含依赖。

## 有限实现与离线交付

已沿原工具新增互斥`--wear5910`，其余875/311/319模式保持原查询；新模式只执行静态`WEAR_QUERY`且允许列表恰为该一条。查询只涉及`gamedata.u_hero/u_item`、固定owner1/order2/type0/name1707120702，外层LIMIT2；5910不按socket过滤，从全部同owner5910中要求唯一行，并实际读取socket_type/socket_num。未读银行、认证、其它owner或配置。

18列固定schema按顺序：`owner_id, hero_order, hero_type, carried_gold, hero_count, item5910.rows, item5910.socket_type, item5910.socket_num, item5910.item_idx, item5910.count, item5910.opt, item5910.opt_level, item5910.duration, item5910.synergy, item5910.synergy_level, item5910.serial, item311.rows, item311.total_count`。5910 serial只允许整数且非负，接受0；不猜起始值、不套201正serial规则，也不从85推导serial。其余17列必须逐列等于已验证报告期望；返回必须唯一18整数行，bool/float/缺项/重复行均拒绝。

报告仍使用上述冻结T890 schema，无额外必填字段：初始与四个唯一命名steps严格核本人type0、GP、完整背包记录/空装备；selected5910/311跨recovered/relogged/final一致，epoch顺序及final正常offline相符。branch1完成穿脱，最终完整1/1；branch2不宣称穿脱、目标不变且311减1；跳过仅接受初始已1/1且311不消费。成功后位置来自final fresh，不固定历史11/13槽。若上述可选receipts存在，拒绝未确认/历史会话及分支矛盾；不增加未冻结收据子字段依赖。非目标资产全量与完整经济原包仍由root独立审核，此工具不冒充该审核。

原`packets.ndjson`必须非空且SHA等于报告`raw_sha256`；执行前后核相同offline epoch，查询异常也执行后置offline。复用`owned_console_query.run_fixed_query`与原transport的finally正常退出；缺确认退出、行不符、原包/报告/工具hash变化均complete=false，异常仅记录类型。默认import/help及纯测试不读取凭据、不联网。未增加任意SQL入口，未改公共console/driver/生产。

离线验证：`python3 -B -m unittest discover -s tests/unit -p test_enchanted_equipment_save.py -v` 11项通过；`... -p test_option_upgrade_save.py -v` 7项回归通过；`git diff --check`通过。合成内存测试覆盖三分支/动态槽位/311数量、固定查询范围、serial0、严格shape/数值、身份/正常退出、互斥/help零I/O、凭据前拒绝、异常后offline与脱敏、原包/报告/工具hash变更。全部真实访问均mock，未生成或宣称真实证据。

另一次较宽`*equipment_save*.py`匹配带入既有`test_equipment_save_driver`：37项中36通过，旧`test_preflight_preserves_cipher_freeze_but_loaded_python_scope`因原报告固定主库cwd与本隔离树ROOT不同失败。保留该限制，不改旧报告/驱动，不以它重新启动已验经济流程。独有var：无。未执行SQL、网络/API/Chrome/游戏、凭据/配置读取或主缓存操作；实际存档核对与经济根审仍待root正常退出后有限使用。本地提交后停止。

## root有界收尾追加 · finish_worn5910

root消息说明actual01已311成功且88穿上成功，driver因错误的stats不变假设退出；该事实由root负责原证审核，本子任务未操作实服或读取其当前报告。新增仅由同一`--wear5910`选择的报告模式`finish_worn5910`：fresh initial_assets及initial_assets step必须仅装备6有完整5910/1/1、背包无5910，branch=None/skipped=true/wear_completed=true，receipts恰为本次confirmed unequip_result，拒绝equip/random混入。最终与recovered/relogged均空装备、完整1/1在fresh背包位置，311完整列表/总量及GP不变；正常epochs/退出、来源和原包hash门禁不变。SQL及18列完全不变。

输出增加`report_mode`及本模式仅证明脱下收尾的限制说明；不把actual01强化/穿上伪写进本次报告。`resume_source_report_sha256`与actual01原报告/资产/经济原包的链接由root独立核查，工具不自行打开其它报告或新增SQL。新增2项具体分支纯测试后，本文件13项和旧319的7项全部通过，diff检查通过；无独有var，无新增真实验证。
