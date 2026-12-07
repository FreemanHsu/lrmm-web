# T442 回避术固定配置读取工具

基线 `2b6b2f0`；仅交付工具、合成离线测试和本记录。未登录、未执行 SQL、未读凭据、未连接网络或网关、未操作进程。本任务不能证明当前数据库值、运行内存配置、真实施放或恢复成功。

`tools/check_evasion_configuration.py` 沿 T420/T412 的显式 root 租约、gateway PID、disk/loaded source commit、source digest、offline epoch/close/retry 门禁。真正执行前、console 前、执行后都核对来源和相同离线状态。只允许一个固定 SELECT、一个自有 console 登录；确认正常退出后才接受成功响应。无重试、任意 SQL 参数或游戏动作；异常只留结构化诊断，不泄露原始输出。凭据由原 helper 在内存读取，仅通过 SSH stdin 送入原 T310 numeric transport；不放在 argv、报告或日志。

查询限定 `S_Data.s_SkillData WHERE skill_index=1 AND level=1 LIMIT 2` 与 `S_Data.s_SkillProperty WHERE skillIndex=1 LIMIT 2`。两个派生表交叉连接，另各读一次同条件 LIMIT2 有界计数；最多4结果行，只接受唯一完整33列且两个计数都为1。NULL 投影为 -1 并拒绝，缺行/重复/截断/多列/错误身份/超字段宽度均拒绝。计数仅识别0/1/至少2，不全表统计或扫描其它技能。原 MyISAM 两表读取并非事务快照；离线门禁不能证明外部管理员没有并发更改，因此报告不宣称原子配置快照。

固定字段与原 schema：

|表|字段|原类型|
|---|---|---|
|s_SkillData|skill_index, level, consumedMp, maxTargetDistance, targetRange|tinyint unsigned|
|s_SkillData|requireSP|smallint unsigned|
|s_SkillData|continuityTime, coolTime|int unsigned|
|s_SkillProperty|skillIndex, targetRangeClass, positiveEffect, effectIndex, effectingStat|tinyint unsigned|
|s_SkillProperty|targetClass, pkTargetClass|varchar(8)，charset id 8|

两个字符串通过 `LENGTH` + 8 个 `ASCII(SUBSTRING(CAST(... AS BINARY),position,1))` 数值投影。严格恢复1–8字节可打印 ASCII，要求超长部分投影全0；NULL、非ASCII、控制符、空字符串和不一致填充均拒绝。保留其原字符，包括不认识的可打印关系标识，不将其归一为历史 `t1110000`，也不据此宣称某种关系可用。所有数值按原宽度完整保存，不把历史7 MP、3000 ms、5000 ms硬编码为当前事实。报告含源码摘要、查询摘要、读取开始/结束 UTC 和数据库观测限制。

## root 集成后的执行边界

本子任务只运行 import/help/digest/合成测试。root 集成后先确定独占租约与已正常关闭的当前 offline/close/retry，再计算该集成版本的 `--print-source-digest`。执行须同时提供 `--execute-fixed-query --exclusive-root-lease --gateway-pid --expected-offline-epoch --expected-close-epoch --expected-retry --source-commit --loaded-source-commit --source-digest --setup-doc --output`；所有值须来自当时真实状态，不沿用本文示例或旧报告。输出必须是新路径，原 helper 的 no-symlink 与独占创建拒绝覆盖。PID、commit、租约属于 root 证明字段，并非工具另行扫描进程所得。

成功仅标 `configuration_observed`；`runtime_loaded_verified/live_service_verified/skill_execution_verified/packet_success_verified/persistence_verified` 均保持 false。报告为对应时间窗口的数据库配置观察，不能代替运行内存一致性、真实 `BD+99+45` 开始/结束和断线恢复验收。

## 离线复验

`python3 -B -m unittest discover -s tests/unit -p 'test_evasion_configuration.py'`

`python3 -B tools/check_evasion_configuration.py --help`

`python3 -B tools/check_evasion_configuration.py --print-source-digest`

测试只构造合成33列，mock console、凭据加载与 offline state。覆盖每列 NULL/bool/float/负值/字符串/overflow、完整 u32 保留、重复/缺失/截断、字符串编码异形、单次 stdin transport、未知/未退出响应、失败不重试、显式 opt-in、import/help/digest 离线、来源漂移门禁。

## 原 schema 证据

仅只读旧 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw` 内两份 `.frm`，沿 T045 RawExt 定位 `/var/lib/mysql/S_Data`。未读取 MYD 或实际数据库。以下归档含完整 FRM SHA 与末尾字段 descriptors/name list 窗口及窗口 SHA。17字节 descriptor 的类型字节（相对+13）为1/2/3/15，对应 tinyint/smallint/int/varchar；数值 pack flag（相对+8）分别为0x0a/0x12/0x1a，字符串长度8、charset8；本工具使用表中非负完整宽度，不对负值或超宽值作截断转换。可离线检查机器字节，不依赖子工作树 var 或临时反汇编材料。

<!-- T442-FRM-ARCHIVE -->
```json
{
  "s_SkillData.frm": {
    "sha256": "9f4bf2563f0bf8269510253dc9993031daaade0ff3ae376fbe3ebc32900c0835",
    "offset": 8645,
    "hex": "040c0303000200000a000000000108000005060303000300000a0000000001080000060b0303000400000a000000000108000007120303000500000a0000000001080000080c0303000600000a0000000001080000090a0505000700001200000000020800000a0f0a0a000900001a00000000030800000b090a0a000d00001a0000000003080000ff736b696c6c5f696e646578ff6c6576656cff636f6e73756d65644d70ff6d617854617267657444697374616e6365ff74617267657452616e6765ff726571756972655350ff636f6e74696e7569747954696d65ff636f6f6c54696d65ff00",
    "window_sha256": "1242874201fd1f2f270334ef7e670760cf65a7fac5f74c92eeb3362dd022b2c8"
  },
  "s_SkillProperty.frm": {
    "sha256": "3cf2b4ec7c827d37cd1ec66daec5b8824086071c7418fdd8fc0e5136dcecdb60",
    "offset": 8729,
    "hex": "040b0303000100000a0000000001080000050514140002000000000000000f080000060c08080017000000000000000f080000070e08080020000000000000000f08000008110303002900000a0000000001080000090f0101002a00000a00000000010800000a0c0303002b00000a00000000010800000b0e0303002c00000a00000000010800000c090303002d00000a00000000010800000d0c0303002e00000a00000000010800000e110303002f00000a00000000010800000f0d0a0a003000001a0000000003080000100b050500340000120000000002080000ff736b696c6c496e646578ff6e616d65ff746172676574436c617373ff706b546172676574436c617373ff74617267657452616e6765436c617373ff706f736974697665456666656374ff656666656374496e646578ff656666656374696e6753746174ff6d61784c6576656cff7570677261646554797065ff72717569726555706461746554797065ff6c6561726e696e67476f6c64ff6c6561726e696e675350ff00",
    "window_sha256": "18caf0656c9eea9f0c47982c6f5236b3d1dee801da82737f3a28340f14e16f04"
  }
}
```

离线结果：11项 unittest 通过，CLI help/digest 通过，归档窗口SHA逐项核对通过。未进行实库或SQL语法执行验证；由root集成后执行固定查询。
