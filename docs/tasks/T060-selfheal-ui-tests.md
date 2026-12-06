# T060 · 固定自疗前端有限回归

2026-12-07；状态：有限交付完成，待主 agent 验收，未提交。基线 HEAD `0f9a1c67190888d0db7cca85e5e14377f1a53574` 加主 agent 当前未提交的固定自疗集成。仅新增 `tests/js/test_selfheal_ui.js` 与本报告；未改生产代码、其它测试或统一脚本。主 agent 已将新测试加入 `scripts/test.sh`。

## 环境与方法

本机 Node `v24.15.0`，工作目录 `/Users/jun/Repos/lrmm-web`。每组建立独立 VM/DOM stub，加载真实 `SkillPanel`、`GameplayUI` 与 `LiveConnection`；调用真实按钮处理器、`selfHeal`、`paint`、`event`、`sync`，用可控 Promise 精确交错 HTTP 和 SSE。`post` 为内存记录器，默认 `refresh` 为计数器；另有一组使用真实 `LiveConnection.refresh/close`，只替换 `openEvents`，验证 stream 换代和清理。VM 的 `fetch` 与 `EventSource` 一旦被调用就抛错，`Image` 无资源加载行为。

未发送真实 HTTP、游戏包或网络请求；无 SQL、登录、施放、重启、资源读取或角色资产操作。没有实服租约。

## 覆盖与结果

`node tests/js/test_selfheal_ui.js`：**44 个具名离线测试组全部通过**。部分组内部遍历多种顺序／迟到形态，44 是组数，不等同浏览器用例或实服样本数。

- 选择、取消、I 开关只改变本地状态；输入焦点、repeat、组合键与 composing 不触发；未选中不得施放。满 HP 明示仍消耗 MP。
- 只有显式施放调用 `/api/skill/self-heal`，body 严格为 `epoch/request_id/expected:{skill:6,level:5}`；每次重新选择并施放用不同 UUID，不含身份或目标字段。未收到权威属性事件前不扣 MP、不改 HP。
- 本地 busy 及服务器 pending 均阻止重复提交；HTTP 仅返回 pending 后，按钮和直接 `selfHeal()` 仍被门禁阻止；主要战斗、核心、背包按钮在技能 pending 时禁用。
- 未 ready、技能不完整、无技能／等级不符、缺 stats／长度不符、HP 不明／为零／越界／镜像不一致、死亡状态、MP 不足／不明／小数／字符串／越 u16／大于 maxMP 等禁止施放；同一门禁分别经按钮与真实方法验证。恰好 70 MP、满 HP 允许显式请求。
- `confirmed/rejected/unconfirmed/conflict` 四终态各自覆盖“先 SSE 后迟到 HTTP pending／网络错误／serverRejected”，不覆盖终态文案、不退回 pending、不额外 refresh。迟到 SSE pending 同样不能覆盖同 request_id 的终态。
- 先 HTTP pending 再权威 HP／MP 更新不自行合成 confirmed；同值满 HP 更新与 MP 更新按事件应用，最终只接受 `skill_operation` 的确认。
- raw_result 2／4／6 分别解释 MP不足／共享冷却未结束／当前状态不能施放，不显示不可靠 value。拒绝与终态事件不自行修改 HP／MP。
- 事件需当前 epoch、stream、有效 revision 且 ready；旧 epoch、未来 epoch、缺 epoch、旧 stream、失效 revision 及非 ready 事件不写操作状态。
- epoch／world／stream 各自改变后，旧 HTTP pending／网络错误／serverRejected 不改新状态、提示与 busy，不触发 refresh。
- 网络结果不明只 refresh 一次，不重发、不回滚已收到的 MP；真实 refresh 换 stream、清 UI、关闭旧 source，仅重新打开事件入口，无 login。
- 网关明确拒绝恢复先前 null／confirmed 操作并解释原因，重新施放需再次显式选择；新 world／重连清理旧选择。HTML 包含选择／施放／取消及满 HP 消耗提示。

## 邻近旧回归

以下命令均通过，未修改对应测试：

```sh
node tests/js/test_skill_ui.js
node tests/js/test_core_ui.js
node tests/js/test_live_connection.js
```

初审将“面板 HP／MP 门禁不足、直接方法可覆盖 pending”的发现反馈主 agent；主 agent 改为共用 `SkillPanel.canCast` 后，本任务按修正版新增完整门禁和重复提交回归。生产修复归主 agent，不归本任务。

## 验证工作树 SHA-256

|文件|SHA-256|
|---|---|
|web/skill-ui.js|`45f3792b84c126f306e9f08de69ed52895501ccafaa5ffacee4a3cb8bcb2206f`|
|web/gameplay-ui.js|`e0e157426afd36f92ca672432b225626a086a2e411ff75be1400e2f9c69f6fca`|
|web/live-connection.js|`52550d82b741d682e771ccf7aceb98ed7025826c5a0eec381934b521dda1f9d3`|
|web/index.html|`cb67f67afc31e18a7926bbb6046e800587b642f7e47bb0e4a2de3be653874162`|
|tests/js/test_selfheal_ui.js|`ec87f85e82a0dc9c1728d9e298eb3f670369ccf4daa82febbe09a1971f440a43`|

## 尚未验证

真实 DOM/CSS、浏览器焦点与键盘行为、实际 fetch/EventSource、实际服务器 98/99/BD/BC、超时与冷却、消费及跨重登资产一致性均由主任务另行验收。DOM stub 只检验处理器对 `closest` 结果的分支，不宣称覆盖浏览器选择器实现。未跑整个仓库统一回归；这里不对完整技能系统或整体客户端完成度作结论。
