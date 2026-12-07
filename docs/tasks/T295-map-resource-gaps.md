# T295 — 下一批地图资源缺口有限静态研究

2026-12-07；root 分派基线 `3e25802` 加 root 离线修复。仅新增本文和 `docs/evidence/t295-map-resource-gaps.json`，完成后停写。未读配置或凭据，未操作 Git、网络、实服、18800、SQL、console 或进程，未构建地图/缓存，未修改生产文件或旧目录。原客户端使用分派给定路径，只读 `data/map`、精选 `data/objects` 与 `MixMaster.exe`；旧反汇编只读。

**建议下一实施切片：为固定 SHA 的 ob138 提供明确标记的「禁用层尾截断、启用层完整」兼容投影，保留通用 INA 严格解析。** 它有完整的 48 个启用层帧引用，覆盖 072–075 四图 182 组、2,714 个对象。不能把同样失败的 ob362 一并放宽，也不能给 missing-action/bounds 项补帧。

## 输入身份与复核范围

必读 README、CURRENT、T281、T283、T284、T286，并交叉 T288、当前 INA/parser/audit、既有 INA/XMP loader 研究。

- 全图输入是已有 `var/t283-284-root-map-audit-01.json`，9,594,419 字节，SHA-256 `0c5ee1ddec02fdfcf25a6ffdf116225ed8f7163456f2cabb28d7e2b18defe44d`。228 图、138,377 对象；本研究没有重新全扫或构建 228 图。
- 本次重读 16 张异常图及 101，共 17 个原 XMP；全部 SHA 与原报告相符，并用当前 `parse_map` 核对全部 207 个异常组的 resource/action/step/direction 和全部对象 id。原报告每组计数和对象身份保留在精选证据。
- 重读 8 个涉及已放置异常的 INA/AN 对，全部 SHA 与原报告相符；另检查 ob155 两个文件不存在，直属 objects 目录大小写不敏感枚举也无同名项。没有据此宣称其它发行包/归档里永远不存在。
- 原 EXE SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`，旧 `client-disassembly.txt` SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。先核身份，再经 PE 节表提取 13 个窗口、共 1,157 原字节；未执行 EXE。精选证据保存 VA、原机器码、窗口 SHA 和已有对应反汇编；没有新运行反汇编器。

| 本次读取源码 | SHA-256 |
|---|---|
| tools/ina.py | `1032a7a1fc5677937e8ec04ff9ca6b56ad46968ba8146e0c8dc897b9fda3e3c6` |
| tools/build_world.py | `0404db0b57b5788326125b04fa494fd72cd43f241cab0657b044a1ae14b25762` |
| tools/audit_map_references.py | `9515a77d44cb3a734eabff0c01e7e9ff81783473d6576e81d5a989ecfbb9d943` |
| tools/an_container.py | `0924dd6a75a67b3c50baea51ed10fdab99fa357c0db44f728f19fa98398701aa` |
| tools/map_object_assets.py | `bfa009c158ffd246ada86d5018edd3e665522e898508166aa3eecdf04b65b7a5` |

这些生产源码读取前后指纹相同。源码身份与父任务提供的 HEAD 分开记录，本任务没有运行 Git 查询。两个既有研究文本的 SHA 也在精选证据 `source_sha256`。

## 统计与真实分类

| 原审计项 | 实际资源及引用 | 本次分类 |
|---|---|---|
| 2 INA parse_failure | ob138 / ob362 | 两个都为 `0x10000001`，在已支持布局中到达 EOF；不是发现新版本/解密格式。源不完整的范围不同，见下文 |
| 1 INA missing + 1 AN missing | ob155；101 名字索引1、`mo155.XSR` | 当前 objects 目录确实缺文件，但名字表声明的对象引用数为0；不产生 `ina_unavailable` 对象组 |
| 194 ina_unavailable 组 | 5图、2,790对象 | ob138 182组/2,714对象；ob362 12组/76对象。是整文件严格解析失败扩散到全部引用，不能理解为194份文件缺失 |
| 6 invalid_or_unresolved_frames 组 | 6图、10对象 | 全部是具体整数帧超出真实 AN frame_count，非容器未支持、非缺AN、非反射错误 |
| 7 missing_action 组 | 5图、70对象 | INA存在且严格解析成功；原XMP请求的action id不存在。不能把XMP action当AN裸frame id |

这 207 组共 2,870 个对象，涉及16张图。101另为未使用名字声明。原审计的数字没有被改写，T281/T283/T284旧证据保持原状。

### ob138：只缺禁用层末尾12字节

INA 4,600字节，SHA `33c8862332db2be3d151b484f558bd1e0e56abffab28ad35a7b1e801df56eea3`；header `enabled=[1,0,0,0,0,0,0,0]`、layer0名字ob138、stride48、action_count48、directions1、banks全0。AN容器48帧，身份和每帧边界来自原审计且本次重核源SHA。

头部484字节；每个action单step、12字节action头、10字节events、8层×8字节，每action共86字节。因此声明结构终点为 `484 + 48*86 = 4612`。实际0–46动作完整；action47从4526开始，enabled layer0在4548–4555完整。EOF4600落在disabled layer6中：缺其aux1/aux2/aux3/flags四字节，以及disabled layer7全部八字节。当前 parser 在4597要求7字节而只余3，故正确报告严格结构不完整。

本次直接从**原字节**分别读取48个完整layer0记录，全部满足：action id=0..47、steps1、direction_offset0、order0、frame=id、rotation0、aux全0、flags32。没有补字节、调用放宽parser或改原INA。48个enabled帧均落AN范围0..47。

| 地图 | 初始组 | 对象 | 实际请求action |
|---|---:|---:|---|
| 072 | 47 | 522 | 0..46 |
| 073 | 48 | 1,111 | 0..47 |
| 074 | 39 | 319 | 0..7、12、13、15、20、21、22、23、24、25、26、27、28、29、30、31、32、33、34、35、36、37、38、39、40、41、42、43、44、45、46、47 |
| 075 | 48 | 762 | 0..47 |

原loader `45b4ec..45b523` 为每个action的step内存分配并清零；`45b560..45b636` 逐字段fread后继续循环，未根据返回值在此拒绝短读；`45b63c..45b6ad` 关闭文件后只加载enabled层的AN。正常绘制 `45b900..45b972` 按order寻找层、再检查该层指针/启用状态。这个固定样本layer0在每个step都是第一个order0；缺尾的禁用层不替代它。原版容忍短读不等于通用格式允许截断；本结论只支持这个固定源的有效层投影，不能对未知INA自动填零。

### ob362：缺到动作头和后续启用层，保持阻断

INA 2,040字节，SHA `8f1b62203c9e1d1f5a2ceae1d467f98facc4366560db55c44bb7d19d087a7e69`；同版本、单启用层、directions1，header声明24动作，AN有24帧。action0..17完整，action18从2032开始，仅有 `id18, steps1` 八字节，缺direction_offset以及整个step；action19..23没有源记录。本次不假设缺失动作仍是固定86字节，也不根据AN帧数补出action。

180图请求偶数action0..22：0..16共9组/60对象的已存记录完整；18/20/22共3组/16对象在源中没有完整记录。严格parser整文件拒绝，因此原报告共12组/76对象不可用。即使原fread继续执行，后续栈变量/动作id复用可能影响已分配记录，不能用“补0”“读到EOF为止”模拟原客户端，更不能宣称60对象已在Windows正常显示。保留已知不完整来源；缺文件原因、发行包历史及原实际运行效果未知。

### 六组帧越界与七组缺动作

| 地图 | 资源 / XMP action | 组 / 对象 | 原字节与容器事实 |
|---|---|---:|---|
| 009–013（五图XMP同SHA） | ob063 / 12 | 5 / 5 | INA action12→frame12，AN仅4帧（0..3）；各图object177 |
| 029 | ob021 / 15 | 1 / 5 | action15→frame15，AN仅14帧（0..13）；object139..143 |
| 025 | ob303 / 8、10 | 2 / 21 | INA动作仅0..7，AN8帧；8组10对象、10组11对象 |
| 055；056 | ob043 / 12；27 | 2 / 45 | INA仅0..7，共32帧；55图8对象、56图37对象。这里12/27虽可当AN帧下标，但XMP字段是action，不能跨过INA直接取像素 |
| 056 | ob016 / 16 | 1 / 2 | INA仅0..7，AN6帧 |
| 061；062 | ob047 / 43 | 2 / 2 | INA仅0..23，AN24帧 |

六个资源layer0名字都与exporter选用AN一致；不存在本批由「INA层名指向另一个AN」导致的扫描假阳性。全部初始step=0、direction=0，因此也不是全方向扫描的one-bank反射误报。精确对象id、XMP源SHA、资源SHA、初始帧以及原record25..33字段分布均在精选证据。

原行为边界：`454ed0..454ef2` 新INA节点清零；`45b470..45b4c5` 按action id写入动作槽。正常 `45b88b..45b8b7`、透明 `45bb5b..45bb87` 在动作槽NULL或step超范围时直接返回；正常 `45ba46..45ba5a`、透明 `45bd07..45bd1f` 在frame>=AN count或frame<0时返回，未进入像素函数。**缺动作/越界应当作为原绘制入口的无写入路径研究，不能默认是需要替换资源的可见缺图。** 当前构建器 `next(action)`/frame断言则会中断，属于生产兼容策略缺口。

但这不证明完整对象生命周期安全：`41b2f0..41b338` 的动画更新分支还有动作指针访问；本任务未闭合这些placement的全部状态转移、淡化尺寸查询、动态更新与Windows显示。故不选择立即放宽这13组生产构建，也不以文件visibility=false判“不生效”（当前parse_map依据原构造规则保留运行visible=true）。

### ob155 的真实缺文件与未使用声明

101图SHA `452984e60e0562dee3984128e81049ad42e10865c42fb6f7afa5193df640b873`；名字索引1为mo155.XSR、对象引用0。objects/ob155.ina与objects/ob155.an均不存在，也无大小写替身。T283已证名字表逐声明调用资源loader，故“无放置引用”不等于原版完全不尝试打开它；`45b181..45b1a4` 文件打开失败走NULL返回。报告应保留声明缺口和引用数，不将其升级为已放置对象资源缺失；本任务不造空文件、不删声明。

## 下一实施任务及验收门槛

建议另起 **「ob138固定源启用层完整尾截断兼容」**，限定离线实现，按以下可逆边界接入：

1. 保持 `parse_ina_bytes` 的默认严格EOF/完整字段契约；另设显式兼容profile或专用投影接口，只接受上述INA SHA和明确的header/48个完整enabled记录，并绑定当前ob138 AN源身份与48帧容器。原字节不改、不持久化补齐文件、不合成缺失禁用层原值。返回并保留 `source_incomplete/disabled_tail_bytes_missing=12/profile`，不能伪称完整INA解析成功。
2. 建立13个原窗口的有限fixture/验证工具；对固定ob138所需的零初始化、enabled层选择与order0优先规则做直接原字节复验。未知版本/不同SHA、启用layer6或7、启用层截断、改变order/rotation/flags、混合层配置都拒绝；ob362继续按原失败分类。若不能保留缺字段为未知并说明绘制不消费它们，则不接生产。
3. 对48个action独立校验frame0..47、无mirror和原完整字段；从四个固定XMP逐对象验证182组/2,714对象全部引用到上述投影。审计报告新增单独兼容状态，预计仅这182组离开 `ina_unavailable`；余12组ob362、6bounds、7missing-action、ob155声明缺失保持原诊断。不能简单把资源status全改为parsed。
4. 构建器只在明确profile下使用投影。初次验证只生成ob138资源级离线输出或单张有显式preview策略的临时地图目录；不注册MAPS、不覆盖web缓存、不全图构建。普通严格INA与既有四注册图的结果不变；给未知/截断样本的拒绝测试须有实际失败断言。
5. 接入正常renderer的离线验证须展示该profile来源和无占位/无补帧，单独记录像素/画面验证范围。不能将静态48帧有效、单图通过或2,714引用检查写作四图完整渲染验收，更不能称实服可进入。撤销profile及调用点即可回到当前严格拒绝，不需修改源资源或公共接口数据。

当前没有实施以上修改；这是下一任务的具体建议。若优先处理13组原绘制返回兼容，应另开独立任务先闭合动画更新和尺寸查询路径，不能与ob138尾截断兼容混在一个放宽条件里。

## 交付验证与未解边界

精选证据 `docs/evidence/t295-map-resource-gaps.json` 为222,521字节，SHA-256 `8b236de5676ce9dfea00d8dcceb644108e4eea47de56b9838ca2e227b820480f`。JSON保存原报告身份、17图身份、9资源条目、207组全部对象id、48个enabled记录直接字节验证、13个原EXE窗口。只选取本问题相关数据，未复制旧审计全历史。以只读内联Python核对源SHA、字段及计数，未新增或运行生产测试/全图构建。

本研究确定的是当前文件内容不足以及现有parser/loader差异；无法证明截断何时发生、是否发行包原样、是否存在另一个正确版本。没有把未知样本说成环境不可用。AN仅复用原报告容器边界并重核源身份，未新验全部RLE像素；secondary/tail、其它动画、未知格式、完整Windows生命周期及画面对照、全图可用性、地图启用与真实入图均未新增承诺。完成停写，待root验收。

Root独立复核：13原EXE窗口/1157B、17原XMP SHA及207组/2870对象id、所有资源SHA/缺失、48个ob138实际enabled层记录均与交付相符，var/t295-root-review-01.json。已读完整研究；同意仅固定SHA启用层投影作为下一离线实施，不放宽通用strict，不补ob362或越界/缺动作。
