# T994 · 抢夺术主人三证据纯意图

基线 `948a7d8c`，隔离分支 `codex/t994-owner-snatcher-intent`。依据当前 README / ARCHITECTURE / CONTRACTS 索引、T991 报告与 source.json，以及现有 Fireball 纯意图语义。祖先与本仓库相关目录索引未发现适用 AGENTS.md。本任务只实现纯观察器及离线测试，不接会话、正常页面、真实发送或当前配置许可。

新增 `gateway/owner_snatcher_intent.py`：

- `OwnerSnatcher(request_id, target, before_mp, barrier, *, profile, before_hp, max_hp)`，显式七级 profile，无默认等级。profile 由 T992 的严格 `validated_profile` 验证并冻结；目标、请求 ID、MP、序号沿 Fireball。HP 前像严格整数 `0 <= before_hp <= max_hp <= 65535` 且 max_hp 正数；当前存活条件由会话控制。
- `observe_owner_stats(values, seq, *, hp_packet=False)` 保留相邻 MP 精确扣费观察。只有严格布尔 `hp_packet=True` 且 values 恰为 `{10: u16}` 才记录 HP；普通 BC 即使含 HP 也不是 HP 第三证。第一次合格 BD 的绝对值保存在 `hp_after`，后续 HP 不改它，仍正常处理后续 MP。HP 不与冻结 max_hp 比较，也不按 damage 推算，以允许窗口内其他权威变化。
- `observe_alarm` 只接受当前 owner3/skill5/monster4/id 匹配的成功伤害证据；名义 damage 允许 0。相同成功重复幂等，pending 时不同 damage 冲突并保留第一份。非匹配消息不读伤害。2..8 只与已观察 MP 扣费或成功 99 冲突；单独自然 HP 包不构成冲突。0/14/9/其他未知保留 raw_result 并 unconfirmed，失败尾不读、不退款。
- 三项 MP + success99 + 独立 HP 包任意顺序齐全才 confirmed；缺任一项保持 pending，关闭窗口后 unconfirmed。所有观察通道共享严格 RX 水位，旧输入忽略、新坏输入原子失败、终态锁存。同代死亡可先到但不是成功/取消；移除、换代、超时与恢复由会话 finish。
- public 使用 `kind=owner_snatcher, skill=5`，保留 Fireball 常用字段，新增 `hp_observed`、有证据时的 `hp_after`、`expected.hp/max_hp`。返回深复制。HP 仅表示写后窗口内真实绝对同步事实，不能证明因果回血；damage 不等于主人净增长。模块不写任何主人或怪物 HP，不推测经济收益或退款。

会话接线约定经 root 确认：生产 BD03/index10 专用路径先调用 `observe_owner_snatcher_hp(value)`，映射本模块 `hp_packet=True`；同 RX 的普通 stats 后调会因重复水位忽略，之后独立 MP RX 正常处理。BC 不标记 HP 第三证。当前 epoch/world/目标归属、身份连续性、写屏障、共享锁/CD、唯一伤害投影仍属 root。

## 验证

T992 依赖提交 `8a027f6bba9ad6e682fc53ff1db2c6d3b2ed7aef` 中的 `owner_snatcher_profiles.py` 与 `owner_snatcher_codec.py` 只复制到本工作树 `var/t994/dependencies/` 做只读候选测试，不包含在本提交。合并 T992 后可直接运行专项。

```sh
PYTHONPATH="$PWD/var/t994/dependencies" python3 -B -m unittest discover -s tests/unit -p test_owner_snatcher_intent.py -v
python3 -B -m unittest discover -s tests/unit -p test_fireball_intent.py -q
git diff --check
```

新专项 **24 项通过**，既有 Fireball **24 项通过**。新专项包含六种三证顺序、所有缺证排列、七级成本和 codec→intent、damage0/u16边界、满 HP 同值及封顶/下降/0/超过旧上限、BC不可替代、重复 HP 与随后 MP、自然 MP 恢复与错误累计扣费、同代死亡全排列、移除关闭、所有256结果类别、自然HP后拒绝、重复不同damage冲突、全通道旧序与畸形输入原子性、终态锁存、输入输出隔离和无本地收益推断。日志在独占 `var/t994/intent-tests.log`。

没有网络、SQL、账号/凭据、Chrome、公共缓存、现有主库、会话或 UI 修改；没有创建子代理。离线通过不代表实服施放、真实正向回血、持久化或 Windows 表现已验。
