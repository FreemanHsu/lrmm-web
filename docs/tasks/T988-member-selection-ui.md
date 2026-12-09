# T988 · 本地移动与普通攻击成员选择

2026-12-09，基线 `7aa7556f`，独立分支 `codex/t988-member-selection-ui`。仅交付 `web/member-selection-ui.js`、`tests/js/test_member_selection_ui.js` 与本文。未接页面或业务调用；公共运行和集成由 root 主审后完成。指定工作树及祖先、web/tests/docs 下未发现适用 AGENTS.md。

已读 T987-selected-member-movement.md 和 `/private/tmp/t986-exclusive/T986-contract.md`。默认上排数字映射和反引号本地选择依据 T986；网页 generation、安全焦点守卫、空槽 none、新 entry 默认 all 都是网页适配策略。原重登入图最终选择默认尚未闭合，本文不把网页默认全选称为原版重登行为。

## API 与身份

浏览器导出 `window.MemberSelectionUI`，Node 导出构造器。构造参数为 `{container, context, changed}`；container 必须有 ownerDocument，context 必须为函数，changed 为可选函数。

```js
const selection = new MemberSelectionUI({
  container,
  context: () => ({
    ready: true,
    epoch: 5,
    entry_generation: 7,
    actors: [{slot: 0, generation: 10, label: '角色名称'}],
  }),
  changed: snapshot => { /* 仅处理后续意图的本地选择变化 */ },
});
selection.sync();
selection.choose('all');
selection.choose(0);
selection.snapshot();
selection.destroy();
```

context 由公共层提供当前可操作成员。slot 为移动域：0 角色、1–3 出战宠；这里不转换普通攻击 actor 编码，不推测 HP/状态资格。epoch、entry_generation、generation 必须为非负安全整数；slot 为 0–3；每槽唯一；label 为字符串。无效上下文按不可操作处理，列表排序规范化，不修改调用者数据。

sync 刷新当前上下文和 DOM；snapshot 先 sync。sync、snapshot、choose 返回结构相同的独立 `{mode, epoch, entry_generation, revision, actors:[{slot,generation}]}`，不暴露 label 或上下文引用。无效 epoch/entry 使用 null。mode 只有 all、single、none。

- 首次可操作状态，以及新 epoch 或 entry 首次可操作时默认 all；即使先看到该 entry 的 ready=false，也须等 ready=true 才采用默认。
- all 始终包含当前可操作 roster；空 roster 返回 all 与空 actors，公共层不得将空 actors 扩成其它成员。
- single 只保留完全相同的 slot/generation；移除或换代进入 none。之后同槽出现任何成员都不自动恢复。
- choose(0..3) 选当前存在身份；空槽进入 none。choose('all') 显式全选；其它参数忽略，不宽松转换字符串或 bool。
- ready=false 强制 none，并禁用按钮和快捷键；同 entry 恢复保持 none，显式选择仍可恢复。重连若有新 entry，才重新采用网页 all 默认。
- revision 首次初始化为 1；规范化上下文（含 label）或选择实际变化时递增，同身份重选、重复 sync/snapshot、仅 roster 排列变化不递增。
- changed(snapshot) 接收独立快照；构造首次 sync 也调用一次。构造回调应读取参数，不依赖尚未赋值的外部 selection 变量。回调中读取 snapshot 不重复通知。一次 choose 若同时发现上下文变化，再执行不同选择，会分别通知两个真实变化。
- destroy 解绑 keydown 并禁用按钮；销毁后的方法返回最后独立快照，不再读上下文。

## 可见入口与键盘

container 内生成标题“移动与普通攻击成员”、五个原生 type=button 按钮“全选 (`) / 角色 (1) / 宠物1 (2) / 宠物2 (3) / 宠物3 (4)”、aria-pressed 状态和 aria-live 当前选择说明。成员 label 仅写 textContent。空槽按钮禁用；空槽数字键仍消费并清空选择，避免原全零标记落入整队72的含义。none 的公共调用方必须禁止普通移动/攻击，不能回退 all。

监听 container.ownerDocument 的 keydown，仅识别 event.code 的 Digit1–Digit4 与 Backquote。没有 key 字符或 NumPad 兜底。defaultPrevented、repeat、isComposing、IME keyCode 229、Ctrl/Alt/Meta/Shift 均不消费。INPUT/TEXTAREA/SELECT、contenteditable/编辑祖先、document.activeElement 和 composedPath 编辑区均守卫。合法且 ready 的选择键 preventDefault；不抢焦点、不停止传播。公共页面应只创建一个实例，离开页面生命周期时 destroy。

键盘或按钮只改变本地后续意图。模块不打开详情、不召唤、不路由技能或物品、不取消已发送移动/攻击、不修改 pending。没有 Ctrl 编组、多选子集、5–8、自定义组或持久化。未改 index/world-player/live-connection/gameplay、共享缓存或其它公共文件。

## 离线验证

执行：`node tests/js/test_member_selection_ui.js`，13 组全部通过。独占输出：工作树 `var/t988-member-selection-ui/offline.log`。

覆盖 CommonJS/浏览器导出、五按钮及可访问性属性、稀疏 roster/排序、四数字与反引号映射、移除/同槽换代、空槽 none、ready 与新 epoch/entry、重复选择/通知、输入和所有输出隔离、编辑焦点/祖先/composedPath、IME/修饰/repeat、畸形身份 fail closed、安全 label、NumPad/其它键拒绝、零网络/存储调用与销毁解绑。浏览器导出在 VM 中执行真实模块，并设置禁止网络/存储哨兵；DOM 是离线合成对象，不冒充真实浏览器或实服验收。未进行账号、网络、SQL、配置、Chrome 或服务器操作。

本模块交付不等于 H07 完整验收：页面引用、普通移动与普通攻击按快照执行、业务写前 epoch/entry/generation 校验、pending/已发送行为保持和公共回归由 root 集成验证。
