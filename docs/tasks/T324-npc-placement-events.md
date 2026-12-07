# T324 — NPC placement 与接收事件的有限映射

2026-12-07；基线 `714887f346d3d22e568703015dbed81812f5c2ab`，隔离分支 `codex/t324-npc-placement-events`。只新增本任务 tool、unit、fixture、本文与忽略的 `var/t324`。已读 README、ARCHITECTURE、CURRENT、CONTRACTS、T022、T026、T320，核对 `gateway/entry.py`、`standalone.py` 接收 reducer 与 `web/live-connection.js` 转发。没有改生产代码、公共契约、配置、journal、缓存或旧证据；没有实服、SQL、SSH、进程、账号、网络或原程序执行。无需服务端新证据，未重新取得服务端文件。

**正常 kind5 消息的 placement 次数：6A=1；6B/6C/6D/6E/78=0。6A 同 key 不是复用对象：先新建与 placement，再删除旧对象并注册新对象。6C/6E/78 原 handler 不处理 kind5，连 NPC 坐标也不更新。** 次数针对固定版本成功走过正常处理路径；分配失败、资源表损坏和原包读取失败不在该结论内。

## 检查一：逐消息原调用表

分派第二级基址 `414e3c`，6A 对应索引位置 `41508e`；6A/6B/6C/6D 索引分别2f/30/31/32，6E索引33，78索引3a。fixture 保存索引和目标值，verifier从机器字节重新解码，不只信任地址注释。

| 消息（kind5） | 原入口与分支 | 对象与坐标行为 | `41e5d0` 次数 | 对已有主计数的影响 |
|---|---|---|---:|---|
| 6A，key不存在 | `4149a7→411720`，`411d4d..411e70` | new120→41ec60；初始化；虚坐标setter；显式placement；注册 | 1 | 在本包cell九格mask7加1 |
| 6A，key已存在，资源/坐标相同或不同 | 同上；`411de1`在`411e68→42d550`之前 | 不先查找旧对象；新对象先放置，注册阶段查key→42b220删旧→插新 | 1 | 旧足迹不减，新cell加1；坐标相同也再加 |
| 6B，key不存在 | `4149b6→411090`，`4115e3..4116f8` | 同样new120→41ec60；初始化、状态/额外byte/坐标/方向；注册 | 0 | 不加、不清 |
| 6B，key已存在 | 同上→`4116f0→42d550` | 删除旧对象再插入新对象；新坐标成为可见对象坐标 | 0 | 旧足迹留存，新坐标不形成placement |
| 6C，key存在或不存在 | `4149c5→408a90`；`408b16→408ca0→408df9→40902d` | kind5不属4、0..2、3，直接epilogue；无NPC查找、创建或setter | 0 | 不变 |
| 78，key存在或不存在 | `414a4c→40da50`；`40da79→40dac8→40db11→40db5a` | kind5不属4、0..2、3，直接return；无NPC查找或运动调用 | 0 | 不变 |
| 6E，key存在或不存在 | `4149e3→40db60`，kind门禁见独立补查节 | 不查NPC、不写状态或坐标，直接epilogue | 0 | 不变 |
| 6D，key存在 | `4149d4→403040`；`4030aa→42b220` | 移除容器、绘制列表、析构 | 0 | 无对应九格减计数 |
| 6D，key不存在 | `42b235..42b23d→42b269` | 未找到即返回 | 0 | 不变 |

6A/6B/6D key为 `((packed >> 3) & 1023)`，direction低3bit不是key；6C/6E/78为`packed & 8191`，但kind5被原路径忽略。同一个TCP body在两个不同接收事件出现，两次6A都placement；一次接收事件被SSE投影/快照恢复多次不构成第二次原接收。6A kind5分支没有status、旧resource、坐标相等或key存在的placement抑制条件。

6A/6B先提取14个common字节，随后NPC分支再读一个byte（`411de8`或`411677→4516c0`）；包括opcode的合成正常NPC记录为16B。此处只证明消费长度，未证明native拒绝尾部多余字节。本工具的严格固定长度是合成模型边界，不能直接当生产parser完整规范或任意坏包的native容错规范。

## 检查二：虚调用、同 key 替换与移动

构造器`41ec60`在`41ec8f`写虚表`51bc20`；随后`450f40`只写基础字段并调用`vtable+20`，没有改写虚表。以下虚槽均以原PE常量和对应函数窗口核实：

