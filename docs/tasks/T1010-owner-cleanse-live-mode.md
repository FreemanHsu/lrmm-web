# T1010 · 已学25lv3有限 live 模式

基线 `a68ddf2b07bfe60bcf4909762910b12a6572918c`；在已有 `tests/browser/test_self_effect_family_live.py` 增加显式 dispatcher 和净化 helper，原 default/existing/speed/haste 的全部函数／类 AST 保持不变。只改该 driver、新专项测试、本文与独占 `var/t1010`。没有修改公共 session/UI；root 的 timestamp 修订由 root 集成。本任务没有网络、SQL、config／凭据读取、当前网关、Chrome、账号或真实施放操作。

## 固定 root 命令

```sh
python3 -B tests/browser/test_self_effect_family_live.py --owner-cleanse --cleanse-target self --execute --gateway-pid CURRENT_PID --output var/t1007-cleanse-actual01
```

`CURRENT_PID` 由 root 替换为当前已核网关 PID；参数只是显式 attestation，不自动查进程或授予操作权。目标必须显式为 `self|pet0|pet1|pet2`；输出必须是 root 的直接 `var/t1007-cleanse-actual` 加非空 ASCII 数字，fresh 目录 `mkdir(exist_ok=False)`，不得复用旧 actual。示例 `01` 不表示该目录仍可用。其它模式标志不接受组合。

离线入口：`python3 -B tests/browser/test_self_effect_family_live.py --owner-cleanse --cleanse-target self --self-check`；`--owner-cleanse --help` 和 import 均不加载 Playwright、不联网。self-check 不接受 execute/PID/output。

## 有限流程与停止

正常已存在 slot0/arlen1707/type0/lv200，fresh 完整8宠 `PET19_ROSTER`，唯一25lv3/allocated63；当前精确 capability 为60MP、8格、duration0、5000ms。fresh 所有资产作为当前基线，历史625仅离线夹具，不作授权。既有 prepared9 comparator 要求其当前9lv1/allocated5、普通8593及最低GP/SP等原前置；它只作全资产比较，绝不调用9或回城／学习路径。

固定600s（包括正常进入准备），零移动。本人和目标必须当前同图、权威静止、同代且8格；目标宠variant0存活、stats_current、generation/resource/活动槽一致，无fallback。完整当前主人66/45效果表必要；已知主人10只阻塞self，自宠效果前像始终unknown，不借主人66。

只正常I打开面板、F1预览、取消零POST，然后一次确认；HTTP body由OwnedSession精确guard核对 `{epoch,request_id,expected:{skill:25,level:3,mp},target:{kind,id,generation,resource}}`。target id始终主人entity，self kind3/generation0/resource0；自宠kind0..2及当前generation/resource。私有UID/character slot只由公共socket sender持有。无回城、学习、SP分配、药物、攻击、移动、人工造毒、重试或resync。

前置不足记 `stopped_precondition` 并正常退出，进程返回1；施放后不明、缺证、unknown、资产差异保留失败和现场并退出，不重发。真实confirmed或合法rejected都允许正常硬刷新零POST与正常logout收束；正常退出、无guard/browser错误、源码指纹稳定均必要，否则不返回成功。重复logout不尝试。独立observer／SQL与任何保存验收由root另安排，不在模式内自动重复登录。

## 证据与资产

正常25不要求45开始。原99严格8B、当前epoch/主人caster/25/所选kind/entity唯一匹配，尾opaque并沿既有helper脱敏；主人BD03/11必须出现相邻精确60扣费，BC只更新MP链且不能冒充BD扣费。所有额外MP下降拒绝。HTTP唯一与当前zone:send:152恰好+1、全部其它业务计数不变共同核验，不能凭收据单独通过。

收据MP+99仅确认消费；无毒可消费，不能宣称解毒。45精确原skill/effect结束另列，25:10不算毒；只有原8/15前像精确交集可记观察，9不推断清除。自然到期仍可能，因果固定false。自宠effects_complete固定False。confirmed后45可以追加，硬刷新及退出前复核固定身份／expected／started_ms／消费证据保持、结束集合不倒退。owner_effect9字段仅观察主人，明确不借为宠物前像。

复用 `owner_weaken_assets.check(prepared=True,skill=9,observation_limit_seconds=600)` 和当前 `PET19_ROSTER`。全部GP/SP、技能、物品、装备、宠身份及未识别字段保持精确；原限定定时器和同entry自然HP/MP增加沿原分类。唯一允许自动审定的root-review项是主人施放MP，需当前25confirmed的独立BD60MP完整链首尾对应。其它vital下降、跨entry活动宠回退／未知变化、任何保护资产差异立即stop并供root审，不放宽旧守卫。

复用OwnedSession截图、精确请求guard、源码指纹、正常关闭；`CLEANSE_EXTRA`包含新专项测试与依赖证据。最终packets.ndjson复用现 `test_pet_target_live.read_rows`，保留整个本段安全脱敏RX（包括fresh66/67、BC/BD、45/99及其它既有日志），不缩成四种原包。所有98与send均排除；proof读取前另严格校验99，避免既有safe_rows静默跳过畸形99。出错后最终归档仍沿既有安全read_rows，不输出私有原包。

## 离线验证

专项覆盖四目标／fresh全部门、owner10仅self、宠未知前像、无45消费、8/15精确结束与9保留、25:10非毒、confirmed后追加及timestamp不可变、合法拒绝／0/9/14未知停止、唯一99/错代/错目标/缺证、BD精确扣费与BC非替代、自然回MP链、全资产与宠回退守卫、600s/HTTP/wire预算、完整capture与98排除、正常UI模拟一次确认/取消/刷新，以及main正常/失败均关闭无重发。全部是历史合成／mock，无真实Chrome或服务端。

首轮17项通过；补退出测试第二轮19项中2个subtest失败，原因是测试临时目录 `/var` symlink未resolve导致严格输出父目录守卫拒绝；只修测试夹具root规范化，未放宽driver。原失败完整保存 `var/t1010/tests-attempt02.log`。最初沙箱写入拒绝及已授权worktree写入升级另记 `initial-write-failure.log`。最终结果、原函数AST逐项清单与相邻旧driver回归记录见该目录日志；不把离线通过当真实施放／实际解毒／保存或Windows证据。

最终专项19项通过（`tests-final.log`）；显式self-check同19项通过（`self-check.log`）；相邻原driver41项通过（`existing-drivers.log`）。全部30个原函数／类AST相同（`ast-comparison.json`），`git diff --check`通过。
