# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。**整体未完成，不报整体百分比。** [功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[统一进展](PROGRESS.md)。本轮完整历史/旧资产见[tasks/T482-483-current-history.md](tasks/T482-483-current-history.md)，再前一轮见[tasks/T459-478-current-history.md](tasks/T459-478-current-history.md)。

## 仓库与协作规则

主库`/Users/jun/Repos/lrmm-web`，主集成`codex/1707-complete-client`，main143063a保留、无远程。实际HEAD与修改以Git为准；不回退、不重复迁移。配置/资源可用，不需Windows客户端运行。

用户已长期授权全部测试服虚拟资产使用，不再逐物审批；仍禁止现实付费、角色/存档删除重置、DB/服务端规则/概率/GM写、影响共享或无关玩家、公开服务。root唯一实服/API/SQL/进程/缓存操作者；短期agent仅独立离线任务，公共接口归属明确。优先完整可玩功能与可靠证据复用，不为绿色报告重复经济动作。

每个有限里程碑核验停写、实际集成及完整binary补丁等价、无未保存独有成果，归档必要ignored产物与verified bundle后清临时树/分支/附件；保留main、主集成、用户/活跃/未集成任务。子任务验收不等于整体功能完成。

## 当前运行和操作权

- 自有正常网关PID57817、工具session42991，cwd主库、loaded source5326b35，`scripts/start.sh`启动，loopback18800及四个自有SSH转发。生产Python自此前79dc9c8未变。不要停止未知进程或争端口。
- 最新实际GET **offline116/retry0/world=null**，正常close115完整login/manager/zone、zone_connections0。T48302 wrapper退出0，角色已下线，`var/t483-root-lease.json` released；没有未决游戏操作。持久代数按下一次新查为准。
- 当前没有SQL console操作未决；最近T47502单fresh console正常logout。T488尚未执行SQL。下一恢复Probe前root须先正常offline证明、核自有PID/cwd并安全停网关；不能并行实服或盲用旧epoch。
- 已执行请求不得重发：T477存入532dc2ce-f98a-431b-ad0d-d17a1b4dec64仍unconfirmed；T482取回404882a1-6245-45e8-8345-832d849229f5仍unconfirmed；T483购买3d3c2e79-9a7e-4061-8673-e620d0f443fc已confirmed。旧T471存取、奖励/成长/技能/806购买/8115复活均沿历史禁止重发。

## 最近验收与边界

- T482 source44b812f：新取回真实production85目标单证后cut，110→111同角色完整66/68及新08空库，5904回背包3；125源/Git与全部public仅新增物品逐字段一致，旧receipt精确unconfirmed/prior_session，3.2秒迟timer不回填/重发，F7严格2open+1detail+1withdraw，normalclose111/offline112。T485独立接受，evidence/t482-root-verification.json；不称原请求confirmed/SQL/浏览器/崩溃/原子性。
- T48301 sourcee69953d：正常移动返回角色75×1、三宠76×3，driver错误要求宠物位置证明且计全部75而超时；零F7/报价/购买，正常close113/offline114。原failed报告和T486纠正结论保留。root修正仅driver：slot0位置证明、各槽target/generation/新received_ms，75/76分别计数、pending为空；23专项含原实际shape和反例通过。
- T48302 source2d86cee：正常Chrome159，五段canvas/角色75×5/三宠76×15至111/[144,127]，NPC89动态5:4。唯一500000GP购买，4172224835→4171724835，F803旧40+BE双证confirmed，再显式08读50/50，空items/pets及存金4200000000保持。预览取消POST9→9，硬刷新同115/transport POST11→11，正常localclose零业务、normalclose115/offline116。242源/180Git/98loaded/78HTTP/五图主核，T487独立比较21public/UI快照接受；evidence/t483-storage-expansion-02及t483-root-verification-02.json。**尚无本次SQL/扩容断线恢复/原子性声明。**
- root修复截图中的两处显示：已明确读新容量后收据显示容量已同步；刷新恢复当前仓库管理员选择与目录提示。仅UI，无新请求或资产变化，storage UI专项通过；新UI尚未另跑实服，不把02旧图冒充修复后。
- 旧可靠正常存取/硬刷新/T475所选SQL/生产默认3857Python+Node资源等验证沿历史入口复用，不重跑无变化生产仅凑次数。

