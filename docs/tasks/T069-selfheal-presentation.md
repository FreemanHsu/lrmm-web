# T069 · 自疗浏览器表现
基线 `35cb170a0eed076fd7be016ff4ed30d1223096c2`；2026-12-07 独立实现与离线测试已交付，**仅待主验**。只写 `web/selfheal-presentation.js`、`tests/js/test_selfheal_presentation.js`、本任务单。没有真实游戏、SQL、网络、生产缓存或原项目修改，没有提交；公共 UI、index、构建和测试脚本由主 agent 整合。保持服务器权威。

## 实现与整合契约

- global `SelfHealPresentation` 按 CONTRACTS 的 schema/profile 和完整固定元数据校验；无效 pack 不创建表现。像素必须在帧范围，keep0..30，RGB555 贡献对任意最大背景不溢出。
- `reset(context)` 立即清视觉和音频；同 token 保留请求去重，新 token 清空。context 使用严格身份比较，null/undefined 禁止观察。主层每个 epoch/stream 新建 token，事件先检查当前世界/流，再 `observe(operation, token)`。快照**只 reset、不 observe**；快照已有终态请求的后续重放由主层抑制，模块不猜事件来源。
- `observe` 仅接受当前 context 的 `kind:self_heal/skill:6/level:5/status:confirmed`、非 prior_session、非空唯一字符串 request_id。返回 true 表示创建了新表现，false 表示拒绝/重复；不从 HP 增量判断。每 context 最多保留256个 ID，达到上限拒绝新 ID，不淘汰旧 ID 导致重播。
- 每次接受事件以自己的 now 起点计算25ms整数 tick；角色20步交替50/25ms，750ms后 pose 为 null。`pose()` 给出 action3/direction0/step，由主层用当前装备 avatar 对应 tile 绘制。
- 按主 agent 请求补充 `cancelPose()`：只终止当前 actor 覆盖，供权威移动/死亡/combat使用，效果和声音继续。新请求创建自己的动作。
- 效果0..19帧各100ms，20帧50ms；2050ms重置帧0，2075ms清理。无共享资源相位，无循环，无动作结束请求。时间回退不倒退当前实例，清理后不复活。目标与camera每次draw重新取值，按原AN锚点，四边裁剪，无额外(0,85)。主层在actor之后绘制。
- RGB565逐记录读改写，keep30/color0仍写 `dest & 0xffdf`；缺失像素不写，保留canvas alpha；不用PNG alpha近似。真实浏览器色彩管理/预乘alpha仍属主层浏览器验收。
- 音频默认关闭；`setSoundEnabled(true)`仅影响未来确认，不补播。`setVolume`有限数值钳制0..1，NaN/Infinity/非number返回false；改变当前播放声音音量。关闭声音立即暂停现有声音。
- `audioFactory(url)`应每次返回独立Audio-like对象（play/pause/volume/currentTime/onended/onerror/onplaying），默认创建HTMLAudio。主层负责浏览器用户手势授权。每个唯一确认最多调用play一次；收到playing事件或play promise完成后标记已开始，独立播放至ended，不在750/2050/2075ms截断约2.239秒音频。尚未开始的声音绑定原施放实例，2075ms到期；迟到playing/play完成也再次检查，避免同context下旧声音突然开始。rejection、throw、error不改变视觉或任何治疗结果。reset/destroy清理并阻止迟到play完成复活。destroy后不再接受事件。

## 离线验证

环境 Node `v24.15.0`，命令 `node tests/js/test_selfheal_presentation.js`，16组 PASS（包含T073主审追加修复）：

