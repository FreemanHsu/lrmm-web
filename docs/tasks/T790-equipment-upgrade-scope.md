# T790 · 下一新增覆盖：装备强化/制造最小机制调查

root基线30eef2f；T784染色实服已完成一次806同色消费并正常offline404，所有游戏/SQL/Chrome/网关已释放。下一批不继续重复染色样本，把807/808实际变色、拒绝/未决切点和Windows留验收欠项。E12仍未调查，先形成能直接实施的最小玩家流程。

任务：短期研究agent仅确认1707原客户端确实存在的装备强化/制造入口中一个最小机制，给出原UI、输入/条件、请求、结果、随机与消耗/保存字段，以及当前代码能复用的状态/UI边界。如果名称似是而非，必须以原分派/服务端函数确认，不把“强化云”3746当装备强化依据。

必读：FEATURES E12、CONTRACTS经济共用约定；tools/research_dye_item.py、research_hp_item.py/ordinary_consumables.py用于定位原二进制/静态表和hash；现有gateway/equipment_session.py、web/equipment-ui.js按需。只读原目录与var/research-sources/ZoneServer(.asm)，禁止改旧目录、配置、缓存及任何实服/SQL/进程；不得扩大到整个系统反汇编。

独占可改：docs/research/t790-equipment-upgrade-scope.md、tools/research_equipment_upgrade.py、此任务记录、var/t790-research。root拥有公共文档和代码。研究无需worktree：仅独占新文件，不提交；不得与别的agent覆盖。输出可重跑脚本（有原源hash、有限窗口/表行）、协议最小契约、已确认/未知与下一具体实现任务，明确正常/拒绝/取消/中断/随机样本待实服。可执行研究足够即交付，不能因穷举配方推迟落地。无游戏操作权。

交付：静态研究完成，待root验收。选定875「精炼的命中石」→背包5910「奇卡项链」单件增加附加属性；C3 00 target material、原restrict bit6必成、option/level=1/1、材料85→C4 01 00 target→目标85已定位。5910复用既有普通装备profile，不新增201穿戴范围。详见docs/research/t790-equipment-upgrade-scope.md；可重跑tools/research_equipment_upgrade.py，var/t790-research/evidence.json仅静态证据。875部署配置/合法取得/当前持有、正常与异常实服及保存待root有限核查；311/319随机与制造不阻塞首批。未提交，未改共享文件，无实服/SQL/进程/配置/缓存/Chrome操作。

root追加201与5910对照已完成：研究末节完整50字段表、脚本新增201@26262原行，var/t790-research/target-comparison.json可直接核对。201满足同一背包强化机制；root可依据原正常商店取得路径选201为实际目标并单独扩普通穿戴profile，本研究没有实现该扩展。最终输出17窗口/6行，真实目录与资产仍未操作。
