# T153 · Manager 09 公会徽章目录通知

2026-12-07；有限静态调查，基线 HEAD `d253c91`。**09 来自公会徽章目录，随角色列表02发送；它不是03模板，也不能作为未知包直接丢弃。** root 报告的实服09/len5与此版本空目录路径一致，但本任务未读实服报文内容，不能推断实际 marker 值。

## 来源与边界

唯一读取的镜像文件成员是 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw` 中 `/root/mm2/server/gms/GameManagerServer`，经既有 `tools/research_character_creation.py` 的 `Ext3Snapshot` 按固定路径只读提取（必要的目录/inode元数据除外）。SHA-256 为 `74c0984ce25221bf8840d5dfc6aaebfdb68e635e3fec714ad9ad5fecfd3babc8`，大小1,944,240 bytes。使用 `/usr/bin/objdump -t/-d --demangle` 静态检查，未执行该程序。

本任务未读取其它镜像文件、配置内容、凭据、账号、客户端EXE/ASM、网络或SQL。客户端 `4146fd→407a30` 与空目录触发创建门禁的含义沿用 root/T151 证据，不在本任务重新验证；尤其不声称原客户端存在600条上限。

可复验工具：[research_manager_notices.py](../../tools/research_manager_notices.py)。默认只验20个内嵌指令窗；`--full-source` 仍只读上述固定成员，验整文件SHA与全部20窗。归档摘要 `0603f189edf128ec9b1dea3e6c1aac8309220c9acf4a7a2a5b607d3f9c2ba326`。

## 生成函数和正文

ELF符号 `_ZN13CGuildManager14GuildMark_ListEt`，即 `CGuildManager::GuildMark_List(unsigned short)`，入口 `0x805ab80`、size `0x2e2`。它枚举公会树，输出存在徽章值的条目，分块入 GC SendQ。

|偏移|字段|本版本证据及范围|
|---|---|---|
|0|opcode:u8|固定09；`805abb3–805abbe`|
|1|marker/gms_num:u8|`805abc3–805abd7` 读取 `MyInfo+1 = 0x83d04a1`；0..255|
|2|more:u8|0或1；1表示仍有后续分块；`805ac6e–805ac9c`、`805ad8b–805adb0`|
|3..4|count:u16LE|本生成器单块0..600；`805ac6e` 比较0x258，`805acb7` AddWord|
|5+3i..6+3i|guild_id:u16LE|公会对象+0x20；`805acde–805acef`|
|7+3i|mark_value:u8|公会对象+0x170；只枚举非零值；`805acd2–805ad0b`；字节宽度1..255，不追加推测业务枚举|

最后一行精确指令窗为 `805acd2–805ad0b`：`805acd5` 比较对象+0x170与0；非零时 `805acde` 读+0x20，`805acef` AddWord，`805acf7` 读+0x170，`805ad0b` AddByte。不得将它解释为角色type、模板类型或名字。

**正文精确长度为 `5 + 3*count`，最小5，最大1805。** `XPACKET::AddByte@808ba80` 增加1字节，`AddWord@808c270` 在i386直接写16位并增加2字节，因此是小端，没有结构体padding或未知尾。

分块逻辑先以u16统计所有非零徽章条目（`805ac00–805ac2d`），每块最多600。`remaining>600` 时减600、写more1和count600；末块写more0/count≤600。没有公会或没有非零徽章时，`805adb5–805ae2e` 复制公共前缀 `[09, gms_num]`，追加 `AddByte(0)`、`AddWord(0)`，立即入队，故正文是5B。生成器没有可见名字、凭据或未赋值结构尾字段。

`marker` 的语义有独立来源：`LoadMyInfo@80862e0` 中 `80863f8–8086403` 比较ELF固定7B字符串 `0x80c2645 = "GMS_NUM"`；`8086429` 调用十进制strtol；`808642e` 仅把AL存入 `0x83d04a1`。所以可命名为 `gms_num` 或继续使用 `marker`，不能限制为猜测的少数服务器编号，也不代表当前配置真实值。本次只读了该ELF字符串常量，没有打开配置文件。

## 与02/03的顺序

|指令窗|事实|
|---|---|
|`8083e46–8083e56`|GC opcode02调 `HC_MyGame_Data@8082e90`；03调独立 `HC_Make_Hero_Data@8082c50`|
|`8082eb5–8082eef`|02路径形成内部请求并调 `AddTo_DB_QueryQ@8077e00`|
|`807be06–807be24`|`DB_Handle_MyGameData@807b960` 建立02响应正文及角色count|
|`807be69–807bea4`|`807be76`先调 `AddTo_GC_SendQ@8083ab0` 入队02；随后获取 `Zone_Server_Info_mutex`，`807be98`调 `GuildMark_List@805ab80` 入队09；之后解锁|
|`805ad31–805ad60`|09分块逐次入队，剩余不为0则继续下一块|
|`8082c76–8082c94`、`8082d17–8082d21`|03路径单独建立模板正文并入同一GC SendQ；不生成09|
|`8083ae0–8083af7`|AddTo_GC_SendQ只在每次push周围持SendQ mutex，不把02和整个09序列锁为一个不可分割批次|

因此，收到02并发送一次03后，下一包仍可能是02路径附带的09；T150的严格03等待在此退出是合理的未兼容已知通知，而非证明模板失败。

**不能宣称09必定全部早于03。** `main@8088617`建立 `DB_Proc@8086e20` 线程，后者运行QueryProc；主循环 `8088a72`运行GC_Manager，`8088a80`运行GC_Sender。02已经入队后，DB线程还需获取另一个mutex才生成09；GC线程可以接收新03并独立入队其响应。上述窗足以说明两路没有跨整个事务的原子顺序保证；未做故障或调度实验。

## 建议的严格只读兼容策略

root负责实现。本任务仅建议：在等待03的既有30秒总边界内，收到09时调用严格独立解析器，要求bytes/bytearray、opcode09、至少5B、more∈{0,1}、count≤600及精确 `5+3*count` 长度，完整消费各u16/u8记录，不能接受截断或多余尾。600来自本版本Manager生成上限，不来自新验证的客户端约束。其它未知opcode仍拒绝，不发08/额外请求，不重发02/03。

诊断仅保留 `{marker, more, count}` 顺序摘要即可；保留marker的原始u8，不映射名称，不记录opaque/raw报文。接收一块more0只说明该09序列的末块；若03先到即结束，摘要只是“实际收到的09”，不可据此宣称目录同步完整、原客户端创建门禁已就绪或允许创建。03本身仍用既有严格模板parser，按收到记录顺序保留wire type及白名单字段。超过总时限或任何未知/畸形包失败后关闭自有连接，不重试。

## 验证

`python -B tools/research_manager_notices.py`：archive-only PASS，20窗；`python -B tools/research_manager_notices.py --full-source`：固定Manager SHA及20/20源窗PASS。提取及反汇编仅在 `var/t153-manager-notices/`，无运行实服、协议发送、SQL、配置读取、客户端新增读取或创建验证。