## 活跃任务和下一步

- **T488所选保存实测及独立验收通过、已清理任务树**：树`/Users/jun/.codex/worktrees/t488/lrmm-web`，分支`codex/t488-storage-expansion-save`，基线aaf70f0。固定主角slot0，核本次扩容state4、GP4171724835、空物品库/存金42亿必要保存字段，复用T475单fresh console有限SELECT。四新文件；root额外授权其独占修改`tools/check_storage_save.py`最小keyword-only参数化，默认T475语义不变。无实服权，交付主审后root单次SQL。
- **T489已交付、主审及T492独审中**：树`/Users/jun/.codex/worktrees/t489/lrmm-web`，分支`codex/t489-storage-expansion-recovery`，同基线。仅四个新Probe/wrapper/test/task文件，准备主角新state4/2500000GP→60扩容单证切断恢复，严格不是旧500000购买重发。先完整fresh前像/新目录报价，一次intent、单证后自有cut、一次重入、新60及精确GP、旧receipt不补证、正常下线。切点须production及服务端依据，切不中停止不重发；实际尚未执行。root将在T488后安排。
- **T490纯模型已主验集成、树已清理，尚未上线**：树`/Users/jun/.codex/worktrees/t490/lrmm-web`，分支`codex/t490-storage-stack-model`，基线6359cb9。仅storage_transfer纯模型、新专项及任务文档，增加可选可信stack_limit的普通无附加/时效堆叠双域确认，默认原普通单件不变；不改会话/UI/资格profile，不上线或实服。root待后续完整正常堆叠入口集成，不能把纯模型当完整支持。
- root继续集成/独审/验收与正常UI完善。仓库其他物品/堆叠/宠物/金币等完整矩阵仍待，不移出范围。

## 当前角色资产

**arlen1707 slot0**：最近T48302 epoch115，lv200；最后真实移动target111/[144,127]，三宠target145,126/146,126/147,126（public.player.cell仍入图170,119，不当作当前位置或失败）。GP4171724835。完整20bag/11equip/8pets(3active5pocket)/18skills/SP90/任务169在报告；背包装备/技能/口袋宠原记录全保持，仅三出战宠HP/MP自然恢复和投影元数据变化。3704bag18×985、equip6=9004附加8/10协同194/24、bag19空；6162bag5×1、107bag6×3、170bag10×1、806bag17×1未用，equip11=9485时效沿报告。共享仓库**50/50、物品/宠物空、stored_gold4200000000**。尚无新SQL保存证明。

**1707120702 slot2**：最近T482 epoch111，057/[75,92]、lv6/HP22/22/MP15/GP9000/free24/SP1，回避术skill1lv1累计4SP；12背包含3=5904×1，其他0=8326×1(duration10800)、1=8593×99、2=8115×10、4..6=5905..5907、7/8=5908、9/10=5909、11=5910各1；无装备/出战宠/任务，六口袋宠原记录未变。T483仅对共享仓库扩容，本角色本批未再登录。

**1707120701 slot1**：本轮未操作，最新T384/T370 lv1/GP275、8115bag2×9、5904已售、六宠无出战，详细沿历史。旧购买和复活已完成，不重复。

## 本里程碑清理

T482、T483各1树/临时分支/附件已清，完整patch等价与verified bundle、无独有产物证据分别evidence/t482-worktree-cleanup.json及t483-worktree-cleanup.json。T483报告五图全部先归档。保留main、主集成、活跃T488/T489；后新增T490模型树。此前T461等10树及T475/T477清理沿历史，不重复清。

T489契约澄清：按真实production购买abnormal规则，F803单证后旧结果为conflict/prior_session（零证据才unconfirmed），不改生产或伪造状态；当前资产核对仍与旧ACK分离。T460已确认服务端F803旧容量→BE→更新state顺序，选择F803后cut有依据。详CONTRACTS最新补充。

