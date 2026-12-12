# 猎人 MM 1707 原客户端研究

**先看[交付报告](REPORT.md)、[当前状态](CURRENT.md)和[本轮实机日志](research-log/2026-12-12.md)。** 这里记录玩家从哪里进入、怎么操作、发生了什么、网页做到哪一步，以及哪些判断还缺证据。核对项有重复观察维度，不能由总行数计算还原率。

## 直接查阅

|要解决的问题|入口|
|---|---|
|查一个功能、命令、窗口或按钮|[功能总目录](FEATURE-CATALOG.md) · [快捷键](CONTROLS.md) · [逐窗反查](resources/panel-map.tsv) · [底栏和社交](systems/interface.md)|
|原版移动、跟随、地图、传送、NPC 和剧情|[历史与实测](INTERACTION.md) · [世界系统](systems/world.md) · [说明图冲突](systems/quest-cards.md)|
|战斗、成长、物品和交易|[战斗、技能与宠物](systems/actors.md) · [经济与装备](systems/economy.md)|
|画面、动作和声音|[界面布局](UI-LAYOUT.md) · [视听基准](VISUAL-AUDIO.md) · [实机索引](evidence-index/live.tsv) · [历史索引](evidence-index/history.tsv)|
|规划开发和验收|[十六条玩家路径](PLAYER-FLOWS.md) · [十二维差异](PARITY.md) · [A–I 映射](resources/crosswalk.tsv) · [P0–P3 清单](DEVELOPMENT-BACKLOG.md)|
|继续复测或交接|[操作权与环境](ENVIRONMENT.md) · [待核问题](OPEN-QUESTIONS.md) · [证据与重建](METHODOLOGY.md) · [交接入口](HANDOFF.md)|

本机离线检索页位于 `~/Documents/lrmm/original-client-research/catalog.html`。支持按“召回”、`OC:W14`、`WEB:E10-P`、`S05` 检索，并筛系统、优先级和来源。也能输入 C08、R27 等证据号。截图可预览，录像和音频可打开本地原件。保留与 screenshots、recordings、audio 同级的位置，页面不请求网络。改表后可在仓库根目录执行以下命令重建。

仅查阅 Git 资料时，用 `python3 -B docs/original-client/tools/verify.py` 检查目录、链接、证据互引以及当前网页矩阵的编号和标题。完整复验还需要本机原始资料、证据与清单，以及包含 `4de48598` 的本地 Git 历史。工具按历史提交核验原始行号和文件摘要，在临时目录重建索引，保留当前工作树和原始证据。

```sh
cd docs/original-client
python3 -B tools/verify.py --lab "$HOME/Documents/lrmm" --rebuild
python3 -B tools/catalog.py "$HOME/Documents/lrmm/original-client-research/catalog.html"
```

## 如何避免拿错版本

- 原版 1707。大窗实测与历史小窗分列，文件指纹见[环境](ENVIRONMENT.md)。图片和报告只证明各自截取到的状态。
- WEB 主要对照为 2026-12-12 核实的 main `4de48598847141171bafcf382d46399ce4b58abd`。所有未另标分支的网页列均据此版。
- 第四阶段交付版为 `d44c8f42`。请先看[交付复核](PARITY.md#第四阶段交付复核)，再看各阶段的历史观察。最初 [R2 对照](INTERACTION.md) 用 6bdf5795，交叉表的单独观察列用 549f2eea。后续 898097c7 已含双键位和首轮出城记录。9466b4c6 又加入实体双击，不能把旧版“未见入口”直接当成新分支的工单。任何未提交工作区均排除。
- 资产风险、服务限制、入口缺失和原版证据不足各自记录。历史 E5 的买卖、合成或任务完成不代表本轮重新执行，也不授权重做。
