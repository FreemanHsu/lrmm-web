# T1256 · 1027根封装有限独审

基线395e969c。仅审var/t1255_root_runner.py、preflight/deploy、T1249/T1255，按必要范围对照已验T1227及复用CROSS/旧envelope。只写本文和var/t1256，不提交、不改实现；未调用任何prepare/execute/preflight/deploy主体，无网络、SQL、浏览器、凭据、服务或实服。

## 原阻断与根修后结论

**发现一处确定阻断，已通知root并由root最小修复。** 原cross_fresh第77行对完整audit.close_tail使用pet_summon_session.strict_equal；原raw.received_ms为float，该函数明确不接受float，因此完全相同真实tail也失败，永远到不了37873下界。root保存`var/t1255_root_runner-draft01.py`，只将此完整JSON比较改成既有json_equal。当前runner SHA为 `38c7775878a9a706d22d510b989f3f921b1af26ff6143fa9f03fbd45ed4d4824`，整数业务body仍strict_equal。

修后本次限定范围未发现其它阻断。T1250/51 keyword接口未集成，不能称新helper/flow/root整链验收完成；执行前仍须主库集成来源及有限真实组合测试。本审查无权限执行服务主体。

## 尾BD与历史绑定

runner第24行PINS固定11项：T1227原failed报告/原包/root审计、T1235独审、T1239所选保存、T1243当前配置、三份released租约、T1243最后offline及578源tar。predecessor第47–62行逐SHA检查，要求原失败精确类型/文字、正常关闭且root_action_required=False、原实际upgraded；独立与root审计均绑定相同report/raw SHA。保存/配置的complete、console退出、source/evidence stable、selected/config match、offline unchanged均必需，旧active文件作为冻结历史不是当前操作权。纯离线实际predecessor执行通过11pin与released3项，无查询。

cross_fresh第63–82行明确取真实`synergy_recovered`与`root_failed_current`，原68 anchor仍从原包重证；历史clock只给已审实际在线区间，当前clock独立。调用原CROSS全资产长离线比较后，另取最后完整快照之后至terminal时界的原tail：同epoch、逐条真实_bd限定owner03 index10/11单调有界，再与已固定audit.close_tail完整JSON精确一致。没有把derived_player_after_raw拼成伪全快照，也不伪造before_close。

新fresh的两项vital必须不低于该tail并不高于当前max。有限probe真实重放得HP37873/MP915；合成fresh37840虽大于最后完整快照37807，仍明确拒绝。该门只增加历史下界，不声称自然回复、HP持久性债或八宠生命债已修复。CROSS本身负责完整stats/max/非目标/九timer等原边界，本探针不mock它冒称全资产通过：探针明确隔离并mock其compare_fresh/raw_anchor/clock，只验证真实PINS、tail重放、JSON和新下界；CROSS静态保持旧实现。

## 新模式和派发边界

- MATERIAL_ITEM=1027、EQUIPMENT_SLOT=2为根常量，所有selection/asset/equipment/upgrade proof及最终run调用均显式material_item1027；root业务正文不加入profile权限。初始唯一普通源与实际完整9003/槽2及首空须由T1250真实helper核，不能直接采用815袋13/数量87。
- 第119–144行：fresh独立entry原包、cross和完整asset前像；每笔report先封存，再根核前后完整JSON、当前receipt、stage状态、唯一POST同UUID/完整body及真实原包proof，之后才能更新self.receipts。来源原包从自己的raw_offset读到完整行截止，不相信driverproof字典。recovered须三笔且Base已证明认证/关闭才能采用新entry。
- 第157–192行：每个路径最多一次，logout/cancel后禁止所有后续；cleanup_only仅允许关闭。arm和dispatch均核完整asset，dispatch另核正常UUID。89重建槽2/fullitem且无目的袋字段；C3从首笔真实receipt映射袋目标，初始材料仍完整相等、equipment2空、六字段严格相等；88仅三证完整confirmed或clean rejected的实际expected_after.target且槽2空。code2/partial在helper应拒，根不从None猜归位。resync只在三笔齐全、唯一88且未使用stage后允许一次。
- API尝试占用/未知不返还沿OwnedSession和flow，根cap与已登记requests再守一层；未造新transport/登录栈。未来组合核验仍需覆盖T1250/51的code2停在两POST、clean5/6无消费归位，不能用本次静态结论替代。
- 第212–218行：slot与全部预算真int、root/active/角色/phase/purpose精确、600秒issued→expires、prepare距execute小于120秒、runtime/source/driver/wrapper/deployment/PINS绑定并重attest实际offline。实际身份取绑定runtime.offline_state且Base登录重核相同公开/连接状态。lease中before_offline_epoch/before_last_close/gateway_pid是prepare生成的冗余记录，本wrapper未独立再比这三个字段；实际允许身份仍由完整绑定runtime及attest+Base决定，本次未据此认定越权或要求改旧认证链。

## 清理、加载与部署边界

与已验var/t1227_root_runner.py的anchor/state/close三个函数AST逐项相同，probe已核：Base fresh/post_resync之后及时立ownership_anchor；自动恢复进入cleanup_only并记录错误，认证归属accepted后adopt才能正常关闭；显式恢复未accepted时close有界等待，不加第二resync。source漂移或结果未知不触发新经济补救。除本次实际完整正常结果/clean拒绝合同外，不自动盲穿9003。

preflight是有顶层操作的脚本，**本审查未导入或执行**。静态核其三released、旧部署/startup一致、旧源码git字节、精确5个gateway变更、当前gateway与HEAD一致、旧manifest/274缓存不变、PID start/cwd/argv、loopback监听/零18800使用者、完整offline/last_close与T1243后像、HTTP对应当前文件。失败不会在该脚本停止进程。

deploy同样未执行：freeze需120秒内前检、原所属PID退出和五端口空，冻结当前backend字节/旧缓存；attest核各监听归属及cwd/argv/start、backend/cache/HTTP、双共鸣与旧五强化、离线无last_close。此脚本自身不启动或停止进程。root runner随后loading.local再次核pid/start/cwd/source/HTTP、完整四回环转发与新旧能力。没有给子agent或该脚本远端重启/登录授权。

## 离线证据与保留边界

`python3 -B var/t1256/probe.py`最终probe-03.log：5条有限断言组通过；AST只抽predecessor/cross_fresh/json_equal，未导入根runner主链，未执行新部署/认证/lease主体。三条原脚本副本均在var/t1256，最终SHA清单列所读原件与产物。

probe-01.log保留一次审查工具自身失败：root修复在复制原稿前已到达，本地命名original副本实际已是修后源，预期阻断不存在。该副本随后改名runner-observed-after-fix.py保留；另从root已保留draft01取得真正原稿，probe-02正确复现原阻断和修后下界；probe-03再核当前函数AST精确等于一处比较修正，并核旧清理AST。未覆盖或改写原失败。

未重跑旧证据整套、未验证实际新fresh/随机分支/收益/SQL/Windows。当前结论仅根封装限定静态与离线新增门；等待真实helper/flow接口集成及root后续验收。完成停止。
