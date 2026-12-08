# T779 · 群体眩晕正常表现有限映射

root分派，基线8036327（当前root未提交接线不作为本任务依赖）。目标：复用T773已提取客户端95/11表现分支和现有单体眩晕资源，确认技能11需要的原施法/目标表现、时序及是否可直接复用；给出可执行的最小实施清单。不是新的全量研究，不扩大到其他技能或复查服务器机制。

必读docs/CONTRACTS.md的T774–T777段、docs/research/t773-area-stun-mechanism.md、docs/evidence/t773-area-stun-source.json的client窗口、web/monster-stun-presentation.js及tools/build_monster_stun_assets.py（按实际文件名查）。已确认：95逐目标1仅成功指示，不证明效果写入/续时；45按skill11结束；资源和显示不能制造伤害或timer到期。未知：原11特效/声音与单体4共用关系、接收95开始表现的具体条件。

修改范围仅本task与docs/research/t779-area-stun-presentation-scope.md；必要工具仅tools/research_area_stun_presentation.py，不编辑产品/公共文档/缓存。无worktree，文件明确归属。禁止所有联网/游戏/API/SQL/Chrome/进程控制或配置读取；root唯一操作权。只读旧目录原始资料。完成标准：每个确定项给原地址/现有资源证据，未知明确留存；如果现有材料不足，指出阻碍实施的最小窗口，不能无限深挖。离线检查脚本如有应可复跑，产物存var/t779-research并记录hash。交付完成后停止，由root审查并实施。

## 有限交付完成（待root审查）

结论与最小清单见`docs/research/t779-area-stun-presentation-scope.md`。11/lv1→spl210/ef150→ef161，中心命中额外spl211/ef411；92/93与单体资源相同。不能直接复用4/lv6的ef170/171包；可复用混合、链式时钟和安全绑定模式。95逐行门/原switch/中心附加条件已定位；ef150/161完整解码，ef411 INA与AN外层边界已核，既有decoder的<512尺寸限制挡住711×517原帧，明确留为最小实施缺口，不扩研。抵挡与Windows相位继续留欠项。

探针`tools/research_area_stun_presentation.py`离线执行成功，`var/t779-research/source.json` SHA256 `a0e3d556690a422c19a3f9cea36a24ff730e306aaed76d19753558ffb5995a24`。没有产品/公共文档/配置/缓存/实服改动，无分支或worktree；root归档该产物后可清理专属var。本任务已停止，未标产品表现已实现或完整验收。
