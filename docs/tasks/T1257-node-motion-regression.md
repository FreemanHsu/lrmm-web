# T1257 · 精确Node构建的移动UI检查兼容

T1254在395e969c默认运行Python8430项/7明确skip，随后JS执行至owner_motion_ui时exit139。1806执行源前后稳定；移动UI文件自旧通过d880b98f完全未变。实际PID36243诊断为V8 ClearStaleLeftTrimmedPointerVisitor/根扫描、Maglev编译期间SIGSEGV，原default.log/report及脱敏诊断摘要保留。

按项目既有同构建兼容方式，仅darwin:arm64:24.15.0对该20组套件使用--no-sparkplug，其它构建/生产代码不变。独立20组通过。T1257续跑精确原默认命令中断处及全部剩余JS/地图/画布，exit0，27.908秒；核已过前缀和剩余命令未改变，除明确scripts/test.sh外1806源保持。JS可选原资源另1skip，不当通过。

原默认exit139未改；本次完整序列覆盖由原Python/JS前缀与精确续跑共同组成，不能说原命令本身exit0，也未机械重跑Python8430。证据evidence/t1254-default-395e969c及t1257-node-motion。此后T1250/51仅测试helper/driver扩展另由root73相关组合检查核，不冒称395e969c默认运行覆盖后续新源码；无实服/恢复/随机/保存结论。
