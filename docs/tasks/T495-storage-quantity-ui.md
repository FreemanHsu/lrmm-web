# T495 仓库存取数量入口

2026-12-08；工作树 `/Users/jun/.codex/worktrees/t495/lrmm-web`，分支 `codex/t495-storage-quantity-ui`，基线 `54f9cee0f469dcd0c2445cc35c67fb9276f351a9`。仅修改 `web/storage-ui.js`、`tests/js/test_storage_ui.js` 及本记录。离线入口交付，不代表任何新物品已在生产开放。

## 玩家交互与公共接口

正常仓库面板的存入／取回先创建预览；模块在既有确认区、确认按钮前创建带 label 的数量输入与状态提示，不改 index.html。默认明确为 1 件，可编辑为源数量范围内的十进制整数；空值、非整数、越界以及目的地不能容纳时给出提示并禁止确认。取消零请求，编辑零请求且不修改 world；确认只生成一个新 request_id，沿原 `/api/storage/item` 提交一次。提交后不能取消或重发已发操作，未知只读取权威状态。

复用 T459 已确认的原多数量窗口与确认后才发包语义；现有证据未确定原控件默认值，因此使用明确默认 1，不宣称原像素或默认值等同。未继续扩大客户端研究。

`candidate(kind, slot, quantity=1)` 保持原返回请求 body 形状，并递归冻结深拷贝的完整源记录和 quantity。POST 字段仍仅 epoch/request_id/session_id/generation/revision/direction/source_slot/quantity/expected_source，不发送预测目标、stack_limit 或前像 context。预览独立 `choice.context` 冻结 epoch、地图、NPC、session/generation、closed/uncertain/pending、完整仓库状态（目录及详情）、完整背包和可信 capabilities；编辑与确认前重验，paint 时发现变化也撤销。完整刷新总是撤销预览；旧 epoch 事件不覆盖当前状态；相同目录及 revision 的重复 SSE 保留选择，避免仅因本地 version 计数变化取消。

原 item_ids 资格门禁保留。可选 `storage_capabilities[resource].stack_limits` 为物品 ID 到严格整数 1..65535 的对象；只有该可信 capability 中存在有效 limit 才开启普通堆叠路径，缺失时保持原单件且目的无同 ID 的行为。代码没有硬编码 8115 已可用，测试中的 8115 仅为合成 fixture。具体物品可存、普通类型及无特殊时效等资格由 root 后续后端 profile 保证，网页目录和物品名不推导资格。

## 容量与资产约束

复用 T460/T490 原服务端证据及已集成纯模型：源和目的全部同 ID 记录必须零附加、零协同、零时效，count 不得超过可信 limit；包括容量外同 ID 记录也保守验证。按槽升序选择首个能容纳整次数量的同 ID 堆，否则首空；不拆到多个堆，不将容量外槽作为目标。取回背包占满 80 格即拒绝，即使有可合堆。仓库源必须在当前容量内；目录和完整详情必须一一对应。

目的选择仅判断可行性，不在网页写入预测后像，也不新增请求目标字段。所有源、其他背包及仓库资产均冻结到前像，变化后需重新选择；实际双域确认仍由后端模型和权威 SSE 决定。原 5904 单件、500000 GP 购买、刷新恢复管理员选择以及“当前容量已同步”文案保持。

## 验证和边界

- `node tests/js/test_storage_ui.js` 通过：默认／合法部分及整堆数量、非法输入禁确认、编辑和取消零 POST／零 world 变化、两方向确认一次且协议字段无扩张；满仓合堆、跳过不足堆、首空回退、禁止拆堆、容量外堆、非普通／超限／缺 capability、摘要和详情不一致、满背包拒绝；冻结完整前像、数量修改、同 revision SSE 保留／新 revision 撤销、刷新与 epoch 失效、旧 HTTP/SSE 不覆盖新请求、未知只刷新且不重发；原单件、购买500000及容量文案回归。
- `node tests/js/test_play_shell.js` 通过，现有八面板本地交互回归无游戏请求。
- `git diff --check` 通过。未重跑全 Python，生产 Python 未修改。

未做网络、浏览器实服、API、SQL、credentials/cache、进程或 gateway 操作。后端 stack_limit 资格／会话接入、正常玩家真实存取及恢复验证由 root 集成后独占执行；不能以数量按钮或离线测试作为全部支持或实服完成证明。

所有独有成果均在本任务三个跟踪文件，无仅留在 var 或临时目录的必要材料。提交后停写；root 在该里程碑验收集成后核对 cherry-pick 补丁等价或实际集成记录、无未提交／未保存成果，再清理任务 worktree 和临时分支，保留活跃任务及主集成分支。
