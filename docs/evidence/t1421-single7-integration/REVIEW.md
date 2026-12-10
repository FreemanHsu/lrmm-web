# T1421 · 单7首次学习候选交付

仅离线候选，公共 driver/unit 未写、未提交、无登录/HTTP/SQL/浏览器/游戏/服务动作。原基线 d7afe983dae4c9f1fbd204ce8a56c7fce32791aa。应用 T1420 helper 与新增 fixture 后，再应用 `T1421-single7.patch`（仅两个既有文件）。

## 有限变化

`run_target_learning(x, raw, (7,))` 复用单3完整 raw/六宠/主人资产/收据/硬刷新/恢复分支；只新增 NPC267 的当前动态实例菜单路径 1→53→72→88→121，再由既有确认按钮唯一选择201。当前057、7未学习、4000GP/0SP；new7必须level0/allocated_sp0。所有7组合、bool/float/list仍拒；旧2函数与其余非main/run_target函数源码逐字保持。旧3调用helper仍不传额外参数；4/8原分支不变。CLI仅添加显式 `--learn-targets 7`，没有新入口栈。

资产构造/proof 对7显式 `skill=7`，observe不改。完整46/BE/49/A7与真实intent公共结果一致后才记录确认，随后正常对话关闭、硬刷新零POST和唯一完成态resync。未知/部分/已学7/取消或刷新产生POST均失败停止，不重发；异常时仍由原root外壳负责正常清理，不把本候选fake close当现场证明。返城不包含于此，111前像不能直接进入本流程。

报告保持 `counter_learning_fresh_proof`、`counter_learning_receipt`、`counter_learning_reload_zero_POST` 与既有学习通用键。实际receipt.skill区分7；快照动态 `before_learning_7` / `learning_result_7`，其余原 `fresh_entry` / `counter_learning_reloaded` / `before_recovery` / `recovered` 保持，方便root沿原回调核身份与收据。首次业务结果快照仍在proof之前保留。新7的源闭包额外纳入 `tests/unit/test_counter_learning_seven.py`；helper原EXTRA已含T700原配置、T703当前配置证据和完整旧原包来源。

## 验证与原失败

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1421/run_checks.py`：最终18项通过（旧16+新2，其中失败分支子例6个）；真实SkillLearningIntent、T1420完整asset/raw proof及恢复reducer未mock，UI/OwnedSession/浏览器与发送行为全部纯内存替身。单7前像采用T1420 fixture真实849已学3/4/8的完整归档，新增菜单/四包和恢复均明确synthetic，不能当当前角色或实际学习证明。

正常链验证单学习、单恢复、取消/硬刷新零POST及7lv0；反例验证已学7、缺49、缺A7、unconfirmed、取消多POST、刷新多POST停止且不resync。原16覆盖旧2/3/4/8和预算/未知/完整资产行为。`scope-checks.json`记录原函数逐字比较及公共两文件仍与首读相同。

保留 `legacy-01.log`：首轮16项中的源闭包测试因候选overlay把 `__file__` 设为var路径失败；这是离线加载器错误。修为真实逻辑路径、候选字节加载后 `combined-01.log` 18项过；补新fixture源闭包后 `combined-02.log` 18项过。没有修改产品以绕过此失败。

## 依赖和应用边界

依赖T1420冻结 helper SHA `027092d0c4229599c5d59af9099c7e9402b130ea8ebb1f3e3170b335b122d4a2`；新增可提交 fixture SHA `210e5af7767db10396bbed184a0de62856187bce21c75401541225a528c401c1`。副本在dependency目录并逐SHA载入。公共patch新unit导入正式 `test_counter_learning_seven`，不导入var。

root仍须独立处理返城、fresh实际057/角色/完整资产、唯一操作权/源码/正常关闭、实际全包审计及保存；本次无真实7学习、无保存、无Windows或活动宠债务结论。未跑默认全套，也未扩新计时规则。
