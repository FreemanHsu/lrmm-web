# T1673 独立离线实际复核

结论：已独立复算 T1670 的已完成路线片段，未发现本范围阻断。原运行仍为 **failed**：第 13 次导航预览拒绝 `No bounded safe normal party segment`，未切图、未到出口，不改写为整条路线成功。

- 用执行归档中相同 SHA 的公共 `Route023Assets` 重放 65 次完整资产观察，并逐值比较原 proof；24 个 arm/dispatch 写前门、12 次唯一正常 `/api/move`、真实响应 request_id/代次/目标及 12 条原 75 相互核同。15 次 HTTP200 仅 login/select/12 move/logout。没有 B0/B1 或其它业务。
- 六只口袋宠完整原记录及派生字段、18 库存和时效、完整主人属性、GP/SP/XP、技能、44、任务等均通过原完整守卫。末态 XP65939、GP8004624、主人 HP73/MP15；没有活动宠。
- 原最新 75 的 C=[111,143]、T=[116,142]；缓存 `world.player.cell` 仍 [23,178]。三者分别保留，未把目标或本地观察冒充服务器到达/位置保存。
- 295 条原 RX 的末完整快照后恰四条：6D 移除已知 4:130，78 更新已知 4:250，78 更新已知 4:30，6D 移除已知 4:0。从完整前缀重建当前远端身份/代次后逐条调用生产解析；末 RX 计数差也精确等四条。仅生成远端可见性子投影并保留原行，不合成完整 after、不改主人/宠物或宣称完整场景保存。
- 原 terminal 为 offline928，last_close927 完整 login/manager/zone；四尾均早于 terminal 实际时界。整个报告实际时窗 72.652555459 秒。释放文件及其 report/raw/root-audit 绑定一致；现场 fresh 和无使用者检查由 root 执行，本审计没有现场权限，也不将其计为亲验。
- 执行 tar 为 46,420,552 字节、647 个安全唯一成员，路径集合及逐成员 SHA 全等原 source_sha256；检查时 647 源文件无漂移。此次纯重放实际加载的 241 个项目 Python 源全部在原闭包且字节一致。未运行 Git、认证外壳、attest 或任何网络入口。

原运行 UTC：2026-12-10 23:19:58.564199 至 23:21:11.216699（用户时区 Asia/Shanghai 对应 2026-12-11）。本复核只验这一实际片段；925→927 的历史 fresh 桥由 root 独立复算，本审计不将其当作重新亲验。

审计脚本自身两次失败已留 `audit01.log` / `audit02.log` 和前像：首次错误假设选择字段叫 expected_name，第二次错误假设 selection_id 是字符串；实际合法形状使用 name 与正整数 selection_id。修正纯审计断言后 `audit03.log` 通过，未改 actual 或产品。另一次环境命令 `python` 不存在，后续明确使用仓库 `.venv/bin/python`，未执行业务。

复现：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1673/audit.py`。证据 `audit.json`、`replayed-checks.json`、`archive-members.json`、`tail.json` 和 `release-record-check.json`。本轮到此停止；未验证路线完成、下一 fresh、位置保存或任何新成长/战斗。
