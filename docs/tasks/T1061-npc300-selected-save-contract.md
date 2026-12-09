# T1061 · NPC300所选任务存档观察

共同基线：本合同提交（父9ebc337c）。独立子任务只新增tools/npc300_guidance_save_model.py、tools/check_npc300_guidance_save.py、tests/unit/test_npc300_guidance_save.py、docs/tasks/T1061-npc300-selected-save.md和独占var。根独占实服/SQL；子agent只读已有脱敏原证及代码，不能读取凭据、HTTP、SSH或运行实际工具，不能改数据库/规则/概率/客户端。读T1053/54/56、T817原模型及T1046/t610已验runner、schema/固定身份材料。

复用check_tree_handoff_save/check_quest2_acceptance_save现有受控console执行器、身份前后核对、固定SELECT、零重试、原输出脱敏、源指纹与root离线停机操作权证明，不重新造远程终端/认证工具。固定owner1/slot2/type0/name1707120702/serial7716523971272904706，必须实际身份前后核同。仅u_QuestLog任务165/167全行必要字段（task_index/state/start/end/end_count，按原schema），缺行/NULL/任意合法u8状态分别保留；不查无关隐藏switch、不读取或报告凭据。

before/after模式都只做所选观察。before不能要求165/167缺失或某状态；after绑定唯一原NPC300流程报告、两种动作各最多一次、实际branch/完整42+A7收据、epoch与观察时间范围及before SHA。核合法可见状态变化，同时明确不能凭独立SELECT证明Lua即时状态、原函数返回、存档屏障/崩溃耐久或完整角色保存。不得按预想branch宣称end_count或timestamp变化；可报告原观察与兼容性，原时间不得当服务器ACK。

离线help/digest/preflight可运行；实际run需要root冻结输入/短时lease/停机fresh无连接、源提交/指纹及全部前后输入。沿用已有默认拒绝重复参数、路径/符号链接/文件大小/输出上限、完整正常console退出要求。不得因校验失败自动修输入或重发SQL。有限unit用合成原schema/受控原结果fixture，覆盖缺行/NULL/未知u8/状态1/2/200限制不误当原规则、不同身份/旧报告/过期lease/原console失败与输出秘密过滤。产物树保留，交付仅待root验收。
