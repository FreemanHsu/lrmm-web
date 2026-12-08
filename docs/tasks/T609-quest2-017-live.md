# T609：从当前017领取任务2、缺叶拒绝及恢复

基线0ac921d。仅新增本有限driver、针对性unit与本记录。root独占实服/API/Chrome/SQL/进程/配置/共享缓存；子任务仅离线。用户已授权全部测试服虚拟资产使用，无需逐笔询问。禁止现实付费、重置存档、改DB/原规则/GM、无关玩家操作及对外推送。

## 当前017闭环

复用T605实际24次75、057→003 B0及003→017 B0+B1与root关闭证据，原T605仍failed；不重走该长路。新鲜gateway offline199→唯一login200/slot2→新01766必须[37,136]，新68/43及六67完整→依据当前可见251[125,87]及实际collision移动靠近→原menu1/2/101预览取消→唯一accept UUID，精确三85清13/14/15、42/2/1与原A7→close→原1/32缺357预览取消→第二唯一action UUID，真实原缺叶rejected且零42/85→close→硬刷新零POST→唯一resync201/new66/68/43→全部13槽/GP282476/六宠保持、prior_session旧收据不补ACK→正常offline202。预期epoch仍以真实返回与close身份核验。不发第三open或hidden10。最多80次真实75移动、600秒；不允许新B0/B1、战斗、拾取或其它经济操作。不猜017旧落点，未知即停止。

## 完整资产与跨entry

T605 before-root-owned-close/offline-final/root-verification及T373固定SHA。每个完整宠120B用PetView逐字段重解析，校验hash/origin/兼容别名、功能字段、投影及槽位。只有首个新entry与唯一恢复entry允许storage_pet.matches_transfer_record所限定96..99及有效generation变化；95/100、真实duration及其他字节不得漂移。原始前后记录完整保留在快照，差异单列pet_packet_local_differences；不改原字节、不称完整120B相同。拿到实际66/68/43后重绑定本entry精确宠记录；同entry、预览、刷新与经济前后不使用跨entry豁免。保留初始16槽参考以精确审三珠消费，其余13槽/装备/GP/HP/MP/成长/技能/SP全比较。

公共报告保持T605契约：passed/quest2_accepted/missing_leaf_rejected/post_accept_reentry_verified/protected_assets_verified/source_hashes_stable/ended_offline/normal_close_verified/cancel_zero_POST/same_session_refresh_zero_POST、accept_receipt/submit_receipt、accept/submit完整前后像、before_normal_close、terminal_state。protected_assets_comparison解释已证四字节范围，不能把跨entry比较声称全原字节相同。实际保存另由root/T610只读验证。

结果不明不重发。cleanup仅本次login或精确本次已发经济请求导致的生产自动恢复；后者需旧attempt完整close、同角色/type/017、单Zone、retry+1/public+1。外国连接、B1或缺close拒绝自动退出；已发logout不重复，未决结果始终保留root_action_required。

## root执行

先集成、冻结最终HEAD、匹配loaded gateway；root在主树重算source digest，确认fresh gateway offline199及独占lease。lease owner=root/status=active/character=1707120702/slot=2/source_commit/loaded_gateway_commit/gateway_pid/before_offline_epoch=199/offline_state_sha256/account_ref='configured test account (not emitted)'/purpose含T609/非空expected_end。仅attestation，不是进程锁。

```sh
python3 -B -m unittest discover -s tests/unit -p test_quest2_017_live_driver.py -v
python3 -B tests/browser/test_quest2_017_live.py --print-source-digest
python3 -B tests/browser/test_quest2_017_live.py --preflight-only \
  --source-commit "$T609_COMMIT" --loaded-gateway-commit "$T609_COMMIT" \
  --source-digest "$T609_DIGEST" --before-epoch 199 --gateway-pid "$T609_PID" \
  --exclusive-root-lease --root-lease var/t609-root-lease.json \
  --root-lease-sha256 "$T609_LEASE_SHA" \
  --offline-state docs/evidence/t605-offline-final-state.json \
  --offline-state-sha256 fd6f538afe4a3de4a3d991291440911766b2baa81b2df6201d4f5a7321e48085
```

实服仅root替换preflight开关为`--execute-quest2-017-live --output var/t609-quest2-017-live-01`；输出必须新var/t609-*目录。import/help/digest/preflight均离线。禁止按旧offline199盲重跑。

## 交付、未验与里程碑清理

13项离线专项最终0.595s全部通过，无skip；覆盖新017基线/首entry重绑定、96..99允许与95/100拒绝、同entry原记录漂移拒绝、全部PetView/真实duration、实际66/68/43归属、原collision有限导航/75与B0B1禁止、80moves/两经济UUID/无第三open、完整receipt/缺叶零42/85、预览取消/刷新、恢复保旧收据、严格cleanup及未决不重发。help/digest离线路径通过；未重跑旧27同构测试或全默认套件。实服017保存落点、网页实际地图/移动、原菜单/三珠消费/缺叶A7、刷新、单次恢复及SQL保存均未由子任务执行，不把合成测试当实服通过。本任务无独有必要var；root在功能里程碑验收及实际补丁等价集成后，先归档必要报告/原包/截图/可复现材料，核任务停止、无未提交或独有成果，再清理本任务树及临时分支。保留活跃/待验/未集成果、用户分支、root主集成与main，不改main策略、不推送。当前已验历史证据复用，只深挖阻塞本闭环的具体未知，不把阶段报告当审批节点。

## root actual01与有限修正
冻结bca1554的actual01未领取：新200实际017/(37,136)完整66/68/43、六宠及网页渲染通过；出生可见范围没有NPC，driver先等待251导致10s超时，零移动/经济，仅login/select/logout三POST，正常cleanup到offline201/close200单zone。failed原件与截图/raw不改，root源SHA/原包/完整前像/目视见evidence/t609-entry-root-verification.json。
root调整为先以原配置125,87作为普通导航目标；只有当次实际可见251身份/位置及near均确认才打开菜单，不合成NPC。新入口绑定最新failed零操作报告与offline201，保留T605原证明为旧基线；新预期202→恢复203→offline204。新增缺NPC导航/出现后绑定/错误位置拒绝和预算专项；14项0.904s通过，零skip。旧13项调用的199仅历史；现--before-epoch201、--offline-state docs/evidence/t609-entry-offline-final-state.json、SHA5b70aaa772baaadf08706b79263cc205d869e4bf304321daa302c42d31aabc23，新的var/t609-root-lease-02.json、var/t609-quest2-017-live-02，重算集成源摘要。已核旧网关61826正常离线后停止，五端口无占用，不重放旧请求。

## root actual02通过
原52cb378→4197abc，root可见范围修正0221ccd后actual02实际passed；新202→8move/当前251→一次领取三珠清13/14/15→缺357原A7拒绝→刷新零POST→一次自有resync203→offline204。10图、源/静态/原包、2新66/68/43、12宠67、5原A7/1任务42/3清槽85、8实际SSE75及预算已root核；capture不包含raw75。原01failed和T605failed不改，root三图目视，evidence/t609-root-verification.json。第一次离线根审误把之后新快照43纳入前次操作窗口，随后按该action.after.last_event_id截止复核，真实报告无需修改。领取002c7d11-e128-4e3a-89fc-e9de1143e80b；缺叶拒绝d6c80c28-bd2e-4f83-a10a-e2562a673f7d。最终017/11387、GP282476、13槽六宠；T610存档待。
