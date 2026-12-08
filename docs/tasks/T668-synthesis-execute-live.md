# T668 · 一次普通无材料合成、实际结果与恢复

有限离线实施；仅新增本任务单、`tests/browser/test_pet_synthesis_execute_live.py` 和 `tests/unit/test_pet_synthesis_execute_live_driver.py`。root 独占实服、Chrome、API、原包捕获、进程与 SQL。未执行真实 A0，不声称合成结果、恢复保存或 SQL 已验证。基线 32beb3f；不改生产或旧 driver。

复用 T664/T666 的正常 UI、canvas 移动、真实75、双原路径、完整入图、归属认证与正常关闭 helper；不重新研究已有规则。root 先完成真实 T666 有效 C2/取消/完整恢复/关闭。没有实际 passed T666 就不能进入本驱动，partial/failed 不可提升。root 修改正常执行预览明确“本次不使用辅助物品。”，本任务只检查实际 DOM 文案，不注入 UI 或构造请求。

## 可执行交付

`--help`、`--print-source-digest` 和单元专项完全离线；`--preflight-only` 不启动浏览器。执行明确 `--execute-synthesis-live --exclusive-root-lease`，另需当前 `--source-commit --loaded-gateway-commit --source-digest --gateway-pid --before-epoch --offline-state --offline-state-sha256 --root-lease --root-lease-sha256 --baseline-report --baseline-report-sha256 --baseline-proof --baseline-proof-sha256 --raw-capture --raw-prefix-bytes --raw-prefix-sha256 --output var/t668-<fresh>`。`--max-seconds` 默认600、最大600；不建立配置或共享缓存。

基线 report 须实际 T666 passed / after_t664_actual01，真实浏览器、非synthetic、有效当前 C2、2600候选、零A0预览取消、恢复全资产、新44及正常关闭。proof 严格状态 `verified_effective_synthesis_query_and_recovery`，绑定 report SHA/source_commit，`full_assets_recovered/effective_query_verified/cancel_zero_A0/normal_close:true`，`raw_sha256` 绑定 report 同目录 `transition-packets.ndjson`。这些布尔值只作根审声明，driver另重核完整报告、请求、查询双源、前后资产、恢复新66/七67/68/44、关闭身份及原包。

固定专用 slot2/type0/1707120702/serial7716523971272904706、Lv15、057、GP2827812、七宠全部口袋，主0=208/Lv17/sex0，副1=21/Lv9/sex1，普通8115槽2×8，无角色/宠物装备。以完整已验资产为前像，不只抽样几个字段。初始位置取**本次真正新66**并与当前投影和主人motion核对，不把旧交接或历史坐标强写为当前位置。

root lease 除既有身份、当前源码/PID/fresh离线、基线SHA外，增加 `raw_capture`（绝对路径）、`raw_prefix_bytes`、`raw_prefix_sha256`，匹配CLI同名字段。只读root持续逐包flush的非认证journal，拒绝前缀被改、截短或不完整记录；不改写、不truncate。driver复制出的原包仅有限非认证白名单。当前9C复用真实service SSE、9C计数与完整当前身份/税绑定；C2、91/67/BE/A3及新66/67/68/44独立取真实raw。

## 操作与判定

允许 login/select、最多8次普通canvas接近**当前**NPC28、唯一9B/C1、正常执行预览与唯一确认A0、close/resync/logout。禁止C3/8C/买卖/战斗/任务/拾取/SQL/GM/自动重试。A0仅材料80/80固定生产路径；预览必须明确无辅助物品、双源槽位、2600GP与原余额、成功替换及失败仍扣费/可能降级死亡消失。

重新打开当前服务并查当前C2；0/255保持partial，零A0，正常恢复关闭。有有效候选时唯一正常UI确认，不本地抽签、不要求随机成功。完整实际包在纯 `PetSynthesisIntent` 独立重演，逐条原91/67与连续owner SSE对齐；实际BE与gold SSE、完整A3及技巧成长与实际投影/收据一致。仅双源和金币/目标技巧可改变，整背包、装备、其余宠、角色、技能、任务等均比较。现208/Lv17+21/Lv9配方在默认扣3..6时随机失败可能双删；测试明确覆盖，不假设失败保留。

未知/缺包/错误成长/资产冲突保留unconfirmed，绝不把新入图补成旧ACK或重发。执行异常只做可证明归属的关闭，归属改变则保留root_action_required；不猜退款或拒绝。完整结果后一次生产resync，新66完整当前资产、新完整44、旧收据只作为相同prior_session历史、无新operation或POST重放，再正常logout。新入图与正常关闭证明当前恢复可见状态，不声明永久serial、SQL或崩溃耐久。

## 验证与里程碑清理

专项只用明确标识的synthetic消息/报告与已有历史fixture作底材；禁网络socket，mock浏览器传输边界，不启动Chrome/API/SQL/网关或写共享cache。无config/cache的隔离工作树不作为生产回归失败。

提交后停工，root独立验收后集成。没有独有var实服产物；所有必要离线文件随提交。里程碑边界root按持久规则核停工、实际集成/补丁等价、无未保存成果后归档证据并清理任务worktree/临时分支；不等总项目结束，不动main、主集成或用户分支，不推送或改历史。

最终离线验证：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p test_pet_synthesis_execute_live_driver.py -q`，18项通过，1.902秒。覆盖有效严格意图/原价profile、成功及随机失败双删、每个缺包前缀、原包顺序与SSE时间/revision/代次绑定、A3技巧索引/经验/实际投影、所有非目标资产、快照不能补ACK、一次预算/毒化后不重试、原包前缀、完整new66/67/68/44、真实形状基线的独立语义复核与root lease、mock恢复旧收据隔离、归属变化不关闭、恢复无经济重放及当前66坐标。`--help`、`--print-source-digest`离线通过；未跑全默认回归，未验证真实当前T666有效组合、真实A0随机结果或实际断线恢复。所有synthetic证据只存在测试临时目录，自动清理，无独有var产物。

root顺序集成1b550a4→dfdb355，T669独立审查18项通过；主库18专项1.961s通过，T666真实actual04及root proof/raw已由baseline()完整校验。root把walk绑定接上prior当前navigation_plan，保留MAX_MOVES8/map057，避免复制旧点击逻辑；正常预览已包含无辅助物品。准备冻结后root独占实际一次A0，仍无执行结果声明。

实际01冻结aeeb0be：唯一A0真实成功，307原91/91/新269Lv16口袋0/BE金币2827812→2825212/A3 a30d0100020200；新宠开放装备容量1而三item/duration零。模型旧==0误判conflict触发自动恢复308，六宠及技巧2经验2完整取得。root原包/非目标资产/技巧核对后正常关闭309/closed308，停45561，root proof及recovered/close归档；原driver failed、307 conflict prior_session保持，不重发A0、不声称UI确认。root依据T273修三处capacity判断为0..3且空item/duration，真实269fixture回放+112专项/37UI组通过；T669独审及T670只读显示/恢复正在接续，不自动再次消耗宠物。
