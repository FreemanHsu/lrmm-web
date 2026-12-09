# T1003 当前实现有限独立审查

**结论：已审范围未发现会错误放行旧预览、绕过主人静止条件或丢弃写后收据的行为阻塞项。** 当前实现符合上一轮约定的单次候选请求语义。存在一项交付遗漏风险：`web/owner-snatcher-ui.js` 不受 Git 跟踪；仅提交当前 diff 不会保存 UI 请求 schema 升级。

范围：只读当前 T1003 diff、实际 UI 文件、必要 writer/事件接口和专项测试；未重做原研究。审阅文件固定于 `implementation-source/`，11文件 SHA256 见 `implementation-source-hashes.json`。开始固定到探针执行结束逐文件复核无漂移，见 `implementation-drift.json`。本轮只在 `/private/tmp/t1003-exclusive` 写产物；没有网络、Chrome、SQL、账号、进程控制或产品文件写入。未复跑 root 正在做的整套测试，也不认领其结果。

## 已核实现链

- `standalone.py:626–658`：kind4新entry置 revision0；每个合法78和6E更新当前实体时递增，同值包也递增。坏值变None；MAX_SAFE_INTEGER递增到MAX+1，5门立即拒绝，下一包再变None，不会饱和后继续接受旧 revision。entry_generation隔离重建后的0。未给其它kind扩权限。
- `owner_snatcher_session.py:126–175,218–274`：expected严格新增target_motion_revision，类型/边界检查拒绝bool/float/缺失/溢出；入口 `_owner_snatcher_selection` 对当前revision，写锁内再调用同函数并完整比较frozen资产。主人沿motion_proof/无attack taint/generation0/position_valid/合法C=T；怪物合法C、有T则合法T、deadline但无T拒绝，以reported C算8格；不把T当未来保证。
- `client.py:35–48,452–472`：guard位于原Connection.lock内，guard到writer.write之间无await；不新增发送路径、不开放私有98参数。异步drain之前已写，之后怪物移动属写后窗口。
- `_owner_snatcher_current`/observing未增加motion条件，写后正常78不撤销相同身份99/MP/HP证据。receipt target仍3身份字段，receipt expected仍mp/cost/hp/max_hp；新HTTP expected不泄漏成收据匹配要求。请求缓存继续精确绑定整个intent。
- UI的preview固定targetMotionRevision；confirm用该冻结值构造expected，不以最新值替换旧预览。selected读取world当前实体；`world-player.js:303`先upsertRemote再在318行分派UI.event，event尾paint会撤销revision不符preview。A→B→A和同值更新由revision区分。正常收据sameIntent仍只按原请求/身份/费用匹配，不受后续revision干扰。文案明确按报告位置请求及服务器最终判定。
- live driver只改skill5独立chooser/body/preview一致性检查；主人接近/resync和资产回退守卫未放宽。残留 `snatcher_wait_stationary_target` 名称不阻塞移动怪：它首先调用已放宽的chooser，正常当前移动候选立即返回。SNATCHER_EXTRA现已加入standalone/UI来源hash。

## 交付注意项

当前 `git ls-files -v web/owner-snatcher-ui.js` 无条目，`git check-ignore -v`指向`.gitignore:16 web/*`；`git show HEAD:web/owner-snatcher-ui.js`确认HEAD不存在该文件。这不是本次新造成的忽略规则，但本次依赖该文件加入expected字段。应沿仓库实际交付规则将其版本化或纳入明确的可重建来源/交付包；否则换一个只含Git提交的checkout无法重建当前已验UI。此次审查使用上轮固定副本与当前真实文件比较，未因git diff缺席漏审。

同一个kind4 revision附带收紧其它技能整entity frozen比较：重复同值78/6E会使已排队fireball/monster-stun/area-stun/area-damage写前撤销。未发现把其移动候选权限放开的改动。此为此前已告知的共享影响；共享回归是否全过由root实际日志确定。

## 独立补充离线验证

执行 `TMPDIR=/private/tmp/t1003-exclusive python3 -B /private/tmp/t1003-exclusive/implementation-probe.py`，基于现有生产dispatcher+fake transport fixture，8项全部通过：

1. reported C在范围内、合法T远在8格外，允许一次写。
2. 等待真实写锁时收到同值78，零写且保留unconfirmed停止。
3. 新静止6A无T/deadline、revision0，仍允许一次写。
4. HTTP revision缺失/None/bool/float/负值/越safeint，全部零写。
5. 移动候选分别收到3/5/7/8，均rejected且仅一写，无MP扣费/成功证据。

结果见 `implementation-probe-result.json`。这些是合成离线接口边界，不是实服成功、数据库持久化、全部共享回归或Chrome验收。本次未发现还需代码修复的运行时真缺口；上述UI交付事项需root在封存/提交时处理。审查完成即停。
