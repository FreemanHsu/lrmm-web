# T1193 · 普通 877 强化组件

共同基线 `293f5d4f`，按 T1193/T1186/T1192 合同实施，仅改既有 `EquipmentEnchantUI` 与对应 Node 测试。追加精确 `refined-evasion-stone-877-v1`：材料 877，普通目标 201/5910，数量 1，固定 option 4 / level 1。可信能力列表只接受 875/311/319/876/877 的完整有序前缀，长度 2/3/4/5；保留 legacy 顶层 875。

生产改动仅 profile、材料/目标来源白名单和能力列表长度。收据继续由严格已知 profile 推导，完整材料/目标八字段、上下文与共享锁、三证终态、旧流/迟 HTTP/未决恢复守卫均沿用原实现。已有附加属性的 201 不成为目标；878 不开放。预览通过现有 catalog 显示材料名和固定 4/1，不声称实际回避收益，也不增加 API、页面或发送 owner。

## 有限检查

- `node tests/js/test_equipment_enchant_ui.js`：原 39 组通过；追加 6 组后共 45 组通过，旧 875/311/319/876 检查完整保留。
- 新检查包含五项能力的精确形状/顺序与旧前缀、877 count 1/999 × 两合法目标、正常 DOM 预览/取消零 POST、完整来源字段与最终能力/来源/实体/epoch/stream/共享锁拒绝、三证才确认和无乐观资产修改、固定来源 result 2/3/4 不能成功、迟 HTTP/旧事件不能覆盖终态、未知或 conflict 保持锁且无重放。
- `git diff --check` 通过。

日志保留于 `var/t1193/js-before.log`、`js-new-before-implementation.log`、`js-after-01.log`。新增测试在原组件上因第五能力不支持而失败（`getProfile(877)` 为 null），原失败未覆盖。源及日志 SHA256 见 `var/t1193/SHA256.json`。

## 证据与边界

已读 T1182 原证和修正：`docs/evidence/t1182-evasion-source/source-evidence.json` SHA256 `5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1`；T1191 实际配置报告 `docs/evidence/t1191-current877-01/t1191-current877-01.json` SHA256 `6b056c7c0c52eab1b3eab8a9c87a048d67fb19d2aa9fdea4c40a4abd02f23989`。T1191 配置核验由 root 执行，本任务只读既有报告。

本轮 Node 测试使用明确的合成状态/收据，未读取尚未冻结的 T1192 实现作为最终证据；真实模型 public 交叉核验及正常 Chrome 由 root 在集成后完成。未执行浏览器、HTTP、SQL、游戏操作或缓存构建，不表示完成真实 877 施用或效果验收。
