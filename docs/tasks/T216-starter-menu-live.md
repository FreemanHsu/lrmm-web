# T216 · 新角色 NPC383 正常菜单验收工具

2026-12-07，分派共同基线 a0733cf。**工具准备与离线 mock 已完成；本任务没有实服验收。** 仅修改 `tests/browser/test_starter_menu_live.py`、`tests/unit/test_starter_menu_harness.py` 与本文。没有真实 HTTP、Chrome、console、SQL、配置读取、Git、进程操作、缓存读写或首次创建/首次入图操作。T213 仓库内固定归档的只读结构解析不执行 Lua，不读取旧源目录。

## 固定主线与授权

root 在生产改动全部集成、加载并冻结之后独占执行。只允许现有新角色 slot1/name1707120701/type0/level1，实际 map130/(134,157)、gold0、空背包/装备/宠物/技能；完整宠物/技能快照、技能点0。旧 slot0 完整公开02行必须与固定 T186 摘要一致，不选择或直接操作旧角色。本轮不调用 T193 或 T212 的 main，不会先运行被动重登再二次登录。

正常页面流程只有一轮：

1. `#character-login` → 实际02 → 正常单选 slot1 → confirmButton → 唯一06。
2. 实际 kind5/resource383、唯一当前实体 `5:<0..63>`，cell=(134,151)。本人当前 latest 的 cell 与 target 均为(134,157)、position_valid=true、无位置污染、无移动/战斗/资产意图，HP>0。距离六格，明确在16格内；不靠时间推断到达。
3. 正常 `#npc-list.select_option(实际key)`，一次 `#npc-open`。不依赖下拉名称文本，root 的正常名称改动兼容。
4. 等实际 A7 对应当前 NPC index/resource/request_id/revision；两项 ID `[0,2]`、原文和编码有效标记逐项对照 T213 归档 Lua 的 PC11/13 常量。正文仅验证通过后保存；不记录未知菜单或其它玩家信息。
5. 正常网页原文换行显示、完整唯一选项2 disabled、close可用；截图只取 `#npc-dialog`。不截世界、全页或账户列表，不点击选项2。
6. 一次正常 `#npc-close`，确认 state dialog/pending 均空、uncertain=false、网页隐藏；A6发送计数仍为1，A7接收计数仍为1。关闭不发游戏取消包。
7. 再核实际固定空资产/地图/坐标及前后资产摘要一致，正常 `#live-disconnect`，完整关闭本轮 login/manager/zone，offline epoch+1/retry0，正常断开文案。

不提供第二次打开参数；本工具只验一次正常打开关闭。禁止 NPC select/reward、move/attack/pickup/summon、资产/技能/商店、resync、创建、SQL、补发或自动重登。退出是关闭自己的整轮会话，不是撤回已经发出的 choice1。

## 复用、门禁与证据

通过惰性 import 复用 T212 的离线门禁、固定历史锚与新角快照、T193 Once/route 的基本规则及同 epoch cleanup；不复制旧创建/初始化流程。T212 的 T186/T193/T200 字节 pin 与固定资产摘要继续有效，均是历史证据，不是当前 SQL。原菜单只用 T213 `load_archive` 与有界 LuaReader，独立固定归档和语义核验后读取菜单常量，不走 full-source 分支。

执行要求 `--exclusive-root-lease`、`--allow-starter-menu`、40位 `--source-commit`、`--loaded-source-digest`、显式 `--expected-offline-epoch` 和新的 var 子目录输出。digest-only 不接受执行参数，不调用 Git/网络。运行时冻结所有 T212 已覆盖源/导出资源，并加入本工具、T213 验证器与归档；每个 POST 前及结束核源码/HEAD稳定。root负责自有进程/PID/实际加载版本证明，传参不是自动进程身份检测，工具不重启或探测进程。

第一网络动作固定无代理/无重定向 GET state。已有会话或未知离线身份立即拒绝，零 POST、零 Chrome、零清理。离线非零 epoch 沿用 T212 完整 prior close 门禁；重启初始 offline1/last_close null 仅接受 T212 已严格证明的完整固定创建 journal **公开水位**，不读取 journal 文件，也不把任意 null close 解释为安全。root须传当次实际预期epoch。

