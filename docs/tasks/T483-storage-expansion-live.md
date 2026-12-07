# T483 正常网页仓库40→50扩容验收驱动

仅离线交付，基线f749aa6，任务分支codex/t483-storage-expansion-live。仅新增driver、对应unit和本文；无生产修改、网络/API/SQL、实际登录或资产动作、进程与资源缓存操作。当前原版规则直接复用T459/T460/T466/T470，正常浏览器与只读导航/点击命中复用T471/T474/T429；没有追加区域研究。

交付单位是正常玩家入口→唯一500000GP消费→真实双证→新目录与页面恢复。root为唯一实服执行者，按依赖自行选择运行时机。用户已授权测试服虚拟资产使用，无需额外500000GP审批；禁止现实支付、DB写、共享中断、无关玩家操作。

## 流程与资产边界

正常Chrome登录一次，显式选择slot0 arlen1707/type0/lv200。新完整02三个角色记录写报告，slot1/2以本次实际完整行保护并在选择前重新核对，绝不拿旧slot2装备/GP当当前事实。主角必须新完整66/68、八个67、完整背包/装备/宠物/技能/任务，地图111；当前GP至少500000。T407仅供离线fixture参考，驱动无历史主角资产比较，不固定旧GP4172224835或[176,116]。

使用普通canvas点击≤16段接近真实NPC89/[134,137]；实际kind5索引动态取得，首次实体未到允许有界等待，错误/重复实体立即失败。复用原navigation/collision/native/点击命中检查，同时只读按world-player.command/live.move当前历史与随动宠slot/generation计算完整actors；不调用command或直接post，不改simulation。每段要求角色75/宠物76、每个改目标actor的新received_ms与实际target/generation、服务器pending清空；最后原reported_near证明完整路径near16。HP/MP自然变化单独容许，原始宠物记录、generation/归属/装备/时效与其余stats冻结；口袋宠HP/MP仍严格保持，所有完整实际字段保留在快照中。

初始显式08只接受owned40/40、stored_gold4200000000、pets空；items为空或仅slot0普通5904×1。若有物品先明确详情读取完整record，附加/协同/时效全0。T477旧未决存入不重发；T482可能已取回，但只看本次fresh目录，不假定其成功。冻结目录与完整详情，后续无普通存取/宠物/库金/物品使用出售/其他消费。

正常quote须实际state3/price500000，正常预览→取消，要求零POST和零游戏业务。重新预览后唯一新purchase请求；receipt必须同epoch/session/generation/revision/NPC、新request_id，实际唯一F7/F8与BE，生产确认模型的F803旧40/40成功+GP精确扣500000两证，原目录仍40且complete=false，不把旧容量当失败或新容量。随后玩家显式新08实际50/50，必要时新代际再读同槽详情；库内容/存金、背包装备、宠物/技能/任务非消费资产保持。

正常hard page.reload只等待生产启动GET config/state/SSE自动恢复，不调用attach/refresh/resume、不写sessionStorage marker、不伪造SSE。同epoch、同transport/一个Zone、零新POST与游戏业务、原收据及新目录不变，正常UI/API核对和安全面板截图。面板只有hidden时才展开，避免T474末尾toggle问题。然后本地close零游戏包、正常logout完整终态。

任一未知/拒绝/不匹配停止，经济绝不重发，不换角色补款、不故障恢复。失败仅35秒/8观察预算正常关闭自己的epoch/角色；所有权不明报root_action_required。当前离线retry允许真实非负值（此前controlled恢复可能retry1），normalclose按明确实际epoch/roles核；新登录仍必须retry0，任何重连都不继续购买。

## root执行命令

先集成、主审、提交最终代码，按root独占启动的实际普通HTTP网关填以下FULL值。新tree无配置缓存是正常现象，不在子任务复制缓存或启动网关。source digest/help/unit只离线；运行需要Playwright与正常Chrome。

```sh
python3 -B -m unittest discover -s tests/unit -p 'test_storage_expansion_live_driver.py' -v
python3 -B tools/check_storage_expansion_live.py --help
python3 -B tools/check_storage_expansion_live.py --print-source-digest
python3 -B tools/check_storage_expansion_live.py --execute --exclusive-root-lease \
  --source-commit FULL_CURRENT_COMMIT --source-digest PRINTED_DIGEST \
  --loaded-gateway-commit FULL_LOADED_COMMIT \
  --gateway-owner-pid ACTUAL_PID --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch ACTUAL_OFFLINE_EPOCH \
  --expected-close-epoch ACTUAL_NORMAL_CLOSE --expected-zone-connections 1 \
  --output var/t483-storage-expansion-01
```

fresh新进程使用`--fresh-start --expected-zone-connections 0`并省略close参数，仅在真实last_close=null时有效；若进程读registry保留close，必须传实际close。CLI不锁旧109/108边界，close必须offline-1。只接受新var/t483目录，禁止覆盖/符号链接/逃逸；重复/缩写选项拒绝。source与Git/loaded gateway和实际HTTP字节全量冻结；PID/cwd/lease为root显式声明，不冒充进程探测证明。

报告记录完整当前roster/选中资产、请求体/阶段、原SSE操作、每步计数/真实移动、前像/收据/新目录、F7分类、UI和面板截图。没有认证原文、token、票据或秘密文件。真实F803/BE归属由生产严格模型收据及实际计数双核，不声称另有raw包捕获或独立顺序证明。

## 验证与未验范围

离线验证：22项driver单测全部通过，包含纯Node执行只读PLAN的三宠目标/generation与幽灵排除，完整资产保护、fresh角色、空/5904两种库前像、旧40双证、精确扣500000、新50内容保持、预算/白名单、未知仅关闭、实际离线retry、真实UI投影及hard reload证据门禁、面板幂等。首轮19项的一项测试fixture在构造runner时提前要求未生成的NPC，改为用完整fixture建runner再提供缺实体观察；没有放宽生产NPC或路径校验。--help/--print-source-digest成功且离线；git diff --check通过。没有本任务实服结果；真实购买资格、NPC实体/移动、报价/唯一扣款、新容量/资产、正常UI与硬reload皆须root实际执行后验收。没有SQL、断线或崩溃/原子性声明；正常路径通过后才另起独立扩容恢复任务。无需为既有T471/T474可靠子范围重复普通存取/重登。

## 里程碑清理

提交后停写，root验收并集成后统一核实际集成/完整补丁等价、agent停用、无未保存独有成果；先归档必要证据与可复现材料（含仅存var的产物），再清任务worktree/临时本地分支。每个有限里程碑执行，不等完整项目结束。保留活跃/未集成/用户/main/当前主集成；不改历史、不对外推送。本离线交付无var实服产物。

## root首次实服失败与修复

sourcee69953d实际01 fresh113从111/[176,116]正常canvas移动一次，真实角色75与三宠76分别1/3，目标170,119及随动目标均返回；驱动误要求所有actor的position_valid并将宠物计为75，结果move超时。尚未F7/报价/购买，自动正常close113/offline114，原failed报告/242源/180Git/98loaded/78HTTP核验完整保留。T486原无阻断结论被实际问题纠正。root仅修改driver谓词：slot0核位置证明，所有槽核target/generation/新received_ms，75和76分别计数，pending为空；采用原实际报告回归及反例，23项通过。生产代码未改，未重发经济动作。下一次从实际offline114/close113继续正常新登录，仍只有一次可执行购买。
