# T601：059/023第二地图字段的有限复核
只读agent基线2f5d904；无改文件/构建/实服。root记录；已停工。结论：这两图沿现有主tileset ground接入，无需构造第二图层。

原1707 loader44fad1..44fbb5把offset17/19读为map+4/+6；second只转局部十进制字符串，44fba8..44fbb0实际以map+4调用44f740。44f740..44f79a用0x51d120 "%s%d.tile"、0x51d12c ".\\Data\\tile\\"打开主tile；44f22c..44f235以半格索引和map+0x10帧表绘制。该读取/绘制链不消费second。另有构造.xtl字符串的遗留代码，但没有对应打开调用，不臆造第二地面资源。

build_world odd/odd ground取值、主tile图集及world-player ground绘制符合此路径。059 tile2/second3，max ground127、272帧，1096对象/97初始引用组in-bounds；023 tile8/second2，max203、208帧，2220对象/70初始引用组in-bounds；全部对象AN/INA当前SHA匹配T281最终报告，复用已有核验。T317尾部解析：059 tail365325/42B/4区域，background位365366值0；023 tail403253/142B/14区域，background位403394值0；恰EOF，不进type22背景动画。

固定依据SHA256：
- MixMaster.exe 666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a。
- 原resource-lab/research/client-disassembly.txt baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e。
- 原机器码44fad1..44fbb5 5215cb42827492aa04eb0ce6785c66c1ce610d68a889d50d1b79a7ac50ebbdf7；44f740..44f79a 7c90431141d60284337defa88768e0c67679ce5bb9c88bfe81d0f3b94bbf466d；44f1ed..44f23a 10e3e3023d23e61f6009c3bdcb94927651b895a67da54aa7c1b740509c8effd9。
- 059.xmp 92168ec2d7c21df15026330b2b2014597faca64d6362ce7654f5c861a2820de2；023.xmp e69a470e51a786ed31355cb2715cc2ef63bc08f2418eb1df0005a1fa0b402543。
- tile/2.tile 47cc3ba62ea0a4454d6f1c3a121d043cdd98f931b432e33c23cc897c3a0247fa；8.tile 49ae5277010b979e462fa69f5e727babffcfaaaa9d6d0acf31eda5026543178e。
- var/t281-map-reference-audit-03.json e3ded8c33c3fcab703a11dcf9151b77120e5eeaa382512755b4c35015f359be2。

最小下一实现是原地图注册/region/资源导出与实际入图，不继续追second历史命名。保留second原值并说明当前1707 ground不消费。静态初始引用不等于动画：023有8个speed3对象，059有5个speed4对象，既有对象初始action/step限制保留，不伪称视觉全还原；实际出口/移动/动态碰撞/恢复仍待任务2验证。
