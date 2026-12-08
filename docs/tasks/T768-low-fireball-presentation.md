# T768 · low-fireball-presentation

目标：以T766已确认的两个原表现族扩展技能8的1–4级；不只去掉5级门禁、不改变权威技能规则。共同root分派冻结提交。必读CURRENT/CONTRACTS末节、research/t766-fireball-level-presentation.md、evidence/t766-fireball-level-source.json（按需查对应字段，勿全量刷进上下文）、T735与现fireball/stun对应实现。

独立worktree，仅允许web/low-fireball-presentation.js、tests/js/low-fireball-presentation.test.js及自己任务。root拥有公共入口/index/world-player/build_preview/.gitignore/共享缓存；不可改其它生产或代理文件。输入输出严格CONTRACTS末尾pack/生命周期API；发生必要契约变更先向root反馈，不私自扩API。禁止游戏/网关/SQL/Chrome/进程/配置/原目录写入/共享缓存构建；无配置/cache不算代码失败。仅自己var/t768-build存输出，必要资源可只读现配置资源路径且不打印秘密；无递归代理。

资源层：原15源pin/SCT两对相等/原33帧160270像素/5actions/3WAV全量核；复用marked parser而不更改高等级限界，防输出路径/损坏资源/未完成包，确定性构建。播放层：两族trigger串联、450ms蓄势、原飞行轴与投影同格、ping-pong/末步归零、移动目标/死亡/离开/同ID换代/暂停/旧epoch和重复receipt，绘制不推进/不触发声音，RGB565溢出/keep30，用户音量与释放；仅必要有意义离线测试。两层并行，纯Node测试可用明确synthetic小pack，完整原包由root集成后实际验证，不能把合成当原素材。

交付本地提交、变更说明、相关测试、必要产物清单/hash和未验证范围。仅进入待验收，root独立审后正常Chrome。低级实际施放/目标action4完整clip/Windows保留欠项，不GM/重置成长或假伤害。任务有限，完成后停止，root里程碑清理。

## 实现交付 · 2026-12-09 · 待 root 验收

共同基线aec4a8f，独立`codex/t768-low-fireball-presentation`工作树。仅新增`web/low-fireball-presentation.js`、`tests/js/low-fireball-presentation.test.js`并更新本任务。root追加冻结的`binding.logicTick`按ec33145执行，无公共文件改动。旧5级FireballPresentation完全保留。

- 严格校验固定profile、15源指纹、两族精确数值/数字script数组、33帧原布局、5 actions和三WAV（86为mono），不把低级映射到高等级资源。逐帧像素运行时验证边界、顺序、keep/rgb555范围；完整像素来源由builder及独立原包hash验证承担，不宣称浏览器仅凭source字段重新验证了原文件。
- observe只接当前confirmed8lv1–4/MP+success/raw1/合法damage/非prior/唯一request_id。绑定真实caster与target引用、target三字段、map尺寸、context world/epoch/generation；非整数脚点拒绝且记录`integer_actor_feet_required`。不写世界、伤害或网络。
- `step25ms(binding)`仅在更大logicTick推进一个真实阶段；同tick/旧tick不动，tick跳跃不补帧，同一wallclock可推进多个真实sim阶段。draw与pose不推进、不创建后继或播放声音。1–2级450ms蓄势；原投影clamp/向零截断、15整数子步、两轴不对称error/residual、实时target脚点、ef002 ping-pong与ef011循环；后继创建当阶段不再更新，旧槽下一owner阶段才清除。
- 原435ee0/436180有限窗口与root再次确认：只有静态有限末步归零；飞行到达先置completed/创建后继，仍执行本阶段运动和timer，保留该帧，不人为统一归零。750/350ms命中有限时序明确。短链完成仍保留caster原20步/750ms姿态，cancel独立。
- 按各自owner body后绘制，飞行不进入独立全局Y队列；RGB565原OR/u16溢出、keep30与alpha保留。目标action4原clip未齐，`targetPose`始终null，明确`target_action4_clip_unavailable`，不借用action2。死亡不会被本地命中姿态盖掉。
- 默认声音关闭；逐槽一次85→86→87或86→87，继承音量/开关。自然已播放音轨可播至结束；错误/拒绝Promise/旧actor/reset/destroy/迟到Promise均释放。未开始音频的浏览器迟到保护：静态槽按有限完成期限，飞行按原WAV采样时长；这仅网页迟到策略，不声称Windows音轨截断已验。

验证命令：

```sh
node --check web/low-fireball-presentation.js
node tests/js/low-fireball-presentation.test.js /Users/jun/.codex/worktrees/t767/lrmm-web/var/t767-build/verified/low-fireball-assets.js
git diff --check
```

结果22组通过：21组明确synthetic稀疏像素fixture（保留原元数据，一帧一个发明像素，不称原素材）与1组显式完整原包检查。完整原包来自T767只读路径，SHA256 `f3a66a376bd8f6f194590b14ff8a1d2147d8bac9f8fc226b1f40e0850a2dd918`；独立按每像素`<HHBH`重算全部33帧/160270像素hash，与持久T766证据逐帧相等，并驱动全部1–4级完整链绘制直至释放。测试不带路径时运行21组合成机制验证，打印明确的无原像素验收声明，不静默skip。

首轮测试手算运动期望未正确计入目标-20偏移，实际依据原整数公式应为(335,185)/error100等；仅修正测试矢量，未改产品运动规则。初次写工作树被默认沙箱阻止，经限定该授权任务树的提升审核后成功；未触及原目录/共享缓存。未运行网络、游戏、API、SQL、Chrome、进程控制或配置修改；未递归代理。

无独有var或生成产物；必要源/测试/记录均入提交，T767完整原包仍由root归档及构建。未验：正常Chrome/公共接线、低级真实施放与真实移动目标样本、拒绝/随机/未决恢复、各目标action4完整clip及声音、原Windows时相听测/RGB555/跨浏览器。交付后停止，待root独立验收与里程碑安全清理。
