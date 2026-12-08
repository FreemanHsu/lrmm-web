# T620：T619 宠物成长与成长后召回复核

2026-12-08。审查固定提交 `596dc226534e0bc06c767839dc587c816cc8a5bb`；仅只读代码、固定原源、离线合成测试，唯一交付为本文，未提交 Git。没有网络、真实 browser/API/SQL、服务进程操作或公共配置/缓存修改；Python 使用 `-B`。root 后续修复不属于本报告已验版本。

## 有限结论

T619 的 B6/B8 编解码、u64 公共表示、不可变 origin、owner 生命周期接线，以及**成长完成后再请求召回**的证据比较，在本次限定审查中未发现错误成功路径。原源四 SHA 与八个归档窗口精确复现；35 个成长/召回专项及附加内存反例通过。没有据此宣称真实升级、保存、断线重入验收完成。

发现一项独立确认的历史存档比较兼容遗漏；另对 root 默认回归报告的 `starter_reward_snapshot._pets` 缺陷作了小范围静态及内存复现。两者均为拒绝合法数据/中断验证的功能缺陷，不能将本提交视为完整闭环已通过。root 已表示将统一修复，本文不改公共代码。

## 原源与字段核对

复跑 `research_pet_growth.evidence()` 并与 `docs/evidence/t619-pet-growth-source.json` 整体 JSON 相等比较，四源完整 SHA256、八个机器码窗口及归档反汇编均相等。另仅读同 SHA 原 ASM 的 `80957e0..809580c`、`8095210..8095246`、`8099b80..8099c0f` 短窗。

|字段|原源交叉依据|实现结论|
|---|---|---|
|67 record37/45/53|`809529f..80952bd` 分别取 H+34/+44/+3c；`8095802..8095808` 明确把 battle+4 传给 H::MakeHenchPacketData|三域顺序为当前 XP、本级基线、下级阈值，不能依原结构内存顺序交换后两项|
|B6|`8092a4e` 从 battle+38 复制8B；客户端 `409105..409121` 只接受槽0..2，写各槽 `896f20`|10B、槽0..2、u64 解析正确；H+34 对应 battle+38|
|B8|`8092ae4..8092afe` 组装 level 与 battle+48/+40 两个u64；20B头之后28B stats；客户端写 level `896f1e`、base `896f28`、next `896f30`|50B，level 在 body2..3，base6..13，next14..21，stats22..49；不提供 currentXP|
|B8 reserved2|头 `ebp-1c` 的 level 仅写2B，下一赋值从 `ebp-18` 开始，完整 sender 没有写 `ebp-1a..-19`；客户端也跳过该2B|body4..5 只能保留为 reserved_hex，不是自由点；实现没有发明自由点|
|67 客户端|`41d411..41d441` 复制三u64到对象+148/+150/+158，与槽基址+对应位置一致|同名字段并非仅凭服务器变量位置猜测|

原自然升级路径 `8099ba3..8099bb7` Refresh 后先把 HP/MP 置 max，之后 `8099bfc` 发送 B8。实现使用收到的完整 stats；Windows 接收端另把 MP 显示写 max 的差异已有 T619 明确记录，没有本地治疗或额外经验推算。

## 生命周期、精度及召回边界

- PetView 从67或 B6/B8 得到的三经验公开为 Python 精确整数转十进制字符串；JS 用文本展示，无 Number 转换。测试覆盖大于2^53及2^64−1。B8 保留 currentXP/synergy/budget；HP/maxHP 与收到 stats 一致。
- `_derived` 建新视图，origin/raw/hash 保留原67；生命周期同代成长只增 projection revision，generation 不变。私有 B6/B8 可作用当前 active，或53后且8E前的 retired；retired 不重新公开为 active。8E之后无源、未知槽均拒绝，错误包不部分提交。新 active67 清同槽 retired，新 entry/context 使旧包失效。
- Standalone 在主人 B6/B8 分支之前按槽0..2路由 OwnerPetSession。`_owner_pet_current` 的 epoch/client/world/zone/entry 身份检查及 complete snapshot 门禁保持；成长不更新主人，不增加移动 actor，不制造移动反馈。owner_pets 新元数据只描述实际收到的一包。
- `pet_recall._record_matches` 将旧 raw35..60 改为当前 level/三经验逐字段比较，剩余稳定 raw2..29、31..34、90..91仍严格；stats、variant、synergy、装备槽/item/实际8E durations仍比较。总保护111B含两个地址，仍仅沿 T270 排除 budget61 与自身时间92..99，没有扩大未知字段豁免。
- 新内存反例在成长完成后，逐一翻转109个受保护的非地址字节，109次都 conflict；不变对照 confirmed。原专项继续覆盖地址、错代、旧序号、目标复用与缺段。错误XP的生产 mocked API/dispatcher 收据为 conflict并恢复，不能把 world 已真实改变解释成操作成功。
- pending 期间 B6/B8 尚未由 PetRecall.parse_pet_control 接受，适配器捕获 ValueError，封为 unconfirmed并恢复；内存测试两种包均只发一次8C、无重试。此为 T619 已声明的保守边界，不是完整支持“召回过程中同时成长”。不能把派生 view 或重入快照回填旧ACK。

