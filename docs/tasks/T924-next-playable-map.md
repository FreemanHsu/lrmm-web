# T924 · 下一普通可玩地图接线候选

有限静态任务，基线为包含本文的root提交，派发提供精确SHA。必读CURRENT/CONTRACTS、tools/world_data.py及现map注册、T791/T792/T799/T880相关地图任务、已有research_return_shop_route/research_map130_routes和当前出口证据。10图已注册057/111/112/130/003/017/059/023/113/114；既有移动/切图不重做。116 NPC300/quest54特殊返回仍有依赖，不能擅自开放。

目标：在已有普通出口/当前可操作NPC菜单证据里选一个可实施新地图入口，尽快接既有地图、真实移动及恢复。优先普通相邻出口；若现10图普通组件已穷尽，给出一次明确证据，转已有通用NPC合法入口候选，禁止为了获得候选假设任务条件。只盘当前前沿，不全图普查。确认目的XMP、tile/object/region可用，最小registry/UI/build改动、入口前提与往返/异常验证路径；缺部署字段则提供root精确只读查询键。

只允许自身research/t924-next-playable-map.md、evidence/t924-map-frontier/和本task。无网络/SQL/游戏/浏览器/网关操作权，不写生产公共文件、配置、原源或共享cache；如需解析只在自身var独占输出，不把缺生成缓存当回归。证据足够实施即交付，不延长研究。提交证据、有限验证和未实服边界并停止，root接实现验收。

## 有限交付 · 2026-12-09

已完成静态候选选择，**006「马吉利塔西海岸」**：003/102→006/103（原gate offset36），006/103→003/102（offset72）。十图仍有6条普通前沿出边，目标006/014/160/161，故不转NPC300/116；只检查006，不全图普查。

006原XMP399883B、256²、tile8/second4、2114对象/11普通单层资源/83初始纹理、12有序region/background0/无suffix；所有初始引用与tile索引有效，25源hash齐全。second字段复用T601通用loader已证路径，仅ob024此前十图未使用；无新解析格式依赖。尚未像素导出、部署查询或实服，不能称已验收可玩。

交付 `docs/research/t924-next-playable-map.md` 与 `docs/evidence/t924-map-frontier/{check.py,source.json,check_zone_fields.py,zone-fields.json,manifest.json}`，含可直接采用的registry/region spec、往返gate与范围、精确root查询键、最小接线文件和一次移动/返回/恢复流程；原工具误名world_data已注明实际build_world。root追加所需的s_zone字段已补三个固定原payload，提供四gate/三个zone精确查询与预期值，不扩机制研究。两个有限脚本exit0，后续重放逐字节一致、AST与git diff检查通过；不因本任务无缓存去跑无关旧资产测试。

没有网络/SQL/游戏/浏览器/网关/配置/生产公共文件或共享缓存操作。只写授权docs与自身Git提交；无独有var。提交后停止研究，由root集成验收并在里程碑按既有安全规则归档清理此树/分支；未验事项维持独立欠项。

复现勘误：s_zone固定FRM列名的分隔符实际为0xff，首版脚本误写0x00导致断言拒绝，首次zone-fields输出为空且manifest尚未刷新；原字段值不变。后续修正固定分隔符并重放两脚本、生成完整zone-fields及新manifest，检查全部通过。首版a7f5e4b5不是完整可用交付；须连同后续修复提交集成，不仅取首版。
