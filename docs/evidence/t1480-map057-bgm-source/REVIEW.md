# T1480 · 原1707地图057背景音乐：有限来源审查

**已闭合：057 → 原 `data/bgm/101.mp3`。** 这是原地图表字段、原 loader 和实际音乐消费者三段绑定，不是从文件名/地图名猜测。可推进只固定057的一轨网页表现；不需要游戏、SQL、第二账号或Windows样本。原 loop API 参数999、独立音乐启停与音量也已定位；不应写成“原版无限循环”。本次只读原件、只写 var/t1480，没有发布音频或实现公共代码，没有播放/试听、浏览器或Windows验收。

## 同版本来源及精确消费链

本地原根 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`；原 EXE SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`，与项目原1707信任基线一致。既有 `resource-lab/research/client-disassembly.txt` SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。本轮重算这两个完整文件SHA，并从同EXE提取有限函数窗原字节，详见 source-evidence.json 的11个窗口（原hex、SHA、VA与既有反汇编逐行）。未重新执行客户端或新开反汇编器。

1. `00425460–00425546`：加载器格式串 `0051c01c` 是 `.\\Data\\script\\map.sct`，读入并用原crypt参数0x7b解码；现项目 `protocol.crypt(...,123,TABLE[500])` 解完整8列。
2. `004255a0–0042566d`：按地图ID×0x94构造运行表；名称在+0x62dc02，x/y在+0x62dc84/88；继x/y后的**第5列（0基4）**经整数解析，`0042561c`写入 `word [map_id*0x94+0x62dc8c]`。
3. 原 map.sct SHA `2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87`。唯一057完整行：`57\t马吉利塔\t461\t565\t101\t0\t0\t0`。461/565是区域大图坐标，不是音乐参数；音乐字段是101。
4. `00480734–00480742`：从当前map word `00891a2c`取ID交 `0042c900` 地图加载链。`0042ca65`取得该ID，`0042caa2`乘0x94；`0042cb0e–0042cb50`从上述word取编号，原格式串 `0051c16c` 为 `.\\Data\\BGM\\%d.mp3`，把路径和**同一个音轨ID**交 `00454290`。因此本地图精确文件是101.mp3，不是057.mp3、effect/0057.wav、登入0.mp3或其它版本音轨。

原音轨 1,281,779 字节，SHA **`85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62`**。没有复制到web/cache、没有转码。有限帧结构核：ID3v2占1024B，3064个连续完整MPEG1 LayerIII帧，44,100 Hz、2声道、128kbps，末128B ID3v1；帧样本总数3,529,728，帧累计约80.039184秒。该时长含编码帧边界，不能称浏览器精确ended时间/无缝长度，也没有人耳音质结论。

## 原流管理、重复与启停

原全局音乐对象 `019ec7f8`；下述API名从同EXE的PE import表解析，DLL是同目录 mss32.dll（SHA `10d40012051e42e6d67a1319662bff0cb48d42e087675c648baea28135b3ba62`）。本次未分析DLL内部计数或进行Windows动态验证。

