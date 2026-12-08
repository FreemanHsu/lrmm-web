# T807 · 311 随机附魔独立审查

2026-12-09；输入为主库 HEAD `6126c289f1b7bfc18282e8f587092e8514c9a74a` 加本批公共未提交实现，不是隔离旧 HEAD。只读生产代码，仅写本记录及 `var/t807-review`，没有提交、实服、SQL、HTTP、Chrome、进程或配置/共享缓存操作。已读 CURRENT、CONTRACTS 顶部、T804研究及其原证JSON。

## 结论与发现

发现 **1 项中等影响的 UI 冲突/恢复历史缺陷，root 已修复，独立复核通过**。所审有限范围未留下新增阻断问题；不等于实服、全部随机分支或保存验收完成。

触发：311/201 意图尚 pending，先收到 `C4 02 00`，随后收到矛盾 `C4 03 00`。纯模块正确返回 conflict，保留前一分支的 `expected_after.target=原装备`，并记录最新矛盾 result3。旧 UI `receipt()` 仅允许最新 result3 的 null 或成功后像，因此丢弃合法冲突；`applyOperation()` false、界面仍 pending。同一解析器校验 inventory_previous，恢复历史也被丢弃。该异常不伪造网关资产，但隐藏明确冲突及恢复记录。result2→1/0、result3→2/1/0 同属此根因。

初版 UI SHA256 `8040d0e3fac4309e2a70ebbab6965462b4b82590859b3ecc107f1a7bcb7c2ce2`；原样复现收据 `var/t807-review/contradictory.json` 来自真实 EquipmentEnchant 输出。root 将 conflict 的 expected_after 限为当前 profile 的严格合法候选：成功后像，随机普通前像，以及仅311/201允许的空目标。confirmed/rejected 规则仍严格。修复后原样收据可接收；五种非法后像/错误源/伪confirmed均拒绝。root新增六种矛盾序列及恢复历史检查，本次已独立运行。

## 所审范围与证据

- `enchant_profiles.py`：独立875固定与311随机能力、严格完整八字段普通源，两槽不同；没有客户端或网关自行抽随机。
- `equipment_enchant.py`：C4严格长度/kind/result，成功、随机保留及删除候选，实际材料85+实际目标85+C4三证，保留分支不能用冻结快照替代目标85；201首次清槽可在C4前到达，第二次清槽不重复结算；5910删除及875随机结果为冲突。普通拒绝与已变资产冲突分开，终态不可补成新结果。
- T804原证中的配置依据为 **s_item.rank**：201 rank3/broken60；5910 rank0不存在。未将kind2套入rank2，也未深挖319。已检查归档分支字节/顺序及rank字段记录；没有重新逆向全部二进制或核线上配置。
- `equipment_enchant_session.py` 与 Standalone C4/85投影：共用经济锁/ID历史，写前源与owner/epoch/entry/world/client/zone重核，RX floor和实际投影后观察；未知/矛盾/不全通过既有恢复，68不能给旧请求补ACK；当前终态/旧owner迟到结果不重写。
- `equipment-enchant-ui.js`：随机风险预览、311/875能力与来源验证、三种结果文案、SSE终态和HTTP迟到隔离、随机冲突和恢复历史。未改生产或公共测试。

## 离线检查

1. `PYTHONPATH=tests/unit:gateway python3 -B -m unittest test_equipment_enchant test_equipment_enchant_session test_random_enchant`：**49 tests通过，3.543s**。含875既有回归及311五种目标/结果组合×三计数×六收据顺序，原删除重复清槽、拒绝、冲突、缺目标85、两种随机失败的真实dispatcher合成包与同ID不重发。该次Node检查24组通过，随后root新增第25组。
2. `python3 -B var/t807-review/random_session_checks.py`：把既有共享会话检查的材料明确切为311，**8 tests通过，0.230s**，覆盖写前重核、写前原包不补证、RX floor、拒绝/资产冲突、终态后迟到包、8种owner替换、68不足为ACK、断线历史/新入图不补旧结果。日志同目录。
3. `node var/t807-review/recheck.js`：原样Python冲突收据接收＋5个非法/伪确认变体拒绝。
4. `node tests/js/test_equipment_enchant_ui.js`：修复后**25组通过**，含六种矛盾result转换与恢复历史。日志 `var/t807-review/ui-tests.log`。

这些是离线合成证据。未执行真实311取得、随机成功/保留/删除、拒绝、断线或存档；未检查Windows表现、部署概率或NPC77实际营业。parent告知其配置核对完成，本任务不把该告知当独立实测。不存在请求可归因的事务ID，审查不声称能识别所有跨请求任意伪造/重排序包。

## 最终文件指纹与交付

|文件|SHA256|
|---|---|
|`gateway/enchant_profiles.py`|`3133ffb10f84011c952a8600da7eb9d8b4dbacbce612beee4256257de0ae8829`|
|`gateway/equipment_enchant.py`|`77693f09a39b92aabe37185238f995801c0168580f67ba23c8148abad7310a8b`|
|`gateway/equipment_enchant_session.py`|`19c32090fce9ac444081fa006227007deb51aeb25cf8abddb3c1236bd9f23f08`|
|`gateway/standalone.py`|`7f456c32a65cc8a9f7204b8e2a535dec7845135610a184f3ab14cb1cd5af8857`|
|`web/equipment-enchant-ui.js`|`af58a403d1ef5f5acfb1dc750da9b44a3a40c6f742753c97403317b7fb3fd0ba`|
|`tests/unit/test_random_enchant.py`|`f10aa7f8ad83822ad568862a9178de5dfefb26c98ae2b8b5bd7c32dcc0ece897`|
|`docs/research/t804-random-enchant.md`|`741b6412fb65ac9a529fdb4d60d4792dda9fbc7584831e6c40cef68c6ddf75cb`|
|`var/t804-research/evidence.json`|`c4769793e9f59e43a3b93b244173662e6b52cb77d2c38b460a18ba34282daee2`|
|`tests/js/test_equipment_enchant_ui.js`|`749c8f0a7007dd871373073128dd1b4acac219997193ca3e30f8a5e26d865617`|

初始和最终指纹分别保存 `var/t807-review/initial-hashes.json` / `final-hashes.json`。必要复现材料均在本任务var目录，请root按里程碑归档；无任务分支/worktree需清理。交付后停止，最终集成与实服安排由root负责。
