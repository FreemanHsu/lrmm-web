# T600：任务2多物品消耗纯确认模型

2026-12-08，基线 `2f5d904`，专属 `codex/t600-quest2-consumption` / `/Users/jun/.codex/worktrees/t600/lrmm-web`。仅新增纯模型、专项单测、脱敏静态证据及本记录；任务1/session/UI/世界未改。离线模型交付，不等同任务2玩家闭环或实服通过。复用T598/T201和现有codec，未重新启动旧实服验证；后续root优先完成017接图、真实移动、任务入口和恢复。

## 原始依据与有限语义

直接只读原镜像固定成员 `root/mm2/server/zs1/script/任务quest_251.lua`，SHA256 `7c7cd1dd6f89771a38ee334d6cd355dc7cbfff7ecf9d277f1e5e2ced5dcdbffc`。Lua27–33：StartQuest2，354/355/356各-1，1001+1，原领取A7；35–44：357缺失原拒绝，9+1，357-1，EndQuest2，原提交A7。`AddMoney(cnum,3000)`是注释，文本不能产生GP奖励。choice101本身没有缺珠门禁；本模型要求三珠齐全是当前精确消费范围的前置限制，不捏造服务器拒绝。choice1完成后写switch10；模型不发包、不自动open。

复用已归档原 `ZoneServer`（SHA256 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`）并针对阅读5处：AddItemCount wrapper `08077f50..08078050`；Q_AddPocketItem负值遍历 `080a661d..080a67e9`及allow-insufficient `080a6914..080a6925`；MakeItemPacketData `0809f6a0..0809f79a`；SendRefreshPocketItem `0809f940..0809fa7a`。证据JSON留ELF映射offset/size/范围hash、Lua原bytes及3个明确标synthetic的A7样本；无账号、原网络帧或私有资产输出。

wrapper固定allow-insufficient=true。扣物在80格口袋按slot0..79扫描active同item，忽略option/synergy；-1从首个正数堆扣1。剩余堆只改count；清槽85 mode0，余堆85 mode1原12字节。model不把同ID总和当槽选择、不把mode2清槽当本路径凭据。MakeItemPacketData可能在时效链上计算duration；本范围不猜时效变化，所有残存字段必须精确保留，否则conflict恢复，不能宣称支持任意动态时效差异。

## 固定接口与适配责任

`ConsumptionQuestIntent(request_id, action, expected, *, npc, sequence)`；action仅accept/submit，quest固定2，expected精确完整`{quests,gold,inventory}`。accept要求完整任务表无2且三珠都有正数源；submit要求2=1，允许缺357以观测原拒绝。occupied行item/count须正数，全部字段严格类型及范围；多堆取数值最小slot，允许非零option/synergy并逐字段保护。

`observe(body, *, sequence, inventory)`接当前真实packet和已投影的完整库存。先从模型保存的已证库存重放85，逐字段核整张后像，再累计消耗；packet/投影不符或畸形抛ValueError且状态、序号、证据原子不变，adapter须finish/conflict恢复。新序号的无关packet同样核完整库存连续性。42目标、NPC正确且字节精确的原A7、每种资源的精确85均齐才confirmed；允许到达顺序变化。43/68只能unconfirmed，不能补缺失ACK。未知/错误量/错误槽/无关资产变化封conflict。新序号的相同85只保留一份证据，旧序号在解析前忽略；终态保持原收据，迟到权威状态由adapter继续处理。

`inventory()`深复制返回最后由真实85完整验证的库存，confirmed后为最终像；冲突/恢复快照不覆盖此前已证库存。`public()`保留任务1形状`kind:'quest_action',request_id,action,quest:2,npc,expected,status,observed`。observed初始None，首个相关证据后为`{quest,dialog,consumed:[]}`；consumed每项精确`{item,quantity:1,slot,before,after}`，before/after完整8字段槽记录，清槽after=None。**consumed按证据到达顺序，是唯一目标资源子集，不保证354/355/356固定前缀。** 所有public嵌套数据隔离复制。`finish(status='unconfirmed')`仅允许unconfirmed/conflict；终态不变。

root adapter负责真实可见NPC251/017、菜单choice101/32归属、epoch/连接/zone/entry/owner、共锁、实际写RX屏障、完整43/68来源、gold/其它资产及非目标quests持续核对，必须在可能confirm的observe之前完成。纯模型不能证明隐藏switch事务、保存、发送成功；模型expected.gold仅冻结，不读世界，因此adapter必须保护实际金币。原拒绝文字只在没有成功证据时rejected；不把前态357有无代替实际服务器裁决。完成后菜单隐藏写由后续显式adapter业务处理，不自动重开。

## 验证与交接

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_quest_consumption.py`：22项通过，0.064s。含领取120种/提交6种全排列，删掉每种必要凭据、多堆数值首槽/79边界、余堆精确-1、附加字段/非目标资产、投影不符原子性、无变化不能充证、重复/迟到/终态、精确拒绝、完整43/68不补ACK与严格字段。
- 既有`test_quest_action*.py`59项通过，0.632s；`test_gameplay.py`5项通过，0.028s；共86项，零skip。`git diff --check`通过。
- 未执行实服/API/SQL/Chrome/网关/registry/配置/共享缓存操作；无新var产物，无进程或外部写操作。原叶来源文案为“米格瑞塔南部草原”，未额外猜023地图专名。
- root已接受接口，负责公共session/UI接入与最终真实任务闭环。交付提交后停工；里程碑验收及完整集成后，由root按既有规则核patch等价、归档证据、无独有未保存成果后清理此任务分支/worktree，本子任务不自行删除。
