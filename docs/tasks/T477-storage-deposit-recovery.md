# T477 普通5904单次存入部分结果恢复

离线 driver 交付，**尚未执行实服**。只新增本任务四文件；不修改生产接口、不重跑 T471 已确认两笔。T476 已限定切点与验证范围，本任务不扩展原版研究。

## 唯一交付闭环

root 先保存最新完整正常 close/offline 证明并正常停掉原自有网关，再独占运行进程内 StandaloneBridge。固定 slot2/1707120702、057/[75,92]，fresh66/68/宠物/技能/任务完整资产对比 T471+T47401；MP 可自然增长，不沿用旧 T452 位置或满MP条件。等待实际 NPC84 出现有明确超时，再检查原 near16 位置证明；不移动。

第一次明确08读取必须仍为已开通40/40格、物品/宠物空、stored_gold4200000000。唯一新UUID意图将普通5904 bag3×1存入。真实 production F8处理完成、目标唯一新增且85来源证据未到时，保存脱敏切点，abort自有zone并立即raise，阻止缓冲下一帧归约。身份/上下文/待处理对象/发送屏障必须全部匹配；未命中、85先到、已confirmed、拒绝或身份失去均停止，不重试。

production 自动同角色重新入图；新完整66/68后明确第二次08和唯一目标详情action3，核唯一5904在服务器选择的仓库槽、袋无、其余所选资产/GP/容量/库宠/库金不变。旧单证receipt保持unconfirmed/prior_session，原request/epoch/session/generation/target/flags不倒填，新pending/requests为空。3.2秒后再次核全闭环和无重发，正常下线，**最终物品留库，不自动取回或补偿**。

## 预算、证据与运行边界

生命周期在第一个await前消费唯一经济attempt。真实GameClient发送guard按F7子命令计数：08目录2次、action3详情1次、action1存入1次；action2取回、购买及其他受守卫动作零次。最终须与完成trace匹配（总F7=4，不错误要求F7=1）；两次69入图。读请求也在await前计预算，不重试失败读取。原两个confirmed request_id被禁止复用。

复用 T439/T452生命周期、正常退出、保护角色02全记录及T471 public/stable/npc/flow。四份实际报告/主验固定SHA；可执行production及递归导入helper与四文件提交字节锁定。不会调用旧helper的宽泛历史缓存hash链。运行时接受root最新完整正常close/offline SHA及对应epoch（>=104），不硬锁104。import/help/digest/preflight不会初始化Bridge、读取账号、持久registry或联网；实服入口才读epoch registry。

证据保存新建var/t477-*的report.json、cut.json、events.ndjson。只保留公开所选资产和仓库状态，不保存raw auth/wire。失败同样正常清理自有会话，保留失败stage和异常类别。结果证明仅是单侧已应用结果后的真实恢复和当前全资产，不声称原请求confirmed、服务端原子性、SQL耐久、崩溃恢复、真实浏览器或Windows对照。root lease/网关停止是明确证明输入，不是driver的进程检查；脚本只启动/结束自身ControlPath的四个SSH forward，ExitOnForwardFailure拒绝端口冲突。

## 离线与root运行

```
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_deposit_recovery_driver.py'
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_deposit_recovery.sh --help
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_deposit_recovery.sh --print-source-digest
```

root验收集成后在主库重新获取source-commit/digest；latest-offline为root保存的原网关完整正常下线状态，实际替换全部占位值：

```
LRMM_PYTHON=.venv/bin/python sh scripts/check_storage_deposit_recovery.sh \
  --exclusive-root-lease --allow-one-real-deposit --gateway-stopped \
  --source-commit FULL_COMMIT --source-digest SOURCE_DIGEST \
  --offline-state var/latest-offline.json --offline-state-sha256 OFFLINE_SHA \
  --expected-offline-epoch LATEST_OFFLINE --expected-close-epoch LATEST_CLOSE \
  --output var/t477-deposit-01 --timeout 45
```

没有实服执行权限的子agent仅运行离线检查。成果交付后停写保留worktree，待root里程碑验收集成、补丁等价及独有产物归档核查后统一清理；无子agent自行删除。

## 离线验证结果

- 29项driver专项通过：真实Connection守卫及production F8/85归约、缓冲帧raise切断、服务器选槽、源先到/拒绝/已确认/非目标资产变化/身份替换、发送取消、一次性attempt、证据写盘异常、无切点禁止重连、仅允许一次受控恢复、完整68/明确目录与详情后旧receipt及旧timer隔离、当前双域资产与最终预算、无网help/digest/参数拒绝和shell不启动SSH。
- 相关production现有45项通过：storage_integration 11、storage_item_session 15、storage_transfer 19。help、digest、shell语法及diff空白检查通过。
- 首轮专项失败来自synthetic重入fixture漏重置shop生命周期；第二轮来自合成详情包漏record正文，均已修正fixture，不改变production。T471 public()固定retry0，因此本driver显式核恢复identity/retry并复用资产验证器，未把真实retry伪造为0。
- 上述均离线合成/源码验证，**不是实服恢复已通过**。最终由root使用最新完整close/offline输入执行一次；任何非预期结果保留失败证据，停止业务，物品位置以当时实际报告为准。
