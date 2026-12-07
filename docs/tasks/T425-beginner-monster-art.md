# T425 130区域已见怪物原始造型

基线 `d5573b67e099dd49f4118b64758c60e19db68b55`。本任务只改 `tools/build_gameplay_assets.py`，新增一个原资源测试文件和本文；原目录只读，生成物只在本任务 worktree `var/t425-beginner-monster-art/`。没有操作主库缓存、18800、游戏、SQL、进程或凭据。没有重新研究地图/路径/角色移动。

## 实际范围与接口

T415 `entry_visible_entities` / `latest_visible_entities`、T419 allocate / reentry 的可见 kind4 资源并集均为 **1、2、3、4、5、204、205、206**。T415 `01-normal-map.png` 可见对应临时圆点；已目视原证据。kind5 NPC383不纳入数字怪物命名空间，仍由独立 NPC 包负责。

|资源|原SCT名称|AN/INA|启用层|动作/方向|
|---|---|---|---|---|
|1|泡泡龙|mh001|0|0–5 / 0–7|
|2|黑球球|mh002|0|0–5 / 0–7|
|3|猫尾球|mh003|0|0–5 / 0–7|
|4|天使球|mh004|0|0–5 / 0–7|
|5|琥珀球|mh005|0|0–5 / 0–7|
|204|苹果球|mh006|1|0–5 / 0–7|
|205|灵球|mh007|1|0–5 / 0–7|
|206|圆圆|mh008|1|0–5 / 0–7|

默认保留旧资源372、373、374、419、1318、2034、2035，再补这8个，合计15。`--actors ID ...`完全替换导出的actor选择；`--add-actors ID ...`在默认集合上扩展；二者互斥，按首次出现去重。严格正十进制ID；未知SCT ID、缺原文件、非法AN索引、非单启用图层/不匹配图层源都明确报错，不代填图像。此次没有遇到多层INA，不扩大未知合成规则。已有输出目录中未再引用的旧PNG不会自动删除，但新JS只包含指定集合。

原SCT→mh映射、AN RGB555透明像素、INA direction offset/rotation/bank/flip及frame offset复用已有解析；保持`window.GAMEPLAY_ASSETS`、`atlas/clips/textures`结构，`GameplayUI.sprite`无需接口改动。`build_preview.py`仍直接调用无参数`build()`，因此完整构建自动包含这批资源。新增`--output-dir`使独立构建不依赖修改全局目录。

## 可复现构建与验证

从本任务worktree运行（整合后root可按实际cwd运行；这里只写独立var）：

```sh
LRMM_CONFIG=/Users/jun/Repos/lrmm-web/config.local.json PYTHONDONTWRITEBYTECODE=1 \
 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/build_gameplay_assets.py \
 --output-dir var/t425-beginner-monster-art/default

LRMM_CONFIG=/Users/jun/Repos/lrmm-web/config.local.json PYTHONDONTWRITEBYTECODE=1 \
 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/build_gameplay_assets.py \
 --add-actors 2 --output-dir var/t425-beginner-monster-art/repeated

LRMM_CONFIG=/Users/jun/Repos/lrmm-web/config.local.json PYTHONDONTWRITEBYTECODE=1 \
 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover \
 -s tests/assets -p test_beginner_actor_assets.py -v

# 显式子集示例（测试已用2、2验证去重、独立输出及同源字节一致）
LRMM_CONFIG=/Users/jun/Repos/lrmm-web/config.local.json PYTHONDONTWRITEBYTECODE=1 \
 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/build_gameplay_assets.py \
 --actors 2 --output-dir var/t425-beginner-monster-art/explicit
```

四项定向测试 **4/4通过，10.129秒，无跳过**。真实原文件通过独立`research_core_icons.an_frames/pixels`解码，与导出每个纹理逐像素比对RGBA，同时验证anchor、flip、atlas边界、每个INA动作/方向/步对最终texture引用以及源/产物哈希。所有15资源共 **3,256纹理 / 720 clips / 10,888步引用**；新增8个各212纹理、48 clips、672步引用。缺失动作、空原帧、越界frame引用均为空。非法ID/未知ID零发布；CLI显式覆盖2并重复2产生单资源且像素/metadata与默认包一致。

旧基线构建保存`baseline/`及`baseline-builder.py`：原7张PNG、items.png、game-catalog.js/json逐字节不变，原7个actor metadata完整相等。默认输出与`--add-actors 2`去重重建所有输出（含validation）逐字节相同。保留原物品图标缺失17项：349、350、351、352、353、385、406、407、408、409、416、418、433、434、442、443、444；本任务未改变其映射。

