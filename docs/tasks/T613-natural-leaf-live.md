# T613 · 023自然恢复之叶有限可玩采集

仅新增本driver、专项测试和本记录；基线92210dc。复用T587/T589/T591普通战斗/85+本人87/战后位置污染恢复、T609完整宠物跨entry窄比较。无网关、UI、旧driver、缓存或配置改动；子agent无实服访问。root唯一实际执行者。

交付单元：实际T612通行/恢复已根审 → slot2正常登录当前023 → 当前完整197实体（不按出生框过滤）→ 有限普通攻击/服务端正伤害与死亡 → 自然70（记录混合核心与其它普通物品，不拾取）→ 本次归因普通357 → 正常拾取UI触发一次自有恢复/重选 → 唯一81及85+本人87、完整数量槽位核对 → 正常下线。任务2保持进行中，不提交任务。

一次最多1只197、20秒战斗、40次移动含stop、600秒会话预留30秒关闭；半血/死亡、代次变化、未知资产、未知拾取结果停止。初始无当前197时，只从当前023完整collision的原metadata layer4真实可通行格中选最多3个搜索goal，每goal最多8段；不等待全图NPC、不造墙、不跨metadata>=100门。移动使用当前collision/两条原native路径和实际75，模拟只提供规划参考。对已见197最多8段无门接近，攻击前同样核实际reported与paced reference的两条原native路径，最多25格。无成长加点、HP药水、宠物召唤或核心拾取POST。

70未携带owner/monster id。driver只接受本次唯一目标的主人正伤害和唯一死亡之后2秒/2格内的新357、无其它可见死亡或目标外来正伤害、无旧drop id复用。证据标记为观测事件关联，不宣称协议owner标签证明；有歧义即partial。跨自有恢复必须重新看到同id/kind/item/count/cell的当前新generation，旧代次不复用。自然随机未得357、有限搜寻/攻击不足均partial，保留真实样本，不构造概率分母或无限重试。旧拾取结果不明仅已有生产恢复/关闭，不再次pickup。

完整金币与自然B6/B8/BC/BD/46按实际SSE链重建；增长必须有本次主人正伤害/死亡依据，不估计奖励或忽略其它角色字段。六宠同entry严格全记录；跨entry仅T373已证96..99窄差异，完整120字节每次重解析并保留差异。经验在新66未公开的字段只列unexposed，不宣称持久化已证。唯一恢复发生于拾取前，拾取后重登/SQL仍待后续真实继续任务验证。

## 输入和root执行契约

尚无实际T612成功输入，不能伪造preflight或标实服通过。全部运行参数从root真实归档产生：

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
