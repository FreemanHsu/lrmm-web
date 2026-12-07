# T565 — 任务1领取与提交确认 UI

基线 `5d8d9d6`，隔离树 `/Users/jun/.codex/worktrees/t565/lrmm-web`，分支 `codex/t565-quest-action-ui`。只新增 `web/quest-action-ui.js`、`tests/js/test_quest_action_ui.js`、本文。复用 CURRENT、CONTRACTS 任务契约、T558/T562 与实际纯模型；只读 T564 会话交付 `86ecc33` 的公开字段及接线说明，没有修改会话。无实服、浏览器、API、SQL、共享源/缓存、配置或凭据操作。

## 行为与边界

`QuestActionUI(view)` 沿 `SkillLearningUI` 暴露 `busy`、`canPreview(dialog)`、`preview(dialog)`、`cancel()`、`confirm()`、`sync(state, generation)`、`event(event, generation)`、`clear()`、`paint()`。预览只复制候选；取消零 POST；确认只提交一次 `/api/quests/action`，body 恰为候选加 `crypto.randomUUID()` 的 `request_id`。

候选精确 `{epoch,npc_key,expected_resource:210,revision,action,expected:{quests,gold,inventory}}`。仅当前057、当前可见kind5/resource210、唯一6或12写选项、对应action、完整43与全部背包/装备及金币前态一致时开放。领取要求任务表无1，提交要求1=1；完整前态依现有inventory字段/槽位范围严格校验。预览冻结NPC对象与位置，身份/位置、菜单revision、任务/资产、epoch/stream/world/actor变化都会撤销草稿。距离、完整入图屏障及真实菜单来源仍由会话权威核验；UI不另造完整背包标志。

两动作均显示任务1「传说的序章」与三种普通物品名称/数量：354声音的起源、355声音的传播、356声音的消失。按当前权威pocket汇总，五附加字段全0才计入明确标注的“普通物品数量”；不将装备或修饰物品混为普通珠子，不据此裁决服务器 `GetItemCount` 搜索范围。进行中任务也在status持续显示当前数量、“待服务器核验”；没有收集百分比、预测掉落、虚构任务完成或金币奖励。缺珠可以确认提交，服务器 `rejected` 独立显示，完整原A7正文用textContent显示；原3000GP文字如出现在真实回复中予以保留，UI不补钱、不预测余额。

operation接受实际model.public()加epoch/npc_key/revision/write_started及可选prior_session。严格验证结构和数值、当前意图、任务42目标及对话结构；不在前端复制Lua成功/拒绝文字profile，原文语义/真实消息归属由T562/T564裁决。部分日志会单列观察，不能冒充完整操作确认。HTTP响应本身不充当收据，SSE/当前snapshot终态优先于迟HTTP；终态不回退为pending或另一终态。无收据/结果未知最多一次 `live.refresh()`，不重发；当前refresh失败保锁，迟到失败不能覆盖新快照。

clear/同epoch未完整快照不能清掉未决请求；同epoch新stream保持关联等待当前可信收据。epoch/map/actor变化隔离旧请求与迟HTTP，SSE按stream/epoch/id隔离；同请求revision/完整expected不符不能替换。`prior_session`只显示封存旧收据，不回填旧确认；显式同意图封存历史可解除旧UI请求锁，让会话提供的新菜单正常使用，即使入图保留epoch。历史角色归属由T564验证，因为公开收据不包含私有角色身份。history与新current结果分开保留。

## root 接线

1. 加载脚本并创建 `window.questActionUI = new QuestActionUI(view)`。提供 `quest-action-preview` 容器、`quest-action-details` 文本、`quest-action-confirm`/`quest-action-cancel` 按钮和独立可见的 `quest-action-status`。preview容器在无草稿时隐藏；status应放容器外，以保留进行中数量和提交收据。
2. `view.questActionGate()` 返回空串放行，其它字符串为玩家门禁原因；缺失或其它类型fail closed。门禁只聚合其它UI/世界忙态，不能反读本模块busy形成递归。其它写动作/移动/战斗入口应读取本模块busy（包括草稿和未决结果）。
3. 正常NPC210菜单6/12按钮用 `canPreview(d)` 判定，点击直接调用 `preview(d)`；与学习按钮相同，在通用NpcUI.run设置busy前进入预览，避免自己锁住自己。1–5沿已有NPC读通路；6/12不得落入 `/api/npc/select`。打开对应面板由root负责。
4. snapshot顶层 `quest_action={candidate,operation}`；SSE同名事件的 `state` 为该对象。把正常phase/ready/npc_session/任务事件转交模块；正常world归约（GameplayUI）先于本模块event/paint，使任务/背包/金币变化使用真实新值并即时撤销旧草稿。模块不修改world。sync应与其它UI共享当前state.world对象。
5. NPC或面板关闭先取消尚未提交草稿，已发送任务收据/锁继续保留；不要把关闭映射为放弃任务、取消服务器请求或choice0。断线clear、恢复sync沿正常LiveConnection生命周期，不自动重发。

## 专项验证

`node tests/js/test_quest_action_ui.js`：13组全部通过，纯Node/fakeDOM，实际加载LiveConnection恢复实现但mock发送/打开流。覆盖两个入口、普通多堆数量、取消零POST/无world修改、缺珠拒绝、共享锁、防HTML注入、畸形candidate/receipt、旧菜单/位置/世界/连接隔离、迟HTTP与稳定终态、一次refresh无重发、部分日志、同epoch清理保锁、prior_session、恢复失败与迟读失败。

兼容定向：`node tests/js/test_skill_learning_ui.js` 19组、`node tests/js/test_quest_state_ui.js`、`node tests/js/test_npc_ui.js` 均通过。`git diff --check`通过。未运行全默认回归，专项不依赖生成缓存；未将隔离树缓存缺失判为回归。

本交付未验证正常HTML布局/按钮接线、真实原服领取/提交、隐藏switch、三珠随机获取、真实恢复/保存。上述由root把地图、真实操作、权威结果及相关异常收束为可玩里程碑；本模块交付不等于完整任务验收。

## 收束与里程碑清理

root审查后的增量：任务1日志展示不再依赖operation/history。完整43里无1显示“未领取（以当前任务日志为准）”，1显示进行中和三珠数量，2显示“已完成（以当前任务日志为准）”，其它合法状态显示尚无法识别；未完整/畸形日志只显示等待同步。当前日志与旧操作收据分开，重启后无收据也能显示已完成，但不能补旧ACK或确认隐藏switch。新增无收据五种状态、未完整/畸形隔离和同epoch新stream恢复覆盖；更新后的专项共14组通过。不扩大通用任务面板范围。

必要源码/复现测试全部在本次三个文件内，无独有必要var产物。临时构建文件只用于工作树写权限落盘，不是复现依赖。提交后停工；root按用户每里程碑清理要求，核成果验收集成（含补丁等价或实际记录）、无未保存成果与活跃使用后清理该树和临时任务分支，不影响main/主集成分支/用户分支，不对外推送。
