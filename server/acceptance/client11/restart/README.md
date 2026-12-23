# 11C02 恢复实玩后的增量和重启

只在 client-11 工作树根目录由主会话运行。开发与离线复核只执行单测。运行模式会在本轮指定恢复副本登录、写入一笔持久化设置、退出、停启游戏与专属 PG、再次登录核账并退出。不会代做备份、签收长测或覆盖任何存档。使用现有候选包、v0.10 数值和普通网页控件。

## 运行前

- 先完成 [恢复实玩](../progression/README.md) 的 restored 路线和正常退出。`RESTORED_OUTPUT` 是该次成功目录的绝对路径，保留 seed 目录、归档及两号组。示例使用 restore2 和 restoreplay，按实际获准恢复实例与组名替换。仅支持 [lab.py](../lab.py) 已固定包的 restoreN，拒绝 rc、base、withdraw 和网络配置。
- 确认所有其他写入方已停，保持独占至后续撤回演练完成。该安装的服务和专属 PG 应已运行，停写前不得留其他活动账号、管理操作、脚本或外部 PG 客户端。工具核当前实例及租约，无法替代操作人对独占窗口的控制。
- 本轮 restored 完成后不得先用主号再登录。曾发生失败、未决写入或 PID 异常时，保留目录、现场与独占标记，先核账和进程归属。工具不强杀、不删除 PID、不自动重试业务动作。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.restart.test_restart server.acceptance.client11.test_recovery server.acceptance.client11.progression.test_progression
.venv/bin/python -B -m server.acceptance.client11.restart.main restore2 restoreplay --prior "$RESTORED_OUTPUT" --hold-for-recovery
```

首行打印私有 `var/client11/restart-*` 目录，作为 `RESTART_OUTPUT`。同一长测目录仅允许创建一份运行标记。看到 `PASS` 后再切到另一终端。某些终端退出即回收后台进程，故示例加 `--hold-for-recovery` 保持命令会话。等待期间仅看对应 server.pid，后续 recovery 移除该文件或 PID 改变后退出。不会自行停机。

```sh
.venv/bin/python -B -m server.acceptance.client11.restart.verify "$RESTART_OUTPUT"
```

通过后由主会话运行 [recovery.py](../recovery.py) 的写后撤回演练，源为本次 restoreN，目标为同包的全新 withdrawN，按实际计划携带需复验的组。两者之间不可插入其他登录或业务写入。将该次 `rehearsal-*` 绝对路径设为 `REHEARSAL_OUTPUT`。

```sh
.venv/bin/python -B -m server.acceptance.client11.restart.verify "$RESTART_OUTPUT" --withdrawal "$REHEARSAL_OUTPUT"
```

两条 verify 命令只读本轮证据和隔离安装的 source 标记、备份元数据及 database.dump 散列，不连接服务或数据库。保留 seed 与 restored 两份 seal.json 清单、saved.json 和清单列出的原始证据。后一条另核撤回前后业务与补充表、源端运维流水、采用副本的备份请求时点和写前回切快照。检查完成后由主会话在 withdrawN 独立验证登录读回，工具不启动该副本。

## 验证范围

1. 复算单次登录净活跃时间及原结果，验证至少 7200 秒。核对源归档、seed、当前集群、包、规则、角色、账号归属和长测最后退出回执，并要求所有租约均已释放。本次新增净时长固定为零。
2. 新开 Chrome 上下文，从原地图进入，核对长测最终资产及 31 字段页面与 PG 投影。点击一次“自动拾取”，从原值切至相反值，保留新值。核一条页面提交、成功响应、同号 SSE 事件、资产版本递增、页面回执、原号只读查询。更换设置不增减材料或货币。发生额外战斗、掉落、移动或其他写入均需查明，不补点。
3. 退出前仅把本次测试会话放在内存内的临时见证上下文中，先确认 GET state 为 200。普通退出须清除本页会话。见证上下文保留原会话，退出、重启及新一轮独立认证后各查一次 401 SESSION_EXPIRED。仅证明正常退出后的旧会话不能恢复，不声称覆盖带活动玩家强停。
4. 退出响应的 saved_version 与该登录代次的退出回执相等。它是会话版本。角色资产版本看 game.version 和 game 回执。成功退出会在同一事务保存位置并释放租约，另核浏览器投影、数据库读回、所有租约为空和停启前后快照完全一致。停机前另用只读 viewer 核验连续两个完整窗口，要求 online、pending_max、truncated、overflow 均为零。离线按 committed/drain.json 和各阶段 leases.json 核对窗口连续性、规则、集群和代次总数变化。
5. 只有通过身份校验、停写检查和新增账目比对后才运行已核准的 control stop 和 start。核 PID、端口套接字与标记清理，服务和 PG 两个 PID 更新，集群号不变。独立上下文再登录，核代次、原请求、设置与全部保存字段，再退出。只容许版本和 auto 改动，另计选角、退出、租约与游戏回执。若控制命令失败，保留现场，禁止用强杀或篡改标记绕过。
6. 私有目录中的 run、increment、restart、result 及 before、committed、restarted、final 为配套证据。result 缺失不得认定通过。保留散列和时间，不输出账号、口令、会话、请求正文或浏览器存储。独立 HTTP 读、PG 核账、Chrome 实操与离线复算应在总表分列。原始文件和精确身份参数不纳入公开报告。
7. source.json 固定建号和长测清单、运行记录、网络、计时、归档与角色归属。四次主号登出均按同账号、同代次查选角与最后一笔退出，核角色、网页请求号散列和服务保存版本。退出行本身无角色编号。另核单笔 game 请求号散列与回执。entry、changed、readback 各存独立的页面字段散列和 PG 结果，可复算写入前后差异和重登读回。上述散列能检出证据错配，不能代替外部签名。
