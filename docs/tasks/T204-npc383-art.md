# T204 · NPC383 原资源导出

2026-12-07；任务起点 d5ba01e，交付基于共享工作树的独占文件，未提交。有限实现完成，待 root 集成和浏览器验收。没有游戏、网络、SQL、配置、进程检查、Git 操作或 system.dat 读取；原源仅已知精确 EXE、ASM、N0383.sct、np028.ina/an，未扫描客户端目录。

## 结论与接口

NPC383 的客户端描述名为「莫纳斯」，第三字段28经原 NPC 加载路径指向 `np028.ina`，该 INA 的 layer0 指向 `np028.an`。与 monster383 或 mh383 没有映射关系。这里不改变服务端名称或交互策略，不开放任何 choice。

`tools/build_npc_assets.py` 是独立、显式 `client_root/output_dir` 的构建器；注册表目前只审核383。它按资源注册表解密 SCT、解析 INA 与 AN、解析层顺序/方向/镜像、保留原帧和透明像素、打包图集；未来扩展需新增审过的指纹与映射，不自动猜资源。图层特殊效果/非零辅助偏移/INA事件/未登记源均拒绝。纯导入、映射与引用解析不需要 Pillow，不读取本地配置；实际导出延迟导入 Pillow，并复用 `research_core_icons.an_frames`、`build_core_icons.decode_words` 与 `ina.resolve`。不导入有配置副作用的 `decode.py`。

专用输出 `var/t204-npc-assets/`：

- `npc-assets.json`：顶层仅 `npc:383`；条目兼容 gameplay 的 `atlas/textures/clips`，另带来源与限制。
- `npc-assets.js`：`window.NPC_ASSETS={"npc:383":...};`，root 可显式合并至 GAMEPLAY_ASSETS。不覆盖既有 monster 数字键。
- `npc/383.png`：718×176，4张178×176原帧，2像素隔离，不缩放、不裁切归中。
- `npc-assets-validation.json`：全部精确源hash、范围与限制。
- `source-evidence.json`：独立研究脚本生成的固定源hash、精确代码区间摘要、INA引用，非自动web资源。

`atlas` URL为 `npc/383.png`。只有 `clips['0:0']`，方向数1；消费者对其它朝向应采用该唯一方向，不合成8个镜像方向。纹理 `dx=-97, dy=-144, w=178, h=176`，包括一次原绘制偏移-7，消费者不可重复加-7。原AN坐标单独保留在 `source_bounds=[-97,-137,81,39]`，成图anchor `[97,144]`。每纹理 parts 保留layer0/frame0..3/mirrorfalse。`placement_offset`仅解释已应用偏移。

## 精确原源

|文件|SHA256|
|---|---|
|MixMaster.exe|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|client-disassembly.txt|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|data/script/N0383.sct|`abde6e37c8ec50328b3ef4c765337ac2730650a5787e14a3748cf3e36f9dc33a`|
|data/sprite/np028.ina|`deb35987a9b282173593f307f4f080aebf25ce4d750cfcb66ad1e4980ada63f6`|
|data/sprite/np028.an|`2200f1a6b64b47886a9e94ec87f1f7fb0db690088aba238477d4f563aa5a9bc0`|

