# T075 普通商店 UI：原客户端有限静态映射

2026-12-07；分派基线 `9afa807df4c0f6afe6f7ef2ac9072f921ca899ad`。只读原1707 EXE、既有反汇编、N0090.sct及仓库研究/代码。未联网、登录、SQL、控制台、网关操作、缓存或生产修改；待主验，未提交。

## 结论与实现边界

普通商店链是 **当前 kind5 NPC → 本地 SCT type2「买／卖／关闭」菜单 → 选买才发9B mode0 → 9C目录 → 本地选数量/购物车 → 购买确认发9D**。商店窗口关闭与数量取消没有购买/取消包；已经发出的9D不会因关窗撤销。T066的协议、税价、85→BE及经济确认规则继续适用，本报告补 UI 控制流，不重审出售或其他业务。

本报告确认的是有地址和机器码的原版分支，不是原Windows运行录像或实服证据。原版9C关联及失效检查比网页拟实施的身份/epoch/revision契约弱；必须分开描述。尤其 **52 00 npc不能被命名为“原版收到后自动关闭商店”**：原52接收路径实际把NPC对象`+e8`写1；它没有直接隐藏目录。T066记录服务端服务关闭时会发此包，两个方向的事实同时保留，不为了语义整齐改写机器码。

## 打开和选买

| 前置条件/事件 | 原版可达路径与后置条件 | 网络行为 |
|---|---|---|
| 场景已选NPC，鼠标消息0x202，首参数−1 | `4926e0–49274d`读取选中对象`19f3288`，内部对象类别`+48==6`；`41ecc1`证明NPC构造器写6。网络kind5由既有`411d4d`构造NPC链对应，不能把内部6当线上kind6。按对象resource查`6370e4 + resource*4c8` | type≤50调用`46e1f0(index,resource)`本地菜单；type>50才是A6；当前type2不是A6 |
| 本地type2菜单 | `46e1f0`先隐藏旧商店1b1；内部两字节门禁保留原值不擅自命名。`46e299–2b5`保存NPC索引/资源；从SCT正文和选项读取，`46e321–382`给选项追加共用关闭文字并作@转换；显示菜单15b | 此普通菜单建立分支无发送 |
| N0090资源 | 原SCT首行`90 普通道具商人 44 5 0 2 2`，第6列type2；选项串`买@卖`。它证明资源90的本地菜单，不证明当前部署或当次可见 | 不使用名字或资源90作线上NPC索引 |
| 关闭末行 | `4860e2–107`先查当前NPC索引是否仍存在；`486109–132`检测最后一行，清本地辅助状态并隐藏菜单，直接返回 | 无A6/9B/9D。辅助`4acd50`也只有内存清理 |
| 选择非关闭行 | `486136→41e650`要求对象`+e8`非0，否则显示本地消息252并退出；随后以保存resource查菜单type | 尚未发送 |
| type2选买(序号0) | 跳表`4868cc[0]=0; 486898[0]=4862cb`。`4862cb–2f1`允许0/1/2，再到`4863b2`写9B、NPC:u8、选择序号:u8；`486257`发送后`48625f`隐藏菜单 | **买=9B mode0**。卖是序号1，仅记录菜单映射，不实施或研究卖出。理论序号2分支不等于当前资源90关闭会发送mode2：末行已先退出 |

这里只证明已有选中对象后的0x202回调，不宣称整个鼠标命中/自动接近/双击手势已经复刻。原版内部未命名门禁、显示文字编号、控件编号均保留，不编造C++函数名。

## 9C关联和窗口建立

`9C→414bbe→40f620`先读取npc:u8，以此查当前NPC容器`d25328`；不存在直接返回。存在则取**当时对象的resource**，从本地SCT取type，type2跳`40f6a0`。mode0分支清旧目录/购物车，读取税率、行数、商品resource及价格，按税率换算，保存目录顺序为slot，最后`40f723–733→46b690(count,npc,0)`显示商店1b1，设置当前NPC索引、mode0及目录数量，页码/购物车计数归零、清购物车数组。

这建立了“9C必须关联当前存在且本地type2的NPC”的证据，但**没有**证明原版校验“此前请求的NPC/资源”、服务`+e8`、同一请求revision或开窗意愿；接收分支没读这些条件。9C没有resource、request_id或epoch字段。原版可接受同槽已换成另一type2资源的迟到目录；本地关菜单后的迟到9C也仍可能开窗。网页不能复制这个缺口，必须要求唯一pending、同连接/epoch/身份和revision，pending关闭后只结束旧等待而不重新展示。

普通mode0客户端虽然消耗每行kind字节，`40f6e6`之后并不按它分支，仍把resource当普通物品；网页应保留严格codec的kind并按已审核类别授权，不能沿用原版忽略类别。

## 选择数量、确认与取消

以下数字是EXE控件ID及代码角色，未宣称已经核对原皮肤按钮中文字/坐标。

| 操作 | 原证据 | 后置条件与发送点 |
|---|---|---|
| 从目录把选中项送入购物车(控件1bd) | 控件跳表→`48ce2f`；要求拖选有效、来源标记3、目录项有效、mode0；`48ce94`购物车<100 | 非堆叠配置(maxCnt字段为0)直接加数量1；`48cf14–cfbe`复制resource、含税单价、目录slot，本地检查余额后标行有效。无9D |
| 可堆叠商品 | `48cebe–cf0f`检查静态物品`d2e6d8 + resource*538 > 0`，保存选择上下文`5ef4ac..b8`，显示数量窗口1dd并清输入 | 3704已有T066 maxCnt999。打开数量窗口无购买 |
| 数量输入/最大值 | `48d7b2`增减输入；控件1f2→`48d8ab`，来源3经跳表→`48dabe`，mode0→`48dad4`，按余额/单价与maxCnt选择上限 | 仅改输入文本；价格为0时上限走maxCnt。未把这些原版宽整数边界作为网页推荐算法 |
| 数量确认(控件1f3) | `48dcf1–dd3a`解析正整数；来源3跳`48e578`、mode0→`48e58e`；将数量截到maxCnt，复制本地购物车行并检查该行总价≤余额 | `48e64c`递增行数，`48e76f`标有效，随后隐藏数量窗口/取消输入焦点。**没有9D**；总购物车余额在最终确认再检查 |
| 数量取消(1f4/200) | `48dc46–dcec`隐藏数量及相关窗口、清局部标记；其路径没有调用481f20或4141e0 | 不提交购买。原共用取消路径也会隐藏1b1；不应声称一定“返回保留显示的购物车”。其它业务共用分支不展开 |
| 购买确认(控件1c6) | →`48d29c`，mode0→`48d2b2`；汇总price×qty，检查空槽数≥购物车行数、总GP≤余额 | 才在`48d306`调用`481f20`。mode0表→`481f7e`写9D；无购物车行则`481f57`直接退出。`482011`唯一发送后回到调用者隐藏1b1；**不等待成交确认就关窗** |
| 商店关闭控件1bb/1c7 | 同跳`48d19d–d1d9`；清拖选/输入焦点，隐藏1dd、1ba、1b2、1b1 | 无9D/取消包；没有清所有购物车内存的证据，但重新9C建立会清。不能把隐藏当服务器取消/资产回滚 |

`481bd0`只找控件并调用`4038e0`设置可见性；后者隐藏路径不执行开窗回调。`495fd0(0)`只取消输入焦点。上述关闭调用因此可具体证明无游戏包，不是仅因某个上层函数没出现opcode常量而推断。

本地购买确认失败也隐藏1b1并显示本地消息；原客户端空槽检查比服务端可堆叠规则保守，T066已说明差异。网页首批单行单件不需复制多行购物车，必须保留显式购买确认和发送前纯本地取消，并将发送后状态独立于窗口保存。当前没有额外确认弹框的调用证据：从1c6通过检查即发送，不能凭习惯增加一个“原版二次确认”。

## NPC离开、52和地图更换

| 事件 | 已确认原版分支 | 未证实/网页应采取的规则 |
|---|---|---|
| NPC离开可见集合(6D kind5) | `4149cf→403040`解kind/index，kind5→`42b220`从NPC容器删除、移显示列表并析构。已审本段没有商店关闭调用；之后新9C查不到该NPC会返回，原菜单选择入口也会返回 | 不宣称原版已有商店必自动关闭；购买确认/481f20分支本身未重查NPC存在。网页当前身份移除或复用立即失效目录，pending购买保持未知/恢复锁 |
| 52 mode1 | `4148ee→40d6a0`读mode1、npc、status；查容器后将status写NPC+e8(`41e660`) | 没有直接关窗/购物车清理；网页可依据审核的服务状态使目录失效 |
| 52 mode0 | 同处理器读npc并**写+e8=1**；mode其它值直接返回。原菜单非关闭选择检测此字段非0才继续 | T066服务端`SendCheckValidNpc`在关闭返回2时发送`52 00 npc`；这里不修正原版不一致，不凭52判交易成功/拒绝。网页把目标52通知当重新验证/失效触发，是保守策略，不是原版自动关窗事实 |
| 地图重建 | `480734–73e`以角色地图字段891a2c调用`42c900`；`42c93f–958`清各实体容器含`42b270`清全NPC，之后`42ca65–a9b`加载地图资源。新66→`40c2f0`进入世界场景切换(`40c461–475→44d750`)，存在虚调用初始化链 | 本次未补齐从该虚调用到480734的完整vtable证据、所有shop窗口重置/ESC/断线路径；**不能声称66/切图必调用48d19d**。网页在phase非online/新epoch无条件清目录与选择，禁止旧请求重放，这来自现有会话契约 |

没有证明“52/6D发出商店取消请求”的链。已发9D的权威结果继续由85/BE观察，UI隐藏不能终结经济pending；失效、partial、断线只按T066同步，不补发。NPC放置阻挡是否清除是T022另一问题，目录失效不清既有阻挡。

## 与当前网页的可实施映射

已读 `gateway/npc.py`、`npc_policy.py`、`dialogs.py`、`web/npc-ui.js`：它们是A6/A7服务，不应加入假A7选项或`NPC_QUEST_90`来接商店。下一步通用服务描述应区分客户端menu_type2与服务端type2，沿统一kind5选择/当前位置/会话锁，建立独立ordinary_shop目录状态。

1. 选NPC先显示已审核本地服务入口；“买”显式触发目录意图，9B mode0不由简单选中自动发送。资源90只是静态候选，实际索引与slot来自当前世界/当次9C。
2. pending_catalog绑定epoch、client、NPC索引/resource/generation、request_id；目录返回匹配后产生revision。关窗仅设置closed并保留等待锁，迟到9C不重开。原版弱关联不能作为网页降低门禁的理由。
3. 目录展示保持完整kind/resource/base_price/tax和slot；数量选择本地，首批数量固定1时不需要全购物车；购买确认才生成唯一操作ID。只读目录和真实消费分批验收。
4. 关闭、NPC身份变化、52或新epoch失效revision。若尚未发送，可本地取消；若9D已发，窗口可以隐藏但不得释放资产锁、显示“已撤销”、乐观加物或扣钱。
5. 原版这些UI分支没有线上事务去重或撤销；网页沿统一256 ID、共享锁、85+BE双后置条件和unknown恢复，不重发。不能将收到9C视为已购买、将购买后原版关窗视为成功。

