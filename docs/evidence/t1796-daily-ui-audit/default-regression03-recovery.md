# Default regression 03：Node 环境崩溃恢复

本轮 JS 基线始终为 `d7700c0478648e86e05691ee7c660d12b40e6628`。仅修改 `scripts/test.sh` 及本目录新增证据；没有修改测试、生产、缓存或原日志，没有 HTTP、浏览器、实服、Python重跑或 Git 提交。

## 原失败与归因边界

原件 `var/daily-loop/default-regression03.log` 保留：Python `Ran 9072 tests in 506.055s`、`OK (skipped=7)`，随后 JS 在原脚本第38行 `node tests/js/test_pet_unequip_ui.js` 遇到 `Segmentation fault: 11`，PID **15190**。root 已收完整默认任务退出码139。原日志修复前后 SHA-256 一致：

`93b00f2c3af8488ef4f3177dfcb38c8307cd8d3495cde8ed98765b32c90ff868`

系统报告来源 `/Users/jun/Library/Logs/DiagnosticReports/node-2026-12-11-183833.ips`，captureTime `2026-12-11 18:38:32.8928 +0800`，PID15190与原日志吻合，ARM-64、EXC_BAD_ACCESS/SIGSEGV。报告 SHA 为 `cd9f63d8ce9c17868fa4ca312e42aebfa449d57cbccf03cc40003206f177bf0b`。触发线程栈首为 `ClearStaleLeftTrimmedPointerVisitor::VisitRootPointers`、`InternalFrame::Iterate`、`Heap::IterateRoots`／`MarkRoots`，并含 `Builtins_BaselineOutOfLinePrologue`。

这是现有脚本所记录的同类 V8 root-scanning/baseline-frame 原生崩溃特征；不是 JS 业务断言失败。**不声称已确定具体 V8 缺陷编号或稳定复现条件。** 本轮没有读取／复制内存内容、环境或机器标识；仅保留去敏后的进程、时间、异常种类和符号名于 `default-regression03-crash-summary.json`，原系统报告未修改。

当前 Node 精确签名为 `darwin:arm64:24.15.0`。独立原命令首轮及追加最多三轮均 exit0（共4轮，全部27/27）；独立 `node --no-sparkplug tests/js/test_pet_unequip_ui.js` 亦 exit0、27/27。原输出分别在 `default-regression03-unequip-default*.log` 与 `default-regression03-unequip-no-sparkplug.log`；PID、signal和退出码在 `default-regression03-reproduction*.json`。这些通过结果不覆盖或删除原始139，也不证明默认模式稳定；本次确实未在独立复跑中再次触发崩溃。

## 最小保护

只为 pet_unequip_ui 复用现有精确平台判断：`darwin:arm64:24.15.0` 使用 `--no-sparkplug`，其他平台／版本保持原 node 命令。未跳过用例或改测试迎合；全部27项照常执行。其余 synergy、skill_learning、owner_motion、quest 的原保护保持不变。

脚本修改前 SHA 为 `efaf5f96ba3c9ab1aa7d31260380a5b1e03eab28ee95947f126a8433f6eb8cf5`，修改后为 `cc6631c6088ec8bf79e23ac833bcd695dc8d43d120b2486e032a5ca54a9fc627`。

## 完整尾段覆盖

`default-regression03-js-tail.sh` 是修改后 scripts/test.sh 自该项新保护注释开始到文件末尾的**原样后缀**，仅添加 `set -eux` 和工作目录。所有后续平台保护、资产条件和环境变量调用均保留，没有 Python 或前置历史恢复命令。

运行命令：

```text
sh docs/evidence/t1796-daily-ui-audit/default-regression03-js-tail.sh
```

退出 **0**，实际执行 **134 个 Node 测试调用**（不计平台查询），从 `node --no-sparkplug tests/js/test_pet_unequip_ui.js` 到 `node tests/js/test_pet543_renderer.js web/pet543/pet543-assets.js`。最后完整运行3000次画布比较及8方向裁剪；只有1项既有 optional original asset pack 跳过，没有新增跳过。完整命令轨迹及原stdout/stderr保存在 `default-regression03-js-tail.log`，SHA：

`98cb796802433019a8b9f76c4d12458cf8ef02c92c6c9e2f9d43513f6384e602`

原脚本和提取后缀的 `sh -n`、本次脚本 `git diff --check` 均通过。运行结束时 web/ 与 tests/ 对HEAD没有工作区修改，未改变原卸装UI或测试（SHA见manifest）。

## 本轮结果如何使用

root记录Python阶段开始于 `7203b954`，本轮恢复JS实际源为 `d7700c04`。两提交间可执行代码差异只有前端 world-player 和 test_daily_walk，另有文档／证据；没有后端变化。Python9072项结果来自保留的原日志，**本轮未重新运行Python，也不将分阶段验证冒称为同一HEAD重新完整执行默认脚本**。可以记录“原默认任务139保留；该环境保护后完整JS尾段134调用通过”，等待root审查集成。

本目录 `default-regression03-manifest.json` 汇总来源、命令结果、覆盖和SHA。
