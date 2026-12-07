# T281 — 全客户端 XMP 引用覆盖盘点

2026-12-07，root 分派；接收基线 `76043f3`。**root 已验收限定离线盘点**；精选证据 `docs/evidence/t281-map-reference-audit.json` 记录 root 复验。本任务不注册或构建新地图，不宣称客户端文件存在即代表服务器启用或可进入。

## 实现及只读边界

新增 `tools/audit_map_references.py`，显式接受 `--data-root` 与新建 `--output`。扫描实际 `map/` 直属目录的全部大小写 `.xmp`，不从 `MAPS` 生成待扫列表。复用 `parse_map`、`parse_ina_bytes`、`resolve`；从现有 `decode.py` 提取最小 AN/tile 容器边界读取规则，**没有 import decode/Pillow**，没有读取配置或调用原客户端。报告不含资源根绝对路径、认证信息或服务器数据。

- 每张图记录相对文件名、字节数、SHA-256、完整七字段 header、宽高、主 tileset、secondary set、flags/metadata 分布、最终 ground 引用计数及越界项。
- 先严格读取 XMP envelope、检查各长度，再调用公共解析器。公共解析器拒绝 `ob*.XSR` 时仍保留 `parse_failure`，仅继续按有界记录表盘点；`mo*.xsr` 沿用已有映射，`ob*.XSR` 只标为 `literal_ob_candidate_unverified`，不改公共解析器，不把候选当已支持机制。
- 记录完整名字表（包括无对象使用的声明），对象按名字索引/action/step/direction 分组，每组保存完整 object id 列表、初始 frame/mirror/bounds。分组不丢对象身份；本次 138,377 条对象均纳入。
- 去重读取全部声明候选 INA/AN；INA 中每个 enabled layer、action、step、direction 都经 `resolve`，记录帧、镜像及解析/边界状态。保留 enabled/name/stride/bank、方向偏移、raw frame/rotation/order/flags/aux/events，显式标多层、名字差异、不安全名字与重复 action。原始事件的非零统计不解释事件语义。
- AN/tile 逐帧记录容器 offset/payload 长度；AN 另记 anchor/dimensions/空帧。验证表计数、payload 范围和严格 EOF，不解码像素/RLE，不以图像推断碰撞。tile 像素尺寸未解析。
- secondary set 仅保留值并标未解释，**没有假设它对应某个 tile 文件**。所有 XMP tail 保存 offset/长度/SHA/前32字节，并标 `unparsed_xmp_tail`。fade/category/speed/visibility 等提供机制证据而非播放正确性结论。
- `registered_export` 仅指当前 `build_world.MAPS` 成员，报告明确未查生成缓存。四个成员是057/111/112/130，其余224图为未注册；不把 MAPS 成员资格当缓存新鲜性或服务器入口证据。
- 资源符号链接拒绝跟随；输出不能在原资源树中、不能覆盖已有文件。CLI成功表示盘点完成，报告里的缺失/失败仍须逐项处理，并不表示所有资源通过验收。

仅新增本工具、对应 unit、合成 fixture、任务单及精选证据；完整运行结果写 `var/t281-*`。未改 build_world/MAPS、公共解析器、配置、web缓存、旧资源或运行journal；未运行网络/HTTP/SQL/游戏/进程管理/Git操作。

## 单元测试

```sh
python3 -B -m unittest discover -s tests/unit -p test_map_reference_audit.py -v
```

22项通过，输出 `var/t281-map-reference-audit-unit.txt`。默认不依赖原资源；`tests/fixtures/t281-map-reference-audit/data/` 四个极小二进制文件由同目录 `make_fixture.py` 纯合成生成。测试核对生成物与builder一致。

覆盖全部实际文件枚举、确定性、旧parser拒绝但继续有界盘点、缺INA/AN/tile、非法名字/越界索引、缺action/step、负帧和超容器帧、非初始step与全部direction、多层和命名AN、secondary/tail/header、XMP每个前缀截断与巨大count预检、INA/AN/tile截断/尾部、ground越界、符号链接、未使用名字表、拒绝写源树/覆盖、独立导入不读config/不import decode/PIL/不mkdir/不连网。

这组测试只检查扫描器的契约与故障分类，不替代已有地图像素、浏览器或实服测试；未重跑需要decode/配置的 `tests/assets`。

## 实际原资源全量只读扫描

```sh
python3 -B tools/audit_map_references.py \
  --data-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data' \
  --output var/t281-map-reference-audit-02.json
```

