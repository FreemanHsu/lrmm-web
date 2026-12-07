# T284 — 四种地图 AN 变体有限研究

2026-12-07，root 分派；接收基线 `2e2c5d9`，待 root 验收。原目录只读；未执行实服、HTTP、SQL、控制台、游戏程序、进程管理、Git 操作、配置/凭据读取或缓存构建。只新增本任务工具、纯字节模块、测试、有限 fixture 和任务单；临时结果仅 `var/t284-*`。必读 README、ARCHITECTURE、T281、decode.py、ina.py、xmp-evidence；另复核既有 effect-format/effect.py。未发现适用 AGENTS.md。

**结论：四个文件都使用原 1707 loader 明确支持的 `0x7531` marked AN 格式。现有 `decode.an` 与 T281 提取的普通容器规则漏了这一分支，导致首帧错位；不是凭这些失败就能判为文件损坏。** 前三个完整 payload 符合既有 RGB565 特殊记录子集；第四个 `ob902.an` 是原始 0×0、零记录的 marked 帧，不能与 `0x7530` 空帧标记、文件缺失或合成空白图混为一谈。

## 固定的四个源样本

目录为 `data/objects/`；所有数字 little-endian。四文件均 count=1，帧始于4，marker=`31 75`，14字节头后 payload 始于18，payload结束恰等于文件EOF。fixture保留前三个各64字节prefix、第四个完整20字节，共212原字节；没有复制前三个原像素payload。

| 文件 | 字节数 | anchor | 尺寸 | payload字节 | 记录 / 像素 |
|---|---:|---|---|---:|---|
| ob881.an | 111301 | -200,-91 | 416×157 | 111283 | 609 / 35771 |
| ob900.an | 103691 | -184,-100 | 348×183 | 103673 | 630 / 33175 |
| ob901.an | 106425 | -156,-86 | 336×194 | 106407 | 565 / 34209 |
| ob902.an | 20 | -256,-128 | 0×0 | 2 | 0 / 0 |

| 文件 | SHA-256 |
|---|---|
| ob881.an | `241c8a381ac553ffe5a71339ccaff360c7e8b3d545afddff83729dcb2be0147e` |
| ob900.an | `5bac405b97d775da59a06dda786135d421df197e12e0068efd02eb9849e9a38a` |
| ob901.an | `99cbf2739053dcc1ced519526c160d4047c26ee3219a17fb25302b96720b9429` |
| ob902.an | `947a7112851b618fac7932906e920d48b8e18e3bd4ad258d97b3fad929653ceb` |

`ob902` 全部原字节：

```text
01 00 00 00 31 75 00 ff 80 ff 00 00 00 00 02 00 00 00 00 00
```

前三个每条记录精确验证 high-skip=0、skip/run范围、三字节`keep:u8 + rgb555:u16`、记录计数、行宽、高度、payload与文件EOF。keep均落0..29，color bit15=0；所有像素对任意5位目标背景计算 `source5 + floor(dest5 * keep / 30)` 都不超31。记录中的黑色仍是混合写入，不能按透明色删除。完整流摘要与首三条记录偏移在 fixture。

按每个记录像素的 `<HHBH`（x,y,keep,rgb555）拼接得到：

| 文件 | 解码流 SHA-256 |
|---|---|
| ob881.an | `def92cc0796b944ca4ee8f1d126b5d159e23cb0e9c31d510af09f8970dd18086` |
| ob900.an | `95f007057ed482dffe74cae986a8fa3a3dbc7bfa977d6029737210dcb8cd9071` |
| ob901.an | `26893e4f30007006b452847352a2a4f2663ae1bf7b2c8c94359260090da7a4db` |

另外直接调用现有 `effect.decode_effect_an` 读取这三个原文件，三个流hash与像素数全部相同；没有生成图像或缓存。`effect.py` 当前拒绝零尺寸，故不能用它直接吞下第四个文件；其`es017-rgb565-v1` profile也不能当作地图对象展示已经验收。

## 1707 loader 与绘制证据

原 `MixMaster.exe` SHA-256为 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。工具先核完整身份，然后按PE节表读取以下六个有界窗口，共487字节；fixture保留原机器码、文件offset、独立窗口hash。旧反汇编仅用于定位/解释，机器码来自本次原EXE，未执行EXE。

| VA范围（右端不含） | 确定的依据 |
|---|---|
| 45aacc–45aaea | 从已打开文件读取4字节帧数，调用帧表分配 |
| 45ab5d–45ac19 | 先读word；7531则再读word到x并设置AN整体标志；再检查7530空帧，否则读取y/w/h/size和payload |
| 45ac19–45ac80 | 显示模式1且marked时调用454d40，普通时454ca0；逐帧循环后直接fclose，没有本工具的EOF检查 |
| 454d56–454d77 | 特殊颜色转换器先读记录数，非正则跳过记录循环 |
| 45ba46–45ba85 | AN整体marked标志分流到456050/456460，不能交给普通绘制函数 |
| 4560ec–456132 | RGB565特殊绘制读取记录数；零记录跳过写像素循环 |

