# T669 · 一次合成执行驱动有限独立审查

审查对象：`/Users/jun/.codex/worktrees/t668/lrmm-web` 的不可变提交 `1b550a42eb06068d25616721e93afff7160cfde4`。完成时 HEAD 未改变、工作树干净。本审查只在主库新增本记录；未修改生产代码、driver、已有证据或配置，未提交。

## 结论

在限定范围内未发现新增的、可由当前代码证明会阻断首实测或误判成功/随机失败的字段、计数、收据及恢复问题。此结论不代表真实 T666 或 T668 已通过。root 已知并正在处理的旧 walk 绑定问题不重复列为发现；本记录也不声称验证了 root 随后接入的 `prior.Run.navigation_plan`。

## 核对路径

- `tests/browser/test_pet_synthesis_execute_live.py:170–220`：原始当前 C2、初始完整44及67重建前像；91/67逐条对应 owner SSE 的 opcode、received_ms、revision、pets，BE对应有序 gold SSE；完整A3、技巧增长、最终完整资产及当前收据交叉比对。计数使用真实十进制键：A0=160、A3=163、BE=190、91=145、67=103，按执行前后差值检查；67随成功/失败实际记录数变化，没有把初始七宠算作新宠结果。
- `gateway/owner_pet_session.py:174–194` 与 `gateway/standalone.py:209–222,453–460,619–623`：实际 owner SSE 含 driver 所需字段；BE先更新金币并发出 gold，再观察执行；A3先完成执行收据，再更新技巧并发出 synthesis_techniques。driver不要求技巧事件先于收据，不会因这条真实顺序误拒。raw重演的局部序号仅用于模型的单调接收顺序；没有错误地要求它等于 dispatcher 包含其他包的 skill_rx_seq。
- `gateway/pet_synthesis_execution.py` 与 `gateway/pet_synthesis_execution_session.py`：confirmed 收据包含 driver 比较的 public/evidence/outcome/技巧前后与验证标记；随机失败映射为 `failure`。完整原包重演独立于 HTTP/SSE 收据，但复用同一生产纯模型，不能把该比对称为独立的原版规则验证。
- driver `baseline/entry_raw/entry`：严格 T666 passed 与根 proof/hash、当前有效C2/SSE、完整资产恢复及正常关闭；新66位置使用本次实际坐标，67集合、68背包/装备及44技巧与新状态比较。没有把历史坐标写成新入图坐标。
- driver `Budget/recover/audit` 与 execution session 的 reset/view：单次A0与请求ID预算；新epoch恢复后经济/服务写入计数应为零；旧收据只加 `prior_session:true`，新 operations 为空、旧服务/查询/选择清空。新66/67/68/44不能补旧ACK。未知结果未被升级为 confirmed；异常收尾保留归属检查，不重试合成。
- 继承 helper 仅针对上述调用点复核了 `expected_post` 的 CLOSE 分支、`assets`、`remember/sync_events/wait`，没有扩大到全系统研究。

## 离线验证

执行 `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p test_pet_synthesis_execute_live_driver.py -q`：18项通过，1.903秒。测试自身禁 socket；成功及随机失败双删、缺包/乱序、原包与SSE/计数不一致、技巧与非目标资产、前缀边界、恢复旧收据与不重放均由这组现有专项覆盖。未新增测试、未跑全默认回归。

## 未验边界与交接

本次未操作实服、Chrome、API、SQL、进程、配置、共享缓存或资产；未读取或假定 root 正在运行的 T666 结果。真实有效 T666、正常 UI 预览文案、唯一真实 A0 的随机结果、实际恢复保存及最终正常关闭仍由 root 按既有授权独占完成。静态审查及 synthetic 单测不能代替这些交付证据，也不证明永久 serial、SQL 或崩溃耐久。没有独有 var 产物需要归档。

审查完成后停工，不自行修复公共代码，不删除分支/worktree；本记录供 root 在最近合适的里程碑验收与安全清理时复用。