已目视`default/gameplay/2.png`原始导出图集与6张接触图`contact-action-0.png`至`contact-action-5.png`：每张展示8资源×8方向、对应动作中间步、脚下原点；造型/透明边缘与方向一致，死亡动作原图灰色保留。接触图只用于检视，不作为运行素材。生成脚本`inspect_artifacts.py`已归档。

## 指纹与交接

全部本地档案：`/Users/jun/.codex/worktrees/t425/lrmm-web/var/t425-beginner-monster-art/`（约28MB）。`inspection.json`包含基线逐文件等价、重建等价、缺失列表及证据来源哈希；`default/gameplay-assets-validation.json`包含每资源frame/clip数量及全部原文件/产物哈希；`archive-manifest.json`列出整个档案。清理本任务worktree前，root先归档该目录，尤其接触图、检查脚本、日志和基线产物，再执行里程碑的集成/停写/独有成果核查。

生成包可直接交由root在主库独占构建、更新缓存清单及正常页面验收。本任务未宣称页面/实服已验，未写主库cache。完成后停写待审查；不自行清理分支或工作树、不推送。

范围仅已见130资源及原7资源，不是全怪物。保持已有默认50ms步长；未还原原客户端具体怪物速度、状态持续时间、攻击450ms触发窗口、墙钟/帧同步、特效/颜色变体和全战斗表现；没有用静态资源测试冒充这些时序验证。

本次validation SHA256：`85d36037fb7e966263692b553e79162d11d9b480afdad3748dfd6fb38b742a42`。

证据报告指纹：

```json
{
  "t415-beginner-growth-01": "f48a431c4a6c76d6d067cca9a6a82afeeb26750449bb4d3cb9ad031e19accdb8",
  "t419-allocate-01": "ca695cb172745bf9e34c7ce288be2ed1432e40cbf006c0a576c34e23caf937b7",
  "t419-reentry-02": "9c48923366ae598a9cf2f93977d96e61df1370e7dc97d761f1b46a8e64b51c9d"
}
```

原文件指纹（SCT及全部覆盖AN/INA）：

```json
{
  "script/monster.sct": "accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820",
  "script/item.sct": "57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323",
  "sprite/it000.an": "1032453d5f6951818d703fb61585cb0c9a1f655d67f9f5742b56a21f0bb89d9e",
  "sprite/it000.ina": "e1f3107b42a2b8a454d1f662782492ee9612a9ea94c251605f31d4505e8ca6b6",
  "sprite/mh001.an": "700ce52a4667921accf31b3dfc062c247cf8094d8a5bc0f3b40e60975fedf2e2",
  "sprite/mh001.ina": "f8cb777e157016200e53f56afca253ccf8648bc3d3b18aead5015b6bf8ac3515",
  "sprite/mh002.an": "d61831f23c5e344785b264e8e98f5e93056f124665ac2acd5c7f4440420b047e",
  "sprite/mh002.ina": "5330f5abe24c3fedc92e7a5b8b1a80e2c3892aaa23a76c2acdf5679044e738b6",
  "sprite/mh003.an": "d7be0ac0260e1bab32a3f0969aafdd1f475b701f05c587ff586cfc862ba3d050",
  "sprite/mh003.ina": "5119b3482942e4846997f77bfe1f04d91e4ade94357ca593201463bedb51405c",
  "sprite/mh004.an": "d28017e777b19f1ec7bd9fb9ac1063eaf14244aee9cc8897ffe3b3f623d5337b",
  "sprite/mh004.ina": "2e99e99b9c3a88437907588d67ac630cd715a7b9f8463e61a3e33b52bcc30cc8",
  "sprite/mh005.an": "b3272db166845c67e0b4eb02a903d063c640c12f9412f392b7ea1ecd15cafce7",
  "sprite/mh005.ina": "a59f9ec586f6a103b4a281d5bd0b9f81e6961bb3fb32c1098a203dc26b9f8177",
  "sprite/mh006.an": "1ca75a2dbccfea7a019c28915ae03f308e16c17369f6b52800ba8d0ef2b9dae3",
  "sprite/mh006.ina": "27bc62f4b3d5bfde6f09c2f0311ebbf42a400d1967cf3164ba3b0895b3060a7b",
  "sprite/mh007.an": "87667fee1068875ce1cee87da4b540b1fb4da0dfab56ec796174f1380d531f94",
  "sprite/mh007.ina": "3fcfcc97ff2c12f1a6bca8e5f1b1563bc0c0ac3783861dfd78c64070f03f5b47",
  "sprite/mh008.an": "c9c47529f2deeae84a8f8e29dcaf2c713de421a2d497473975b78da9978b412a",
  "sprite/mh008.ina": "8ff0edd6c60299c24c0f8106336049fd8907502bd8ea16a26b0ee5333a2f8342",
  "sprite/mh269.an": "acb0f7e9dd9a69fa226873d3691785c07b6c334bc019058a50fba465a911d560",
  "sprite/mh269.ina": "60b9aa4b9fb1ee09bd7d8df251200737fc29046694c4910661c043b2a1520283",
  "sprite/mh270.an": "ce472f7f0be321e138a85cb49f28f4ed968707e382299b1e550515563e43776f",
  "sprite/mh270.ina": "6da29f269f4321b5a74b1e8aac4c3df247f72b6f450e4357ad164f72b8d898d0",
  "sprite/mh521.an": "099364d83f001ab8531afbe72bd884debbb335cd9ebd2c44aaf8ffaa88923b0f",
  "sprite/mh521.ina": "e73ebf501623357342e3dec0376428c63f3d2c39768ec874c6b1d0e2e3239034",
  "sprite/mh537.an": "49817f78ae4012acc652ab39b6175e50250a8bbcb1b0176918f59155323f4e35",
  "sprite/mh537.ina": "a3e54ee7ace7fa5e38d2f9380e2a961c6ccf9d3caba4df792fdc1eabe87131e7",
  "sprite/mh731.an": "74a476a3ce3dcf6f1ca0a2c334b56ca1363b884a48e75e13c58b5abc845ebc40",
  "sprite/mh731.ina": "f033f225747744863fea084c6ef52c9686ad7a582ddf61fb010d9a63da1fd905",
  "sprite/mh735.an": "c6b3aeca5274c93b05ee5816f319339179ab0062455c76d382cf6f73f5abcd5c",
  "sprite/mh735.ina": "e26b03ca2517dfd691d36745d9890dd4fda8be617ea3f66295a901da3f5bc5e4",
  "sprite/mh766.an": "72e900b1c2c9bcdbe571ae4807950693274ea556205996c53e4e7a05fdd5cf7b",
  "sprite/mh766.ina": "15abf8df5b6c87176083153cd2dbe9846205c9d8731ceebc477acd12436f2f93"
}
```