1. 当前context/confirmed/技能等级/prior_session/ID精确门禁、同token reset去重、换代、destroy。
2. 256个ID保留，不允许淘汰后重播。
3. 0..2100ms每25ms边界以及边界前后0.001ms，包括2050重置与2075移除。
4. 全20个actor步首尾、750ms结束、cancelPose与新实例恢复。
5. 每次独立相位、时钟回退/NaN/Infinity、清理不复活。
6. 已有原码RGB565测试向量、keep30写回、无记录像素与alpha保留。
7. **全部65536个RGB565目标值**对keep30/color0验证 `dest & 0xffdf`。
8. keep0..30的每个无溢出源贡献和全部32通道背景值，独立计算期望。
9. 原[-36,-174]锚点、跟随位置/camera、四边裁剪、完全离屏。
10. 不支持profile/metadata/timing/actor/sound、越界和溢出像素fail-closed。
11. 音频默认关闭、音量边界、一次play、视觉结束不截声音、自然ended与关闭设置。
12. reset/destroy、旧回调、迟到play promise隔离。
13. 工厂失败、设备不可用、play同步throw/rejection和error都不改视觉接受结果。
14. 同context未开始音频在2075ms过期；有/无后续draw时迟到promise、playing均不复活。
15. 2075ms前playing或play完成均允许从实际开始时刻播放完整声音；已playing时的迟到promise不再过期。
16. 新cast不截旧已playing声音，不延长旧pending声音原期限；旧promise不影响新cast音频。

另以只读方式加载 T068 的 `var/t068-selfheal-assets/pack/selfheal-assets.js` 并通过实际构造器校验和 fake canvas 绘制：21帧、183322像素记录，0..2050ms共83个绘制tick，2075ms移除。没有写该目录或播放声音。

`git diff --check -- web/selfheal-presentation.js tests/js/test_selfheal_presentation.js docs/tasks/T069-selfheal-presentation.md` 无错误（新增未跟踪文件另由Node解析/执行验证）。

## 指纹与未验证范围

SHA256：

- `web/selfheal-presentation.js`: `84cc2c408e32db1a7f9f98987c7fd7a4b5ad89ff992e5f36550a096671b8116c`
- `tests/js/test_selfheal_presentation.js`: `b5f62a595795a867a9477a66170854ae7b86ec4e8f329ca05afb7e36c7300f1f`
- 依据 `docs/research/selfheal-visual.md`: `c14c9d07180dd1e7e2042bf302ca91b99df22fc9845bddbf3535fc3a18494b2c`
- 参考 `web/effects.js`: `779d841095a502f4a56b5ebd38e5cfb3482c7eaec6abf02e9b9528da4b6c8771`
- 参考 `web/avatar.js`: `3ba9f8757e74b383940e47f0c302fcaa80c20e83a079ce0cbcd0974d37140f49`
- 只读验证的 T068 `selfheal-assets.js`: `3830f4d9d7be6b553be64d33022fac1b903fe1758288f25682240914934755fd`
- 该pack的 `0095.wav`: `bfda132b4936c6ff754f2eb055ea39f82cc09c12bb7c50bb7c5eabc6713d69c8`

未验证：主层事件/快照/epoch/stream整合、真实Chrome组合avatar和canvas像素、浏览器音频授权/实际输出延迟/音量、原Windows逐帧与声音对照、真实游戏成功或拒绝触发。独立fake canvas/time/audio及pack验证不能替代这些验收。原actor speed静态初值与首帧相位差异仍按T064保留，不宣称全状态/全角色表现完成。

## T073主审追加：同context延迟音频

2026-12-07，在主仓库HEAD `715e079693d47b972e2a9cbdacaec545d71b25a1` 的现有T069文件上修复，仍仅本任务三文件，未提交/未增加游戏网络。原实现只在reset/destroy失效音频；同context慢加载可能在视觉结束数秒后才开始。现为每个声音保存原instance/context与playing标记，draw/pose tick和新确认时清理已过期pending声音；playing或promise完成回调独立校验，后台无draw也不能放行迟到音频。已开始声音不按effect期限清理，继续到ended或显式关闭/reset/destroy。测试替身默认以playing事件表示开始，未返回promise且不发playing的替身作为未开始处理，无需浏览器专属API。16组离线测试通过；实际浏览器慢网络音频复验留给T073/主agent，不将Node结果冒称浏览器输出验收。

主复验：16组Node/原pack/实际Chrome离线通过；BFCache与同context迟到音频经T073独立复验修复。
