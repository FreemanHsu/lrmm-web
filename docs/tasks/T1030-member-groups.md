# T1030 · 八控制组与成员子集 UI

2026-12-09；独立树 `t1030/lrmm-web`，分支 `codex/t1030-member-groups`，基线 `5524fa30`。依据完整 T1027 合同、当前 T987/T1012 成员选择与 T708/T710 本地偏好规则；无适用 AGENTS.md。仅修改成员选择组件、专项及必要旧测试、本任务记录。公共接线、subset 移动和正常页面验收由 root 负责。

## 已实现

`MemberSelectionUI({container,context,changed,gameSurface?,storage?})` 保留五个旧固定选择按钮与 `choose(0..3/'all')`；新增 `selectGroup(1..8)`、`storeGroup(1..8)`、`toggle(0..3)`，方法均返回独立 snapshot。新增八个恢复按钮、八个可见“保存到组”按钮和四个成员 checkbox。固定选择按钮不再标注可能已被覆盖的数字快捷键。

默认组按移动槽为 `[[0],[1],[2],[3],[0,1],[0,1,2],[1,2,3],[0,1,2,3]]`，包括组 1–4 在内全部可覆盖；空模板可保存。checkbox 可构建全部 16 个槽子集，是网页适配，不冒称原左 Shift 添加或框选界面。普通上排 Digit1–8 恢复模板，Backquote 独立动态 all；NumPad、9/0 不扩。

snapshot 保持 `{mode,epoch,entry_generation,revision,actors:[{slot,generation}]}`，mode 增 `subset`。显式模板解析后按实际人数为 none/single/subset，四名成员也是 subset；显式组 8 不转动态 all。缺席槽过滤并在 status 提示，空集合 none，不随后来新成员自动扩张；显式恢复才重新解析当前身份。任一已选成员缺失/换代即整组 none，模板保留。原动态 all 仍按当前可操作 roster 自动变化。新 epoch/entry 默认 all；同 entry ready=false 后恢复仍 none，沿 T1012。snapshot、回调、返回值均不暴露内部对象；真实模式/成员变化与上下文变化推进 revision，既有普通攻击每次写前后检查会撤销后续未发成员。

所有数字路径沿编辑控件/祖先/contenteditable/activeElement/composedPath、IME/229、repeat、已消费事件门禁；Ctrl 保存额外要求 target 与存在的 activeElement 均在显式 `gameSurface` 内、ready、无 Alt/Meta/Shift。不提供 gameSurface 时不消费 Ctrl 数字，但可见保存按钮仍可用。任意 ctrlKey 是明确兼容适配，并非声称复现原左 Ctrl 扫描码。未调用 focus，不做任何 transport 或业务操作。

## 偏好与 root 接线

root 应传入与快捷栏相同的公开角色隔离 identity，例如 `JSON.stringify([location.origin,p.type,p.name])`；组件不读取帐号、私有角色 ID 或原 mpc。按 `lrmm.member-groups.v1:` 加 `encodeURIComponent(identity)` 作为本机键，值严格 `{version:1,groups:[八个槽数组]}`，只存唯一 0–3 整数槽，绝不保存 generation、epoch、请求或当前选择。

默认安全读取 localStorage，可注入 storage 测试；读取内容最多 1024 字符，严格版本/字段/八数组/每组范围及唯一性，并拒绝重复 JSON 字段（含转义同名）。损坏时用完整默认组并提示。写入失败保留本页模板并提示，不崩溃。无非空字符串 identity 不读写未绑定 storage，只在内存中修改。已访问 identity 的模板和存储提示缓存在本组件内；临时未绑定 refresh、角色切换及写失败不使原角色内存偏好丢失，也不混用另一角色模板。销毁后缓存随组件释放；不实现跨标签实时偏好同步。同名同 type 重建角色的隔离局限沿快捷栏合同。

加载偏好仅恢复模板，不恢复当前选择/动作；首次新 entry 仍 all。identity 在相同 epoch/entry 中变化会撤销当前选择。root 最好在 ready=false 期间仍提供公开 identity；短暂未提供时当前显示未绑定模板，返回原 identity 恢复其内存模板，但同 entry 当前选择仍 none。

root 需传入适当 DOM 游戏范围并验证实际焦点；subset 移动必须显式接公共规划/发送边界，不可 fallback72 或直接循环旧单 actor HTTP。此子任务未修改 world-player/live-connection/navigation/play-shell/index/CONTRACTS/CURRENT/FEATURES/scripts/test.sh。

## 离线验证

产物仅 `var/t1030/`：

- `node tests/js/test_member_groups.js`：17 组。八默认、覆盖 1–4、组 8 与全选、全部 16 子集、空组、缺席、换代/失效、ready 生命周期、存储重建/角色及 origin/type 隔离、未绑定和读写异常、损坏与重复字段、Ctrl 范围/输入门禁、快照隔离、无网络，以及实际 GameplayUI.attack 使用 subset 和在 UI revision/成员换代后停止后续模拟请求。
- `node tests/js/test_member_selection_ui.js`：14 组旧 API/动态 all/输入/通知及无变化零 DOM 写回归；仅更新新帮助文案、已开放数字范围和允许 localStorage 的旧静态断言。
- `node tests/js/test_member_refresh_selection.js`：14 组既有同 entry 失效回归。
- `node tests/js/test_member_selection_attack.js`：7 组既有普通攻击派发回归。
- `node tests/js/test_selected_member_movement.js`：既有纯导航及 transport guards 回归。
- `git diff --check` 通过。

上述均 Node 合成 DOM/模拟 transport 离线验证。没有实服、HTTP、SQL、登录、服务、共享缓存操作。尚未验证正常浏览器实际 Ctrl+数字能否覆盖浏览器/操作系统保留快捷键；可见保存入口不依赖该行为。正常页面布局与移动集成待 root 验收；未宣称新组已真实移动/攻击。原死亡/完整重登入图/Windows 完整视觉语义仍为 T1027 未知项。
