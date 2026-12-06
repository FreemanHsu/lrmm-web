# T102 · 1707 背包拆分、合并静态契约

2026-12-07；分派基线 `c8c645f`，检查时共享仓库 HEAD 已推进到 `5d49f6197e27df3b9a6d8b9444953b657e0f5860`。仅研究和离线检查，未实现入口、未发包、未登录、未访问18800、未调用console/SQL或修改旧项目。原始 Windows 交互、当前实服拆分/合并及落盘均**未验收**。

结论：原1707已有数量选择和自动容纳合并，均发送 `83 00 src dst count:u16LE`。最小下一步可实现**固定普通3704，选择数量拆至指定空槽，再合回兼容目标堆**；需新双槽数量后置条件，不能复用只认源清空的 `InventoryMove`。通用同ID合并不可直接放开：原服务器不比较option/synergy，满堆/不可堆叠还可能交换。

已读 README、CURRENT、CONTRACTS、FEATURES、[T005](../tasks/T005-inventory-move.md)、[原背包调查](inventory-operations.md)、`tools/research_inventory.py`、`gateway/inventory_ops.py`，并交叉核对 T098/原购买研究的serial边界。T005真实验收只覆盖整堆→空槽；本文不继承其拆分、合并实服证明。

## 原始证据和复验

地址均为映像虚拟地址，不是文件偏移；工具的PE/ELF段映射读取原始机器字节。

| 来源 | 路径 | SHA-256 |
|---|---|---|
| 原客户端 | `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe` | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| 客户端反汇编 | `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt` | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| ZoneServer | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| 服务端反汇编 | 同目录 `ZoneServer.asm` | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| 原资源 `data/script/item.sct` | 上述客户端目录下 | `57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323` |
| 原资源 `data/script/h002.sct` | 同上 | `58a354a3945fa85f65d4f43583c8ec775468c4a1dc8f03c15615550165b1e8da` |
| 原资源 `data/script/gamemessage.sct` | 同上 | `e27e2475cdca1528ced6627eada01fdd8e0ab2dffbba1e0f3d0a952a5114392f` |

SCT按既有 `crypt(raw,123,TABLE[500])` 解码GB18030。h002给出背包入口“快捷键‘U’/右下方[道具]”，并说明右键查看详情；没有把右键推断为拆分。item.sct表头第8字段为maxCnt，3704值999；这仅重新核对原客户端资源，不重新证明现服运行表。现服镜像匹配见既有 [fingerprint](../evidence/current-server-fingerprint.json)，本轮未重取。

```sh
python3 -B tools/research_inventory_split_merge.py
python3 -B tools/research_inventory_split_merge.py --excerpts
```

工具纯读取，校验四个整文件SHA、十处机器码锚、客户端两级分发表和服务端83分发表、三份SCT、两条未发送的合成正文；`--excerpts`输出限定函数。可用 `--client/--server/--client-asm/--server-asm/--script-root` 指定同SHA源。临时副本消失会失败，不能换版本后静默继续。检查通过证明所审源码未换，不是UI自动化或服务器执行测试。

## 原客户端入口、数量及取消

`0x0048a520`为UI总分发。背包拖放的源是 `0x19ec198`，目标由鼠标位置/滚动页计算；同槽和两槽待处理标记检查在 `0x0048b9a1–d2`。背包/其他窗口状态限制在 `0x0048b8e7–923`，本轮不猜它们的所有业务名称。

| 行为 | 原客户端证据 | 已证实边界 |
|---|---|---|
| 数量选择入口 | `0x0048b9d8`传键索引`0x2a`给`0x0044dd60`；源拖拽数量>1，且目标空或同item时设模式`0x1a` (`0x0048b9ed–ba2f`) | 这是键按住+拖放的入口。键数组来自256字节DirectInput式状态读取`0x0044dea4–df33`；`0x2a`对应通常的左Shift扫描码，**左/右Shift及键盘布局尚无Windows实测**。不是任意右键拆分菜单。 |
| 显示数量窗 | `0x0049100b–59`保存源/目标/数量，显示窗口`0x1dd`，设置输入焦点，载入`0x51b789`指向的空字符串 | 初始输入为空；不能默认“半堆”或“1”。原图形皮肤、标题/按钮标签未完成映射。 |
| 最大值填入 | UI事件`0x1f2`→`0x0048d8ab`；模式`0x1a`经`0x492538/0x492510`→`0x0048d9de`；普通背包分支`0x0048da13–49` | 将当前源数量转十进制填入输入框；未扣目标数量计算剩余空间。因此数量窗“最大值”不等于保证可合并量。 |
| 确认 | 事件`0x1f3`→`0x0048dcf1`；读取输入作有符号64位数，`<=0`不发包(`0x0048dd04–1d`)；模式`0x1a`经`0x4925b0/0x49256c`→`0x0048dea3` | 输入必须不大于**当前**源数量和物品表maxCnt (`0x0048dea3–deeb`)；再发送输入与打开时记录数量`0x5ef4b6`较小者 (`0x0048df50–70`)。不检查目标剩余容量。 |
| 数量错误 | `0x0048df8a–ab`查消息类型1、ID`0x1c` | gamemessage 28原文“已取消”；该路径未关闭数量窗、未发83。不可自行改称明确的服务器超量拒绝。解析器对混合文本/溢出等完整语法未审，网页应严格整数。 |
| 取消/关闭 | 事件`0x1f4`及`0x200`→`0x0048dc46`，清源/目标标记，隐藏数量窗及相关控件，再`0x0048e8d6–ea`清焦点 | 此分支无83，取消的是发送前选择。发送后确认路径会关窗，关窗不是线上撤销。Esc/Enter与这些事件的键盘绑定未完整定位。 |

