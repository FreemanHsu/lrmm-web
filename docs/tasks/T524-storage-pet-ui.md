# T524 正常仓库宠物单只存取入口

2026-12-08。独立树 `/Users/jun/.codex/worktrees/t524/lrmm-web`，分支 `codex/t524-storage-pet-ui`，base `af17766`。仅修改 `web/storage-ui.js`，新增宠物 JS 专项和本文。根接线、HTML、公共资产 gate 未修改；无实服、Chrome、API、SQL、账号、缓存或旧项目写入。

## 玩家入口与契约

复用正常地图仓库管理员窗口和明确打开仓库动作，新增本地物品/宠物 tab。`storage-tab-pets` / `storage-pets`，其下 `storage-pet-deposit` / `storage-pet-stored`，动作按钮有 `data-action=pet-deposit|pet-withdraw|pet-detail` 和 `data-slot`。口袋来源显示槽/名字/等级及属性；仓库展示真实摘要，显式查看或刷新详情。选择一只后使用已有确认/取消区，宠物没有数量输入；本地切 tab、选择和取消零请求，确认仅一个 UUID/POST。

仅可信 capability `pet_transfer===true` / `pet_ids`、完整宠物/技能/任务快照、已同步 SP/资产与当前完整仓库上下文、无装备原文和公开字段允许经济预览。未知资源仍显示，明确暂不支持存取，其仓库详情可读。variant1、低等级不套召唤/复活资格。源来自 `world.pets['1:'+slot].record_hex`，必须与同地址 origin 相同；缺原文或地址已变不能回退使用 origin 伪造新原文。保留全部 120B，包括 92..99。

详情 POST `/api/storage/pet_detail` 严格回显当前完整摘要 `expected`，保留 raw53/raw54，不从详情反造目录。经济 POST `/api/storage/pet` 精确 epoch/request_id/session_id/generation/revision/direction/source_slot/expected_source；存入 expected_source 仅 record_hex/generation/projection_revision，取回仅 record_hex/raw_hash。无数量、目标槽、serial 或客户端 profile。源、目录、版本、连接、NPC、完整资产/任务完成标记/SP上下文变化撤销尚未发送的预览。库内详情先校当前摘要已证字段；新目录后仍需显式读取新的详情。

宠物收据要求 kind、当前 epoch/session/generation/NPC 与请求 revision/direction/source_slot/原文匹配；confirmed 需 source_observed/destination_observed 均 true。提示“宠物存取已确认，请重新打开仓库读取当前状态”，旧完整目录不得直接再用，不自动 POST 新08/详情或任何经济操作。2/3/4/5/6原拒绝范围保留，06不称死亡。单证/未知保持阻塞，缺失快照收据不能解锁，重入 prior_session 仅历史，不补 ACK。

T515保护扩展到物品/扩容/金币/宠物全部类型：快照中本标签 A 完成后，另一标签当前 pending B 优先并保持共享 busy；迟 A 终态/HTTP不能覆盖 B。已观察到 pending 后，HTTP serverRejected 不能解除等待；旧连接代、epoch、仓库 session/generation 的 HTTP 和旧事件隔离。当前 item/gold/purchase UI 和数量输入保持原路。

## 验证

以下均离线合成测试，不代表真实服务器、恢复或保存已验收：

- `node tests/js/test_storage_pet_ui.js`：正常窗口 tab 和按钮点击，存入/取回精确 payload、取消零 UUID/POST、variant1/等级1可预览、原文保留、未知资源可读但不可存取、详情读/刷新/旧HTTP、各上下文变化撤销、单证未知及 prior_session、原拒绝2..6、宠物 A 完成和四种经济 B pending、旧epoch/session/generation/HTTP隔离。
- `node tests/js/test_storage_ui.js`：既有普通物品、堆叠数量、取消、容量、购买与恢复回归。
- `node tests/js/test_storage_gold_ui.js`：既有金币/MAX/原拒绝、双域收据、T515两标签以及旧流保护回归。
- `node tests/js/test_play_shell.js`：正常页面入口壳回归。
- `git diff --check`。

## 未验边界与交付安排

root独占接入 live-connection/standalone/API/provider/shared gate、默认回归及正常 Chrome/真实服务器动作，后续须核真实 F807/91/67、目录详情、正常刷新/重连及必要单证恢复与所选保存。本文不宣称全部原版宠物类型、Windows视觉、全拒绝实服或 SQL 保存完成。复用已可靠的地图/移动证据，不为低风险路径重开资料研究。

交付 commit 后停止写入；由 root 在最近验收里程碑核已停用、成果实际集成、无独有未保存/var产物，再统一归档并清理任务树和临时分支。此树无自有运行服务或实服证据，不自行删除分支，不推送或改写历史。


## 根复核追加：跨窗口换代的完整快照历史恢复

root极窄复现：本标签 A 的终态 SSE 丢失，另一标签完成 A 后重开同 NPC（新 session_id/generation），再发 B；完整快照虽然含 A confirmed，原收据当前窗口检查会将 A 拒绝，留下旧 flight 阻塞 B。追加仅对 `sync` 找到的原 flight confirmed 历史开放恢复：保留并核原请求 epoch/session/generation/revision/NPC、kind/request_id、方向及精确源/金币前像，且两域标志真实完整，才结束旧等待并接纳新窗口当前 B。SSE不获得此例外；缺失、单证、未明、错误 metadata/原文/金额仍不能解除旧保护，迟 A HTTP/SSE 不影响 B。flight 新增冻结原 NPC 身份，不依赖新窗口补造。

新增四组宠物/金币 A→宠物/金币 B 窄回归：同NPC新 generation/session、原 A 的旧SSE先拒绝、缺历史及多种错字段/单证逐一拒绝、精确历史接纳 B、B当前终态解除 busy、全程只原1次POST。四项既有相关 JS 与 diff-check 再次通过；无新实服操作。


### 明确拒绝历史的同路径补齐

第二次根复核补齐 A=明确 rejected 的相同窗口换代场景。只有原 flight 的完整身份/意图匹配、pet 原码 2..6 或 gold 原码 2/3/4/9、对应两个 observed 字段严格 false，才允许完整 snapshot 结束旧 A 并接纳新窗口 B。未知码、字符串码、缺字段、单证 rejected、unconfirmed/conflict均不获得此例外；SSE未放宽。新增宠物/金币各一条 rejected A→新代 pending B→B拒绝终态解锁，并逐一覆盖上述负例及旧SSE/迟HTTP。四项相关 JS 和 diff-check 全通过，限定三文件，提交后停写。