本批不改生产UI或策略，不启用任何NPC服务；没有当前90部署/真实9C、购买/拒绝、税率边界、Windows视觉或完整原皮肤手势验收。全地图/完整商店系统不是本批阻塞条件。

## 离线复验

默认 `python3 -B tools/research_ordinary_shop_ui.py` 无外部路径依赖，验证归档机器码/反汇编摘录SHA、相对调用、包分派/type2分派、关闭/购买/数量控件分派及SCT字段。默认结果只证明归档一致和指定结构关系，不凭SHA自动证明完整控制流，也不重新认证原文件。

可选完整源认证：

```sh
python3 -B tools/research_ordinary_shop_ui.py \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --client-asm /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt \
  --npc-sct '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/N0090.sct'
```

三路径必须同时给出；验证全部原文件固定SHA、PE虚拟地址机器码、反汇编逐字片段及SCT解密文本。无需服务端临时副本、镜像、网络或写缓存。源client/asm/SCT SHA沿T066固定版本；下列数据地址的反汇编文本为空，因为跳表数据不当指令解读。源线性反汇编有局部错误解码（如401540首部），本报告不以该处指令名证明清理算法；9C直接调用和46b690明确清购物车仍有完整机器码。所有无符号函数只以地址和行为描述。

<!-- T075-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "npc_sct": "d7c22ff9e23de84093b99ac4404d26f987338f82de272eceede160294a208925"
  },
  "npc_sct_plain": "90\t普通道具商人\t44\t5\t0\t2\t2\r\n我是马吉利塔的道具商人。全城都没有像我卖那么便宜的\r\n如果有没用的东西就给我吧！给你丰厚的价格..\t\t\t\t\t\r\n买@卖\t\t\t\t\t\t\r\n",
  "anchors": [
    {
      "address": "004926e0",
      "hex": "51a13ce4520033c4890424837c2408ff0f85b6020000817c2410020200000f85a802000053e8b67dffffa188329f0133db3bc3743b8078480675350fb788e00000008bd169d2c804000080bae470630032770c8b40285150e8b3bafdffeb0e33c9668b48286a0151e863e2fcff83c408",
      "sha256": "d0cbfc0ccefa322633cce4122f1f2811da7ada815d29b614161227b49234493c",
      "assembly": "004926e0 push ecx\n004926e1 mov eax, dword ptr [0x52e43c]\n004926e6 xor eax, esp\n004926e8 mov dword ptr [esp], eax\n004926eb cmp dword ptr [esp + 8], -1\n004926f0 jne 0x4929ac\n004926f6 cmp dword ptr [esp + 0x10], 0x202\n004926fe jne 0x4929ac\n00492704 push ebx\n00492705 call 0x48a4c0\n0049270a mov eax, dword ptr [0x19f3288]\n0049270f xor ebx, ebx\n00492711 cmp eax, ebx\n00492713 je 0x492750\n00492715 cmp byte ptr [eax + 0x48], 6\n00492719 jne 0x492750\n0049271b movzx ecx, word ptr [eax + 0xe0]\n00492722 mov edx, ecx\n00492724 imul edx, edx, 0x4c8\n0049272a cmp byte ptr [edx + 0x6370e4], 0x32\n00492731 ja 0x49273f\n00492733 mov eax, dword ptr [eax + 0x28]\n00492736 push ecx\n00492737 push eax\n00492738 call 0x46e1f0\n0049273d jmp 0x49274d\n0049273f xor ecx, ecx\n00492741 mov cx, word ptr [eax + 0x28]\n00492745 push 1\n00492747 push ecx\n00492748 call 0x4609b0\n0049274d add esp, 8\n",
      "assembly_sha256": "d847d7cd13af75a5967f434d5d5fa7f059dadc1073331352cb163cacf6f3401f"
    },
    {
      "address": "0041ecc1",
      "hex": "c6464806",
      "sha256": "8408b75dd8ad70408731bb11898dc0ebd2ac707d5722f30403b73c762a58e704",
      "assembly": "0041ecc1 mov byte ptr [esi + 0x48], 6\n",
      "assembly_sha256": "8d1eee1f5328026746d07e35e103d450b88420e0b45888fad24460765cff3eac"
    },
    {
      "address": "0046e299",
      "hex": "8b542424881d8c729f018915a0729f01893da4729f01891d90729f01",
      "sha256": "eaac6e3531e9d2976e361785d6c9e91d381aab6727e70f0917ca9c382e930823",
      "assembly": "0046e299 mov edx, dword ptr [esp + 0x24]\n0046e29d mov byte ptr [0x19f728c], bl\n0046e2a3 mov dword ptr [0x19f72a0], edx\n0046e2a9 mov dword ptr [0x19f72a4], edi\n0046e2af mov dword ptr [0x19f7290], ebx\n",
      "assembly_sha256": "b3e10850a3feae2a7777bdaa3305e6b370de4e5a68a80015dda96f6c11209194"
    },
    {
      "address": "0046e321",
      "hex": "80bee470630001765d8d8668716300ba786d9f012bd08a08880c02403acb75f66a3c6a07e8460efcff83c4088bd0908a08403acb75f9bf786d9f012bc24f908a4f01473acb75f88bc8c1e9028bf2f3a58bc883e10368786d9f01f3a4e80e30fbff83c404eb1b6a3b6a07e8000efcff83c408ba786d9f018a0840880a423acb75f65368786d9f018d44241850b9ccf95e00e899bdfdff8b0db0329f01685b010000a3d0689f01e8d425fdff8bf0389e19010000750c8b86b40100003bc37402ffd0c6861901000001",
      "sha256": "1f556295bfe43965d7c5e8be68d6fc4fff5bcd7a4d8c8acbd13118d5ccf420cf",
      "assembly": "0046e321 cmp byte ptr [esi + 0x6370e4], 1\n0046e328 jbe 0x46e387\n0046e32a lea eax, [esi + 0x637168]\n0046e330 mov edx, 0x19f6d78\n0046e335 sub edx, eax\n0046e337 mov cl, byte ptr [eax]\n0046e339 mov byte ptr [edx + eax], cl\n0046e33c inc eax\n0046e33d cmp cl, bl\n0046e33f jne 0x46e337\n0046e341 push 0x3c\n0046e343 push 7\n0046e345 call 0x42f190\n0046e34a add esp, 8\n0046e34d mov edx, eax\n0046e34f nop \n0046e350 mov cl, byte ptr [eax]\n0046e352 inc eax\n0046e353 cmp cl, bl\n0046e355 jne 0x46e350\n0046e357 mov edi, 0x19f6d78\n0046e35c sub eax, edx\n0046e35e dec edi\n0046e35f nop \n0046e360 mov cl, byte ptr [edi + 1]\n0046e363 inc edi\n0046e364 cmp cl, bl\n0046e366 jne 0x46e360\n0046e368 mov ecx, eax\n0046e36a shr ecx, 2\n0046e36d mov esi, edx\n0046e36f rep movsd dword ptr es:[edi], dword ptr [esi]\n0046e371 mov ecx, eax\n0046e373 and ecx, 3\n0046e376 push 0x19f6d78\n0046e37b rep movsb byte ptr es:[edi], byte ptr [esi]\n0046e37d call 0x421390\n0046e382 add esp, 4\n0046e385 jmp 0x46e3a2\n0046e387 push 0x3b\n0046e389 push 7\n0046e38b call 0x42f190\n0046e390 add esp, 8\n0046e393 mov edx, 0x19f6d78\n0046e398 mov cl, byte ptr [eax]\n0046e39a inc eax\n0046e39b mov byte ptr [edx], cl\n0046e39d inc edx\n0046e39e cmp cl, bl\n0046e3a0 jne 0x46e398\n0046e3a2 push ebx\n0046e3a3 push 0x19f6d78\n0046e3a8 lea eax, [esp + 0x18]\n0046e3ac push eax\n0046e3ad mov ecx, 0x5ef9cc\n0046e3b2 call 0x44a150\n0046e3b7 mov ecx, dword ptr [0x19f32b0]\n0046e3bd push 0x15b\n0046e3c2 mov dword ptr [0x19f68d0], eax\n0046e3c7 call 0x4409a0\n0046e3cc mov esi, eax\n0046e3ce cmp byte ptr [esi + 0x119], bl\n0046e3d4 jne 0x46e3e2\n0046e3d6 mov eax, dword ptr [esi + 0x1b4]\n0046e3dc cmp eax, ebx\n0046e3de je 0x46e3e2\n0046e3e0 call eax\n0046e3e2 mov byte ptr [esi + 0x119], 1\n",
      "assembly_sha256": "9a92e08eb041ab1098306011f932abac35d5254e4f73a6f16ff011620e14dd48"
    },
    {
      "address": "004860e2",
      "hex": "a1a0729f018d4c2408518d54241052b92853d20089442410e83171f8ff8b083b0d2c53d20074b4a1d0689f01483bf07521e8a811f8ff803801750ce89e11f8ff8bc8e8276c02006a008bcde8aed7f7ffeb897f878b4910e81285f9ff84c075246a006a0068fc0000006a01e83e90faff8b0db0329f0183c40850e8afb1fbffe957ffffff8b0da4729f018bc169c0c80400000fb680e470630083c0fe83f8310f87df0600000fb690cc684800ff249598684800",
      "sha256": "df9254b03dad6f7993aa1ee1cc83f34c3038324cb1f2d2d71ecde7c330fb4860",
      "assembly": "004860e2 mov eax, dword ptr [0x19f72a0]\n004860e7 lea ecx, [esp + 8]\n004860eb push ecx\n004860ec lea edx, [esp + 0x10]\n004860f0 push edx\n004860f1 mov ecx, 0xd25328\n004860f6 mov dword ptr [esp + 0x10], eax\n004860fa call 0x40d230\n004860ff mov ecx, dword ptr [eax]\n00486101 cmp ecx, dword ptr [0xd2532c]\n00486107 je 0x4860bd\n00486109 mov eax, dword ptr [0x19f68d0]\n0048610e dec eax\n0048610f cmp esi, eax\n00486111 jne 0x486134\n00486113 call 0x4072c0\n00486118 cmp byte ptr [eax], 1\n0048611b jne 0x486129\n0048611d call 0x4072c0\n00486122 mov ecx, eax\n00486124 call 0x4acd50\n00486129 push 0\n0048612b mov ecx, ebp\n0048612d call 0x4038e0\n00486132 jmp 0x4860bd\n00486134 jg 0x4860bd\n00486136 mov ecx, dword ptr [ecx + 0x10]\n00486139 call 0x41e650\n0048613e test al, al\n00486140 jne 0x486166\n00486142 push 0\n00486144 push 0\n00486146 push 0xfc\n0048614b push 1\n0048614d call 0x42f190\n00486152 mov ecx, dword ptr [0x19f32b0]\n00486158 add esp, 8\n0048615b push eax\n0048615c call 0x441310\n00486161 jmp 0x4860bd\n00486166 mov ecx, dword ptr [0x19f72a4]\n0048616c mov eax, ecx\n0048616e imul eax, eax, 0x4c8\n00486174 movzx eax, byte ptr [eax + 0x6370e4]\n0048617b add eax, -2\n0048617e cmp eax, 0x31\n00486181 ja 0x486866\n00486187 movzx edx, byte ptr [eax + 0x4868cc]\n0048618e jmp dword ptr [edx*4 + 0x486898]\n",
      "assembly_sha256": "78ab91716f08374a52161ce1648b34dda1d84fb94d286464620bbcd1898f8a42"
    },
    {
      "address": "00486257",
      "hex": "e884dff8ff83c4046a008bcde878d6f7ff8d4c2410c78424ec2b0000ffffffffe894b6fcffe93cfeffff",
      "sha256": "3f788d4ec40ad77292a87234ab5c567ac077da0f558730fcd456403e417da089",
      "assembly": "00486257 call 0x4141e0\n0048625c add esp, 4\n0048625f push 0\n00486261 mov ecx, ebp\n00486263 call 0x4038e0\n00486268 lea ecx, [esp + 0x10]\n0048626c mov dword ptr [esp + 0x2bec], 0xffffffff\n00486277 call 0x451910\n0048627c jmp 0x4860bd\n",
      "assembly_sha256": "9ba28034965ce468eeb91c40e14d7478b0526d1b1d5e86c56b257cc1fe5b0f91"
    },
    {
      "address": "004862cb",
      "hex": "85f6740e83fe01740983fe020f85e0fdffff8d4c2410e84ab2fcffc78424ec2b000002000000e9bc000000",
      "sha256": "5336ca560709c5973128b90cbac636769208bafd1d366ad3282b04a63c236e18",
      "assembly": "004862cb test esi, esi\n004862cd je 0x4862dd\n004862cf cmp esi, 1\n004862d2 je 0x4862dd\n004862d4 cmp esi, 2\n004862d7 jne 0x4860bd\n004862dd lea ecx, [esp + 0x10]\n004862e1 call 0x451530\n004862e6 mov dword ptr [esp + 0x2bec], 2\n004862f1 jmp 0x4863b2\n",
      "assembly_sha256": "cdfa481c699deef328efb8909b511c58e622737b30d184c84f8e7accc726b507"
    },
    {
      "address": "004863b2",
      "hex": "689b0000008d4c2414e800b2fcff33d28a15a0729f018d4c241052e8eeb1fcff568d4c2414e8e4b1fcff8d44241050e971feffff",
      "sha256": "67a57cfc0d6ad97e41224f7b928e59bc8c32fd098a3bf18a5b8c47e2781b7c74",
      "assembly": "004863b2 push 0x9b\n004863b7 lea ecx, [esp + 0x14]\n004863bb call 0x4515c0\n004863c0 xor edx, edx\n004863c2 mov dl, byte ptr [0x19f72a0]\n004863c8 lea ecx, [esp + 0x10]\n004863cc push edx\n004863cd call 0x4515c0\n004863d2 push esi\n004863d3 lea ecx, [esp + 0x14]\n004863d7 call 0x4515c0\n004863dc lea eax, [esp + 0x10]\n004863e0 push eax\n004863e1 jmp 0x486257\n",
      "assembly_sha256": "8065f847b34ed17a8eea92ab4580ca7fb40ac1b2a115cfd91df965b678a275a1"
    },
    {
      "address": "0041e650",
      "hex": "8a81e8000000c3cccccccccccccccccc8a4424048881e8000000c20400",
      "sha256": "1a59ee60f9c967814cb7a1ba45c34995a684e328c4e3d8d2ce5b9dcca818f3a6",
      "assembly": "0041e650 mov al, byte ptr [ecx + 0xe8]\n0041e656 ret \n0041e657 int3 \n0041e658 int3 \n0041e659 int3 \n0041e65a int3 \n0041e65b int3 \n0041e65c int3 \n0041e65d int3 \n0041e65e int3 \n0041e65f int3 \n0041e660 mov al, byte ptr [esp + 4]\n0041e664 mov byte ptr [ecx + 0xe8], al\n0041e66a ret 4\n",
      "assembly_sha256": "008744941058fcc4189e486bb915ad3be040c4af0c9d48ca16926d1078086707"
    },
    {
      "address": "004acd50",
      "hex": "33c08941488801894104c7410c0f270000894130894134c74140ff00000089414489413888413c89411cc3",
      "sha256": "29093390cfc464d93e11a70972435aef0416902d225f2a102c202f5754c01b2a",
      "assembly": "004acd50 xor eax, eax\n004acd52 mov dword ptr [ecx + 0x48], eax\n004acd55 mov byte ptr [ecx], al\n004acd57 mov dword ptr [ecx + 4], eax\n004acd5a mov dword ptr [ecx + 0xc], 0x270f\n004acd61 mov dword ptr [ecx + 0x30], eax\n004acd64 mov dword ptr [ecx + 0x34], eax\n004acd67 mov dword ptr [ecx + 0x40], 0xff\n004acd6e mov dword ptr [ecx + 0x44], eax\n004acd71 mov dword ptr [ecx + 0x38], eax\n004acd74 mov byte ptr [ecx + 0x3c], al\n004acd77 mov dword ptr [ecx + 0x1c], eax\n004acd7a ret \n",
      "assembly_sha256": "38ac2bd6b2effccdd023b08c099ad37f020408cc066b71441fae156a0d40f53a"
    },
    {
      "address": "0040f620",
      "hex": "81ec40010000a13ce4520033c453568bb4244c0100008bce89842444010000e87c2004008ad8660fb6c38d4c240c518d54241452b92853d200885c241389442414e8cadbffff8b003b052c53d2000f84e40700008b40100fb788e000000069c9c80400000fb681e470630083c0fe83f8090f87c10700005557ff248570fe40008bcee81920040084c00f858e000000e88c1effffe8d71effff8bcee800200400b928d5520050e885be09008bcee8ee1f04000fb6c033ed85c0894424147e44bf1c6698008bcee8d51f04008bcee80e2004008bce8bd8e80520040050b928d55200c647fc01891fe8d4be09008947048b44241466896f0a4583c7143be87cc58a5c24138b4424140fb6d36a005250b9a8125500e858bf0500e919070000",
      "sha256": "f77e4e6a6b7a21e23f823c345330d2dfb35ea370b2368be068fe08d960560691",
      "assembly": "0040f620 sub esp, 0x140\n0040f626 mov eax, dword ptr [0x52e43c]\n0040f62b xor eax, esp\n0040f62d push ebx\n0040f62e push esi\n0040f62f mov esi, dword ptr [esp + 0x14c]\n0040f636 mov ecx, esi\n0040f638 mov dword ptr [esp + 0x144], eax\n0040f63f call 0x4516c0\n0040f644 mov bl, al\n0040f646 movzx ax, bl\n0040f64a lea ecx, [esp + 0xc]\n0040f64e push ecx\n0040f64f lea edx, [esp + 0x14]\n0040f653 push edx\n0040f654 mov ecx, 0xd25328\n0040f659 mov byte ptr [esp + 0x13], bl\n0040f65d mov dword ptr [esp + 0x14], eax\n0040f661 call 0x40d230\n0040f666 mov eax, dword ptr [eax]\n0040f668 cmp eax, dword ptr [0xd2532c]\n0040f66e je 0x40fe58\n0040f674 mov eax, dword ptr [eax + 0x10]\n0040f677 movzx ecx, word ptr [eax + 0xe0]\n0040f67e imul ecx, ecx, 0x4c8\n0040f684 movzx eax, byte ptr [ecx + 0x6370e4]\n0040f68b add eax, -2\n0040f68e cmp eax, 9\n0040f691 ja 0x40fe58\n0040f697 push ebp\n0040f698 push edi\n0040f699 jmp dword ptr [eax*4 + 0x40fe70]\n0040f6a0 mov ecx, esi\n0040f6a2 call 0x4516c0\n0040f6a7 test al, al\n0040f6a9 jne 0x40f73d\n0040f6af call 0x401540\n0040f6b4 call 0x401590\n0040f6b9 mov ecx, esi\n0040f6bb call 0x4516c0\n0040f6c0 mov ecx, 0x52d528\n0040f6c5 push eax\n0040f6c6 call 0x4ab550\n0040f6cb mov ecx, esi\n0040f6cd call 0x4516c0\n0040f6d2 movzx eax, al\n0040f6d5 xor ebp, ebp\n0040f6d7 test eax, eax\n0040f6d9 mov dword ptr [esp + 0x14], eax\n0040f6dd jle 0x40f723\n0040f6df mov edi, 0x98661c\n0040f6e4 mov ecx, esi\n0040f6e6 call 0x4516c0\n0040f6eb mov ecx, esi\n0040f6ed call 0x451700\n0040f6f2 mov ecx, esi\n0040f6f4 mov ebx, eax\n0040f6f6 call 0x451700\n0040f6fb push eax\n0040f6fc mov ecx, 0x52d528\n0040f701 mov byte ptr [edi - 4], 1\n0040f705 mov dword ptr [edi], ebx\n0040f707 call 0x4ab5e0\n0040f70c mov dword ptr [edi + 4], eax\n0040f70f mov eax, dword ptr [esp + 0x14]\n0040f713 mov word ptr [edi + 0xa], bp\n0040f717 inc ebp\n0040f718 add edi, 0x14\n0040f71b cmp ebp, eax\n0040f71d jl 0x40f6e4\n0040f71f mov bl, byte ptr [esp + 0x13]\n0040f723 mov eax, dword ptr [esp + 0x14]\n0040f727 movzx edx, bl\n0040f72a push 0\n0040f72c push edx\n0040f72d push eax\n0040f72e mov ecx, 0x5512a8\n0040f733 call 0x46b690\n0040f738 jmp 0x40fe56\n",
      "assembly_sha256": "d34cc774b71ec4ac4bc03d72d84668c3017e395acba029a6fbfaa727d3734aef"
    },
    {
      "address": "0046b759",
      "hex": "8b4c24108898190100008b442414a3a0729f018a4424183ac3890de0729f01891dd8729f01891ddc729f01891de4729f01751e8b0db0329f0168c9010000891d78729f01e8fe51fdff889819010000eb3b",
      "sha256": "d607c1dd9971a3bbaccff20f027ca17c97a0b6909a273459ed0751616d2e9e37",
      "assembly": "0046b759 mov ecx, dword ptr [esp + 0x10]\n0046b75d mov byte ptr [eax + 0x119], bl\n0046b763 mov eax, dword ptr [esp + 0x14]\n0046b767 mov dword ptr [0x19f72a0], eax\n0046b76c mov al, byte ptr [esp + 0x18]\n0046b770 cmp al, bl\n0046b772 mov dword ptr [0x19f72e0], ecx\n0046b778 mov dword ptr [0x19f72d8], ebx\n0046b77e mov dword ptr [0x19f72dc], ebx\n0046b784 mov dword ptr [0x19f72e4], ebx\n0046b78a jne 0x46b7aa\n0046b78c mov ecx, dword ptr [0x19f32b0]\n0046b792 push 0x1c9\n0046b797 mov dword ptr [0x19f7278], ebx\n0046b79d call 0x4409a0\n0046b7a2 mov byte ptr [eax + 0x119], bl\n0046b7a8 jmp 0x46b7e5\n",
      "assembly_sha256": "9578f6069e339af6262b3db08675ef8c1b803ce8e2d4cfc9bc3ca1adc09875c3"
    },
    {
      "address": "0046b7e5",
      "hex": "b9f401000033c0bf38088900f3ab5f5e891dec729f01891de8729f01881d80729f015bc20c00",
      "sha256": "3224397280b5d37b2b71147a68377eba3b60885316eb6c1f1d43f709d30b9ad4",
      "assembly": "0046b7e5 mov ecx, 0x1f4\n0046b7ea xor eax, eax\n0046b7ec mov edi, 0x890838\n0046b7f1 rep stosd dword ptr es:[edi], eax\n0046b7f3 pop edi\n0046b7f4 pop esi\n0046b7f5 mov dword ptr [0x19f72ec], ebx\n0046b7fb mov dword ptr [0x19f72e8], ebx\n0046b801 mov byte ptr [0x19f7280], bl\n0046b807 pop ebx\n0046b808 ret 0xc\n",
      "assembly_sha256": "0b06d31e2ce7e3f6e77fc8100c23c6f9a71ecfeabec32aa0efdf22375d085396"
    },
    {
      "address": "0048ce2f",
      "hex": "a08cc19e0184c00f84114e0000803d8ec19e01030f85f44d00008b0db0329f0153e84b3bfbff0fb60598c19e018d0480c1e0028a881866980084c90f84d64d00008b3d78729f0183ff040f87c74d0000ff24bde82449008a0d8dc19e0184c90f85b24d00008b15e4729f0183fa647c1168000000ff6820ffffff6a31e91b3f00008bb01c6698008bce69c9380500006639a9d8e6d200764d8b158cc19e01a190c19e018b0d94c19e018915acf45e008b1598c19e016a0168dd010000a3b0f45e00890db4f45e008915b8f45e00e8cf4cffffa174955e0050e8c490000083c40ce9354100008d0c92c1e10283ff0389b13c0889008bb020669800668b802666980066c78144088900010089b14008890066898146088900742c83ff0474270fb781440889000faf81400889003b05301a8900763b68000000ff6820ffffff6a1ee9573e00000fb781440889000faf81400889003b054cf45e00761468000000ff6820ffffff681e010000e92d3e0000c68138088900018b0ddc729f0142416bc90f3bd18915e4729f010f8e884c0000ff05dc729f01e97d4c0000",
      "sha256": "4b9d7daf343faaa17bff3187669e036a7d6a4c317c8d99f32b76dbf8de4d1fcd",
      "assembly": "0048ce2f mov al, byte ptr [0x19ec18c]\n0048ce34 test al, al\n0048ce36 je 0x491c4d\n0048ce3c cmp byte ptr [0x19ec18e], 3\n0048ce43 jne 0x491c3d\n0048ce49 mov ecx, dword ptr [0x19f32b0]\n0048ce4f push ebx\n0048ce50 call 0x4409a0\n0048ce55 movzx eax, byte ptr [0x19ec198]\n0048ce5c lea eax, [eax + eax*4]\n0048ce5f shl eax, 2\n0048ce62 mov cl, byte ptr [eax + 0x986618]\n0048ce68 test cl, cl\n0048ce6a je 0x491c46\n0048ce70 mov edi, dword ptr [0x19f7278]\n0048ce76 cmp edi, 4\n0048ce79 ja 0x491c46\n0048ce7f jmp dword ptr [edi*4 + 0x4924e8]\n0048ce86 mov cl, byte ptr [0x19ec18d]\n0048ce8c test cl, cl\n0048ce8e jne 0x491c46\n0048ce94 mov edx, dword ptr [0x19f72e4]\n0048ce9a cmp edx, 0x64\n0048ce9d jl 0x48ceb0\n0048ce9f push 0xff000000\n0048cea4 push 0xffffff20\n0048cea9 push 0x31\n0048ceab jmp 0x490dcb\n0048ceb0 mov esi, dword ptr [eax + 0x98661c]\n0048ceb6 mov ecx, esi\n0048ceb8 imul ecx, ecx, 0x538\n0048cebe cmp word ptr [ecx + 0xd2e6d8], bp\n0048cec5 jbe 0x48cf14\n0048cec7 mov edx, dword ptr [0x19ec18c]\n0048cecd mov eax, dword ptr [0x19ec190]\n0048ced2 mov ecx, dword ptr [0x19ec194]\n0048ced8 mov dword ptr [0x5ef4ac], edx\n0048cede mov edx, dword ptr [0x19ec198]\n0048cee4 push 1\n0048cee6 push 0x1dd\n0048ceeb mov dword ptr [0x5ef4b0], eax\n0048cef0 mov dword ptr [0x5ef4b4], ecx\n0048cef6 mov dword ptr [0x5ef4b8], edx\n0048cefc call 0x481bd0\n0048cf01 mov eax, dword ptr [0x5e9574]\n0048cf06 push eax\n0048cf07 call 0x495fd0\n0048cf0c add esp, 0xc\n0048cf0f jmp 0x491049\n0048cf14 lea ecx, [edx + edx*4]\n0048cf17 shl ecx, 2\n0048cf1a cmp edi, 3\n0048cf1d mov dword ptr [ecx + 0x89083c], esi\n0048cf23 mov esi, dword ptr [eax + 0x986620]\n0048cf29 mov ax, word ptr [eax + 0x986626]\n0048cf30 mov word ptr [ecx + 0x890844], 1\n0048cf39 mov dword ptr [ecx + 0x890840], esi\n0048cf3f mov word ptr [ecx + 0x890846], ax\n0048cf46 je 0x48cf74\n0048cf48 cmp edi, 4\n0048cf4b je 0x48cf74\n0048cf4d movzx eax, word ptr [ecx + 0x890844]\n0048cf54 imul eax, dword ptr [ecx + 0x890840]\n0048cf5b cmp eax, dword ptr [0x891a30]\n0048cf61 jbe 0x48cf9e\n0048cf63 push 0xff000000\n0048cf68 push 0xffffff20\n0048cf6d push 0x1e\n0048cf6f jmp 0x490dcb\n0048cf74 movzx eax, word ptr [ecx + 0x890844]\n0048cf7b imul eax, dword ptr [ecx + 0x890840]\n0048cf82 cmp eax, dword ptr [0x5ef44c]\n0048cf88 jbe 0x48cf9e\n0048cf8a push 0xff000000\n0048cf8f push 0xffffff20\n0048cf94 push 0x11e\n0048cf99 jmp 0x490dcb\n0048cf9e mov byte ptr [ecx + 0x890838], 1\n0048cfa5 mov ecx, dword ptr [0x19f72dc]\n0048cfab inc edx\n0048cfac inc ecx\n0048cfad imul ecx, ecx, 0xf\n0048cfb0 cmp edx, ecx\n0048cfb2 mov dword ptr [0x19f72e4], edx\n0048cfb8 jle 0x491c46\n0048cfbe inc dword ptr [0x19f72dc]\n0048cfc4 jmp 0x491c46\n",
      "assembly_sha256": "e07958d02708aa9b18e17d6bc35ff39c3723b37b959a9958c7415a4fb9bc18b4"
    },
    {
      "address": "0048d19d",
      "hex": "55c6058cc19e0100e8268e00005568dd010000e81b4affff5568ba010000e8104affff5568b2010000e8054affff5568b1010000e8fa49ffff83c424e95f4a0000",
      "sha256": "add51576e62df66fb3b3c9dd59051d72b99ab601eee56459c94240b2ff1d58b5",
      "assembly": "0048d19d push ebp\n0048d19e mov byte ptr [0x19ec18c], 0\n0048d1a5 call 0x495fd0\n0048d1aa push ebp\n0048d1ab push 0x1dd\n0048d1b0 call 0x481bd0\n0048d1b5 push ebp\n0048d1b6 push 0x1ba\n0048d1bb call 0x481bd0\n0048d1c0 push ebp\n0048d1c1 push 0x1b2\n0048d1c6 call 0x481bd0\n0048d1cb push ebp\n0048d1cc push 0x1b1\n0048d1d1 call 0x481bd0\n0048d1d6 add esp, 0x24\n0048d1d9 jmp 0x491c3d\n",
      "assembly_sha256": "c4742064af1219637bbcd6b03471275c650ed78b290abee164f75ba8e69de667"
    },
    {
      "address": "0048d29c",
      "hex": "8b3d78729f0183ff040f87d3000000ff24bdfc2449008b35e4729f0133d23bf57e16b8400889008bce0fb758040faf1803d383c0144975f133c9b8dc1c8900eb038d490080380075014183c0183d5c2489007cf03bce7c7483ff03742a83ff0474253b15301a8900770fe8154cffff68b1010000e9d30c0000",
      "sha256": "e7338d95f0b8478b248ad20be80bbf87e3ec013ee438b57fb80156612639b1ef",
      "assembly": "0048d29c mov edi, dword ptr [0x19f7278]\n0048d2a2 cmp edi, 4\n0048d2a5 ja 0x48d37e\n0048d2ab jmp dword ptr [edi*4 + 0x4924fc]\n0048d2b2 mov esi, dword ptr [0x19f72e4]\n0048d2b8 xor edx, edx\n0048d2ba cmp esi, ebp\n0048d2bc jle 0x48d2d4\n0048d2be mov eax, 0x890840\n0048d2c3 mov ecx, esi\n0048d2c5 movzx ebx, word ptr [eax + 4]\n0048d2c9 imul ebx, dword ptr [eax]\n0048d2cc add edx, ebx\n0048d2ce add eax, 0x14\n0048d2d1 dec ecx\n0048d2d2 jne 0x48d2c5\n0048d2d4 xor ecx, ecx\n0048d2d6 mov eax, 0x891cdc\n0048d2db jmp 0x48d2e0\n0048d2dd lea ecx, [ecx]\n0048d2e0 cmp byte ptr [eax], 0\n0048d2e3 jne 0x48d2e6\n0048d2e5 inc ecx\n0048d2e6 add eax, 0x18\n0048d2e9 cmp eax, 0x89245c\n0048d2ee jl 0x48d2e0\n0048d2f0 cmp ecx, esi\n0048d2f2 jl 0x48d368\n0048d2f4 cmp edi, 3\n0048d2f7 je 0x48d323\n0048d2f9 cmp edi, 4\n0048d2fc je 0x48d323\n0048d2fe cmp edx, dword ptr [0x891a30]\n0048d304 ja 0x48d315\n0048d306 call 0x481f20\n0048d30b push 0x1b1\n0048d310 jmp 0x48dfe8\n",
      "assembly_sha256": "e9d7bf3246d98831e7f1a5e9084a8a7934863d9752f88dc2ed56bf8470db53ca"
    },
    {
      "address": "0048d349",
      "hex": "6a01e8401efaff83c40850b9d0405d00e82255faff68b1010000e9800c000068000000ff6820ffffff68bd000000ebd0e8923effff68b1010000e9600c0000",
      "sha256": "af4772ebb30bfe0af8266fb2b7c450c584be24e211065a4076c66789894dc0c7",
      "assembly": "0048d349 push 1\n0048d34b call 0x42f190\n0048d350 add esp, 8\n0048d353 push eax\n0048d354 mov ecx, 0x5d40d0\n0048d359 call 0x432880\n0048d35e push 0x1b1\n0048d363 jmp 0x48dfe8\n0048d368 push 0xff000000\n0048d36d push 0xffffff20\n0048d372 push 0xbd\n0048d377 jmp 0x48d349\n0048d379 call 0x481210\n0048d37e push 0x1b1\n0048d383 jmp 0x48dfe8\n",
      "assembly_sha256": "992c8a5925881fb2b391e423d898be05114b41457d0440a59c287a6582117b25"
    },
    {
      "address": "0048d8ab",
      "hex": "5568e7030000e81a43ffff5568e1010000e80f43ffffa174955e008b0d40b5a10183c4103bc8740950e8f786000083c4040fb605aef45e0083f81f0f87514300000fb68838254900ff248d10254900",
      "sha256": "593f33b61837aa8fa521932f8011a016b53ba1fd40a10e1927fe53777fe61726",
      "assembly": "0048d8ab push ebp\n0048d8ac push 0x3e7\n0048d8b1 call 0x481bd0\n0048d8b6 push ebp\n0048d8b7 push 0x1e1\n0048d8bc call 0x481bd0\n0048d8c1 mov eax, dword ptr [0x5e9574]\n0048d8c6 mov ecx, dword ptr [0x1a1b540]\n0048d8cc add esp, 0x10\n0048d8cf cmp ecx, eax\n0048d8d1 je 0x48d8dc\n0048d8d3 push eax\n0048d8d4 call 0x495fd0\n0048d8d9 add esp, 4\n0048d8dc movzx eax, byte ptr [0x5ef4ae]\n0048d8e3 cmp eax, 0x1f\n0048d8e6 ja 0x491c3d\n0048d8ec movzx ecx, byte ptr [eax + 0x492538]\n0048d8f3 jmp dword ptr [ecx*4 + 0x492510]\n",
      "assembly_sha256": "c35414a677c2cc71f6562fa229f9fc72fa0e2343a1bd82a97fc2df8aecfb4cfd"
    },
    {
      "address": "0048dabe",
      "hex": "8b1578729f0183fa040f8770410000ff24955825490033c0c68424cc2c000000b93f0000008dbc24cd2c0000f3ab66abaa33c083fa03742383fa04741e0fb60db8f45e008d0c89c1e1028bb1206698003bf57427a1301a8900eb1c0fb60db8f45e008d0c89c1e1028bb1206698003bf57409a14cf45e0033d2f7f68b891c66980069c9380500000fb789d8e6d2003bc177043bf575028bc16a0a8d9424d02c00005250e847bf06008b0d74955e0083c40c8d8424cc2c000050e8e4840000e9bc400000",
      "sha256": "ad8a5abe801bb75d5bf16b84a62f472a2e710b9f5136d99de1b5ec49ad6f8239",
      "assembly": "0048dabe mov edx, dword ptr [0x19f7278]\n0048dac4 cmp edx, 4\n0048dac7 ja 0x491c3d\n0048dacd jmp dword ptr [edx*4 + 0x492558]\n0048dad4 xor eax, eax\n0048dad6 mov byte ptr [esp + 0x2ccc], 0\n0048dade mov ecx, 0x3f\n0048dae3 lea edi, [esp + 0x2ccd]\n0048daea rep stosd dword ptr es:[edi], eax\n0048daec stosw word ptr es:[edi], ax\n0048daee stosb byte ptr es:[edi], al\n0048daef xor eax, eax\n0048daf1 cmp edx, 3\n0048daf4 je 0x48db19\n0048daf6 cmp edx, 4\n0048daf9 je 0x48db19\n0048dafb movzx ecx, byte ptr [0x5ef4b8]\n0048db02 lea ecx, [ecx + ecx*4]\n0048db05 shl ecx, 2\n0048db08 mov esi, dword ptr [ecx + 0x986620]\n0048db0e cmp esi, ebp\n0048db10 je 0x48db39\n0048db12 mov eax, dword ptr [0x891a30]\n0048db17 jmp 0x48db35\n0048db19 movzx ecx, byte ptr [0x5ef4b8]\n0048db20 lea ecx, [ecx + ecx*4]\n0048db23 shl ecx, 2\n0048db26 mov esi, dword ptr [ecx + 0x986620]\n0048db2c cmp esi, ebp\n0048db2e je 0x48db39\n0048db30 mov eax, dword ptr [0x5ef44c]\n0048db35 xor edx, edx\n0048db37 div esi\n0048db39 mov ecx, dword ptr [ecx + 0x98661c]\n0048db3f imul ecx, ecx, 0x538\n0048db45 movzx ecx, word ptr [ecx + 0xd2e6d8]\n0048db4c cmp eax, ecx\n0048db4e ja 0x48db54\n0048db50 cmp esi, ebp\n0048db52 jne 0x48db56\n0048db54 mov eax, ecx\n0048db56 push 0xa\n0048db58 lea edx, [esp + 0x2cd0]\n0048db5f push edx\n0048db60 push eax\n0048db61 call 0x4f9aad\n0048db66 mov ecx, dword ptr [0x5e9574]\n0048db6c add esp, 0xc\n0048db6f lea eax, [esp + 0x2ccc]\n0048db76 push eax\n0048db77 call 0x496060\n0048db7c jmp 0x491c3d\n",
      "assembly_sha256": "c82fe19c596ec9797854f99259d01d8c56cc52b9df5f619d81d78c0797da7d3e"
    },
    {
      "address": "0048dc46",
      "hex": "5568e0010000e87f3fffff5568de010000e8743fffff5568b1010000e8693fffff0fb605b8f45e008d0c400fb705b4f45e0083c418c604cdf01c8900008b0db0329f018d1440681c030000c604d5f01c890000e8022dfbff3bc5742d80b8190100000175248b0db0329f0168dd010000e8e52cfbffc780000100001e010000c78004010000910100008b0db0329f0168dd010000e8c12cfbff558bc8e8f95bf7ff6801020000e9e50b00005568df010000e8d43effffa174955e008b480851e84eb206008bf283c40c3bf58bf80f8c243f00007f083bfd0f861a3f00000fb605aef45e0083f81f0f870a3f00000fb690b0254900ff24956c2549",
      "sha256": "f17004b3874e3afe1f5760f9b4b3da9e096df808aabef77d76843e94dc945e8e",
      "assembly": "0048dc46 push ebp\n0048dc47 push 0x1e0\n0048dc4c call 0x481bd0\n0048dc51 push ebp\n0048dc52 push 0x1de\n0048dc57 call 0x481bd0\n0048dc5c push ebp\n0048dc5d push 0x1b1\n0048dc62 call 0x481bd0\n0048dc67 movzx eax, byte ptr [0x5ef4b8]\n0048dc6e lea ecx, [eax + eax*2]\n0048dc71 movzx eax, word ptr [0x5ef4b4]\n0048dc78 add esp, 0x18\n0048dc7b mov byte ptr [ecx*8 + 0x891cf0], 0\n0048dc83 mov ecx, dword ptr [0x19f32b0]\n0048dc89 lea edx, [eax + eax*2]\n0048dc8c push 0x31c\n0048dc91 mov byte ptr [edx*8 + 0x891cf0], 0\n0048dc99 call 0x4409a0\n0048dc9e cmp eax, ebp\n0048dca0 je 0x48dccf\n0048dca2 cmp byte ptr [eax + 0x119], 1\n0048dca9 jne 0x48dccf\n0048dcab mov ecx, dword ptr [0x19f32b0]\n0048dcb1 push 0x1dd\n0048dcb6 call 0x4409a0\n0048dcbb mov dword ptr [eax + 0x100], 0x11e\n0048dcc5 mov dword ptr [eax + 0x104], 0x191\n0048dccf mov ecx, dword ptr [0x19f32b0]\n0048dcd5 push 0x1dd\n0048dcda call 0x4409a0\n0048dcdf push ebp\n0048dce0 mov ecx, eax\n0048dce2 call 0x4038e0\n0048dce7 push 0x201\n0048dcec jmp 0x48e8d6\n0048dcf1 push ebp\n0048dcf2 push 0x1df\n0048dcf7 call 0x481bd0\n0048dcfc mov eax, dword ptr [0x5e9574]\n0048dd01 mov ecx, dword ptr [eax + 8]\n0048dd04 push ecx\n0048dd05 call 0x4f8f58\n0048dd0a mov esi, edx\n0048dd0c add esp, 0xc\n0048dd0f cmp esi, ebp\n0048dd11 mov edi, eax\n0048dd13 jl 0x491c3d\n0048dd19 jg 0x48dd23\n0048dd1b cmp edi, ebp\n0048dd1d jbe 0x491c3d\n0048dd23 movzx eax, byte ptr [0x5ef4ae]\n0048dd2a cmp eax, 0x1f\n0048dd2d ja 0x491c3d\n0048dd33 movzx edx, byte ptr [eax + 0x4925b0]\n0048dd3a jmp dword ptr [edx*4 + 0x49256c]\n",
      "assembly_sha256": "d3abd05421a51634d1ec1b0baa0f294e55affa5723cd09d265f6399dd4fdd49b"
    },
    {
      "address": "0048e578",
      "hex": "8b2d78729f0183fd040f87ef010000ff24add02549000fb605b8f45e008d0c80c1e1028b991c6698008bc369c0380500000fb780d8e6d200993bf27c0f7f043bf876098bf8899424c02c00008b15e4729f018bb120669800668b89266698008d0492c1e00283fd0389983c0889006689b84408890089b04008890066898846088900742983fd0474240fb788440889000faf88400889003b0d301a8900763568000000ff6820ffffff6a1eeb4f0fb788440889000faf88400889003b0d4cf45e00761168000000ff6820ffffff681e010000eb28428915e4729f01e917010000",
      "sha256": "c0215358f30bca3f8ef447e0b135f55f892af215cfcdc0bbd381773db2aea67b",
      "assembly": "0048e578 mov ebp, dword ptr [0x19f7278]\n0048e57e cmp ebp, 4\n0048e581 ja 0x48e776\n0048e587 jmp dword ptr [ebp*4 + 0x4925d0]\n0048e58e movzx eax, byte ptr [0x5ef4b8]\n0048e595 lea ecx, [eax + eax*4]\n0048e598 shl ecx, 2\n0048e59b mov ebx, dword ptr [ecx + 0x98661c]\n0048e5a1 mov eax, ebx\n0048e5a3 imul eax, eax, 0x538\n0048e5a9 movzx eax, word ptr [eax + 0xd2e6d8]\n0048e5b0 cdq \n0048e5b1 cmp esi, edx\n0048e5b3 jl 0x48e5c4\n0048e5b5 jg 0x48e5bb\n0048e5b7 cmp edi, eax\n0048e5b9 jbe 0x48e5c4\n0048e5bb mov edi, eax\n0048e5bd mov dword ptr [esp + 0x2cc0], edx\n0048e5c4 mov edx, dword ptr [0x19f72e4]\n0048e5ca mov esi, dword ptr [ecx + 0x986620]\n0048e5d0 mov cx, word ptr [ecx + 0x986626]\n0048e5d7 lea eax, [edx + edx*4]\n0048e5da shl eax, 2\n0048e5dd cmp ebp, 3\n0048e5e0 mov dword ptr [eax + 0x89083c], ebx\n0048e5e6 mov word ptr [eax + 0x890844], di\n0048e5ed mov dword ptr [eax + 0x890840], esi\n0048e5f3 mov word ptr [eax + 0x890846], cx\n0048e5fa je 0x48e625\n0048e5fc cmp ebp, 4\n0048e5ff je 0x48e625\n0048e601 movzx ecx, word ptr [eax + 0x890844]\n0048e608 imul ecx, dword ptr [eax + 0x890840]\n0048e60f cmp ecx, dword ptr [0x891a30]\n0048e615 jbe 0x48e64c\n0048e617 push 0xff000000\n0048e61c push 0xffffff20\n0048e621 push 0x1e\n0048e623 jmp 0x48e674\n0048e625 movzx ecx, word ptr [eax + 0x890844]\n0048e62c imul ecx, dword ptr [eax + 0x890840]\n0048e633 cmp ecx, dword ptr [0x5ef44c]\n0048e639 jbe 0x48e64c\n0048e63b push 0xff000000\n0048e640 push 0xffffff20\n0048e645 push 0x11e\n0048e64a jmp 0x48e674\n0048e64c inc edx\n0048e64d mov dword ptr [0x19f72e4], edx\n0048e653 jmp 0x48e76f\n",
      "assembly_sha256": "d4a9f0d73082bd814dba052c6b51bb0e548f19db5efe223853ee5f44be77d5a8"
    },
    {
      "address": "0048e76f",
      "hex": "c68038088900018b0db0329f0168dd010000e81a22fbff6a008bc8e85151f7ff6a00e99f340000",
      "sha256": "4d0da3e42c3564b928d5d462dd2bd1c484ff0580c8fe35c0f8589e36034b4f3c",
      "assembly": "0048e76f mov byte ptr [eax + 0x890838], 1\n0048e776 mov ecx, dword ptr [0x19f32b0]\n0048e77c push 0x1dd\n0048e781 call 0x4409a0\n0048e786 push 0\n0048e788 mov ecx, eax\n0048e78a call 0x4038e0\n0048e78f push 0\n0048e791 jmp 0x491c35\n",
      "assembly_sha256": "529e8c6e448fd1a363f69bcce2ce17395574e60df94a7ab35167da3c4f303b7b"
    },
    {
      "address": "00481f4d",
      "hex": "a1e4729f015733ff3bc70f84d00000008d4c2404e8caf5fcffa178729f0183f80489bc24f81500007724ff248554204800689d000000eb0d68fb000000eb066a60eb026a618d4c2408e825f6fcff33c0a0a0729f018d4c240450e814f6fcff33c98a0d40d55200518d4c2408e802f6fcff33d28a15e4729f018d4c240452e8f0f5fcff393de4729f017e3456be440889008bff33c08a46028d4c240850e8d1f5fcff33c9668b0e518d4c240ce8e2f5fcffa1e4729f014783c6143bf87cd55e8d54240452e8ca21f9ff83c4048d4c2404c78424f8150000ffffffffe8e3f8fcff",
      "sha256": "7dc925ba0757e023c5ac7d815a933a7f7c1e4a5f04a99555686d5f949e1ac6c4",
      "assembly": "00481f4d mov eax, dword ptr [0x19f72e4]\n00481f52 push edi\n00481f53 xor edi, edi\n00481f55 cmp eax, edi\n00481f57 je 0x48202d\n00481f5d lea ecx, [esp + 4]\n00481f61 call 0x451530\n00481f66 mov eax, dword ptr [0x19f7278]\n00481f6b cmp eax, 4\n00481f6e mov dword ptr [esp + 0x15f8], edi\n00481f75 ja 0x481f9b\n00481f77 jmp dword ptr [eax*4 + 0x482054]\n00481f7e push 0x9d\n00481f83 jmp 0x481f92\n00481f85 push 0xfb\n00481f8a jmp 0x481f92\n00481f8c push 0x60\n00481f8e jmp 0x481f92\n00481f90 push 0x61\n00481f92 lea ecx, [esp + 8]\n00481f96 call 0x4515c0\n00481f9b xor eax, eax\n00481f9d mov al, byte ptr [0x19f72a0]\n00481fa2 lea ecx, [esp + 4]\n00481fa6 push eax\n00481fa7 call 0x4515c0\n00481fac xor ecx, ecx\n00481fae mov cl, byte ptr [0x52d540]\n00481fb4 push ecx\n00481fb5 lea ecx, [esp + 8]\n00481fb9 call 0x4515c0\n00481fbe xor edx, edx\n00481fc0 mov dl, byte ptr [0x19f72e4]\n00481fc6 lea ecx, [esp + 4]\n00481fca push edx\n00481fcb call 0x4515c0\n00481fd0 cmp dword ptr [0x19f72e4], edi\n00481fd6 jle 0x48200c\n00481fd8 push esi\n00481fd9 mov esi, 0x890844\n00481fde mov edi, edi\n00481fe0 xor eax, eax\n00481fe2 mov al, byte ptr [esi + 2]\n00481fe5 lea ecx, [esp + 8]\n00481fe9 push eax\n00481fea call 0x4515c0\n00481fef xor ecx, ecx\n00481ff1 mov cx, word ptr [esi]\n00481ff4 push ecx\n00481ff5 lea ecx, [esp + 0xc]\n00481ff9 call 0x4515e0\n00481ffe mov eax, dword ptr [0x19f72e4]\n00482003 inc edi\n00482004 add esi, 0x14\n00482007 cmp edi, eax\n00482009 jl 0x481fe0\n0048200b pop esi\n0048200c lea edx, [esp + 4]\n00482010 push edx\n00482011 call 0x4141e0\n00482016 add esp, 4\n00482019 lea ecx, [esp + 4]\n0048201d mov dword ptr [esp + 0x15f8], 0xffffffff\n00482028 call 0x451910\n",
      "assembly_sha256": "bbbf2abce0225520d414db23cfd76cbe871b2960927e534c33297b7d40ad24f0"
    },
    {
      "address": "0048dfe3",
      "hex": "68dd0100008b0db0329f01e8ad29fbff558bc8e8e558f7ffe93d3c0000",
      "sha256": "dbab0a59b7dac20aae8bcb59f76f3e8a34451dadd9a99a570f35917f7cd4d9cf",
      "assembly": "0048dfe3 push 0x1dd\n0048dfe8 mov ecx, dword ptr [0x19f32b0]\n0048dfee call 0x4409a0\n0048dff3 push ebp\n0048dff4 mov ecx, eax\n0048dff6 call 0x4038e0\n0048dffb jmp 0x491c3d\n",
      "assembly_sha256": "f02b2d26b4959c8c3a38c860e17ad8a2623b8e65c1c9bae5a5f866387fe010ae"
    },
    {
      "address": "00481bd0",
      "hex": "8b4424048b0db0329f0150e8c0edfbff85c0740f8b4c2408518bc8e8f01cf8ffb001c332c0c3",
      "sha256": "43be813f2a6b236c42f79d29c9a35a686bf0e23924cca885e5c71a2113ad514f",
      "assembly": "00481bd0 mov eax, dword ptr [esp + 4]\n00481bd4 mov ecx, dword ptr [0x19f32b0]\n00481bda push eax\n00481bdb call 0x4409a0\n00481be0 test eax, eax\n00481be2 je 0x481bf3\n00481be4 mov ecx, dword ptr [esp + 8]\n00481be8 push ecx\n00481be9 mov ecx, eax\n00481beb call 0x4038e0\n00481bf0 mov al, 1\n00481bf2 ret \n00481bf3 xor al, al\n00481bf5 ret \n",
      "assembly_sha256": "c1b09d220d83f8be340314bc4cb04b40e09b04448f6b01cfa21611cc73a17faa"
    },
    {
      "address": "004038e0",
      "hex": "568bf18a861901000084c075208b86b401000085c07424538a5c240c84db7402ffd0889e190100005b5ec204008a4424088886190100005ec204008a4c2408888e190100005ec20400",
      "sha256": "b0183876065f8d2c2e4be3f4b27ae5bbb92d12e1c29e0257d6a49e394501cb13",
      "assembly": "004038e0 push esi\n004038e1 mov esi, ecx\n004038e3 mov al, byte ptr [esi + 0x119]\n004038e9 test al, al\n004038eb jne 0x40390d\n004038ed mov eax, dword ptr [esi + 0x1b4]\n004038f3 test eax, eax\n004038f5 je 0x40391b\n004038f7 push ebx\n004038f8 mov bl, byte ptr [esp + 0xc]\n004038fc test bl, bl\n004038fe je 0x403902\n00403900 call eax\n00403902 mov byte ptr [esi + 0x119], bl\n00403908 pop ebx\n00403909 pop esi\n0040390a ret 4\n0040390d mov al, byte ptr [esp + 8]\n00403911 mov byte ptr [esi + 0x119], al\n00403917 pop esi\n00403918 ret 4\n0040391b mov cl, byte ptr [esp + 8]\n0040391f mov byte ptr [esi + 0x119], cl\n00403925 pop esi\n00403926 ret 4\n",
      "assembly_sha256": "7fc7b1772137ba51e53dda80c791f69ee42b3f2f9121aefaaebf50d4bee74d3d"
    },
    {
      "address": "00495fd0",
      "hex": "a140b5a10185c07403c600008b44240485c0a340b5a10174268b4808518b4810e88b82faffa140b5a1018b50108b40048982ac5300008b0d40b5a101c60101c3",
      "sha256": "419320eb66d6bd4b1f274628ab8239622902e3e2ddf7d70d9f99b04a8d96d2ac",
      "assembly": "00495fd0 mov eax, dword ptr [0x1a1b540]\n00495fd5 test eax, eax\n00495fd7 je 0x495fdc\n00495fd9 mov byte ptr [eax], 0\n00495fdc mov eax, dword ptr [esp + 4]\n00495fe0 test eax, eax\n00495fe2 mov dword ptr [0x1a1b540], eax\n00495fe7 je 0x49600f\n00495fe9 mov ecx, dword ptr [eax + 8]\n00495fec push ecx\n00495fed mov ecx, dword ptr [eax + 0x10]\n00495ff0 call 0x43e280\n00495ff5 mov eax, dword ptr [0x1a1b540]\n00495ffa mov edx, dword ptr [eax + 0x10]\n00495ffd mov eax, dword ptr [eax + 4]\n00496000 mov dword ptr [edx + 0x53ac], eax\n00496006 mov ecx, dword ptr [0x1a1b540]\n0049600c mov byte ptr [ecx], 1\n0049600f ret \n",
      "assembly_sha256": "1c452e4866815bf25262e5344e13b5005265f53c079e10ada5462406bb625bc3"
    },
    {
      "address": "0040d6a0",
      "hex": "83ec0c568b7424148bcee8114004003c01754e538bcee8054004008bce8ad8e8fc3f04008844240c660fb6c38d4c2408518d54241452b92853d20089442410e84cfbffff8b003b052c53d2005b744d8b4c2408518b4810e8640f01005e83c40cc384c075378bcee8b43f0400660fb6d08d442408508d4c241051b92853d20089542410e808fbffff8b003b052c53d200740a8b48106a01e8240f01005e83c40cc3",
      "sha256": "a54093ef429fd2d9b53eeaa52cf987648f7f12f276fd5deee2750d6ffef2e32b",
      "assembly": "0040d6a0 sub esp, 0xc\n0040d6a3 push esi\n0040d6a4 mov esi, dword ptr [esp + 0x14]\n0040d6a8 mov ecx, esi\n0040d6aa call 0x4516c0\n0040d6af cmp al, 1\n0040d6b1 jne 0x40d701\n0040d6b3 push ebx\n0040d6b4 mov ecx, esi\n0040d6b6 call 0x4516c0\n0040d6bb mov ecx, esi\n0040d6bd mov bl, al\n0040d6bf call 0x4516c0\n0040d6c4 mov byte ptr [esp + 0xc], al\n0040d6c8 movzx ax, bl\n0040d6cc lea ecx, [esp + 8]\n0040d6d0 push ecx\n0040d6d1 lea edx, [esp + 0x14]\n0040d6d5 push edx\n0040d6d6 mov ecx, 0xd25328\n0040d6db mov dword ptr [esp + 0x10], eax\n0040d6df call 0x40d230\n0040d6e4 mov eax, dword ptr [eax]\n0040d6e6 cmp eax, dword ptr [0xd2532c]\n0040d6ec pop ebx\n0040d6ed je 0x40d73c\n0040d6ef mov ecx, dword ptr [esp + 8]\n0040d6f3 push ecx\n0040d6f4 mov ecx, dword ptr [eax + 0x10]\n0040d6f7 call 0x41e660\n0040d6fc pop esi\n0040d6fd add esp, 0xc\n0040d700 ret \n0040d701 test al, al\n0040d703 jne 0x40d73c\n0040d705 mov ecx, esi\n0040d707 call 0x4516c0\n0040d70c movzx dx, al\n0040d710 lea eax, [esp + 8]\n0040d714 push eax\n0040d715 lea ecx, [esp + 0x10]\n0040d719 push ecx\n0040d71a mov ecx, 0xd25328\n0040d71f mov dword ptr [esp + 0x10], edx\n0040d723 call 0x40d230\n0040d728 mov eax, dword ptr [eax]\n0040d72a cmp eax, dword ptr [0xd2532c]\n0040d730 je 0x40d73c\n0040d732 mov ecx, dword ptr [eax + 0x10]\n0040d735 push 1\n0040d737 call 0x41e660\n0040d73c pop esi\n0040d73d add esp, 0xc\n0040d740 ret \n",
      "assembly_sha256": "9f223e6977b850d859c7eac680754a89b0324474bb695004c41477ce378ccab3"
    },
    {
      "address": "004148ee",
      "hex": "68b05d5300e8a88dffffe9f1040000",
      "sha256": "3f1cf222135a415eb88e9473e232ba68a3112d6fa64df8f30488a3562125b9c8",
      "assembly": "004148ee push 0x535db0\n004148f3 call 0x40d6a0\n004148f8 jmp 0x414dee\n",
      "assembly_sha256": "38ff32e2a0ac50dd71473e93589dbd6ae240ee82a17e9952d4f81bfb06f0bdf3"
    },
    {
      "address": "004149cf",
      "hex": "68b05d5300e867e6feffe910040000",
      "sha256": "1b6028536892f39df38ba2302b0c422e11fb608598690a31838c2e48d2b6162f",
      "assembly": "004149cf push 0x535db0\n004149d4 call 0x403040\n004149d9 jmp 0x414dee\n",
      "assembly_sha256": "b7de6aa85759e515c57d36ba83aaf9e8d69f3397c5c474f0f82d262e3e3e2264"
    },
    {
      "address": "00414bbe",
      "hex": "68b05d5300e858aaffffe921020000",
      "sha256": "c833aef1ec81733857e883c336575a6da039b7e95d30123970a71bbab17d6356",
      "assembly": "00414bbe push 0x535db0\n00414bc3 call 0x40f620\n00414bc8 jmp 0x414dee\n",
      "assembly_sha256": "24b234de39d0eb21efe32799e9bbb4a238b003abd76e39f9ef8dbd97476f072b"
    },
    {
      "address": "004030a4",
      "hex": "80f905750950e87181020083c40483c408c3",
      "sha256": "5aa231830d1eeb60d6a2f56ac6652755dfc4362f9d9eecf808ea31c97663c070",
      "assembly": "004030a4 cmp cl, 5\n004030a7 jne 0x4030b2\n004030a9 push eax\n004030aa call 0x42b220\n004030af add esp, 4\n004030b2 add esp, 8\n004030b5 ret \n",
      "assembly_sha256": "4e49c0adc5e0ab942edad7abf4efa9b5a0a10b7ec078b8a5260770368735f286"
    },
    {
      "address": "0042b220",
      "hex": "518d442408508d4c240451b92853d200e8fb1ffeff8b003b052c53d200742a568b7010508d54240852b92853d200e8ede2ffff56e897cdffff83c40485f674088b066a018bceff105e59c3",
      "sha256": "a9fdebdb52529be532433041d9ff76531a4f1ca7e0794750f70b6df61155c155",
      "assembly": "0042b220 push ecx\n0042b221 lea eax, [esp + 8]\n0042b225 push eax\n0042b226 lea ecx, [esp + 4]\n0042b22a push ecx\n0042b22b mov ecx, 0xd25328\n0042b230 call 0x40d230\n0042b235 mov eax, dword ptr [eax]\n0042b237 cmp eax, dword ptr [0xd2532c]\n0042b23d je 0x42b269\n0042b23f push esi\n0042b240 mov esi, dword ptr [eax + 0x10]\n0042b243 push eax\n0042b244 lea edx, [esp + 8]\n0042b248 push edx\n0042b249 mov ecx, 0xd25328\n0042b24e call 0x429540\n0042b253 push esi\n0042b254 call 0x427ff0\n0042b259 add esp, 4\n0042b25c test esi, esi\n0042b25e je 0x42b268\n0042b260 mov eax, dword ptr [esi]\n0042b262 push 1\n0042b264 mov ecx, esi\n0042b266 call dword ptr [eax]\n0042b268 pop esi\n0042b269 pop ecx\n0042b26a ret \n",
      "assembly_sha256": "934d81dd48c4e53cafa98a5c02525706b3a27362f6109f6df5c16d492b205513"
    },
    {
      "address": "0042b270",
      "hex": "51a13053d20085c07438a12c53d200568b303bf0742b578b7e10568d44240c50b92853d200e8a6e2ffff85ff8b3074088b176a018bcfff123b352c53d20075d75f5e59c3",
      "sha256": "2824d624a3ed72eec0a36aa0966df78c1d93633d507ec47f9a0bb3f18eb829ce",
      "assembly": "0042b270 push ecx\n0042b271 mov eax, dword ptr [0xd25330]\n0042b276 test eax, eax\n0042b278 je 0x42b2b2\n0042b27a mov eax, dword ptr [0xd2532c]\n0042b27f push esi\n0042b280 mov esi, dword ptr [eax]\n0042b282 cmp esi, eax\n0042b284 je 0x42b2b1\n0042b286 push edi\n0042b287 mov edi, dword ptr [esi + 0x10]\n0042b28a push esi\n0042b28b lea eax, [esp + 0xc]\n0042b28f push eax\n0042b290 mov ecx, 0xd25328\n0042b295 call 0x429540\n0042b29a test edi, edi\n0042b29c mov esi, dword ptr [eax]\n0042b29e je 0x42b2a8\n0042b2a0 mov edx, dword ptr [edi]\n0042b2a2 push 1\n0042b2a4 mov ecx, edi\n0042b2a6 call dword ptr [edx]\n0042b2a8 cmp esi, dword ptr [0xd2532c]\n0042b2ae jne 0x42b287\n0042b2b0 pop edi\n0042b2b1 pop esi\n0042b2b2 pop ecx\n0042b2b3 ret \n",
      "assembly_sha256": "71751fec94679951cf567f17548650e57d78d77b8465675cf4c8feac6046858f"
    },
    {
      "address": "00480734",
      "hex": "33d2668b152c1a890052e8bdc1faff",
      "sha256": "9a7ffc7421b64b21775b679d11a05e8d13d82e55850de71cacae2f995b0cdbe6",
      "assembly": "00480734 xor edx, edx\n00480736 mov dx, word ptr [0x891a2c]\n0048073d push edx\n0048073e call 0x42c900\n",
      "assembly_sha256": "9572c37fdf1cf4887c39c833cfc1e96f488bf45e2b5e9ec489cad2d6ce73b060"
    },
    {
      "address": "0042c93f",
      "hex": "e8cce5ffffe8d7e6ffffe8a2e7ffffe87de8ffffe818e9ffffe8b3e9ffff",
      "sha256": "04d2ef56ff1b3cbabce38ec6615a1e44ae918afb18009ee3813f1f4150a139da",
      "assembly": "0042c93f call 0x42af10\n0042c944 call 0x42b020\n0042c949 call 0x42b0f0\n0042c94e call 0x42b1d0\n0042c953 call 0x42b270\n0042c958 call 0x42b310\n",
      "assembly_sha256": "bc18193c716b236a2f4195147ff18b9ee587faff83ba0c31dcd485b39abe8189"
    },
    {
      "address": "0042ca65",
      "hex": "8b75080fb7fe578d84241c01000068a4c1510050e886a80c008b15d40f550083c40c566898c151008d8c24200100005152b9a8c68b00e8202f0200",
      "sha256": "967f2d521aaf638fb1e471e27bca4605c19ca9265b8b18a45b785069b84b89f6",
      "assembly": "0042ca65 mov esi, dword ptr [ebp + 8]\n0042ca68 movzx edi, si\n0042ca6b push edi\n0042ca6c lea eax, [esp + 0x11c]\n0042ca73 push 0x51c1a4\n0042ca78 push eax\n0042ca79 call 0x4f7304\n0042ca7e mov edx, dword ptr [0x550fd4]\n0042ca84 add esp, 0xc\n0042ca87 push esi\n0042ca88 push 0x51c198\n0042ca8d lea ecx, [esp + 0x120]\n0042ca94 push ecx\n0042ca95 push edx\n0042ca96 mov ecx, 0x8bc6a8\n0042ca9b call 0x44f9c0\n",
      "assembly_sha256": "6a17a6d8fe1b43358288859288904929b060279119c3fed33be6d644c28c22e0"
    },
    {
      "address": "0040c461",
      "hex": "68a8125500b9b0ff5e00e8c0120400b9b0ff5e00e8d6120400",
      "sha256": "37da091ec8407103eed99f013f62e27bf4f62fbf8db842fa832105f3d086e0e0",
      "assembly": "0040c461 push 0x5512a8\n0040c466 mov ecx, 0x5effb0\n0040c46b call 0x44d730\n0040c470 mov ecx, 0x5effb0\n0040c475 call 0x44d750\n",
      "assembly_sha256": "9d4d2c8b23f9e7c71249a1246e0d59023e0ccdb0be496f4334dbd4b558f08b4c"
    },
    {
      "address": "0044d750",
      "hex": "568bf18b461085c0741e8b4e0c85c974058b01ff50048b4e10894e0cc74610000000008b1156ff12",
      "sha256": "2795d1645623f21364bfaf6e30411ab8e4736d423798d0731992275d97d2aa3a",
      "assembly": "0044d750 push esi\n0044d751 mov esi, ecx\n0044d753 mov eax, dword ptr [esi + 0x10]\n0044d756 test eax, eax\n0044d758 je 0x44d778\n0044d75a mov ecx, dword ptr [esi + 0xc]\n0044d75d test ecx, ecx\n0044d75f je 0x44d766\n0044d761 mov eax, dword ptr [ecx]\n0044d763 call dword ptr [eax + 4]\n0044d766 mov ecx, dword ptr [esi + 0x10]\n0044d769 mov dword ptr [esi + 0xc], ecx\n0044d76c mov dword ptr [esi + 0x10], 0\n0044d773 mov edx, dword ptr [ecx]\n0044d775 push esi\n0044d776 call dword ptr [edx]\n",
      "assembly_sha256": "895e82e0d65531e54762ddec177be164b1f3e78c2187860fa68842a52b0c6489"
    },
    {
      "address": "00486898",
      "hex": "cb624800",
      "sha256": "e434f757a56c0c13527b6dee72f8da530bc07287ffdc2dfacbb71e8665f7f241",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "004868cc",
      "hex": "00",
      "sha256": "6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "0040fe70",
      "hex": "a0f64000",
      "sha256": "08cefd325b0e4f4976b9c1799a17489ebfe3ee0a8df88782bc021691a280804a",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "00491c74",
      "hex": "b0ab4800c6ab4800dcab4800f2ab480004ac48001fac48009bab48003bac480032d5480069ac480047ac480053ac48002fad48002cae48005aad4800c11b49007faa4800e6aa4800a7af4800ccaf4800f1af480016b048008faf4800a3b1480024b4480043b4480053b0480063b448003bb048004db34800fcb54800a8b6480024b84800dfb7480001b848005bb7480003bc480079bd48000abe4800cdbc480022bd48000dbf48006cbc48004cbf48006abf4800b9bf480008c048004ec04800f2c0480066c14800cfc148003ec24800aac248001ec348007fc648008bc6480097c64800b6c64800b7c54800cac54800ddc54800f0c5480003c6480018c648002dc6480041c6480056c648006bc6480098c548003cc34800acc34800bfc44800fbc24800d5c64800a6c74800e6c648000fc7480040c7480077c7480007c84800f4c74800e1c7480003ca480034c9480025c8480082cb480056ca480034ca480064cb480045ca4800e4cd4800bacb4800d7cb48009dd148002fce4800ded1480000d248003ed2480060d248009cd248003dd54800e9d54800b9d44800f4d34800a0d84800b2d74800abd84800f1dc480046dc4800ebd6480065d848005bec480041e94800b0ec480065eb4800fbea48004aef480015ed48004bed48001ef0480031f0480058f0480040f3480081ed48004bf34800dbf1480090f34800f6f54800c8f6480006f7480024f7480050fa480063fa480076fa480093fa4800b0fa4800c3fa4800e2fa480038fd480069fc48004bfd480065fd48008dfd4800b0fd480029a9480016a648009aa6480066a7480038a84800e0a84800d4a948003d044900fd0349001604490039024900590449006b024900ea024900690349004c0249006905490087054900920549009d054900a9054900b405490051054900540c4900b20b4900b1134900d01349007a1449005d1549002d164900ef1349009e134900241749000d074900890749009a094900b0114900e21149005d06490044064900dda54800bf05490096044900b8044900ed044900f704490032054900fffd4800f0fd480012fe480082fe4800f2fe480062ff4800d2ff480042004900bc014900b2004900c5004900a51249000f134900670c49009e0c4900c20e49000712490055124900a2114900d4114900571149000d11490087f8480037f7480026f84800a5f848007bf84800bad34800d7d3480088d3480098d34800a9d3480070194900e9194900711a490083194900e0174900a81849008c174900c117490011174900fd16490038174900611b49008b044900fe1a4900771b4900d81b4900f8a548002e1c4900221c490008fb4800fffb480026fc480026fb4800e0fb48003d1c4900",
      "sha256": "370b7c399b1ca6219ac832051cef50753a4b8dc41fee55eeb120ba5ca7573618",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "00492207",
      "hex": "5df75e",
      "sha256": "924a6c80b9355993b9afc9946603dd42ee4a335e67a96379c6e0c8671ce1fea6",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "00492212",
      "hex": "635d",
      "sha256": "5fba111296eed942ec71c5afc4d354268bd61eb3be8d1b2be466ca901808e975",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "0049223f",
      "hex": "6b6c",
      "sha256": "d3f3fa6892497db10a2417fce9b553464cc5d07718419de8b67e73e460c7daab",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "004925b3",
      "hex": "01",
      "sha256": "4bf5122f344554c53bde2ebb8cd2b7e3d1600ad631c385a5d7cce23c7785459a",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "0049256c",
      "hex": "cae4480078e54800",
      "sha256": "2c3aa15572d7d2415466e2cd81dfc69034013ef24c5cdaf4af94efe3e54f716f",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "004925d0",
      "hex": "8ee54800",
      "sha256": "dc6062e91cae766bda2a2b084765717c0df4971c41a2e7b5bf86dcf5e0451b56",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "004924fc",
      "hex": "b2d24800",
      "sha256": "9b7be89d0c21df1620573c1a31b97d88dad8a27a67f2e005ec14ff3809d5afb4",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "00482054",
      "hex": "7e1f4800",
      "sha256": "394e640691ab152cebcaff1a4c89cf2e24a39d854ec9e834beec97d47efe6096",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "00415076",
      "hex": "23",
      "sha256": "334359b90efed75da5f0ada1d5e6b256f4a6bd0aee7eb39c0f90182a021ffc8b",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "00414ec8",
      "hex": "ee484100",
      "sha256": "91d5966ec39b5d1072e9e060d15f1b726cc1824583c2d841243b62c63810f968",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "00415091",
      "hex": "32",
      "sha256": "d4735e3a265e16eee03f59718b9b5d03019c07d8b6c51f90da3a666eec13ab35",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "00414f04",
      "hex": "cf494100",
      "sha256": "e146110697f4ad03d8c6dc18347ab7a8875aeb52f91ee101c097d5341464d287",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "004150c0",
      "hex": "4e",
      "sha256": "8ce86a6ae65d3692e7305e2c58ac62eebd97d3d943e093f577da25c36988246b",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
    {
      "address": "00414f74",
      "hex": "be4b4100",
      "sha256": "1b8ac1fbe4baa3988cfe6dfcb078ba5a96294f72c9850ac6504b5a0b9020b70e",
      "assembly": "",
      "assembly_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    }
  ],
  "relative_edges": [
    {
      "address": "00492738",
      "target": "0046e1f0"
    },
    {
      "address": "00486139",
      "target": "0041e650"
    },
    {
      "address": "00486257",
      "target": "004141e0"
    },
    {
      "address": "00486263",
      "target": "004038e0"
    },
    {
      "address": "0040f733",
      "target": "0046b690"
    },
    {
      "address": "0048d306",
      "target": "00481f20"
    },
    {
      "address": "00482011",
      "target": "004141e0"
    },
    {
      "address": "00481beb",
      "target": "004038e0"
    },
    {
      "address": "0040d737",
      "target": "0041e660"
    },
    {
      "address": "004148f3",
      "target": "0040d6a0"
    },
    {
      "address": "004149d4",
      "target": "00403040"
    },
    {
      "address": "00414bc3",
      "target": "0040f620"
    },
    {
      "address": "004030aa",
      "target": "0042b220"
    },
    {
      "address": "0048073e",
      "target": "0042c900"
    },
    {
      "address": "0042c953",
      "target": "0042b270"
    },
    {
      "address": "0040c475",
      "target": "0044d750"
    }
  ]
}
```
