# T613 · 023自然恢复之叶有限可玩采集

仅新增本driver、专项测试和本记录；基线92210dc。复用T587/T589/T591普通战斗/85+本人87/战后位置污染恢复、T609完整宠物跨entry窄比较。无网关、UI、旧driver、缓存或配置改动；子agent无实服访问。root唯一实际执行者。

交付单元：实际T612通行/恢复已根审 → slot2正常登录当前023 → 当前完整197实体（不按出生框过滤）→ 有限普通攻击/服务端正伤害与死亡 → 自然70（记录混合核心与其它普通物品，不拾取）→ 本次归因普通357 → 正常拾取UI触发一次自有恢复/重选 → 唯一81及85+本人87、完整数量槽位核对 → 正常下线。任务2保持进行中，不提交任务。

一次最多攻击1只197、20秒战斗、40次移动含stop、600秒会话预留30秒关闭；半血/死亡、攻击后的代次变化、未知资产、未知拾取结果停止。攻击前搜寻/接近共最多24段、3个当前(epoch,key,generation)候选；无当前197时可从当前023完整collision原metadata layer4真实可通行格中取最多3个搜索goal。丢失的实体只留下最后真实cell作为导航goal，旧身份不能攻击；重新出现须选当前代次并计入候选预算。不等待全图NPC、不造墙、不跨metadata>=100门。移动使用当前collision/两条原native路径和实际75，模拟只提供规划参考。攻击前同样核实际reported与paced reference的两条原native路径，最多25格。无成长加点、HP药水、宠物召唤或核心拾取POST。

70未携带owner/monster id。driver只接受本次唯一目标的主人正伤害和唯一死亡之后2秒/2格内的新357、无其它可见死亡或目标外来正伤害、无旧drop id复用。证据标记为观测事件关联，不宣称协议owner标签证明；有歧义即partial。跨自有恢复必须重新看到同id/kind/item/count/cell的当前新generation，旧代次不复用。自然随机未得357、有限搜寻/攻击不足均partial，保留真实样本，不构造概率分母或无限重试。旧拾取结果不明仅已有生产恢复/关闭，不再次pickup。

完整金币与自然B6/B8/BC/BD/46按实际SSE链重建；增长必须有本次主人正伤害/死亡依据，不估计奖励或忽略其它角色字段。六宠同entry严格全记录；跨entry仅T373已证96..99窄差异，完整120字节每次重解析并保留差异。经验在新66未公开的字段只列unexposed，不宣称持久化已证。唯一恢复发生于拾取前，拾取后重登/SQL仍待后续真实继续任务验证。

## 输入和root执行契约

首版交付时尚无实际T612成功输入，未伪造preflight或标实服通过；后续actual01与续跑契约见下节。全部运行参数从root真实归档产生：

- `--route-report` / `--route-report-sha256`：实际T612 report；必须tool T612、passed、actual_game_server/real_browser true、synthetic_events false、source_hashes_stable/protected_assets_verified/route_verified/recovery_verified/ended_offline/normal_close_verified true、无errors/root_action_required。
- `--route-terminal` / `--route-terminal-sha256`：实际正常关闭末态；除bridge_ms与report.terminal_state一致，close_identity精确核验。
- `--route-proof` / `--route-proof-sha256`：root独立审验JSON，绑定report_sha256/terminal_sha256/source_commit，并有full_other_assets_verified/route_verified/recovery_verified true。
- `--route-source-commit`：T612实际冻结source；与T613执行新source分开。起始before_epoch由真实terminal读取。`before_normal_close`唯一完整023末态为资产参考，初始新66位置仅接受其最后实际reported native path，不写死历史坐标。
- T613自身`--source-commit`、`--loaded-gateway-commit`必须等于当前HEAD，`--source-digest`来自本driver `--print-source-digest`。gateway_pid、root lease、fresh offline必须根审实际一致。所有source/static/input SHA执行前及途中冻结。

root命令模板（占位符必须替换实际值，不是可伪造输入）：