## 缺陷1：旧存档比较器仍把新增字段当资产漂移

位置：`tools/pet_pocket_save_model.py:135` 的 `_stable`、`:252` 调用，以及 `tools/pet_management_save_model.py:140` 复用调用。T619 允许 validator 接受完全没有三经验字段的旧完整 packet row，但 `_stable` 仅去 epoch/player.entity_id/generation，没有对比较像补齐字段。

原 raw完全相同、旧 row 缺三键、新 row 有正确三键时，`_differences` 精确返回 experience/base_experience/next_experience 三条 `missing_or_extra_field`。旧报告与新被动重入因此被误报 mismatch；这是保守误拒，未发现能通过此缺口把错误XP判成功。quest2 driver 的 cross_entry_pets 已采用 raw重解析补比较像，两个存档模型漏了对应处理。

必要修复：只对已经完整 packet/raw/origin/hash 验证的两侧，深拷贝后从原120B补齐旧侧三字段用于比较，保留原报告不变；新侧存在字段仍须逐值/类型严格相等，部分缺失不可降级为旧schema。无需重验已经有可靠证据的其它宠物业务。

最小离线重现（在根目录，以 `PYTHONPATH=gateway:tools:tests/unit python3 -B` 执行）：

```python
import copy
from owner_pet_session import _rows
from pet_view import PetView
from test_pet_recall import packet
import pet_pocket_save_model as save
row = _rows({'1:0': dict(generation=1,
    projection=PetView.from_packet(packet(1)).public())})['1:0']
new = dict(epoch=1, player=dict(entity_id=1), pets={'1:0': row})
old = copy.deepcopy(new)
for field in ('experience', 'base_experience', 'next_experience'):
    old['pets']['1:0'].pop(field)
differences = []
save._differences('public', save._stable(old), save._stable(new), differences)
assert len(differences) == 3
assert all(d['reason'] == 'missing_or_extra_field' for d in differences)
```

## 缺陷2：snapshot归一化尚未接受成长视图

这是 root 全默认先发现的问题，本复核随后只对 `gateway/starter_reward_snapshot.py:142..213` 做直接确认。`required=set(PetView.from_packet(raw).view)` 已隐式包含新三键，旧 row 因 exact keys失败；provenance allowlist 未加 experience/level；mutable 未加 level及三经验，所以改完 provenance后仍会在成长后BC等路径按旧origin误拒。

直接 `_pets` 内存调用：新 packet row通过；旧三键全缺返回 `owner pet row: exact fields required`；B6/B8分别返回 `Unknown pet projection provenance`；B6之后BC返回 `Pet immutable projection disagrees with origin`。这会阻断原快照归一化/后续验证，不能仅补 provenance。

必要修复与root已宣布方案一致：旧schema全缺三键保持旧canonical和旧档；新schema完整三键严格canonical十进制u64，部分字段/未知字段拒绝；packet精确匹配raw；derived允许真实可变level/经验并保留完整值参与以后比较。root后续实现与回归不在本报告验收范围。

## 历史兼容审查与已运行验证

现有各 packet-row validator 仅当三键**全无**才剔除 expected里的三键；任一键已出现则要求完整新schema，完整record/hash/origin及其余字段仍精确比较。旧XP仍在原record37..60中，没有把任意XP数据忽略。没有发现因这次兼容使错误经济收据成为成功；缺陷1是相反方向的跨schema误拒。新 current数据也可采用旧形状被验证器接受，是未标版本的兼容范围，不能声称这些工具强制新公开schema；有限范围内完整原文仍保护经验内容。

实际运行：

- `PYTHONPATH=tests/unit:gateway:tools python3 -B -m unittest test_pet_growth test_pet_recall -q`：35 tests OK。
- `node tests/js/test_pet_growth_ui.js`：精确u64文本、原名literal、未知/清空状态通过。
- 原源 `evidence()` 与归档整体等值：PASS，四SHA及八窗口。
- 新建仅内存反例：成长后109字节单点变异全部conflict、正常对照confirmed；四组mocked真实 API/dispatcher路径（正常/错XP/pending B6/pending B8）结果符合上文，均单次8C；两个兼容缺陷按上文复现。未落地测试文件或改变现有测试。

达到本次有限足够结论后停止。未重复默认全套，未深入整宠系统、未进行真实升级/战斗/召回、保存SQL、断线后恢复或浏览器视觉验收；这些仍由root以完整可玩功能闭环安排。
