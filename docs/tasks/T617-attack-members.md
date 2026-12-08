# T617 · 正常战斗面板选择主人或出战宠物

基线 `8ce3899`，独立分支 `codex/t617-attack-members`。仅改 `web/gameplay-ui.js`、`web/index.html`，新增专项 JS 与本文。没有联网、真实 API、Chrome、配置操作或资源构建；没有改网关和攻击协议。

## 玩家入口与服务器结果

新增 `owner-attack`（主人参战，默认 checked），保留 `pets-attack` 的 ID 和实际原默认未勾选，标签明确为出战宠物、最多三只。root 已确认原“默认主人+三宠”的任务措辞不准确，本次保留实际默认主人攻击；勾选宠物仍按主人、active0、1、2 顺序发送。

取消主人并勾选宠物后，只请求点击时存在且存活的出战宠；可支持稀疏槽，不以数组索引冒充 actor。两项都不选或仅宠物但没有存活出战宠时，明确提示并零 POST。成员选项变化只取消尚未发送的批次，提示已发送部分须使用既有停止攻击按钮；不自动发 stop 或补发 attack。

每次发送前及每个 await 返回后核世界对象、epoch、stream、操作代、ready、选择的目标 key、kind、resource、entry_generation 与存活；核主人 entity_id 与死亡状态，以及捕获的全部参战宠 storage/slot/generation/resource/存活。宠 generation 必须正安全整数，不以缺代旧槽或同资源代替身份。即使已发送成员先死亡，也不继续发送后续成员。选择取消再选回仍由操作代取消旧批次。

普通同 entry 目标 HP 更新与同代宠物 HP 更新不会误判；新出现的宠物不加入旧批次。只发已有 `/api/attack` 的 target、actor、宠 generation（既有 post 附 epoch），不加 API 字段、不预测伤害或成功、不重试。主人死亡仍保留原面板门禁；本任务不扩展死亡主人指挥宠物的规则。

## 复用原版依据及边界

- `docs/VALIDATION.md` 的 0x7a 已验条目、`gateway/gameplay.py:attack_request`：原客户端地址 0x41c770 / 0x41c860；actor0..2 为宠物、3 为主人，目标限 kind4，既有紧凑请求不变。
- 本次有限复核 `docs/research/combat-packets-evidence.txt` 的原 `HZC_RequestMRAttack@080e0da0`：0x80e0e1d–0x80e0e26 从 packed word 右移13取 actor、限0..3；0x80e0e50–0x80e0e9f 将0..2按真实宠槽调用 `XBATTLE_HENCH::ReserveAttack`；0x80e0f34–0x80e0f61 将3交 `XHERO::ReserveAttack`。因此请求选择独立成员有源证，不需要强制先发主人。
- `gateway/standalone.py` 既有 attack 路由检查 actor/pet generation，`docs/CONTRACTS.md` T122/T134/T135/T139/T141 已定义宠代次、迟到请求与目标对象替换；本次加强目标 entry_generation 检查。原普通伤害/移动更新不凭对象引用判断换代。
- 原 Windows UI 的快捷键、框选及逐只宠物勾选布局未复刻、未据本次服务端依据宣称已核全；本任务仅提供主人与既有三宠组两个选择，不引入新战斗规则。
- 本地合成 transport/DOM 验证不等于实服仅宠物战斗、真实移动反馈、伤害/死亡/掉落或恢复验收；这些留给 root 的完整可玩功能闭环。已发请求若服务器在 HTTP 返回前换实体，仍受既有 API 的身份能力约束；本次不扩 HTTP 协议。

## 验证与交付

使用当前 Node `--no-sparkplug`（复用 CURRENT 已记录的本机运行时规避，不重新启动其研究）：

- `tests/js/test_attack_members_ui.js`：40 场景通过，加载真实 GameplayUI，运行真实 constructor 绑定、run/attack/post/sync/event，仅替换绘制和网络为离线 fixture。覆盖四种成员组合、零成员/无活宠、稀疏槽、缺 generation、每类上下文/主人/目标/宠物变更、成员切换、移除同 key 重选、正常更新、后添宠不加入、HTTP 不明不重发、恢复后迟到返回不覆盖新 UI/busy。
- 既有 `test_owner_pet_presentation.js`、`test_owner_pet_review_regressions.js` 通过。
- 构造器/页面兼容：`test_equipment_ui.js`、`test_shop_sale_ui.js`、`test_pet_ui_review.js`、`test_core_ui.js`、`test_pet_revive_scroll_ui.js`、`test_selfheal_ui.js`、`test_ordinary_pickup_ui.js`、`test_pet_revive_payment_ui.js`、`test_play_shell.js` 全通过。
- `git diff --check` 通过。无需样式修改，无仅存于 var 的必要产物。

root 审查/集成前不清理本工作树；本任务提交后停止，里程碑验收后按 CURRENT 既有规则核对集成及保存成果再清理。
