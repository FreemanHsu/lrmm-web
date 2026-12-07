# T449 有限回避术浏览器表现

基线 `0a9d267`，分支 `codex/t449-evasion-renderer`。仅新增独立 `web/self-evasion-presentation.js`、`tests/js/test_self_evasion_presentation.js` 和本文；旧 heal、公共 world-player/index、manifest、脚本与 `.gitignore` 均不修改。直接复用 T447 已确认的原资源/机器码证据，不重复原版研究，不连接网络、实服或 SQL，不运行原客户端。

## 接入契约

导出 `window.SelfEvasionPresentation`，构造器 `(pack,{now,audioFactory,baseUrl='evasion/'}={})`，公开 `reset(context)`、`observe(operation,context)`、`pose()`、`cancelPose()`、`draw(ctx,position,camera)`、`setSoundEnabled(enabled)`、`setVolume(volume)`、`destroy()`。沿用治愈术的单次表现、单调25ms tick、动作中断与异步音频清理逻辑，不修改旧 profile。

`context` 必须保留对象同一性和当前安全整数 `epoch`；推荐附带 `world`。仅当前 context 对象及同 epoch 的 `kind=self_evasion/skill1/level1/target=self/status=confirmed` 收据，且 `mp_observed/success_observed/effect_observed` 全为严格 true、`raw_result=1`、`expected.mp` 为7..65535整数、`expected.cost=7/effect=1`，才接受一次合法 request_id。prior_session、旧 epoch、重复请求与不完整三证均拒绝。每 context 最多记录256个ID，超限停止接受而不淘汰旧ID导致重播。

`reset(context)` 清空动画和所有音频；同一 context 保留去重集合，替换 context 清空集合。若 `context.world.skill_operation` 是 self_evasion 非pending收据，则把该ID纳入历史去重，绝不播放。pending快照之后新到的三证确认可正常播放。root仍须只从当前有效 live `skill_operation` 事件调用 observe，并保持流代次/地图/人物/事件顺序及 snapshot terminal gate；API本身不接收45/66或同步世界事件，不可能从状态主动启动特效。推荐先reset再收新事件，不在每次重绘时reset。

## 表现边界

只接受 `evasion1-ef413-rgb565-or-v1`、skill1/lv1包：21帧、steps0..20、25ms tick且每两tick推进，空frame0保留(-400,-300,0,0)。50ms起显示frame1，最后可见frame19；1000ms回到空frame0，1025ms删除。frame20保留在包中，不延长效果显示它。actor type0/action3/direction0，20步交替50/25ms，750ms结束；cancelPose只取消角色姿态，特效继续跟随当前人物/相机位置绘制，原AN锚点直接使用。

RGB565读取画布背景，按T447原式分别计算 source5 + floor(dest5*keep/30)，移位OR后整体 `&0xffff`；不逐通道截断、不饱和、不转alpha。空帧及完全离屏不读写画布；稀疏未记像素保持原值，四边裁剪，原alpha保留。keep30/source0仍是实际写入。

音效仅原 `0088.wav`（22050Hz、双声道、16位、30749采样帧），默认关闭；启用不重播。已开始的音频允许自然播完，1025ms只阻止尚未开始的旧音频迟到启动。reset/destroy/关闭声音停止并复位音频；旧play promise/onplaying回调不能复活已清理实例，音频失败不改变动画接受结果。

本模块不发请求、不改MP/HP、不改45/66权威效果状态、不把动画结束当效果消失。99尾u16不读取或暴露；只执行已经确认的ef413/角色/音频部分，非零数字表现尚未接入，成功尾值含义及实际值仍由root有限核验。装备角色贴图合成、动作优先级、实际移动反馈和恢复浏览器验证均由root集成负责，本子任务不声称已实服验证或与原Windows逐帧比较。

## 验证

```sh
node tests/js/test_self_evasion_presentation.js
node tests/js/test_self_evasion_presentation.js /Users/jun/.codex/worktrees/t447/lrmm-web/var/t447-evasion/assets/evasion-assets.js
node tests/js/test_selfheal_presentation.js
```

新模块定向19组，加只读T447原包检查共20组通过；旧heal16组通过。覆盖严格三证/epoch/ID与256上限、旧context与snapshot无回放、25ms每tick相邻边界、空首帧/完成帧/1025ms删除、750ms actor及中断、时钟回退、T447六个精确溢出向量及红/蓝跨通道与u16溢出、全部65536背景keep30/source0、全部31种keep×32种source×32种dest通道、稀疏/alpha/四边裁剪、音量开关、音频reset/迟到/拒绝与多次施放隔离。原包检查固定SHA、frame1的原像素(49,0,30,32)、实际AN锚点及frame19末帧包络。初轮新增最大通道测试的十进制期望抄写错误，改为正确十六进制0xffbe后通过；未改算法迎合测试。

原包SHA256：`8d768d4b2eeb87568fe168e7db8ce3815fea30bddbf74f8c4b335a86059e44d0`。仅从T447树读取，无复制或新增var产物。本任务没有需额外归档的var文件；T447原包与0088.wav仍须按其任务文档由root归档。

## 里程碑交付与清理

提交交付后停止写入。由root验收并集成，再核对补丁等价/实际集成记录、无活跃使用及未保存成果后清理本任务worktree和临时分支；不得仅凭祖先关系删除cherry-pick分支，不删main/主集成/用户分支，不改main推进或对外推送。此次清理归root在完整可玩功能里程碑边界统一执行，不能在实服或活跃任务中途删除工作树。
