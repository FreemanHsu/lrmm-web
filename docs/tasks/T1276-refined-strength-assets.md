# T1276 · 固定878有限资产守卫

基线a8448c7d，按T1275合同仅扩展现`tests/browser/refined_attack_assets.py`，新增`tests/unit/test_refined_strength_assets.py`。公开`asset_observation(initial, previous, state, receipts, *, mode=None, profile_id=ATTACK_PROFILE)`保持；封闭支持876/877/878，878必须显式acquisition/prepared。完整六能力准入由既有流程current负责，本纯资产helper不声明原RX/SSE或保存已核。

取得分支复用877的两笔普通购买，只允许201→878，各一次真实OrdinaryPurchase完整收据，动态首空、NPC33/57、税100、唯一目录报价、2500/5000000上限和逐笔GP核同。初始无普通201/任何878、至少两空及5002500预算；057同entry、600秒/24移动门保持。prepared只选唯一普通201和普通878，真实EquipmentEnchant三证完整8/1才归一，count1清槽/多件扣1均核；零旅行、原owner budget固定和完整恢复后的空当前operation保持。未知/部分/错option/结果2/3/4不能归一或补ACK。

既有两个附加201的全八字段保持，fixture明确2/1与4/1；8593/876/1018/1027、9003/9004及其它库存/GP/XP/SP/free_points/effects、八口袋原120B与decoded、九timer均沿既有全资产守卫。每笔before/after及前写观测单独验证，不能靠后续归一隐藏中间改变。`_normalize`及T1174完整前写窗逐字保持，原timer与跨entry包局部例外没有改动；未增加rows参数、时限容差或共享时效重构。

## 有限离线验证

`PYTHONPATH=tests/unit:tests/browser:gateway python3 -B -m unittest test_refined_strength_assets test_refined_attack_assets test_refined_evasion_assets`：12新+27旧=39项通过，日志`var/t1276/assets-02.log`。首轮`assets-01.log`保留：新测试错误用了player.xp和非成功C4的非空target_slot，修正为真实experience及None；未修改产品或放宽资产门。无需改旧测试断言。

旧876初始/prepared与877取得/prepared四组真实模型输出在改前后完整相等，见`compatibility.json`和`old-results.json`；原helper全文保留`helper-before.py`。公开函数参数AST、`_normalize`等十个辅助函数原文相同。

冻结helper SHA256 `f4ac9e580cfa23ffe400ddc6cb7b4a84f2c490bca2dce49998e04adecca85727`。新测试/fixture SHA256 `6a3865024c0f40f221ac360bcd7ca272f49464d13b80e779a00fc6126e19dae3`。完整源及本地日志指纹在`var/t1276/sha256.json`。

供T1277只读依赖的fixture接口：`initial()`；`purchase(state,item)`；`acquired(base=None)`返回base/after/records；`prepared(count=1)`；`enchant(before)`返回after/record。purchase复用旧真实OrdinaryPurchase builder，enchant调用真实EquipmentEnchant；record精确kind/before/after/receipt四键。全部为明确synthetic，历史八宠/九timer数据只作离线基底，不是当前fresh、不伪造实服原包或保存互证。

无网络/SQL/凭据/浏览器/服务/游戏请求，未写公共主库或其它树。单提交后停止，root负责集成、T1277真实helper整链及后续独占操作；没有878实服取得/施用验收声明。
