# T189 — map130 首入图资源就绪只读核验

2026-12-07；审计基线 `5639e83562b0aa35547d491009ba0a081186b9c6`。只写本报告；未改代码、缓存或配置，未提交。未联网、HTTP、SQL、Chrome、游戏或进程操作；未读取 system.dat。CURRENT/CONTRACTS/README 已读，实际创建及首次入 Zone 仍由 root 独占。

## 结论

**当前 map130 不可直接进入可用网页世界，但其精确原始地图及全部静态绘制依赖已存在，并通过只读解码检查。** 当前阻挡是地图注册、构建清单及浏览器载入清单没有130，且没有130生成缓存；不是已经观察到130原始格式无法解析。当前没有合法的现成 `--map 130` 构建命令。首次新角色 Zone 入图必须另验，不能由 Manager 创建成功或 SQL 配置推定。

T187实际只读报告 `docs/evidence/t187-creation-profile-values-01.json:7–63` 的四类型均为 `birth_zone_idx=130`、`birth_zone_layernum=254`、四属性各4、可分配点5、三初始物品字段0。它证明该次SQL配置值，不证明 Manager 当前内存或新存档。T184的静态依据把 layer 解释为 `init_pos_layer`，明确不是 x/y；Zone选出生点逻辑未解析（`docs/research/character-creation-initial-profile.md:54–55,83`）。因此不能把254当坐标，也不能借用057/111/112出生点。

## 现有构建、缓存与加载链

|环节|已核对事实|源码定位|
|---|---|---|
|资源根|`LRMM_CLIENT_ROOT` 优先，其次本地配置 `client_root`；源目录为 `<client>/data`，输出固定仓库 `web`。本轮仅提取资源根字段，不输出其它配置。|`tools/decode.py:4–9`|
|XMP解析|通用布局支持header0/3、偶数且不超过256的宽高；资源名由 `moNNN.xsr` 精确映射 `obNNN`；没有map130专用假设。|`tools/build_world.py:11–40`|
|构建注册|`MAPS` 只有057/111/112，`build()`在创建目录或读源前拒绝未知map；CLI choices同表。|`tools/build_world.py:43–53,121–124`|
|资源导出|从XMP的tile_set选tile；逐对象读同名INA/AN、验证单启用层、动作/步/方向和帧；同一图集生成器与JSON格式可复用。|`tools/build_world.py:54–106`|
|完整构建|硬编码只构建057、111、112；当前完整build_preview不会产生130。|`tools/build_preview.py:7–11`|
|生成缓存|本地仅发现 `web/world.json`、`web/maps/111/world.json`、`web/maps/112/world.json`；`web/maps/130`不存在。已知两子目录各含两PNG、world.json、world-data.js、world-validation.json。|本轮精确目录检查；`assets-manifest.json:92–131`亦只列111/112子地图|
|前端注册|正常index只有057/111/112选项及对应world-data脚本；不自动发现或fetch任意地图。|`web/index.html:9,14`|
|前端切换|`switchMap`使用 `MAP_WORLDS[id]`，两图集全部加载且generation有效才提交。真实hydrate缺少地图立即报“资源尚未导出”。|`web/world-player.js:36–44,49–55`|
|后端入口|0x66直接给出三位map ID和角色cell；不从预览spawn或SQL layer取坐标。|`gateway/entry.py:37–49`|
|后端就绪|完整宠物/技能/REQUIRED屏障后，动态读取非057的 `web/maps/<id>/world.json`；文件缺失抛ProtocolError，发生在发送0x69之前。|`gateway/standalone.py:369–381`|
|预览与真实坐标|离线reset需要显式spawn/pet_spawn；真实hydrate随后按服务器latest的位置/预算重建，支持没有出战宠物。|`web/world-player.js:27–32,62–65`|

只加缓存而不加index脚本，仍不能前端hydrate；只加index而不生成后端world.json，也无法通过0x69就绪屏障。这里没有建议放松任一校验。

## 精确原资源检查