原 loader 的marked标志对整个AN粘滞生效；一个文件中混合普通与marked并不等于可逐帧独立选择普通/特殊shader。本任务四文件均单marked帧，不存在这项歧义。`ob902` 在已核的RGB565特殊转换与绘制记录循环里无像素可处理；这支持零记录语义，不证明任何地图对象业务用途、碰撞、事件或实际Windows呈现。

## 分类及未确认事项

| 假设 | 本批证据结论 |
|---|---|
| 特殊格式 | 已证实：原marker分支、全部帧边界、全部记录流互相吻合 |
| 旧parser缺分支 | 已证实：旧布局将7531当x，后续全部错位，四个旧size都超文件；新布局无需改源字节即严格闭合 |
| 需要先解压或解密 | 本批解析无需：原字节直接满足loader和记录格式；没有外层解压/解密步骤。不能由此概括所有AN或程序所有加载路径 |
| 文件损坏 | 本批未见结构/记录损坏证据；不能据T281旧规则失败下结论，也不以结构通过担保原视觉内容 |
| 文件曾被替换 | 未知：当前只有这一套固定SHA样本，没有独立发行包逐文件对照；不能以同SHA重跑排除历史替换 |
| ob902原意是空对象 | 未知业务含义；确定的仅是源0×0、S=2、零记录。保留原元数据，不生成占位像素 |

T281报告影响图数8/41/65/64（集合重叠），本研究不重扫地图、不扩MAPS，不据存在资源宣称服务器开放。RGB555原生支路差异、混合marked容器、镜像表现、Windows/浏览器画面、动画时序、fade/category排序和实际地图载入均未验收。

## 新增接口和下一最小接入

root 批准本任务新增 `tools/an_container.py`；`parse_an_container(data: bytes)` 是纯字节读取器，不读文件/配置，不导入decode/Pillow，不建web目录，不生成图像。返回`frame_count/frames/consumed_bytes/tail_bytes/marked_seen/mixed_kinds`。每帧保存`kind=ordinary|marked|empty_marker`、原offset、header_bytes、payload_offset/bytes、next_offset、marked与native_marked_flag；非empty保存anchor/dimensions。marked后再遇7530也正确消费4字节并保留marked属性。普通零尺寸不在容器层伪造为empty。严格EOF是本工具验证策略，不冒称原loader会检查EOF。

建议 root 下一切片：让现有普通解析/盘点先复用该边界接口；遇marked必须明确走特殊记录解码，不可仅跳过2字节再调用普通decode。前三个可复用既有 `effect.decode_effect_an` 的记录与RGB565参考，按上表hash复验。第四个先只对固定SHA和精确原字段识别`zero_extent_zero_records`，保留anchor/kind/size，渲染层以明确“源帧无像素写入”状态处理；未知标记、混合类型、别的零尺寸与尺寸异常仍显式拒绝。此处没有修改decode/audit/build_world/effect或renderer，也没有生成缓存。

## 复验

```sh
python3 -B -m unittest discover -s tests/unit -p test_map_an_variants.py -v
python3 -B tools/research_map_an_variants.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --verify-exe
```

15项unit通过：普通/marked/empty及marked-empty、粘滞标志、signed anchor、unsigned尺寸、每个截断前缀、巨大count/payload、尾部、记录截断/行宽/无记录/overflow边界、零尺寸精确条件、既有effect解码一致性、四份有限header、完整ob902样本、487字节loader证据、身份变化与符号链接拒绝、import无配置读取/目录写入/新decode/PIL导入。unit仅有限样本和合成流，不冒充前三个完整原payload验证。

完整CLI已执行两次，`var/t284-an-variants-01.json`与`-02.json`逐字节相同（13678字节），SHA为`f0f3a8a54c08d80af2ab951d58ac064c0103dff470602fd535d76ab4beedefe6`；fixture `evidence.json`与它相同。测试日志为`var/t284-an-variants-unit.txt`。CLI只读取固定四AN、可选一个EXE，每个文件上限16MiB，逐路径组件拒符号链接；SHA变化返回`unrecognized_source_identity`并exit1，绝不宣称损坏或悄悄接纳。无`--output`参数，JSON仅stdout；重定向应由调用者指定新的`var/t284-*`，不要指向原资源、web或既有文件。

root验收：15tests通过，四原AN及原EXE六窗口独立复验报告13678B/SHA与fixture逐字节相同f0f3a8a54c08d80af2ab951d58ac064c0103dff470602fd535d76ab4beedefe6。root已让audit复用纯容器模块；marked可识别但明确renderer_profile=marked_unimplemented及resource issue，仍不得列作已支持渲染候选。全228图577容器边界通过/1缺失，无容器parse_failure；73图/178初始组关联marked，仍待实际绘制。
