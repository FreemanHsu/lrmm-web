# T1280 · 878根外壳草稿有限独审

审查文件`var/t1279_root_runner.py`，修后SHA `3634d54e7fbde2888dfad9222e94961cbed87c7abd02e7fd30fba53fb9365d6a`。读取时主库HEAD `a8448c7d8c79c9b2ba52063c063b530b7d2ee689`。仅只读差异/AST和固定旧原证；不导入wrapper，不运行main/prepare/execute/sources/attest，不读凭据，不访问网络/进程/浏览器/服务/实服，不改实现或提交。

## 确定阻断及修复

原第22行`SELF='var/t1279_root_runner01.py'`与实际无01文件不符。所有source closure、lease.wrapper_sha256、root_script_sha和prewrite读取错误路径，缺文件会直接失败；若错误副本存在则钉错执行源。已即时报告root，root改为`var/t1279_root_runner.py`。原首稿/说明保存在`var/t1279/root-wrapper-draft01.py`和`draft-notes.md`；本任务也核了首稿错误与现路径精确相等。没有执行前置或业务来验证这一修复。

修后本范围未发现另一确定阻断。**这是有界草稿通过，不是可执行整链验收**：T1276/T1277仍在独立树，`STRENGTH_EXTRA/PROFILE/SOURCES`及真实helper、quote/prove的最终组合尚须根集成核对，不能以本假协作者探针代替。

## 有限复核结果

- PINS实际恰11项，逐文件SHA匹配，包括T1255原failed/raw/新root-audit/590源tar、T1258独审、T1265所选保存、T1269配置、三份released lease和最后offline原件。11不是13；T1261验收由固定的T1255/root-audit内容体现，未另重复pin其文档。`reviewed_predecessor`明确保留原timer失败，不给重演许可，并核report/audit/independent的report/raw哈希一致及原正常关闭。
- `predecessor_fresh`取唯一819 `root_failed_current`和`synergy_recovered`，原68由已有CROSS.raw_anchor完整entry证明绑定。完整资产长离线映射仍交CROSS，不把本次600秒当历史离线界。随后tail_floor重读固定raw，按原末快照之后至terminal范围只重放已证owner BD，逐值比对已审close_tail；不伪造新完整snapshot。
- 实际原尾`bd030afd95`将HP38331→38397，MP915。纯函数探针证明fresh38397可过，而38350（高于旧完整快照但低于实际尾）被拒；把`actual_snapshot_after_tail_available`伪造true也拒。输入原report/raw/audit未修改，使用可接受真实bridge_ms浮点的json_equal，bool/int冒充拒。
- prepared另依本次acquire报告/根审、源稳定、唯一201→878两个完整receipt。先真实helper重算全取得资产，再将fresh唯一普通201/878完整八字段与各采购after的动态slot精确相等；不会选袋19/20旧附加201。root prepare绑定report/audit/raw SHA及实际acquire正常关闭后terminal_state，fresh再次核封存report/audit。
- prepared位置门核最后latest owner唯一、position_valid、无resync要求、cell=target=独审saved_endpoint；只在comparison副本归一缓存player.cell，另保存旧cell与说明。`movement_raw_verified`必须来自实际独审66/75，不由wrapper布尔本身补证。原68与尾BD照旧再核，不能将位置比较副本冒充原快照。
- 根边界fresh及post_resync在上层接受身份后立即anchor，再做新资产/原包断言；失败后仍保有可清理的自有角色。close先等待已提交显式恢复accepted，自动恢复路径亦等待accepted，只adopt后正常关闭；cleanup_only禁止业务。继承的dispatch snapshot/rollback和OwnedSession guard在放行前清armed、记录may-send请求，超时/部分/错误不自动重发。
- 双prewrite/dispatch均核wrapper/lease、固定预算、当前身份/057、完整root资产前像与budget不变。acquire只201→878，各一，tax100/当次完整quote/body/UUID/槽/revision；确认后根独立重读raw并重建完整purchase body、one_command157、真实prove，才采用receipt。enchant同理经真实refined_enchant_proof。未知receipt不会推进序列。
- 商店门正常允许第一次quote取消关闭后继续approach；未收据pending buy时禁止下一移动。第二笔确认后close以`buycount−1`对应刚完成NPC57，不误落第三商人。总4open/4close/2buy、24move、每商人12限制保留；两笔结束禁止再移动。纯探针覆盖这些关键顺序。
- prepared仅一个当前完整878/201请求；未有confirmed receipt不能resync。resync dispatch先建立recovery/resync_stages，第二次被拒；unknown/automatic cleanup只正常退出。真实source/body仍由root guard与产品共同核，不仅依HTTP200。
- main静态检查保留600秒真int预算、slot/gateway_pid真int、issued UTC和expires精确600秒、prepare距execute<120秒、runtime/lease/wrapper/envelope/deploy/source绑定、当前offline/last_close绑定。source函数包含新SELF、CROSS、META、配置/11pins及prepared三原件；Owned guard每次业务重新核source集合，logout允许清理。未执行这些入口，不宣称已检查当前进程、端口或部署状态。

## 新依赖及验收边界

root私有quote调用传`SimpleNamespace(evasion=True,profile=STRENGTH_PROFILE,sources=STRENGTH_SOURCES)`；prove的临时真实RefinedFlow对象也设置这三字段、last_result/rows/x。与root已约定T1277接口一致，但当前主库实现仍旧，故这里只静态核参数，不调用未集成方法。需集成后用真实两方法及helper做原计划窄整链；缺新属性不是当前产品失败。

后续acquire实际根审必须生成本wrapper所用`acquisition_assets`、`saved_endpoint`、`movement_raw_verified`、完整`close_tail`及绑定report/raw hashes；若尾段有非BD未知包，现tail_floor保守拒，不能临时宽泛白名单。prepared新审计也须原三包与完整资产/SSE。T1265只所选1027/9003/GP保存，不能代替其余全资产前像；本审查不声明新878采购、施用或保存完成。

## 探针

`python3 -B var/t1280/probe.py`：22项通过，原日志`probe-01.log`。只AST提取sha/read/json_equal/config/reviewed_predecessor/tail_floor和纯_bd，读取固定文件；prewrite是原方法AST配明确假的Base/flow/npc/asset_gate，只验证外壳分支/次序/封账，不验证被替换协作者本身。没有wrapper导入、网络、凭据、服务入口或真实游戏状态调用。

报告/probe/原首稿引用/所读源码指纹见`sha256.json`和`source-sha256.json`。本任务停止待root有限集成，未派额外任务。
