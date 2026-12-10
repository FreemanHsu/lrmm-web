# T1164 · 876正常页面追加场景有限只读审查

结论：未发现本次追加场景的阻断问题；可以作为T1158的有限正常页面离线证据，不能提升为真实消费或协议解析验收。本审查未重跑99项Chrome，不启动浏览器、私有server、HTTP、SQL或任何实服，只读主库源／原报告／PNG，并在本独占var执行纯模型函数和静态指纹核验。

## 核到的事实

- `tests/browser/test_equipment_enchant_offline.py:17` 的 `attack_receipts` 实际调用主库 `EquipmentEnchant`、`enchant_result`，不是使用旧手拼三材料helper。独立AST提取这一函数（不导入browser main或harness）复算四份public：pending无证→pending材料证→pending材料+C4→confirmed三证；目标后像全程option2/level1。每份public为真实模型clone。页面仅把request_id替换为当次正常UI捕获ID，以绑定合成请求；其他权威字段不改。
- 正常DOM通过材料／目标select与preview/confirm/cancel按钮操作，实例为生产EquipmentEnchantUI，和gameplay共享world。事件由 `live.event` 进现有dispatcher；inventory_delta单独投影，随后模型public进入inventory_operation。新场景没有直接赋UI终态或直接调用组件confirm来绕正常按钮。
- 请求12前的 `assert_request` 核六字段、唯一POST、完整前像和未乐观改资产。876取消前后累计POST保持11；源20变化后preview消失、confirm disabled且累计POST保持12。
- 材料85模拟投影与模型材料证、模型C4证之后，检查busy/pending、count1、目标option0；仅目标投影及最终模型public后检查confirmed/unlocked/option2/level1。迟到HTTP pending不能降SSE终态，也没有重发。
- 静态比较证明旧 `verify` 主体在新876块前完整保留，仅limits补876合成标签。原875/311/319仍各3／3／5次合成POST，新876仅1次，共12；报告99checks且errors/blocked/forbidden全空。
- 报告source_commit为 `7ca0cdca6b4e22eb557bd763036c766891e9607b`，本审HEAD `b344d57e29f7cf151b36cab2755cbbfd4b86b62e`。这不是漂移：报告所列459个源码／静态文件SHA与当前文件逐个核同，原报告声明source_hashes_stable，12张PNG也全部重算核同。记录的是执行时commit+dirty脚本SHA，而非把后续HEAD冒充执行源。
- 原报告cleanup为browser/playwright/server全部closed。静态harness仍仅随机私有回环端口canonical static GET；主动API／fetch／XHR／WebSocket／EventSource禁止，live.post和refresh为内存替身，真实beforePost共享守卫仍执行。本审未独立访问端口或进程。

## 截图与有限边界

实际查看 `876-confirmed-synthetic.png` 与 `876-preview-narrow-synthetic.png`：合成横幅清楚；确认态按钮禁用并显示服务器确认文案；430px预览显示材料876×2、201×1、消耗1、附加属性2/等级1、固定规则及不可推断可穿戴提示，控件和文字可见。确认截图本身不显示具体option2，准确后像证据来自页面断言而非仅凭截图。

追加876仅201、count2→1；不覆盖本次Chrome的5910、count1清槽、876真实拒绝／冲突／未知切点。T1160 Node及模型交叉核是不同层证据，不混算本次浏览器覆盖。该块在目标delta与最后收据间未单独新增断言（原875/319共享路径已有同类检查）；本次876明确检查的是材料+C4仍pending与最终三证confirmed，不能把这个缺少中间采样说成新增独立检查已通过。

源变化场景验证正常禁用控制、preview撤销和0新增POST，没有强行调用已禁用按钮；符合正常页面边界。刷新计数／epoch/stream是合成注入，非网络恢复。未覆盖85真实wire parser、Session写前授权、当前配置／目标取得／伤害收益／保存／Windows。旧三族收据helper保持原手拼合成边界，新876专用真实模型路径未误用它。

## 产物

- `audit.py`：可复现的只读来源／图像SHA、旧verify前缀保留、真实模型四阶段复算及报告计数检查；没有导入browser函数或运行root main。
- `audit.json`：完整4阶段public、459源／12图核同、99checks／材料POST计数、边界。
- `audit01.log`：通过；本轮无失败。
- `sha256.json`：本次报告、脚本、审查产物及两图／原浏览器脚本固定SHA。

完成后停止；不修改公共代码或原报告。