UI事件映射为`index=byte[0x492054+event-8]`、`target=dword[0x491c74+4*index]`。不要混淆控件ID `0x1df` 与其释放/动作事件 `0x1f3`。

不用数量窗时，同item且maxCnt>0，客户端在 `0x0048ba50–86` 算 `capacity=maxCnt-targetCount`，随后`0x0048ba94`发送capacity或`0x0048baed`发送源全部数量，即正常有效状态下 `min(sourceCount,capacity)`。目标已等于上限时会发送count0，服务器静默返回；目标已超过上限时16位减法可能回绕，不能把异常状态当正常自动合并契约。不同item/maxCnt0进入整堆拖放分支`0x0048bb69–bbfe`。

## 线上布局与服务器分支

解密正文固定6字节：`83 00 source:u8 target:u8 count:u16LE`；槽位0..79。线上不含item、serial、请求ID、epoch、期望前置记录；这些只能是本地安全契约。`Handle_Client_Packet`表`0x0812cdd8`将83派至`0x0808889d`，调用`ZC_Request_Move_Pocket_Object@0x080dc560`：连续3次ExtractByte，type0再ExtractWord并调用`XHERO::MoveMyPocketItem@0x080a6940`；type1是宠物，不可混用。

以下按普通非时效记录描述数量；时效type2会先调用CheckDurationToType和移除时效索引，末尾再添加，不能承诺所有字段逐字节不变。

| 条件 | 定位 | 结果与消息 |
|---|---|---|
| 任一槽>79 | `0x080a695e–67` | 静默返回。 |
| 源不存在 | `0x080a6980→6b4d` | 0x68全量。源不存在检查先于count0。 |
| count0；内部标记+0x1aed7非0 | `0x080a698d–99` | 静默返回。标志业务含义未定。 |
| +0xb8状态非0；count>源量 | `0x080a699b–69af→6b6b` | 0x68全量，不是特定错误码。 |
| 源或目标item索引>19999 | `0x080a69c8–df` | 静默返回，包括读取空目标残留索引。 |
| 目标空，合法count | `0x080a6a3e–ab6` | 复制完整记录，目标=count，源-=count；源为0清occupied。**本分支没有maxCnt数量上限检查**，不能把客户端限制误记为服务器限制。 |
| 目标不同item | `0x080a6b97→6baf` | 完整交换，count即使小于源量也不限定交换量。 |
| 同item，maxCnt0或目标量>=maxCnt | `0x080a6d57–72→6baf` | 正count请求交换完整记录。与正常客户端满目标发送0的行为要分开。 |
| 同item、目标未满，但count>maxCnt或targetCount>maxCnt-count | `0x080a6d78–90→6aca` | 数量不改变，仍双槽刷新；服务器不自动截断或自动另找空槽。 |
| 同item且数量在容量内 | `0x080a6d96–dc2` | 目标+=count，源-=count，源0清occupied。只写数量/occupied，不用源属性覆盖目标。 |

共同出口`0x080a6b15–48`先`SendRefreshPocketItem(source,false)`，再`SendRefreshPocketItem(target,false)`；无独立成功ACK。`0x85 slot 00`清槽，`0x85 slot 01 record12`完整替换槽。源剩余>0则两个mode1，源耗尽则源mode0→目标mode1。无变化也能收到两个mode1；两包存在不足以确认。拒绝的0x68不是成功ACK，静默分支没有“失败包序列”。本文只证明函数内顺序，不排除其他异步消息夹入。

