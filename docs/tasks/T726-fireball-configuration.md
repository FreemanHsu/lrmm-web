# T726 · 当前火球固定配置核对

root独占只读控制台；无游戏会话。T722原静态候选20数字及唯一查询，root已核19原程序窗口。复用owned_console_query固定allowlist与已有凭据加载，不输出凭据、不改DB或配置，不查存档。工具tools/check_fireball_configuration.py只查询skill8/lv5 join property8并确认两个键唯一、mask二进制值。两个离线测试通过，20字段逐一漂移拒绝及重复/缺失/bool类型拒绝。

操作前：2026-12-08，五服务端口18800/34005/33286/33167/33168核空，无其它owned配置查询。lease为root；操作目标是20数字原规则匹配，结束条件为报告明确控制台退出，之后释放。当前未实服技能验证。

实际唯一只读查询6ff999d/var t726-fireball-config-01成功：20数字与原候选全等，两个键均唯一，mask字节/长度精确，控制台正常退出；root复核完整源hash稳定、原query与行、报告SHA 73e3213ee021acff52ffb9bce92026ac40dbd47cfffa631ba2ed30449805612a。已归档docs/evidence，lease released。新增可信provider，仅能力可用，不证明实际学习/施放/所有怪物允许。

root另扩展安全原包证据：skill_capture默认行为不变，只有显式可信fireball_level=5且caster3/target4/skill8/result1保留已证damage尾；其它等级/技能/目标/所有失败含14继续清零，98不记录。此参数只能由后续当前pending归属门禁传入，尚未在standalone启用。5项capture专项通过，含原测试、全部拒绝/unknown及错误hint。
