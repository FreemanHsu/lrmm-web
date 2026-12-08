# T741 · 原火球双特效生命周期与像素表现组件

root分派；共同基线含b1da55e资产实现。必读T735/T738、tools/fireball_effect/build_fireball_assets、selfheal-presentation、pet-heal-presentation、world-player当前渲染队列及相关测试。原证已足够，不再次反汇编；只当前固定8lv5成功收据及资源profile。可读根已归档var/milestone-archives/t733/t738/var/t738-assets/pack，禁止修改；新的测试写仅本worktree var/t741，禁止根cache。

目标新增web/fireball-presentation.js独立组件与专项；root后续接world-player/renderer顺序。功能包括原ef021目标脚点pass1、ef020全局背景pass4、两原timer(50/25ms)、隐藏flags、原锚点和RGB565 u16溢出；不能造独立caster→target projectile或改全局decoder。原0094 effect creation播放；sound启用/音量/promise迟到/切图/pagehide/资源释放沿已验约定。只当前confirmed fireball8lv5/mp+success/raw1且非prior触发一次；普通snapshot不重播。epoch/stream/world+目标key/resource/entry_generation绑定，目标离开/换代/死亡不把视觉挂新对象。对象引用实际由root渲染查找提供；先报告建议observe/reset/retainTarget/draw(pass)/casterPose接口与binding形状，root确认后实施；可先纯像素/pack检查与计时测试。

施法者type0action3九格方向/750ms可沿既证；目标419/mh537 action2原13步650ms可先做受限pose，其他资源不假造同动作；slot10/0010声未验，不新增声音。cleanup target_completed_check相位未有Windows动态实测，明确最窄可解释实现并报告差异，不能声称某固定next tick是原证。音频禁止自动开启；no state HP/MP/entity mutation/noAPI/timers creating gameplay results。

归属仅新web/fireball-presentation.js、新tests/js/test_fireball_presentation.js、.gitignore唯一新增手写白名单和本task。不改world-player/index/gameplay等T740共享文件；不改已验selfheal/petheal、gateway/assets/cache/build/公共docs。禁止网络/API/SQL/实服/Chrome/进程/spawn；原资源只读。交付commit、测试及支持边界、可复用产物/独有var清单，停止待root渲染接线与有限浏览器验收；不宣称原Windows完整对照。

## 2026-12-08 有限组件交付（待root接线与验收）

隔离分支 `codex/t741-fireball-presentation`、基线 `a2562ed`。只新增 `web/fireball-presentation.js`、`tests/js/test_fireball_presentation.js`，在 `.gitignore` 追加该手写组件唯一白名单，并更新本任务。未改 world-player/index/gameplay、T740文件、已验 selfheal/petheal、gateway、builder、公共记录、原客户端或任何cache。没有网络/API/SQL/实服/Chrome/常驻进程/再次反汇编/派生代理操作。

原证复用：完整 T735 双效果原窗口、T738 pack/原证和两现有呈现组件的声音生命周期约定。没有新增原规则推断。包只由已验证的固定 builder 生产；运行时校验 profile/schema、双资源顺序/attach2/pass1/pass4/direction0/action0、每帧原锚点尺寸、全部steps/flags/events、双timer阈值、完成归零/清理标签、0094 PCM描述与SHA声明、稀疏像素坐标有序/keep/source范围。运行时不计算SHA认证资源；源字节认证仍由 T738 builder 及专项原包hash核对承担。未修改旧严格decoder。

### root已确认的接线契约

- 构建：`new FireballPresentation(pack, {now, audioFactory, baseUrl:'fireball/'})`；默认关闭声音，`setSoundEnabled`/`setVolume`沿用户已有控件，开启不补播；`destroy()`释放，切图/离线/pagehide用 `reset(null)`。
- `reset(context)`：context为稳定对象 `{world,epoch,generation}`，generation即当前stream；组件锁定引用与三字段。原context原地改epoch/stream/world也失效。相同三字段的新包装、或同会话reset(null)再reset，保留请求去重；新会话/新world才换去重集合。每会话256个请求上限后fail closed。
- `observe(operation,context,binding)`：只接受当前epoch的 `fireball/8/lv5/confirmed`，`mp_observed===true`、`success_observed===true`、`raw_result===1`、合法uint16 damage、非prior和唯一request_id。不能由普通snapshot调用；root保持已有event与snapshot-terminal gate，组件不把confirmed旧快照辨识能力伪装成已有协议。
- binding：`{key,resource,entry_generation,actor,ownerCell:{x,y},targetCell:{x,y},targetDirection,targetSteps,dead}`。`actor`必须来自当前 `remoteActors.get(key).player` 实际对象；已核 gameplay.pos 与 drawEntity 优先使用这一对象。每次新lookup核对权威world实体key/resource/entry_generation。组件不要求在actor增加业务字段，不写actor或world。
- `retainTarget(binding|null)`：每轮检查，同代同actor移动保留；缺失/换代/换resource/换真实actor清当前实例及相关声音；dead仅永久取消本次目标pose，不丢同代已证视觉。`draw(pass,ctx,binding,camera)`与`targetPose(binding)`再次核同一身份，绝不挂到同key新对象。draw直接读actor.pos当前渲染脚点，无额外position参数和冻结坐标fallback。
- `draw(4,...)`由root接在地图底层后、实体队列前；`draw(1,...)`放该目标body之后、同Y队列后续对象之前。两者不各自加projectile或旋转。`targetCompletedCheck(binding)`由root在每25ms目标阶段调用；同tick幂等；draw和pose不会自行当作清理阶段。
- `casterPose()` / `pose()`：九格方向冻结，action3原20步50/25ms交替750ms；root仅给已证type0真实装备avatar使用。`cancelPose()`只取消施法动作。`targetPose(binding)`只对419且调用方核得targetSteps13返回原action2/13步/650ms，目标方向冻结；`cancelTargetPose()`独立。其他资源照播已证目标附着效果但不猜受击动作。6E可先于99，dead绑定仍可启动已证双效果且不会覆盖死亡动作。

