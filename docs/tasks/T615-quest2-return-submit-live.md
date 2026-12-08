# T615：真实恢复之叶返程提交与恢复

基线bc48f09，独立codex/t615-quest2-return-submit。只新增本任务driver、专项单测及记录；不改公共gateway/web/旧driver/CURRENT/manifest。root唯一实服/API/SQL/Chrome/进程/共享缓存操作者；子任务仅离线实施。当前真实T613成功输入尚未交付，不伪造357或passed输入，不执行游戏。复用T598/T600/T602原Lua与首数值槽消费、T609当前251菜单/UI、T612双门与attempt/public分离、T613窄认证证明。

一次完整交付：根审真实T613已自然采集357并正常关闭 → 正常登录slot2实际023末态 → 023attr101（228..233/63..70实际metadata格）→059attr102（71..78/232..233实际格）→017 → 以125,87导航、只绑定当前实体id/entry_generation及原reported_near → 原菜单1/32 → UI预览/取消零POST → 唯一提交 → 当前42任务2=2+原A7+首个数值357槽实际85扣1 → 全槽/金币/宠物/成长精确核对 → 硬刷新零POST → 一次生产恢复、新66/68/43保持结果并保留旧receipt为历史 → 正常下线。完成后绝不再open251（原分支会写隐藏10，后续未接入）。原GP3000调用是注释，金币必须保持。

总上限160move/900s（业务870s，预留关闭），两个gate允许各B0及0/1个B1，真正切换必须新认证链与新entry。双native路径、当前collision和新75才是移动证据，模拟仅规划/节奏。遇本人相关攻击（包括零伤害）或未知资产变更立即留证停止；没有战斗、拾其它物品、宠物操作、SQL、规则或配置变更。拒绝/结果不明不重发；只能关闭可证明自己的连接，未知自动恢复则标root_action_required，不猜ownership。

## 输入与源冻结

所有参数由root真实归档生成，禁止用历史缺357状态顶替：

- `--leaf-report` / `--leaf-report-sha256`：真实T613 passed、collection_confirmed、完整资产/源冻结与正常关闭通过，actual_game_server/real_browser true、synthetic_events false、无errors/root_action_required；唯一confirmed pickup和唯一before_normal_close完整末态。
- `--leaf-terminal` / `--leaf-terminal-sha256`：实际offline末态，与report除bridge_ms外一致，核close_identity的真实attempt/public/全部Zone/retry。
- `--leaf-proof` / `--leaf-proof-sha256`：root独立JSON，精确绑定`report_sha256/terminal_sha256/source_commit`，`full_other_assets_verified/collection_confirmed`必须true。
- `--leaf-source-commit`：上述实际T613冻结source，与本次T615 source分开。初始成长、HP、金币、全背包/宠物/技能来自真实最后完整state；等级/位置/epoch不写死。首个新66位置须在实际末态reported native segment，位置不能用模拟推定。
- `--source-commit/--loaded-gateway-commit`必须同当前HEAD；`--source-digest`由本driver当前hashes生成。源集合动态读取当前文件字节，不调用旧T613 PINS或固定19cache前像。root lease绑定最新offline SHA/PID/源码与purpose T615。

跨entry宠物仅T373允许96..99差异、完整120B重新PetView解析；同entry逐字段严格。新66未公开的experience/base_experience/next_experience，以及已活着status0缺席，只列unexposed保留原值证据，不宣称经验持久化已验，其它成长不得忽略。

认证局部复用T613纯验证：独立只读SSE在login前建立，phase/login_status/非认证protocol元数据及transport完整关闭留证；全会话初始/唯一resync合计至多一次额外manager0→manager1，必须同连续epoch/retry、LoginRejected、零Zone/选角业务、真实完整login+manager关闭。新T615函数仅将恢复map参数化017，并允许已证明原attempt最多三Zone teardown；新认证仍零handoff及单新Zone。root已同意此局部调整；旧driver和公共契约不改。

## root命令

