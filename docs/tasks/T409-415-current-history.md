# T409–415 承接历史快照

以下为T416集成前的历史过程，不是当前进程状态。

# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。**总目标未完成，不报整体百分比。** [功能矩阵](FEATURES.md)、[公共契约与授权](CONTRACTS.md)、[统一进展](PROGRESS.md)。本批历史见[tasks/T394-407-current-history.md](tasks/T394-407-current-history.md)，更早沿其索引。不要把历史运行状态当现在。

## 仓库与运行

- 唯一主库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`；main保留143063a，无remote/适用AGENTS；实际HEAD/改动以Git为准。
- 自有网关**PID89801，父89794，启动session32434，cwd主库，仅127.0.0.1:18800**。实际loaded **04ecb1d0df40d728e0eb0094754d1d766c31933a**，79 Python文件逐字核。启动/端口探测限制记录在[evidence/t407-loaded-runtime.json](evidence/t407-loaded-runtime.json)，不把失败的普通bind探测写成通过。
- 最后实际T407：**offline58/retry0/world=null/ready=false/connected=false，last_close57 complete login/manager/zone，zone_connections0**。root唯一实服/SQL/凭据/进程/cache操作权；T407租约已释放，无在线角色；下次操作须fresh核。
- 正常启动 `LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`。配置/生成缓存可用，不依赖Windows客户端启动；不公开服务、不重复迁移。实际浏览器工具用`.venv/bin/python`，系统python缺Playwright。

## 当前角色与资产

**arlen1707**：最新T407 epoch57，2026-12-07 11:13:37–40 UTC，slot0/type0/lv200，111/(176,116)，GP4172224835，HP39543/39543，MP915/915，free_points0，四属性1116/907/716/705。20背包/11装备/8宠（3出战+5口袋）。全字段与原宠记录保存在T407报告，不凭旧摘要猜新状态。

- 普通3704背包18×**985**，T398唯一消费后本次正常重登所选字段一致；9004×1装备6（option8/10，synergy194/24，duration0）、背包19空及GP亦一致。本次零BB/零资产操作，仅login/select/logout。
- 其他已知物品6162槽5×1、107槽6×3、170槽10×1、806槽17×1未用；装备11合法9485有时效，协议装备0..14，不能裁成1..10。其他时效/宠物保存语义不由本次有限核对宣称完成。

**专用1707120701**：本批未操作，最后T384 epoch47，uid1/slot1/type0，serial7716319698333339649，057/(107,108)，lv1/HP16/16/GP275，无出战宠/装备。11背包：0=8326×1(duration10800)，1=8593×99，2=8115×9，3空（5904已售），4..6=5905..5907，7/8=5908，9/10=5909，11=5910各1。六口袋：0=208lv16variant0 HP121/121 MP35/35；2/3=208lv16variant1 HP126/136；4=327lv38variant1 HP717；5=278lv35variant1 HP514；19=341lv38variant1 HP689，均无装备。T248奖励墓碑b3162d4e-a9ee-4fa7-85f2-18b4a65e124f不重领；806购买/8115复活均已执行不重做。

## 当前实现、证据与未验边界

- **成长分配已接正式角色/Y入口**：ce4f4db，T400纯模型/T401UI/T402会话及root T403。单次BB03 index1..4、真实BC P→P−1，完整预览/取消/共享锁/旧epoch隔离，不本地预测属性。B6/B8自身成长投影及pending冲突已接。T406修复切图最新未决收据丢失，9fae5b9；独审复核通过。
- **默认回归3300 Python/102.072秒，全部默认Node/地图/轨迹通过，无资源跳过**：[T406结果](evidence/t406-regression.json)。覆盖恢复修复与T407工具；不等于实服分配验收。
- **T405真实Chrome159离线合成9组**：正常角色控件、取消/单次意图、消息先于HTTP、B8、历史/旧流/共享锁/390px通过；root核62源/61实际HTTP响应/5图，原报告SHA2d1896fe9bbaf31136b3cdc546fe5c476ec1070374f53ed301fbb3aef047bcc8。[证据](evidence/t405-growth-browser-01/README.md)。仅合成前端。
- **T407真实角色入口/零点与保存有限核对通过**：source/loaded04ecb1d，root核123源/63实际HTTP静态/2图，只有login/select/logout，四属性/HPMP/自由点显示服务器值，零点禁用与Y正常；3704×985保存及9004/GP所选字段一致。原report SHA1162a34c207421c6c23f9a5c10a62be1fd58eabd877ceacfadc4adf4ea70de84。[证据](evidence/t407-growth-entry-02/README.md)。01系统Python缺Playwright在登录前失败、零POST，原报告保留。
- **真实成功BB/升级仍待**：arlen当前0点，不造非零值。T408复用路线/配置证据，专用lv1可召208lv16但缺已证适合目标；不能把112通路等同可升级，暂不强攻101级怪。缺口保留，不重复区域研究，不宣称本环境不可用。
- **已验旧闭环直接复用**：T392普通9004穿脱/刷新/原包、T394所选SQL、T395有限重登（原failed保留）；T398受伤单瓶37741→39543/986→985及T013恢复；T379出售/T383SQL/T384重登；T354卷轴/T359召唤收回与105秒静默/T370SQL。详情沿历史，不为补图重做资产操作。

## 活跃任务、归属与下一步

- **T409短期agent已交付停写，仅新增docs/tasks/T409-skill-allocation-rules.md和可选tools/research_skill_allocation.py**：复用T045已有48/47定位，查明已有角色技能SP分配的精确请求/结果/原界面条件，目标是下一条正常I面板可玩闭环；不得实服/SQL/凭据/公共生产修改。主库已有最新T407技能表供只读选候选。
- root负责公共接口、生产集成、正常UI、真实操作与最终验收。T405/T406/T408已停写，T408报告只给具体前件不扩展研究。其它无活跃执行者/工作树。
- 下一步按T409明确协议落实技能分配，已有角色真实点数可用性先核；成长成功样本仍在矩阵保留，发现具体合法前件才推进，不把可选前件阻塞整个目标。

## 授权和里程碑清理

用户已明确允许测试服**任意虚拟资产使用，无需逐次审批**；不包括现实付费、删除/重置角色存档、DB/服务端规则概率/GM写入、共享中断、无关玩家交互或公开服务。凭据只在既有helper内存/输入流，不进stdout/argv/报告/截图。原目录只读研究。

**T403里程碑已清t400/t401/t402/t405四工作树及临时本地分支**，原提交与集成cherry完整补丁等价、所有执行者已停、无未提交/独有成果，T405六份var材料先归档，bundle已verify。保留main/current，无其他工作树。[清理证据](evidence/t403-worktree-cleanup.json)，bundle var/milestone-archives/t403/accepted-growth-task-branches.bundle。附件已解除。以后每里程碑同样先归档、核等价与归属再清理，不等完整项目结束。

T409原件full-source root复核通过，48/47单项flag0/46双证与封顶裁减契约已收束，准备T411纯模型。T410在独立worktree t410（basefc7db70）实现root-only新slot2/1707120702正常创建/同Manager首入工具；先核fresh02空槽及既有两角色不变，正常模板4×4+5以5次DOM点分得到6/5/5/5，不修改旧角色。尚未执行创建。130新手出生将绕开既有专用角色无返130普通路的具体前件，不重新调查区域。

当前活跃实现：T410工作树/分支codex/t410-new-growth-hero，basefc7db70，仅新建root-only创建工具/定向unit/任务单；T411工作树/分支codex/t411-skill-allocation-intent，baseb479ee7，仅新gateway/skill_allocation.py及定向unit/任务单。两树均已attach。T409研究已停且root full-source通过；无其他游戏执行者。T407租约已释放，运行仍offline58/close57/PID89801 loaded04ecb1d，不因新文档提交改变loaded。

**最新运行覆盖前述旧PID**：root已正常停止offline58的89801/89794并核五端口无监听，启动session12764，PID93082/父93052/cwd主库，loaded db96cf5a824683bdbacae161addf1bb4208c7a8c，81Python逐字核，evidence/t410-loaded-runtime.json。T410实际唯一创建slot2/1707120702并同Manager首入130/(134,157)，lv1 HP16/16 MP15/15/free0 GP0、空全部资产，原两角色完整02未变；正常offline60/close59，root租约已释放。journal8e0ff428-50be-494a-82b7-4afa105f0ae7不可重发。root核163源/64静态/3图，evidence/t410-growth-hero-creation-01。后续自然成长必要重登顺带核保存。
T413 UI与T414会话正分别在独立t413/t414树（basedb96cf5）实施，只改分派新文件，root独占公共接线；T410/T411树已停且提交集成，待新手/技能里程碑清理。
