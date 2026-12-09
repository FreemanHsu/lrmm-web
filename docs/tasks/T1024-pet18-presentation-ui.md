# T1024 · 宠18原版有限表现控制器

共同基线1172a03c，独占树t1024，分支codex/t1024-pet18-presentation-ui；gpt-6-astra/high。无实服权限，不再派agent。主库/Users/jun/Repos/lrmm-web只读；T1023树只读作接口参考，不覆盖其产物。

必读CURRENT、CONTRACTS有效索引、FEATURES、T923/T1016/T1018/T1020正常18协议以及web/pet-family-presentation.js、pet-target-presentation.js、正常world-player渲染、对应JS测试。T1023 builder在/Users/jun/.codex/worktrees/t1023/lrmm-web/tools/build_pet_positive_assets.py，资源schema跟该文件，不猜数据。

实现独立web/pet-positive-presentation.js（global PetPositivePresentation）、tests/web/test_pet_positive_presentation.js或现有测试目录相应新文件、本task与var/t1024有限离线证据。禁止修改公共world-player.js、gameplay-ui.js、index.html、gateway、根manifest、共享缓存、T1023树；root负责集成。新增JS可能被gitignore，必须显式追踪。缺本地缓存不算产品回归。

范围仅278Lv35→18Lv3→主人kind3/type0成功的原表现。global PET_POSITIVE_ASSETS/schema_version1，profile pet18lv3-278-owner-type0-ef190-v1；仅ef190/原script spl042，30步/2ticks每步，完成步29回frame0，下个owner清理；原宠278/mh243 action3 17步850ms，离开step6时声音169=350ms，创建ef190声音96。主人posture1请求idle保方向，不套主人action3。具体帧/方向/混合算法复用现有可靠helpers，原资源字段以builder为准。

控制器必须只响应新的当前epoch/当前caster slot+generation+resource278/level35、当前本人entry_generation/identity、实际write_started_ms、confirmed/raw_result1且MP+99+45三证的pet_positive_operation；hydrate/旧prior/重复/新entry/其它技能/未决/拒绝/14不播。合法收据确认时当前45可能已结束，允许有限一次历史施放表现但不得重开任何状态。表现只读、不改变HPMP/伤害/收益/效果状态、不发请求，不以动画时长结束权威45。声音遵守既有用户开关/音量，重置和清理不补播旧声音。有限原帧自带source/hash接口，未知素材拒绝而不生成替代。

请先给root公开接口建议（context/reset/observe/frame/draw/actorPose等沿既有），不在本树私改公共调用来适配。测试可使用明确合成当前收据和固定schema：旧代次/重复/恢复零播放、同epoch当前cast唯一播放、逻辑tick时间与两个声音/完成清理/双方向镜像/开关；离线不冒充实服Windows。完成有限交付提交后停止，root审查/顺序集成/正常浏览器目视。

## 有限交付与公开接口

独立实现 `web/pet-positive-presentation.js`，global/CommonJS `PetPositivePresentation`；不修改任何公共调用、backend、根manifest或缓存。读取原T1023 builder及完整固定schema，不构建素材替代。`var/t1024/pack-metadata.json`仅保存从原源导出的元数据/哈希/帧几何，测试自行填入明确合成稀疏像素；不是可发布资源包。

```js
const presentation = new PetPositivePresentation(PET_POSITIVE_ASSETS, {
  now: () => performance.now(), audioFactory: url => new Audio(url),
  baseUrl: 'pet-positive/', soundEnabled: false, volume: 1
});
```