| 槽 | 实际函数 | 本次涉及行为 |
|---|---|---|
| +00 | 41ee70 | deleting destructor→41ed20；再清对象内存 |
| +04 | 450410 | 将参数低byte写到对象+b0/b4及目标坐标；先通过44e450投影画面坐标，无九格计数调用 |
| +20 | 41e4d0 | 读取计时、取文字并初始化NPC显示辅助字段；不是placement |
| +28 | 41ece0 | 只写对象+88状态byte |
| +34 | 450510 | 参数<8时只写方向+8e |

6A显式顺序是`411ddc virtual+4`→`411de1 call41e5d0`→额外byte与方向→`411e68 call42d550`。6B的对应坐标调用`41169c virtual+4`后直接方向/名称/注册，没有placement。基础setter`44e450`按地图尺寸裁剪的是**画面投影计算**；随后`450410`写+b0/b4的仍是原输入u8，不能据此把placement足迹改为任意width/height裁剪。

注册函数`42d550..42d680`先确保外观资源，再对NPC容器`d25328`按key查找；找到则`42d619→42b220`，之后`42d62e→42cef0`取得槽并`42d633`写入新指针。既不比较新旧resource，也不比较cell。它是删除旧对象、插入新对象，不是对原NPC调用setter；分配器未来可能复用地址不改变这个生命周期。

移除`42b220`删除容器结点、调用`427ff0`移出绘制列表，再经NPC虚表+0析构。已归档`41ee70→41ed20→4503b0→450320/4514e0→450e50`相关链：`4514e0`先把虚表换成`51c5b4`，因此`450e50`最后的+24槽为`41b140 ret`，不是某个未知NPC析构回调。没有九格减计数。沿用T320/T022有限删除结论，不把所有资源分配器、UI系统、异常展开或任意其他消息宣称全程序闭包。

固定反汇编中对`41e5d0`的直接call/jmp引用只有`411de1`，显式原源复验会重新枚举并要求相同。此搜索不是任意间接调用的全程序证明；本次补上的是实际6A/6B所用NPC虚槽、坐标setter、注册替换及6C/78的kind门禁及下节6E补查。未执行Windows客户端，也没有动态事件次数抓踪。

## 补查：6E 的 kind5 路径

主agent额外要求核清当前reducer的6E来源。只增加167B、五个有限代码窗口及已有分派常量扩展，不扩大完整状态机。`4149e3→40db60`读取10B固定记录（含opcode共11B）；kind5路径为：

1. `40dbb4 cmp al,4`，`40dbbc jne40dc74`。
2. `40dc74 cmp al,2`，`40dc76 ja40dd42`。
3. `40dd42 cmp al,3`，`40dd44 jne40df6d`。
4. `40df6d..40df92`恢复栈和安全cookie，return。

这些分支之间没有NPC查找、setter、状态写入、坐标写入或placement。status为0/1/2/其它值不会改变kind5提前返回，因此6E kind5同样native ignored。kind3的54 01与死亡/地图特殊路径在此前门禁之后，NPC不进入它们。新增合成测试覆盖已有/缺失key、四种status及不同坐标；没有用NPC结论外推角色/怪物/伙伴状态机。

## 检查三：移除、重进和共享计数的顺序例子

以下均合成，不是新的服务端流量。

| 有序事件 | 可见对象末态 | placement历史与计数 |
|---|---|---|
| 6A(K,A)→6A(K,A) | K在A | A两次，重叠格primary=2 |
| 6A(K,A)→6A(K,B) | K在B | A一次、B一次；不从A减去 |
| 6A(K,A)→6B(K,B) | K在B | 仅A一次；可见中心B无法重建正确计数 |
| 6B(K,A)→6A(K,A) | K在A | 仅后一次加1 |
| 6A(K,A)→6D(K)→6A(K,A) | K在A | A两次；可见性重进不幂等 |
| 6A(K,A)→6D(K)→6B(K,A) | K在A | A仍一次 |
| 6A(K,A)→6C/6E/78(K,B) | K仍在A | 后消息对native NPC忽略，A仍一次 |
| 6A(K,A)→EE disable→6A(K,A) | K在A | EE可消耗该格同一primary，后6A再加1 |

每次placement调用仍是T320的固定0..255九格（边角4或6格）、mask7、三通道primary uint8加法；无来源隔离，255+1变0。本文没有引入NPC独立OR层或中心去重。新地图实际格初始化是新的计数生命周期，不能用6D、6B、可见对象清空或一个本地快照擅自替代。新建SyntheticTrace只是测试显式新格上下文，不宣称66的完整原格初始化时点或EE同步完成屏障已核清。

