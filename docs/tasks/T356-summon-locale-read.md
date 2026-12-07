# T356 — 固定Zone召唤等级差配置只读工具（仅准备）

只新增 tools/check_summon_locale.py、tests/unit/test_summon_locale_driver.py及本记录。根据T355已证明的LoadMyInfo相对cwd/zs.cfg/LOCALE_MODE规则，仅准备固定PID4894/4895的显式磁盘配置观察。未执行SSH、控制台、18800、读取实际配置或凭据；所有测试均合成内存状态。

工具通过root-only/read-only/PID43715/loaded60693f5及冻结source digest门禁。当前明确预期fresh offline34/retry0/worldnull/last_close=null；只接受这个新进程状态，不伪造旧close记录。root负责执行前现场核PID/loaded/单一操作权；这些CLI字段是attestation，不是进程证明或锁。任何变化拒绝，不能自动发现新PID或循环猜配置。

读取固定/proc/4894/exe及/proc/4895/exe，先要求普通映像文件大小≤64MiB及SHA5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb，再readlink对应cwd。cwd只接受/root/mm2/server/以下有限安全字符非秘密路径（≤256），否则失败、不返回原值。对应/proc/PID/cwd/zs.cfg必须是普通非symlink文件、≤65536B；配置前后SHA及stat一致，读最多65537B，超过即拒绝；末尾重核image/cwd。输出只含PID/imageSHA/cwd/configSHA/模式和T355对应规则，不能输出原配置行、其它键、异常文本、argv/env、system.dat或秘密。没有SQL、processmem、ptrace、重启、任意路径/键参数或guest文件写入。

纯解析器只接受唯一显式LOCALE_MODE及korea/china/japan，支持空白或等号分隔，行尾白名单注释。重复键（即使同值）、其它值/语法、不完整行均固定错误失败；无键返回unknown，不套native默认korea。缺cfg失败。此保守磁盘字段提取不是原配置解析器模拟；格式不支持时只能报告失败，不循环探测。korea→允许差15；china/japan→5；unknown→null。只对应已知规则，不宣称进程已加载全局mode/D、Zone路由或实际召唤结果。

控制台复用T338 owned-console/短命令≤192B/分块内存guest脚本/marker/登录退出模板，拒绝接管已有shell。SSH负载只放stdin，凭据只内存；guest脚本Python2.4兼容，源码不含秘密，guest不落文件。guest alarm15秒/CPU5秒/CORE0/FSIZE0；配置64KiB、console总量256KiB、SSH75秒、外层180秒。失败不重试，不盲发exit；只有自有且正向确认shell才退出，未确认logout不报成功。

root执行方式（下列仅说明，子agent未执行）：

```sh
python3 tools/check_summon_locale.py --print-source-digest
python3 tools/check_summon_locale.py --exclusive-root-lease --read-only \
  --gateway-pid 43715 --loaded-source-commit 60693f5 \
  --source-commit <root冻结工具提交> --source-digest <上行SHA> \
  --setup-doc <root既有凭据说明路径> --output var/t356-summon-locale-01.json
```

setup-doc仅由既有load_credentials在严格离线门禁之后读取；只把system_user/password送SSHstdin，DB字段不会送远端且用后清空。实际执行由root决定并记录，工具准备不是运行授权或阶段审批节点。输出必须新var JSON，不允许覆盖或symlink。

离线验证：`.venv/bin/python -m unittest discover -s tests/unit -p test_summon_locale_driver.py` 共19项通过。覆盖显式枚举/缺失unknown/重复或不支持格式、输出PID/路径/模式白名单、内存guest实际脚本执行（固定读取顺序、镜像不符提前停止、symlink/超限/缺文件/配置漂移拒绝、零原文泄漏）、合成owned-console分块和退出/已有shell拒绝、SSHstdin凭据隔离、失败后logout元数据保留、fresh noClose离线门禁、来源漂移、运输超时无重试、CLI opt-in/旧PID或commit/digest拒绝、离线digest与失败报告脱敏。guest脚本只导入sys/posix/signal/resource这些C模块，模式解析不导入re或其它Python源码模块，避免新.pyc；不在guest创建临时脚本或报告。

工具本地py_compile与git diff --check通过。测试是纯mock/内存配置，不涉及真实socket、GET、SSH、guest或凭据；无实际模式结论。子agent完成准备后停止写入，root冻结源码并自行决定唯一现场读取。
