# T910 · 当前三只自有宠物基础原图

范围是341变异大眼、327斯芬克思、278顽皮球的原AN/INA基础演员，不增加服务器能力或改变宠物状态。复用T899 actual02 `initial_assets.pets` 六宠必要字段：269Lv16、208Lv16×2、341Lv38、327Lv38、278Lv35；后三者variant1，本次原图不意味着已复活、已召唤或已实服验收。报告SHA256 `f15e655f9fbd82c08f83dcba9341857a2e781459d6549242e8b8eaf7d98481b3`。

## 有限映射和来源

monster.sct固定SHA256 `accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820`；原三行：

```text
278 顽皮球 243 243 5 35 8 24000 0 0 2 0 5000
327 斯芬克思 160 160 7 38 8 28500 0 0 2 0 5000
341 变异大眼 180 180 6 38 8 28500 0 0 2 0 5000
```

| 原源（client-root/data下） | SHA256 |
| --- | --- |
| `sprite/mh160.an` | `7000145219b8854f976321d63beec21c333ee432d8cd1df2977cc718a3378108` |
| `sprite/mh160.ina` | `a11adb65f2e09ccc4dd8a10fbb9b54c372aa0e5bad0e96ef9d24e69953362e01` |
| `sprite/mh180.an` | `e8f8fcb326c00156968d9cecfbd5354d7f0d5d7a1b3fec771c7e78cfd748ef03` |
| `sprite/mh180.ina` | `ce99b80a9925eaade6cde557b456f80453c8f4e025ad5e06764ff31570b16d55` |
| `sprite/mh243.an` | `4cb3be9bbeabb9596fa97631e248075f70286254b9bea87cbf5ba219405ba075` |
| `sprite/mh243.ina` | `213a89cb848b60a812efbe0e3946d6dbab2a49715bf5cae0fdf995cec959d84f` |

三者均只启用layer0，banks5、八方向，layer flags32/order全0/rotation0/raw_aux全0。mh180/160/243 stride分别29/28/26；动作4、5方向偏移为[1,0,1,0,1,0,1,0]，其它全0。原SCT第8列effect均0，没有本批新增的SCT附加效果欠项，也没有不支持的有效复合层。已核全部被引用帧，无空帧/越界/缺动作。

| 资源 | 六动作步数（0..5） | 帧引用 | 纹理 | 原事件（动作/零起始步/ID） |
| --- | --- | --- | --- | --- |
| 341/mh180 | 12/12/12/12/4/1 | 424 | 212 | 2/5/215 |
| 327/mh160 | 10/12/10/10/14/1 | 456 | 192 | 2/2/209；3/6/189 |
| 278/mh243 | 18/18/17/17/12/2 | 672 | 192 | 2/6/169；3/6/169 |

这些事件只审计、不播放；通用每步50ms保留既有行为，不声称原攻击速度、完整动作声音、技能特殊附加效果、Windows或正常页/真实召唤验收。其它已支持宠技的独立表现包不因此扩展到这三只。

## 验证和交付

新专项4项、map114原图4项、forest原图3项全过；208相关单元9项中8过、1显式完整特效包测试按原条件跳过。额外`verify_outputs.py`直接核最终交付三宠包的144 clips/1552帧引用/596纹理全部像素、透明、锚点与镜像，并实际导出208核48 clips/432引用/196纹理；208 PNG与T906固定hash一致。不是只抽样首帧，不用本builder resolve作为独立引用预期。

森林原测试的`DEFAULT_ACTORS[-3:]==FOREST_ACTORS`在T906追加208后已过时。首次运行仅此断言失败，像素与防换源检查已过，原日志保留。root明确扩展授权后只改成员包含与不重复契约，重跑全3项通过；未降低像素或来源期望。新注册只加入DEFAULT_ACTORS与来源pin/审计字段，未改decoder/renderer/公共记录/主缓存/配置。git diff --check通过。

| 独占产物 | SHA256 |
| --- | --- |
| `build/game-catalog.js` | `d3539d447ffd45eb3b64dc69654a0746de74eefd550e86e77339baad2621827f` |
| `build/game-catalog.json` | `ad0695665853abcda990e53a7f52b0a0a206cb93c469af0d0b60569a73143108` |
| `build/gameplay/278.png` | `abb1ae4e36ce0ca22370759395a39a509eb450061503af865a8d994627b57400` |
| `build/gameplay/327.png` | `f3f8aaf2d00ffaefe9ee3b1c9b6e8d393b38b62f7f2d9d104b48963787330d8a` |
| `build/gameplay/341.png` | `c207dcbfe99f2fe8b599aecfb1145785289366349aa445f91335c3b9279039aa` |
| `build/gameplay/items.png` | `63f99e8a16098706df95f1af139bad25a93ec7fdbaada9dc2f799da92ba9aa3b` |
| `build/gameplay-assets-validation.json` | `5f495cd166b69f1c079513b2a19e33e2b86e0c882f0f6d5061c4e47fec3162bf` |
| `build/gameplay-assets.js` | `0e8b79bc415a3089d5c3385f83566066af2fbf20f1d2ab289f9ca64fbf860f1e` |
| `pet208/208.png` | `8b1de4e97b52d794491d9caf509184fd5a946c6d9c35609add25459486993720` |

复现（在本checkout；只读主库venv；所有输出显式归本任务）：

```sh
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' /Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_gameplay_assets.py --actors 341 327 278 --output-dir var/t910/build
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' /Users/jun/Repos/lrmm-web/.venv/bin/python -B var/t910/verify_outputs.py
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' LRMM_ASSET_TEST_TMP="$PWD/var/t910/tests" /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_current_pet_assets.py -v
```

同一资源测试命令将pattern替换为`test_map114_actor_assets.py`、`test_forest_actor_assets.py`即可复跑相关原图；208单元命令为`-s tests/unit -p test_pet_target_assets.py`（原完整特效包可选项未重演）。

独有var全部位于`/Users/jun/.codex/worktrees/t910/lrmm-web/var/t910`：`build/`全部8文件、`pet208/208.png`、`verify_outputs.py`、`verification.json`、`verification.log`、`build.log`、`current-pets-tests.log`、`map114-tests.log`、`forest-tests.log`、`forest-stale-assumption.log`、`pet208-tests.log`；tests/tests-map114/tests-forest只是TemporaryDirectory已清理后的空目录。归档脚本/验证结果/产物和包括原失败的日志后再清理worktree。

root只合并`build/gameplay-assets.js`的341/327/278三条并复制三个PNG，不整文件覆盖共享包、不发布附带catalog/items缓存；保留原41演员并由root核对。离线交付完毕后停止，不触碰游戏、账号、API、SQL、Chrome、网络或运行服务。
