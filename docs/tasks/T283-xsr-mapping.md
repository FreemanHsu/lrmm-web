# T283 — XMP 名字到原版对象资源索引

2026-12-07；root 分派基线 `2e2c5d9`，主树独占修改名字解析、新研究工具、独立测试与本任务材料。完成限定离线研究与最小实现，**待 root 验收**。未提交 Git，未注册新 MAPS、构建资源、访问凭据/HTTP/SQL/实服、控制进程或修改旧目录。

## 结论及最小实现

T281 的107张拒绝图属于公共 parser 的名字规则缺口。1707 原客户端并不直接把 `mo` 替换成 `ob`，也不按 XSR 原名字打开同名文件：它提取最后一个点之前的连续 ASCII 数字，转十进制整数，再以资源类型8格式化为 `ob%03d.ina`，资源目录固定为 `.\Data\objects\`。

`tools/build_world.py` 新增 `xsr_resource`，仅接受已审安全子集 `(?:mo|ob)([0-9]{1,9})\.xsr`（ASCII数字，大小写不敏感），再按整数最少三位格式化。例如 `mo00042.xsr`、`OB042.XSR` 都得到 `ob042`；`ob1000.xsr` 为 `ob1000`。额外前导零不保留为文件名，且不是八进制。1–9位限定使完整名字最多15字节，可在16字节名字栏内终止，数值也不会达到 signed32 溢出。

只替换 `parse_map` 对实际对象引用的名字校验及资源名赋值；对象引用索引、方向0、其它对象字段、地面、tail、MAPS与构建流程没有改动。未使用的声明仍遵循原 parser 行为；研究工具另逐项核对全部声明。`resource` 仍是现有构建器使用的无后缀 stem，不新增字段。

## 固定静态证据

证据为 `tests/fixtures/t283-xsr-mapping/native-windows.json`：11个有限代码窗口、7个常量窗口；每段有VA、raw hex、SHA，代码段另保留历史反汇编。证据整体SHA在工具中锁定；`--check-sources` 先验证全部四份原文件SHA，再逐段重读二进制与文本窗口。未运行原PE/ELF或重新生成宽范围反汇编。

| 路径 | 有限证据 |
|---|---|
| 全局地图及虚表 | `519c80..519c8a` 把8bc6a8传给431f50；`431f50..431f60` 安装51c5ec；51c5ec+4值为431920 |
| XMP名字表调用 | `44fd51..44fd87` 每项fread16，传名字和表序号给vtable+4，存返回资源引用 |
| 名字→资源类型8 | `4319c8..4319ee` 名字传431210，返回整数传45ade0，资源类型8，文件路径参数为0 |
| 数字提取 | `431210..43127b` 查找最后点，从点前向后退过0..9，复制数字串、NUL终止、调用4f8f53 |
| 最后点而非第一个点 | `4f9ca0..4f9ccd` 先扫描NUL，再STD反向扫描所求字符；431210传字符0x2e |
| 十进制转换 | `4f8efb..4f8f58` 4f8f53跳至4f8efb；累加式为原值×10+digit，无八进制分支 |
| 类型分派及命名 | `45ade0..45ae9e` 使用第三参数跳表；45b72c+8×4=45b74c存45aed1；`45aed1..45aef8` 使用51d2fc的`ob%03d.ina`与51c5dc的固定objects目录 |
| 文件打开 | `45b148..45b183` 目录和名字经`%s%s`拼接，按`rb`打开INA |
| 服务端 | `80c0747..80c07d8` 的`XMAP::Load_Map`读名字数后fseek(count×16, SEEK_CUR)，再读对象数并fseek(count×34, SEEK_CUR)；没有在这条loader路径进行名字映射 |

服务端证据回答的是「该原版XMP loader是否有另一套名字解析」：这里跳过整个名字/对象表，所以不存在可与客户端逐名比对的映射结果。它不证明所有服务端路径永远不使用其它资源，也不证明任何地图已启用、可进入或当前部署文件相同。没有重做T085的arrival layer研究。

原文件SHA-256：

- MixMaster.exe：`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`
- client-disassembly.txt：`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`
- 历史ZoneServer副本：`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`
- ZoneServer.asm：`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`

## 离线验证

`tests/unit/test_xsr_mapping.py` 16项通过；既有 `test_map_registry.py` 8项通过，共24项，日志 `var/t283-xsr-mapping-unit-01.txt`。覆盖双前缀/混合大小写、前导零、数字宽度、对象名字索引、字段/tail不变、NUL、满16字节拒绝、截断/越界、目录/多点/非ASCII数字/未知后缀拒绝、证据整体SHA及虚表/跳表常量、合成目录盘点与symlink拒绝。默认测试不需原资源、Pillow或网络。

全228图只读名字复验：

```sh
python3 -B tools/research_xsr_mapping.py --check-sources \
  --map-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/map' \
  > var/t283-xsr-mapping-01.json
```

实际228图全部 `parse_map` 成功，138,377个对象；原121图的对象资源映射保持相同，新增107图通过名字解析。全部6,638次名字声明、683种实际拼写都处在安全子集且与独立的原版数字提取模型相符。报告逐图保存源SHA；mo/MO/ob声明数分别为2724/25/3889。没有检查对应INA/AN存在或有效，也不把这个结果称作全图渲染支持。

报告SHA：`83b1367e31c9da5e2e9ed1d8885e06c986765eb2daa5e7da08fefac4c669b42b`。

交付代码SHA：

| 文件 | SHA-256 |
|---|---|
| tools/build_world.py | `20cb424a3110d1c2960931990fbef4c720e79d609bbcfbf251806fe624478cb4` |
| tools/research_xsr_mapping.py | `efb9c8133bd62b6c16773f9bbbd6497a957338aa27cd66b09a3a1f8c940b19fd` |
| tests/unit/test_xsr_mapping.py | `32c9db4e5bfdfa29ae58dfd9f54e5392bbe42f1842cee66ddb781fc70eb0c36c` |
| tests/fixtures/t283-xsr-mapping/native-windows.json | `d446abdbb13c729ac9f3ea8eee98c7ed5fa023bee2999a6bc330884ef944885e` |

## 范围及交接

原数字提取器对前缀/扩展名无校验，但生产只扩到已审mo/ob .xsr子集；目录、多点、任意前缀/扩展、无数字、10位以上、无NUL或溢出/异常内存读取不支持，不能按原版缺少校验而放宽。不存在Windows文件系统大小写运行实测；此结论是输入名字大小写不参与数字转换及输出固定格式的静态证明。只核INA选择，不重审INA内部AN层名解释。

T281旧单测 `test_ob_candidate_preserves_public_parser_failure` 的断言和audit候选标记已告知root；root交接消息确认已让audit.candidate复用xsr_resource并标`native_type8_decimal_mapping`，旧测试改为`ob00001.XSR`→`ob001`→`references_in_bounds`且22项通过。本子任务未改该既有公共测试、audit工具或历史证据，root适配由其独立记录。其余素材格式、帧/action边界、secondary、动态对象/动画、Windows观感、浏览器及实服仍沿各自任务边界，未作新增承诺。

本任务交付后停止写入，待root顺序验收。

root验收：四原源SHA、11代码窗/7常量独立验证；实际228图/138377对象报告SHA与agent相同83b1367e31c9da5e2e9ed1d8885e06c986765eb2daa5e7da08fefac4c669b42b，原121图引用不变。16定向tests通过；root让audit复用同一映射并测试前导零真实资源引用，23audit tests通过。仅名字解析缺口关闭，非新增图缓存/实服。