所有 browser 请求受固定 origin/方法/path/stage/body/owner allowlist 限制；只允既有静态与 config/state/events GET，WebSocket拒绝。正常 POST 精确序列为 login/select/npc-open/npc-close/logout。login/select/open/menu-close各一次，logout/cancel共享一次预算，转发前消费，结果不明仍不能重试。NPC body 严格字段类型和集合：open只有epoch/request_id/npc_key/expected_resource，不允许 choice/revision/额外字段；close仅同epoch与当前request_id。任何 select 都拒绝。

包计数复用被动审计前，先独立约束唯一新增 `zone:send:166` 与 `zone:receive:167`：`0 <= received <= sent <= 1`，打开前上限0。然后仅在纯校验投影内去掉这两个已审核计数，让 T212 检查其余完整被动流量；报告快照恢复实际计数，绝不把经过删减的计数当成实服原观察。所有其它 Zone动作仍拒绝。唯一A6 choice1的认定结合固定正常open接口与冻结生产编码语义，未抓取认证包或虚构原始wire字节。

资源验证复用 T212 的当前renderer读取：真实实体映射至 `npc:383` → `np028` → `npc/383.png`、固定profile、实际HTTP200资源及可见绘制frame。解出的隔离frame只在内存验证，不另存PNG；本工具交付截图只有菜单。静态资源响应SHA与源码清单在结束复核。真实浏览器 SSE GET/200也是成功必要条件。

报告包含当前公开资产前后态、固定旧02摘要、菜单A7原文/选项/编码、网页disabled和本地close证据、请求/响应路径与状态、包计数、菜单截图hash、源/资源稳定及完整关闭证据。未知异常仅固定错误类型，不输出token、配置、serial、原state、raw02、外部异常正文或其它玩家。源清单start+结束稳定布尔供root逐项复算；不另复制end相同映射。

## 失败处理与限制

任何未知菜单、缺A7、源变化、额外动作、资产/地图变化、网页错误、策略/实体或位置不符均失败。没有再次打开/选择/登录/恢复发包。若已取得自己的登录责任，waiting只同identity cancel，online只正常logout；cleanup读取token前后重核epoch/retry。所有权变化或恢复成新epoch时不关闭新会话，标root_action_required。正常退出已消费共享close预算后发生错误也不再发送logout。

A7只证明本次正常菜单已收到，不证明choice2奖励、任务、复活、传送或存档。choice1会写Lua全局name/req；空资产未变不等于零内存副作用。VM实时绑定、多人/运行中覆盖、Windows视觉对照、真实超时/中断/拒绝、奖励/复活仍未验证，也不是本次工具准备要执行的内容。

## 实际完成的离线验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_starter_menu_harness.py -v
```

20项 mock 单测通过，涵盖惰性导入、缺授权/digest-only、仅仓库归档原菜单、精确allowlist、额外choice拒绝、单次预算、目标身份/位置/空资产/HP/策略、A6/A7及其它动作预算、原菜单/编码/当前请求、UI禁用、正常五POST、fresh watermark、已有会话零操作、无A7/未知菜单/异常资产清理、重复open零转发、lobby仅cancel、owner/epoch变化不清理、close额外A6失败。完整main只在内存HTTP/Chrome mock运行；mock截图字节不是实际图像证据。旧工具main未调用。

## root 未来执行模板（本任务未执行）

```sh
python3 -B tests/browser/test_starter_menu_live.py --print-source-digest
python3 -B tests/browser/test_starter_menu_live.py \
  --exclusive-root-lease --allow-starter-menu \
  --source-commit <统一冻结的完整40位commit> \
  --loaded-source-digest <root核实加载并冻结的上述digest> \
  --expected-offline-epoch <当次实际离线epoch> \
  --output var/t216-starter-menu-live-01
```

完成交付后停写，由root审查、冻结并决定实际执行；此文不是运行授权，也不把离线mock计为实服结果。

### root 集成追加（T218，真实执行前）
本工具在统一冻结前追加对新只读投影的核验：真实43接收计数必须1、quests完整且为空；66称号要求有效u16并记录，不预设名称或奖励状态。菜单前后称号相同，浏览器gameplay.world与后台任务完整标记/称号一致。21mock通过；此扩展不新增POST、不选择奖励、不把空43称作任务流程验收。实际执行仍待root。
