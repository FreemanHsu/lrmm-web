# T874 · 活动宠加载期基础上限夹值

2026-12-09，基线 ba9f946。有限只读调查完成。**原静态代码存在“先按当前较低上限夹写 HP/MP，再建立协同加成上限，最后发送 67”的具体路径；T747 actual02 的包序列与它吻合。尚未证明 actual02 首次重登时加载输入是60724，也未证明当前部署实际执行了该夹值分支，因此不将它标为运行根因或已修复。**

## 已有正常退出证据完整复用

本次读取 CURRENT 补全、T747任务、T751、T870及其root补充、root-verification-02、selected-save-01、actual02完整report/raw，以及T870归档replay。没有再次立项“普通退出是否回退”。标准库重放actual02全部原包，独立解码三活动宠 BC/67/BD，并对6个含world的完整steps逐宠14属性断言一致；不依赖报告差异数组或只读actual01。

|actual02阶段|原包行 / epoch|HP / MP / maxHP / maxMP|
|---|---|---|
|首次入图基础BC，11次|1、4…31 / 374|41289 / 334 / 41289 / 334|
|首次最后BC、首67|34、39 / 374|41289 / 334 / 60724 / 705|
|before_use|完整step / 374|41301 / 346 / 60724 / 705|
|唯一普通3704生效|57 BD；58源85 / 374|HP60724；槽18数量984→983|
|pre_logout|完整step / 374|60724 / 346 / 60724 / 705|
|正常退出|offline375，零resync|不包含服务端保存成功证明|
|重登基础BC，11次|59、62…89 / 376|41289 / 334 / 41289 / 334|
|重登最后BC、首67|92、97 / 376|41289 / 334 / 60724 / 705|
|relogged/final_assets|完整steps / 376|41301 / 346 / 60724 / 705|
|最终正常退出、随后SQL|offline377之后|存档41301 / 346；药983|

各完整step主人装备有11槽，目标宠0/resource1318的三个宠装备均0。11次基础BC与11个主人装备的加载循环次数相容，**不是运行时逐件装备调用栈的证明**。selected-save-01不能倒推375后、376前的值，既往SQL没有关闭加载输入边界。T870保存/关闭证据无需重做。

## 精确静态调用链

记 `B=XBATTLE_HENCH=Hero+0x214+slot*0x554`，`H=B+4`。当前HP/MP分别是`B+0x76/+0x78 = H+0x72/+0x74`；上限是`B+0x7a/+0x7c = H+0x76/+0x78`。切勿混淆同一数值偏移在B和H上的意义。

|原地址与函数|本次确认的顺序/写入|
|---|---|
|U_Hench_Handle `0806222d–080622e1`、`0806251d–08062571`|活动position0选H=Hero+slot*0x554+0x218；加载列24/25写H+0x72/+0x74。复用既证字段，不重做保存setter调查。|
|同函数 `080627b8–080627c2`→`08062a70–08062a88`|活动分支调用`XHENCH_INFO::Refresh(false,false)`，此时后续主人协同尚未由OnEnd建立。|
|XHENCH_INFO::Refresh `08098eae–08098f2e`、`08099584–08099767`|先清H+0x76/+0x78两上限，再从基础属性及适用宠装备重算；false分支计算HP上限并在0809963e写入，MP上限在08099666写入。清的是上限，不是HP。目标宠实际无宠装备。|
|SetHero `080b54ad–080b54d1`|将已加载slot0的H按0x4ac字节复制至客户端结构；包括当前HP/MP。|
|SetHero `080b6c31–080b6c4a`|先`080b6c3a → OnEndGameDBLoad`，返回后才`080b6c45 → SendInitData`。|
|OnEndGameDBLoad `080acb6e–080acbb7`|遍历15主人装备槽；存在且IsValid的每件先`080acba2 → AdditionValue`，立即`080acbad → RefreshHenchData`。循环全部完成后才处理宠物协同成员。|
|同函数 `080acbb7–080acc94`|ClearHenchList后，针对存在活动槽0/1/2依次AdditionHench（slot0 `080acc13`），最后tail jump `080acbea`或`080acc8f → RefreshHenchData`。不是全部准备完后才第一次刷新。|
|RefreshHenchData `080ac62f–080ac708`|存在且owner指针有效的宠先`080ac6da → XBATTLE_HENCH::Refresh`，后者`080998a4`调用H的Refresh(false,false)。|
|同函数 `080ac8aa–080ac9b8`|有适用协同列表则通过`080ac949`/`080ac9a3 → SetSynergyValue`；本轮末尾slot0 `080ac985 → SendRefreshSTS`，slot1/2也各有发送。|
|SetSynergyValue `080959b0–08095b2f`、`08095ccc–08095d8b`|将协同属性合入并重算两上限（08095d61/08095d7f）；没有保留“早前被夹掉的HP”再恢复的机制证据。不能泛称它绝不改当前值：08095ade/08095af6也会把传入协同stats的HP/MP项加入当前值。|
|SendRefreshSTS `08092b9b–08092bb7`|直接以当前上限夹写HP/MP，**先改对象内存，后打包BC**，不是仅限制显示或序列化临时副本。|
|SendInitData `080b469e–080b46cd`→MakeMyInfoPacket `080957e0`|slot0构造67；MakeHenchPacketData `080952c0–0809530a`复制同一stats，故会携带已夹后的当前值及后来的加成上限。|