```sh
python3 -B -m unittest discover -s tests/unit -p test_quest2_return_submit_live_driver.py -v
python3 -B tests/browser/test_quest2_return_submit_live.py --print-source-digest
python3 -B tests/browser/test_quest2_return_submit_live.py \
  --preflight-only --exclusive-root-lease \
  --source-commit ACTUAL_T615_HEAD --loaded-gateway-commit ACTUAL_T615_HEAD \
  --source-digest ACTUAL_T615_DIGEST --gateway-pid ACTUAL_PID --before-epoch ACTUAL_OFFLINE_EPOCH \
  --leaf-source-commit ACTUAL_T613_SOURCE \
  --leaf-report ACTUAL_T613_REPORT --leaf-report-sha256 ACTUAL_REPORT_SHA \
  --leaf-terminal ACTUAL_T613_TERMINAL --leaf-terminal-sha256 ACTUAL_TERMINAL_SHA \
  --leaf-proof ACTUAL_T613_ROOT_PROOF --leaf-proof-sha256 ACTUAL_PROOF_SHA \
  --root-lease ACTUAL_ROOT_LEASE --root-lease-sha256 ACTUAL_LEASE_SHA
```

必须替换为根审实际值。offline preflight通过后，唯一实服运行将`--preflight-only`替换为`--execute-quest2-return-submit-live --output var/t615-return-submit-actual01`；输出必须不存在，不覆盖失败，不自动再跑。root另归档原非认证66/68/43/75/42/A7/85、截图/terminal/proof；报告旧receipt绝不冒充当前ACK。后续选定SQL存档仍待root另验，不宣称隐藏switch原子提交、崩溃耐久或完整1707已完成。

## 里程碑验收与清理

没有独有必要var产物。root在完整可玩里程碑验收且实际集成后，核cherry-pick补丁等价或集成记录、子任务停用、clean且无独有未保存成果，先归档必要报告/原包/图/可复现材料，再清此任务工作树和临时本地分支。保留活跃/待验/未集成果、用户分支、root集成与main，不改main推进方式、不推送。报告简述清理结果和保留原因。复用既有可靠证据，不重复低风险研究/验证或将阶段报告作为审批节点。

## 离线交付验证

22项专项通过，覆盖动态真实输入绑定反例、反向两门四种B1组合/真实metadata空洞及双native、真实75而非模拟ACK、当前NPC代次/near、160总moves（含门后NPC接近）、数值首357槽/余堆逐字段扣一、金币不增、完整资产/零伤害敌方攻击停止、T373跨entry与同entry严格、42/A7/85逐证缺失/历史不补、预览取消与刷新零POST、当前提交写前仍须完整前像、原attempt全部Zone关闭及全会话至多一次认证例外。合成fixture明确仅用于负向和离线验证，不是实服输入或真实成功证据。

`--help`、动态`--print-source-digest`、全局未定义名称静态检查、diff whitespace检查通过。未执行Chrome、HTTP、实服、SSH、SQL、配置读取或实际输入preflight。真实023→059→017返程、成功提交与提交后重登仍待root根审T613采集后唯一执行；没有重复旧默认回归或扩展地图研究。

## root集成审查补充
24576f0→19a4da1。发现NPC实体入场计数与地图入场计数被错误等同；实际T609 near_current251已有实体14/地图4证据。改为验证当前world实体计数范围及派发前完整NPC身份相等，新增真实历史状态回归（仍不冒充新实服）。允许经同一真实成功/SHA/完整资产门禁的T618宠物采集报告作为输入；T613旧报告继续兼容，未知tool拒绝。T618必须先召回至六口袋并真实根审；没有357不会执行。

## root actual01与已有执行器续跑
原失败e238c56与397原包保留，三图返程和32实际75已核，NPC格不可通行导致验证器原中心目标失败，零NPC/经济操作，offline240。已启用NAV现成7..12格邻域候选，原双native/碰撞/无门限制不变。可选 --resume-report/--resume-terminal/--resume-proof 各带-sha256，另 --resume-source-commit；必须全部提供，原leaf三文件仍绑定T627成功材料。根审proof状态verified_return_route_without_submission须绑定原材料SHA、完整当前前像/路径/关闭，且旧请求只login/select/move/logout；仅此种No safe bounded gate/entry route、无未知经济结果才允许017续跑。新fresh240与历史terminal240分开。原failed/false/poisoned保留，不能作为新成功；新成功route声明包含明确历史输入绑定，而非声称重走。32专项4.534s通过，真实提交仍待。

## actual02诊断事件假设修正
冻结a0574a1已真实提交，原失败不重写。生产standalone.py:255只对所列包emit protocol，42/85有实际typed SSE/counters而没有诊断metadata。修复验证器只要求唯一A7诊断与42/85/A7实际计数各+1，并保留精确个人消费/任务/完整receipt三个typed证据。新增15真实原包对应事件测试及计数重复/缺typed反例，33项4.546s通过；原合成fixture错误创建42/85 metadata已纠正。root完整根审另存t615-root-verification-02，不能为补后续验证再次发送任务。
