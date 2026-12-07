# T439 单项技能分配未决断线恢复

范围：在 root 独占、旧自有网关已正常停止后，用真实 `StandaloneBridge` 无监听会话，仅 slot2/1707120702，一次 skill1 投入 1 SP。T436 正常学习、3SP 和重登已验，直接复用其所选资产及旧两角色完整02；不重做学习、奖励、3SP或UI。

前态固定 level1/allocated3/SP2/GP9000；恢复后固定 level1/allocated4/SP1/GP9000。首个当前完整47或46经生产 `on_packet` 应用，旧操作仍 pending、另一证不存在时，记录脱敏cut、abort仅自有Zone并raise退出GameClient当前缓冲循环。无包/旧余额46/未知结果/拒绝/同包上下文结束均失败，不制造成功。恢复走生产 `_selected_character` 绑定，再验同角色新epoch和entry、所有T436所选资产、旧收据原证据不变且unconfirmed/prior_session、空当前历史、生命周期内仅一次48。保留迟到计时器3.2秒观察后独立正常logout，验证login/manager/zone完整close。

入口 `tests/browser/test_skill_allocation_recovery.py`。`--help`、`--print-source-digest`、导入和单测纯离线，绝不构造真实Bridge。离线单测先隔离bridge和standalone的RUNTIME，所有journal只在临时目录。仅显式实服执行才读取当前registry的ready/high-water，必须等于root钉住的offline epoch；Bridge初始化再次核同一epoch。正常生产生命周期继续更新自己的持久epoch，不在驱动复制、迁移或修复journal。

root 执行前需取得独占lease，保存最新完整脱敏 `/api/state` JSON，核源/自有进程，确认offline与完整close后正常停止旧自有gateway，再在主集成库的新var目录运行：

```sh
.venv/bin/python tests/browser/test_skill_allocation_recovery.py --print-source-digest
.venv/bin/python tests/browser/test_skill_allocation_recovery.py \
  --exclusive-root-lease --allow-one-real-allocation --gateway-stopped \
  --source-digest DIGEST --source-commit COMMIT \
  --offline-state var/ROOT_OFFLINE.json --offline-state-sha256 SHA256 \
  --expected-offline-epoch OFFLINE --expected-close-epoch CLOSE \
  --output var/t439-recovery-01 --timeout 45
```

显式fresh分支：root真实启动仅HTTP且尚未登录的本地gateway，读取其offline/retry0/world=null/transport.last_close=null状态并保存SHA，再正常停止该自有进程；驱动添加 `--fresh-start`，传当次 `--expected-offline-epoch`，**完全省略 `--expected-close-epoch`**。此分支仍核固定registry ready/high-water和Bridge初始化epoch。未加fresh时必须提供精确前一epoch的完整login/manager/zone close；fresh与close参数混用、缺失last_close字段、旧close对象或非零retry均拒绝。不得制作替代API状态文件。SSH转发由root另行管理，本驱动不启动或关闭转发。

所有参数均来自root当次证据；不硬编码瞬时PID，不查进程、不访问HTTP、不监听端口。lease/stopped是root声明而非跨进程锁。registry stale/advancing或T436源变更即在登录前停止。输出目录不可复用；失败留下partial report和root_action_required，不能重发。需root按未知结果恢复范围处理。

报告只记录选定公开资产、完整旧02一致的布尔结果、公开分配收据、包opcode计数及关闭结构；不保存原始47尾、认证身份、任意生产错误字符串或原始宠物记录。任何异常/取消都先关闭自己会话，不操作其它进程。仅所选资产保存与未决恢复，不声称SQL、所有技能或崩溃耐久。

离线验证：21项T439驱动测试通过（真实生产on_packet及Connection写锁、两种单证边界、缓冲退出、旧02保护、选择绑定、单次预算、取消、超时、原证据无倒填、迟到计时器、关闭失败报告、入口隔离）；另36项既有分配会话与22项选角会话测试通过。命令 `python3 -m unittest discover -s tests/unit -p test_skill_allocation_recovery_driver.py`，其余分别替换为 `test_skill_allocation_session.py`、`test_character_selection_session.py`。help/digest直接CLI通过，开发阶段未网络/实服/SQL/凭据/主journal/主cache/进程操作。

`allocation_sends` 是生产Connection在drain完成后的trace计数，失败时0绝不证明零字节；另记录 `allocation_attempted`，任何已尝试/未知结果都不自动重试。通过必须看到唯一完成发送trace、首单证cut、恰好一次自动恢复（epoch+1/retry1）、旧连接完整close、新entry资产与无倒填，以及最终正常close。root应保留failed/partial证据。

实服边界尚未执行，必须由root独占运行。

后续有限修订：增加上述显式fresh预检，22项T439离线驱动测试通过；未重跑既有广泛会话测试。root告知实服01因停止旧gateway同时撤销SSH转发而在选角/分配前失败，原件由root保留；本修订不将发送trace为0单独当作未发送证明，也不改变一次预算或未知结果禁止重发规则。

root追加运行包装器scripts/check_skill_allocation_recovery.sh，独占创建四个回环SSH forwards与控制socket，EXIT只关闭自己的control；既有gateway脚本退出会清理其forward，原01因此登录前失败，已原样归档。包装器也纳入driver源码指纹。fresh重试必须先实际起只HTTP网关读API离线state再停机，不能修改前态文件假造close。

实际主验02已通过source8e0d1e6，唯一ID d29b386f-abca-4538-9581-d104d67831f7，cut46/epoch85，恢复86，正常offline87；T443独审无本次结果阻断。root补cleanup后最终发送预算断言及1组反例，23项定向通过，不改原证据、不重跑1SP。01失败与修复、完整限制见evidence/t439-recovery-01及02。
