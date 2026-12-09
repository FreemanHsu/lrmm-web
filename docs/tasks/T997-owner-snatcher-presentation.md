# T997 · 主人抢夺术5七级有限原表现

基线 `7a50442e`，分支 `codex/t997-owner-snatcher-presentation`。已核当前 CONTRACTS、T991 原合同、T993 report/source/probe；相关祖先及工作树/原资料索引无适用 AGENTS.md。只实现本任务新文件；公共 world-player、资源发布、总构建、会话、HTTP/SSE 均由 root 接线。

## 原证与资源

`docs/evidence/t993-snatcher-presentation/` 的 report.md、source.json、probe.py、manifest.json、verification.json 五份均从 `/private/tmp/t993-exclusive` 逐字复制，内容不改。source SHA256 `db799a65d9f059417507e72106c9cd5a6e6832817c021f31b6770e2bc140853d`。归档 probe 保留原独占目录/主库绝对路径，是原研究可复跑交付，不能将复制位置误解为新输出授权。root 已独立核24源、47窗口、七级四效果；本实现只构建七级成功 spl146/ef230/0094.wav/type0 hg000动作。

`build_owner_snatcher_assets(client_root, output_dir, *, profile=PROFILE)` 输出固定 `owner5lv7-spl146-ef230-v1`、schema1/tick25、8个直接相关源SHA及原证SHA。pack 包含唯一 `effects.ef230`、`base='ef230'`、`caster={type:0,action:3,step_ms:[50,25]*10}`、`sounds.94`。效果字段沿 owner-bind，不带随机附加；保留 marked RGB565 的 XY/keep/RGB555，19帧123701像素和38个原INA步骤逐项核对。声音为原完整 PCM22050Hz/stereo/16bit/40435frames，1833.786848ms，WAV与PCM双SHA核验。

CLI `--client-root ... --output-dir var/t997-assets/<fresh-child>`，只准本树该目录下新目录，拒绝覆盖、链接、与源重叠及公共web目录。输出仅 `owner-snatcher-assets.js`、`0094.wav`、`manifest.json`；全局 `OWNER_SNATCHER_ASSETS` 及 CommonJS。manifest记录输出SHA和有限脚本/像素/声音原证；不含递归自身hash。

## 公共接口和调用方责任

`new OwnerSnatcherPresentation(pack, {now,audioFactory,baseUrl='owner-snatcher/',soundEnabled=false,volume=1})`；静态 `validPack`。API：`reset(context)`、`observe(operation,context,binding)`、`retainTarget(binding)`、`advance(binding)`、`step25ms(binding)`别名、`drawTarget(ctx,binding,camera)`、`drawTargetAfterBody`别名、`casterPose()`、`pose()`别名、`cancelPose()`、`targetPose()`恒null、`setSoundEnabled`、`setVolume`、`destroy`。

context 沿 owner-bind：`{world,epoch,generation}`；同一个 context 对象且其 world/epoch/generation/map 原身份不变。binding：`{key,resource,entry_generation,actor,ownerCell,targetCell,targetDirection,dead,logicTick}`，目标key严格kind4/id≤1023，resource和entry_generation正整数，actor.pos有限，格坐标0..255、方向0..7，logicTick非负安全整数。锁key/resource/entry_generation和actor对象，不靠目标位置或HP判断代际。root 每阶段传当前25ms逻辑tick；绘制置于目标本体后Y队列；保持现主人装备avatar组合，通过返回姿态覆盖本地绘制，不能写服务器动作/方向。

只接 `kind=owner_snatcher,skill=5,level=7,status=confirmed,raw_result=1,mp_observed=true,success_observed=true,hp_observed=true` 的当前可信live事件。HTTP、snapshot、history、prior_session、异context/epoch、其他等级/类型/结果全部不播。调用方仍负责只把本次可信SSE收据传入；本模块不把任意JSON变成网络归属证明。只支持主人type0；未支持type、缺资源或缺目标也一次消费ID，禁止之后补齐回播。请求ID每context最多256，满后拒绝新表现；相同context断开重设不清去重，fresh world/epoch/generation/map才开新集合，历史输入必须继续标记。

启动tick0/frame0，同一logicTick调用不推进；新logicTick只推进一个25ms阶段，跳号不补帧。严格按原阈值2：tick72/73=step36/frame18，tick74=1850ms归step0/completed，tick75=1875ms清理；无后继、无循环、无CSS淡出。主人action3按20步50/25ms交替共750ms，方向由主人/目标格算出；取消姿态不提前删粒子。`draw*`不推进时钟。同代目标死亡保留有限粒子且不盖死亡动作；目标移除/换代/对象替换、离线、换图、context变更或destroy清实例及声音。

创建时只请求一次94。音效默认关闭，之后开启不补播；音量只影响现音轨。已播放音轨自然结束，粒子完成不强裁其长度；未真正播放的音轨在完成/1850ms上限或身份清理时停止，迟到onplaying/Promise不能复活。浏览器自动播放拒绝只终止音轨，不影响收据或粒子。

## 验证

- Python专项5项通过：固定8源逐一变更/缺失拒绝、全19帧逐像素摘要、完整INA/脚本/动作/PCM核对、确定性输出及浏览器全局/CommonJS、输出路径/原证/profile/元数据漂移拒绝。默认本机原资料根不存在才合理skip；显式LRMM_CLIENT_ROOT缺失或默认根存在但不完整必须失败。
- JS专项12项通过：全部256结果码、三证缺任一/错误族/等级、原完整76个阶段轨迹、原marked混合helper、只一层目标位置、渲染不推进、相同/旧/跳号tick、750ms动作、迟资源/缺binding消费、去重上限、目标key/resource/generation/object和context清理、死亡保粒子、HP/damage/tail不改视觉或权威、一次94及mute/音量/自然结束、迟音频和Promise失败生命周期。
- 既有 owner-bind 14项与 low-fireball 24组合成回归通过，日志 `var/t997-assets/helper-regression.log`；公共helper未改。
- 五份归档原证逐字对比通过，`git diff --cached --check`通过。
- 独占构建 `var/t997-assets/original-01`；测试日志 `var/t997-assets/python-tests.log`、`js-tests.log`。无公共资源修改。

运行：

```sh
python3 -B -m unittest discover -s tests/unit -p test_owner_snatcher_assets.py -v
node --test tests/js/test_owner_snatcher_presentation.js
```

## 限制

目标resource1的原action2/148声音虽有原证，本次未接；`targetPose()`明确null，其他物种也不猜测。七级以外和主人非type0未开放。无吸血连线、无返回主人粒子、无名义回血或数字浮字；99尾不作视觉强度、声音或净回血依据。三证HP仅是实际权威同步事实，不能把名义伤害等同主人净回复；本模块不读写HP/MP、经济资产、技能状态、CD或网络请求。不借14开启失败表现，0完全静默，不造持续槽或等45。Windows混音、同tick真实绘制相位和移动/死亡打断精确画面仍未验；跳号仅推进一阶段属于明确有限策略。本任务未联网、SQL、凭据/账号/Chrome、原EXE执行或进程控制，未创建子代理。

## root共享接入验收

子05d8041e顺序集成f58b4953；root独立构建3文件与子产物逐字相同，旧260缓存逐大小/SHA不变，新manifest263。正常页面仅新可信live收据触发，25ms时钟、目标本体后绘制、原装备动作覆盖、音量/关闭/换代清理接通；不从快照或历史补播。原资源5、表现12、正常Chrome12项通过，root目视500ms原杯形单层在目标上方。证据evidence/t997-root；合成收据不是实服或Windows验收。
