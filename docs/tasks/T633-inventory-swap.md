# T633 · 背包不同物品单件交换纯模型

2026-12-08；基线 `91729db`；隔离工作树 `/Users/jun/.codex/worktrees/t633/lrmm-web`，分支 `codex/t633-inventory-swap`。归属仅 `gateway/inventory_transfer.py`、`tests/unit/test_inventory_transfer.py`、本记录。root负责session/API/网页/公共契约与真实操作，本任务没有网络、实服、配置、SQL、浏览器或共享缓存访问。

## 接口与实现

沿最新CONTRACTS T633：保留 `InventoryTransfer(request_id, source, target, count, pocket)`，两个完整八字段记录的item不同、count各1、option/option_level/duration/synergy/synergy_level均0且请求count1时生成 `mode='swap'`。public原八字段不变，kind仍`transfer`；后像交换两记录，只重写所在slot。原3704拆分与合并逻辑保留，包括两个3704单件仍按merge处理；同item普通装备不作为可证明交换开放。

导出 `plain_single(record)` 供root会话校验复用：完整且无额外字段的dict；所有字段严格int，排除bool/float；slot0..79、item1..65535、count1、五附加字段0。不要求调用者先执行 `_pocket`。该谓词是本地公开记录资格，不声明65535以内所有item都获原服务器接受；原83源/目标索引>19999可静默返回。

`observe`和`finish`完全复用：相关两条85与精确后像齐全才confirmed；一槽替换、重复包或非相关包不确认；已变槽不可回退；两槽原样刷新rejected；非目标稳定字段或selected任何不合前/后像的字段变化conflict。非目标duration原有允许漂移规则不变。full68原前像rejected、完整后像unconfirmed、部分或其它像conflict；终态锁存，不因新快照或迟到包倒填确认。无网络/传输/本地资产修改或自动补偿。

## 原版依据与当前候选

复用 `docs/research/inventory-split-merge.md:47–80`、T005/T102，限定调查已直接复核原ZoneServer反汇编：

- 原1707 `0x0048bb69–0x0048bbfe`不同item/maxCnt0整堆拖放；`0x004910e9`发送83 type0/src/dst/count:u16LE。线上正文固定6B，不带request_id/epoch/前像。
- `XHERO::MoveMyPocketItem@0x080a6940`；不同item比较 `0x080a6b97`，交换入口 `0x080a6baf`；`0x080a6c2c–0x080a6c65`连续40B记录复制，包括serial，另一方向恢复原记录。count小于源数仍交换全部，本次只开放双方count1/request1。
- 同item `0x080a6d57–0x080a6d72`：maxCnt0或目标满且正count会交换，否则可能合堆。`0x080a6d78–0x080a6d90`超容量原样双刷新；`0x080a6d96–0x080a6dc2`容量内改数量，属性仅保留各自原记录。不能把同item默认解释为swap。
- 共同出口 `0x080a6b15–0x080a6b48`源85再目标85，无独立成功ACK。源空或count超源可能全68；count0/内部标记/索引异常可能静默；全68不能补成双85确认。
- T378记录第48行已核当前5904–5910均type1/maxCnt0/duration0/duration_type0。CURRENT候选专用角色1707120702槽3=5904×1、槽4=5905×1；root必须以fresh快照复验。源3目标4正文应为 `83 00 03 04 01 00`，样本仅测试用途，不硬编码为生产白名单。

85/68不含serial，纯模型与合成测试不证明实服接受或serial持久化。真实正常/拒绝/恢复/保存由root另行闭环；不重复旧整堆空槽及3704已完成的研究与实测。

## 验证

`python3 -B -m unittest discover -s tests/unit -p test_inventory_transfer.py -v`：28项，包含20项原拆合回归与8项新增swap测试。新增覆盖严格谓词/资格、public/83正文、解析真实格式85的两顺序、重复与无关包、原样拒绝、首槽后未明/不回退、full68三分支、全部终态锁存、选中和非选中记录偏移、满背包及深拷贝隔离。

首次测试28项有1个合成fixture错误：目标物品5904加1恰好成为原前像5905，模型正确允许未变目标的中间状态；已将“其它物品偏移”改成加10，不改变模型确认规则。复跑结果由下方最终验证记录给出。

最终专项：28/28通过，0.012s；`git diff --check`通过。未运行全默认，也未把离线合成结果标为实服验收。

## root接线与专项验证
原685a87b已按binary patch集成c3d6182。root同API/session和现整理面板已接，交换自动数量1、两项预览/取消/独立确认；旧空槽移动不变。T635独立审查发现写前85可能误确认：实际83还在等待写锁，两个外来匹配85可先锁存confirmed。root增加仅InventoryTransfer私有写前门禁：85/68仍投影，但实际锁内guard通过前不累积确认；guard同时复核完整pocket。guard通过到writer.write无await；写后drain期间双85仍正常确认。T635复核修复通过，公开schema不变。

root129项inventory Python通过3.563s（var/t633-inventory-regression-02.log）；41组转移UI、旧inventory UI与play-shell通过。首JS运行仅原拆合成功提示改名导致旧文案断言失败，恢复旧拆合提示、交换单独文案后通过，未放宽旧断言。一次误用不存在的test_gameplay_ui.js未执行任何测试，已改用现有test_inventory_ui.js。完整默认回归待当前集成提交执行；真实正常两向交换/刷新/恢复待T634，首85中断与serialSQL尚未验。

默认回归冻结ecfeed1：5191Python通过190.448s；前端到旧HUD断言失败（旧测试要求正常HUD显示代次，与eaa491d已移debug的意图不符）。保持生产HUD，更新该测试期望同时保留等级增长/epoch隔离断言后，脚本从HUD至末尾全部续跑通过，资源skip0；原整条exit1保留，不称整条再次exit0。整理面板使用已有物品目录名称，42组UI通过；evidence/t633-regression-01.json绑定工作树文件指纹。
