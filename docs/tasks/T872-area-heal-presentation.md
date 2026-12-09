# T872 · 群体治疗12独立表现组件

2026-12-09；共同基线 `b1dcb449`，隔离分支 `codex/t872-area-heal-presentation`。交付待 root 根验/集成；组件完成不等于完整特效或实服验收。

## 范围与实现

只新增 `web/area-heal-presentation.js`、`tests/js/area-heal-presentation.test.js` 和本文。依据 `docs/CONTRACTS.md` 顶部 T871–T873、T869 研究与已归档 source.json；复用 area-stun 成熟 RGB565/音频/上下文方法，无代码依赖 T871。没有修改公共接线、其它组件、CONTRACTS 或忽略规则；没有原资料、秘密、实服/API/SQL、Chrome、进程或共享缓存操作。

`AreaHealPresentation(pack,{now,audioFactory,baseUrl='area-heal/'})` 实现契约全部方法。严格固定 profile、十二源 SHA、三个脚本字段、原 INA 每步、全部40帧尺寸与锚点、单声音95元数据和合法有序稀疏像素。元数据核验不替代 builder 的原像素/输出 SHA 核验。

只处理当前上下文对象的 confirmed12/lv1–2、总1、MP/区域双证；逐行成功且 HP 已观察的严格自有冻结身份与当前 actor 同代才创建。kind:id 是地址，generation/resource/actor 是归属，不合并同主人不同 kind。保留实际行顺序，只有名单实际绑定的中心额外创建 ef412；外国 null 行不造演员。空/无绑定收据也消费 request_id；相同 context 的 reset 保留去重，最多256请求后保守停止新增表现。来源 snapshot/history/http 与 prior_session 均不重播。

lv1/2 目标使用 ef120/130，名义1450/1850ms完成归帧0；中心 ef412 双 timer 为750ms完成，完成后的下一目标清理 tick移除。无后继、无补声。每个目标独立调用一次0095，中心额外层无声。声音默认关闭；待播放音频过期、绑定替换/移除、context变化、mute/destroy与迟到 promise 回调均可释放，音频拒绝不影响效果/权威状态。

pass4和pass1分别由root在地图后实体前与每本体后调用。每draw使用actor.pos，移动不重置有限时钟，cancelPose仅取消施法姿态。casterPose/pose输出20步50/25ms交替、750ms最小type0 action3，方向取最后实际有效目标；type0门控由root负责。不覆盖未确认目标姿态，不因HP0强删特效，不写world/HP/MP/移动、不发请求。

像素保留原 RGB565 的通道加法、OR后word截断，keep30不透明跳过，稀疏skip不写、黑色记录仍写；完整帧矩形只按canvas边缘裁切。

## 有限验证

`node --check web/area-heal-presentation.js` 通过。

`node tests/js/area-heal-presentation.test.js`：13组合成专项通过，涵盖固定pack结构拒绝、收据/身份/来源门禁、同owner四kind与四次声音、空/foreign/未绑定消费、中心缺失不补、两级完整原INA时序与归零/清理、逐对象pass绘制、移动跟随、代际/actor替换、全部40帧矩形、keep30/通道溢出/黑记录/skip/边缘裁切/alpha、context去重与销毁、冻结入参/world零写入、750ms姿态、时钟回退以及异步音频过期/恢复/拒绝清理。

夹具使用原元数据，每帧仅三个自造像素；是纯表现行为检查，**没有提供或加载T871原pack，不称原资源像素验收**。未重复经济实服验证。`git diff --check` 通过。

## root 接线与保留欠项

root需传当前完整绑定，定期retainTargets/targetCompletedCheck并执行分层draw；在world/epoch/map/stream/pagehide/destroy撤销context/音频。ctx.world对象引用与epoch/generation由组件核验；map/stream更换必须由root重置generation/context。仅type0采用casterPose；移动调用cancelPose后保留有限效果。

原pack逐帧像素/播放、正常页资源加载与可见效果、Windows刷新/声音混合、其它角色/宠目标姿态、远端/行14/拒绝、动态背景排序、罕见死亡/隐藏及真实HP恢复均未因此验收。原成功回执门比直接95播放可能稍晚，不为对齐动画重施放。
