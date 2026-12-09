# T928 · 共享宠技driver的现有543正常出战准备

基线为包含本文的root提交，派发精确SHA。只有限扩tests/browser/test_pet_target_live.py和对应tests/unit/test_pet_active_family_live_driver.py，可另新窄unit及本task；不可修改生产公共接口、web、配置检查工具或共享记录。必读CURRENT/CONTRACTS、T919/T923/T926、现driver和正常pet-ui控制/API、已有召唤收回raw/lifecycle证明与现OwnedSession。root独占实服/Chrome/SQL/网关；本任务只能离线，禁止外部操作或共享cache。

已实现并核现库543Lv200/state0→19lv7/50MP/8格/5000ms。arlen历史524在114[63,193]，活动0/1318、1/2035、2/2034；口袋0/1/2为543Lv200 state0、3/4为419，八宠；这是历史，实服必须fresh核全记录。唯一预备路径：正常UI收回活动0/1318到当次首空口袋5（严格冻结前像及8E/53等实际双证），再正常UI召唤原口袋0/543到活动0（8F/BC实际完整当前属性确认）。每步只一次，原request与实际记录/槽位身份一致后才进下一步。禁止直接改pets/代际、GM、伪造life/MP。当前资产全部虚拟测试已授权，但任何结果不明只同步/结束，不自动逆操作或重试。

准备后复用现一次负向宠技正常目标预览/取消/单次确认、原99/MP证明及确认前/后战斗分界、独立每宠CD、恢复零重发/正常重登/退出。profile固定own-pet19-level7-v1、slot0；三原15/21活动及旧20/3级路径不回归。原19不需要45。保留真实随机0/1/14，绝不刷成功。未明确结果不能继续出战管理。

结束默认保留543活动0、1318口袋5，完整记录这一显式玩家管理结果与全部宠记录/数量/槽位/装备/GP；不额外换回制造无必要经济动作。准备前后须精确核唯一受控存储转移及原记录归属，不能把任意宠物/槽位差异从资产比较删除；后续以完成准备的fresh前像作施法比较，普通HPMP/时效单列。新头像/原动画若缺单列，不以假素材冒充。

离线测试：现归档真实初态＋明确合成控制包验证两步顺序、正常停止、单次发送、错误槽/身份/代际/缺证/中断不能推进，准备后真实profile能力进入19而不借20；既有driver专项保持。复用既有管理/skill工具，禁止复制另一整套登录/恢复驱动或宽泛重构。必要源加入EXTRA以冻结实服。交付提交、测试和未实服边界/独有var，完成即停止待root验收。


## 离线交付（待 root 唯一实际执行）

既有 `test_pet_target_live.py` 增加固定 `own-pet19-level7-v1`，只接受全新 `var/t928-pet19-actualNN`；拒绝revive-first和reconcile-from。正常arlen fresh入口、原完整八宠前像开始，首次实际UI收回活动0/1318到首空5，再UI召唤原口袋0/543到活动0。两次均预留单次attempt latch，即使点击超时未捕获HTTP也不能重试；部分准备失败不再进入移动/施法准备，也不逆操作。

复用原 `PetLifecycle`、`PetRecall`、`PetSummon` 和 `_rows`：每次发送前从本entry实际66后的全部相关RX重放到冻结快照，精确比完整pets/generation/revision；发送后只接受原source/request/epoch/slot对应的confirmed、唯一8C或8D TX增量，以及实际53→8E→完整67或8F→完整BC。重放结果必须精确等于当前全部记录。额外转换、错身份/代际/槽、缺包、未决、换epoch皆停止。新6E自宠状态变化保守停供root审；不伪造packet67或从重登补ACK。

每步保留完整原始资产差异，仅将已原包证明的那一条存储转移作为显式预期，其它宠/槽/装备/GP/物品/技能/44仍按共享资产检查保护。完成准备后冻结新的完整施法前像；原口袋0/543的origin在正常召唤后仍是实际旧67，恢复时只对这一明确地址转换做比较归一，身份字节及当前槽仍严格保留。普通HPMP、既有计时项按原分类保存；任何未支持的装备时效/非生命变化保留并停，不广泛忽略。

原有有限目标接近、真实UI预览/取消零POST、一次19、同宠相邻50MP/99以及确认前后战斗边界、每宠CD、恢复零重发/正常重登/退出全部复用。19无需45、不借20能力或音画。无论真实0/1/14都不刷结果。结束默认保留543活动0/1318口袋5，报告明确 `retained_preparation`；不额外换回。实际宠19结果、换宠与恢复仍未验，不能据离线测试标完整。

验证：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest -q test_pet_target_live_driver test_pet_family_live_driver test_pet_active_family_live_driver test_pet19_preparation_live_driver`，50项通过（原41＋新9）。新专项读取归档实际524前像及原包重放；所有新控制包和19结果明确合成。覆盖两步顺序、正常UI调用、精确资产、错误槽/身份/代际/缺证/中断、单次超时锁、三种随机结果、完整一次施法→恢复→重登且无换回；旧20/3级/活动15/21保留。`git diff --check`通过。

仅修改共享driver、新窄unit、本task；没有生产/web/config/cache/CURRENT改动，没有Chrome、网络、SQL、API、网关或游戏操作。无独有var；临时编辑草稿在系统tmp，不是必要证据。提交后停止待root验收；后续实服只由root执行。

Root实际01/源fa2e1a9d完成两次管理与一次移动、532恢复；zero98，因1318新口袋time96..99归零停止，offline533。原failed/139原包保留，257源码/9缓存和实际双证/全记录已独审，证据evidence/t928-pet19-actual01。T270既有时效元数据范围支持这次零duration/time归零解释；不扩大字段豁免，不重做准备。共享driver新增显式prepared-from，须根验归档hash/已完成准备/零cast/正常退出、fresh已准备布局及资产比较后才走原单次施法；准备函数该分支零管理写入。52专项包含真实01初态、无再次管理、错布局/经济变化拒绝及profile限制。新反例测试首次在构造session时先触发身份拒绝，已调整测试构造顺序，未改产品守卫。
