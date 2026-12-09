# T956 · 角色9 lv1有限原表现包与模块

基线 `0bb61b5b`，独占分支 `codex/t956-weaken-presentation`。已读 CURRENT/CONTRACTS 当前有效索引及 T955 report/source/probe；父级与任务路径未发现适用 AGENTS.md。仅本地原资源兼容，未发布、未接共享缓存、未改公共页面/网关、未重放 actual07。角色9唯一真实 actual07 的 MP40 + 99(1) + 同目标死亡事实沿用 root 已验记录，本任务测试不构成新实服证据。

## 交付与范围

- `tools/build_owner_weaken_assets.py`：固定 profile `owner9lv1-ef090-ef091-v1`，只允许此 checkout 的新 `var/` 子目录；先验证全部输入再原子写入。API `build_owner_weaken_assets(client_root, output_dir, *, profile=PROFILE)`，CLI 仅显式 `--client-root/--output-dir`，没有缓存/网络入口。
- 输出 `manifest.json`、`owner-weaken-assets.js`、`0097.wav`。浏览器 global `OWNER_WEAKEN_ASSETS`，CommonJS 同包。schema1/tick25/evidence_sha256/source_sha256/effects/caster/sounds。10 个原输入 SHA 全固定：EXE、skillinfo、Sound、spl180/spl185、ef090/091 AN+INA、0097.wav；缺失/变更拒绝输出。T955 source SHA `9453fd5581db2e2af3b74ae6442168a0e1721d6e96b9223bb089bed47a1f7cad`。
- 原像素解码复用 `build_pet_target_assets.effect_pack` 及其已 pin 的 T904 完整帧证明，再交叉核 T955 的步骤/逐帧证明；不复用宠技能业务或演员动作包装。正式包及 manifest 的090 script 均为 `spl180`，不是 T955比较资料中的 `spl061`。
- `web/owner-weaken-presentation.js`：独立 `OwnerWeakenPresentation`，只依赖 `LowFireballPresentation.helpers` 原 marked RGB565 绘制，不引入新解码/alpha。090与091按原序同时创建，目标本体后 pass1；091前10步隐藏，500ms可见。82/74个显式25ms阶段，即2050/1850ms完成，归零后下一目标阶段清除，无后继。
- sound97创建一次，正常播放可独立长于粒子；未开始的迟到音在090完成或2050ms墙钟延迟时销毁。离开、换代、离线、静音、destroy撤销音轨及迟到回调。20步 type0主人action3，50/25ms交替共750ms；非type0不返回主人pose。

## root 接口

构造 `new OwnerWeakenPresentation(pack, {now, audioFactory, baseUrl:'owner-weaken/', soundEnabled:false, volume:1})`；无效包禁用，`OwnerWeakenPresentation.validPack(pack)` 可独立验证。只读冻结 `limitations` 明示部分支持。

- `reset(context)`：context沿原 `{world, epoch, generation}`，冻结world对象/epoch/stream及map身份。`world.player.type===0` 才返回主人动作。相同上下文 reset/null→reset 保留去重；不同上下文清去重。
- `observe(operation, context, binding)`：只当前同context对象、`kind:'owner_weaken' / skill:9 / level:1 / status:'confirmed' / raw_result:1 / mp_observed:true / success_observed:true / epoch匹配`。排除HTTP、snapshot、history、prior_session；有界256 request_id去重，满则拒绝，不逐出旧ID。可信live收据缺目标绑定也消费ID，不允许以后snapshot补播。未知/0/14/拒绝/未决零播放。
- binding直接沿 `fireballBinding`：`key/resource/entry_generation/actor/ownerCell/targetCell/targetDirection/dead`，核目标键与收据相等并保持actor引用。actor.pos允许有限小数，绘制由原helper取整。死亡只影响调用方死亡优先，双粒子保留。
- `retainTarget(binding)`：目标引用/键/资源/代次失效即清粒子及声音；粒子已结束的自然音尾仍接受此绑定核对，不能在没有current时漏掉离开处理。
- `step25ms(binding)`：每次调用恰好推进一个阶段；不要求增加binding.logicTick，不自动按墙钟补阶段。root在每次既有25ms loop中对该绑定调用一次，不能在render重复调用。粒子完成后的清理也由此函数完成。
- `casterPose()` / `pose()` / `cancelPose()`：返回原 `{action:3,direction,step}`；root继续沿正常主人非idle/死亡处理cancel。`drawTarget(ctx,binding,camera)`在目标本体后调用，不推进时间。
- `setSoundEnabled(bool)` / `setVolume(number)` / `destroy()` 同现有音量生命周期。

