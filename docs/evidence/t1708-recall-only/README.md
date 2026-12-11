# T1708 — 显式 prepared023 仅召回候选

仅var候选，未修改公共/Git/实际记录、未登录或执行召回。原T1703 failed及HP178→180拒绝事实保留；未来fresh桥必须由root独立证明939末态，不能由此候选代替。

## 安装与接口

三个同名候选及各自`.patch`交root顺序安装到tests/browser：

- `fireball_growth_once.py`：基于T1705冻结pet_action时序候选。
- `fireball_growth_assets.py`：基于当前公共文件。
- `fireball_growth_motion_ledger.py`：基于当前公共文件。

新增关键字均默认False：`run_growth_once(..., recall_only=False)`、`GrowthAssets(..., recall_only=False)`、`MotionLedger(..., recall_only=False)`；flow的`fresh_scope`也同参数。root仅召回必须三者同时传 `prepared_active=True, map_id='023', recall_only=True`，保持原entry_check/motion_check/真实hooks与HTTPregister接口。没有新的CLI、auth、transport或自动执行入口，ROOT_REVIEWED仍False。

recall_only真值只允许bool；必须prepared023、活动0普通208 Lv20、五口袋0/2/3/4/5，总六宠，HP真整数180..182/MP58，owner20/SP3。flow不允许checkpoint；assets拒从此模式开启后续成长checkpoint。原普通023仍六口袋/满HPMP；原prepared003保持HP182/MP58门。本次living-only是固定验收政策，不声称满HP是原游戏召回要求。

## 执行与证据链

flow经过真实fresh/check后直接跳过整个battle/成员选择/候选等待/攻击/settle分支，调用原wait_idle→实际before_recall→同一pet_action→wait_operation→完整complete。pet_action沿T1705先保存旧before_ui_prepare，再panel/select/preview后读新x.state/context/full hooks.check，冻结完整expected_source。失败零重试，arm/dispatch自然回复竞态仍应拒绝。

GrowthAssets只接受fresh/recall_eligibility/before_recall/recall_prewrite/recall/complete；MotionLedger同样限制stage，register仅recall。原实际command counts、完整raw/SSE、目标以外资产、真实53/8E/67 PetRecall、generation与motion retirement仍原代码核验。不造本epoch8F、summon receipt或observed标志；不造HP/位置/静止证明。pure `fireball_growth_motion.py` 无需改动。

每次recall-only完整资产check另从initial完整14stats沿真实active0 BD逐项核HP/MP单调及max上界；active0 BC/B6/B8不在本零业务政策内，拒绝。此新增窄门不影响原成长模式战斗生命策略。root实际fresh必须独立核HP180/XP75069及完整939→fresh桥；本构造允许之后经已核BD到181/182，不将snapshot或raw67归一。正常退出仍root统一负责。

## 有限检查

运行 `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1708/check.py`，check03.log六组通过，包含：

- 真GrowthAssets+MotionLedger+run_growth_once组合，明确synthetic023/HP180完整入图fixture；生产PetRecall处理53/8E/67、owner_pets真实producer语义与motion retirement，唯一一次recall，无summon/attack/candidate。
- 原BD180→182完整生命周期/资产/motion核验；随后旧完整source不匹配仍拒，未登记HTTP。
- 非recall stage/prewrite/register全部拒、未授权7A command拒；错误map/mode/bool/HP/level/variant/resource拒。
- GP/timer/非源宠/MP改动、无recall宣称complete、原BD生命下降均拒。
- 旧T1641 prepared recall与T1647普通成长两份归档，默认接口完整proof列表和reference与当前公共旧版本逐值相等，不只比较passed。

合成fixture使用已存在T1635 prepared fixture/原生产reducers，只修改合成66地图和active67 HP构造023条件。entry callback明确synthetic exact binding，**不是未来真实fresh桥**。UI、HTTP传输和wait_idle是纯替身；没有浏览器、服务端或新的actual结论。所有原包合成均标明，不把旧003实际称023实际。

首轮check01.log有一个有意义FAIL：原成长健康策略允许原BD HP180→179。`fireball_growth_assets.before-health-fix.py`保留当时候选。按本次recall-only政策追加自然回复窄门后check02通过；check03进一步核旧默认完整proof相等后通过。未改原成长策略或实际failed原件。

## 未决与停止条件

root仍需冻结实际939完整接受/释放及fresh桥、绑定全源码、真实UIidle、独占权限与180秒预算。候选继续沿现flow600秒上限，未扩大root仅召回180秒授权；root应保留更紧外壳预算。任何未知raw/资产/未决receipt/完整source竞态即停止，不能重发。普通召回允许自然clamp仅沿现真实PetRecall/positive_lifecycle证明，不关闭global生命/保存债。
