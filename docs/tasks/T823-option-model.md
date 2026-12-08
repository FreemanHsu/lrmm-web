# T823 · 319/201 附加等级升级纯模型

2026-12-09；基线 `f4c405230b0c67ce684557525508fd674b50c729`，分支 `codex/t823-option-upgrade`，工作树 `/Users/jun/.codex/worktrees/t823/lrmm-web`。纯模型实现与专项完成，待 root 审核集成；不是部署或实服验收。

## 实现范围

依据 CONTRACTS 顶部 T823–T824、T822 任务与 `docs/evidence/t822-option-upgrade-source.json`，新增精确七字段 `ordinary-option-upgrade-319-v1`，profiles 固定按 875/311/319 排序；旧顶层 875 与旧两个 profile 形状保持。`ordinary_record` 的默认目标仍只接受 201/5910 的普通 0/0；材料验证增加完整普通 319，count 1..999、五附加字段为 0。

新增 `enchant_target(record, slot, material_item=875)` 严格布尔谓词：875/311 仍只接受普通 0/0；319 仅接受完整单件 201、option1/level1、duration/synergy/synergy_level0。5910、其它 option/level、成功后的 1/2、清除后的 0/0 均不能进入本批 319 升级。

`EquipmentEnchant` 复用原 C3、三证及终态锁存：result1 对应 1/2，2 对应原样 1/1，3 对应目标空，4 对应装备保留且 0/0。每类都要求本次材料 85、匹配 C4、目标 85；失败保留也必须实际原样目标 85。结果前容纳四种合法候选，已改变候选不可变换或回滚；矛盾结果保留实际 C4 诊断并锁 conflict。清空重复幂等，缺证维持 pending/终止 unconfirmed，新 full68 不补确认。

`enchant_result` 仅增加严格三字节 `C4 04 00`，不接受其目标槽、其它 kind 或 result5。875/311 的 result4 均 conflict，不能被三证包装成确认。没有增加随机抽取、概率、连升、重试、传输或世界资产写入。

## 纯验证

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B -m unittest test_equipment_enchant test_random_enchant.RandomEnchantTests test_option_upgrade
git diff --check
```

最终 **40 tests，0.039s，OK**。包括全部原 875 纯专项、原 311 `RandomEnchantTests`、新增 319 精确 profile/前像门槛、四分支×六种收据顺序×单件/双件/999 堆数、部分重复/原销毁双清空、每类缺证与 full68/超时锁存、无关槽不能补证、原样前像不能充当成功后像、矛盾结果/候选、拒绝、错误槽/材料消耗量、严格类型与畸形后像、旧材料 result4 隔离。首次 39 项通过，补入畸形候选与材料回滚专项后再次 40 项通过；无失败被改期望掩盖。

只写 `gateway/enchant_profiles.py`、`gateway/equipment_enchant.py`、新增 `tests/unit/test_option_upgrade.py` 和本记录。没有改 session/standalone/web/公共记录/配置/资源，没有准备配置或缓存。仅运行指定纯测试，不运行 session 测试或全套；原随机测试模块会导入 session 测试帮助类，但本命令不执行该类。

## 集成与未验边界

root 负责将会话目标门禁改接材料相关 `enchant_target`，并核当前部署配置、319 普通商品精确批准、公共锁/写前复核/RX floor/历史和 UI 接线。此树保留现有 session 门禁，不能单凭新 profile 宣称正常入口已可用。

本任务没有外部网络/API/SQL/Chrome/游戏/凭据/进程操作，也没有实际随机结果、真实取得/消费、恢复/重登/持久保存或 Windows 对照。5910 的原静态耗材保留分支另列未实施；其它等级、材料、配方未扩大。交付后停止使用工作树，待 root 验收集成与证据归档后按里程碑清理。
