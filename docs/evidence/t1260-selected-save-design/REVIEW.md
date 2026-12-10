# T1260 固定祝福共鸣所选保存准备

仅准备，状态`prepared_pending_actual_audit`。本轮没有SELECT、凭据、连接、浏览器或游戏操作，原T1255 report.status仍failed，819 timer边界与root/T1258完整验收不由本匹配器代替。不能把纯测试通过称为保存已核。

`selected_save_matcher.py`没有import、顶层调用、main或传输；接口沿T1237：`QUERY / COLUMNS / ALLOWED_QUERIES / matching_rows(rows, expected) / serial_observations(rows, expected)`。expected精确三键`final_gold/material/target`，其中两个记录完整八字段。此次固定已发生后像，不接旧末件None或任意动态槽：GP4164079835，socket0:13的1027×86且aux/duration全0；socket2:2的9003×1、option8/10、duration0、synergy194/25。

SQL是T1237原1197-byte SELECT仅替换1018→1027和9004→9003。固定owner1/order0/type0/BINARY arlen1707，JOIN仅选其1027/9003全部socket，不把socket条件提前加进WHERE而隐藏错位置/多余行。19列：owner/order/type/gold/hero_count/selected_rows/material_rows/material_total/socket_rows/socket_type/socket_num/item/count/opt/opt_level/duration/synergy/synergy_level/serial。LIMIT3仅作溢出哨兵，必须恰2行；每行前缀1/0/0/GP/1/2/1/86/1，按地址0:13、2:2匹配，不依赖结果排序。socket_rows统计同地址所有物品；源行数和总量跨所有socket，不能用聚合替代两条完整映射。继承旧COALESCE(-1)和COUNT/SUM静态语法，没有新表、JOIN或SQL输入。

所有列必须真整数，bool/float/字符串/NULL及缺列/额外列均拒。完整七个非地址物品字段逐一核期望；expected先核完整八字段、范围和本次固定源/目标。串号0..2^64-1接受且输出十进制字符串，仅标`newly_observed_no_wire_preimage`；不要求串号不同、不猜0/正数、不假造wire串号前像或全库唯一性。

## 实际期望来源与有限重放

`extract_expected.py`只读实际report/raw及已归档gzip，先逐字核同、74行原包、failed精确原因、原normal_close_verified/ended_offline标记。源归档中469个Python文件逐SHA核report.source_sha256。使用归档原helper与实际生产模型分别重放unequip、synergy_upgrade、equip；每笔原body与唯一200请求/UUID核同，原receipt/public与引用raw完全核同，保存原行号、epoch、clock、hex。局部重放序号不冒称实际SSE floor；`sse_floor_independently_verified=False`明确保留。

三笔原证：818正常85→BC03→自己8B槽2；C4 00/02/21→袋13源85从87到86→袋21目标85从24到25；清袋85→BC03→自己8A槽2。穿回尾原BD亦经原helper核对。expected从819唯一`root_failed_current`完整后像提取，并与818三笔已确认后像及跨笔GP核同。只核所选三笔引用及所选后像；没有对819 timer或完整现场/关闭重新出独审结论。原执行source_commit与report/raw/archiveSHA、每笔引用见actual-references.json。

原归档不含导入所需的静态gateway/cipher-table.json。expectation-01/-02原失败保留，首次试取archive同名成员的KeyError另记failure-notes.txt；没有替换模型或吞原包。随后只从实际source_commit的该tracked文件git blob取得，逐字核当前相同并独立pin（protocol-table-provenance.json）；此表仅满足原protocol模块导入，本次未调用连接或transport。expectation-03完成三笔重放。

## 纯验证与后续门

`python3 -B var/t1260/test_matcher.py`7项首轮全过，覆盖原SQL只改IDs/纯模块边界、结果顺序与不修改输入、缺行/重复/第三行/错socket/计数、19列严格类型、完整expected/固定槽/86与25、uint64串号及准备状态。SQL行全部synthetic，0与最大串号是边界测试值，不是实际观测。没有真实matcher失败需掩盖。

未来root须先完成T1255/root/T1258全部实际接受及原failed明确处置边界，再冻结本query/expected/原证SHA与当前完整offline820/last819/lease/source前件。只能沿既有`owned_console_query.run_fixed_query(..., allowed_queries=ALLOWED_QUERIES)`单次固定SELECT，其旧有12KB、单行字串、exact allowlist及数值结果解析边界不变；本模块不新增parser/CLI/transport或授权。实际console正常退出/前后source和现场核同由root另证。匹配成功最多证明两个所选物品及GP，不推及收益、全库、崩溃持久化或活动宠HP/MP问题。