- `reset(context, hydratedOperation?)`：显式生命周期清理，停止音轨并清除有限实例；同epoch/entry/本人仍保留去重历史。第二参将快照中的当前request_id（包括pending）标为已见，之后同ID事件也不补播。host仅在hydrate/entry/离线等边界调用reset；普通snapshot增量不反复reset。context=`{world,epoch,generation,entry_generation}`，world.player必须当前`entity_id≤1023,type:0`；generation是正常页面代次，entry_generation取服务端顶层原值。
- `observe(operation, context, binding)`：只转发当前可信live事件，经现有UI水位/stream过滤；不把HTTP或snapshot视为live。只接受精确固定caster、本人target、confirmed/raw_result1、MP/result/effect三证及实际write_started_ms，started/write/CD严格时序。网关bridge时间为有限非负浮点毫秒，**不使用整数身份校验器限制时间戳**。仅整数epoch/代次/id使用uint。缺当前binding也消费合法ID，不能后续补播。
- binding=`{caster:{slot,generation,resource:278,level:35},target:{kind:3,id,entry_generation,type:0},casterActor,targetActor,logicTick,mapWidth,mapHeight,casterAction,targetAction,casterDead,targetDead,targetDirection}`。targetActor由host绑定当前sim.player，casterActor绑定当前活动槽，targetDirection为当前主人0..7方向。对象、身份、地图尺寸必须持续同一；host每次从当前权威world重建binding。
- `retainActors(bindings)`撤销失效绑定；`step25ms(bindings)`只在实际逻辑tick增加时推进一相，不按wallclock补帧。`casterPose(binding)`返回`{action:3,direction,step,pet_skill18:true}`；34ticks/850ms后为空。`targetPose(binding)`仅请求`{action:0,direction,pet_skill18:true}`，保持创建时主人方向，不覆盖新动作/方向或死亡，也不冻结idle帧。pose均由host正常绘制override消费，不修改Actor。
- `drawTargetAfterBody(ctx,binding,camera)`接主人正常Y队列身体之后，复用LowFireballPresentation.helpers原marked RGB565混合。只ef190/spl042；30步每步2tick，第58tick进入completion29即回frame0，第59tickowner清理。render自身不推进。
- `setSoundEnabled` / `setVolume` / `destroy` 沿现有公共声音开关；默认静音。创建一次96，离开宠action3 step6的第14tick/350ms一次169；静音时错过的事件永不补播。取消/换代/销毁使迟到onplaying或promise不能重启音轨。

固定pack通过schema1/profile、11原源sha、evidence sha、全部脚本/步骤/帧几何、8方向原帧及两音轨元数据精确核对，并检查全部像素形状、坐标、顺序和数值范围。未知/缺失pack不创建表现，`limitations`含invalid_asset_pack；像素真实性由T1023原源builder及根manifest校验负责，不声称浏览器逐像素加密验真。构造时依赖已加载的既有LowFireballPresentation helper。

收据只说明历史施放已确认。当前45已结束仍可播放一次有限历史表现，不读或写当前效果表、不重开18:5，不按动画时长结束权威45；无网络、HP/MP、伤害或收益写。请求去重有每entry最多256笔的明确限制。动作/声音Windows同tick相位及实服仍未验证。

## 离线验证与原失败

`tests/js/test_pet_positive_presentation.js`使用固定原schema和明确合成收据/像素。首次13组12过，唯一失败为测试误用普通RGB555及alpha255预期；既有marked RGB565保留目标alpha且blue165，修正测试，不修改helper。原始逐字日志保存在 `var/t1024/test-initial.raw.log.gz`；可读 `test-initial.log` 仅删除了原输出空行的尾空格，以便通过diff检查。之后13组含真实T1023资源pack只读兼容均通过，见test-final.log。

root早审指出实际bridge.now为浮点毫秒，已将三个时间字段改用独立finite非负安全范围校验，新增2252331675.836708形状及NaN/Infinity/负数/boolean/null/越界拒绝。最后14组全部通过，见test-time-review.log。覆盖：旧epoch/owner/entry/caster代次、hydrate及重复、缺证/14/拒绝、两个声音和精确完成清理、双方向镜像、只读45/HPMP、逻辑tick非wallclock、动作撤销、声音开关/音量和迟到回调清理。

执行：

```sh
T1024_ORIGINAL_ASSETS=/Users/jun/.codex/worktrees/t1023/lrmm-web/var/t1023-assets/pet-positive-assets.js node --test tests/js/test_pet_positive_presentation.js
node --test tests/js/test_pet_target_presentation.js tests/js/test_pet_family_presentation.js
```

既有两模块31组通过，见related.log。未设置T1024_ORIGINAL_ASSETS时，仅原包兼容一组明确skip，合成测试仍可独立执行，不将本地缓存缺失算产品回归。没有HTTP live、SQL、浏览器/Windows、服务进程或其它工作树写入。原18实际施放仍待root负责。只交付上述独立新增文件；完成提交后停止，等待主验与正常页面顺序接线。
