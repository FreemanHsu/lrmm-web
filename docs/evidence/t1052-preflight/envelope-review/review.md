# T1052 root envelope 独立只读审查

结论：下述问题已由 root 修正并完成离线复验；当前有限 envelope 范围无剩余阻断。最终脚本 SHA256：`6779c1dd85a0a8e1e8f06868934cbddc529b903bfaffaa0117dc8cccef160e2a`。此结论不证明实进程、真实 HTTP/runtime 或真实角色资产已核验；这些仍由 root fresh 检查。未执行 main/preflight、未访问 HTTP/实服/凭据或操作进程，未修改主库。

## 初次发现及修正

1. exact/adopt 原先只绑定 public epoch/retry/map/name/type/transport，没有 entity_id/entry_generation；同 epoch 换 entity 或 entry 的合成状态仍接受。现冻结两者，原探针均拒绝；只有经恢复认证证明的新 entry 可重新 adopt。
2. use-stat 最终 gate 原先仅检查源八字段存在和 count>=1，当前 first3704 带 option=1 仍接受。现要求全部字段严格 int、count 1..999、五个附加字段零；原装饰源拒绝。
3. resync 原先只认 kind/status/ID，缺少完整源/profile/stat/双证，status-only confirmed 可启动恢复。现绑定唯一 use 请求 ID、原源、profile、hp/index10、source/stat 双证及当前 HP=max；原不完整 receipt 拒绝。
4. canonical UUID 原先依赖调用者 fresh=True；fresh=False 时 bad UUID 可穿过根层。现 dispatch 自核 canonical UUID 并要求 armed fresh=True；坏 UUID 两路径均拒绝，正常首用通过，重复第二 POST 拒绝。
5. main 原先仅信 backend_unchanged 布尔和两个 startup 字符串，无法独立证明旧启动后端。现固定读取旧 startup/runtime 记录并验证其 SHA；绑定 source commit、backend map、manifest/cache 及 gateway/ssh PID；逐 backend 路径用启动 commit 的 git show 内容 SHA 比对。当前前端/driver 独立绑定当前 HEAD、source map、HTTP 指纹，因此没有把新静态前端提交误称为后端重新加载。

最初 envelope 失败日志 `probe-first.log`、`probe-results-initial.json`、`probe-initial.py` 保留。修后 `probe-final.log`。这些失败为合成边界探针，未产生任何真实请求。

## 归属、认证、恢复和关闭

静态检查 pinned T1033 auth_boundary：其初始认证证明不依赖旧 CHARACTER 常量，仍要求一笔已成功的自有 login、原始 manager0/1 有限认证链、精确 selection_id、原始协议顺序及此前完整 close。root 明确把选择 body 限定 slot0/arlen1707；未调用旧完整执行流程。

恢复只 AST 提取现 auth_progress：expected_character=arlen1707 接受该角色，旧1707120702 被拒绝；旧默认值保留。恢复仍要求实际 origin close 与 manager1，最多原已审 manager0 额外认证，不能凭任意 epoch 认领。

`probe-auth-close-final.log` 验证精确 attempt 的普通 close 通过；用 public epoch 冒充原 attempt 的 close 失败，第二次 close 均不新增 POST。`probe-recovered-close-final.log` 验证恢复后 epoch101/entity8/entry10 在独立 auth proof 齐备时可由 cleanup adopt 并 logout 一次；沿用旧 entry9 则拒绝、logout0、owned 保留，不能用 cleanup 越过身份换代检查。

## 发送一次与 guard 回滚

生产 OwnedSession.guard 由 AST 原样提取，route/state/source-hash 等 I/O 均为替身。root prewrite 和 inherited guard 双重校验；normal fresh UUID 首次 use 可 continue，第二次 use 即使换 UUID 也被计数拒绝。未 arm 或 source 不符的 resync 在 inherited guard 拒绝后回滚 recovery/resync_stages；一旦进入 route.continue_，即使抛运输异常也保守保留恢复归属，不重放。

write 的预检查 dispatch=False 不启动 resync；当前 PATHS 不含移动、宠物、菜单等其它业务。发生 errors/租约过期后只允许精确 cancel/logout；收尾不补发 use/resync。

## main、UTC 与清理

`probe-startup-final.log` 十个 AST 合成分支：旧后端+新前端合法绑定接受；startup/process记录SHA、source map、manifest/cache、启动git bytes/commit、gateway PID、SSH PID 任一不符均拒绝。该探针的 subprocess 为内存替身，没有执行 git 子进程或读取真实启动/runtime 记录。首次运行缺新加入 process 字段是探针 fixture 滞后，留在 probe-startup-fixture-first.log，不记产品失败。

main 顺序为冻结输入/当前源码/旧启动后端/租约/HTTP及fresh offline/进程归属检查 → 浏览器 → slot0选择 → complete → flow → finally close。flow 另审，本轮未把 flow 内容或未集成状态算作包络缺陷。

`probe-main-final.log`：嵌套 POST 的 UTC window 独立闭合；close+archive+source 同故障时首先持久化 cleanup_error/root_action_required/endUTC；归档与source检查各自隔离；save本身失败仍 browser.close、close只一次。RX边界须完整换行，归档限制增量32MiB。UTC拦截窗口不是服务端ACK，supplied_state snapshot是记录边界。

## 复用材料

- probe.py / probe-final.log：身份、源、receipt、UUID、重复POST、guard回滚。
- probe-auth-close.py / probe-auth-close-final.log：角色参数与原attempt关闭。
- probe-recovered-close.py / probe-recovered-close-final.log：新entry恢复清理、旧entry拒绝。
- probe-startup.py / probe-startup-final.log：启动后端与现前端、进程记录绑定。
- probe-main.py / probe-main-final.log：UTC重入和故障收尾。
- runner-final.py：审查版本快照；完整AST parse/compile通过。