同槽没有服务端专用拒绝；同址记录别名使一般数量推理不成立。原客户端明确拦截，网页必须同样拒绝，不做线上实验。满背包并不阻止两已有堆合并/交换，该函数没有全局空槽计数检查；拆分必须用户选定空槽，满背包时不存在这个前置条件，不自动丢弃或挤掉一格。

## 属性、serial与持久化

合并仅比较item索引，没有option、option_level、synergy、synergy_level、serial相等检查。目标保留原属性，源残余保留源属性；全部并入会使源记录不再occupied。因此“同ID”不等于网页可安全无提示合并，尤其属性不同的原服可构造记录。type2时效还有索引及时间更新，继续保留待审。

`GAME_ITEM_DATA`位于hero+`0x18abc+slot*40`：occupied+0，item+4，serial低/高32位在+0xc/+0x10，count+0x14。拆空槽`0x080a6a60–a99`复制全部40字节，其中serial位于`0x080a6a78–87`复制范围；没有MakeNew/getSerial调用。**拆分继承serial，不生成新serial**。合并只改count/occupied，目标serial保留，源耗尽后原serial不再对应有效源槽。

`GAME_ITEM_DATA::MakeNew@0x08064dd0`在maxCnt非0时`0x08064e0f–20`将serial两个dword清零；maxCnt0才在`0x08064e60–89`调用CSerial::getSerial。这解释了普通可堆叠记录可能serial0；不可把全库存serial唯一且正数设为前提。`U_DB_ITEM::SetDBSaveData@0x08056590`在`0x080565a5–b4`复制64位serial，在`0x080565b7–bb`保存count，类型/槽位也单独记录。数据库SQL格式与列证据见[T098](../tasks/T098-shop-purchase-save.md)，本轮不读账户MYD或查询数据库。

`0x68/85 record12`不携带serial。因此状态双证只验证客户端可见结果；落盘需单独以owner+socket_type+socket_num+完整物品字段核对，serial作为字段而非唯一键。预期拆分新增一有效槽、两份serial沿源复制、同item总数守恒；合回后恢复槽数和原字段。当前数据库约束/保存过程是否对特殊非零stack serial有额外处理、异常时效拆分是否持久一致，均无本轮证明。不可挪用T098购买806“新增正serial”的断言。

## 建议下一项有界实施（不是原版已验收）

1. 限普通3704且无option/synergy、稳定非时效记录；从当前服务端已审核表确认maxCnt999。只实现指定空槽拆分 `1<=q<sourceCount`，以及两兼容3704堆合并。整堆空槽继续已有T005；不同item、满目标、同槽、不同属性、时效、交换明确禁用。原版键拖放尚无视觉验收，网页可先显式“拆分/合并”数量框并记录交互差异。
2. 携带epoch、request_id、source_slot、target_slot、count及两槽expected完整前置记录；在现有request_lock内重验ready/client/world/epoch/flow及源目标。所有资产动作共用锁/ID空间，数量严格整数且拒绝bool。合并q不大于源数和剩余容量；自动容纳按钮在发送前显示实际q和剩余量，不把超量交给服务器截断。
3. 拆分后置条件：源count=S-q、目标count=q；合并：源count=S-q（0则缺席）、目标count=T+q，各自允许的原属性不变。资产只按85/68更新；同epoch/同连接发送后的**两相关槽均观察到**且精确后置条件成立才confirmed。未变为rejected/未完成，其他状态conflict；时间字段按已审核非时效范围处理，不能泛化容忍任意属性变化。
4. 发送异常、仅一槽、超时、迟到HTTP、epoch换代沿既有恢复规则：不重发、不本地回滚、不以新epoch重登快照倒填旧操作成功。关闭发送前数量窗无83；发送后关窗保留pending锁。0x68只证明所含权威状态，不能识别原拒绝原因。
5. 离线必须覆盖q1/q=S-1、自动剩余容量、有余量/耗尽、两包正反序、重复包、两包未变、属性变动、错量/错槽、count0/负数/溢出/字符串/bool、当前目标变满、同槽/不同item、fullbag可合并、取消、单包断线与旧epoch。测试不要把合成服务器模型当原服证明。
6. root另行调度一次有界真实拆1→正常重登→合回→正常重登，并在前后固定只读落盘核对；首轮不制造满包/过量/不同属性拒绝。真实经济权限/当前购买审批未授权本任务实测。原3704是保护资产，实施与实测授权不能由本静态报告替代。

尚缺：原Windows Shift/最大/确认/取消视觉及快捷键对照，完整UI资源映射，当前3704部署表复核，真实拆/合双85顺序与拒绝、partial恢复、serial/落盘验证，特殊属性/时效/交换支持。E04可由“未调查”调整为“已静态调查、未实现/未实服验收”，由root更新公共FEATURES；本任务不改公共文档。