- **同轨不重开**：`00454290–004542e5` 比较目标音轨ID与对象+0x430；相等直接返回。不同轨且音频系统有效，旧handle存在则调用`00453d50`，再 `AIL_open_stream(driver,path,0)`。新handle保存+0x10，新track ID保存+0x430。
- **原重复参数**：`004542cc`明确push0x3e7（999），`004542d5`经IAT `0051b414`调用 `_AIL_set_stream_loop_count@8`。确证的是999参数，不是0/无限；“999次完整播放还是额外重复次数”及耗尽后的精确状态未在本次DLL内部或动态样本核定，不应凭HTML loop=true声称逐行为一致。
- **换轨关闭旧流**：`00453d50–00453d7c`对原handle调用 `AIL_pause_stream(handle,1)`、`AIL_close_stream(handle)`并置handle0。未见跨曲渐变/crossfade；不要新增后声称原效果。
- **地图加载后启用则恢复**：`0042cb55–0042cb78`先把全局音乐音量byte `0052d3e5`交`00453dc0`，再检查音乐enable byte `0052d3e4`；非0调用`00453d80`→`AIL_pause_stream(handle,0)`。同track路径仍会经过该音量/恢复门，但不再次open。
- **独立开关**：`0048c697–0048c6cf`开则pause0并写enable1，关则`00453da0`→pause1并写enable0；关闭音乐是暂停，不在这一路close/reopen。技能声音另有全局`0052d3e6/7`，不可把现网页“游戏音效”当作已证原BGM同一开关。
- **音量**：`00487a92–00487ae2`音乐控件值缩放到0x82，写`0052d3e5`并调用setter；`00453dc0–00453de5`把byte上限钳到0x82(130)，调用IAT `0051b428`的 `_AIL_set_stream_volume@8`。这是原参数范围，不是已证感知响度或HTML volume线性等价。
- `00453d20`另有service/start_stream；原非地图段`00494fa0–00494fd3`使用0.mp3并start。两个其它场景调用点`004945f2`与`00495993`会pause音乐，但本次没有追其全场景身份，不能把它们泛称“所有logout/断线都完全停止”。它们列为有限来源窗口，不授权新增登入音乐。网页离线/pagehide主动停止可作为明确安全适配。

## 现网页接点与最小057方案

FEATURES B12仍将地图音乐列为欠项；README/ARCHITECTURE及有效CONTRACTS未提供地图BGM能力。现 `web/index.html:30` 只有“游戏音效”开关；`world-player.js:28–31`把localStorage音效偏好/音量传给技能表现对象，**没有地图音乐播放器**。`switchMap:58`是资源加载且有generation/valid回调，`hydrateLive:75`才绑定权威地图状态；静态预览起始还默认worlds['057']，不能据此自动放057音乐。pagehide:33、disconnectOnline:484及非online阶段是新播放器清理接点。行号与文件SHA按本次读到版本固定，root正在独立集成其它功能，本报告不要求冻结其工作。

建议下一有限实现分工：

- 独立只读构建器核本证EXE/map字段/固定101原音频SHA，仅导出一轨byte-identical音频和固定 `{'057':101}` 音乐manifest。manifest注明原loop_parameter999、原volume参数域、原轨SHA/字节/编码；不枚举更多地图，不借地图显示名推音乐，不转码整套资源。
- 独立 `MapBGM` 小播放器供root接线，单音频对象；仅正常online+ready、真实owner/epoch/entry有效且state.map==world.map=='057'才可选101。用户显式BGM开关/手势启用；默认关。其它地图/未知/离线/失效context/pagehide立即停止旧轨，异步load/play promise用generation/token防回流。相同有效track重复SSE/刷新不得叠播或每帧从头播放。这里的权限/生命周期是网页适配，不能宣称原Windows自动播放政策。
- 音乐使用独立开关与音量最贴近原原语；若root选复用现音效总开关，必须明示网页适配并改“仅操作确认后播放”的旧提示。浏览器0..1音量映射到原0..130参数是界面映射，不等价于原输出响度。
- 第一有限交付可先闭合原音轨播放、同轨单实例、切图/停用/离线清理；若要求循环逐行为一致，需另补Miles loop-count999具体计数语义的窄证，或由root明确网页循环适配及上限。不得在报告中把未经核定的无限loop称原实现。本轮没有为此扩DLL反汇编研究。
- root负责公共index/world-player接线、共享缓存更新，以及全隔离正常页的用户手势/真实playing-ended/pause/切图/旧promise/音量验证。当前无浏览器、Windows、人耳试听或实际在线表现验收，不新增游戏/API动作、租约、SQL或实服驱动。

## 验证与范围

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1480/check.py` 仅纯本地读源、既有SCT decoder、PE import和MP3帧头检查。check01原失败为脚本窗口起点误填00425470（落指令内部），保留原log和check-draft01；改为实际函数起点00425460，check02通过，原文件未改。11窗/5原文件SHA/唯一057表行/固定路径/999原参数/3064帧结构均核同。

没有读取play/system.dat或凭据，没有扫音轨内容元数据/全资源解包，没有导出其它音轨。文件名仅在消费链确定后用作定位。本审查结束，主线首次强击术施放不依赖这项研究。
