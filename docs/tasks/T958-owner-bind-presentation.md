# T958 · 角色10 lv1有限原表现包与独立模块

基线 `b19ba5c3320144fe1df6bf3a73b7d14f85bfd095`，独占树 `/Users/jun/.codex/worktrees/t958/lrmm-web`，分支 `codex/t958-bind-presentation`。已读适用祖先（`/Users/jun/.codex/AGENTS.md`为空，树内无AGENTS）、CURRENT、CONTRACTS有效索引、T956任务/构建器/模块/两类测试、T957 report/source/probe、T949当前配置。原客户端只读；本任务没有网络、SQL、配置、浏览器、实服、共享缓存或主树修改，也未重放9/10、学习或分配。

root最新告知T954 actual06已取得首次10lv1正常98、MP915→875、匹配99(1)、同目标死亡；原driver在保护XP改变停止。交付前root另告知已完成独立592/593零业务重登/恢复，完整保护资产、同次B6三项各+300及fresh67字节核同，正常offline594；原XP停止与宠vital债仍保留。本实现只做离线有限视听，不把该事实扩成完整恢复/全脚本通过，不借9的收据、素材、音频或粒子时序。

## 交付与原资源

- `tools/build_owner_bind_assets.py`：固定profile `owner10lv1-ef060-random061-063-v1`。API `build_owner_bind_assets(client_root, output_dir, *, profile=PROFILE)`；CLI显式`--client-root/--output-dir`。输出必须是本checkout `var/t958-assets`下面尚不存在的目录；先验证再原子写入，无发布入口。
- 输出`manifest.json`、`owner-bind-assets.js`、`0098.wav`。浏览器global `OWNER_BIND_ASSETS`，CommonJS同包。schema1/tick25/evidence_sha256/source_sha256/effects/base/random_extras/caster/sounds；`base:'ef060'`、`random_extras:['ef061','ef062','ef063']`。
- T957 source SHA固定 `21a73b41114fb638a6d7a445453e748623746c0bdd0b6376bd5ca794300ac4bb`。全部17输入精确pin：EXE、skillinfo、Sound、spl190/200/201/202、ef060/061/062/063的AN/INA、0098.wav、hg000.ina。完整源SHA在包与manifest中；缺失/漂移拒绝。
- 复用`build_pet_family_assets.resource_pack`的原AN/INA解析，以及原`fireball_effect.decode_marked_an`；本次使用T957已pin的完整帧证明与完整INA交叉核对，不复用宠业务。四资源63帧、250242稀疏像素、192步全部保留；marked RGB565绘制只使用`LowFireballPresentation.helpers.drawFrame`，保持keep30及原word截断，不改PNG alpha。
- spl190/ef060与选中的spl200/201/202（ef061/062/063）同时创建，基础先于附加，同目标本体后pass1；附加step19 flags31仍隐藏、step20 flags63于1000ms可见。两层均94个25ms阶段即2350ms完成归零，下一目标阶段清理，无后继/循环。5500ms是服务器配置，不当表现时长。
- 每层创建立即独立请求98一次，共两个音轨请求；附加隐藏期间已经请求声音。0098原PCM为22050Hz、双声道、16bit、37703采样帧。保留两个请求，不按相同ID合并，不宣称Windows真实混音已复现。
- type0主人沿当前装备外观action3：20步50/25ms交替，共750ms；构建重读hg000.ina action3及全部无音事件。不写演员动作/位置/HP/MP，不造伤害或攻速状态。

## root接口与视觉随机边界

`new OwnerBindPresentation(pack, {now, audioFactory, baseUrl:'owner-bind/', soundEnabled:false, volume:1, random15})`。默认`random15=()=>Math.floor(Math.random()*32768)`；注入来源只接受整数0..32767，选项索引为`value%3`。异常、越界、非整数拒绝表现且消费该可信request，不能事后补播。生产默认每次新事件采样，不能固定同一变体。

该方式仅复现CRT输出范围及余3选择方式：遍历32768输入计数为10923/10923/10922，不称严格等概率；没有复现原客户端全局seed与随机调用序列。仅影响本地视觉，不读取99尾、不触碰服务器随机/结果。首次当前可信收据、有效目标绑定通过后才抽取一次；重复事件/render/历史/恢复不重抽。`current.selectedExtra`可用于有限检查。

接口沿T956，root可直接传原`fireballBinding`：

