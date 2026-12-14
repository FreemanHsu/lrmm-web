# S8.2 离线仿真

[配对结果](COMPARISON.md) · [调参前](BEFORE.md) · [调参后](AFTER.md) · [动作校准与捷径探针](TUNING.md) · [材料保底](MATERIALS.md)

每个版本以同一动作参数、20 个种子和 4 个职业复算 80 条从 Lv1 到 Lv200 的路线。每条路线另派生 60 条队伍席位记录和 4 个满级定点回收场景。队伍收益以自然成长角色的短场复制样本估计，不能据此推算多名真人长期配合的收益。S8.3 和 S8.4 变更内容、技能、宠物、装备后，还需按最终候选重新运行。

## S8.3 章节复核

[三种子报告](S83.md)使用 41、81、121 三个种子。共 12 条从头开始的单人路线和派生样本，原始 828 行在 var/v010/sim-s83-web3.jsonl。每条路线交付 75 个任务，含 301–307 与 57 个扩展任务。16 次首领击杀均走实际贡献资格。可重复任务各完成一次。单人死亡数均为零。预约悬赏可早于单人挑战，按门槛接取后等人物达到目标首领等级再战。提前在 Lv40 单挑 085 的 Lv49 暗恶灵曾连续失败。普通任务按发布顺序检查前置，优先在任务地图找材料，不足时沿站点线路换乘。各次乘车独立按当前站点报价付费。

四职业到 Lv100、150 的有效时间中位数分别为 24.47–24.91 小时和 48.97–49.61 小时，均略短于目标下限。Lv200 为 85.79–87.21 小时。增加地图与任务后，升级路线和跨图步行发生变化。此结果作为 S8.4 校准输入，未通过最终曲线验收。暂不引入后续装备和合成开销。

```sh
sim=server/acceptance/v010/sim
python3 -B "$sim/run.py" --expanded --params "$sim/web.json" --out var/v010/chapters-repeat.jsonl
python3 -B "$sim/report.py" var/v010/chapters-repeat.jsonl --detail --csv var/v010/chapters-repeat.csv
```

## S8.2 复跑

仓库根执行，需本树 var/s1/go 已缓存 Go 依赖。只读输入，在 var/v010 创建临时副本，使用本树 balance-buildcache 独立编译，无服务及数据库连接。输出采用独占新建，请给每次运行不同文件名。--v09 与 --s82 分别归档旧版和 S8.2，两个版本均固定到 cd534447 的测试驱动。省略两者时使用当前工作树的 internal 与 content。默认 3 种子，--classes 和 --seeds 可指定逗号分隔的唯一整数。--params 另传动作参数 JSON，party_kills 为零时跳过队伍和压力场景。

```sh
sim=server/acceptance/v010/sim
seeds=41,81,121,161,201,241,281,321,361,401,441,481,521,561,601,641,681,721,761,801
python3 -B "$sim/run.py" --v09 --params "$sim/web.json" --seeds "$seeds" --out var/v010/before-repeat.jsonl
python3 -B "$sim/run.py" --s82 --params "$sim/web.json" --seeds "$seeds" --out var/v010/after-repeat.jsonl
for stage in before after; do
  python3 -B "$sim/report.py" "var/v010/$stage-repeat.jsonl" --detail --csv "var/v010/$stage-repeat.csv"
done
python3 -B "$sim/compare.py" var/v010/before-repeat.jsonl var/v010/after-repeat.jsonl
```

TestV010SimSettlement 是不依赖 PG 的普通短回归。长测代码仅在 v010sim 构建标签下启用。[战斗入口](arena.go.txt)只复制到隔离构建副本，测试驱动见 [路线](../../../internal/session/v010sim_route_test.go)、[战斗](../../../internal/session/v010sim_fight_test.go)、[导航与经济](../../../internal/session/v010sim_world_test.go)。原始文件在本树 var/v010/sim-pre-web20.jsonl 和 var/v010/sim-after-web20.jsonl，各 5,520 行加一行元数据。临时副本 SHA-256 包含驱动和编译输入，commit 指向基准版本，当前树可能还有未提交内容。用 seed 41 和模板 0 验证两个归档的 69 行记录，均与当时数据逐行一致。v0.9 的模拟输入树指纹也一致。S8.2 当时从提交前的工作树冻结输入，最终提交 cd534447 的输入树指纹有差异，因此仅确认该样本的结果重现。

## 口径

