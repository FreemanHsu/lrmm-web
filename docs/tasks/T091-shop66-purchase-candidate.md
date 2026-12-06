# T091 · 商人66的普通低值单件候选研究
基线5eb8c1f。纯静态有限任务，只写docs/research/shop66-purchase-candidate.md、tools/research_shop66_candidate.py（若需）、本任务单。必读CURRENT/CONTRACTS、T066/basic-shop、T089证据、gateway/shop.py与gateway/consumables.py、原item SCT/静态s_item表研究工具。禁止任何网络/SQL/角色操作/购买/修改公共实现/提交/缓存写入/原目录写入；root将做T090只读实服。
目标：从当前NPC66已证21sale行中判断是否存在普通低值、无重要装备/宠物资产风险的“一次购买1件”候选，优先806/807/808。读取原物品名称、类型、价格、maxCnt、限制和描述；交叉静态服务端s_item/SCT（原表SHA要核），不要只按名字猜价值。无需任何使用/消耗行为。给出最小候选或说明不能确定，当前SQLprice需root另核。保留重复sale项但不预硬写目录槽、税率和价格；实际9C决定slot。
复核已知9D单件、85增量与BE绝对金币顺序在候选类型上是否同一普通分支，指出背包预状态/最大堆叠/购买前置/发送后不明如何确认的必需证据；不要实现完整购买状态机。未来数量变化必须按服务器，不要模拟成交，不能拿研究当实服成功。候选不要求必须3704；当前66确无3704，不能绕服务端硬发。交付来源/SHA/地址或列/可复验步骤/未知边界，任务完成仅待主验。


## 静态交付（2026-12-07，完成仅待主验）

- 报告 `docs/research/shop66-purchase-candidate.md`：最小候选806（807/808备选），原SCT与已核SHA s_item一致为头发染色药，price200/type2/maxCnt0，普通非装备非时效且要求/限制均0；不使用、不染色。当前T089每ID两条sale50%，静态基础价100不是当前价格承诺；实际slot/税率/价格仍以主核与9C为准。
- 明确非堆叠需要一个新空袋槽，不可套用3704的986→987；普通9D单件与85→BE仍同主路径。补非堆叠新serial/对象日志/网络record不含serial边界，前置快照、双证确认、发送后不明不重发；未写购买状态机。
- 工具 `tools/research_shop66_candidate.py`：默认archive-only，显式四路径才full-source；仅只读本地，设dont_write_bytecode，无网络/SQL/游戏/缓存/发送入口。固定三条MYD原始行、SCT原文与描述、21条原sale含重复、13个ELF字节锚，完整列名和SHA归档。
- 验证：archive-only PASS；原root-read.raw两成员表/SCT/ELF/assembly的full-source PASS；AST语法PASS（无pycache）；git diff --check PASS。本任务仅写所授权三文件，无提交、无公共文件修改；其他并行工作树变化未触碰。
- 当前806/807/808 SQLprice未核、实服采购未执行；T090由root独占，与本任务静态结果分离。

报告SHA256 `6c022f5f2efef40e83d897aabc5b0f501e1f6707510594ac8f3058d8473dae0e`；工具SHA256 `ae2a06ade37f17ee0567d12273e2e92b5aa96d3e24d806ed15f6488109313294`。

主已审报告并完整原文件复验PASS（2静态表/三SCT行/ELF与反汇编13锚）；T090已真实见806目录slot0/13、base100、tax100，尚未购买。当前SQL806属性下一固定只读核验，不用原表替代现服。
