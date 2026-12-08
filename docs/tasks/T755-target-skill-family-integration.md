# T755 · root技能等级族与昏迷表现集成

基线3dcebd9，root独占主库正常index/world-player/quickbar、默认测试接线、生成缓存、真实Chrome与实服、公共证据。T752/T753/T754同基线各自树活动中，先收到冻结交付再按序根审集成，不跨树猜依赖未提交代码。

目前root未提交接线：正常I火球/昏迷标题移除固定最高级，新增title DOM；共享paint用T753约定getProfile()副本显示当前级。快捷栏改为仅接受对应组件完整当前getProfile与本人已学级一致的条目，仍ID绑定，不能用户伪选低级。getProfile不调shared gate，不递归忙锁，不暴露任意raw profile。T753已确认将交付此接口。

专项：正常快捷栏旧组及11级绑定/能力缺失/升级后旧能力失效检查通过；24装备、19卷轴共享paint夹具通过。当前test_monster_stun_integration的F1绑定失败是T753尚未集成（主库旧组件没有getProfile）的明确依赖，不改期望或伪造兼容getter。合并T753后重跑，不宣称当前工作树已回归通过。生产网关/实服未运行，最后377离线保持。

T754组件接口经root确认：MonsterStunPresentation(pack,{now,audioFactory,baseUrl})，reset/observe/retainTarget/targetCompletedCheck/draw(1)/casterPose/pose/cancelPose/声音/destroy。固定lv6成功live已确认事件；targetBinding沿T741，根hydrate历史不播，phase/newentry/pagehide销毁，旧target移除换代不续链；45仅服务器状态，不截有限动画。step25逻辑完成创建slot1，再从实际创建tick计时，不以render频率计状态。根尚未接组件或发布缓存。

下一步：审集T752/T753→完成级别族正常浏览器检查与相关回归；审集T754/独有构建→原34帧/隐藏步/串联/声音有限浏览器验证；最高级T728/T742真实证据复用，不为视觉重新耗MP。合法低级学习/成长前置尚未确认，先查已有资料，再决定一次有意义低级实服，不伪填98等级。T747 HP保存加载差异保留并已告知，不重复用药拖住本批覆盖。

## 根集成与接线（进行中）

T752 2d33289/4837b43→09b3489/d267612，T753 c091f88→78f390b，T754 7356417→8710330已根审顺序集成。当前根未提交正常页接线在Git工作树，不能当冻结版完成。技能升级原skills_state事件追加当前完整能力，界面按同epoch/stream/id消费；不完整或错误配置关闭，新级不改旧flight/receipt。正常标题/F1按唯一已学当前profile，11级仍分别查精确配置、不插值。

昏迷组件已接正常hydrate/live event/phase/disconnect/pagehide、type0 caster、用户声音偏好；目标pass1本体后绘制，实际25ms模拟阶段才创建后继，render不创建。绑定存healContext且沿当前真实actor。45只更新权威状态，与有限动画生命周期独立。T754-B正在原树补标准可复现web/stun构建；root尚未发布缓存和完成Chrome。

根专项：46后端、9 skills_state事件（初次错文件模式0tests不算通过，见var/t755-capability-events-01.log）、27等级UI、快捷栏11级、6正常接线、3原像素单元和6原资源通过。旧依赖阶段F1失败在T753集成后消失，没有弱化期望。第一版真实Chrome离线67检查通过（var/t755-target-family-browser-01，6.952s），其源指纹保留，后续增加实时升级场景待重跑，不冒称该旧运行覆盖新接线。

T753短期只读复核根8710330+接线：未发现具体回归，生命周期、目标身份、逻辑后继/pass1、升级/旧收据冻结逐项核实；另跑27等级UI/快捷栏/6正常接线/11表现基础组通过。无修改/独有产物/进程，已停止；不能代替Chrome和真实低级样本。

T754-B b693dfc→dbfa418已根审集成；root受控发布web/stun四文件与独立原pack逐字节相等，根assets-manifest新增四键共163。9项发布/原资产测试根跑通过8.918s；标准build_preview接入，旧缓存可以按清单导入。

正常Chrome本批：family-browser-03共71检查/6.641s通过（11等级正常I/F1/取消/确认/跨级拒绝/迟到HTTP、两族skills_state实时升级及现F1继续使用）；stun-presentation-browser-01共12检查/4.013s通过（真实原包、正常本体后pass1、owner逻辑后继、前15隐藏步、声音92/93分别创建、45独立、换代/快照/pagehide清理）。全部非实服、零被禁止网络、错误空、浏览器和服务均已关闭。根肉眼检查ef170蓝白块和ef171头顶环及1级正常面板；未声明Windows对比、人耳试听、低级原动画或新增实服样本。family-browser-02失败来自验证脚本把preview.level错写preview.expected.level，生产未改；03修正原字段后通过，失败原report保留。下一步本生产冻结后的默认回归一次，然后有限验收/清理。

冻结75510e6默认回归：6253 Python/237.640s OK（0skip），随后全部默认JS与缓存地图完成，整体exit0；var/t755-default-01.log完整保留且SHA归档。有限技能入口/原显示子范围根验收，低级实服和原Windows等未补证不改为完整完成。

里程碑清理已完成：T752/T753/T754三树、三个临时分支及附件移除；五patch exact，T754四原包先hash归档，完整bundle验证，main/主集成保留。脚本与报告evidence/t755-integration/cleanup.py、t755-milestone-cleanup.json；T756纯文档已独立归档，无任务树。
