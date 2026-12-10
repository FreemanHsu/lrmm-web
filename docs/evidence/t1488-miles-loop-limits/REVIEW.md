# T1488 同版 Miles 循环语义有限核验

结论：**999 是总播放数还是额外重复数仍未闭合；0/1 和耗尽回调/关闭语义亦未知。** 不可把本次结果改写成无限循环或已证有限次数映射。T1483 原构建候选保持不变。本任务只写 var/t1488，没有执行 DLL、客户端、VM、游戏、播放、浏览器、网络或 SQL，没有读凭据，没有整库反汇编/解包。

## 确定的同源信息

原文件 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/mss32.dll`，973824 B，SHA `10d40012051e42e6d67a1319662bff0cb48d42e087675c648baea28135b3ba62`，与 T1480 固定 DLL 完全一致。资源中可见 FileVersion/ProductVersion 为 `6.1a`，ProductName/FileDescription 为 `Miles Sound System`，CompanyName 为 `RAD Game Tools, Inc.`。这些是该文件可见字符串，不独立认证原厂发行版，也不授权借其它 6.1a 文件替代。

从该 DLL 的实际 PE export 表读取：

| 导出 | VA | ordinal |
|---|---|---|
| `_AIL_set_stream_loop_count@8` | 0x2110b340 | 266 |
| `_AIL_stream_loop_count@4` | 0x2110b1f0 | 295 |
| `_AIL_stream_status@4` | 0x2110b3d0 | 301 |
| `_AIL_register_stream_callback@8` | 0x2110b6b0 | 172 |
| `_AIL_service_stream@8` | 0x2110abd0 | 208 |
| `_AIL_close_stream@4` | 0x2110ab00 | 57 |

因此 T1480 EXE 的 IAT 导入名确实有同配套 DLL 导出；这不是找到同名文档后猜地址。完整所选导出、可见版本见 exports.json。

## 为什么这里必须停止

PE 首段包含上述函数地址，具有 EXECUTE 位，但其类型是 initialized DATA（0xe0000040，无 CODE 位），raw_size123904，小于 virtual_size348160。另有 `umwxozrf` 和 `mnpvuusy` 段；实际入口为 0x21337000，位于后者。`objdump -d` 不将 DATA 段作为代码，因此首轮 loop-export.asm 无函数输出；原记录保留。

强制 `-D` 的有限 0x2110b1f0–0x2110b480 盘上窗口显示大量不连贯跳转、特权/端口指令和 unknown，无法从该表示建立可信 stdcall setter/getter/结束处理控制流。**这些是盘上字节的机械解码，不作为实际播放逻辑。** 不能因为出现 dec/jump 就宣称重复次数。

额外只读入口前 0x70 B：0x21337000–0x21337045 计算另一地址并调用内部变换；0x21337046–0x2133706f 用 0x21337060 `xor [esi],eax`、0x21337062 `add [esi],ebx` 逐 dword 改写内存。结合 PE 结构与导出区域表现，这是明确存在启动变换的证据，支持打包/保护的解释；本批没有确认保护器品牌、完整解码层数或最终消费者。

要继续可靠判定，需同一 SHA 源的可追溯静态还原与恢复后函数/消费者证据，或另行明确授权的受控动态证据。本轮不进行该扩大工作，不运行入口变换、不模拟加载、不用网上/其它版本 SDK 语义替代。

现有资料仅按限定 research 与 docs/evidence 文件名中精确 mss32/miles/bgm 索引、tools/docs/tasks 的 `AIL_set_stream_loop_count`/`stream_loop_count`/`Miles Sound System` 引用检索，未找到可直接复用的同 SHA 已还原消费者；空列表见 existing-index.txt、existing-references.txt。这只是所检范围未找到，不声明整机器不存在。

## 已证外层关闭与仍未知的结束

T1480 已固定同 EXE 的 0x004542cc 压入 999，0x004542d5 调用 setter；这是唯一仍可忠实声明的原循环参数。原游戏 0x00453d50–0x00453d7c 对旧 handle 顺序 pause(handle,1)、close(handle)、清 handle，再由换轨流程 open 新流；这是游戏显式换轨关闭，不是 DLL 自然耗尽语义。

本次仅定位 register_stream_callback 导出，不证明游戏注册了结束回调，不证明耗尽会调用一次/多次回调、自动 close、保持 handle、重新开始或重置计数。0/1、999 总数/额外数、回调线程与顺序、显式 close 是否触发回调均未闭合。网页如先实现有界循环，必须标为明确的网页适配政策；不能用 loop=true 或自行选 999/1000 次声称逐行为复现原 DLL。

## 可复现材料

`python3 -B var/t1488/inspect.py` 只读该 DLL 和现有纯 PE virtual_read，导出固定信息与五个有限原字节窗口（共864 B）；check01.log 记录原 SHA 前后核同。pe-structure.json 保存实际段表。loop-export-D.asm 与 entry-prefix.asm 为分别 0x290 B / 0x80 B 范围的机械反汇编，后者尾 0x10 B 不作函数边界依据。没有完整 DLL 副本或整库 dump。来源/产物 SHA 见 sha256.json。

本任务完成，循环语义保留未知，未阻塞 root 独立选择明示适配政策。