### 双效果与有限相位选择

保留ef021/pass1每tick一次timer、每50ms一步，18原步在第17步850ms完成并归零；ef020/pass4每tick两次timer、每25ms一步，前8步隐藏、200ms首次可见、375ms完成归零后flags0不画。各帧原锚点、全包络和每个keep30写入不删减。混合按原RGB555贡献与RGB565背景，移位OR后最终u16截断；白底0400/keep30输出07df，黑底输出0800，无通道饱和、逐通道mask或alpha近似。

**清理有限选择**：首次观察到完成时记录当前25ms tick，保持归零帧；下一实际不同tick的 `targetCompletedCheck` 才删除。连续阶段调用名义上是400ms/875ms，但不是Windows动态相位证据。若页面暂停/长帧首次观察已经越过完成点，不虚构期间未执行的目标清理阶段；该观察tick仍保持完成状态，到下一实际目标阶段删除。此策略经root明确确认，保持completed而不是写死next-tick原规则。

0094只在创建时尝试一次；已开始声音自然结束，两个特效/两种pose结束均不截断。**网页迟到防护**：尚未开始的声音在主效完成850ms后丢弃，promise/playing迟到不复活；此期限独立于原清理相位，不宣称原客户端有该期限。对象移除/换代、切图、pagehide、离线、关闭声音或destroy立即释放，这是沿现网页安全清理的有限选择；原已播放音轨遇到对象移除是否截断仍未实测。不加载/播放未验slot10/0010。

### 专项结果与复用材料

执行：

```sh
node tests/js/test_fireball_presentation.js /Users/jun/Repos/lrmm-web/var/milestone-archives/t733/t738/var/t738-assets/pack
node --check web/fireball-presentation.js
git diff --check
```

18组PASS（约0.32s）；默认不传pack目录为17组纯组件专项。覆盖receipt/damage/代际/context/world/stream去重与不变性、双timer所有25ms邻接边界、隐藏门/完成归零/显式清理与同tick幂等、长帧/回退时钟、九方向及750/650ms动作、死亡先于成功/独立取消、移动跟脚点/换对象清理、四边裁切/稀疏写/alpha保持、65536全部背景的0400/keep30溢出、32×32×31源/背景/keep组合与跨通道OR短向量、畸形pack拒绝、默认关闭/音量/创建声音/自然结束/失败/迟到promise与事件/对象及会话释放。

只读归档pack测试验证JS产物SHA与manifest、源声明一致、全部11帧解码digest，合计89347写像素，其中11662个keep30/0400像素保留；全部帧在白底逐像素对独立原算式oracle（含未写像素）一致。未复制或重新生成原资源，未写根cache。

**独有var/临时材料：无。**全部新增复现材料在上述版本化JS专项中；真实资源继续复用已归档 `var/milestone-archives/t733/t738/var/t738-assets/pack` 三文件。没有本任务worktree-only素材需额外归档。

边界：root尚需接入renderer、event/snapshot gate、真实type0/avatar与419 clip检查、目标动作取消/清理调用及有限浏览器验收；本任务不宣称已经接线可玩。原Windows逐帧/实际tick相位/显示格式RGB555/音频听测、mh537 slot10/0010动作音轨和其它怪物完整动作声音仍未验；不扩展原规则或再次做经济实服核验。提交后停止，待root验收集成与里程碑安全清理，不自行清树或推送。

## root接线与有限浏览器验收

72ab5f8→23060a3主审集成后，root接正常world-player双pass与动作、声音偏好、snapshot/phase/pagehide清理；gameplay.drawEntity显式传pose，只有当前419且8方向action2每个13×50ms才启目标pose。原upsertRemote每次真实状态更新会换player引用，现同kind/resource/entry_generation保留原player对象并同步新模拟字段，仍用原运动重算；新代替换对象。静止entity方向显式来自当前原记录，防默认0覆盖真实方向。观察-only不动运动继续沿T740。

首轮Chrome脚本从300ms跳到400ms却期待375ms已被目标阶段观察并清理，违反已确认有限相位约定；原failure保留。脚本加真实375ms视觉阶段后02通过，未改产品清理规则。双特效200ms/主效400ms正常canvas截图已root目检；原资源11帧/89347像素18组根验，normal-page检查双pass顺序、同代引用/唯一声音、新代清理、snapshot不重播。01/02报告含源码工作树指纹；不是新的实服施放、Windows动态相位或音频听测。root将构建开放exact web/fireball并加入build_preview/cache manifest，继续禁止任意输出路径。
