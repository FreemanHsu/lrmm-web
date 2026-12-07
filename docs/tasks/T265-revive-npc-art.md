# T265 · 057 三个候选 NPC 的原版外观

2026-12-07；root 分派基线 `23bc840`（分派声明，未运行 Git）。有限本地实现与验证完成，待 root 审查、公共缓存整合和浏览器验收。仅修改分派的两个工具、两个测试及本报告，新增专属 `tests/fixtures/t265-npc-art/`；构建仅写 `var/t265-npc-assets-build/`。未改网关、网页手写代码、共享缓存、服务政策或总进度，未提交。无联网、游戏、SQL、console、进程检查、运行 journal 或凭据读取；原客户端只读精确 SCT/INA/AN、EXE 和固定反汇编。

## 原源结论

|resource|原名|SCT 第三列 → INA → 有效 AN|菜单类型|循环标志|正文数|
|---|---|---|---|---|---|
|16|合成助手|3 → np003.ina → np003.an|4|5|8|
|17|合成助手|3 → np003.ina → np003.an|4|5|7|
|28|恢复宠物|3 → np003.ina → np003.an|4|5|1|
|383（回归）|莫纳斯|28 → np028.ina → np028.an|51|5|0|

三份新增 SCT 与 T227 完全一致；资源28不指向 np028。每个实例仍有自己的 `npc:<resource>` key、resource、原名、SCT 指纹和 atlas URL。它们共用原美术，但不是同一服务实例或网络索引。没有读取同号怪物包、np618/np620 或本轮范围以外的 NPC SCT。1348/1420 仍不在美术注册表；其原客户端51与历史DB4冲突未解决，没有升级为type4或授予服务权限。

原客户端的独立 NPC 寻址沿 T203/T204：`42169d` 将第三字段存入NPC记录+3c，kind5的 `4115e3..411653` 读取该字段，`42d550..42d669` 经 loader type2、`45aec6` 的 `np%03d.ina` 加载对应美术；与怪物数字命名空间无关。

本轮补录 `4216cf..4217ce`：第五字段存+3f，第六字段存+40（`4216dd`），第七字段存+41（`4216f7`）；按+41读取正文，随后 `4217a4..4217ad` 对1<type<51读取一条菜单。因此已观察的三份type4文件分别为首行+8/7/1正文+1菜单；383/type51只含首行。parser只允许当前已审type4和51布局，不宣称通用支持所有SCT类型；严格校验文本行七列、后六列为空及正文/菜单数量，不静默丢掉尾行。解码保持strict GB18030、原名原字段，不建立服务策略。

## 新增原文件指纹

|文件|字节|SHA256|
|---|---|---|
|data/script/N0016.sct|692|`188286fd7d8d33474513f5ebb04b2c50aa48fe176c8ff50cea2329d443178914`|
|data/script/N0017.sct|581|`a3118879511c898cc9805bd878e4111d60b79703b2903cde875d2de6e254b93e`|
|data/script/N0028.sct|125|`fde02623c2873603aaf4d7ef114ccdf7e1b8c8e643b7dbefd05eeecd3c5a3e6b`|
|data/sprite/np003.ina|1680|`54f471c1034d20bc4b91e6389fb35ea2728084f491ec55fdc3c0b06e8d52803d`|
|data/sprite/np003.an|23484|`3b7b36d5eaac871ed924999c3e45a38a0d31ce5cf6fc4e2ad09c9992cbd778c8`|

原根目录 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`。EXE SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`，ASM `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt` SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。完整10个原源指纹（含383回归）和13个代码窗口在 fixture 内；全部实际存在，缺失集合为空。

## 原图层、偏移与 Hold

np003只有action0、方向数1、layer0开启；stride4/banks0，图层order0/flags32/rotation0/aux全0，事件全-1。16个INA逻辑步按 `[0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3]` 引用四帧，无合成方向或镜像。四帧源边界(x,y,w,h)分别为 `[-15,-94,39,102]`、`[-15,-94,37,102]`、`[-15,-94,36,102]`、`[-15,-94,37,102]`；不裁切或归中。NPC绘制原偏移y-7只应用一次，所以每纹理 `dx=-15,dy=-101,anchor=[15,101]`。

复用T204原NPC更新链：40Hz/25ms逻辑tick，阈值2，每INA步50ms，四步一原AN帧，所以普通帧驻留200ms。第四字段5为非零，原 `41e520` 动画结束回step0并设置GetTickCount()+3000，now<=deadline不推进；因此16步首轮800ms，附加3000ms step0 Hold，循环总3800ms。首轮无开场暂停；重置后INA step0总3050ms、AN帧0合计3200ms。导出末项仍为 `{texture:0,ms:3000,hold:'loop_pause'}`，不是第17个INA步。

