# T845 · 反击术表现与公共接线有限独审

2026-12-09。任务基线 `ab51f110`；审查期间 root 继续集成，后续观察 HEAD 为 `eaa10a7411e5a27cbf06ae2dec135c495fccda29`。本审查以所读文件及下列哈希为准，不把并发提交后的 HEAD 当成冻结初始输入。已读 CURRENT、CONTRACTS、T842 任务及相关生产事件/绘制路径。

范围为 `counter-presentation.js` 及 root 的 world-player/index/build_preview/test.sh 接线；未联网、API、Chrome、游戏、配置、生成共享缓存或修改生产文件。初始仅写本记录及 `var/t845-review`；发现旧测试依赖遗漏后，root 明确追加授权两份 VM fixture 的 `counter:null` 修正，详情见下。未创建工作树或提交。原始源研究和真实 T841 实服样本复用既有结论，本审查没有重新取得实服证据。

## 产品发现与修正

初读接线存在一个有限生命周期缺口：死亡事件只调用 `cancelSkillPose()`；完整 `counter.reset(healContext)` 位于 `actorDraw`。因此死亡后要等待下一次 requestAnimationFrame 才清视觉和声音；后台页面停止/节流绘制时，旧声音仍可能播放。这是静态路径发现，未声称曾在真实浏览器重现。

root 已在 GameplayUI 权威投影后加入 `if(liveWorld?.player.hp===0)counter?.reset(healContext)`，保留绘制兜底。独审探针 `node var/t845-review/death-event-probe.js` 使用实际 presenter、实际 ef270 包和提取的实际 `liveEvent`，只替代 DOM/音频与最小权威投影。`entity_state/status1` 和 `vitals/HP0` 两路径均在没有 render 的条件下得到 `current=null`、`sounds.size=0`、`pause=1`，exit0。探针执行时 root 修正已落盘，未伪造修正前失败运行。

## 独立检查结论

- 当前事件：公共 dispatch 先过滤旧 epoch/stream，且要求 ready、同 world/context epoch/generation、非快照终态 ID；presenter 再核同一 context、同 epoch、self_effect/3/lv5/self/confirmed/raw1、三观察证据、50MP/effect3及唯一请求 ID。HTTP 收据或单独45/66不调用 observe。
- 历史与快照：hydrate 只 reset，终态 ID 加入 seen；同 context reset 保持去重，换会话后旧 context/epoch 被拒。未将历史重建当新施放。
- 动作与移动：仅 type0 使用原 action3/direction0 的20步750ms姿态；其他角色不套该动作。本人移动更新及非待机绘制取消 pose，特效继续跟随当前角色坐标。反击特效自身不预测MP、效果持续时间或反伤。
- 清理：hydrate、非online phase、切图 reset、主动退出及 pagehide 均 reset；死亡现有事件即时清理与绘制兜底。上下文重置停止异步/已播放声音；未开始声音过视觉期限会清理，已正常开始者可自然结束。
- 绘制：counter.draw 位于角色 Y 排序队列的 avatar.draw 后，与既有 pass1 附身表现位置一致；不进入地面 pass4。实包67 tick边界、1650ms完成归零帧和1675ms清理已由现有专项通过。
- 声音与资源：正常设置共享用户开关与音量，构造默认关闭，无开关回放。index 在 world-player 前载入独立资产/类；build_preview 接独立 builder；test.sh 增加模块专项。web实包及WAV hash与T842任务相同。

## 命令与真实结果

- `node tests/js/test_counter_presentation.js web/counter/counter-assets.js`：exit0，8组，包括17原帧及完成帧。
- `node tests/js/test_self_evasion_presentation.js`：exit0，23组。
- `node tests/js/test_skill_effect_transport.js`：exit0。
- `node --check web/world-player.js`：exit0。
- `node var/t845-review/death-event-probe.js`：exit0，两条死亡事件即时清理路径。
- `node tests/js/test_monster_stun_integration.js`：首轮前5组通过后 pagehide 报 `ReferenceError: counter is not defined`；root 为提取生产函数的 VM globals 补 `counter:null` 后复跑 exit0，6组。
- `node tests/js/test_growth_hud.js`：首轮 hydrateLive 报同类 `counter is not defined`。
- `node tests/js/test_pet_ui_review.js`：首轮12/15；两组明确同类 ReferenceError，另一恢复计数0与期望1不符。

root 随后明确授权本审查仅为 `tests/js/test_growth_hud.js`、`tests/js/test_pet_ui_review.js` 的 VM globals 加入 `counter:null`。已完成这两处单行更改，没有改断言或生产实现。复跑 growth HUD 通过，pet UI 15/15通过；复跑死亡探针仍两路径通过。日志分别保留 `var/t845-review/growth-hud.log`、`pet-ui-review.log`、`death-event-probe.log`。三个首轮失败保留在本记录，不因修正抹去。

这些旧 VM fixture 缺依赖的问题与真实页面产品问题分开记录；生产页面已有 const counter。没有将首轮失败说成一次完整默认套件通过。

## 审查文件指纹

修正死亡即时清理后的观察值：

| 文件 | SHA256 |
| --- | --- |
| web/counter-presentation.js | 093813184490f0d610d143a60fe2c5852a81beacb3893de5da602cfe6dd8c995 |
| web/world-player.js | 73204be7be58fb74fa99f8cec5deade7e25a94b65db30cf6c7cc7d763f6ae5f1 |
| web/index.html | 3761857112e91637aed14f5c768977045bc1802b32c342e0b8fbbae6934f3829 |
| tools/build_preview.py | 12ec1345893e9d74c2f93e44ad1b5c60bd70db0ade12411d936070d7afe7c871 |
| scripts/test.sh | 4ff6f9589f1571c100c45334458a511b4ffda8f61398b8b75d296f48e7c360ab |
| web/counter/counter-assets.js | 4032a35206c43473a0b7bb9426d7694fc40b8135808f1fc19a0f6fab1cd32894 |
| web/counter/0091.wav | a0e406217a6262ea9742c0399ce480fc2f9b4bc14a2b70a2e2d54821f14b75b7 |

## 未验边界

修正后本次有限独审通过，未留下本范围已确认未修复缺陷。未执行正常浏览器、音频设备/浏览器播放策略、Windows逐帧对照、实服拒绝/断线切点、真实受击反伤、低等级/其他角色动作、非零99数值表现、全部经济回归或全量默认测试。有限通过只覆盖本次实现与接线的静态/Node范围，不代表完整反击术或整项目验收；最终正常页、真实资产与里程碑验收仍由root负责。交付即停止写入。
