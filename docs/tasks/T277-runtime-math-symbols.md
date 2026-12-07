# T277 — 固定数学库符号与 x87 实现的有限静态研究

2026-12-07；root 分派基线 `03830670c56dfeaf065fecf51d1288abeb864c6d`。只新增本任务工具、单测、有限 fixture 和本文。未提交、修改 CURRENT/CONTRACTS、生产代码、缓存或原证据；未执行原库/服务程序、HTTP、网络、console、SQL、进程读写或资产操作。已读 CURRENT、CONTRACTS 复活部分、T258/T264/T271/T274 和两份指定历史报告。

**固定文件中的 `powf` 正常返回已经落为 binary32；这项 T258 缺口可闭合。正确舍入、实际 PLT 绑定、执行线程 CW 和实服收费仍未闭合。** `__fixunsdfdi` 的正常有限非负输入截断可在 PC=53/64 前提下证明；PC=24 不能无条件当作 `int(double)`。

## 来源与可复验范围

T264-04 历史报告 SHA256 为 `8365f9edb9b49dcf213cb8c5eba38e21a072162312bdadf1be36dae5c7e98334`；T274-01 为 `ef043c8376df27e828e53e5bcbeb70706501aa4aae89a289414d9407304a0e1e`。已在本地重新认证报告、两份完整库及窗口；这不产生新的实服观察。root 实际单 console 取库且正常退出、offline10/close9，是历史报告及 root 交接的事实。

|固定本地输入（仅 var）|字节数|完整 SHA256|
|---|---:|---|
|`var/t274-runtime-math-bytes-01/artifacts/libm-2.5.so`|206372|`e56441932057c122b093d6a110a41960bcad19a4c77801c775b8c34f2d576db3`|
|`var/t274-runtime-math-bytes-01/artifacts/libgcc_s-4.1.2-20070626.so.1`|45064|`49c890d780e19824f4f59a8bc13827bd9692a01aeb2a6abfab1b86c841e635b4`|

归档 `tests/fixtures/t277-runtime-math-symbols/source-windows.json` 固定 SHA256 `100853963dc375f2df1bdbf26c8979400a8c1d46ea989dd146e3207134f12f64`；共26个互不重叠窗口、17708原字节（libm 11996B、libgcc 5712B）。仅包含 ELF/段/节头及名称、动态符号/字符串/版本定义、dynamic、libm 必要重定位、两条局部符号记录/名称、目标函数与分类器、PIC thunk 和常量。没有全库归档、全静态符号表或 debug 数据。

工具默认仅读取这一个仓库 fixture，无外部原库读取或执行。`--sources` 才读取上表两个固定完整库及两份历史报告以认证 SHA，并逐窗口对照。没有任意路径、下载、native ctypes、宿主 pow/powf、模拟运行库或实服模式。完整反汇编仅在 `var/t277-math-symbols`，fixture 中的 `implementation-asm.txt` 是有限辅助摘录，不作为认证真值。认证依据为原字节与固定整档 SHA，而非反汇编标签。

解析器经 ELF32/i386/ET_DYN 头、PT_LOAD 文件偏移、节链接、DT_SYMTAB/STRTAB/VERSYM/VERDEF、符号 `st_shndx`/type/binding、GNU version definition 和 SONAME 闭合；相对 call 按实际 displacement 计算。窗口空洞拒绝读取，不用零填充冒充原字节。对照 T258 已认证导入要求的单测只读既有仓库有限 fixture，不读取客户端/服务端原程序。

## 文件符号定义与调用关系

下表地址都是 **库文件内 ELF VA**，不是目标进程 ASLR 地址或已观察 GOT 值。

|对象|原字节定义|
|---|---|
|`powf`|dynsym260，WEAK/FUNC/DEFAULT，已定义在 `.text`；VA/file offset `0x12130`，size `0x1cb`；versym2 → `GLIBC_2.0`，SONAME `libm.so.6`|
|`__powf`|局部 symtab1041，LOCAL/FUNC，同 VA `0x12130`、同 size `0x1cb`，是此文件包装器的局部同址别名；不是另一个动态导出|
|`__ieee754_powf`|局部 symtab853，LOCAL/FUNC，VA `0xfa40`，size `0x265`；包装器 `0x12157` 的直接相对 call 确实到此地址，不经 PLT|
|`__fixunsdfdi`|dynsym38，GLOBAL/FUNC/DEFAULT，`.text` VA/file offset `0x40f0`，size `0x66`；versym3 → `GCC_3.0`，SONAME `libgcc_s.so.1`|

