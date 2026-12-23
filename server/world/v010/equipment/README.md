# 五段装备目录

在工作树根目录准备 S8.3 任务配置后执行。优先读取 `var/v010/campaign.json`，缺失时读取已整合的 `server/content/extension.json`。

```sh
LRMM_CLIENT_ROOT="/path/to/client" .venv/bin/python -B server/world/v010/equipment/equipment.py --write --icons
python3 -B server/world/v010/equipment/equipment.py
python3 -B server/world/v010/equipment/test_equipment.py
```

首条生成 `var/v010/equipment/equipment.json` 和本目录 `summary.json`，并从客户端素材读取物品表和图标帧，逐项核对装备名称及缩略图是否非空。只复算装备目录可省略 `--icons` 和素材路径。第二条重算并逐字节对比。第三条验证职业、外观、重复键、套装不可达、仅首领或绑定来源、回收套利会被拒绝。所有命令均在离线文件上运行。

## 数据口径

保留底表的 ID、名称、职业类型、部位、穿戴等级和单件上限。品质 1–5 为普通、优秀、稀有、史诗、传说。属性数组固定按 `store.Stats` 的 Str、Dex、Aim、Luck、HP、MP 排列，最后两项均为零。武器模板 0 剑、1 拳、2 弓、3 枪，非武器为 −1。部位顺序为 weapon、helmet、armor、boots、gloves、necklace、bracelet、ring。外观复用已开放的四职业武器 5911–5914 和铠甲 5905，其余槽位仅表现物品图标。图标校验不代表存在 310 组独立人物动画。

每件只有一个确定性制作配方，`needs` 的每行是物品 ID 与数量，`fee` 为 GP。所有材料均有多个普通怪来源，至少一个来源的等级不高于穿戴等级。换段初期用上段材料过渡。交易和绑定遵循本轮决定，原表 85 件 `restrict_type=2` 仅作底表信息。运行时仅可消耗未绑定的普通材料，任务或保底绑定补助不得抵扣，使用绑定货币时成品也须继承限制。成品回收价至多为制作费的十分之一。

每套按已装备的不同槽位计数，满三件只激活一次。弓箭手系列缺少枪且通用部位不足三个，保留单件属性。其余 22 套均逐职业核对可激活。报告的 basic 是本段逐槽取最低制作费的一组，列出可穿齐等级、ID、总材料数和总费用。费用未含强化、补给、旅行和时间，实际承受能力需结合服务端经济实测。
