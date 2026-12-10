# T1160 · 普通876正常附加属性组件

状态：有限组件交付完成，待root集成与正常隔离浏览器验证；没有配置查询或实服验收。分支 `codex/t1160-refined-attack-ui`，共同基线 `64defce1`。遵循完整T1158合同；已读T1157原证、CURRENT、CONTRACTS有效头、FEATURES E12及空的 `/Users/jun/.codex/AGENTS.md`。不修改旧t1157树。

## 实现范围

仅修改 `web/equipment-enchant-ui.js` 和 `tests/js/test_equipment_enchant_ui.js`，新增本文，独占产物 `var/t1160/`。

- 可信本地profile列表在875／311／319后追加精确876：`refined-attack-stone-876-v1`，targets `[201,5910]`，quantity1，option2，level1，randomfalse。完整八字段普通源count1..999、普通目标count1、五附加字段全0；170及其它未证目标不能选择。
- 允许严格有序2／3／4项能力列表，保留原875顶层fallback；未知、缺字段、加字段、换序、重复或伪造profile均不能启用876。返回能力继续深拷贝。
- 收据验证不再以“非875”推断随机，也不再硬编码成功option1；在已严格确认本地材料/profile对应后，用本地固定profile的random／option／option_level计算合法后像。旧311／319各原结果分支、冲突诊断和历史收据保持。
- 原面板预览显示876“添加附加属性 2 / 等级 1”和原固定规则，仍声明实际结果以服务器确认为准，不宣称具体攻击／伤害提升。旧319升级文案保持。
- API、六字段请求、owner、共享gate、SSE／HTTP优先级、历史隔离和未知锁存原实现不变；取消零POST，三证不足不确认，刷新新资产不补旧ACK。

## 有限验证与原失败

1. 先添加876专项后，原组件未修改时运行Node，旧34组全部通过，新第四profile检查失败（null材料能力）；原 `var/t1160/js-before01.log` 保留。这是预期证明基线不支持876，非既有产品回归。
2. 修改后 `node tests/js/test_equipment_enchant_ui.js`：39组通过，`js-after01.log`。新增5组覆盖四能力／旧fallback、准确预览与取消、全字段／末次guard、count1/999×201/5910三证与错误随机结果／错误option、迟HTTP、未知锁存／刷新／旧流历史；原34组覆盖875／311／319，全部保持。
3. `var/t1160/model_fixture.py` 只读实际T1159树的 `EquipmentEnchant`、原codec和profiles，调用真实构造／observe／observe_result／finish后保存public；没有替代模型或伪造成功对象。14条轨迹共45份public：两目标×count1/999按材料85→C4→目标85确认；拒绝、部分拒绝、错误option、错误C4目标、固定分支收到随机2/3/4、full68、超时、未知C4。成功及异常均为合成投影，不是实服原包。
4. `ENCHANT_MODEL_FIXTURE=var/t1160/model-public01.json node tests/js/test_equipment_enchant_ui.js`：40组通过，45份public全部经真实组件 `applyOperation` 接纳、逐字段保持，终态拒绝回退；最后一次 `js-cross02.log` 同时使用模型实际四项capabilities验证getProfile。该可选模式不依赖默认测试环境具备跨树模型；默认仍39组。
5. `git diff --check` 通过。未运行浏览器／HTTP／SQL／服务，不改共享缓存或公共接线，不重跑整套回归。

真实模型来源固定：

- `/Users/jun/.codex/worktrees/t1159/lrmm-web/gateway/enchant_profiles.py` SHA `a64fd83b0c7d127367966cd84a2f4a2e8ce8356706f3c379eaf2a37f59cb9eac`。
- 同树 `gateway/equipment_enchant.py` SHA `3362c0b8100dceda5f45577bd2db83437c9c340d5ddc25b082c58d441f3027f1`，T1159未改纯模型主体。fixture生成前后SHA核同。
- 模型fixture／生成脚本／全部日志和本次文件SHA见 `var/t1160/sha256.json`；模型public为JSON独立clone，不改后端树或public内容。

当前配置核对、正常目标取得、页面接线与正常浏览器／唯一876实际操作均由root后续处理。793历史源876×10及无201／5910只作前件背景，不能把170替代目标，也不能从本离线交付宣称真实收益、保存或整体完成。
