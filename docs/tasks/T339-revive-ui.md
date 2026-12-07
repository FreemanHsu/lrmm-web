# T339 — 单只宠物复活报价与确认界面

基线 e148f34，独立工作树 `/Users/jun/.codex/worktrees/t339-revive-ui/lrmm-web`，分支 `codex/t339-revive-ui`。本任务仅完成接线阶段，不代表实服复活、实际收费或费用规则验证完成。

按用户最新重心，以正常操作入口、权威结果和必要恢复边界为交付单位，复用 T336/T337 原规则和确认模型，不重新开展区域研究或重复历史实服操作。没有登录、运行实服、读取凭据、操作 console、修改资产或共享缓存。

## 有限实现

只修改 `web/pet-revive-ui.js`、`web/index.html` 的 `pet-revive-window` 内部，新增本任务和 `tests/js/test_pet_revive_payment_ui.js`。原服务查询 open/close、原 onclick 和 T334 外层面板结构保持兼容。

- `snapshot.pet_revive_service` 保留原 `{service,pending,uncertain}`，可追加 `quotes`。每项 `{pocket_slot,source_generation,level,fee,price_profile,affordable}`，profile 必须非空字符串，fee 必须 u32 数值。无报价、错误报价、同槽重复报价或余额不足都不能选择或确认；零数值报价属于类型域合法，不表示实服存在免费许可。
- 选择绑定当前完整 `world.pets['1:n']` 行、generation/level、variant1、stats_current、当前七字段服务、完整 quote、金币和本地 epoch/stream/world。宠物快照与技能快照必须完整，角色存活、服务可用、共享操作空闲。源任意字段、服务、报价或金币改变即清预览并明示，不能用旧预览确认。
- 显示口袋源、名称、等级、服务器报价与当前金币。名称以 textContent 输出。取消预览零请求。发送只有 `POST /api/pets/revive/one`，body 精确 `{epoch,request_id,pocket_slot,expected_source,expected_service,expected_fee,expected_gold}`；expected_fee 仅回显校验，不计算或指定价格。
- 不更新宠物/金币，不根据宠物或金币单独变化宣称成功。当前结果只来自顶层 `snapshot.pet_revive_operation` 或 `pet_revive_operation.operation` SSE，合法状态只有 pending/confirmed/conflict/unconfirmed。收据完整身份必须匹配本地请求，旧请求与终态锁存，旧 epoch 不影响新上下文。
- HTTP 仅代表传输反馈，即使返回 confirmed 也不直接显示成功。无权威收据时正常返回或网络不明只 refresh 一次并保留锁，不自动重发。明确 serverRejected 且尚无任何权威收据时仅显示“网关未提交”并解除本地请求锁，不自造 rejected 操作。SSE 终态优先于迟到 HTTP；同 epoch 刷新不能解除未决锁。
- root 追加恢复合同：仅当前外层 epoch 的 snapshot 可接旧 epoch 终态且 `prior_session:true`，独立保存并显示“上次操作记录”。此历史不当当前 ACK、不阻止新选择、不覆盖当前 flight；SSE 中 prior_session 或旧 epoch 一律不接。未实现耐久 journal。
- 关闭服务或外层收起只隐藏界面，不能取消付款。付款收据/等待状态在服务窗口隐藏后仍通过既有服务状态文字显示。

## 对接与未验证范围

root 已确认此合同，负责 `live-connection.js` 两处加入 `pet_revive_operation` 白名单和公共测试入口。`world-player.js` 已将完整 snapshot 和通用 event 交给本 UI，无需本任务改公共 dispatcher。T340 负责后端适配、锁和报价来源；本工作树没有更改网关、live-connection 或 world-player。

当前正式后端尚无已证明可信报价，因而该入口实际只允许查询，付费关闭。本次测试报价 fee1024/gold5000、零费及所有操作收据均是明确合成离线输入，不能视为原费用证据或真实 9F/BE/A4。没有浏览器像素或实服验证；后续由 root 集成检查实际 SSE 白名单与服务端结果，费用/资金/真实恢复前置仍保留。

## 实际检查

- `node tests/js/test_pet_revive_payment_ui.js`：17 组通过。涵盖精确请求、全源前像、报价类型与重复、余额/服务/完整快照、取消、真实兄弟 UI 共享锁、HTTP 与 SSE 分工、终态优先、同 epoch 刷新/旧 epoch、旧请求隔离、历史只读、关闭窗口和零资产伪更新。
- `node tests/js/test_pet_revive_ui.js`：原服务查询 10 组通过。
- `node tests/js/test_play_shell.js`：六面板、原 handlers、隐藏与未决状态检查通过。
- `node --check web/pet-revive-ui.js`、`git diff --check` 通过。

这些为有限 Node 离线检查，DOM/网络/报价为测试替身；共享锁检查运行真实 GameplayUI、PetUI、ShopUI、NpcUI 和 InventoryTransferUI。没有重复全仓后端检查或任何已验实服资产实验。
