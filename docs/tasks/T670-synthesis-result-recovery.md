# T670 · 已生成合成宠的正常展示与恢复

有限离线交付，仅新增 `tests/browser/test_synthesis_result_recovery_live.py`、`tests/unit/test_synthesis_result_recovery_live_driver.py` 与本任务单。依赖 root 尚未提交的 T668 actual01 真实证据，在主库协作，不另建树、不自行提交。root 独占 `gateway/pet_synthesis_execution.py`、`gateway/pet_synthesis_session.py`、`web/pet-synthesis-ui.js` 及其专项和全部其他共享文件；本任务不改生产文件。所有网络、API、Chrome、SQL、进程、配置、缓存及资产操作均由 root 执行。

固定 SHA 绑定 T668 failed report、原始 transition-packets、root verification、recovered308、root close309。历史唯一 A0 实际产生269/Lv16/口袋0，有1个装备容量槽，三装备物品/时效全0；口袋1为空，共六宠，金币2825212、8115×8、完整44技巧为 `[0,2,0,0,0,0,0,0,0,0]`。新宠HP=0等实际属性不修饰。原307 conflict/prior_session不改写 confirmed，旧 report 继续 failed；离线核对原包不冒充修正版再次实服合成。

基线逐项验证真实原始9100/9101/new67/BE/A3及owner SSE、七宠前像、308全部六67/68/44、完整其余资产和309正常关闭。复用 T668/T666 的认证、raw prefix、全部资产、当前66坐标、正常关闭与归属丢失停止 helper。fresh gateway 新收据应为 None。新入图的位置来自真正新66及owner motion，不假设历史坐标为当前坐标。

## 可执行交付

`--help`、`--print-source-digest`、单元专项离线；`--preflight-only` 不启动浏览器。root 执行需 `--execute-result-recovery-live --exclusive-root-lease --source-commit --loaded-gateway-commit --source-digest --gateway-pid --before-epoch --offline-state --offline-state-sha256 --root-lease --root-lease-sha256 --raw-capture --raw-prefix-bytes --raw-prefix-sha256 --output var/t670-<fresh>`。`--before-epoch` 须≥309；`--max-seconds` 默认600且不超过600。

root lease 绑定 owner/root、active、slot2、character1707120702、serial7716523971272904706、当前source/loaded commit、source digest、PID、fresh offline SHA/epoch、account_ref、绝对raw capture及前缀长度/SHA。另用 `historical_evidence_sha256` 对象逐路径绑定 driver `PINS` 中五项真实历史SHA；purpose包含T670且expected_end非空。新离线attestation不得携带旧合成receipt。preflight读取现有root journal，不创建或截断捕获。

唯一POST序列：login → slot2 select → 一次生产resync → logout。正常网页宠物面板点击口袋0，核验姓名、Lv16、HP、累计/基线/下级经验、六宠计数及口袋1空；截图并分别记录DOM可见字段与完整服务器projection。现有详情面板未显示全部14项stats或装备容量，不能将这些字段声称为已显示。

合成面板核验269候选option本身可用；由于没有打开服务，main/sub控件整体disabled是正常条件，不声称已可交互选中。选择始终为空，query/confirm禁用；检查零POST，不发送open/query/A0、经济、移动或服务close。重同步后重复全部入图原包、资产和正常UI检查，旧service/choice/receipt隔离，没有业务重放。正常下线验证具体attempt/public/retry/zone归属。未知结果只允许已证明归属的正常关闭，不重试；归属改变留root处理。

范围仅为已实际生成宠物的网页显示、正常重登与一次恢复。直接合成confirmed UI、真实随机失败、SQL/永久serial/崩溃耐久仍未由T670验证。

## 离线验证与里程碑清理

专项禁止socket网络；历史证据只读，篡改反例及模拟传输均在内存/临时目录标记为synthetic，不运行Chrome/API/网关/SQL或共享缓存。root 独立验收后按顺序提交；提交前本任务停工。每个里程碑验收集成后，root统一核停用、实际集成/补丁等价、无未提交或独有未保存成果，归档必要证据和可复现材料后清理符合条件的临时任务分支/worktree。保留活跃/未验收/未集成、用户分支、当前主集成分支和main；不推送、不改历史。本任务没有独有var实服产物。

最终离线专项：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p test_synthesis_result_recovery_live_driver.py -q`，15项通过（0.990秒）。覆盖固定实际历史和不升级旧conflict、原包缺失/顺序、经济前后完整资产、技巧和容量、四POST预算与毒化后关闭、所有额外业务入口拒绝、fresh receipt/service隔离、完整entry原包、经济包/移动包重放拒绝、新66坐标、mock重同步、归属变更禁止关闭、raw前缀、root lease与新网关attestation、正常DOM/完整projection及候选option与控件禁用的区分；help/digest也离线通过。未执行真实T670或默认全量回归，后者由root在停止编辑后统一执行。

root已审正常DOM字段、四POST预算、历史failed/conflict保留及完整原包恢复；option_disabled记录改为option自身DOM属性，不把父select的禁用误写成option属性。15专项包含在默认5478/209.292s+全部JS/缓存地图检查中通过，无资源跳过。当前待冻结后root独占实服；不声明已实际通过。

## root 实际验收

冻结615063ed14aa072cee2a98f16ca0405e4626cd1d，actual01通过。首次manager按既有机制一次重试，实际311/312两入图与一次生产resync均真实六67/68/44；正常网页显示269/Lv16/HP0/116及三经验值、口袋1空、6/20；候选空装备capacity1可识别，未开服务select仍禁用。四POST，无移动或业务重放。root逐项核696源、105静态、6截图、20原包、全部资产及313offline/closed312/retry2；自有47666停止。原307conflict/failed不升级，直接成功UI及随机失败仍未验。证据evidence/t670-result-recovery-actual01与t670-root-verification-01.json。下一项T671只读SQL存档；当前资产见CURRENT，不重复A0。
