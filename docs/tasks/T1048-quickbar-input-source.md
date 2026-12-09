# T1048 · 快捷栏输入来源

基线e133ff73（派工合同提交后以实际共同基线为准）；子agent必须gpt-6-astra/high，独立codex分支与规定worktree，无实服/凭据/HTTP/服务/共享缓存权限。

必读CURRENT、CONTRACTS当前索引、FEATURES双队列、T1047、T708及相关quickbar代码/tests；原事实T708已核F按下沿、鼠标与F对普通药区别，技能F只是选择。本任务只传输入来源，不发送任何游戏请求。

文件归属仅web/quickbar-ui.js、tests/js/test_quickbar_ui.js及本任务文档。冻结接口：onActivate(binding, source)，source只允许字符串`pointer`或`function-key`；activate(index, source='pointer')默认保留既有预览，未知source拒绝；只有经过现有焦点/IME/repeat/修饰键守卫的F1–F10路径传function-key，鼠标/可访问按钮与程序默认调用传pointer。binding三字段/localStorage/MIME不变，禁止来源落盘、禁止自动施放/transport或全局监听放宽。

回调仍同步返回{ok:boolean,message:string}，异步业务由root集成适配器负责；组件只显示已提交/等待消息，不造已确认结果。增加清楚的正常提示：F对当前唯一成员使用普通药1件（满值仍消耗），鼠标进入预览；限制范围由集成层提示，组件不写物品规则。不要修改index/公共接线或其它组件。

有限检查输入来源分离、默认/非法来源、F1/F10两页、IME/repeat/焦点、pointer零直发、存储/MIME不含source，复用现套件。交付commit、原失败与最终日志、精确文件列表；只能待root验收，不集成/清理，不派子agent。

## 有限交付 · 2026-12-10

实际共同基线 `8fdd5079`，分支 `codex/t1048-quickbar-input-source`，独立树 `/Users/jun/.codex/worktrees/t1048/lrmm-web`。已读 CURRENT、CONTRACTS 当前索引、FEATURES 双队列、T1047/T708及现有组件、接线与相关测试；适用上级 `/Users/jun/.codex/AGENTS.md` 为空，树内无额外 AGENTS。沿本任务冻结接口实施，无新原码或实服结论。

- `activate(index, source='pointer')` 仅接受两个原始字符串枚举；非法来源在状态重读/回调之前返回 false。按钮 click（含键盘辅助激活）及默认调用沿 pointer；通过既有焦点/IME/repeat/修饰键守卫的 F1–F10 明确传 function-key。
- `onActivate(binding, source)` 仍同步严格返回 `{ok:boolean,message:string}`，仅显示适配器提供的消息；错误/Promise 等不推定消费已确认，通用失败提示要求从原面板核对。没有新增 transport、请求队列或异步确认推断。
- 正常帮助说明 F 对当前唯一成员普通 HP/MP 药使用1件且满值仍消耗、技能只选择、鼠标/按钮进入预览。具体物品白名单和当前成员限制仍由集成层负责，本组件不写物品规则。
- 三字段 binding、20格版本1 localStorage、MIME 与监听作用域保持。来源只作瞬时回调参数，不进入绑定/存储/拖载体。没有改 `quickbar-integration.js`、公共接线或 sender。

### 有限检查与原失败

独占日志目录 `var/t1048/`（留在本树，未提交），各原始输出保留：

|检查|结果/日志|
|---|---|
|未改动组件既有套件|exit0；`baseline-ui.log`|
|新增来源断言在旧组件上运行|预期 exit1：实际 undefined，期望 function-key；`input-source-before-fix.log`，不覆盖为通过|
|组件最终专项|exit0；`final-ui.log`。两页全部F键来源；物品F1/F10两页守卫；默认/显式/非法source；辅助按钮；同步等待/拒绝消息与异常结果；存储/MIME无source；旧拖放、换代、生命周期与无transport断言|
|既有快捷栏接线兼容|exit0；`final-integration-compat.log`。原首堆、技能选择/物品预览零POST，未改接线|
|既有宠18快捷栏兼容|14项通过；`final-pet-positive-compat.log`，实际组件内存夹具，无transport|
|既有宠目标快捷栏兼容|8项通过；`final-pet-target-compat.log`，无transport|
|最终语法及补丁格式|`node --check`两文件和`git diff --check` exit0；`final-static.log`|

仅交付本任务文档、`web/quickbar-ui.js`、`tests/js/test_quickbar_ui.js` 三文件。未作浏览器/HTTP/凭据/实服/进程/公共缓存操作；未自行集成、清理或派子agent。当前主库接线尚待root/T1049适配，单独此提交不宣称 F 已完成普通用药；后续正常页面和真实入口验收由root进行。

### Root审查后提示收窄

按root审查将正常帮助限定为“支持直用的普通 HP/MP 药对当前唯一成员使用1件，满值仍消耗；其余物品与技能进入选择”，避免将本批排除的延迟药泛化为F直接使用。同步收窄现有文案断言，不修改来源路由或物品规则。仅重跑原UI窄检查，exit0；追加日志 `var/t1048/root-help-scope-ui.log`，保留此前提交及所有原日志。
