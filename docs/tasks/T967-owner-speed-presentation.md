# T967 · 28速攻术本人3级一次性原表现

基线 `2e53d000`。独立builder和JS模块；不修改旧资源parser、旧self入口、world-player、index、公共测试注册或缓存。原证 `docs/evidence/t965-speed-presentation/source.json` SHA256 `96658d2d4a6b27994429aaf7d7652465d1c470fe0892e50753d18bdb8b810c34`，已读report/probe/T961。

固定profile `owner28lv3-spl292-ef256-ef556-double-v1`。builder验证证据与10个原文件SHA，spl292槽、完整ef256 INA（保留关闭层2残值）、启用层0到ef556别名、16帧204254个marked RGB565稀疏像素逐帧摘要、hg000 action3与PCM237。仅导出启用层0；不借原脚本头MP60覆盖当前已核70MP。spl290/291只用于10源pin，不导出其它级。

正常包为 `manifest.json`、`owner-speed-assets.js`、`0237.wav`，JS全局 `window.OWNER_SPEED_ASSETS`。builder只允许本checkout `var/t967/`下全新子目录，拒绝覆盖、源重叠或符号链接；没有共享缓存发布入口。root负责将已验包接入正常页面。

## 固定公共接口

`new OwnerSpeedPresentation(pack, {now, audioFactory, baseUrl:'owner-speed/', soundEnabled:false, volume:1})`。

- `reset(context)`：context为root原healContext同引用 `{world:liveWorld, epoch:live.epoch, generation:live.generation}`。保存world/map/entity/epoch/generation身份；清当前粒子和声音。相同身份reset保留去重，消费 `world.skill_operation` 的28非pending终态。
- `observe(operation, context, binding)`：仅当前context同引用、live `kind:self_effect / skill28 / level3 / target:self / confirmed / raw_result1`；MP/99/45三证全true，expected恰为 `{mp:70..65535,cost:70,effect:13}`。拒history/snapshot/prior_session/HTTP/66、未知级/result。root只从可信live事件调用，不从HTTP或同步快照调用。
- binding固定 `{actor:sim.player, entity:liveWorld.player.entity_id, entry_generation:live.epoch, type:liveWorld.player.type, action:gameplay.action('3:'+entity,actor.action)??actor.action, dead:player.hp===0||player.status===1, logicTick:Math.floor(sim.time/25), effects:liveWorld.skill_effects}`；位置取 `actor.pos`。entry_generation是root以epoch表示的当前入图绑定，**不是服务器raw字段**。本人固定type0。`effects`必须是world当前对象，结构完整、同epoch/entity/kind3，无重复/矛盾effect，当前含28:13。没有资格布尔绕过。
- `retainActor(binding)`：每事件/render前由root调用；演员引用/entity/entry_generation/type改变清全部视觉及该actor声音；world/map/epoch/generation改变使context失效。移动、dead、权威action非0仅永久取消本次pose，有限粒子仍随同代本人当前位置绘制。
- `step25ms(binding)`：root每逻辑25ms恰调用一次。logicTick仅验证合法绑定，不从wall clock推导、不自行补步。双实例独立timer/step/completed/removed；tick29为frame14，tick30归frame0并completed，tick31清理。render不推进。
- `drawAfterBody(ctx,binding,camera)`：放本人Y队列本体后层。两份顺序完整get/putImageData，第二份读取第一份结果；沿原marked公式加法、OR和16bit截断，不改为alpha合成。
- `casterPose(binding?)` 返回 `{action:3,direction:0,step}` 或null；当前装备avatar仍由root正常绘制。20步50/25ms交替，tick30无pose。`cancelPose()`只取消pose。
- `setSoundEnabled`、`setVolume`、`destroy`：默认静音；每份创建独立请求0237，音轨800ms，不在视觉750/775ms时截断已经播放的声音。pending音频满800ms拒迟到；reset、换代、mute、destroy清理并防迟到Promise复活。

可信terminal首次消费request_id，即使缺当前binding/effect或已结束也不补播；256项满拒绝，不淘汰后重播。45开始不是一次性表现触发器；45结束不删在播有限粒子；粒子结束不写45状态；先收到结束后才确认的terminal消费但零播放。模块不写operation、world、binding或actor，正常技能UI与收据仍由root维护。

## 有限验证

仅在专属工作树执行：

```sh
python3 -B tools/build_owner_speed_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t967/pack
python3 -B -m unittest discover -s tests/unit -p test_owner_speed_assets.py
node --test tests/js/test_owner_speed_presentation.js
```

构建16帧204254像素；Python 4/4，JS 12/12通过。JS可用 `OWNER_SPEED_ASSETS=/absolute/isolated/owner-speed-assets.js` 指定root独立构建包，默认读本checkout `var/t967/pack`，不读共享web缓存。验证原pin/alias/全像素重建、双实例双声音、render零推进与29/30/31、真实原frame0全部像素的两次顺序marked混合、方向/pose取消、只读输入、完整当前effect门、45状态独立、去重256、换代、pending/迟到音频与800ms边界。

未运行全默认、Chrome、网络、SQL、账号/配置或实服。未重放28；已有实际595、独立恢复597/598和offline599不受影响。Windows原同tick相位与同音混音未测；root正常页面、缓存、浏览器和最终集成验收另行完成。本交付待root验收。