决定性的28字节窗口：

```text
08092b9b  0fb7467a  movzx eax,word [esi+0x7a]  ; maxHP
08092b9f  66394676  cmp word [esi+0x76],ax      ; HP
08092ba3  7604      jbe 08092ba9
08092ba5  66894676  mov word [esi+0x76],ax
08092ba9  0fb7467c  movzx eax,word [esi+0x7c]  ; maxMP
08092bad  66394678  cmp word [esi+0x78],ax      ; MP
08092bb1  7604      jbe 08092bb7
08092bb3  66894678  mov word [esi+0x78],ax
```

另两条顺序机器码：`080acba2 e8e9fefbff`调用AdditionValue，`080acbad e87ef9ffff`调用RefreshHenchData；`080b6c3a e8e15effff`调用OnEndGameDBLoad，`080b6c45 e8c6d7ffff`随后调用SendInitData。19个原窗口完整hex、窗口SHA和反汇编保存在replay.json。

## 结论的强度与唯一下一边界

已证静态机制：若某次早期BC发送前，同一B的HP/MP高于当时基础上限，`08092ba5/08092bb3`必然将对象当前值降低；稍后提高maxHP/maxMP本身不会复原夹掉的值。以已观察上限演示，输入60724/346或43269/346经过41289/334上限都会变41289/334；后来max60724/705与此不矛盾。replay中该算术仅为条件示例，不是原程序模拟执行或实服重演。

actual02第一条基础BC就已为41289/334，因此现有原包不能告诉我们它是“原加载值本来如此”还是“由更高值在第一条BC前夹成如此”。原ELF hash也不能证明当前运行镜像相同。本次未核原Windows、运行内存、加载SQL结果、保存队列或运行配置。未把这一行为认定为原版有意规则，更不修改客户端权威HP或补发用药。

**唯一下一必要边界：所选宠一次重入中，首次BC夹值前的真实载入HP/MP → `08092b9b`入口及`08092bb7`出口值。** 优先复用已有、能绑定同角色/槽/resource和相同重入的非秘密加载记录；若root安排新的有限观测，只需取得此边界。首次重登前的稳定离线同宠SQL高于基础上限、随后第一BC回基础上限，可先排除“存档本来已低”的解释，但仍不能单凭SQL证明具体指令已执行。要落到精确运行根因还须运行镜像匹配和上述同次加载/夹值锚；缺条件则保留欠项，不消费药品、不重复“正常退出是否回退”、不增加任意sleep、不扩大到全服。保存结果未确认的早读须保持未决。

## 复跑与停止

`python3 -B var/t874/replay.py > var/t874/replay.json`成功；6完整快照、88相关事件、两epoch各11基础BC+1加成BC+首67、19机器码窗口全部通过。脚本按固定hash只读原证据与原ELF/ASM，不导入游戏client/standalone，不执行原程序。只验证本调查，不重跑经济或全项目测试。

|产物/原输入|SHA256|
|---|---|
|var/t874/replay.py（7996字节）|d4adce53ae97b2656044672a53f32ea2aa362b51d35ea0cc9c1e14c3ee74a437|
|var/t874/replay.json（99819字节）|2c1f293797528e1b2e7b9f70a7fd16cb9b9775fc011b61825eb59d4edb659fa2|
|ZoneServer|5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb|
|ZoneServer.asm|dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea|
|actual02 report|6869f15e64d8ac394b5b04a2a04199586e8d68269159dde37ba3d593f5633c5e|
|actual02 raw|97ce17876be26d071310ba12a94362670bb89bb116e7199b876daf83adafd3e7|

其余必读证据和helper hash在脚本及JSON中固定。独有var两文件需root归档后才可清理。本任务仅写T874两文档和var/t874；没有提交、公共代码/记录/旧证据/原资料修改，没有实服、API、SQL、网络、Chrome、凭据、配置、进程或共享缓存操作。有限调查结束，不继续后台工作，不阻塞新增功能覆盖。
