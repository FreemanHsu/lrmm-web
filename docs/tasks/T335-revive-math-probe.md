# T335 — 固定原powf内核离线探针（尚未执行）

2026-12-07；接税阶段提交acdf2ac。root授权准备可审查的freestanding i386探针，由root另行决定测试VM独立执行；本提交只构建和离线验证，**不是实际执行证据，不是已完成精确收费**。不安装软件，不连接网络/console，不读取运行服务，不执行ZoneServer，不改服务/游戏/原库/共享缓存。

## 冻结接口

`tools/build_revive_math_probe.py`仅用现有`/usr/bin/clang --target=i386-linux-gnu -c`汇编明文适配器；Python组装静态ELF。`build_profile()`返回`(profile, elf_bytes)`；生成器拒绝重定位，不调用链接器、不运行输出。不需要目标gcc、动态loader、libc或libgcc。

`tests/fixtures/t335-revive-math-probe/profile.json`是固定小型重建描述，含两个literal_segments（`offset,hex`）和三个libm_slices（`source_offset,offset,size,sha256`）。先建立elf_size个零字节，再放置两字面片和三实际库片，即可重建完全相同的文件。执行器必须固定profile而非接受任意ELF/路径/命令。完整库和生成ELF只在var，不入Git。

|工件|大小/SHA256|
|---|---|
|profile名称|`t335-i386-original-pow-kernel-u16-12cw-v1`|
|ELF|163840B，`5b68569692aad9598499ceacd0c74f3bf6df10673ff8e6faae8640fcfc3a5f9e`|
|适配器机器码和内嵌头/CW表|292B，`45488bfb21d2317f1a4c4c1cf8765bab76d46fadf5cf23cdd744ca1e42536068`|
|固定完整libm|206372B，`e56441932057c122b093d6a110a41960bcad19a4c77801c775b8c34f2d576db3`|

执行侧需要先验证上述完整原库身份和固定切片摘要，重建后核ELF完整SHA。源为T274已取库的同一文件；不能下载替代libm。探针只需该libm的681个原字节，完全不调用libgcc或税函数。

## 不变的原内核与明确适配部分

数学段映射到0x10000000+原ELF VA，保留三处原字节：thunk `[85a5,85a9)`、完整kernel `[fa40,fca5)`、常量 `[202f0,20330)`。原库的文件偏移和VA在三段相同；生成器仍通过已认证ELF映射解析，不靠猜测。kernel内call返回PC加原立即数得到0x10025ff4，所有PIC常量地址仍正确。没有改写原kernel任何指令、分支或常量。

适配器自行完成等级整数→binary32输入、固定2.5f指数、call kernel、FSTP binary32/FLD binary32、临时CW向零FISTP qword和恢复。**后两步模拟实际powf包装器与服务器调用点，不是执行完整包装器或ZoneServer。** 本探针也不解析服务GOT，不读取_LIB_VERSION。

每个case先FNINIT，清异常状态/建立空x87栈，再设置指定CW；因此前一输入不会遗留栈或异常影响下一输入。全低字节0x7f，临时CW=0x0c7f，等价原代码保存CW后`mov ah,0x0c`；整数转换不先把输入重新舍入到PC24。FISTP后恢复原请求CW，实际FNSTCW写入输出且与请求比较；不符即exit75，不能将请求值冒充生效值。PC/RC位或保留位归一化导致回读不同同样拒绝，不偷偷纠正报告。

raw_u16域包括0，指数始终正有限2.5，0沿原kernel的零底数支路。未枚举其它底数、指数、NaN或无穷；不声称已覆盖完整powf错误包装器/errno/matherr。正整数>=2走FYL2X，1走近1分支，0走特殊分支，都来自未改原代码。实际合法游戏等级域仍未知。

## 固定输出及执行边界

总输出 **12582976B** =64B头+12×65536×16B记录；仅写stdout，不打开任何文件。头为`<16sIIII32s`：magic=`LRMM-T335-X87`加3零、version1、record_size16、mode_count12、level_count65536、完整libm SHA的32个原字节。

每记录为`<HHIQ`：实际回读CW:u16、level:u16、保存的binary32位型:u32、FISTP结果原64位:u64。先模式后等级0..65535。CW顺序为：`007f,047f,087f,0c7f,027f,067f,0a7f,0e7f,037f,077f,0b7f,0f7f`，即PC24/53/64分别nearest/down/up/zero。

`summarize_output(data)`校验固定长度/头及全部786432条记录的顺序/CW，并用整数解码float位型独立核FISTP截断结果，拒绝NaN/负数/超int64与不一致。每模式汇总记录SHA和level0/1/16/35/38/65535明确结果，报告仍不宣称运行服务CW/解析或实际收费。parser本身不能证明外部输入由哪个进程产生，真实执行来源由root运行器证据补齐。单测中的合成parser输入明确只用于测试，从未存成实测报告。

ELF只有两个RX映射、一个RW BSS和非执行栈标记，无PT_INTERP或dynamic。用户态内存为约1MiB输出buffer+4KiB状态页+数学/代码页+内核提供的栈。数学调用严格786432次，无外部输入或数据相关无界循环。Linux syscall仅`write(1,...)`与`exit`；write处理partial/EINTR，其它错误或零写exit74，CW不符exit75，正常exit0。没有open/read/socket/fork/exec/kill、信号安装或服务操作。

极端信号/堵塞stdout可以导致write重试或阻塞，因此**总时间限制及仅终止自有child属于外层runner**；探针没有假装靠有限数学循环提供wallclock保证。输出应重定向root独占临时目录内文件，避免12MiB经console传输；外层全量扫描后只回传长度/SHA/结构摘要与36条指定等级结果。文件建立、模式、超时、退出收集、有限回传和清理由T338负责审查，本文不授予运行权限或声称它们已发生。

## 实际本地验证

`python3 -B tools/build_revive_math_probe.py --output-dir var/t335-probe-build-01`实际构建成功，未执行ELF。独立LLVM反汇编检查适配器布局、系统调用及FPU顺序，与源码一致。`python3 -B -m unittest discover -s tests/unit -p test_revive_math_probe.py -v`六项通过（0.821秒），包括固定SHA、ELF映射/权限、仅三源片重建、原PIC、全量parser/末尾非样本损坏拒绝、未执行边界；`git diff --check`通过。

当探针获得真实结果后，须先评估16/35/38的12模式基础整数是否一致，再决定三基础的税模式证明是否足够支持生产规则。若结果不同，不能选择方便的模式或把正确舍入理想模型当实服；应保留明确有限适用域并报告实际缺口。
