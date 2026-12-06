# T209 · 生产召唤后端独立有限审查

2026-12-07。任务给定基线 `98181f2` 加冻结的 T205 四文件工作区；未调用 Git 核验或改动基线。已读 CURRENT、CONTRACTS 的当前授权/召唤合同、T202、T205，以及真实 session、dispatcher、OwnerPetSession、PetSummon、Connection 和相关动作入口。仅新增 `tests/unit/test_pet_summon_review.py` 和本报告；生产文件未改。交付仅待 root 验收，不代表部署或实服通过。

## 结论

本有限范围**未发现可复现的阻断缺陷**。新增 10 项独立边界测试通过；本轮另重跑 T205 会话 22 项、纯证据 33 项、主人宠物分发 12 项，共 **77 tests PASS，0 skipped**。没有为通过测试修改生产逻辑或复制假适配器。没有失败案例，因此没有已确认根因或必要修复补丁；此结论仅覆盖下面列出的源码路径与离线输入。

## 审查覆盖与依据

|检查|真实源码与本轮验证|
|---|---|
|共享门禁与 MRO|`StandaloneBridge.check_shop_idle` 调用 sibling 的 shop gate 再检查 summon pending；`PetSummonSession._pet_summon_other_idle` 的 `super()` 沿真实 MRO 到 ShopSession，避免自己的 reservation 把写锁 guard 拒绝。T205 实际 API 测试覆盖 move、attack、stop、ordinary/core pickup、inventory move/use/transfer、shop open/buy、NPC open/select、teleporter、self-heal、resync；反向 skill/shop/inventory/pickup/dialog/move/combat busy 拒绝。新增直接调用 send_move、move_inventory 两种、pickup_core、npc_action 两种亦拒绝；NPC/shop 本地 close 不清召唤 pending、不新增写入|
|严格 JSON 与来源同源|schema 显式六字段，安全整数 epoch、整数槽与 full `strict_equal`；实际公开扁平行与 lifecycle `_rows` 双重比对，原 record 再用于写锁复核。新增 origin.storage 的 bool、origin.slot 的 float、origin.raw_hash 篡改、stats 数组 bool、stats_current 的 int 全部零 write、零 receipt。T205 覆盖顶层 bool/float、同字节换代、converted origin 无顶层 record_hex、缺字段/多字段、body <4096 bytes|
|六坐标隔离|current 同时验证 epoch/client/world/zone/entry_generation/owner context identity，且调用 `_owner_pet_current()`；不依赖会随每包替换的生命周期对象 identity。T205 逐坐标测试 × drain return/error/cancel/timer，及写锁队列中逐坐标替换，旧回调只封存旧私有 receipt，不发布新世界或 abort 新连接|
|真正写入提交点|Connection.send 在锁内 guard 后同步 framing/write，再 await drain；session guard 最后才置 write_started。新增测试在锁等待时确认 false，真正 writer.write 内确认 true；write 同步 OSError 后只一次尝试、unconfirmed、恢复、不再次发送。T205 写前90/8F与源/目标/屏障变化均零写，不能被误认拒绝或成功|
|双证与终态先后|真实 wrapper 保留前后 PetLifecycle 实例，仅成功归约且 sequence/context 匹配才观察；8F 先变资产但 pending，BD 不替代完整 BC。T205 drain 中先 8F+BC 再 OSError，以及 confirmed 后 cancel 均不降级；90 经 pet_notice 仍可 rejected，rejected 后迟到8F仍更新权威资产并保守恢复，收据不翻转|
|phase/logout/transition 与新入图|在 epoch/world 变更或 owner invalidation 前封存。T205 测 logout、transition 与旧 timer；新增断言非 online 的 pet_operation 先于 phase、event epoch 与 operation epoch 一致、旧缓冲8F/BC不再更新资产。新增真实新66→所有初始sections→69重建，旧 cache清空、pet_operation=null；旧 finish/recovery/timer和旧请求不得写新世界|
|6E 归属|原 dispatcher 先核 owner id 与 active0..2，再真实 observe_state；session 保守 unconfirmed，不把6E交给pure.apply。新增主人其它active槽6E也终止当前召唤且先应用死亡投影；player6E及远端同kind6E不影响 pending。T205 覆盖本次目标6E|
|full68 不补确认|真实 on_packet 完整解析 inventory 后才应用 full barrier；pending 召唤封存并恢复。新增8F后 malformed68不改变world/receipt，随后合法full68保持目标stats_current=false、收据unconfirmed、ready=false；无第二次召唤发送。T205 覆盖无partial的full68与BC03不当证据|
|幂等、缓存与计时器|T205 源迁走后同ID原body仍返回结果，异body拒绝，256上限。新增真实 drain 阻塞时两份同ID并发请求只有一个write、均得到confirmed，修改返回副本不污染缓存；另验证前一confirmed操作的timer不能结束同entry下一pending操作，下一操作仍可由自己的8F/BC确认|

