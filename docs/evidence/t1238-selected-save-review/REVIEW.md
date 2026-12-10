# T1238 · 1018/9004所选保存只读独审

## SQL先行结论

T1232固定19列、LIMIT3查询在其**所选字段范围内足够**，未发现越界读取或DB写入。query字符串SHA `2a425d8d3609db2d34d01bf45a34e273e3a93d56eb34576da3dd141b2c9b8708`、1197 UTF-8字节；文件尾换行不属于原字符串。独立按括号层级分列为19列，与query-design.json逐列一致；没有执行SQL。

1. WHERE固定h.id_idx=1/hero_order=0/hero_type=0且BINARY name='arlen1707'。u_item主JOIN及所有item子查询均要求同id_idx/hero_order，无任意账号、物品或SQL参数。hero_count按同1/order0检查唯一性，重复角色即使类型/名称不同也不能被WHERE隐藏。
2. 主JOIN仅1018/9004，但不先限定socket，能发现目标/材料落错容器。selected_rows与1018.rows/total_count同样跨所有socket；正确结果需selected_rows为实际预期1或2、1018.rows为0或1、总量与原经济审定后像相同，并结合唯一完整9004行得到9004总数1。没有用总量替代实际记录。
3. 每行socket_rows按同owner/order/socket_type/socket_num计数**全部物品号**，必须1，能发现未选物品占同地址；只返回该地址计数，不返回额外物品字段。matcher仍须去重地址与item，不能仅信排序。源剩余必须socket0/真实动态源槽，9004必须socket2/6，所有非地址七字段精确匹配。
4. 有效仅1或2行；LIMIT3是溢出哨兵，第三行无条件拒绝。更多行被截断时仍有3行及未LIMIT的selected_rows总数，因此不能隐藏额外1018堆/9004/重复hero；没有9004或行数不足也拒。末件消费只剩9004行，仍可由该行的材料0行0量证明源全无，不造消失源serial。
5. GP来源h.gold，逐行必须同一审定final_gold；数据中没有银行、宠物、其它账号角色、认证字段或全背包内容。只证明所选字段正常退出后的读取映射，不能称全库/原子事务/crash durability/HPMP或收益已保存。

## 字段映射与原范围

直接复用T394实际metadata（docs/evidence/t394-equipment-save-02.json）及tools/check_equipment_save.py:199–230的明确映射：pocket→socket0、equipment→socket2；SQL opt/opt_level→wire option/option_level；synergy/level独立。本次1018/9004均duration0，精确零可核，不需要九timer转换，也不扩大所选SQL去读其它记录。

T394实际metadata：serial为BIGINT UNSIGNED NOT NULL，即0..2^64−1；item_idx与duration为u32；count为u16；socket_type/socket_num/opt/opt_level/synergy/synergy_level为u8；gold为u32。duration、synergy、synergy_level可NULL，查询COALESCE(-1)必须由严格非负/期望匹配拒绝，不把NULL归一成0。精确目标9004及1018进一步由实际原记录约束，不应仅接受任意落在类型范围的数值。

所有JSON/SQL数值要type is int，拒bool/float/数字字符串；serial允许0及uint64最大值，不能照搬旧201正serial规则或据历史1018堆栈强制零。串号本次只是新读值；十进制文本另留，避免JS精度截断，不声称wire前像、串号连续性或两串号互异。旧evasion_matching_rows可借19列多行映射结构，但其四行/四item/201旧serial语义不能沿用。

## 本次实际绑定边界

root已说明T1227真实1018源94→93、9004 24→25且穿回，完成恢复自然HP BD触发旧守卫failed、正常退出816。上述事实仍须由T1235原包独审及root完整审计精确绑定report/raw/close/SHA后形成expected。本SQL不能修复或掩盖原failed，也不能用所选SELECT给旧经济操作补ACK。T1232旧设计明确不直接支持failed；root执行层需另冻结此已解释尾段的有限接受条件，不能把所有failed泛开。

## Matcher补充

SQL先行结论发出后，已读冻结 `var/t1237/selected_save_matcher.py`，SHA `aaf7112e24ef6b813740706e30b51c4fd322b12c182734cf3aae9c96137c3f2c`。仅常量和纯函数，无import、顶层调用或main。QUERY/COLUMNS/ALLOWED_QUERIES与T1232逐字节同；未见本范围阻塞。

`matching_rows`要求expected精确final_gold/material/target三键；material为完整1018八字段或None，target为equipment6完整9004后像，所有数值真int。按socket(0,dynamic)/(2,6)映射，不按行顺序；每行9列前缀精确限定唯一owner/hero、全selected行数、全材料行数与数量、socket_rows=1。完整非地址7字段逐项核同，serial独立uint64；每行形状/类型/地址与全映射集合精确，额外、缺失、重复均拒。串号文本仅匹配后输出`newly_observed_no_wire_preimage`。

独立 `probe_matcher.py` 对冻结真实函数执行30项有限断言，首轮全过：双行/顺序无关、源末件消失及隐藏材料行拒、动态源79、错误归属/GP/聚合/额外堆/地址冲突/aux、bool/float拒、uint64两端与越界、输入不变。`matcher-reviewed.py`保存所审原稿，matcher-probe.json/log绑定来源。没有调用T1237实际expectation函数或查询入口；测试SQL行全为synthetic，不是假实测，不以本probe替代T1235原包独审。

最终仅在SQL+纯matcher范围无阻塞。root须先绑定真实经济证据、尾段有限例外与正常816关闭/离线/源码/独占读权，再决定是否执行原唯一固定SELECT；本任务不获取该权限。原T1227 failed保持，不证明活动宠vital或长期完整保存。完成停止。