- `reset(context)`沿`{world,epoch,generation}`，保存world引用、epoch、流代次及map；上下文改变清表现与声音。同上下文reset/null→reset仍保留去重，不可重放。
- `observe(operation,context,binding)`只接受当前context同对象、`kind:'owner_bind' / skill:10 / level:1 / status:'confirmed' / raw_result:1 / mp_observed:true / success_observed:true / epoch匹配`。root只应从当前live入口调用；明确排除HTTP/history/snapshot/prior。0、14、未知、拒绝、未决、其它级和9均零播放。256 request_id上限不逐出旧项，满则拒绝；可信收据缺绑定也消费，不让以后快照补播。
- binding沿`key/resource/entry_generation/actor/ownerCell/targetCell/targetDirection/dead`；key限既有主人目标0..1023，身份与收据相等、actor引用固定，允许原有限小数脚点。
- `retainTarget(binding)`：目标移除/换代/换actor立即清效果与音尾；即使粒子已自然结束仍检查旧音轨目标身份。同代死亡保留粒子，不覆盖死亡动作。
- `step25ms(binding)`每次调用推进一次原目标阶段；root在既有25ms loop恰好调用一次，不自动补墙钟漏帧。`drawTarget(ctx,binding,camera)`在该目标本体后绘制，零时间推进；三变体均保持基础→附加顺序和当前脚点。
- `casterPose()`、`pose()`、`cancelPose()`沿`{action:3,direction,step}`。仅type0；root继续在主人非idle权威动作/死亡冲突时cancel，不把pose写回actor。
- `setSoundEnabled`、`setVolume`、`destroy`沿现生命周期；默认静音、开启不补播。两个声音独立跟踪开始/自然结束/错误；未开始的迟到音在所属层完成或2350ms墙钟时限撤销。已开始自然音尾可继续，但离开/换代/上下文变化/静音/destroy都停止；迟到Promise/事件不能复活。

45只由公共权威状态处理，不取消有限粒子；粒子结束也不清skill_observations。正常页面、共享缓存、默认脚本、world-player、index、gateway均由root接线，本提交不修改。

## 有限验证

本树命令与日志：

```sh
python3 -B tools/build_owner_bind_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t958-assets/pack
python3 -B tests/assets/test_owner_bind_presentation_assets.py
node --test tests/js/test_owner_bind_presentation.js
git diff --check
```

Python 5组通过，无跳过（`var/t958-assets/assets-test.log`）：17输入逐项变更/缺失拒绝且无输出；完整63帧/250242像素锚点和逐帧SHA、192原步骤；原WAV逐字节；hg000 action3及时序；坏证据/profile/输出位置/已有目录/像素证明/脚本/主人动作拒绝；两次确定性完整输出及浏览器global/CommonJS同包、真实完整包validPack。

JavaScript 14组首轮通过，无跳过（`var/t958-assets/js-test-initial.log`）：严格入口/9与14拒绝、三个变体与基础顺序、flags31/63边界、1000/2350/750ms、render零推进、目标小数脚点、32768输入全范围分布、非法随机/缺绑定不补抽、默认来源每事件采样、去重/256上限/context、actor/代际/死亡/45、两次即时98、独立音轨开始/错误/自然尾/音量/静音/目标失效/迟到Promise清理。JS用保留原锚点/尺寸/步骤的单像素fixture；全部原像素由Python专项验证，不称JS fixture为原像素截图。

首次构建通过（`var/t958-assets/build.log`）。没有浏览器、全量回归、Windows或新实服验收；worktree缺共享缓存不算产品回归。持久产物`var/t958-assets/pack/`：

|文件|SHA256|
|---|---|
|manifest.json|8ea8556b265b4d4174e6fc1f7a6893c799c0cda49c1c3b4d585d691ed6fa7db5|
|owner-bind-assets.js|c9c612afbc22e6f0174dcf9bd620f3051d0558d148854ac9c513cfb721a115c5|
|0098.wav|9dc14bd9771359003a3ecc8281b5afff7be075f202e81a43c90ff9f768b610bd|

## 明确部分支持

未实现目标action2及物种动作音；不得借9/resource1动作音148、宠动作时序或未知物种时长。未实现其它主人type、其它等级、14/ef308、远端9A。未验证Windows同tick归零/删除相位、真实混音或原CRT种子序列。存活目标45自然结束、真实0/14/未决、数值伤害、完整恢复仍由root另审。有限代码交付完成后停止，不扩大范围，不push或清理树。

## root集成验收

93f6d146顺序集成8d774f5b。root重建63帧250242像素/17原源pin/192步骤，三产物逐字节核同agent；原资产5组与JS14组通过。正常页面接当前live10lv1confirmed1+MP，独立target/context，主人姿态、目标本体后双层、25ms、双98音、静音/离开/换代/历史隔离。共享缓存251→254，旧项全部hash不变。

隔离正常Chrome三附加变体共28检查通过，root目视1300ms图；注入15位视觉随机值仅作确定性分支覆盖，不是新游戏随机样本，不复现原CRT种子序列，不触发实服。原10实际06与592/593保存证据保持独立，未重放。其它等级/14、目标action2/物种音、Windows混音与原随机序列仍部分支持。默认test.sh纳入新JS。详evidence/t958-root。

本里程碑852526b0完整默认回归：Python7193运行/3跳过，265.823秒，后续JS/地图/T931缓存画布通过，整命令0。运行期间gateway/web/tests/scripts无改动；不冒充新实服或浏览器性能。T958树已归档verified bundle与6个独有var并清理，见t958-milestone-cleanup。
