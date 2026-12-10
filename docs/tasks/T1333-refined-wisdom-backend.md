# T1333 · 普通 881 后端交付

基线 `05aa53f284de063e8af88c0a7f162c07d29fdc69`；按 T1333/T1327 冻结合同实施，待 root 顺序验收。没有联网、SQL、凭据读取、浏览器、实服或服务操作。

## 实现

`enchant_profiles.py` 追加第九能力 `refined-wisdom-stone-881-v1`：普通 881 每次一件，仅普通 201/5910，固定 option 64、level 1、random false。真整数、完整八字段和原三证要求沿用现有模型；result 2/3/4、错误 mask、缺证或完整 68 均不补确认。没有修改模型、会话、Standalone、API、锁或恢复逻辑；原模型允许三证到达次序排列的既有语义保持，错误证据仍由原模型拒绝。

`enchant_purchase_profiles.py` 追加 `ordinary-881-v1`，完整 22 字段取 T1323 的原 49 字段（offset 112547），原普通生成来源保持。当前配置只绑定 T1331 报告 `b44cbf36fab6d0e983317ff9c6b2ed5d68cef7c8ee2303fe035f3dee715bf80a`；普通目录仍决定实际可用性与价格。原名“智慧”与描述“幸运”的差异不用于推断实际收益。

旧八能力及全部旧购买对象与改前保存值全字段一致。五组旧精炼测试仅追加严格完整列表、将未知 881 改 882、对旧 provider 摘要排除新增项；既有摘要常量不变。`test_option_upgrade.py` 与 `test_shop_purchase_profile.py` 两个完整枚举亦精确追加，不改旧值或类型门。

## 有限验证与原失败

`var/t1333/tests-02.log`：187 项通过（20 项新 881 真实模型/内存 Standalone 与购买检查，加 167 项旧相关检查）。覆盖两个目标、count 1/2/999、唯一 C3/9D、三证/重复 ID、错误 mask 与随机结果、部分/恢复不补 ACK、严格字段/quote/来源、旧能力。未跑默认全组或实服。

首轮同组 186 通过、1 失败，保留 `tests-01.log`。失败是新测试直接比较两份原证的对象外形：T1323 使用 `raw_hex`，T1182 使用 `row_hex` 且另含 `client_sct`。修为逐项核完整 fields/item/offset 与原字节，未改产品。另保留本地全对象比较探针误用 `purchase` 键的原错误说明；修正为实际 `purchase_profiles` 后严格全对象相等，五个共享源文件与基线逐字相同，见 `compatibility-02.log`。

## 合成 public 与交付边界

`var/t1333/build_public.py` 通过真实 EquipmentEnchant 生成 `public-fixtures.json`：17 场景、32 快照，包含 201/5910、末件/多件、逐步 pending→confirmed、rejected、错误结果/mask conflict、缺证后 unconfirmed。文件明确标识 `synthetic_real_model_not_actual_game`；不伪造实服或 UI 验收。其 SHA 为 `2e366a4cea96d96ade7e6523d5a8ada013fcf425de5b2cfe1b1ab8bb3487cda9`。

两产品模块已冻结通知 root、T1334、T1335，只供独占副本组合；后端不负责导航、真实购买/施用、保存或收益结论。完整源、证据、日志及夹具指纹见 `var/t1333/manifest.json`。
