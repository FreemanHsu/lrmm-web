# T752 · 火球与昏迷十一等级的共享后端

状态离线实现完成、待root验收，基线3dcebd9（生产8678c85）。独立codex/t752-target-skill-family-backend，树/Users/jun/.codex/worktrees/t752/lrmm-web。目标是同一批支持原8lv1..5与4lv1..6，保留现有两个API/共享目标/锁/恢复语义，不给最高级角色伪选低等级。

必读CURRENT、CONTRACTS、T749研究及source.json、root新evidence/t752-target-skill-family-config-01.json（实际11行全等，console退出）；既有fireball/monster_stun profiles,intent,session与skill_cast/skill_packet_capture/monster观察模块及专项。T728/T742旧最高级实证复用，不重研目标射线/关系/原随机尾。新等级实服仍未验。

公共契约：两个现有capability key/endpoint/body不改；profile shape不添任意字段，每项只代表主人真实当前已学等级，保留skill,target,level,mp_cost,max_distance,cooldown_ms，stun额外duration_ms。profile(level)只认已核精确整数4:1..6/8:1..5，返回副本或None；可保留无参旧默认以兼容，但生产hook必须读取当前本人已学level，未知禁用，不fallback最高级。所有结果/MP/CD/capture冻结操作profile，升级/换代不得重新解释旧操作。纯类新增仅内部可选profile参数，旧固定默认可保留；HTTP不可传cost/profile或任意opcode。98仍无等级；45观察保持complete:false，99火球damage仅当前有效8/1..5/result1，其他尾仍脱敏。原三个最高级不改玩法或本地算伤害。

独占gateway/fireball_profiles.py,monster_stun_profiles.py,fireball_intent.py,monster_stun_intent.py,fireball_session.py,monster_stun_session.py,skill_cast.py,skill_packet_capture.py,monster_skill_observations.py（先核实际名字）；standalone.py只允许两个内部profile hook和必须的capture接线，先报告改点。相关tests/unit可改/新增，本任务单；禁止web、tools、缓存、总文档与其它会话重构。root协调公共接口/正常页，T753只改两个UI，T754只原资源/独立表现，不越界。

测试重点：11级MP下限/相邻扣费/CD精确非单调表；实际已学级/profile不匹配、bool/未知/少字段、写锁等待等级变更、跨级旧99/MP/45和恢复历史、伤害尾capture保密、原最高级全专项。跑有意义的相关回归，不自行全默认/联网。只离线，无API/SQL/Chrome/账号/配置/服务/共享缓存/旧资料写入。新树缺config/cache正常，不复制秘密。

交付单提交、精确测试命令/结果、修改接口说明/未验边界/独有var清单；只进入待root验收并停止树。root统一集成和实服操作，不把离线族覆盖宣称11级均实测。

## 离线实现交付 · 2026-12-09

状态：实现与专项完成，单提交待root验收；交付后停止工作树。基线3dcebd9，独立codex/t752-target-skill-family-backend。未进行任何网络/API/SQL/Chrome/账号/游戏/配置/服务/共享缓存操作，无全默认。

两个profile模块返回4lv1..6/8lv1..5精确六/七字段副本，严格拒绝bool、未知级、少字段/多字段和改价。引用当前十一行配置证据与SHA256；保留无参旧最高级以兼容纯类旧调用。Standalone仅改已报root并获同意的两个内部hook：完整当前skills内唯一严格skill记录查实际level，未知/不完整禁用。capability额外核对内部provider与当前已学级，避免测试override或配置误配开放另一等级。HTTP路径/body和两个capability key/shape不变，98字节无等级也无新字段。

两纯类只增加内部可选keyword profile；验证并隔离复制，冻结level/cost，MP仍按相邻权威扣费。会话冻结可信profile、完整技能前像及目标/资产前像，写锁内复核；结果/CD/damage事件/收据沿冻结级。等级/上下文变化按既有fail-closed关闭未决并恢复，不用新级解释旧99/MP。fireball damage/capture仅当前可信8lv1..5成功；45按skill4结束，观察complete永false且无本地timer。原最高级sender/共享锁/ID/恢复/怪物HP一次投影守卫保持。

新增test_target_skill_family.py共46项：11级精确MP下限/相邻扣费/CD表与0/1/14结果、原98不变、完整唯一已学级、内部profile及HTTP边界、provider不匹配、真实Connection锁等待时升级、发送后跨级99/MP、低级capture脱敏及恢复历史/45不能补旧ACK。修改4个旧测试的最高级独占范围假设，保留原最高级测试及其断言。未修改web或root正常页。

最终相关回归命令：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest test_target_skill_family test_fireball_profile test_fireball_codec test_fireball_intent test_fireball_session test_fireball_integration test_monster_stun_intent test_monster_stun_session test_monster_skill_observations test_skill_packet_capture test_fireball_client test_monster_stun_client test_monster_stun_codec test_skill_cast test_pet_heal_session test_self_effect_session test_self_evasion_session test_selfheal_session test_standalone
```

结果593 tests / 9.443s / OK（含既有模块import进来的fixture测试，并非593个新增测试）；无跳过。git diff --check通过。新专项首轮43项中39个夹具错误是误用points而非allocated_sp；修正后43项通过。补三项capture/跨级恢复时一次capture夹具误用journal文件名，随后对齐既有transition-packets.ndjson；最终46项均包含在593通过结果内。没有由夹具失败推断产品问题、改原失败证据或新增实服验证。

未验：任何新低等级真实施放、拒绝/随机实际样本/未决断线、原动画及跨浏览器；不声称11级实服均验，也不调整原T728/T742有限结论。UI与资源由T753/T754及root负责。独有var清单为空；测试临时目录由fixtures自动清理；/tmp/t752-*.py、/tmp/test_target_skill_family.py、/tmp/t752-delivery.md仅本次写入辅助脚本/文本，全部实现与测试已在提交内，无必要独有证据。无进程/连接遗留。

## 根审追加：实时能力事件 · 2026-12-09

root在首提交2d33289冻结后发现正常SP升级只更新skills_state而能力只随snapshot同步的接线缺口，明确授权四处既有SSE事件追加两个可选字段。本次另交第二提交，不改写首提交。standalone仅在resync失效、4A/46、47、49既有skills_state内追加fireball_capability/monster_stun_capability，均由已更新状态上的内部能力view生成；complete false返回None；保留原事件类型、顺序、epoch及HTTP参数，无提前开放或本地等级推算。root负责web消费，本树未改UI。

新增test_target_skill_family_events.py九项真实dispatcher离线测试：4A/46两种入图顺序、完整前双能力禁用、两族不同等级、resync在phase前撤销能力/旧section忽略/新epoch重新屏障；4/8各自正常真实Connection写48与46/47两种回复顺序，47先应用权威技能行再发能力，46先到不预测等级；4/8各自49学习0级不开放、随后正常SP分配到1级实时开放。首轮9 tests /0.110s通过，无失败。

相关回归：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest test_target_skill_family_events test_target_skill_family test_skill_session test_skill_allocation_session test_skill_learning_session test_fireball_session test_monster_stun_session test_fireball_integration
```

结果369 tests /6.248s /OK，git diff --check通过；不是全默认。实服/UI仍待root，无网络/游戏或配置操作。无独有var，无进程/连接；/tmp/t752-events-edit.py、/tmp/test_target_skill_family_events.py、/tmp/t752-events-delivery.md仅写入辅助副本，正式测试和记录均在第二提交中。交付后停止工作树，待root验收。
