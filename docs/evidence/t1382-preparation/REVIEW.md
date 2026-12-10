# T1382 · 普通807所选保存准备（尚未绑定）

已准备固定自有 slot2 的 **单 SELECT、恰1行×22列、LIMIT2** 模板及纯 matcher。807尚未执行，没有真实保存期望或查询结果；`expected.json`、模块 `EXPECTED=None` 都明确未绑定。只写独占 `var/t1382`，未修改公共源、文档、HEAD，不运行 checker/attest/loader/console，不访问凭据、记住登录文件、研究目录、网络或游戏。只读基线为 `f51bb4e10a67f5e15e962b5ef4914be6e7c61f5e`；不影响并行T1380回归。

## 原schema与可复用范围

- `tools/check_dye_result_save.py:OWNER/QUERY/expected_rows` 与 `docs/evidence/t784-dye-save-01.json`：历史原806实际保存已经核 `u_hero.avatar_head` 对应公开 player.color、gold，和源槽/全角色物品行数。旧工具固定slot0/arlen1707/806/源17/色8569，**不可直接运行或换report冒用**。历史complete字段为真不证明当前807保存。
- `tools/check_enchant_result_save.py:9–70` 与 `docs/evidence/t800-enchant-save-01.json`：已有真实slot2固定SELECT和normal console close，精确 `id_idx=1/hero_order=2/hero_type=0/BINARY name='1707120702'`；`socket_type=0`为袋，`socket_num`对应slot，`item_idx/count/opt/opt_level/duration/synergy/synergy_level`对应公开记录剩余七字段。T800旧SELECT含仓库/serial，本方案不继承这些无关字段。
- `tools/starter_reward_save_model.py:ITEM_COLUMNS`、`check_equipment_save.py:COLUMNS/DATA_QUERIES/schema`补充已有字段映射。仅阅源码，未import会连同研究校验或私有loader的旧模块；没有探schema或执行SQL。
- `tools/owned_console_query.py:run_fixed_query(credentials, query, *, allowed_queries)`是现有运输接口。本方案没有新运输/CLI/任意SQL或任意物品ID入口。后续仍由root的独占外壳核准明确单条字符串，使用singleton allowlist且零重试。

历史849还显示8326在袋0/count1，option/option_level/synergy/synergy_level全0，duration10800；这是前像背景，不能把它或历史首空13、旧色8569、旧GP7982824写成未来807执行后像。T1371仍要求8326完整不变，由未来实际fresh→结果→恢复根审确认。

## 22列及唯一性

`schema.json`给每列ordinal；模板正文1379 UTF8字节，只有两处相同 `{ACTUAL_SOURCE_SLOT}`。该占位符使当前文件不是可执行SQL。后续root从已根审唯一807消费收据取真实真int0..79源槽，审阅后将两处都替换为同一十进制固定字面量并冻结新的SQL及SHA；**模块不提供运行时 query builder**，不允许随意输入账号/ID/SQL。

|列|内容|
|---|---|
|1–6|主人id/order/type、avatar_head/color、gold、整个id1/order2的hero行数|
|7–15|8326 socket_type + 完整八字段(slot/item/count/option/option_level/duration/synergy/synergy_level)|
|16–18|该8326地址所有物品的行数、该角色所有socket中8326行数/数量总和|
|19–20|该角色所有socket中807行数/数量总和，成功消费后必须同时0|
|21–22|实际已消费源槽字面量、该袋槽任何物品的行数，必须0|

唯一主体WHERE是id1/order2/type0/精确BINARY名字，不读账户表、不查其它角色或全库。LEFT JOIN只取该角色8326完整行；全部计数也局限id1/order2。全hero行数不附名字/type过滤，可拒相同owner下的第二条伪异名/异type记录。8326全角色COUNT=1、实际袋地址COUNT=1、socket_type=0和完整记录一起防重复、跨socket隐藏或槽冲突。若8326不存在，LEFT JOIN的-1哨兵与COUNT0拒；若重复产生2+行，LIMIT2返回最多2行而matcher必须恰1，且独立COUNT拒。NULL字段均COALESCE(-1)不能被当零接受。

807使用COUNT与SUM共同拒残留：即使有零count行，COUNT非0仍拒。它证明该角色所有存储位置均无807；单独消费槽COUNT还可发现已被其它物品占据，避免仅按item_idx过滤隐藏槽异常。该检查不列其它物品详情。它不证明整个背包/宠物/技能表保存，完整游戏资产仍由独立原包审计承担。

本方案**不选择serial**：本次只需颜色/GP、807消耗、8326八字段；不能称完整数据库记录或串号保存，也不拿wire不存在的serial作互证。若root后来有真实具体serial需求，应另审明确列，不默加。

## 纯匹配草稿及未来绑定

`selected_save_draft.py`只有常量和纯函数，无imports/IO/main/运输：

- `expected_rows(expected)`：输入精确三键 `{final_gold, source_slot, protected8326}`。`protected8326`必须完整八字段，真整数、合理u8/u16/u32和slot边界，且不能与已消费源槽相同。返回独立的22列期望；固定身份1/2/0、结果色23017、8326在袋/唯一、807余量0、源槽空。
- `matching_rows(rows, expected)`：恰1×22的list，全部真int，与期望逐字段相等。bool/float/字符串/NULL、缺/多列、缺/重复行均拒。

这两个函数只核选定数据形状/结果，**不自行认证expected来自actual**。没有实际结果时，调用者不能用合成数据替代绑定或称保存已核。future root必须先完成以下证据绑定才可获得查询权限：唯一实际9C/85→BE购买与完整807，唯一原FC23017/85清槽、真实收据/current epoch及请求/发送计数；取消刷新零重发；一次完整恢复（色23017、源不存在、8326与fresh完整一致）；root全资产和独立审计接受；正常退出完整last_close及lease released；执行源tar/member/Git、report/raw/audit/release/恢复源SHA固定。actual若failed或缺恢复不能凭本模板自行执行，需root明确审计接续策略。

绑定时 `final_gold` 只能取该次已核恢复完整后像，并与实际quote/BE相符；源槽只能取唯一已消费807收据；8326完整行必须来自相同已核后像并保持原fresh。expected/query/pins须新存一份，当前unbound原件保留。既有T1372固定配置SELECT只证明配置准入，绝不是保存证据。

root未来执行顺序沿已有外壳：离线完整证据/期待/SQL核定→fresh现场offline/源/pins/租约→只在唯一固定SELECT前加载私有凭据→现run_fixed_query单条allowlist→真整数22列匹配→正常console退出与现场/source/pins前后保持→记录所选保存结果/释放。单条SELECT/COUNT/SUM不是保存队列ACK或跨表事务快照屏障；不外推长期/崩溃耐久、Windows一致、活动宠生命修复或全库保存。

## 有限检查

`build-01.log`和02仅本地构建（02只补真实历史schema来源清单，query/matcher不变）。`test-01.log`四组synthetic纯检查首轮通过：固定模板边界/未绑定、22列逐项错值拒、重复缺失NULL与数值别名拒、实际槽/8326完整边界拒。测试数据GP123456和源13明确合成，无actual含义。无测试失败可伪造为业务失败，亦无SQL执行或语法服务器验证；MySQL语法仅复用旧SELECT/LEFT JOIN/标量COUNT/SUM/COALESCE/LIMIT，不使用新CTE/JSON/窗口功能。

源字段、文件SHA在 `source-sha256.json`；全部交付指纹在 `SHA256.json`。完成停止，等待未来实际结果由root另行绑定。