```sh
python3 -B tests/browser/test_natural_leaf_live.py --help
python3 -B tests/browser/test_natural_leaf_live.py --print-source-digest
python3 -B tests/browser/test_natural_leaf_live.py \
  --preflight-only --exclusive-root-lease \
  --source-commit ACTUAL_T613_HEAD --loaded-gateway-commit ACTUAL_T613_HEAD \
  --source-digest ACTUAL_T613_DIGEST --gateway-pid ACTUAL_PID --before-epoch ACTUAL_OFFLINE_EPOCH \
  --route-source-commit ACTUAL_T612_SOURCE \
  --route-report ACTUAL_T612_REPORT --route-report-sha256 ACTUAL_REPORT_SHA \
  --route-terminal ACTUAL_T612_TERMINAL --route-terminal-sha256 ACTUAL_TERMINAL_SHA \
  --route-proof ACTUAL_T612_ROOT_PROOF --route-proof-sha256 ACTUAL_PROOF_SHA \
  --root-lease ACTUAL_ROOT_LEASE --root-lease-sha256 ACTUAL_LEASE_SHA
```

通过后使用同样真实参数，将`--preflight-only`换成`--execute-natural-leaf-live --output var/t613-natural-leaf-actual01`；输出必须不存在。root原非认证抓包审验需核66/68/43、实际75、7B正伤害/死亡、70、B6/B8/BE、81/85/本人87并归档截图/terminal/proof。单一实际采集不代表任务2完成，未验证的保存边界不得扩大。

## 离线验证

专项为合成当前023状态/负向变更与已归档T587真实自然成长链重放，无浏览器/网络/账号读取。测试不模拟实服成功；真实T612输入、023战斗能力、随机357、拾取和恢复均由root后续执行。

离线专项最终20项通过（约1.3秒）；`--help`、`--print-source-digest`及全局未定义名称静态检查通过。未运行Chrome、HTTP、SSH、SQL、实服或实际输入preflight。


## actual01 后有限修复

root冻结2953b6f的actual01仍为failed，原报告不改写：213入023/[220,66]、当前197 key4:175 generation8 HP57/57，[203,78]，实际一75到target[208,66]，零attack/pickup；恢复214 manager result0后production215 result1入图，旧driver因额外retry退出。root以215完整资产和正常logout到216收尾，证明为`t613-root-verification-01.json`，不把根审收尾当作原driver通过。

接近阻碍已用actual01 `before_resync` 原collision离线复现：reported[220,66]→[203,78] native为stalled/21格；paced[208,66]→[203,78]为stalled/9格，均无门。当前普通安全导航可给下一段[196,66]。旧代码仅凭target距离≤12尝试攻击proof，失败立即Partial；本修复在原8段上限内继续原安全导航取得新75，仍保持攻击双native≤25、完整collision和metadata禁门。每次阻碍保留原target/motion/error；任何Partial在resync前落`stop_reason_before_recovery`和`stop_reason`，恢复再失败也不丢失原因。

认证只增加本driver的有限观测适配：正常登录前建立独立只读生产SSE，保留phase/login_status及不含内容的protocol元数据；认证等待每次保存transport与packet_counts。全会话初始登录和唯一自有resync合计最多一次额外manager认证，必须同一连续epoch/retry链上的valid manager result0、同段LoginRejected、零Zone/零选角业务、实际complete login+manager关闭，下一段实际result1。自有恢复还必须已记录原login+manager+zone complete关闭；未捕获任一关闭、result2/未知结果、其它异常/第二次额外重连均不放行。实际字段完整核验后才更新owned epoch，正常业务wait仍严格原retry门禁。production登录规则与重试机制没有修改。

actual01没有留出213完整close快照，新认证门禁会拒绝把其历史轨迹当作完整新门禁证明。新的续跑仅根据独立根审当前215/216前像，另以六文件及SHA绑定，不伪造T612 passed：

- `--continuation-report docs/evidence/t613-natural-leaf-actual01/report.json`
- `--continuation-before-close docs/evidence/t613-before-root-close.json`
- `--continuation-terminal docs/evidence/t613-offline-final-state-01.json`
- `--continuation-root-close docs/evidence/t613-root-close-01.json`
- `--continuation-proof docs/evidence/t613-root-verification-01.json`
- `--continuation-lifecycle docs/evidence/t613-natural-leaf-actual01/login-lifecycle.json`

