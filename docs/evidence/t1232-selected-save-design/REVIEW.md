# T1232 · 1018三操作所选保存最小复用设计

结论：建议在现 `tools/check_enchant_result_save.py` 追加独立显式 `--material1018` 模式，沿原 `owned_console_query.run_fixed_query`、凭据stdin通道、正常offline/close与源指纹门。**本次不实施、不查询**；仅提供固定19列、最多2条有效物品记录的一次SELECT候选，LIMIT3作溢出哨兵。实际1018结果尚未作为设计输入，expected/outcome均保留null，不填写假后像。

## 固定查询及范围

query.sql为单行精确SELECT（文件末换行不是query字符串的一部分）；query-design.json保存19列与原串SHA。固定 `id_idx=1/hero_order=0/hero_type=0/BINARY name='arlen1707'`；JOIN只选同owner/order的物品号1018与9004，跨socket查找，不用报告值拼SQL，不固定源袋槽或临时首空槽。每行19个数值列：

1. owner_id、hero_order、hero_type、carried_gold、hero_count。
2. selected_rows：该角色所有socket中1018/9004总行数；item1018.rows与total_count；socket_rows：同角色、该结果行socket地址上所有物品行数。
3. socket_type、socket_num、item_idx、count、opt、opt_level、duration、synergy、synergy_level、serial。

9004必有且只1行、socket_type=2/socket_num=6；普通1018剩余时只1行、socket_type=0/socket_num为实际fresh源槽。末件成功消费时仅9004一行，但同一行的1018聚合必须0行0量。目标跨socket总数由selected_rows−item1018.rows=1及实际返回唯一9004共同证明；不再加冗余9004 count列。socket_rows必须1，避免未选物品占同一地址被遗漏。

有效返回仅1或2行，与真实期望相符；任何3行、重复item/address、缺9004、NULL/coalesce=-1、额外容器、额外1018堆/9004、hero_count!=1均拒绝。LIMIT3即使截断更多行也会拒绝，selected_rows总数同时提供溢出事实。没有银行、其他角色/账号、宠物或全物品读取，没有schema/table额外查询。

## 实际后像及匹配器合同

未来应新增局部纯 `synergy_expectation(src)`、`synergy_matching_rows(rows,expected)`（命名建议，尚未实现）。先核完整实际证据，才能得到expected；SQL读取不是经济ACK。

- 先重放三条精确五键receipt：unequip→synergy_upgrade→equip。复用真实 `synergy_equipment_proof` / `synergy_upgrade_proof` 与 `synergy_asset_observation`，raw从本次fresh起，按真实before/after截断；检查完整public而非只看status。
- confirmed result0或2：源从fresh完整普通1018恰减1，0则全槽消失；目标在袋内仅synergy_level±1，穿回后以装备槽6重新寻址，除slot与已证明synergy_level外其余完整字段保持。result2同样完成消费，不是再试授权。
- clean5/6：真实C4拒绝、零源/目标85、全资产前像、正常独立equip收据和恢复全齐；源count及完整字段不变，9004原级不变。报告outcome保持rejected_restored，不能改称upgrade成功。
- final装备6的9004完整7个非地址字段和socket(2,6)与最后equip after、reloaded、recovered、before_close一致；所有1018实例只有实际预期剩余行或全无。GP在三阶段及完整终态保持fresh值。
- 所有JSON/SQL数值必须type is int，拒bool/float/字符串、列数不符、超域。匹配按(item_idx,socket_type,socket_num)建唯一映射，SQL排序仅稳定输出，不把行号当身份。
- SQL opt/opt_level分别映射wire option/option_level，synergy与synergy_level分离。普通1018及9004的duration均精确0，可直接比较；不借旧timer的存储/网络时间转换。
- serial两物品都只接受完整实际整数读取及既有数据库字段范围，不预猜0、正数或历史具体值，不套新201 MakeNew规则、不比较二者串号是否不同。报告另以十进制字符串呈现防JS精度丢失，明确newly_observed_no_wire_preimage；没有串号连续性/全库唯一性结论。末件1018消失则没有serial可读取，不造0作为实际记录。

19列建议使用已证u_item unsigned整数范围（serial至uint64上界）；实现前可只读复用原schema/字段证据，不增加当前schema查询。即使将来发现需要某serial生成规则，也应独立明确证据后冻结，不能从网络八字段或名称推断。

## 可直接复用与不能照搬

