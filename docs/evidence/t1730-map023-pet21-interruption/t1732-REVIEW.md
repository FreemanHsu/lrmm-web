# T1732 actual948 失败区间与末态独立有限审计

结论：`independent_actual948_failed_run_and_postfailure_assets_verified`。原 `failed / Current monster identity required` 保持。第一轮完整结算召回成立；第二次攻击发送成立，目标消失使原检查停止。失败后的自有字段可以从真实raw/SSE完整重建到实际末快照，但这不授予第二次攻击完成、结算接受或继续操作权限。

## 执行源与已接受前缀

原tar617个唯一普通文件逐成员SHA核同；7个opaque历史tar外部SHA核同、不嵌套解包。指定生产reducer/桥与原源一致，root仅AST取growth_hooks，没有导入root入口或执行现场。

固定946→948桥精确核同：新fresh六口袋208 HP182。4份route/fresh证明、31份原已接受growth证明、10次arm/dispatch、5次HTTP登记、1份settlement、1个checkpoint按原时序精确重放。第一轮主人72439→73739、208 80269→81569，各+1300XP；GP9998491→10462181（+463690），正常召回。

第二次请求是当前 `4:162` resource197/gen14，actor0。最后已接受证明时刻2378487930.010375。原6D `6d1085` 在2378488264.366208移除该目标，之后原76正常运动仍可由真实MotionLedger独立核。失败poll为2378489531.7125：目标None、尚无这轮新奖励；同原guard复现 `Current monster identity required`，没有将移除伪造为死亡。

## 后段原件补齐与完整末态观察

原 `growth-safe-events.json` 为138条、止于id5717。它确实不覆盖最终candidate的id5728。root从原journal按原safe_events规则另存149条扩展文件于`var/t1730/post-failure-review`，旧138条逐项严格前缀相同；新增11条是真实事件。审计核offset/end/bytes/SHA、report绑定、original boundary、through5728、原reader SHA；未修改原文件、未合成事件。

扩展事件使最后candidate的 `_wire_events`、完整PetLifecycle/owner原包重放及原MotionLedger通过。另从最后已接受完整资产复制副本，只应用已逐原包验证的宠物生命周期、主人B6和BE权威字段，然后对原 `FIELDS` 全字段、GROWTH_EXTRA、44原表精确比较；库存/timer、技能/SP、任务、效果、其余宠物和完整主人字段没有被忽略。这一比较明确是**观察重建**，没有绕过或替换原settlement/health业务准入。

第二段原顺序为：owner B6→pet B8→pet B6→BC→BE→5F→7B→BD HP→BD MP。第二目标仍无匹配6E死亡；后验原settlement另复现 `Settlement target disappeared inside batch`。仅可确认原包观察到主人73739→75039、宠81569→82869、GP10462181→10925871，不能称该批已被原结算模型接受。

宠B8先给Lv21、HP196/MP60及对应新完整stats，随后原BC给HP73/MP15，BD再给HP75/MP17。实际 `root_failed_current_candidate_unvalidated`（2378490333.260958）已经是 **HP75/196、MP17/60**，不是MP15；MP17原BD在2378489587.781083，早于末快照。当前经验82869，next_experience102368。完整原origin120B保持历史来源，当前projection依据真实更新，不捏造新67。

原健康逻辑独立返回 `pet_half_health_or_death_stop`（75≤196/2），必须保留；没有把等级提升后的BC下降归一掉，没有授予再次攻击/召回。共享预算仅接受1次结算，第二次仍pending。末态五口袋+active208，未召回。

## 发送、尾、关闭与限制

8 HTTP全200：login/select、summon/attack/recall、summon/attack、logout。没有第二次recall、重新攻击、显式move或resync。send8D=2、7A=2、8C=1；None心跳1次单列。

142原捕获；原46重复按既有logical规则处理。RX计数另有65/CE各1没有payload，不称全RX载荷闭包。末快照之后4包仅78/6A，均经生产远端kind4解析重放，无尾后自有MP或其他资产写；未声称尾后完整world重建。

正常offline949、close948完整login/manager/zone；原认证和active lease/runtime/源绑定核同。冻结时root释放尚待，不能代称现场释放。最新948保存、全生命债修复、Windows仍未验证；原受伤/等级变化全部如实保留。

## 复现与失败留存

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1732/audit.py`

最终`audit05.log`通过。`audit01.log`是本审计误用模块名owner_packets（真实player_growth）；`audit04.log`是把collection.source_reader_sha256误当collector脚本SHA，实际定义为原growth_root.py。两份修前脚本与日志保留；collection未修改，collector另pin。`audit02/03`分别保留原前缀/完整后段检查记录。

`audit.json`为机器边界；`replayed.json`保留原接受证明及后段独立观察，`manifest.json`为来源/产物SHA。仅写var/t1732，无模型或公共修改、Git、网络、认证、浏览器、SQL或现场动作；冻结停止。
