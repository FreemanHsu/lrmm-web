# T1096 · 既有56项延迟药的F直用入口

共同基线为本task提交。完整依据与有限边界见evidence/t1095-next-mechanism/recommendation.md与audit.json，必读T708、T846/T849、现quickbar-integration、GameplayUI/PetStatItemUI及有效CONTRACTS。当前other18真实验收由root独占推进；本任务离线独立树，禁止HTTP/SQL/账号/实服/进程/重启/共享缓存/主库写。

新增玩家操作：现有56项非零间隔普通HP/MP药由F按下沿对唯一当前选择成员直接使用；原目标列56/56为1已核。不称新增药效或56项新实服。只改web/quickbar-integration.js与tests/js/test_quickbar_member_item.js、本task；独占var/t1096。公共gameplay/pet-stat/index及dispatch/browser/root驱动不动，有必要问题提根审。

复用当前directState/directCurrent/directItem、可信精确56项profile、原主人/宠sender与共享delay状态；不新API/计时器/经济逻辑。维持原零间隔十项兼容。F而非pointer直接发；鼠标/拖放/技能仍旧选择；unique member、移动slot0→药3、slot1..3→宠0..2、严格首堆、八字段、owner/epoch/stream/entry/member revision/宠代际/stats/profile冻结，选源同步paint与最终callback再次核。delay未知或剩余正值不能发，不自动排队/到期派发；下一次用户F才是新意图。pending/unconfirmed不由冷却到期解除，迟HTTP不盖SSE，恢复不重发。

窄验证：可信与伪造/重复profile、主人与宠唯一目标、同ID跨槽及跨主人宠间隔、同步/最后callback时界变化、unknown锁、首堆变化、旧代际/epoch、pointer取消零POST、原十项兼容。已有药效原双证不用机械重测。只产有限commit/原失败与最终日志SHA；任务完成即停待root顺序验收。新树缺配置缓存不算回归，不自动构建公共缓存。

首次实际代表4376/MP20/231ms由root后续另fresh与预算，未决定当次源和角色；缺源时只能root明确纳入一次普通购买后使用。子任务不得自己买、用或读现场。真实宠F、其它55项、231ms精确时序/20项满表/Windows及全保存仍欠项。

## 有限离线交付

已在独占树完成：`QuickbarIntegration` 的F直用集合由原十项加上T846/T849固定56项；逐项精确校验stat/amount/client_delay_ms/maximum_stat及主人或宠profile ID，不接受任意非零delay药。固定表由T846原归档导出，测试直接读SHA固定的原归档核56项主人/宠路由，包含4373名字与HP实际类型不一致的反例。

复用原directState/directCurrent/directItem、sender与共享间隔读取。冻结时、每次选源/paint与最终callback复核时，主人用既有GameplayUI.consumableDelayRemaining，宠用PetStatItemUI.delayRemaining；只接受严格0，未知/缺方法/抛错/正值均不发送。没有新增timer、到期队列、请求/收据/存储格式或业务锁。零间隔十项保持；pointer/技能仍预览，失败时提示确认当前成员/药品/间隔。保持完整源首堆、owner/entry/stream/member revision、宠身份属性与profile冻结。

窄适配测试共296项通过（两项内部另逐一覆盖56行），全部sender仍stub，不能当正常浏览器/实服证据。覆盖精确profile及重复/伪造、三宠槽映射、未知/共享同ID跨槽和主人↔宠、不同ID独立、最后callback前时界变化、到期零自动发送/需新按键、未知锁、首堆不跳过、旧流/旧Promise/先SSE后HTTP。旧quickbar integration、pet target quickbar、pet positive quickbar、真实类quickbar dispatch四组均通过；git diff --check通过。未跑默认全量、浏览器、HTTP、SQL、实服或缓存构建。

## 原失败与root公共待补

- `var/t1096/baseline.log`：原178项基线通过。
- `adapter-01.log`：新增夹具首次失败。宠目标的最终profile变化测试误改主人profile（修改彼此独立的能力不应阻止宠意图），修正为当前宠profile后`adapter-02.log`的296项通过；没有放宽产品规则。
- `public-pet-delay-probe.js` / `public-pet-delay-probe-01.log`：实际PetStatItemUI类的纯内存反例，初remaining=0，beforeDispatch回调将remaining置231并返回true，当前公共sender仍产生1次POST。confirm入口检查了间隔，但callback后仅重核current/gate/previewValid与身份，漏最后delay检查。当前适配callback自己会拒非零间隔；sender仍须自行保证回调后零发送拒绝。
- root已确认这是T1096公共集成必修：在callback后拒绝条件补当前/token精确profile的`delayRemaining(...)!==0`，增加实际类0POST反例。root正保护已加载实际源，不在本独占树改公共文件。**本提交不是整个T1096根集成通过；须等该修复和正常页面有限验收。**
- 首次普通sandbox对新树创建var拒绝，随后仅授权独占树写入经auto-review允许；无主库写入或权限扩展至外部操作。

四个回归日志及checks.json、源/测试/日志SHA见独占`var/t1096/manifest.json`。所有原失败均保留。完成有限提交后停止，等待root顺序审查；不合并、不推送、不删树/附件，不触other18实际运行。