|现函数/文件|用途|保留边界|
|---|---|---|
|owned_console_query.run_fixed_query|唯一固定SELECT allowlist、12KB、bounded stdout、私密stdin/console正常退出|不新增SSH/连接器、不传任意query参数、不自动重试|
|check_inventory_save.load_credentials|既有私密加载路径|仅root源/证据/offline全部核完后读取；本次未调用/未读setup-doc|
|check_enchant_result_save._refined_file / _refined_int / _option_equal|有限文件读取及SHA、真整数/JSON比较|只复用低层，不调用固定876/877期望或来源入口|
|_refined_bundle|report/raw/root-audit SHA与执行源闭包校验思路|实际审核status及归档路径必须等首样本冻结；旧函数要求当前磁盘源等于执行源，若已漂移须显式核当次已归档源码，不能忽略差异|
|refined_offline|完整epoch/offline/worldNone/zerozone/last_close结构门|root真正执行前后各核，expected close来自实际完成样本，非设计常量|
|evasion_main / evasion_matching_rows|一次query、源/证据前后复核、19列多行精确映射的结构|新模式独立expected/columns/query；不能调用其四记录/旧201串号/877缺失断言|
|matching_rows|严格列表/真int/完整列的基础概念|它只接受1行且旧serial_columns>0，不可原样用作本次1或2行任意实际serial|
|check_equipment_save.compare|已证pocket→socket0、equipment→socket2，9004装备6与duration0映射；serial仅观察边界|该T394工具固定旧T392、8条SELECT及31条物品，不能直接运行或复制全库范围|
|wear_expectation / wear_matching_rows|穿脱完成与normal-close核验、非负serial仅观察的先例|旧slot2/5910/311和额外relogin完全不适用|
|T1225四纯接口及refined_entry_proof|当次真实三段和恢复全包复核|必须从完整原证重算，不能信报告预写proof或让新68补旧ACK|

## 首次实际后必须提供并冻结的输入

1. 原actual report、完整packets.ndjson及SHA，真实三请求body/UUID、对应SSE/实际写前floor与全部原85/BC/8A/B/C4，独立root audit绑定report/raw SHA。审核status精确字符串待实际后root冻结，不预标通过。
2. fresh、三条receipt各before/after、cancelled、reloaded、before_resync、recovered、before_close以及root arm/dispatch完整快照；根回调全资产结果、600秒/唯一89+C3+88及恢复预算、正常取消/刷新零POST事实。若同label真实重复，只有合同明确且全对象严格相同才能兼容，不自动去重。
3. 完成恢复原66/8×67/68/43/44/4A/46及当前owner绑定，inventory_operation清None、inventory_previous真实旧历史、equipment_operation最后equip+prior_session；不能用恢复中的9004级数替代旧三证。
4. 完整normal-close/terminal offline、准确最后在线epoch、manager/zone角色关闭及无晚经济包、运行时/部署/lease/释放映射。尚未关闭、cleanup仅恢复了partial、缺穿回或自动恢复取代完成分支均不能进入此mode。
5. 本次全部执行源码清单及归档SHA、T1221配置核同报告SHA、原T1213/9004 provider证据；保存工具/测试/合同/共享transport本次冻结SHA。历史810/CROSS只证明fresh前件，不可当此次1018 SQL前像。

这些输入缺失时先拒绝，不能通过先查询“看看DB”来补经济证据。若actual报告failed或异常尾包，现设计不提供failed兼容；由root另冻结精确有限例外后实现，原报告不改写。

## 最小执行及报告建议

root取得实际完整样本并审计后，另开有限实现任务，只追加一个显式mode/一条SQL/纯期望及匹配器/少量意义单测。root在源码证据固定、normal-close和fresh offline、独占读租约完成后，才调用既有credentials loader+run_fixed_query一次；任何不明不重发。前后复核offline close、所有source/evidence SHA；console_logged_out严格True。输出read_only、query/columns/SHA、原report/audit/raw/source绑定、actual_outcome、expected_by_socket、raw numeric rows、精确serial文本、selected_field_match、source_hashes_stable/evidence_stable/console_logged_out，complete须以上全部满足。

测试建议仅：真实模型构造的升/降/clean5/6期望、源末件消失、动态源槽、重复/第三行/socket冲突/真类型拒、字段或GP不符、serial大整数无wire前像、failed/partial/新68不补ACK。可复用T1225 synthetic builders但明确不是actual。

仅证明所选1018/9004完整存储字段、容器地址、数量与GP在正常退出后的读取吻合。其余全资产由实际原包/恢复守卫保护，不宣称全库保存、原子事务、crash durability、派生stats收益、maxHP、活动宠vital欠项或Windows完成。

## 本次产物与停止点

仅写var/t1232。prepare_design.py只用标准库生成固定候选并核19列、单SELECT、LIMIT3、长度及无换行/无银行；没有导入/调用查询或凭据函数。query-design.json实际expected/outcome为空。input-sha256.json绑定本次读取文件；sha256.json绑定设计产物。无新树/驱动/公共工具修改，无query/main/网络/HTTP/SQL/服务执行。完成停止，等待root后续决策。
