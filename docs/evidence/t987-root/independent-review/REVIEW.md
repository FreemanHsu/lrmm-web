# T989 有限独立只读审查

审查基线 HEAD `1267a6790ac2d4499ccb5f3a6b5d61b71eb6968c` + 当前未提交工作区。结论：两项需由 root 处置的具体边界缺口；其它列明项目有限通过。未改主库或资料、未调用网络/账号/SQL/实际配置/服务进程/Chrome，未新建驱动。只在本目录写探针及报告，Python禁用字节码并隔离 runtime/TMPDIR。检查仓库、gateway、tests/unit、相关docs路径及祖先未发现适用 AGENTS.md。已读 T987 任务与 T986 原合同。

## F1 · P2：当前报告格与旧目标不同的同格请求仍建立 pending

位置 `gateway/standalone.py:1022–1023`，共享后续 `:1033–1036`；原语义见 T986 合同“目标等当前格直接返回”。

精确可复现：令有效所选宠 `latest[3].cell=[10,10]`、`latest[3].target=[12,12]`，提交 `{epoch:1,actor:{slot:3,generation:当前代,target:[10,10]}}`。代码发送 `74 02 0a 0a`，生成 `pending.slots=[3], targets=[[10,10]]`。当前“同格不pending”测试只覆盖 cell 与旧 target 都相同；实现只比较旧 target。

原73/74若服务端当前格确实是该请求格，会直接返回而无75/76，因此该 pending 可能在5秒后强制重连。这里不推断运动经过时间能证明服务端当前格；已报告 cell 在移动中可能落后，所以离线探针只证明错误等待可产生，不能断言每次都必然静默。需明确同格本地无操作/已有运动串行政策，覆盖 cell!=旧target 场景，不以超时重发补救。此 changed 判定承自旧整队实现，本批新增73/74入口继承了该边界。

## F2 · P2：主人权威死亡状态不参与单成员73资格与最终写守卫

位置 `gateway/standalone.py:992–1001,1026` 及 `owner_plan_current:982–983`；死亡状态进入 `:640–642`。`_participants`验证owner motion generation，不验证owner hp/status；check_skill_idle/check_shop_idle仅确认其它操作是否pending，check_hero_revival_idle不等同于“当前活着”。

精确可复现：用实际 dispatcher 输入合法11B的主人 `6E status=1`，确认 `world.player.status=1,hp=0` 后调用 `/api/move-actor slot0`，仍发 `73 0e 0e`。另在 send_guarded 的最终guard前输入同一死亡包，guard仍返回真并写73。探针使用现有 synthetic fixture，其hero复活私有entry未完整初始化；真实6E路径明确也保留ready/phase，observe_hero_death只清pending/combat并记录死亡，不设置移动发送门禁。

宠物权威status1会投影为variant1，已被计划器拒绝；此缺口特指主人。原73服务端完整死亡/活动限制不在T986证据范围，不可声称服务器一定会移动死者；确定事实是网关明知owner死亡仍接受动作并发包，违反本轮预期的已死无发送。建议root在请求资格与最终同步write guard中验证owner当前生命状态，不能只依赖前端选择清除。此缺口在旧移动路径亦存在，新增单成员入口未补齐。

## 有限通过项目

- 73精确3B、74精确4B，宠slot减1映射，owner请求不带宠；单宠不带owner。原72部分actor列表仍拒绝。
- SelectedMovePlan保存完整有效roster tuple；最终guard调用plan.matches重验。实际probe改变未选中宠身份后，owner73亦被拒绝且无发送。variant1被排除，未知variant严格拒绝，不用HP/MP猜变体。
- `request_lock`共享；`send_motion_action → GameClient.send_guarded → Connection.send` 最终同步guard在实际 `Connection.lock` 内、frame/write之前，无中间await。选中入口不新建锁或旁路transport。本轮未另作真实Connection竞争探针，静态链+root已有锁测试边界不可混作本轮实测。
- pet_move独立command kind，不prepare owner target；76分支不observe owner proof。实际probe从motion_proof=False开始，匹配76可清选宠pending但仍不能授予owner proof/confirmed。
- pending仅包含实际改变目标的所选成员；其他slot的76不解除它。无回复定时器使phase=reconnecting、abort一次、无重发。发送后成员被撤下触发恢复而非留在online，既有selected测试覆盖。
- 旧代迟到的本地delayed delivery依靠epoch/client/world/zone/entry/generation/motion_revision检查丢弃。注意这不证明网络包中有代次：75/76原报文本来不带generation/request_id；不得把本地延迟隔离扩大宣称为任意已退役宠原始迟到76可识别。
- 单成员attack_stopped带actor (owner3/pet0..2)，后端不清全局combat.target；UI gameplay-ui.js:105仅删除该actor fighting，原无actor全队事件仍清全部。这里保留共享combat.target是保守策略，不证明所有实际攻击都已停止。

## 测试与证据边界

本轮独立执行：selected计划+session 30/30；owner motion delayed delivery 4/4；临时finite_probe 6/6。合计40项，通过意味着现有断言成立；finite_probe其中3项故意断言缺口当前可复现，不是修复通过。初版probe把6E长度误写10B，两项解析报错；已改合法11B后重跑，最终日志全通过。

- `selected-tests.log`：`python3 -B -m unittest discover -s tests/unit -p 'test_selected_move*.py' -v`
- `delivery-tests.log`：`PYTHONPATH=tests/unit python3 -B -m unittest test_owner_motion_delivery -v`
- `finite-probe.log` / `finite_probe.py`：6个有限合成场景，复用现有dispatcher fixture，不读实际配置、不接socket。
- `source-pins-before.json` / `source-pins-after.json`：SHA256覆盖实际审查源、测试与合同。审查起止全部相同，主要后端无漂移。

未执行实际服务器原程序、未验证真实路径阻挡或到达、未把现有owner72测试当作新增73/74实服验收。审查于本报告完成后停止；root后续修复不属于本报告pin的结论。
