# T1045 root 执行壳独立只读审查

2026-12-10。审查 `var/t1045_root_runner.py` 草稿、T1044复用合同及冻结的 T1039/T1033
认证壳、OwnedSession 和 T615 auth_progress。初审发现两处实质边界缺口及一处完整行
检查遗漏，root 已修改；修后复验正确。所审范围没有新的阻塞项。

最终审查源码 SHA256：
`5699e1fdc8bf96529735298b5d328385613fda294ddecd2083cfb774596b8dbf`。
该版本仍无 main/execute。后续 runtime/lease/PID/缓存/HTTP冻结与flow/SQL组合入口不在
本次已审范围，不能用本报告替代最终执行前核对。

本 agent 未修改主库或旧 T1043 树，未读取当前实服状态、凭据或实际包日志，未 HTTP、
SSH、SQL、浏览器或服务操作。所有动态检查为独占 tmp 中的合成状态、Fake Route/
Fake Base；复用真正 OwnedSession.guard 和原 auth_progress 函数，continue_ 只记布尔，
没有发出请求。初始与修后 root 草稿副本仅为审查证据，不是另一产品实现。

## 已识别并修复的缺口

1. **继承层拒绝后的本地 recovery 泄漏。** 原 Root.guard 先以 dispatch=True 调
   prewrite，装入 recovery/resync_stages，再进入 OwnedSession.guard 检查 origin、
   armed、source 等。原探针以 source 不同导致继承层 abort：0 requests、0 continue，
   但 recovery 已存在；随后对仍online旧源调用 state()，auth_progress 抛
   `Only requested old connection teardown allowed`，使精确 close 也无法取得状态。
   move 的 last_move/last_move_before 同样可能被一个最终没有分派的请求替换。

   root 改为 Dispatch 代理，只有进入真正 route.continue_ 才承认可能分派；此前任何
   拒绝在 finally 中回滚 recovery/resync_stages/last_move/last_move_before/closing。
   修后 source 拒绝 resync 无残留，下一 state 正常；unarmed、external、source 三种
   move 拒绝都保留此前真正动作的前像。continue_ 本身抛异常时仍保留一次请求和
   recovery，符合未知不撤销、不重放的边界。

2. **恢复 proof 未绑定最终 adopt 的快照。** 原 pre/post_resync boundary 只核
   latest_proof.accepted、相同epoch及非倒退event ID，随后 adopt(after) 再 exact(after)，
   后一项成为对新建context的自证。原探针已验证105/retry1/map017/port20167后，传入
   同epoch但retry2/map099/port20168的另一快照仍被接纳。

   root 新增 binding，在 adopt 前精确核 mode/epoch/retry/phase/ready/connected/
   entry_generation/transport/map/name/type/entity_id 等于被接受的 latest_state。
   修后上述漂移被拒绝，context保留旧104/attempt100，没有错误推进。

3. **日志 offset 未验证完整行。** 初版构造器和resync仅使用stat大小，遗漏T1039
   既有的offset前末字节换行检查。冻结在半行会让认证读取从JSON中段开始，影响后续
   证明与close；本次没有观察或声称实服日志已出现该情况。

   root 新增 complete_offset，用于初始和resync边界。空文件和完整行接受，半行拒绝；
   resync半行失败发生在分派前且其临时stage/recovery被回滚，0 requests。

## 已核关键路径

- Root.write预检保持无发送状态副作用；只到Root.guard实际分派层才准备动作归属。
  上述代理回滚再处理了继承层拒绝。Root与Owned两层均继续精确限制请求。
- handoff预检接受当前五字段候选；fresh dispatch新增规范未用UUID，服务器envelope
  再核精确六字段。合成规范UUID通过，非法UUID在continue前拒绝。普通open/select、
  旧任务action、其它业务不在PATHS；一个handoff路径后禁止移动且不能第二次交接。
- 初始auth继续使用冻结T1033 auth_boundary与T1039精确first-start inert通知过滤；
  两个源SHA均与常量相符，没有放宽至任意业务消息。此处为源码/指纹复核，未重新
  执行实际初始认证或把合成proof当真实认证。main后续必须通过固定load接入这些源。
- 四段合成门转移003→006→023→059→017经完整B0/B1、66/67/68/43/69和64/65计数、
  连续handoffs及角色entry门通过。public epoch100→104，而最初attempt一直为100；
  zone连接数1→5。第五个未审门拒绝。探针全部选B1分支，不声称实服四段都必有B1。
- 合成恢复以public104为新重连计数前像、以attempt100和5个zone构造期待旧关闭；
  state/auth_progress从实际合成last_close观察填入closes，再接纳105/retry1/单新zone，
  新context attempt=105。没有将期待origin_close直接当成已观测closes。
- 正常close使用public104→offline105，同时要求last_close.epoch=100且角色列表为
  login/manager+5zone；该正例通过。错误使用public104作为close attempt被拒绝。
  正例关闭完成后再次close无新请求；反例第一次已分派但证明失败后再次close被拒绝，
  请求数保持1。
- 有errors时move/login/handoff/resync全部拒绝，精确当前logout仍允许；一旦logout或
  cancel已记录，禁止任何第二次写。confirm_before/resync_before只核已拥有上下文、
  lease/error/stage，不推进角色/连接归属。

## 证据与可复用探针

全部位于 `/private/tmp/t1045-root-envelope-review`：

|文件|作用与结果|
|---|---|
|runner-initial.py / runner-after-fix.py|两版只读审查快照|
|probe.py|原6个边界场景，含原两处缺口与正向恢复/UUID|
|probe-first.log / probe-results-initial.json|原缺口完整结果，未覆盖|
|probe-after-fix.log / probe-results.json|同6场景修后结果；两缺口均按预期拒绝/回滚|
|probe-close.py|多Zone正确/错误attempt的2种close场景|
|probe-close-first.log / probe-close-after-fix.log|两轮close结果；最多一次请求保持|
|probe-boundaries.py|12个补充断言组，含3种offset子用例与4个逐门组|
|probe-boundaries-first.log / probe-boundaries-results.json|12组通过；整轮root源码SHA稳定|

复现（分别输出新日志，勿覆盖初始结果）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1045-root-envelope-review/probe.py
PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1045-root-envelope-review/probe-close.py
PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1045-root-envelope-review/probe-boundaries.py
```

依赖源复核：

- T1039-loading01 execution-script.py：`1df1d63020f73d96b9a3fb826205d3c38464fde23caa4091203ad490e9df4909`
- T1033-subset-actual03 execution-script.py：`2308a6d4beb4e3229ab90b0686ebad72c27a1d74bef3939085997635c2b76cc1`
- live_owned_session.py：`3cc129ce0fcbb5c39c17ed45f5b5dad55272168bca3fb0e6fe74f961845b22fd`
- T615 test_quest2_return_submit_live.py：`95325bd35a9b602a3ed21ee551f84232c6cacf890958c73fd4867767a02e7b51`