现 `MonsterStunPresentation` 的实际绘制/阶段名为 `draw(pass,ctx,binding,camera)` 和 `targetCompletedCheck(binding)`；T956按root指定提供新 `drawTarget/step25ms`。正常owner9 live门、播放reset、type0 pose优先级、target保留/死亡body后绘制/25ms/设置接线由root完成。

45不取消本地粒子，粒子结束不清服务器skill_observations。不写HP/MP/动作/位置/弱化状态，不解99尾，不造数字伤害。

## 有限验证

命令均在独占checkout；可复现构建需指定尚不存在输出目录：

```sh
python3 -B tools/build_owner_weaken_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t956-assets/pack
python3 -B tests/assets/test_owner_weaken_presentation_assets.py
node --test tests/js/test_owner_weaken_presentation.js
git diff --check
```

Python 5组通过，无跳过；完整35帧/52429像素锚点与逐帧hash、全部INA步骤、10源逐一变更/缺失、坏证据/profile/输出目录/步骤/像素证明/脚本拒绝、确定性manifest/WAV/双导出/真实运行包validPack。JS 10组通过，无跳过；拒绝门、同步创建/隐藏/两层独立完成、标记色原helper、当前脚点与小数坐标、750ms主人姿态、render零推进、missing binding消费/256去重/context复位、目标actor身份/代次/死亡、45不清视觉与完成不清权威、单音/音量/迟到promise/销毁。

JS测试使用保持原锚点/尺寸/步骤的一像素fixture，完整原像素由Python专项核。首轮JS9通过/1失败是测试把RGB565展开红色期望为32；原helper实际 `(4<<3)|(4>>2)=33`，修正测试期望后10通过，未改绘制。首轮失败日志保留 `var/t956-assets/js-test-initial-failure.log`；最终 `assets-test.log`、`js-test.log`。

本地持久产物 `var/t956-assets/pack/`：

|文件|SHA256|
|---|---|
|manifest.json|03eacda69ce500661a3bb550272a9c14f245b239911e63a849ca82e8ae48b7bb|
|owner-weaken-assets.js|f72cd36a91f7420f4572fa7942d872476f8f4b5a52f8be35bb4d97c416c377f3|
|0097.wav|b0c83fe7e3b7a503e42f72a0f3943adffc0cfc8ecc972fa82efb960acfda81f2|

## 明确未解边界

部分支持：不实现目标action2与物种动作音148（包括resource1），不扩其它主人type动作、其它技能等级、14/ef308，不借宠400/600ms姿态。Windows逐帧同tick归零/清理相位与原混音器未验证；网页按显式目标阶段保留完成归零一阶段。存活45自然结束、真实0/14/未决、数值伤害、远端9A、完整等级仍未实服验收。本任务不跑浏览器或全量回归，不声称正常页已接好，不为补视听重复实服施放。

## root正常页面接线验收

244f1a57顺序集成2106d947。root重建35帧/52429像素与agent三产物字节相同，共享缓存248→251，全旧项hash保持。正常world-player接当前可信live9收据、主人姿态、目标本体后绘制、25ms逻辑阶段、声音设置、离开/换代/下线清理；HTTP/snapshot/history不补播。独立5组原资产与11组相关JS通过，正常静态Chrome 12检查通过，root目视500/1000ms双层截图。测试合成事件，不是新实服或Windows。默认test.sh纳入新JS。

首次agent树临时输出及browser01绑定被沙箱拒绝，保留失败；主库asset专项与批准的静态browser04通过。正常背景无render也立即核目标身份并停音尾。完整源/检查/截图见evidence/t956-root。目标action2/148、其它等级、14、Windows仍欠。
