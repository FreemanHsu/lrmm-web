# T878 · 技能13有限实现

目标与接口：严格遵守CONTRACTS末尾T877–T879、T875研究和T876当前两级配置。共同基线为本任务创建提交；root提供独立worktree。必读CURRENT/CONTRACTS、research/t875-area-damage-scope、对应旧11/12/8实现及测试。已确认两级profile、95逐行伤害、99(0)随机失败、同代6E先于95；未验当前持有/成功失败真实样本/原表现。

独占修改：web/area-damage-ui.js、tests/js/test_area_damage_ui.js及本任务记录。禁止其它公共文件、实服/API/SQL/Chrome/凭据/进程/共享缓存操作；可读其它实现，不能覆盖root改动。输入原证/已冻契约，输出可审查提交、专项测试命令/结果、限制及必要var归档清单。缺依赖用契约/当前提交而不私造接口；需要改约定先消息root。

完成标准：玩家正常流程所需模块完整，相关失败/旧事件/重复/恢复隔离有有意义专项，已知failed不误恢复。交付仅待root验收，不能称实服完成。停止写入后给提交hash及所有独有产物。

## T878 实施与离线交付 · 2026-12-09

新增 `web/area-damage-ui.js`，固定13的两级profile（70/100 MP、6000/4500ms共享CD、距离8/范围4/持续0）。沿现已证11入口的连接/stream/请求/目标代际守卫，完整本人唯一已学等级才能选当前普通怪中心；预览取消零POST、确认只发送一次。当前等级变化撤销未发预览，已发送请求及回执仍按冻结等级解释。getProfile不调用共享gate；title及其余DOM均用textContent。

逐行严格消费服务器public字段kind/id/raw_result/value/target/death_observed/damage_applied，保留服务器顺序及不同伤害值、抵挡和未归属说明。仅已观察区域结果中kind4行1允许u16伤害、kind4行14允许0，其余value=null，非怪物14也是null；收到后续冲突总码时仍保留首份有效95数值（root明确澄清）。死亡观察不归因此技能；同代死亡不取消flight。UI不写world/HP/MP、不造名单、动画、死亡、经验或掉落。

`failed/raw_result0/failure_reason=random_failure`严格无MP/区域证据且结果为空，是已决随机失败：释放flight/busy、不refresh、不自动重发，文字明确无技能伤害/未扣MP且共享CD已开始。CD仍由host共享gate决定，不设到时自动许可。已有伤害后收到0/拒绝码的conflict保留伤害行与未决锁，文案不声称未生效。快照/旧epoch/旧stream/迟HTTP/重复终态不改写结果或重放。

验证：`node tests/js/test_area_damage_ui.js` 38项通过；覆盖两级正常预览、取消/单次POST、严格public失败及逐行形状、混合/空/未知/重复/非怪物/未归属行、同代死亡/对象换代、MP证据前后序、冲突保留、旧事件/迟HTTP/恢复隔离；`git diff --cached --check`通过。测试只在Node VM离线执行，无Chrome/真实服务器/API/SQL/凭据/进程/缓存操作。

修改仅本task、新UI和新测试。无独有var、无需额外归档产物。页面HTML/地图/快捷栏/共享CD接线和浏览器验收由root负责；当前持有、两级真实成功/随机失败/多目标/抵挡/死亡、实服拒绝/恢复及原表现均未由本任务验证，不能称完整验收。

### root 审查增量：未确认诊断行

修复真实core形状的 `status=unconfirmed/raw_result=1/area_observed=false`：混合未知行或重复身份导致整包未确认时，已知怪物行1保留u16或null，行14允许0或null；仅此诊断条件放宽值存在性，仍拒绝坏类型/越界/非零14。`damage_applied`继续必须有area_observed与绑定怪物，failed/rejected条件不变，pending携行必须已有area_observed。怪物行14的null明确显示“抵挡数值异常，未确认”，不显示虚假的零抵挡或伤害同步。

新增两项core形状合成回归（混合unknown/duplicate及bad14 null），同时检查坏类型、不当damage_applied、pending/confirmed/failed/rejected不被放宽。`node tests/js/test_area_damage_ui.js`现40项通过；`git diff --check`通过。无新增var，外部与浏览器边界不变。

### root 审查增量：中心与副目标编号边界

分离请求中心身份与95结果目标身份：中心选择/操作回执/POST仍限定0..1023；结果行绑定允许0..8191，规范key、resource和entry_generation检查保持一致，不改旧技能11。新增1024/8191合法可见副目标绑定、中心1024/8191拒绝、8192及畸形身份拒绝、同编号换代转历史展示的专项。`node tests/js/test_area_damage_ui.js`42项通过，`git diff --check`通过；无新增var或外部操作。
