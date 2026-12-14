# S8-E · 可重复的验收流程

本组脚本只操作独立工作树和本轮临时安装。run.py 只接受 /Users/jun/.codex/worktrees/server-s7-s8e/lrmm-web，recover.py 只接受本次归档对应的发布包。迁移到别处前须重新核对根目录、包摘要和临时集群归属。所有示例都从服务端工作树根执行，使用具备 Playwright 的 .venv 和本机 Chrome。原始材料只留在 0700 目录。不要把账号、令牌、含聊天的浏览器证据、数据库或完整存档复制到 Git。动态生成的临时路径必须逐次核对并替换。

## 先核对没有影响玩家的几条路径

1. 执行 `server/s1 test`。TestV03Upgrade 在本树 test 数据库的随机空 schema 内运行，以 40c5cf93 的 001–006 原始脚本摘要为门槛。逐版核对、构造中断、重连及重试均在该 schema 内。另执行 `server/s1 s8e-release` 在 18872 的 e2e 服验证发布前后回退，要求没有其他玩家在线。它会重启该 e2e，建议在临时验收树独占使用。
2. 依[部署手册](../../deploy/README.md)取得全新的发布包。保留原包，再复制到另一个短路径作为本机安装。首次验收按 [S8-D](../s8d/ACCEPTANCE.md) 建立两名专用玩家并用浏览器下线。候选只在本机开放。另开终端，确认 `./control monitor` 显示两个角色、规则版本 3。记录当时的应用、内容、schema 和余额。
3. 在该独立安装根执行 `./control backup`，再执行 `./control restore 归档名`，记录时间和实际返回的已关闭目录。下文把该目录记为 RESTORED，原始干净发布包记为 PACKAGE，产生归档的安装根记为 SOURCE。为避免指向错误机器，脚本限定本机 /private/tmp 下的候选和恢复根，且只能读特定命名和权限的目标。复制期间不能操作该恢复源。

```sh
# PACKAGE 位于本工作树 var/s8 下，来自同一版本，未运行 prepare
REC=$(.venv/bin/python -B server/acceptance/s8e/recover.py "${PACKAGE:?}" "${RESTORED:?}") || exit 1
printf '%s\n' "$REC"
```

recover.py 只接受两份已核对的清单。实测及 mini 部署包的 SHA-256 见[验收记录](ACCEPTANCE.md)。主线整理后的清单 SHA-256 为 `0d660c71c83a6adab8a0b68903b3f52be68ad9a00878dfbb7f1bccf05f204fd9`，290 项中仅 prepare 少一个末尾空行。程序、内容及网页逐项一致。脚本验证原包、本机归档和停机标记，复制后再次核对同一清单。依次克隆干净包，执行 prepare 和 control adopt-restored，独占复制权限 0600 的 restored.json。手工重做时须执行相同检查并复制该文件，adopt-restored 本身只复制数据库目录。保留旧部署及归档。停止本次本机 SOURCE 候选实例，必要时手动 rotate。独立终端进入 REC 运行 `./control foreground`，直到测试程序完成重启。端口冲突时先核实归属，不改变其他服务。

## 单次登录

```sh
# 在工作树根执行，SOURCE/verification 为 S8-D 脚本创建的私有目录
.venv/bin/python -B server/acceptance/s8e/restored.py "${REC:?}" "${SOURCE:?}/verification"
(cd "$REC" && ./control backup)
caffeinate -i .venv/bin/python -B -u server/acceptance/s8e/run.py "$REC"
```

restored.py 只用于上面确切的两玩家样本，在三个新账号建立前验证原身份、历史回执及旧版本重发。run.py 在独立恢复库校验二进制、集群身份、站点、初始金额和零活跃租约，独占创建 acceptance.claim，随后在内存生成三套凭据。没有账号、存档、计时或服务器参数跨轮复用。禁止 -O。自动化只操作可见游戏控件，普通浏览器与服务实际往返，HTTP 探测只用于核查状态、权限与幂等。浏览器在三人均在线后开始计时，B 和 C 只提供在线证据。主机和浏览器每一段都要满足 [S6 口径](../s6/activity.py)，另由 [三端复算](timing.py) 核对两名同伴的同文档连续采样，刷新、断流和离线准备不计入。

运行期间以日志中的新目录为 EVIDENCE，使用绝对路径。阶段异常时，脚本会写 paused、waiting for diagnosis 并暂停计时。仅在证明问题限于验收操作、游戏进程和三份登录均连续、已完成操作可以安全复核时，才可在事件指定的 resume-N 文件写入该阶段名，重新载入该阶段脚本。不得借此重开浏览器、修改存档或跳过断言。身份变化、计时证据缺失、未知提交或无法安全重试时终止本轮。等形成首批击杀后可用 snapshot.py 做只读复核。任何失败都保留目录、事件和已落库的进度。若失败发生在角色下线前，先用本轮 control 核对并停止该安装，再从已关闭恢复副本建立全新 REC。不得移除认领文件、复用账号、合并时长或把其他任务的用户数据当样本。计时完成后程序独立重启 Go 和 PG，通过两端 PID、租约、旧 Cookie、三端重登、逐笔账目和权限核对才会写 complete.json。

