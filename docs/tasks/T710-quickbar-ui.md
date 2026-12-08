# T710 · 两页快捷栏本地组件

2026-12-08；独立树 `/Users/jun/.codex/worktrees/t710/lrmm-web`，分支 `codex/t710-quickbar-ui`，基线 `1c7431c`。状态：**组件与专项离线测试完成，待root接线、浏览器和必要真实入口验收；完整快捷栏仍部分支持。** 仅新增本文、`web/quickbar-ui.js`、`tests/js/test_quickbar_ui.js`。没有改公共HTML/CSS/world/gameplay/skill/config/cache，没有实服、SQL、账号或进程操作，没有push或私有var产物。

## 玩家操作与原版边界

复用T045/T536和主库T708最终原码研究：两页共20格、当前页F1–F10、Tab翻页；绑定技能/物品ID、角色caster0，不保存等级、背包槽、数量或目标。点击/F键只同步调用root现有目标选择或预览；组件没有网络能力、没有POST、自动确认或资产修改。原F物品唯一选中对象可直用的路径尚不复制，当前全部激活走明确预览；宠物技能与其它物品机制不开放。

普通点击空格选择绑定目的；可用来源select、目标格select和绑定/清除按钮作为网页可访问适配。右键清除当前格。拖入只复制绑定、可覆盖；快捷格拖出亦仅复制，没有猜测拖出即删除或快捷格交换。未知/缺货来源保留绑定且禁用，重新出现按当前来源恢复可用；仅明确4A证据可由root调用清技能方法，不按来源差集删除。

输入框/select/contenteditable（包括composedPath祖先）、IME/keyCode229、repeat、Shift/Ctrl/Alt/Meta和已消费事件均保留原焦点。Tab只在BODY/CANVAS/快捷格/翻页按钮处理，其它按钮和链接继续正常导航，Shift+Tab始终放行。页面即时翻页、本机JSON每次修改保存、可访问按钮、缺货提示都属于显式网页适配，不冒称原mpc逐字节/保存时机/Windows视觉一致。

## 接口与接线约定

`window.QuickbarUI` / CommonJS导出：`new QuickbarUI({element,getContext,getSources,onActivate,storage})`；storage可注入，默认安全读取localStorage。`getContext()`是`{ready,identity,token}`；root必须使token在角色/epoch/stream改变时变化。`getSources()`行严格六字段`{kind,id,caster:0,label,available}`，kind仅skill/item、id正u16、available boolean；同key重复视为含糊不可用。root在来源归并阶段去重。

`onActivate({kind,id,caster:0})`只同步选择预览，返回`{ok:boolean,message:string}`。组件每次操作重取当前上下文和来源，画面与上下文已换代则丢弃旧动作并重画。root负责物品首个同ID占用源、完整记录、当前能力和原有共享忙锁/经济意图；本组件不重复业务门禁。

- `paint()`重取上下文/来源；identity变化加载对应20格，本次notready只禁用、不擦除存储。source选项签名未变不重建；十个slot DOM固定，保留操作焦点。
- `dragPayload(binding)`返回严格JSON `{binding,token}` 或null；仅ready且当前可用来源。root用`QuickbarUI.MIME`即`application/x-lrmm-quickslot`写dataTransfer，自行将已支持源DOM设draggable。
- drop仅接自定义MIME；UTF-8 <=512B、exact shape、无重复/额外键、合法binding、当前token与当前来源全部通过才绑定。旧token/不可用源/宠物caster/任意额外数据拒绝。
- `clearSkills(ids=null)`：null只清角色技能绑定；数组只清明确ID。root只在完整4A空表或明确level0行调用，非空缺失ID不清。item不受影响。该方法有ready/当前上下文门禁，无变化不写存储。
- `destroy()`移除唯一document keydown handler并卸载本模块DOM；无全局DOM扫描/定时器。

DOM：`.quickbar-slots`、`.quickbar-slot`、`[data-quickbar-slot="绝对0..19"]`；`#quickbar-page`为页码span，`#quickbar-flip`为翻页按钮；`#quickbar-source`、`#quickbar-target`、`#quickbar-bind`、`#quickbar-clear`、`#quickbar-status`。root负责外层容器/布局/CSS和正常操作接线。新web文件被既有`web/*`忽略规则覆盖，本任务只force-add获派文件，没有改.gitignore。

