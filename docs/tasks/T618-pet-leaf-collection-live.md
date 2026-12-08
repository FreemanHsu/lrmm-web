# T618 · 宠物普通战斗自然取得357

有限交付，仅新增 driver、离线专项和本记录；基线8ce3899。root唯一实服、浏览器、API、配置和缓存操作者。复用已提交T613认证、3候选/24导航段/40移动含stop、单20秒战斗、600秒会话与一次恢复/正常关闭；私有加载T613模块并显式绑定T618策略，不改共享模块或生产代码。

输入仅消费未来真实且根审T616：passed、actual_game_server/real_browser=true、synthetic_events=false、source_verified_before/after=true、preparation_confirmed/pet_summoned=true。唯一steps.before_normal_close完整状态给出当前HP/库存/全六宠；必须active0/resource208/Lv16，pocket1..5且0空，无357。offline_state与close_identity精确绑定。根审proof必须绑定report_sha256、terminal_sha256、source_commit，并确认full_other_assets_verified/preparation_confirmed。所有路径、SHA、源码与offline epoch参数化，不读取旧PIN作当前前像。

正常UI取消owner-attack、选中pets-attack，唯一actor0及实际active generation攻击当前entry_generation的197。接近使用正常live.move双成员目标，当前主人/宠物各自reported与paced native无门路径，实际75/76按各槽generation/motion_revision/target/received_ms与计数独立核验；原76不要求不存在的主人position_valid字段。只接受自身宠物正伤害→唯一死亡→两秒两格内自然70普通357；70无owner字段，不宣称协议归属标签。其它掉落全部不操作，目标或代次改变立即停止；随机未出357或未杀死保留partial，不无限farm。完整owner_pets SSE按原opcode/sequence/received_ms、连续revision、固定generation/origin及精确provenance变更验证，BC/BD/6E及T619B6/B8不能忽略整个原record/装备/身份。原packet ledger由root独立核验，SSE不假装原body抓包。

战后正常UI至多一次召回active0到服务器首空pocket0，原53→8E→完整67和当前pet_operation共同确认。召回未证则partial，归档完整现场和关闭结果，绝不重发经济操作或造口袋。召回后唯一恢复复用原生产路径；战斗位置污染且有leaf时走正常pickup按钮的零81恢复，清旧选择并绑定新generation后才拾取一次。85+本人87+当前confirmed收据及完整库存增量才collection_confirmed。成功末态六pocket无active、任务2仍1，形状兼容T615（tool=T618，根审消费者须显式允许）。恢复发生于拾取前，未证明拾取后重登录保存。

跨entry全120B逐行重解析；仅既证T37396..99允许差异。active转换来源允许既证地址/variant/stats/synergy原记录与当前投影区别，同时所有当前功能字段严格相同；预算/装备/时效未知差异不放行。后续宠物成长按T619明确接口核验，未支持成长必须partial并交root审查，不改public接口或猜值。

## root运行参数

`--preparation-report/--preparation-terminal/--preparation-proof`各配同名`-sha256`；另外必须提供新网关实际fresh离线的`--offline-state/--offline-state-sha256`，不能重用历史preparation-terminal；`--preparation-source-commit`为实际T616冻结源码；`--source-commit/--loaded-gateway-commit/--source-digest/--gateway-pid/--before-epoch`为当前root已验进程，`--root-lease/--root-lease-sha256 --exclusive-root-lease`绑定当前独占权。先`--preflight-only`，再显式`--execute-pet-leaf-live --output var/新目录`。`--help`和`--print-source-digest`完全离线。未提供真实未来输入不执行preflight、不伪造报告。

## 验证与保留范围

已提交任务初版5d063f5，按root授权merge已提交依赖596dc226534e0bc06c767839dc587c816cc8a5bb后验证；依赖merge不作为任务补丁交付。23项离线专项全部通过（最终2.216秒），涵盖真实生产PetLifecycle的合成B6/B8/53/8E/67重放、正常UI选择、75/76、完整资产负向、随机无leaf、召回未知partial；这不是实服成功证明。`--help`、动态digest及diff whitespace检查通过。未登录、未调用API、未开浏览器或访问网络；真实准备、T617正常UI、T619成长投影、023宠战能力、随机357、召回和恢复均待root冻结集成后实服。

本任务必要产物均为三个提交文件，无私有var产物。验收集成后由root按里程碑规则核补丁等价、clean和证据归档后清理本任务worktree/临时分支；当前仍待验收，保留。


## T621审查后的fresh离线前态修正

旧版本preflight错误把历史T616 terminal用作当前网关offline输入；真实历史含retry>=1与已关闭last_close，正常新网关LOGIN要求retry0/last_close=null，两者不能混用。追加独立fresh输入与SHA，preflight分别精确验证历史根审关闭和新网关fresh形状，两者epoch必须等于before_epoch。root lease的offline_state_sha256只绑定fresh；报告input_bindings和运行时冻结同时保存历史三文件与fresh文件。normal及LOGIN guard在原严格offline检查之外，再核当前完整fresh状态与独立root观测一致（仅bridge_ms/last_event_id是可变观测字段），没有修改生产登录或放宽旧关闭证明。

27项离线专项3.142秒全部通过。新增测试按T616真实形状保留历史retry1/非空完整last_close，覆盖fresh成功、历史错用、错误epoch/SHA/lease绑定，以及normal实际click→继承LOGIN guard→一次budget的执行路径；没有mock掉offline拒绝。历史terminal在normal和guard均零业务拒绝。只新增修复提交，不改已有历史；仍无实服、API、浏览器或网络操作。