实际配置资源根：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端`。仅读取构建规则定位的 `data/map/130.xmp`、该XMP指定的 `data/tile/6.tile`，以及XMP明确引用的32对 `data/objects/obNNN.ina/.an`，共66文件；未扫描其它原资料。

|项目|实际结果|
|---|---|
|map/130.xmp|344143 bytes；SHA-256 `3bb94fc3b4762ecd5024292709b76bbb6b938a96d3054b7449d3d6d2de4330e8`|
|tile/6.tile|2442538 bytes；SHA-256 `b1363ae8b457b54f81cb1e7959d76f2223022b26a135f7fa29fa6af658597f53`|
|XMP header|flag0，256×256，tile_set6，second_set0|
|通行原字节|flag7×57495、flag0×7962、flag4×79；channel0可通行8041格，不代表真实出生点或动态NPC占位|
|地砖|实际解码272帧；16384个地砖引用全部在范围内；尺寸均符合128×64上限|
|对象|466对象，全部category0；32资源、120个唯一 `(resource,frame,mirror)` 静态纹理引用|
|依赖解码|66文件均存在；所有INA完整解析、全部AN完整解码；466个实际action/step/direction/帧引用通过；单启用层不符数量0|
|未解析部分|XMP tail_offset344081，尾部62 bytes保留但未解读；不可拿它推定出生点/传送/动态行为|

32资源的精确编号为：`005,006,007,008,009,016,017,019,021,026,028,034,035,036,037,038,041,042,044,045,046,049,066,086,087,088,141,145,149,154,303,304`，每项读取 `objects/ob<编号>.ina` 和 `.an`。

66源文件相对data路径→SHA-256映射，以 `json.dumps(mapping,sort_keys=True,separators=(',',':')).encode()` 规范化后的SHA-256：`44c7f7093e7741b21827ac127337cbae9d1f63afc6e4d864af9c5624ac6c15b9`。它是本次有限源集合指纹，不是已生成缓存指纹。

检查方式为 `.venv/bin/python -B` 内存执行：从现有源码AST提取 `parse_map` 和 `decode/an/tiles` 纯函数，使用既有 `ina.parse_ina/resolve`；不导入decode的目录创建顶层，不调用build，不保存图片/JSON，不生成pycache。检查覆盖现有导出的源解码与引用前置条件；未真正图集排布保存、浏览器渲染或验证像素成品。故结论是“当前源资源检查通过”，不是“130构建/视觉验收通过”。

## 可执行的下一步范围

1. 单独实现地图注册/构建/页面载入扩展：为130提供明确的离线预览spawn/pet_spawn及标签（可先显示“地图130”）；如使用从130通行网格挑选的预览点，必须标为离线演示点，不能称原出生点。将130纳入 `build_world.MAPS`、完整构建列表及正常index地图数据加载；更可扩展的单一注册表可以避免继续维护三份硬编码清单。无需引入130专有碰撞/寻路规则。
2. 完成上项后，最小定向构建命令才是：

   ```sh
   LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
     .venv/bin/python -B tools/build_world.py --map 130
   ```

   应生成 `web/maps/130/{ground-atlas.png,objects-atlas.png,world.json,world-data.js,world-validation.json}`。**该命令目前会因CLI choices拒绝130；本轮没有执行。** 单独构建不会自动修改index或完整构建清单。后续按仓库规则更新可复建缓存指纹，而不提交大型源/生成图集（`README.md:70–72`）。
3. 离线验证必须显式覆盖130：源指纹、图集范围/像素、flags/metadata长度、预览点可通行、真实cell覆盖预览点、零宠/技能屏障、缺资源fail-closed、旧generation不能换图。现有 `tests/assets/test_world.py:7–51` 和 `tests/js/test_multimap.js:5` 只覆盖既有三图；默认测试通过不构成130证据。后者第32行会写历史web报告，本只读任务未运行它。再单独做正常index的离线浏览器载入/切换验证。
4. 首次新角色真实入Zone须另立root有界验收：同账号角色身份与Manager06响应、实际Zone端点、0x66 map/cell、完整宠物/技能/初始sections、唯一0x69、浏览器真实130资源显示及正常关闭；零宠不应等虚构67。不得从T187配置直接宣布实际首次map一定130。端点当前仅映射22005/21286/20167/20168，Zone常用两端口由启动脚本转发；新角色实际端点尚未观察，若未知应保持拒绝而非猜路由（`gateway/client.py:9,23–25,325–334`；`scripts/start.sh:18`）。

## 未包含或不能证明

- 当前root的Manager-only创建/02复查不发06/Zone；它可以独立于本地图缺口进行，不能把其成功升级为首次入图成功。
- 真实Manager内存出生配置、layer254如何选坐标、初次存档/再登录、Zone实际端点及首入完整包序列均未由本报告证明。
- 静态导出把地图对象停在XMP初始action/step；地图对象动画、未解析tail、原Windows视觉/淡化RGB565舍入仍保留现有限制（`tools/build_world.py:114–116`）。
- 地图资源支持不等于新人物外观/怪物/NPC等全资源支持：真实avatar仍按 `type:weapon:armor:color` 精确缓存匹配，未导出时明确占位；创建界面静态预览不自动成为世界角色动画（`web/avatar.js:7–24`）。本轮未推定新人物装备、宠物、技能或金币。

交付后停止；后续代码/缓存扩展、SQL/存档核对及实服首次入图不属T189操作权。
