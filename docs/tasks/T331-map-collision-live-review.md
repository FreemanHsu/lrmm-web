# T331 — 真实移动与恢复验收脚本独立快审

2026-12-07；基线 `5b56277`。只离线审查 T330 harness、当前接口及 T329 工作树的接线实现；无 HTTP、登录、游戏请求、SQL、SSH、凭据、journal 或服务进程操作。遵循用户追加指示，以四图可玩闭环为交付单位，复用已审核原证据，不展开新资源研究或历史 blob 复验。

审查目标为 `tests/browser/test_map_collision_live.py`，重点是专用 slot1 正常选角、移动 actors、画布坐标、一次 POST 预算、刷新与恢复、资产比较、失败清理及来源证明。以下行号均指基线脚本。只新增本记录，生产和主脚本由 root 修改。

## 需要修正的验收时序

1. **恢复只等后端，未等浏览器新入口（246–251）。** 自动恢复分支只等 API 的 ready，紧接着 `matching_view()`；SSE 排队及 `hydrateLive` 的异步头像加载尚未完成时，浏览器可以仍持旧投影或未 ready。这会把正常恢复误报为投影不一致。正常 `choose_character` 会复用已选角色直接入图，所以自动分支是实际应覆盖的主要路径。最小修改：保存本次恢复 snapshot，等待浏览器 ready、epoch 和 map_collision 的 entry_generation/revision 对应该 snapshot，再有界核对当前完整投影。`matching_view()` 返回的 sim.cell 目前未被断言；在静止初始/刷新/恢复检查中核对服务器 entry 的坐标，才覆盖玩家真实显示位置。

2. **受阻测试比较所有收发包计数（231–236）。** `packet_counts` 包含 `zone:recv:*`；正常 NPC 或其他异步收包也会触发 “unexpectedly sent” 失败，虽然根本没有发移动。最小修改：只核 `zone:send:114` 无增长，并保留当前 POST allowlist（blocked 阶段本来没有可发送 POST）。若要核别的主动操作，显式比较相关 send 项，不能将 recv 混入。离线构造 receive-only 增量已复现该逻辑误判。

3. **刷新前后无条件完整投影全等（239–242）也有同类竞态。** 真正收到 EE/NPC 时 revision 可正常推进，不能只因发生在 reload 区间就归因为刷新累加。最小处理：若身份/revision 未变，核完整投影全等；若有真实更新，则等网页收敛到最新权威投影并如实记录更新。不得为了凑“同 revision”结果反复断线或重放移动。

## 画布坐标的最小修正

`click_cell()`（151–153）直接将 `worldPreview.screen()` 的画布内部像素传给 Playwright CSS position。`index.html` 的 canvas 宽度为 100%，stage 两侧各有 1px 边框；1440 viewport 下画布 CSS 宽度为 1278，内部宽度为 1280。当前约 0.9984 的缩放通常仍落在同一格中心，但代码没有保持坐标同义，换布局后可能点击错误格。按已有 `test_live_browser.py` 和 `test_pet_revive_read_live.py` 的模式，分别乘 `rect.width/canvas.width` 与 `rect.height/canvas.height`，并确认目标在可见画布内。无需改变游戏 API 或寻路。

## 已确认与范围限制

- 正常 UI login 使用 `{select_character:true}`；slot1/name/type 先校验，再通过 radio 和“进入游戏”提交，与 CharacterSelectionUI 的 epoch/selection_id/name 合同一致。创建模板不会因仅显示选角窗口而自动 POST。
- 无 active pet 的主人移动真实结构为 `{epoch,actors:[{slot:0,generation,target:[x,y]}]}`。LiveConnection 的 ownerRevision 分支与 guard 一致；`latest` 是数组，generation 来自当前主人动作；没有将实体数组 index 当 slot。
- 两次移动的每阶段一次 POST 预算、固定回环 origin、路径/body 校验和 blocked/refresh 阶段禁止 POST 均有效。实际选择完成后 `_selected_character` 会用于恢复，不必强制重选；确有 selecting 才走正常 UI。没有自动重发移动或 asset 操作。
- 资产比较保留金币、完整背包/装备字段（除 duration）、宠物 storage/slot/完整 record_hex；不比较会随新入口变化的 generation/hash。离线检查确认 duration 单独变化允许、数量变化拒绝、输入未被修改。这是本次初始状态与随后状态的比较，不声称重新验证历史奖励、交换或 SQL 存档。
- 失败 finally 只向固定回环网关发 logout，受已声明的 sole-root lease、初始 offline、推进后的 epoch 及当前角色名约束；没有第二次登录、移动、奖励或宠物操作。该实现依赖 root 在整个操作窗口保持唯一持有者，并不提供多操作者并发租约；本次既定权限模型下无需新增租约系统。
- 源指纹覆盖 gateway Python、顶层 web JS/HTML、地图 world-data/world JSON 和 manifest 等，冻结检查前后比较。`--loaded-source-digest` 是 root 对实际加载来源的外部 attestation，脚本本身没有从进程证明 loaded 字节；由 root 独立确认/重启冻结版本符合当前分工。`static_response_sha256` 目前只采集响应 SHA，未与本地 source 自动映射比较；不能将其描述为已完成 served-bytes 校验。若要声明该结论，只比较本次实际响应与对应已冻结文件即可，不增加全历史复验链。

## 离线验证与交付

已解析 harness AST；仅提取导入和 require/assets 函数执行离线断言，验证 duration 例外、数量保护、输入不变，构造 receive-only 计数变化并核 CSS 比例。没有运行 `main()`、指纹模式或任何实服场景（本隔离工作树未安装共享资源缓存）。脚本尚不能据此声称实服通过。关键发现已先行发 root，后续由 root 做最小修改并完成冻结版本下的实际移动/恢复闭环。

## root修正
已按审查修改T330：CSS坐标换算；受阻仅比send114；matching_view有界等待浏览器ready/epoch/完整projection；恢复核浏览器坐标；刷新仅同revision要求全等，推进须有相关实际6A/EE收包且同entry不回滚。响应SHA现在与本次冻结手写源或资产manifest映射比较，未知静态响应仍只记录。没有增加游戏动作或重复已有验证。