## 可复现离线检查

仓库根目录执行，均使用 `PYTHONDONTWRITEBYTECODE=1`：

```text
python3 -m unittest discover -s tests/unit -p test_pet_summon_review.py -v   # 10 PASS
python3 -m unittest discover -s tests/unit -p test_pet_summon_session.py -v  # 22 PASS
python3 -m unittest discover -s tests/unit -p test_pet_summon.py -v          # 33 PASS
python3 -m unittest discover -s tests/unit -p test_owner_pet_dispatch.py -v  # 12 PASS
```

新增审查测试只复用 T205 的真实完整 entry/Connection fixture，独立写断言；实际调用 StandaloneBridge → OwnerPetSession/PetLifecycle/PetSummon → GameClient.send_guarded/Connection.send，使用合成 map 和 mock writer/transport。没有把核心状态机镜像到测试、没有使用 FakeBridge 替代生产 dispatcher。Timer 由 fixture 收集 coroutine 并在明确边界手动执行，以避免真实等待；不是实网时序证明。上表重复引用同一用例，不额外累加计数。

## 审查工作树指纹

SHA256 为本轮实读结果，不从任务提供的 commit 推定：

|文件|SHA256|
|---|---|
|gateway/pet_summon_session.py|`a3706c451d4416dec51dd2ef41d719dc6f6329360a39e6cc1b688e6f1e76a957`|
|gateway/standalone.py|`da8a8f432ec76ffcd8f6fb7d940c25cf5be3a38f3969daba4dba84464f1d6546`|
|tests/unit/test_pet_summon_session.py|`b93fa1739db2f138990227ecec8397c21ab3141bbac5a2af8bef577c660639a3`|
|docs/tasks/T205-pet-summon-backend.md|`2ab3e39f6e815dd55ec960783081ba34f66cf506941080183e927b344d20841d`|
|tests/unit/test_pet_summon_review.py|`0049eea981c4db01d88c9f01d58338cf126a9cf2330ae60305f93e512ac72a79`|

## 未验证范围与保留边界

- 未联网、HTTP、SQL、Chrome、改配置、控制服务进程、构建或调用 Git；未使用真实宠物或宣称有真实操作权。没有验证真实8D成功、90拒绝、静默拒绝、断网恢复、原客户端交互或SQL保存。
- 未执行完整仓库测试与前端浏览器验收；前端由 root 持续修改，不能由此后端结论替代。运行进程是否加载冻结源码也未验证。
- run_session retry 的“封存→epoch/world更换”做源码审查，没有运行真实连接循环。测试中的旧上下文矩阵通过受控替换，不能证明所有 OS/socket 调度。
- API body大小本轮只复核正常fixture；未做HTTP解析层大小/恶意递归输入测试。guard 对 framing/write OSError 和已有异步超时/cancel有覆盖，未穷举任意 Python 内部异常。
- 没有跨epoch `pet_previous`，重登不能凭源消失/目标存在倒填confirmed，幂等只保证同entry。迟到8F在rejected后先更新真实容器再进入恢复；恢复冻结owner context后后续旧缓冲包会被丢弃，直到新66恢复权威投影。
- ordinary variant0/三装备槽准入不证明所有服务端等级、时效或地图条件；无线事务ID不能消除协议自身不可归因边界。真实样本只能由 root 在另外明确授权后验收。

本次子任务已停写，等待 root 验收。
