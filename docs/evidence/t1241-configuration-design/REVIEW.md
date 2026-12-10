# T1241 · 1027 / 9003 / hero0 单次固定配置设计

交付一条固定 SELECT 候选、无动作纯 matcher 及窄测试。未查询 SQL、未读取凭据、未访问网络或进程，没有修改公共代码。原期望来自已核原源，`query-design.json.actual_rows` 为 null、query_executed 为 false；不能把本目录期望当当前配置结果。

## 固定范围与结构

`matcher_design.QUERY` / `query.sql` 完全相同（文件末 LF 不属于 SQL）。正文 **3894 UTF-8 bytes**，SHA256 `888d173c7d1f79173f16e0ffae8f99d8494d500c81c2822a426cc1097f2a0d5e`，starts `SELECT `，单条语句、无动态参数，符合现 owned_console_query 的字符串门。`ALLOWED_QUERIES=(QUERY,)`。

三分支 UNION ALL，固定 marker 12410/12411/12412，统一52列：

|marker|实际字段|尾部补零|
|---|---|---|
|12410|1027原完整49数值 + item_count + effect1027_count|0|
|12411|9003既有provider18字段 + item_count|32|
|12412|hero type0的type/equip_able + hero_count|48|

第一列均 marker。全部数值列显式 COALESCE(...,-1)，每列有唯一别名 v01..v51，避免派生表重复补零列名。各原数据分支 LIMIT2；同身份唯一计数用独立派生子查询 LIMIT2，结果2已足够拒绝任何重复，文档不把 capped2 当完整重复数量。1027 effect 总计数保留同物品完整 COUNT；任何额外 effect 都拒绝，不用 LIMIT 遮蔽效果事实。最终 ORDER BY marker LIMIT4，3行有效、第四行溢出哨兵。

只查询 S_Data.s_item 的1027与9003、s_ItemEffectiveData 的1027、s_hero 的type0。没有9004、1018、其他角色type、账户/存档、schema探测或第二条查询。即使重复行中一条被旧数值过滤丢弃，合法分支返回的同条件 capped count 仍2而拒绝；单条NULL或缺行则字段/marker不全拒绝。不靠返回行号认身份。

## 期望来源

生成器只读取并逐字段交叉核：

- T1233 `source-index.json.item_row.fields` 的1027原49数值，和 T1240 configuration-fields 完整相等；原 effects=[]，故期望 count0。
- T1240 `evidence.json.item9003.fields` 的18个provider列，和 configuration-fields 完整相等；字段顺序又与现 check_equipment_configuration.ITEM_FIELDS 字面量对齐。
- hero0 原 equip_able=201318434，来自 T1240 已核原证检查，与现原provider已用值一致；此次设计仍要求未来重新观察 type0/count1，不冒称已核当前mask。
- 1027字段顺序与T1216原49字段顺序逐项对齐；不复制1018的restrict2，1027严格restrict326/price30000000/type4/maxCnt999/equip_type7，其余按原全部零值匹配。

9003只需provider18字段，不扩大价格、全部属性效果或其它装备配置。原9003并非零附加配置；普通实例允许option8/10和synergy194，不能因名称或option误拒。查询配置不读取现装备实例，不安排脱下、施用或穿回。

## 纯matcher

`matches(rows)->bool`：外层真list恰3行，每行真list恰52列；所有值 type is int 且0..u32，拒bool/float/字符串/NULL/负数/超域。三个marker必须各一次，全部字段及padding逐项等于固定原期望，行序可变。缺失、重复、第四行、任一字段/计数变化一律 False，不修改输入。

matcher无imports、顶层调用、main、文件/网络/凭据/SQL依赖。root后续只把真实返回 `tabular_rows` 传入；源、独占租约、fresh offline与完整close、一次console登录、异常脱敏、正常console退出及执行前后SHA仍由已有root封装与 owned_console_query 承担。纯数据匹配本身不是完整执行成功。

## 验证与停止点

`python3 -B var/t1241/test_design.py`：首轮9项通过，tests-01.log保留。包括实际原字段独立重建、乱序/非突变、缺/重复/额外marker、3×52所有单元bool/float/string/NULL/-1/u32越界、每字段与padding变化、隐藏重复计数/额外effect、宽度/容器及原transport形状。全部是合成结果行，无数据库引擎或SQL运行；SQL语法与实际服务器返回仍待root受控一次执行。本轮没有失败被覆盖。

`prepare_design.py`可离线重建固定设计；input-sha256记录全部原输入，生成/核验期间读取前后不变。SHA256SUMS覆盖最终产物。当前配置、加载内存、1027成功施用、属性收益、穿回/恢复/保存以及全局生命债均未由本设计证明。完成冻结后停止。