383保持原12步、600ms首轮、3600ms周期和原锚点。没有复制特定NPC renderer，统一 `compile_actor`、`ina.resolve` 和普通AN解码器处理四个资源。

## 构建与索引接口

`build_npc_assets(client_root,output_dir,resources=None)` 默认构建当前全部审核资源 `[16,17,28,383]`；显式 `--resource` 可选择子集，未知/重复/空集合拒绝。原 `build_preview.py` 的既有无资源参数调用将在root后续运行时纳入三者，本任务没有运行它。构建逐一核原源hash、sprite、menu_type和所有有效图层引用，通过全部校验后才发布PNG及目录；缺源或指纹改变不会先发布部分选择。

目录schema及profile保持 `1707-npc-original-rgb555-v1`；产物 `NPC_ASSETS['npc:16'/'npc:17'/'npc:28'/'npc:383']`。三份新PNG均155×102、字节相同，仍分别保存 `npc/16.png`、`npc/17.png`、`npc/28.png`，避免资源身份混淆；暂未做跨资源文件去重。JSON及JS目录位于 `var/t265-npc-assets-build/catalog/`。

研究工具现在接受可重复 `--resource`，默认研究全部审核项，输出 `mappings['npc:<resource>']`、INA引用、原AN边界、独立scanline参考decoder的逐像素词序列hash与不透明像素数；不将导出图像反过来当期望源。新增fixture为这次实际运行的静态证据，不包含服务认证或运行数据。

## 已执行验证

```sh
.venv/bin/python -B tools/research_npc_art.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --client-asm '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt' > tests/fixtures/t265-npc-art/source-evidence.json
.venv/bin/python -B tools/build_npc_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t265-npc-assets-build/catalog
.venv/bin/python -B -m unittest discover -s tests/unit -p test_npc_asset_mapping.py -v
.venv/bin/python -B -m unittest discover -s tests/assets -p test_npc_assets.py -v
```

7个unit、10个asset全部PASS。验证独立命名空间及1348/1420拒绝、多行type4布局和损坏布局、纯导入无Pillow/config、镜像/隐藏层/不支持效果拒绝；三资源的完整16步引用、每帧所有RGBA像素/透明度/锚点/不同宽度、每25ms三轮原counter/deadline模型、199/200、799/800、3799/3800、3999/4000边界；缺失/篡改新SCT/INA/AN不发布任何已选资源；383全部旧用例和PNG字节指纹不回归。源四帧不透明像素数2178/2171/2162/2171。

已查看新生成155×102四帧图集：绿色头发、粉色服饰的人形NPC，四帧保持透明周边。此为本地图集检查，没有浏览器、实服或Windows原客户端截图比对。当前Windows显示格式、首次墙钟相位、卡顿补步、GetTickCount回绕仍未验证，`phase_verified=false`；静态外观不表示当前地图存在该实体、菜单可打开、税值新鲜或复活已获授权。root负责公共缓存更新与浏览器视觉验证。

## 工作树与交付指纹

|文件|SHA256|
|---|---|
|tools/research_npc_art.py|`dc1e6e102fe8a1a5fe4a8394abf5475f4253f387325db1bc5ec3b182c77aec41`|
|tools/build_npc_assets.py|`043df3921cf97b244fd96da5248c918b47a2c19437db7ab86ddcf8d85d278323`|
|tests/unit/test_npc_asset_mapping.py|`8c0080835efde47625117eca12fb2ce843f8458f1af44ee1e113c9555eef4f13`|
|tests/assets/test_npc_assets.py|`c3cf82a134393c2f4a09e6a021a38982ace5ca8a8fec146fede9227420b127a3`|
|tests/fixtures/t265-npc-art/source-evidence.json|`509fd62aa59e1b03fd395670380e5a90308cb8f6b63cb3664523fc11dd1d0b6f`|
|catalog/npc-assets.json|`0474c490cb40277455460d9c8b479e1a8431877c8356cc35465b8fac57a120df`|
|catalog/npc-assets.js|`c50a31ae74c48189e21d58e5535717304e6fab9310ba30bc5c361cde893bbe96`|
|catalog/npc/28.png（16/17同）|`b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c`|
|catalog/npc/383.png|`ce754eb0d9924dd135d4071b95ff48c1de242f1fc1985916fdd3d8fdfe154ab1`|

## root集成复核
root实际重跑研究，10原源/13代码窗口的完整JSON与fixture逐项相等；上述5份交付源码/fixture SHA全部复算一致。7unit+10assets复跑通过，已独占用同一builder更新web公共缓存及assets-manifest的7个NPC产物；未重启网关、未改服务政策。浏览器验证另记T267，不将原源像素比对当作Windows运行对照。
