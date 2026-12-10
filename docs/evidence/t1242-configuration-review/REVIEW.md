# T1242 · 1027/9003/hero0固定配置query独审

结论：所审T1241候选在固定读取范围、字段映射、唯一性、NULL与纯matcher边界内**没有发现具体阻塞**。未执行SQL、连接、schema探测、凭据或进程操作；本结论不声称当前配置已核同或旧数据库实际parse成功。

所审matcher SHA `a3da257a43fe3af9179d875e765b3abcae22b232ef07f78b9c2a4e6671a1b00f`，SQL正文SHA `888d173c7d1f79173f16e0ffae8f99d8494d500c81c2822a426cc1097f2a0d5e`，3894 UTF-8字节；query.sql末LF不属正文。三者QUERY/ALLOWED_QUERIES/query.sql逐字节核同，少于既有transport12000字节限，单条SELECT、无动态参数。

## 精确字段与读取范围

独立按括号层级拆每个数据SELECT，三行均52列：marker + v01..v51，别名全部唯一且顺序一致。1027分支为原49数值+唯一item_count+effect1027_count；9003分支为原provider18字段+item_count+32补零；hero0为type/equip_able+hero_count+48补零。没有将补零当成真实配置字段。

逐字段分别重建自T1240 configuration-fields与原evidence.item9003，以及1027完整原字段；匹配期望与T1241字面量全同。9003的equip_type14/slot2/block2与9004不同，未复制成23/6；hero mask201318434，1027 restrict326/price30000000/type4/maxCnt999/equip7。18列顺序与tools/check_equipment_configuration.py既有ITEM_FIELDS相同；原1027其余字段仍完整核，不仅查restrict。

只读S_Data.s_item的1027/9003、s_ItemEffectiveData的1027、s_hero的type0。这里s_hero是静态角色类型配置，不是gamedata.u_hero账号角色表。没有账户、存档、其它hero type、姓名、银行、schema或9004/1018读取；COUNT也保留固定身份条件。无DB写入语句。

## 重复、遗漏、NULL与溢出

三个原数据分支各LIMIT2；各自唯一count也为同身份的独立派生LIMIT2 COUNT，0/1/至少2的资格判定足够，不宣称大于2时的精确总量。无item则该marker缺失；重复均有count2，不会因为相同值或旧console非数值过滤丢弃一条而被当唯一。effect1027计数是同item完整COUNT，任意额外effect拒绝；没有用LIMIT1隐藏第二效果。

UNION ALL保留重复，不用UNION去重。外层ORDER BY marker LIMIT4，matcher必须恰3个不同marker；正常只有3行，第四行拒绝。如果截断更后分支，必有重复marker/count2或缺marker，不能凑成三条合格记录。即使某个NULL或非数值行被旧transport过滤，剩余同分支合法行仍携count2；整分支全丢则缺marker拒。

每个真实字段显式COALESCE(-1)，补零字段为常量0。matcher外层和行均真list、恰3×52，所有值type is int且u32；bool/float/字符串/None/负数/越界拒。三个marker各一次，完整字段、count及padding逐值等于原期望，输入不改写。NULL绝不能被coalesce成合法0；若服务器UNION数值提升使负哨兵表现为无符号大数，u32/精确期望也会拒绝。

## 旧MySQL静态语法

使用SELECT派生表、UNION ALL、普通标量COUNT子查询、ORDER BY及LIMIT，和既有T387配置工具的独立派生LIMIT计数属于同一旧语法族。各derived table均有别名，全部列名唯一；各分支ORDER/LIMIT包在自身derived table内，外层再ORDER/LIMIT；scalar子查询中的derived子查询不引用外层别名，不依赖新版LATERAL支持。没有CTE、window、JSON函数或LIMIT配IN/ALL/ANY/SOME的旧版本限制形式，保留字range已反引号保护。

因此静态未发现旧MySQL语法阻塞；本审不运行数据库引擎，实际服务器是否接受仍以root受控唯一固定SELECT返回为准。不能为语法失败自动改SQL重试或扩大schema读取。

## 有限核验与边界

`probe.py`只AST载入无I/O纯matcher；独立拆3分支列数/别名/字段、原源重建，并执行23项窄断言：正常/乱序、缺/重复/第四行/错宽、三族NULL、隐藏重复计数、额外effect、provider/mask、两类padding、bool/float/string/None/u32溢出、输入不变。probe-02.log全过。probe-01.log为本独审脚本条件表达式漏空格的SyntaxError，修正自有脚本后通过，原日志保留；不是T1241或产品失败。没有重跑作者大矩阵或把合成行当实际配置。

所审源副本matcher-reviewed.py、独立字段索引及checks见probe.json，来源/产物SHA见sha256.json。纯matcher通过仅证明返回值与原期望匹配；最终执行仍由root既有一次console封装处理sourcepins、独占读权、fresh offline/完整close、凭据读取时点、正常console退出和执行前后证据稳定。没有新传输或生产实现。完成停止。
