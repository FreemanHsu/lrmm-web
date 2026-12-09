# T992 · 抢夺术离线原语与固定配置检查器

基线 `948a7d8c`；分支 `codex/t992-owner-snatcher-primitives`。本任务仅实现候选、协议原语、固定配置检查器及离线测试，交付待 root 主审。已读祖先与树内 AGENTS（祖先 `/Users/jun/.codex/AGENTS.md` 为空，树内无文件）、README、ARCHITECTURE、CONTRACTS 当前索引、FEATURES 技能队列及 T991 report/source/probe。未运行原研究 probe、读取凭据或当前账号配置、执行网络/SQL/游戏/Chrome/进程控制；未改公共 session/UI、主库或共享缓存。

## 接口与边界

- `gateway/owner_snatcher_profiles.py`：`profile(level)` 必须显式等级，严格 int1..7，否则 None；`validated_profile(value)` 要求精确 dict 字段/类型/值，返回新候选，否则 ValueError。字段为 skill5、level、target=monster、mp_cost、max_distance8、duration_ms0、cooldown_ms。七级 MP20/30/40/50/60/70/80、CD5500/5500/5000/5000/4500/4500/4000，均从 T991 原 Data 字节核对。无默认等级、无 verified provider，`CURRENT_CONFIGURATION_VERIFIED=False`。
- `gateway/owner_snatcher_codec.py`：`owner_snatcher_request(monster_id)` 严格 int0..1023，返回11B `98 03 05 04 id:u16LE 00 00 00 00 00`。尾零仅是 kind4 忽略私有身份的规范策略，不声称原 EXE 尾必零。
- `owner_snatcher_damage_alarm(packet, current_profile)` 必须传入完整严格 skill5 候选。复用原 `skill_alarm` 的8B/opcode/kind/skill结构校验，只在 owner3/monster4/skill5/result1 时新增 `damage:u16`；其它合法99保持原五字段，不读取/暴露尾。支持 bytes/bytearray，遵循共享解析器既有输入规则，不保留可变输入。没有修改 generic decoder。
- `damage` 是名义目标伤害，包括0，不是金币、物品或主人实际回血，也不保证等于竞态下目标HP净差。解码不证明当前学会/部署许可、请求归属、水位、目标同代或确认完成，不修改世界。主人实际HP只由权威更新证明；没有45效果或本地持续计时。
- `tools/check_owner_snatcher_configuration.py` 的 `contract()/matches()/main()` 沿既有固定查询工具方式；原 source SHA256 固定 `3b65e25694770ad55df70417187cae18ff42bc820ffa3db555c473095ef41ac1`。SQL只取该归档 deployment_query，传给 `owned_console_query.run_fixed_query` 的单项 allowed_queries。无任意SQL参数。结果要求有序7×25个严格 int、逐值相等；拒绝 bool/float/string/null、缺少/重复/额外/乱序、所有配置漂移。LIMIT8、COUNT1/1/7与mask精确比较保持原合同。
- root 后续独占运行 CLI 仍须显式 setup-doc/output/expected-epoch，前后正常 offline、console logout、源文件hash稳定和结果全同才写 complete。输出只准 repo var 下的新路径。该输出只说明当前DB配置，不授予 runtime/fresh已学/实服许可。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p 'test_owner_snatcher_primitives.py' -v`：11 tests PASS。覆盖七级原始16B Data/SHA/偏移；严格候选形状和独立副本；全部1024个请求ID；七级×边界ID×u16伤害边界；全部255个非成功结果码的尾保持不透明；合法其它skill/caster/target组合；坏包长度/opcode/kind/skill/类型；显式上下文拒绝；配置175个位置各自的值/类型漂移；缺少/重复/额外/乱序及归档SHA变化拒绝。CLI调用只用 mock，核唯一固定查询、logout门、前后offline检查及报告，不读取凭据、查询网关、启动子进程或联网。

首次运行10项通过、1项因沙箱不能创建指定worktree的 `var/t992` 而失败；按既定工作树授权升权重跑后11项全通过。测试临时报告仅在独占 `var/t992` 内产生并由 TemporaryDirectory 清理。

兼容检查：`test_fireball_codec.py` 8 tests PASS；`test_owner_bind_profiles.py` 3 tests PASS。`git diff --check` 通过。以上均为有限离线/合成测试，不是新的配置检查或实服证据。

## 待 root 工作

独立当前配置核验、verified provider、共享锁/冷却/唯一fresh已学/最终write guard、请求与99/MP/主人HP归属、一次性同代怪HP投影、正常UI及真实验收由后续集成负责。本任务不接公共接口，不重放学习/分点/首次施放，不推导伤害公式或补HP，不开放其他技能/目标。