T488 4cb7ba7→cdd235c，18新+27旧T475+16传输共61离线通过，root复跑前45通过，提交字节preflight通过。T491无阻断，复用既有console生命周期证据。root接下来按实际offline116/close115独占执行8固定SELECT，尚未执行。

T488实际source4a78a20，单fresh console八SELECT通过：state4、主角GP4171724835、存金42亿、前后空items全匹配，18offline116/close115样本不变，正常logout、非provisional。31源/current/Git根核与T491独立结果accept；证据evidence/t488-storage-expansion-save-01.json及t488-root-verification-01.json。1树/分支/附件已清，补丁等价/bundle归档，保留T489/T490。此SQL仅对应下一档购买前的state4，不是未来60格的新保存证明。
T489交付7eab908，33新+33购买回归通过，四新文件无production改动；跨entry active67仅82..85自然HPMP可变且实际hash/origin自洽，其余116B及pocket120B严格，同entry不变。T490交付1075500+a34a25c，291仓库测试通过，4原代码持久窗口899B补齐；尚未集成/上线，任务树保留有待集成果。

T489执行前：root实际GET确认offline116/close115，再核PID57817/cwd/命令后SIGTERM仅空闲自有gateway；session42991退出143，五端口18800/34005/33286/33167/33168均无监听、持久116ready。当前无普通HTTP网关或在线角色，root lease var/t489-root-lease.json active，准备独占Probe。T492独立无阻断/7纯检查通过，root33专项通过，T489 7eab908→3f29586。下一次是新2500000请求，不重做旧500000。

T48901实际sourceccd5c02在fresh117完整66/8pet67/68后的前像比较停止：6背包type2时效少1037秒、3装备type1少9秒，其他稳定资产/GP4171724835/位置144,127不变，宠物raw120B全部与旧原文相同，仅active投影HPMP恢复到新67。未发任何F7、未创建购买intent/cut；正常close117/offline118，wrapper1。原报告/125+源逐字核验归档evidence/t489-expansion-recovery-01，具体rootproof t489-root-verification-01.json。T252已有秒量纲及type1装备/type2背包路径，12个当前限时ID的原静态行已持久归档t489-timed-profile-source.json（非新SQL）。接下来只修驱动跨重登的有限时效比较，不改服务器/资产或盲重发。当前无网关，lease released。

T490两提交1075500→64a0aec、a34a25c→7e15a42已集成；root36transfer专项通过，4窗899B与原ELF逐字节一致。只增加内部可选stack_limit、默认单件与public形状不变，尚无资格profile/会话/UI调用。1树/分支/附件清理、两patch等价/bundle归档，evidence/t490-model-review.json及t490-worktree-cleanup.json。
T493活跃：树/Users/jun/.codex/worktrees/t493/lrmm-web，base9609bfe；仅修T489driver/test并任务文档，已确认profile下跨entry按真实观测时间预算验证递减，type1口袋不减、未知或增长/超预算拒绝。下一次最早offline118/close117，当前五端口无监听/registry118ready已核，未发新购买。

并行后续：T494树/codex/t494-storage-stack-profile（base54f9cee）只实现固定8115三步只读资格工具，无网络/SQL权；T495树/codex/t495-storage-quantity-ui（同base）只改storage-ui及JS专项/任务文档，实现可信stack_limits下数量预览，保持旧接口，不改index/gateway。root T496仅会话内部stack_limit hook接线，默认None/Standalone5904未启用新物品；3新+15旧会话测试通过。公共cap约定见CONTRACTS，待T494实际配置及T495集成后才验正常堆叠。T493恢复修复优先，三项均无实服权。

T493 1c3cc476→65834a7已集成，root39专项通过，T497独审无阻断，evidence/t497-duration-review.json。准备T48902：实际前次terminal offline118/close117已另存，registry118ready，旧PID57817不存在、五端口无监听。此次仅一次新2500000GP扩容与单证恢复；没有新购买已发生。T495界面9bc0c8c已交付待集成，T494工具待交付，均无实服操作。
