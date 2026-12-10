# T1303 · T1302 root 外壳有限只读审查

结论：所发现的 SSH 监听范围缺口已修正；最终冻结版本在本次有限范围内无剩余确定阻断。此结论不是实际部署、认证、购买、施用、恢复或保存验收。审查只写 var/t1303，未导入外壳、执行 main/prepare/execute/deploy/attest、查询 SQL、读取凭据、操作进程/浏览器/服务或联网。

## 最终源码

- var/t1302_root_runner.py：4c157edf41b9e1c0d9dfe101f3efa6a0b6525c6f116df3a5877dbc7b2bc4135e
- var/t1302_preflight.py：3264f9b42fa8db6028210f8a57d11be2691f9182a7c806b6ec1f216d5f003db3
- var/t1302_deploy.py：0f0a2c0695d9bccc56933829f893e3824de79c936cba4a87bbb3fec2d104e9b4
- 主库最终读取 HEAD：352dd0b7efa0af4f12ba63a92bd20340e33dcc69。任务文档及最终flow/helper SHA在 final-probe.json。

## 发现与有限修复

首读preflight在核SSH PID/lstart/cwd/argv后直接跳过监听地址/数量检查；deploy attest虽核四端口同PID，也没有拒绝非loopback地址或额外监听。root已在preflight第28–29行及deploy第40–41行追加和runner.attest相同的恰5行（表头+4条）及127.0.0.1:34005/33286/33167/33168断言。首读原件以 *.first 保留，确为修正前源码。AST提取这两条实际断言分别验证合法、wildcard、额外监听、缺端口；没有执行lsof或网络访问。

## 前像与两phase门

runner第65–80行的11个PINS逐文件SHA核同，T1290/T1292/T1296租约均released。实际T1290报告为observed_normal_entry_and_close、零业务/硬刷新无重放/正常关闭/源稳定，root报告和租约绑定相同report/raw SHA。T1292 selected_fields_matched等完成标志严格True；实际879配置独立固定SHA，没有借878配置。

第92–103行取最后827 final_assets和同entry recovered。实际57行原包经现refined_entry_proof重建，与原recovery_raw精确一致；不是只凭报告decoded数据。第81–90行tail_floor重读原SHA文件，最后完整快照后的实际尾为空，精确审计派生角色HP39255/MP915；降低fresh HP至39254或伪称尾后存在完整快照均拒绝。历史原件没有修改。跨代timer/八宠/完整资产仍由既有CROSS.compare_fresh负责；本次未制造新fresh来宣称全链通过。

prepared的prepare门第309–323行要求取得报告、独审、正常关闭和完整raw SHA，独立released文件必须root/acquire且绑定报告/raw/offline epoch；随后当前完整offline核心字段精确等于取得terminal。acquisition_fresh第105–131行另要求profile879、恰201→879两个真实purchase记录、真实asset helper重算、fresh所选全记录等于各购买动态槽后像。旧三张附加201不能作为普通目标。原66/75 endpoint须独审movement_raw_verified，comparison副本归一缓存player.cell并保留原值；原68和尾段另核。无自动补买、补施或重演878。

## 操作权、预算和清理

第325–342行保留真int slot/gateway_pid和所有预算、精确600秒UTC零偏移、prepare至execute不足120秒、源/runtime/lease/wrapper/deployment绑定、offline epoch/last_close检查。AST直接提取三条实际租约require，合法通过，bool槽/登录预算、float秒、延长一小时、非UTC拒绝。

第237–292行arm与dispatch都走prewrite，cap及当前source/lease/业务状态共同约束。取得最多24move且每商人12、4open/4close/2buy，201后879，各一次tax100完整quote/UUID；总上限由两笔分别2500/500万及完整资产差额共同约束。prepared零购买移动，仅一C3且一份confirmed receipt后才允许一次resync；dispatch预留recovery与stage，未dispatch由原Base.guard回滚。错误、未知或过期只保留正常关闭。已记录logout/cancel后不能再业务/第二close。

第144–161/224–236行保留原自动恢复anchor、auth_progress精确origin_close/角色/map、fresh entry采用及cleanup_only；自动恢复不授权继续业务。close仅等已发恢复accepted后清anchor并正常关闭。fresh边界在资产/原包门之前认领自有上下文，证明失败仍保留清理资格。这部分是静态继承调用顺序检查，不冒称认证栈实际执行。原T1291所修UTC/自动清理规则均保留。

第57–62行source闭包含全部browser源、新AGILITY_EXTRA/helper EXTRA、root/auth/filter/metadata/CROSS、实际配置/11pins；prepared追加新取得原件及released文件。SELF/DEPLOY/PURPOSE/CONFIG、报告路径均T1302/879；T1279只作为当前旧部署来源，T1290/1292为前像，引用有意且无旧施用路径回落。

## 部署边界

preflight读取T1279原deployment/startup逐字段一致，旧backend各文件回查原commit、当前gateway仅两profile变化且工作区等HEAD，manifest/274缓存和当前HTTP逐SHA核对。旧PID+lstart/cwd/argv、精确五loopback端口、无18800既有使用者以及完整offline828前像必须通过后才由root另行正常关闭。

deploy freeze先检查120秒内前置、旧两进程不存在与五端口空，再写stop-after/source冻结；attest检查冻结gateway/cache、当前PID归属/独占loopback、新offline空last_close、实际第七能力及HTTP内容。脚本自身不启动/停止服务。后续root的正常服务关闭/启动及现场真实值仍须实际核验；本审查没有这些权限，也没有声称已验证当前进程或端口。现场动作失败不得将静态检查当授权替身。

## 有限检查和未知

- probe.py：29项首轮通过，改用T1280既有AST探针，仅纯函数/实际prewrite配明确fake Base/flow/npc/asset_gate，外加实际827 entry重建和租约require。fake部分只证明外壳分支/顺序，不证明被替换协作者；原入口从未执行。
- final_probe.py：12项通过，8项实际SSH断言正反例，4项最终已集成真实RefinedFlow.purchase_quote签名/201及879价格上限。此处纯catalog为synthetic，没有实际NPC目录。
- root另行报告的后端147/JS60/Chrome123及helper/flow88不计为本审查亲自执行；未重复全组。
- 尚无T1302实际取得/施用报告或新的root-audit。后续actual acquisition必须产完整acquisition_assets/saved_endpoint/movement_raw_verified/close_tail和report/raw绑定，prepared必须封存唯一C3及三证/刷新/恢复/关闭；未决不能续作。

本审查完成停止；所有已读来源与原草稿、probe/日志/结果SHA列于sha256.json。