以上各参数须同时给同名`-sha256`，另给`--continuation-source-commit 2953b6ff8a20da4944e1b457c6f22d2b429ca41e`；原T612的route-report/terminal/proof/source参数仍保留且与actual01继承绑定完全一致。root-close中attempt214/215字段名是此份已归档根审的原字段，不作为下一次运行epoch常量。`--before-epoch`及lease的offline SHA此时用实际continuation terminal（当前216），新66位置从215实际reported native path求得[208,66]。新T613 source、digest、PID和lease仍由root当前冻结值填写；通过offline preflight后按原命令执行唯一新output。

专项使用Git不可变归档2b2b2fba646e80e5819d448bb4a4c31152a8e944中的实际report/close/proof及合成认证反例，未再次实服操作。没有扩大为通用登录重构，也没有放宽任何战斗/经济结果、source冻结或未知资产门禁。

本轮31专项全部通过（2.759秒），包括actual01原collision重放、有限接近、两处认证边界的0→1与缺失close/Zone业务/第二额外重连反例、早期只读SSE事件收集、部分报告续跑资产及源绑定。`--help`、动态digest、静态未定义名称检查及diff whitespace检查通过。未访问实服、Chrome、HTTP、SSH或SQL。


## actual02 后有限视野重选

实际02冻结bc48f09，报告保持normal partial：初始217 manager0完整close→218 manager1选角，023[208,66]；3实际75到[196,67]、[184,72]、[175,84]，绕山壁时原197 key4:166/gen7/[205,77]离开视野，零attack/pickup。唯一恢复219完整原218关闭、66/68/43及六宠保持，正常offline220/retry2。root独立证明`t613-root-verification-02.json`为`verified_partial_approach_recovery`，不声称已战斗或掉落成功。

本次仅修改攻击前搜寻：`approach_enemy()`统一至多3个当前候选和24段导航，所有段仍计入40move全局上限。丢失后记录`precombat_search.lost`和最后真实cell、清除攻击binding；没有其它当前197时沿该cell正常导航，抵达仍未见才按真实layer4继续有限搜寻。有新当前197则重新校验完整实体/HP/代次并计入候选。仅当前实体通过双native无门proof才能返回给唯一fight。发出attack后的原身份、代次、20秒和半血检查原样保留，不允许战斗途中换目标。

latest normal partial采用最小三文件+SHA与源参数，原T612 route三份仍保留校验；不再要求重复提供failed01六文件：

```sh
--partial-report docs/evidence/t613-natural-leaf-actual02/report.json \
--partial-report-sha256 ACTUAL02_REPORT_SHA \
--partial-terminal docs/evidence/t613-offline-final-state-02.json \
--partial-terminal-sha256 ACTUAL02_TERMINAL_SHA \
--partial-proof docs/evidence/t613-root-verification-02.json \
--partial-proof-sha256 ACTUAL02_ROOT_PROOF_SHA \
--partial-source-commit bc48f09adc8f5cd16682475c8f6295df1d6e0860
```

以上追加到原root source/digest/PID/lease与T612 route参数，`--before-epoch`及lease offline SHA取最新partial terminal（当前220）。正常partial与旧`--continuation-*`六文件模式互斥；failed01支持仍保留。新preflight要求独立root report/terminal/source绑定、normal partial且无错误/poison/战斗/拾取、真实moves计数、完整前后资产和恢复/normalclose链，以及与原T612完全一致的继承route绑定。最新完整`before_normal_close`产生前像与原reported path，当前为[175,84]；不重走T612或改写旧报告。旧缓存/旧source依原冻结proof承接，当前source/digest继续动态冻结。

本轮36专项全部通过（4.385秒）：包括aa1be378104459f5632ec57307afc93fd628fcb4不可变actual02失去视野后仅导航重放、重选新generation而旧generation禁止攻击、3候选/24段与发出attack后禁止重选、normal partial三文件绑定及其资产/经济/错误反例、220最新preflight与双模式互斥。原认证和85/87等专项保持通过；help/静态未定义名称/diff检查通过。仅离线工作，未访问实服、Chrome、HTTP、SSH或SQL。