## 追加复核 · T668 实际结果后的开放装备槽修复

本节是后续证据与修复的独立记录，不覆盖先前审查及旧失败记录。初审未发现的问题随后由真实新宠暴露：生产 `_ordinary` 将 `equipment_slots==0` 当作无装备条件，导致拥有一个空开放槽的真实269新宠被判冲突。先前“未发现”仅是当时有限审查结论，不是该语义正确的证明。

root 已记录唯一真实A0成功得到269/Lv16/slot0、金币减少2600、技巧2从0变2，旧模型误判后自动恢复到308，root核全资产并正常关闭至309。依据为 `docs/evidence/t668-root-verification-01.json` 和对应 actual01 归档；原report failed及旧conflict收据保留。本人未重做实服操作，也不将修复后的离线回放表述为第二次实服成功。

### 修复与依据检查

接受当前三处最小修复：`gateway/pet_synthesis_execution.py`、`gateway/pet_synthesis_session.py`、`web/pet-synthesis-ui.js` 将开放容量支持为整数0..3，仍要求全部三个装备item和duration为0。T273已有固定源研究明确：record101来自H+428；数据库字段为 `item_slot_total`；增槽修改容量，卸装清occupied但不减容量；67仍固定携带三组item/duration。这个依据支持把“无装备”判定与“开放容量”分开，无需重启原版研究。本轮只读该既有依据，未重新运行原映像认证。

纯模型保留 packet provenance、revision0、stats_current、口袋归属及完整源预像；session保留 `decode_storage_pet` 完整原包解析、原包投影全等、请求expected行/实际owner投影及captured源全等。session的容量取自原包byte，天然为原生整数；纯模型和UI另有显式整数门禁。非目标宠/角色/背包/技巧保护、源代次、费用金币、服务/查询绑定、实际写guard、91/67/BE/A3顺序与确认条件均未改动。未发现修复放宽实际装备、非目标资产、原包或写guard的问题。

### 新增回放与测试检查

只读校验归档 raw SHA为 `de92c800bbf73e1edaa783fc10832f71b73a7a8ca87e9e6e839fc1917d51a84a`，与fixture声明一致；fixture七条initial_records逐字节且顺序等于epoch307实际C2前七条67，五条result_packets等于该C2后实际91/91/67/BE/A3。未修改任何包或补造新结果。

静态复核新增测试：纯模型覆盖0..3空容量的源/结果、真实269结果回放及非零item/duration拒绝；dispatcher覆盖一个空开放槽结果确认且不自动恢复、空容量查询；UI覆盖0..3及非法容量、非零item/duration。新增实际fixture回放验证的是纯模型，不单独验证完整生产技巧前后增长、SSE或真实恢复；相关生产链路仍由其他既有验证及root证据承担。本轮按只读追加授权未重跑测试，初审18项通过记录不冒充这些新增测试的执行结果。

唯一非阻断文案问题：`tests/unit/test_pet_synthesis_execution.py` 文件头仍把所有BE/A3概括为offline改写数据，应注明新增真实历史原包回放例外，避免与fixture来源声明混淆。无需因此重复经济操作。

此次只读审查的生产文件SHA256：execution `1b9e1540858394c2813d4dc74540bdafe303b7e14633db900e18556576ab5dba`；session `f3086bc664003d928c1ed021a9aac1d1b3e50993c912f1e183cd8b4eb0cddbc0`；UI `005dec0942d48b7c78fa7ee29871fb9b01c80aae8cc0083401c1019e6cf68d28`。实际fixture SHA256为 `9f8c986c035643c4c1826e28e4431bd76ceff902039ff99d22da583ae35d975c`。

本轮只更新本记录，不改其他文件，不提交；无网络、实服或资产操作。T670的新结果只读重登/显示/恢复由其独占，本审查不代做、不授权再发A0。追加复核完成后停工。