另用新输出 `var/t281-map-reference-audit-03.json` 重跑。两份均9,082,291字节，逐字节相同，SHA-256为 `e3ded8c33c3fcab703a11dcf9151b77120e5eeaa382512755b4c35015f359be2`。`-01`是早期未纳入unused名字声明的探索结果，不作为最终覆盖结果。完整 JSON 保留在 var；精选证据含报告hash、源码hash、计数、失败初始组、候选176详情及边界声明。

| 项目 | 最终结果 |
|---|---:|
| 实际XMP / 完整envelope盘点 | 228 / 228 |
| 公共parse_map成功 / 拒绝 | 121 / 107 |
| 对象记录 / 分组引用 | 138,377 / 16,945 |
| 引用文件实际存在 / 缺失 | 1,367 / 2 |
| INA解析成功 / 失败 / 缺失 | 560 / 2 / 1 |
| AN+tile容器边界通过 / 失败 / 缺失 | 573 / 4 / 1 |
| 地面有效帧引用越界 | 0（仅主tileset及最终写入ground） |
| secondary set非零地图 | 72 |
| 存在未解释tail地图 | 228 |
| 初始引用组边界有效 | 16,560 |
| 初始组INA不可用 / 帧无效或未解 / 缺action | 194 / 184 / 7 |

全部560个可解析INA当前都是单enabled层。这个事实不代表通用多层实现完成；合成测试保证未来遇多层会明确报告。

## 已定位共性缺口

1. **107张图被公共parser的名字规则拒绝**：使用 `ob*.XSR`，当前只接受 `mo*.xsr`。扫描器将相同目录同名INA/AN作为待核候选列出，不擅自放宽构建规则。这是最广泛的入口层覆盖缺口。
2. **72张图secondary set非零，228张图tail均未解释**：即使主层和初始对象帧都有效，也没有完整机制验收。fade值在124图出现、category2在156图出现；这些只是原字节统计。
3. **结构失败**：`ob138.ina` 截断，实际对象关联072/073/074/075；`ob362.ina` 截断，关联180。`ob881/ob900/ob901/ob902.an` 按现有格式规则失败；可能是特殊/不同格式，不能直接断言文件损坏，也不能用空图替代。四个AN分别影响8/41/65/64张图（集合重叠）。
4. **缺失但未使用声明**：101的名字表包含ob155，INA/AN均缺失，实际对象引用数0。应保留清单缺口，不能混成运行中对象必然失败。
5. **初始引用确有超范围**：除四个AN未解导致的178组外，ob063有5组、ob021有1组帧越界。缺action的7组为025/ob303/action8及10，055/ob043/12，056/ob016/16与ob043/27，061和062/ob047/43。完整map/action/step/object数量见精选证据；不得静默回退action0或第一帧。
6. **全INA状态空间与地图初始状态须分开**：遍历全部direction/action/step时，13,755次 `resolve` 因one-bank反射拒绝，另1,370次帧超容器范围。one-bank拒绝均在方向1–7，而地图对象按已有loader解释为方向0；因此不能把这13,755项直接宣称已导出四图初始纹理坏了，也不能由初始图正常推断完整动画受支持。负帧可能是待核sentinel，工具仍记录越界而不擅自忽略；本次原资源全遍历未发现负帧项。

## 下一张地图与后续优先级

优先对 **176** 做有界离线机制研究。选择规则写入报告：排除已注册、公共parser失败、secondary非零、主ground越界、初始对象引用失败，以及存在INA全状态引用问题/层配置问题的图，再按对象数、map id排序。

176为256×256、tileset8、secondary0；180对象，仅ob353一个资源、10个初始action组，初始帧与全部INA action/step/direction容器边界均有效。没有fade或未知draw category。它仍有**412字节tail未解释**，因此是后续研究候选，不是“可直接上线”的批准。第二候选151为297对象/13资源/152字节tail。此排序只衡量离线调查规模，没有任何服务器启用、玩家价值或入口可达性含义。

建议root下一步先核ob*.XSR命名/特殊AN类型与secondary/tail意义，再决定单图最小实现；不能用本清单批量扩MAPS。未做图片解码、原Windows观感、运行时遮挡动画/事件/动态碰撞、浏览器、真实入图/出口验收。

交付后停止写入，待root审查与后续授权。

root复核：22 unit通过；独立完整扫描9,082,291B/SHA与agent两份最终报告相同；六源码SHA逐项核对。接受扫描器及覆盖清单，不接受全地图支持。注意“未解释tail”仅指本工具未解析：T085/tools/research_return_shop_route.py已调查部分arrival layer矩形；后续复用该证据，不重新假定完全未知。