前三个源位置沿T199与tools/research_inventory.py；资源均位于已知客户端 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`，ASM为 `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`。SCT解密行严格为 `383<TAB>莫纳斯<TAB>28<TAB>5<TAB>0<TAB>51<TAB>0`。

## 原码映射与表现

|定位|可证明的行为|
|---|---|
|4215d9，42169d|N%04d SCT加载；第三字段写每条NPC表+3c，表基6370a4，stride4c8|
|4115e3..411653|kind5分支；resource×4c8+6370e0读取sprite，再引用5387c0+sprite×4|
|42d550..42d5ed|按sprite的slot加载；42d5d4第三参2；42d5de调用45ade0后存slot+28。sprite20..27有特殊重载条件，slot空时任意该路径资源进入加载，不能误读为只支持≤27|
|45ae97，45b734，45aec6，51d308|从原PE直接读跳表index2=45aec6；推入np%03d.ina字符串，28→np028|
|45cc80..45ce15|NPC INA绘制按order遍历、检查enabled与flags高4位>1、解析direction/rotation/bank、AN帧；本资源仅layer0/flags32/aux0|
|41e8a0..41e8e0|NPC屏幕坐标y先减camera_y，再减7，送45cc00；导出dy已包含此项|

INA只有action0，12逻辑步；实际帧序列 `[0,0,0,1,1,1,2,2,2,3,3,3]`。directions=1，layer0 stride4/banks0，只有一个有效AN名np028；方向0不旋转、不镜像；8层其余均关闭。AN共4帧、无空帧，原尺寸和锚点一致。透明由原scanline跳过像素确定，opaque zero不当作透明。颜色采用仓库既有普通RGB555源解码；未宣称Windows活动显示格式或屏幕像素已比对。

## NPC专属时序

沿T010已验证的40Hz调度链追加NPC分支：42f608设置40Hz；44d740得到25ms；44d7c3调用场景+8；原场景虚表51c15c=47c790，47c8bb无条件进入478da0。42d635..42d667把NPC登记到8a124c列表；478dd1..478dfd遍历同列表，478df2调对象虚表+c；NPC构造41ec8f赋虚表51bc20，从原PE读51bc2c=41e520。因此不是看到25ms主tick就套pet速度。

41e555每次写阈值2到对象+44，41e57f增加+42，达到阈值时41e596增加INA step（+3e），+42归0。N0383第四字段5经4216ba写NPC表+3e（绝对6370e2）；41e563非零时开启deadline门。动画结束41e5b2归step0，41e5b8..41e5bf写 `GetTickCount()+3000`；41e56f..41e575在 `now<=deadline` 时不推进计数器。

理想25ms逻辑时钟下，每INA步50ms；每AN帧连续引用3步，因此正常AN帧驻留150ms。首轮12步共600ms，然后回step0并多停3000ms；之后循环周期3600ms。重置时counter0，deadline到达那一tick仍跳过，deadline+25时counter1、deadline+50时才进入step1。因此重置后的INA step0持续3050ms，AN帧0（steps0/1/2）合计3150ms；其它AN帧各150ms。

导出clips.steps先列12项 `ms=50/ina_step=0..11`，再追加 `texture=0,ms=3000,hold='loop_pause'`；末尾hold紧接下一循环常规step0，相当于原step0总3050ms。该追加项有明确hold标记，不冒充第13个INA步。`duration=3600`、`ina_steps=12`、`loop_delay_ms=3000`。独立原counter/deadline模型每25ms验证7800ms全部取帧，与导出循环一致；边界149/150、599/600、3599/3600、3749/3750均验证。

这是理想静态时钟模型，不是Windows实测：首次实体出现时的原计数器/墙钟相位、渲染延迟、GetTickCount回绕和补步卡顿未复现。元数据 `timing.phase_verified=false` 并保留上述限制；从网页实体elapsed0直接起播不承诺与另一原客户端同相。

## 验证与交付边界

实际执行：

```sh
.venv/bin/python -B tools/build_npc_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t204-npc-assets
.venv/bin/python -B tools/research_npc_art.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --client-asm '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt' > var/t204-npc-assets/source-evidence.json
.venv/bin/python -B -m unittest discover -s tests/unit -p test_npc_asset_mapping.py -v
.venv/bin/python -B -m unittest discover -s tests/assets -p test_npc_assets.py -v
```

5个纯unit、5个原源asset测试通过。asset测试使用另一已有参考decoder逐像素比较全部4帧RGBA，覆盖透明/不透明与锚点；验证12引用、唯一方向、来源hash、初轮与循环暂停边界；指纹不符不发布输出。unit验证命名空间、未审核ID拒绝、纯import不加载Pillow/config、原镜像银行算法、隐藏层、特殊效果/事件拒绝与SCT身份错误拒绝。已查看导出的4帧图集，显示背包装备的猪型NPC，未进行Windows显示截图对照。

图集SHA256 `ce754eb0d9924dd135d4071b95ff48c1de242f1fc1985916fdd3d8fdfe154ab1`；catalog JSON `2bcc90689913b1fca40d358ee7574c14c0da07e72251fde9e9a9652aad7d040d`；JS `c29284cc0bf899ae9c15fcc21ed164d899f65d019a998c6f2a64b6ec69a12403`；source-evidence `5a8cbccd13825e5442ecde6fbe6ecf997de391746c58ca9efa7160d6381cf298`。

没有改公共web/scripts、共享缓存或网关。root负责显式构建清单、页面引入、NPC命名空间选择、单方向fallback、浏览器和真实实体验收。本任务仅交付NPC383美术，不是全部NPC资源/交互完成。
