# T888 · 地图114四种基础角色原资源核对

只读原客户端 `client-test/猎人mm客户端`。依据既有T881 actual03 map114的kind4实体字段，未运行新实服、浏览器或Windows。报告SHA256 `0e6e8ab743da79a7eb2e4071e22b45317d4b77eaa85dbeb3eacafc287bd802d4`；四资源跨快照出现次数为385:10、386:10、418:9、423:14，不把重复快照数解释为唯一实体数。

| resource | 原名称 | sprite | actions 0..5步数 | 引用 | textures | SCT附加effect |
|---|---|---|---|---:|---:|---:|
| 385 | 超级生化赛普 | mh523 | 28,28,7,7,14,1 | 680 | 256 | 810 |
| 386 | 死亡女仆 | mh517 | 29,16,5,5,8,1 | 512 | 204 | 0 |
| 418 | 死神 | mh522 | 33,21,16,8,14,1 | 744 | 280 | 0 |
| 423 | 雪地狮王 | mh538 | 21,18,20,17,13,1 | 720 | 196 | 0 |

四者都是原layer0单层、8方向、5个bank；非零方向offset也逐项保留。共192 clips、2656引用、936唯一texture，原帧/透明像素/RGB555/镜像anchor与图集边界逐项独立核对通过；无缺失动作/空源引用/越界引用。未改现decode/resolve/export或renderer。默认列表加入四资源，旧forest仍在尾部，复用现按需图片加载。

## 事件及未验边界

INA非空events均为第一槽声音事件，其余四槽−1；原值保存在构建validation的map114_base_scope，未冒称播放：385 a2/s0=10、a3/s2=7；386 a2/s2=34、a2/s4=34、a3/s1=67；418 a2/s9=9、a3/s1=162；423 a2/s0=10、a3/s5=203。所有启用层flags32、aux[0,0,0]、rotation0。

385 monster.sct列8为810，现forest attached renderer仅支持422。此次仅385基础图，不接附加效果；已告知root，后续需独立接线/验证。通用pet节奏每步50ms沿用旧实现，不代表原战斗速度或声音已还原。正常页/实际地图表现、Windows对照由root后续验收。

## 固定来源与输出

构建器固定monster.sct和8个AN/INA源hash及sprite映射，源变化、缺失、错误映射、无效帧在写输出前拒绝。其余item源为既有共享构建流程的只读输入。

```json
{
  "source_sha256": {
    "monster": "accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820",
    "item": "57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323"
  },
  "sprite_source_sha256": {
    "sprite/it000.an": "1032453d5f6951818d703fb61585cb0c9a1f655d67f9f5742b56a21f0bb89d9e",
    "sprite/it000.ina": "e1f3107b42a2b8a454d1f662782492ee9612a9ea94c251605f31d4505e8ca6b6",
    "sprite/mh517.an": "de72b3eff75252c78ec0f92761affeaf97b319a03971b548fe064c4c48a7bd43",
    "sprite/mh517.ina": "1a170849ad9787eb1a371bde2d91b0599f71c9632f13f5b6e135902fe36b0c2a",
    "sprite/mh522.an": "14568404d7aa95cbaa4b8929418976a7891cdc5fe0fb4e75c261f192583c8180",
    "sprite/mh522.ina": "a9947349f173db863d3c970f78b4fd269ae77b6d637fec8aff61bed892cd2462",
    "sprite/mh523.an": "659e1933b47cb95e8b30285a88265b67e4bc68da898ca6501e093ca3f02d38a4",
    "sprite/mh523.ina": "326d392f78558ffe88b58b9f6b858004c835da876d1f176ce6d9b5e8064822a2",
    "sprite/mh538.an": "334caf77d5f27049b7ca529e517eeb907e7168021df08880aa79ddf202aceb0e",
    "sprite/mh538.ina": "e14af6314f97841c59e9fa2819e15cb1c3cfa327f60a50dc5a7bde10574f0f6f"
  },
  "output_sha256": {
    "game-catalog.json": "ad0695665853abcda990e53a7f52b0a0a206cb93c469af0d0b60569a73143108",
    "game-catalog.js": "d3539d447ffd45eb3b64dc69654a0746de74eefd550e86e77339baad2621827f",
    "gameplay-assets.js": "e090bf30e9d463594335359884ed510a7470ce7df0af68483284c86bb1c51459",
    "gameplay/items.png": "63f99e8a16098706df95f1af139bad25a93ec7fdbaada9dc2f799da92ba9aa3b",
    "gameplay/385.png": "c945911a901cd12cc09500ffc2f931f929db2e7aa0a9f6acb14968b1d8fd9d25",
    "gameplay/386.png": "0b768861814cda1b8382ec1812669229d4b8edcfba1cd53c247a86a390f20f89",
    "gameplay/418.png": "b89bdcd364ea360bdcc1320dcacb667138a7bfaae980c293da51f0e575fa1b6c",
    "gameplay/423.png": "ab2b710a7651302de87d6bb361e9bda4519d3699230445786ba677ae5a29adf0"
  }
}
```

## 复现与有限检查

新资源4项和旧forest3项专项全通过：7 tests / 22.854s。首轮唯一失败为测试将所有stride帧假定全部引用，预期1024错于实际936；全引用/全像素检查当轮已经通过。仅修正测试计数，原失败日志保留。未以此次检查替代默认全套或新实服。

独有输出全部在本任务树 `var/t888/`：build/包含四PNG、既有items.png、catalog json/js、gameplay-assets.js及validation；build.log、tests.log及tests-failed-count-assumption.log。清理本worktree前需归档这些验证材料；不发布至主缓存。

```sh
PYTHONDONTWRITEBYTECODE=1 LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' /Users/jun/Repos/lrmm-web/.venv/bin/python tools/build_gameplay_assets.py --actors 385 386 418 423 --output-dir var/t888/build
PYTHONDONTWRITEBYTECODE=1 LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' LRMM_ASSET_TEST_TMP=var/t888/tests PYTHONPATH=tests/assets:tools:gateway /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest -v test_map114_actor_assets test_forest_actor_assets
```
