# T972 · 主人运动命令有限离线集成测试

在共享隔离树 `/Users/jun/.codex/worktrees/t970/lrmm-web` 验收 T970 当前未提交实现。先核对 T970 任务、T969 几何合同和 `docs/evidence/t960-move-cast/report.md`、`source.json`、`probe.py` 原证入口。本任务只新增测试与本文档；没有修改公共产品、主工作树，也没有提交 git。

`tests/unit/test_owner_motion_commands_integration.py` 复用 monster-stun/fireball 完整角色与宠物夹具。保留生产 StandaloneBridge、GameClient、Connection、75 解析、request_lock 和最终写锁；只有内存 writer、合成 collision resource、明确注入的 9/10 配置 provider 是测试替身。普通 `/api/move` 真正写出72，再接收75建立资格；测试没有直接写入 confirmed proof，也不把本地完成改成 cell==target。

新增 10 个 unittest：

- 4/9/10 各自合法 remaining envelope 经公共 API 只写一次精确98 payload，MP+99完成收据，同请求不重发，actual latest C/T 不变。
- 生产 Connection 已写72、writer.drain仍挂起时注入75：pending可清空但confirmed仍false；drain成功返回后才true并允许精确98 payload，drain抛出OSError则命令confirmed=false、公开资格不可用、reconnecting、abort且无98。成功／失败共用一个参数化测试。
- 远 C 距怪9格而 T 近、移动目标怪物、长段保守方形备选角 attrs=100 均零发送。
- 98 等待实际 Connection.lock 时，公共 move/stop/attack 请求在 request_lock 前 reserve，使98最终门拒绝；这些随后失效的动作也未写出。
- 98 已写后，因技能 pending 被拒绝的移动意图仍撤销新资格，但不抹去原98的 MP+99 收据。
- 98 等锁期间 epoch、command generation、75 motion revision、collision token、目标 HP 前像变化均零发送。collision 用生产 reset 创建相同内容的新 token；新75本身仍保有当前 confirmed，但不能继承旧施法快照。
- pure helper 验证 write前75不追认；write gate后75须等 send成功返回；fail撤销；ABA、重复issued（含从未write）、曾seen目标不得重新认证；unknown fallback污染整个entry，只有fresh reset解除，generation仍单调。

最终有限验证共13项通过：新10项，加既有4/9/10静止发送、防重与共享冷却的3项代表检查。没有运行全量回归、实服、网络、SQL、账号、配置变更、Chrome或重启；不将本结果描述为真实服务器验收。

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit \
  /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest -v \
  test_owner_motion_commands_integration \
  test_monster_stun_session.MonsterStunSessionTests.test_production_api_profile_unique_wire_and_two_proofs \
  test_owner_weaken_session.OwnerWeakenSessionTests.test_same_pending_dedup_and_cross_four_nine_id_lock \
  test_owner_bind_session.OwnerBindSessionTests.test_shared_pending_request_ids_and_cooldown_all_three
```

最终日志：`var/t972/integration-final.log`（`Ran 13 tests ... OK`）；首轮日志 `var/t972/integration.log`。`git diff --check` 无错误。没有发现需要本子任务修改的公共产品错误。
