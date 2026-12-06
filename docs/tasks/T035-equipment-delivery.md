# T035 交付：基础角色装备穿脱静态研究

2026-12-06，**待主agent验收**。HEAD `27a79fff55b9f706529ce87dc642e98f4457d67e`。只新增：

- [研究报告](../research/equipment-basic.md)
- [复验工具](../../tools/research_equipment_basic.py)
- 本交付说明。

结论：普通穿上为88+背包槽+装备槽；脱下89+装备槽，目标背包槽不在线上请求里，非堆叠普通路径由服务器选首空槽。成功是85背包与8A/8B自己装备双状态，再同步BC属性、appearance；8A/8B邻域广播不能归因到自己。当前公共代码尚无装备增量解析和完整对应外观/属性更新，不能立即开放穿脱。15槽是0..14结构边界，普通1..10、特殊11..14与0无可用证据必须区分。

研究沿客户端UI、发送、双方跳转表、两请求handler、EquipItem、EquipOffItem、背包增删、属性刷新、外观接收完整交叉。报告包含限制/静默拒绝、时效过期可能不回背包、Restrict(5)特殊覆盖、无事务号未知结果恢复及最小安全实现约束。已有9315/9001/9485静态配置duration_type1，不可作为无时效普通样本；9002即使duration_type0也未获资产操作许可。

## Archive-only 检查

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/research_equipment_basic.py
```

exit0。固定gameplay-fixture SHA、367B历史68来源和11条装备映射通过；fixture没有8A/8B穿脱样本。合成18B 8A/7B 8B布局、截断/尾部、14合法/15非法通过。报告18个锚点在此模式仅结构检查，不认证外部源码。

## Full-source 检查

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/research_equipment_basic.py \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --client-asm /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt \
  --server-asm /private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm \
  --sct '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/item.sct' \
  --root-image /Users/jun/Documents/lrmm/server-test/run/root-read.raw
```

exit0。四源SHA、18个PE/ELF机器锚点、88/89/84服务端分发表、8A/8B客户端分发表、SCT和服务器s_item整表指纹及四条定点行字段通过。镜像只读打开两个白名单静态表；没有读取认证配置或输出账号、票据。

## 未验证与后续

无本轮实服、原Windows画面对照、真实拒绝/断线恢复/SQL持久化、完整特效及全装备审计。离线PASS不构成任何线上成功。必须先离线实现8A/8B权威同步与双状态确认，然后由主agent选择另行获准的低值非时效新样本；不动既有重要装备、不改配置造样本。实服操作权始终由主agent独占。

已有其他未提交公共文件与核心证据由主agent维护，本子任务没有修改、回退、提交它们。
