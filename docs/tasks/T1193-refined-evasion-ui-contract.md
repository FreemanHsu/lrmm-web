# T1193 · 877正常强化组件有限实施

必读T1186共同合同、T1192后端合同、CURRENT/FEATURES E12、T1182原证与T1191当前配置。只拥有web/equipment-enchant-ui.js、tests/js/test_equipment_enchant_ui.js、docs/tasks/T1193-refined-evasion-ui.md；var/t1193独占。后端/公共页面接线/浏览器集成由root负责，禁止共享缓存和实际服务。

按T1186精确追加可信EVASION_PROFILE到旧四项末尾，材料877普通完整八字段、count1..999；目标普通201或5910，option4/level1。可信能力列表允许长度5的精确前缀，保留2/3/4及legacy875；重复/乱序/未知878、伪profile、错option/错误random均拒。正常既有背包材料/装备选择、预览、取消和一次确认复用；没有新入口/API/主观成功。保留完整两个源、连接/SSE流/实体代次和共享锁。

只实际三证receipt确认材料−1和目标4/1，C4前/部分结果不乐观改背包；旧请求/迟到pending不可降级终态。取消/变更源清预览且零POST，未决刷新/恢复不重发。UI面向玩家，不放实现细节或测试专用控件；877名称走现game catalog。旧四profile实际DOM/receipt测试完整保留，新增固定877 count1与多件、两个合法target、旧附加201不能当目标、非法/乱序/终态/新5cap及旧cap兼容。有限JS测试，不重建资产/启动实服/访问SQL或凭据。提交clean后停止，root接正常Chrome并目视验收。