这两个导出版本分别匹配 T258 的原服务端 `powf@GLIBC_2.0` 和 `__fixunsdfdi@GCC_3.0` 的 undefined import / JUMP_SLOT。**匹配是文件级兼容定义，不证明进程 GOT/PLT 已解析到它们，也不能排除 interposition 或内存页修改。** T264/T274 的映射身份不能补造运行时符号解析证据。

## powf 包装器、精度和特殊路径

`0x12157` 调内核后，`0x12162: FSTP dword [ebp-0x14]` 强制把 ST(0) 舍入存为 binary32，位型存入 ESI；共同出口 `0x12179..0x1218b` 将该位型写回后 `0x12185: FLD dword` 返回。特殊错误处理 `0x121d4` 调 `__kernel_standard`，`0x121d9` 同样 FSTP dword，再到共同出口。因此在该文件包装器**正常返回**前提下，返回 ST(0) 虽是 x87 寄存器，数值已受 binary32 表示限制，不能保留内核额外有效位。异常陷阱可能不正常返回；不声称异常状态已实测。

包装器不设置 CW。binary32 存储依赖当时 RC；内核结果是否正确舍入到数学实数 `x^y`，不能从 FSTP 或函数名推导。T258 的“正确舍入 binary32”仍是模型假设，不能改成已证事实。

包装器经 GOT `0x25fd8` 读取 `_LIB_VERSION`；归档的 `R_386_GLOB_DAT` 绑定该符号，不拿磁盘初值推断当前模式。模式值 −1 直接使用内核结果；否则按 `isnanf`、`finitef` 和零/符号检查分流。分类器是整数位操作（窗口 `0x147d0..0x14801`）。有限非零输入且内核返回有限非零结果时，正常分支返回已存的 binary32。特殊情况会送 `__kernel_standard`，可从包装器证明的 selector 包括：NaN底数且指数0 →142；0^0 →120；正/负零的负指数 →143/123；有限输入返回0 →122；有限输入返回非有限时 NaN →124，非NaN →121。本次没有展开该错误处理器，故不声称其 errno、matherr、各模式返回值和异常政策全部闭合。

内核 `0xfa40..0xfca5` 先用 FXAM 检查指数，再检查底数；有指数0、NaN/无穷、底数0/无穷、整数指数的分支。整数指数支路 `0xfaa4` FISTP dword 后重新 FILD，与原指数比较相等才进入平方/乘法循环；没有按底数为整数而选择的捷径。

对本任务正有限等级 **16、35、38** 和指数 binary32 2.5：输入本身完全精确；2.5 在任意通常 RC 下的整数候选只有2或3，重新比较必不等，故走 `0xfb00` 非整数指数支路；`abs(x−1)` 都大于所存 binary64 阈值0.29，故选 `0xfb23: FYL2X`，不会选近1的 FYL2XP1。后续 `FMUL` 指数、`FRNDINT` 分拆、`FSUB`、`F2XM1`、`FADD 1`、`FSCALE`，再返回包装器存 binary32。内核没有在这条路径设置精度或舍入模式。

可证的是上述路径和最终格式；尚未建立目标 CPU 超越指令误差界、CW 或逐指令结果。不能把 FYL2X/F2XM1 当作精确 log/exp，也不能用宿主 `math.pow` 代替。

|等级|T258 理想正确舍入 binary32（仅比较量）|理想基础整数|本次新增可证范围|
|---|---:|---:|---|
|16|1024|1024|同一超越指令路径；未单独证明硬件中间值必精确，不能据输入为2的幂宣布实服1024|
|35|14842261/2048 = 7247.19775390625|7247|若实际返回 S 落在[7247,7248)，原调用者向零转换即7247；尚未证明 S 的误差区间|
|38|1139381/128 = 8901.4140625|8901|若实际返回 S 落在[8901,8902)，原调用者向零转换即8901；尚未证明 S 的误差区间|

16 的对应充分区间是[1024,1025)，理想值在整数下边界，不能用“离边界很远”统一论证三者。以上都不输出报价或消费意图。

## __fixunsdfdi：何时确实向零截断

PIC thunk 返回 `0x40f8`，加立即数得到基址 `0xba24`；两处常量闭合到 `0x9120` 的 binary32 `2^-32`（hex `0000802f`）和 `0x9124` 的 `−2^32`（`000080cf`）。实现顺序是：

