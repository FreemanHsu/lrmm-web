# T383 普通出售后的固定只读保存核对

状态：离线实现完成，待 root 集成/执行；**尚未执行 SQL，不宣称存档已通过或出售后重登已通过**。

## 范围与实现

- 专用 uid1/角色 slot1/type0/name1707120701/serial7716319698333339649，实际 T379 一次 NPC90、背包槽3、5904×1、收入275GP。
- 仅新增 `tools/check_shop_sale_save.py`、`tools/shop_sale_save_model.py`、两个 `tests/unit/test_shop_sale_save*.py` 和本文件；无生产代码/既有文件改动、无提交、无实服/SQL/凭据/进程控制/缓存访问。
- 直接复用 T370/T310/T256 既有固定 QUERY_PLAN、console transport、内存凭据读取与 finally 清理、strict offline、输出安全、source/git/loaded/static 核验和30分钟新鲜度。九 SELECT 原文不变、顺序不变、派发前消耗预算、零重试、正常全程20次offline采样。`inspect_save` 显式保留 T370 有界循环，仅替换纯比较调用；没有 FunctionType/globals 重绑定或新执行框架。
- T370 报告 SHA `945c67633c55c0c2dfed9f8001a8d76904064d981a1a17f73e87e1fa8479508e` 仅用作固定历史。重构其数值行只为重验历史归一化，绝不作为本次 SQL 返回。
- 预期历史所选字段只允许 u_item 的 `(socket_type=0,socket_num=3)` 整行消失和 u_hero.gold `0→275`。其余11物品原槽/所选字段、六宠全部所选字段、任务/技能保持；新增、缺失、移槽、数量、duration、race_val 等选中列均比较。
- T370→T379 entry 复用 T379 `compare_history` 的解析功能字段检查；T379 before→after 用完整同entry资产及720宠物字节比较。没有把 wire96 原字节一致性说成跨entry规则，也没有推断任何未选数据库列。

## 实际操作和执行门禁

root 必须提供实际新 T379 `--sale-report`、`--sale-sha256` 和 `--sale-operation-sha256`（`confirmation.receipt` 的 T379 canonical digest），外加当前审过的 `--source-commit`/`--source-digest`、独立已加载 `--loaded-gateway-commit`、`--expected-offline-epoch`/`--expected-close-epoch`、既有安全 `--setup-doc`、新 `--output`，并显式 `--exclusive-root-lease --loaded-source-attested --read-only`。

报告必须是实际 T379 `observed`、唯一confirmed回执和9E/85/BE增量、完整before/after/last public、正常五POST及成功响应、cancel零提交、刷新零动作、原奖励不变、同entry正常全连接close/offline。报告与操作SHA、源文件、loaded/static、历史先后和每次采样新鲜度绑定；只凭计划/售前预期不能通过。报告生产commit可早于T383集成commit，loaded commit可不同于工具commit，但对应生产字节必须一致，T379工具/专属测试/任务文档不得自实际操作后漂移。

SQL可紧接实际出售正常退出，无需先造一个浏览器重登。成功输出只表示 `selected_fields_match=true` / `persistence=partial_field_observation`；`browser_reentry_verified=false` 始终单列。独立SELECT不证明原子快照、保存队列屏障、未选字段或崩溃耐久。

## 离线验证

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p 'test_shop_sale_save*.py'`：10项通过。包括全部选中数值单元变异、仅两处合法SQL差异、实际回执/退出绑定的合成正反例、九步每步console失败不重试、20个离线采样逐个失败关闭、凭据清空/输出脱敏、schema门禁、必需CLI参数及输出不覆盖。测试全部mock网络/进程，合成数据不写证据目录。

另外只读归档实际 T379 报告 `docs/evidence/t379-shop-sale-live-01/report.json`，SHA `c5c24499ffd9c9d744815b473dfc8b6f2a2aad1c03f60b04ce3a22a7d7f9d8b9`，operation digest `b5045301c5f7021a30223caf0e65cd050c08e909825d75e2c0d1f9673f9a2aae`，经 `validate_sale_report` + `model.history` 通过；使用网络/进程阻断mock，无SQL。实际报告epoch45/正常offline46由root归档；执行前仍必须重新核对，不能复用本段描述代替当前offline采样。

本任务无专属worktree/分支；里程碑后由root统一验收集成与证据归档。本任务停止写入后不自行删除或推送。