## 接收适配审查合同与当前差异

未来生产接收适配应保留原opcode及kind，正常6A kind5在当前接收序只调用一次共享primary placement。6B更新可见NPC对象但不加；6C/6E/78 kind5不应被当作原NPC移动或placement；6D移除可见对象但不减。不要按payload hash、key、resource或中心去重真实不同接收事件。不要通过每次entity SSE、全中心数组、重新hydrate或刷新来重放计数。

当前`standalone.py`把6A/6B/6C合流成entity、均调用`remember_npc_block`；78找到对象后更新坐标并记中心，6E也是如此。`entry.py`丢失opcode到公共entity投影；`live-connection.js`转发entity/npc_blocks而不保留native放置调用语义。当前去重中心仅是T026有限场景OR阻挡，不能用它反推出累积次数。上述差异是静态代码事实，本任务不修改这些文件、不宣称出现过真实kind5 6C/6E/78包。

适配需要绑定epoch/client/zone/world/entry_generation/资源generation，并使用一次接收序；完整SSE计数快照只替换投影。研究`SyntheticTrace`的context只是调用方传入的不透明tuple，last_rx拒绝相同/旧序及旧context；它不是已接线的生产上下文校验器。`history_complete=False`固定保留：仅凭当前可见NPC或本轮这些消息，不能证明完整地图NPC放置史、全部EE已收到或未来不再补发。

仍未知：完整6E角色/怪物/伙伴状态机及其它NPC相关消息、资源加载异常与分配失败、地图初始化/重载及切图具体清格时点、全部动态实体/次计数/间接调用、服务器为何选择6A还是6B、真实同key重用/搬迁频率、当前服务端和Windows逐帧行为。没有给这些缺口造默认placement，未知消息不自动视为0；本工具拒绝模型范围外opcode/kind。

## 离线复验与指纹

新增41代码窗6825B及6常量（非认证代码/只读表，不是登录或实际协议抓包）。原文件整SHA匹配后核对每窗原机器字节和原反汇编行；归档模式解码273条直接call/jmp/条件跳转目标、5个NPC虚槽、基础析构虚槽及6个opcode分派。默认unit不读取外部原源，显式原源验证要求两个参数同时提供。

```sh
python3 -B -m unittest discover -s tests/unit -p test_npc_placement_events.py -v
python3 -B tools/research_npc_placement_events.py
python3 -B tools/research_npc_placement_events.py \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --client-asm /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt
```

23项合成unit通过（0.010秒），显式原双源复验通过。覆盖同key同值/换资源/换位置、不同key重叠、6B创建及替换、6C/6E/78存在/缺失忽略、6D移除及6A/6B重进、方向不入key、status不抑制、不同接收事件同payload重复、同序/旧序/旧context隔离、快照不累加且无别名修改、显式新格、EE共享减计数、256次回绕、固定255边界、坏合成包不改状态及导入无主动I/O。这些测试验证研究模型和固定证据，不是实服、完整生产适配或原进程运行验收。

| 产物/原源 | SHA-256 |
|---|---|
| MixMaster.exe | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| client-disassembly.txt | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| tool | `126e6f77604e81b2939806d306881dca83bccc827aad2bb8a5efd8d8c9ac19c1` |
| unit | `e832be15d320cdbea19b1f576ca7c951d833c160ddf30cdc63dc5bbd86cd3305` |
| fixture | `a6531bd540a96185bb76d18529a5a0c0f1a6f6f3a43e4530fbd018d4e7d21c99` |
| var/t324/unit-02.txt | `a55884b133e15b90709ab8d3094e5a37a62e0c10a850816aa651fe94fe8cc267` |
| var/t324/original-review-02.json | `9b9af22126eb4f15434fbb9ba96727afb3294dd7e4a1ed0ed6214a24d2167c54` |

有限提取记录在忽略的`var/t324/capture_evidence.py`，默认工具只stdout。交付本地提交后停写，待主agent独立审查；不修改旧T022/T026/T320原报告来覆盖历史结论。

## 主 agent 验收
root审读调用表/虚槽/字节核验器，独立23unit/0.010秒及原双源41窗口6825B/273直接边核验通过，集成c291836。归档evidence/t324-root-original.json，SHA9b9af22126eb4f15434fbb9ba96727afb3294dd7e4a1ed0ed6214a24d2167c54。只接受正常kind5有限映射，不推原分配失败或所有实体。按用户追加指示收束本研究，直接用于四图接收适配。