存储key固定`lrmm.quickbar.v1:`+`encodeURIComponent(identity)`，值exact `{version:1,bindings:[20项]}`，每项null或exact binding。读取长度<8192字符；拒绝重复字段（含转义同名字段）、未知类型/属性/版本和畸形数组。只存binding，无标签/凭据/token/前像/未决操作。读取异常/损坏显示本地提示、按空偏好继续；配额/写入拒绝保留当页内存修改并明确提示，没有阻断现有游戏。所有用户文本用textContent，无innerHTML。

## 验证结果

- `node tests/js/test_quickbar_ui.js`通过：20格两页完整F映射、点击/键单次回调、键盘焦点/修饰/IME/Tab作用域；select绑定/右键及按钮清除；物品0数量/暂失/复得；角色隔离/重登和刷新持久化；换代旧点击拒绝；坏存储、额外/重复键和读写拒绝；拖放复制/旧token/额外shape/不可用源/UTF-8大小上限；caster1/重复源拒绝；明确技能清理范围；文本安全、无请求入口和destroy生命周期。
- `node --check web/quickbar-ui.js`通过；暂存后`git diff --cached --check`通过。
- 初次专项发现绑定按钮将完整source（含label/available）传入exact binding门禁导致按钮绑定失败，已改为显式提取三字段；未放松严格门禁，复跑通过。来源caster字段亦严格核原值，不允许归一化成0。
- 无默认全库重复测试，无浏览器/Windows/实服验收。此次只改独立本地组件，公共接线与实浏览器由root另验，已有技能/消费经济证据直接复用。

代码SHA256 `7403c911695da1b6da38560ea2e73fe5b6ef0df2c30c6db63f019a6468f855b4`；专项SHA256 `3ca3b09671e254a28a63bc5433a83bcef2290d0417f174f3148ef23a24bb6eca`。

## 保留欠项

root公共来源/预览接线、真实Chrome的鼠标/拖放/按键与存储拒绝行为、下一必要实服快捷入口及恢复；原Windows全视觉/拖动动画、宠物技能与多对象选择、原F单选对象直用、全部清理生命周期、同名重建或同origin换服偏好复用、多标签存储冲突、触屏原交互。没有将这些缺证标成完整验收，也没有新引入经济网络路径。

本地任务提交后停止；root验收集成后按里程碑规则核补丁等价和未提交成果，再清理任务树/分支。没有仅留在var的证据需要归档。

## root接线与有限验收

07c75e9→d512ec1后root接QuickbarIntegration、正常index/CSS与共享paint。SkillPanel新增selectSelf复用原选择逻辑，旧44自疗与skill UI保持；物品按第一同ID占用槽再严格验记录，不能跳过不支持首堆。技能拖柄包含实际命中的SUMMARY。所有快捷激活仅选择已有目标预览/当前背包源，确认仍为原面板意图；原F单一已选actor直接用药未接，不声称完整快捷语义。角色技能空完整表与显式level0清除复用T708，源暂缺不删绑定。

Chrome159正常index实际鼠标/键盘/页面验证16项通过，desktop1440/mobile390截图root目视，266静态GET、零API/WS/外网，源hash稳定、全部自有浏览器/静态server关闭。历史T704状态仅用于离线回放，物品/角色替换明确合成，不改变实服资产。新增共享tests/browser/offline_page.py供之后正常页面验收复用，不改历史driver。

01假定快照重置页码导致定位不存在格；02/04/05跨远端页面的drag_to先滚动、未产生dragstart；03诊断字符串缺括号。均保留failed报告。06改为真实按下/短距移动先跨阈值，再滚动目标/释放，得到SUMMARY dragstart→BUTTON drop/dragend，原断言未放宽。SUMMARY可拖设置单独未解决失败，不能把05冒称成功修复。根证t710-root-verification；完整行为/新实服/Windows视觉/宠技/直接用药继续列欠项。