- 单人按模板从 Lv1、1,000 绑定 GP 开始，实际领取装备、补给和初宠。自然出现的前两个核心回城付费复活。每次升级分配力量、敏捷、准确各一点，按余额学习解锁技能。普通怪每四场尝试一次职业技，首领优先。真实 Arena.Step 20 Hz、贡献与分配、主宠分池、结算、地面归属和拾取。战斗 ChaCha8 密钥前 8 字节为小端种子，其余置零，核心与分配 PCG(seed,1027)。随机资产实例号不参与比较。
- 先完成 1、2，再按门槛完成 201–209。材料允许预收，记录实际拾取。其余选本段等级差最小的普通怪，同差按发布顺序。已到门槛的首领各图打一只，Lv200 后补末图。里程碑以达到等级为准，各段余额在最后回城清货后结算。死亡按真实复活逻辑扣费，返回城镇并重新接近目标。同一场连续四次失败、无法补药、未能走通、资产溢出、账目不平和进度超限均终止测试并报错。模拟不覆盖新号网页、重启、PG 事务或故障恢复。
- Motion.Navigate、Move、Step 计算路线，按起止点缓存已通过的步数时长。跨组乘车实际扣费。每场主宠在目标出生格交战，省略无关巡逻、争抢、追击和网络抖动。刷新冷却按点单独计时，与已发生的操作重叠部分不重复计入。角色与宠物的攻击冷却跨场保留。队伍同步等候及重生差额列 Idle。有效毫秒为其余六项之和。Battle 含选怪，Move 含车站交互，Supply 含拾取、药品和商店，Equip 含配点、技能、宠物与穿戴，Quest 含接取和交付，Party 为组队沟通假设。本轮传入[校准参数](web.json)。省略 --params 时采用[初始假设](params.json)。
- 血蓝低于 75% 或首领前补满，差额至少五小瓶时用大瓶。缺药回 057 批购最多 60 瓶，保留 80 GP 旅费。换装预留 1,000 GP，优先已有同款，其余按真实报价购买，换下可卖装备确认出售。每段末、缺药和背包超过 64 槽时回城清货。起止药品库存依次为小红、小蓝、大红、大蓝。记录购买时现金支出，领赠品、库存消耗和未售出物品不折现。合成、制作、强化、玩家转账不在本路线内，零额不作这些功能通过的证据。
- 在 Lv10、40、80、130、190 首次达到时复制自然角色，分别派生 1、2、3、6 席同职业样本。固定同一目标和次数，宠物冷却 ID 隔离，保留实际资格和零收益席位。三宠就绪度取决于当时的自然核心。队伍样本独立计账，不回流单人主线。压力实验各自复制通关角色，针对 197、1911、2034、2035 各重复 40 杀，最后回城卖出。
- [报告](report.py)按种子和模板查五段衔接、账目、材料、里程碑、队伍席位完整性。模板 0–3 依次为迪特、简、芬莉、波伊。CSV 每行按场景、职业、段上限、人数、压力目标聚合。各席先按本人有效小时换算，再按队平均，最后按独立种子排序取 ceil(p×n)。active_h 排除空闲，elapsed_h 包含空闲。gp_ 前缀各类 GP 每有效小时，net_elapsed_h 为每经过小时净流入。close 含绑定，free 扣绑定，sale 是场景累计装备回收。各项分位数独立计算。小于 20 个种子时 p95 等于最大值。

## S8.4 完整章节与装备

[首领调参对照](BOSSES.md)以三种子、四职业做 25 对独立场景，每个目标连续 160 杀，两版共 192000 杀。调整了 51 级以上的生命系数和五段首领经验、GP 与额外防具概率，保留个人结晶和手套。固定点的金币收入仍偏高，应继续监测。不能把满级经验读数解释成等级收益。

[开发副本预验](../../V0.10.md)的正式复跑入口如下。先跑 S8.2 的 --v09 生成同种子同参数的 before-repeat.jsonl。对照合并 20 个种子和 4 个职业，单人轨迹独立，组队、工坊、保底和换序探针从中复制。每个等级段和每个人数下同一次战斗的参与者不独立。单独的转账从收入与支出分开，在交易实测核对。玩家间转账免税，模拟主线不虚构交易。

```sh
sim=server/acceptance/v010/sim
seeds=41,81,121,161,201,241,281,321,361,401,441,481,521,561,601,641,681,721,761,801
out=var/v010/repeat
python3 -B "$sim/run.py" --expanded --params "$sim/web.json" --seeds "$seeds" --out "$out.jsonl"
python3 -B "$sim/report.py" "$out.jsonl" --detail --csv "$out.csv" > "$out.md"
python3 -B "$sim/supplement.py" "$out.jsonl" --expect-probes --before var/v010/before-repeat.jsonl --out "$out-finance.csv"
```

首段工坊用 2+85，后段正常拾取 1912、1905，出战培养并按此顺序合成 1268。工坊按总成本和额外击杀数报告，不外推为每小时常规消费。--preset 可取 standard、casual、test，只在离线模拟进程中生效。非标准组合不评标准目标。supplement.py 使用 --career 和 --browser-seconds 时只传脱敏里程碑有效秒数。