## 再核对与回退

```sh
.venv/bin/python -B server/acceptance/s8e/review.py "${EVIDENCE:?}" "$REC/var/s1/candidate/restored.json"
.venv/bin/python -B server/acceptance/s8e/snapshot.py "$REC" "$EVIDENCE"
```

review.py 离线读取浏览器证据，验证时钟、登录、重启顺序、旧身份、钱包、银行和第三人未获收益。snapshot.py 只查询已核对系统标识的恢复库，用同一个只读可重复读事务核算三人资产和分配。若当前安装已没有游戏进程，先确认数据库状态，必要时只对本轮恢复根执行 `./control db-start`。

完成长测后，先确认 complete.json、三端下线及零租约。在本轮 REC 根关闭手动应用和库，仅拉起数据库。只做一次 backup 和一次 restore，记录归档名和返回路径 RESTORED2。按前述 recover.py 建立另一个新的 REC2。以下比对要求两个库都在运行、两个游戏进程都关闭。不要把 REC2 当作全新长测起点。出现差额时保留所有副本，先查明差异。

```sh
# 从工作树根执行，先逐项核对隔离目录和来源
(cd "${REC:?}" && ./control stop && ./control db-start)
(cd "$REC" && ./control backup)
(cd "$REC" && ./control restore "${ARCHIVE:?}")
REC2=$(.venv/bin/python -B server/acceptance/s8e/recover.py "${PACKAGE:?}" "${RESTORED2:?}") || exit 1
(cd "${REC2:?}" && ./control db-start)
.venv/bin/python -B server/acceptance/s8e/snapshot.py "$REC2" "${EVIDENCE:?}"
.venv/bin/python -B server/acceptance/s8e/compare.py "$REC" "$REC2" "$EVIDENCE"
.venv/bin/python -B server/acceptance/s8e/covered.py "$EVIDENCE"
# 先比对成功，再做再备份。两边均为本次临时恢复副本
(cd "$REC2" && ./control backup && ./control stop)
(cd "$REC" && ./control stop)
```

compare.py 在两个独立系统标识的数据库内按表逐行做 SHA-256 并按排序聚合，同时比较每表行数和序列。检查源端最近两项操作确为本归档备份、恢复成功，副本最后一项为同一次备份的待完成记录。只在只读查询内将源端审计投影到快照时点，去掉后续恢复记录、请求和对应的自增步，核对备份完成前的待完成状态。序列不比较 PostgreSQL 内部 WAL 预留计数。没有对原库执行回写。

## 浏览器与离线检查细节

- S7-E 先执行零初值的合格双人击杀与成交。C 隔图无收益，检查交易、队伍及公会隐私。A、B 执行 S6 成长和旅行。C 独立到 130 时，A 单走 130，其余原版路线保留双人同行。新手礼包按共享击杀和交易后的实际余额再加 1000，已有任务 357 时跳过缺料断言。
- S6 每 900 ms 采样。A 单一登录，连续两点均在线、同文档、同身份且本人位置、地图、入图代次、资产版本或可信点击改变才计时。主机及浏览器间隔各不超过 2 秒且取较小值。另要求 B、C 分别在最近 2 秒内有就绪样本，并排除同伴断档、重载、断流、诊断和重启。保留 S6 的两种合成、回执恢复、商店补给和技能边界。末段在 025、014 和 002 交替进行有经验收益的实战。净活跃达到 7200 秒后不再发起练级，完成当前操作并回城会合。
- routes.check() 在启动前读取发布的地图、原始 21 点和新增 81 点，确认位置、落层、任务地点与 7 个讨伐锚点。此检查不表示 102 点全部实战。角色入场后按读屏核对 23 项任务与三个模板各 9 技。A 必做原七任务和通用八技。自然达到 21 级且尚余三分钟以上时，尝试 052 的 201，余额足够时学习破阵斩，最多在牛牛龟处收集 12 次。三枚结晶才交付，未满足等级、时间或掉落条件均不延长时限。不得注入高等级角色。
- 最终检查 duration.json、activity.jsonl、peers.jsonl、events.jsonl、before/after、ledger-before/after、kills-before/after、report.json 和 verified.json。重复验证仅需执行 verify.verify(folder, accounting)，无须登录或启动服务。独立短测用 `.venv/bin/python -B -m unittest discover -s server/acceptance/s8e -p 'test_*.py'`。

离线检查不能替代真实长测。使用隔离恢复的默认规则，保持独立三账号与空白角色，勿在 Python -O 下运行。
