# T1452 · 原技能7 lv1视听候选

结论：可以新增本人 type0、技能7 lv1 的原单次施放表现，使用 spl160→ef180/0096。当前3 lv5早已在T842/T845接入；T840“3/7未接”的历史概括不再代表当前代码。本候选不修改旧3、1、28、29，不开放7其它级别或其它目标，不重演实际施放。

## 原证与精确映射

原 `skillinfo.sct` 技能3 lv1..5→spl120..124，主资源分别414/414/290/290/270，声91；仅最后一项已在正常页接入。技能7 lv1..5→spl160..164，主资源180/180/190/190/200，声96。完整原行与各script六槽见 script-evidence.json（包含来源SHA）；映射本身不等于其它级别实现许可。

7lv1的spl160唯一启用槽为 `[1,1,2,0,1,0,2,0,1,0,96,180]`：active/trigger1、目标附身2、方向0、pass1、action0、阈值2、offset0、posture1、motion0、sound96/resource180；另五槽全0。原服务器的effect5/3300ms与视觉寿命分开，表现不改45/66或HP/MP。

原EXE SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。58个T447已审EXE窗口逐字重核。新增关键锚：switch `(7−2)` 索引地址0x41b02d原02，0x41b004原e5ad4100→0x41ade5。该分支先call0x437910创建一次，0x41adf4只在level5分支追加其它资源；lv1走0x41aef6，成功result1不会进入result14额外路径，再0x41af11调用action3。不能把技能3默认分支直接套7，也不能把本lv1单效果推广至7lv5。调用前0x41aabc的level栈+4c在push esi后对应+50；原窗口、字节/SHA和有限ASM摘录在dispatch-evidence.json、skill-level-dispatch.asm、skill7-dispatch.asm。

ef180 INA完整30步0..29、单方向单启用layer、flags32，无事件/旋转/其它有效层；AN30帧159674原稀疏像素，无别名替换。共享marked decoder上限26保持，通过T980已有逐帧单帧envelope方式核30帧/原EOF。原40Hz阈值2：tick57仍frame28，tick58（1450ms）完成并归frame0，tick59（1475ms）清除；frame29不是正常可见末帧。type0 hg000 action3共20步交替50/25ms，750ms完成、方向0。原0096 WAV为22050Hz/双声道16位/27917采样帧，约1266.077ms；声音播放寿命独立，不据此结束服务器状态。

## 可运行最小候选

candidate.patch仅新增五个候选源/测试文件（含一份真实公开收据fixture），未修改公共源或缓存。

- tools/build_owner_shield_assets.py：固定profile `owner7lv1-spl160-ef180-single-v1`，完整原源SHA惰性核；`build_pack(client_root)->(pack,wav)`，`build(client_root,output_dir)`只写新输出目录。原包schema为schema_version/profile/tick_ms/evidence_sha256/source_sha256/creation_count/caster/effect/sound。生成全局`OWNER_SHIELD_ASSETS`，声路径`owner-shield/0096.wav`。生产缓存及构建清单由root接，不覆盖旧缓存。
- web/owner-shield-presentation.js：独立`OwnerShieldPresentation`，复用28的明确25ms tick、RGB565写像素、音量/异步声音与身份生命周期代码。固定7lv1/10MP/effect5、当次confirmed1三证且当前完整7:5效果存在才启动；history/HTTP/66/旧代/重复不补播。终态ID即使当前效果缺席也消费，迟到状态不能触发补播。效果开始后45结束不直接截断有限粒子；自然视觉结束不删除45。
- `reset(context) / retainActor(binding) / observe(op,context,binding) / step25ms(binding) / casterPose(binding) / drawAfterBody(ctx,binding,camera) / cancelPose / setSoundEnabled / setVolume / destroy`。
- context具`world/epoch/generation/entry_generation`；binding具`actor/entity/entry_generation/type/action/dead/logicTick/effects`，entry_generation为真实入图代次（healContext.entry_generation），不是epoch。动作朝向仅overlay，不改原服务器/模拟器方向。运动取消姿态不取消有限粒子；死亡立即清动画与所有声音，拒死亡启动；换map/entity/actor/代次或失联清理。

root公共接线：index先原包再presentation；初始化实例；独立currentShieldBinding从当前player、sim.player和healContext真实entry_generation构造，retainActor在每个权威event后调用；当次skill_operation self_effect7分派observe；正常逻辑25ms循环及测试advance分别推进一次；角色Y排序avatar.body后draw，type0 pose优先链接入；hydrate/reset、离线/切图/pagehide、声音设置均沿28接法。死亡事件即时清理另有render兜底。不要用render或wallclock补动画帧，不以旧counter._tick代替。

## 有限验证

`research03.log`：58锚、原slot、30帧159674像素和0096完整源通过。`build01.log`原素材生成成功；`assets01.log`两组通过（逐字可重建、原四类文件截断/变动拒绝）。`js02.log`以`node --no-sparkplug`七组通过，覆盖严格原包、单声音/三证、真实entry与历史拒绝、29/30姿态及57/58/59帧界、死亡/移动、45独立与换代、迟音频清理。真实actual874 public收据来自原failed报告，fixture注明来源SHA与原failed；其当前binding/effect为明确合成，不冒称浏览器或实服呈现。

复跑候选命令（不触共享缓存）：

```sh
PYTHONPATH=tools:gateway python3 -B var/t1452/candidate/tools/build_owner_shield_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t1452/pack-new
SHIELD_ROOT="$PWD" SHIELD_TOOLS="$PWD/var/t1452/candidate/tools" python3 -B var/t1452/candidate/tests/assets/test_owner_shield_assets.py
SHIELD_ROOT="$PWD" SHIELD_PRESENTATION="$PWD/var/t1452/candidate/web/owner-shield-presentation.js" OWNER_SHIELD_ASSETS="$PWD/var/t1452/pack/owner-shield-assets.js" node --no-sparkplug var/t1452/candidate/tests/js/test_owner_shield_presentation.js
```

早期探针错误保留于early-probe-notes.md/research02.log：原parser上限误设100，继而确认ef180为30帧超过共享26；改复用已有逐帧方法，没有提高公共上限或猜补原帧。旧counter不受改动。候选正常页公共接线、资源清单、离线Chrome目视和原Windows逐帧/音频相位均尚未由本任务验证；不声明战斗防护收益。后续集成不需要为了看动画重演实际7消耗。

## root集成时明确的两处收紧

冻结候选builder目前依赖上述命令显式 `PYTHONPATH=tools:gateway`，直接无该环境运行CLI不能解析protocol；root将沿既有build_pet_target_assets补gateway搜索路径或复用其crypt/TABLE，原解码不变。冻结candidate的drawAfterBody只检查当前绑定，不自行调用retainActor，死亡即时清理依赖已说明的权威event/根render前retain接线；root将进一步在独立draw入口先retainActor(binding)，确保仅调用draw遇死亡也清音画且不推进tick。这两处由root集成处理，不并发修改已冻结候选；本轮七测试不冒称覆盖未接的新入口收紧。

T1454随后独审发现第三处候选边界：正常页advance/单步可在短墙钟内完成59个逻辑tick；冻结 `_soundExpired` 仅wall1475，pending play随后resolve仍可能标playing，而current已清。其建议仅pending追加`instance.tick>=59`失效条件，已开始播放的原声仍自然结束。该独审发现不计入本任务原七项覆盖，原候选继续保留，root负责补丁与窄反例。