产物指纹：

```json
{
  "game-catalog.json": "ad0695665853abcda990e53a7f52b0a0a206cb93c469af0d0b60569a73143108",
  "game-catalog.js": "d3539d447ffd45eb3b64dc69654a0746de74eefd550e86e77339baad2621827f",
  "gameplay-assets.js": "e6c4136fd2652251a6f9e2a7ef100f5f4981c10f75fc7e9741fc39d11c3eefe8",
  "gameplay/items.png": "63f99e8a16098706df95f1af139bad25a93ec7fdbaada9dc2f799da92ba9aa3b",
  "gameplay/372.png": "8e432f57cdf4bc4fbf466e3687c12557a2036a62e2017b730014cf54981fead6",
  "gameplay/373.png": "104edce39189723ee840be9c9ad06d96bfb7cbb6e88637527ece0a57e2a59083",
  "gameplay/374.png": "5b2b94adb133224ed755f37c246953eaf031004d8e1a74ced06fbeea965fdb50",
  "gameplay/419.png": "b2dd66b8199ac1994314f65e6468f8d3843c27aa44b99874552a68210ef7c744",
  "gameplay/1318.png": "79d88aeeeae5f9b1f7486e19aa05291817c3307ac341027acd1b76ad28c7a5b2",
  "gameplay/2034.png": "d395a60afccc8c2f7283b85166d1e16ffa792ab577112c90e9ef9c14c59c075d",
  "gameplay/2035.png": "ad2da531d4e65fa9e49c984d067688c468b068b28209bec488dd1275a4d1fdd0",
  "gameplay/1.png": "e8a166a9a531c9a4eea03608aae39c7c33a34bfda7349128827dbc65051c646a",
  "gameplay/2.png": "9c1e2834e8dd05ebf8409d74b70f3373609747644f88d9d8a3d06dad933afb7a",
  "gameplay/3.png": "a31d239ec70ecd8eea2b7d1a329a1b6032639572b162ef7bde5684afd1b7f796",
  "gameplay/4.png": "cb15a25f5965bb21faf348fcde39c2a898481f1442c84dae8e80c2e6e0bde601",
  "gameplay/5.png": "ddcb8b5a8d6d22c0bfe9efd90f0f38c18c3154f98203ca582c8af51e996b42f9",
  "gameplay/204.png": "7f9987d783281b413d27ef5176b3d7c310772af5b3ffe82a2b3be769518bf734",
  "gameplay/205.png": "46fa25f12c557cb52eaf81fe5af8bb5e637f223d2b0adcc0807820ab24cdb190",
  "gameplay/206.png": "15c6854ffb06182044ae64dea2eb3a7ee2ce2c6ab45da1ea9d81dc4cd75b8599"
}
```
