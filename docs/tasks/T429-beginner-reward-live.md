# T429 新角色首次奖励、真实移动和独立重登驱动

仅新增工具、离线测试及本文；基线832b087。root唯一实服操作人，子任务不登录、不访问18800、不读凭据或真实journal、不用SQL/网络/进程控制、不写主库缓存。旧slot1已领角色永不操作。T419-reentry-02报告SHA `9c48923366ae598a9cf2f93977d96e61df1370e7dc97d761f1b46a8e64b51c9d`固定现有slot2/name1707120702/type0的lv6/free24、stats、GP12000/SP5及空资产；本次重新完整核验，旧两角色完整02保持。

每次仅一会话；400秒/5000检查，异常另35秒/8检查同属正常退出。root fresh PID/cwd/loaded commit、HEAD/source digest、当前offline/close及已审核asset manifest前置；运行时记录全部实际HTTP静态body SHA、正常页面截图、public前后态、菜单/收据、移动服务器75与计数。没有私有journal路径API，也不将summary当独立耐久字节证明，报告明确`durable_bytes_verified=false`。root另行只读角色journal，严格validator与完整public逐项对照并归档，才完成耐久证据验收。

`--mode grant`：正常选角入口只选2，验证T419保存。先截图当前正常地图，并验证8个新原始怪物atlas实际HTTP加载，资源1/2/3/4/5/204/205/206不要求同时可见。复用T415当前地图nav/collision与已修own-HTTP-pending PLAN，最多32次、每段不超过6格；已验证部署位置(134,151)仅作探索锚点，规划其10格内可通行点，发现实际kind5/resource383后绑定实际id/cell。NPC不见、移动未知、健康/资产变化停止；不攻击/拾取/施法/加点。当前真实NPC近距离与双方motion端点均确认后，只正常open一次，原A7 choice2预览→取消零发送→再次预览→UI确认一次。非零余额保持，实际057完整public和对应postcondition `visible_targets_match`、物品数量/12槽、六个真实随机宠物记录均核验，再正常跨服关闭。随机等级/属性不预测，原版配置level仅生成参数。

`--mode reentry`：独立fresh启动，必须提供成功grant报告及SHA；只login/select/logout。核实际新reentry收据、原destination不可变、所选全部资产/GP/SP/成长stats保存。跨会话不将pet record hash当永久身份，保存真实原记录但比较全部可见宠物字段；不推测动态entity/generation。未动背包8326沿T252原证据应为10800秒；其他时效原值比较，差异停止，不声称通用时效规则/SQL/崩溃耐久/复活点已验。

运行模板（仅root集成审查、fresh核验和冻结后；不是已执行）：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_beginner_reward.py \
  --mode grant --exclusive-root-lease \
  --source-commit <FULL_HEAD> --source-digest <PRINTED_DIGEST> \
  --loaded-gateway-commit <FRESH_LOADED_FULL_HEAD> \
  --gateway-owner-pid <FRESH_PID> --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch <FRESH> --expected-close-epoch <CONNECTION_EPOCH> \
  --expected-zone-connections <0_OR_1_OR_2> --output var/t429-grant-01
# 独立重登替换mode/output，加 --grant-report var/t429-grant-01/report.json
# --grant-report-sha256 <EXACT_SHA>；重新填fresh运行参数，不能重用旧offline。
```

fresh进程没有last_close时用`--fresh-start --expected-zone-connections 0`，省略close epoch。跨服关闭last_close是原连接epoch，offline比其大2；单区大1。任何业务未知禁止重跑grant，保留失败原报告，仅关闭本次已证明归属连接；已有close意图不重复。普通页面未伪造世界状态或业务事件。

离线验证使用主库venv、只本任务源码与系统临时文件。完成后交root复核再实服执行；本任务不宣称实服通过。里程碑root确认停用、验收及集成/补丁等价，归档必要var产物后清理工作树与临时分支，保护活跃/未集成果、main和当前主分支；不推送。

离线交付结果：新增14项全部通过；合并T419/T415/跨服关闭共47项通过（0.204秒），11个内联页面只读JS表达式经Node语法检查。help/source digest通过。未运行浏览器、网关或实服。初轮2个测试失败来自重复helper import的异常类区别与macOS临时目录symlink，均修夹具后通过，未降低生产拒绝条件。必要原始报告由root实际运行时留档，本树没有var产物。

## root 首次实服失败与点击修复

3cc7525/loaded777ad87 的grant01：epoch67入130/(68,135)，T419全部所选前态一致、8个新增怪物atlas实际加载、正常截图已root查看；第一次点击等待MOVE超时，只有login/select/logout，零MOVE/零A6/零奖励。offline68/close67完整，原报告和console在var/t429-grant-01，不能视为奖励通过。静态独审T430确认原PLAN未排除NPC/monster/drop或DOM遮挡；具体点击截获对象因原报告未记录尚不能确认。

驱动在原PLAN之外只读选择当前空地：按现有pickAt命中区域筛选、DOM elementFromPoint为canvas、坐标反算同格；受挡时选择原路径较短段，最长仍6格。正常pointerup发送，HTTP阶段仍用原PLAN独立重验，不绕过生产选择逻辑。NPC面板延后到靠近时正常打开；实际pointerup另记录选择对象与状态，失败不补发。新增Node测试直接调用生产NPC/怪物pickAt作为选择是否被截获的独立判据，覆盖实体/掉落/DOM遮挡、缩放坐标和own-pending。

主验收：d94d290 grant02与独立reentry01真实通过，10段72/75、唯一383choice2、057完整后态和正常关闭，GP/SP及资产重登保存；root独立journal字节/严格schema/两阶段完整public一致，旧journal未变。原grant01失败保留。证据与边界见../evidence/t429-grant-02/README.md。T429工作树/分支已核干净、完整补丁等价、无独有var，bundle验证后清理；没有推送。