1. `0x4105` 保存 CW，加载 binary64 D；`0x4116` 在**原 CW** 下算 `D * 2^-32`。
2. `0x4118: mov ah,0x0c` 构造临时 CW，`0x411e` 装载，`0x4121` FISTP qword，再 `0x4124` 恢复原 CW。取转换结果低32位为 H，用前面压栈的零把 H 零扩展为64位，FILD。
3. `0x4137` 在**原 CW** 下算 `H * (−2^32)`，`0x413f` FADDP 与原 D 相加；`0x4141..4147` 再用临时 CW 向零 FISTP qword 并恢复；返回 EDX=H、EAX=第二次整数的低32位。

`mov ah,0x0c` 不是“只改两个 RC 位”：临时高字节为0x0c，RC=11（向零）、PC=00（24位），其他高字节位也被清零；低字节异常 mask 保留。FISTP 的整数转换由 RC 控制，PC 并不会先把 ST(0) 值重新舍入到24位；两处乘法与加法在恢复后的原 CW 下执行。工具使用明确的有理数算术模型，不执行这些机器指令。

对于 D=0 或正常 binary64 的 `0<D<2^64`、PC=53或64、正常完成且所需异常被屏蔽：乘2的幂保持精确；H=`floor(D/2^32)`，H≤2^32−1 且精确可表示；`−H*2^32` 精确；H≥1时剩余量由两倍范围内的相减精确得到，H=0时加零也精确。因此第二次 FISTP 得低32位，拼接正好 `trunc(D)`，与原 RC 无关。这里不覆盖 NaN、无穷、负数、D≥2^64、未屏蔽陷阱和 subnormal 的运行环境细节。

PC=24时上述算术会丢精度，不能泛化：

|精确 binary64 输入 D|直接 trunc(D)|PC24、nearest 模型返回|PC53/64 返回|
|---|---:|---:|---:|
|`(2^53−1)/2^53`|0|1|0|
|`2^32−1`|4294967295|8589934591（0x1ffffffff）|4294967295|

第一例 H=0，但 D+0 在24位下舍入为1。第二例第一步舍入出H=1，剩余−1的低32位拼接为全1。这是固定实现的有理数模型反例，**不是实服输入、合法宠物等级或实机结果**。模型拒绝其自身未实现的 FISTP 有符号溢出和不合法输入，不冒称原函数有这种检查。

## FPU 缺口与后续实现建议

T258 的调用点在 `powf` 之后临时更改 CW 做基础整数转换并恢复，不能保证此前的 powf、此前/之后的税乘加已使用预期 CW。只查到该调用点和两个库函数的保存/恢复，也不能证明每条执行线程从初始化至此的 CW 不变。本轮在固定原 server ASM 上做了限定 FPU 初始化助记符/符号检索，但没有建立启动、动态库及线程生命周期的闭合；不以“未找到 finit”推断默认0x037f，更没有读取活进程浮点寄存器。

建议保留研究模型和生产报价的分界：T258 中返回格式假设可以收窄为“若运行绑定到该文件包装器且正常返回，S为binary32”；正确舍入假设仍标未知。转换前提应补充 PC=53/64 或另外证明实际受限输入在其他模式下相同。若要闭合16/35/38，仍需目标 CPU/CW 的可靠依据及可审计的超越指令误差/结果证明，或者另行授权受控离线执行并明确其环境一致性。本任务不发起这种执行。

即使数学值闭合，还须独立满足当次 NPC/type4/距离/服务 tax、等级、余额/消费授权及 BE/A4/保存验收；不在这里把4B服务响应当报价。`runtime_symbol_binding_proved=false`、`powf_correct_rounding_proved=false`、`fpu_state_known=false`、`exact_target_fee_verified=false`，无9F、无自动重试。

## 验证

```sh
python3 -B tools/research_runtime_math_symbols.py
python3 -B tools/research_runtime_math_symbols.py --sources
python3 -B -m unittest discover -s tests/unit -p test_runtime_math_symbols.py -v
```

默认验证和固定原库验证均退出0；18 tests PASS（0.375秒），`git diff --check`通过。单测覆盖文件符号/版本/局部别名、T258导入兼容、仅fixture默认读取、窗口缺口/重复/损坏、重算窗口hash后的ELF/符号/版本/call/存储/常量损坏、整档摘要、原库损坏拒绝、全部RC的PC53/64有理数转换与独立整数oracle、PC24反例及模型拒绝范围。没有新增目标执行或实服验收。交付后停写，由root独立审查。

root有限验收：复核五交付SHA，读符号/锚点/有理模型及实际反汇编路径，独立 --sources 和18 tests通过。接受文件级符号和返回格式、条件转换证明；未接受正确舍入、执行线程CW、运行时PLT或实际收费。库字节/报告来源不变；后续不据此报价或发送9F。
