# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。**总目标未完成，不报整体百分比。** [功能矩阵](FEATURES.md)、[公共契约与授权](CONTRACTS.md)、[统一进展](PROGRESS.md)。本批历史见[tasks/T394-407-current-history.md](tasks/T394-407-current-history.md)，以及[tasks/T409-415-current-history.md](tasks/T409-415-current-history.md)，更早沿其索引。不要把历史运行状态当现在。

## 仓库与运行

- 唯一主库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`；main保留143063a，无remote/适用AGENTS；实际HEAD/改动以Git为准。
- 自有网关 **PID95887，父95870，启动session14452，cwd主库，仅127.0.0.1:18800**。loaded **7363922e9a879b15b7976145e8a664863337f9c5**，82 Python文件逐字核：[运行证据](evidence/t415-loaded-runtime.json)。主库新接线尚未重启加载。
- 最后实际T415：**offline62/retry0/world=null/ready=false/connected=false，last_close61 complete login/manager/zone，zone_connections0**。root唯一实服/SQL/凭据/进程/cache操作权；T415租约已释放，无在线角色；下次操作须fresh核。
- 正常启动 `LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`。配置/生成缓存可用，不依赖Windows客户端启动；不公开服务、不重复迁移。实际浏览器工具用`.venv/bin/python`，系统python缺Playwright。

## 当前角色与资产

**arlen1707**：最新T407 epoch57，2026-12-07 11:13:37–40 UTC，slot0/type0/lv200，111/(176,116)，GP4172224835，HP39543/39543，MP915/915，free_points0，四属性1116/907/716/705。20背包/11装备/8宠（3出战+5口袋）。全字段与原宠记录保存在T407报告，不凭旧摘要猜新状态。

- 普通3704背包18×**985**，T398唯一消费后本次正常重登所选字段一致；9004×1装备6（option8/10，synergy194/24，duration0）、背包19空及GP亦一致。本次零BB/零资产操作，仅login/select/logout。
- 其他已知物品6162槽5×1、107槽6×3、170槽10×1、806槽17×1未用；装备11合法9485有时效，协议装备0..14，不能裁成1..10。其他时效/宠物保存语义不由本次有限核对宣称完成。

**专用1707120701**：本批未操作，最后T384 epoch47，uid1/slot1/type0，serial7716319698333339649，057/(107,108)，lv1/HP16/16/GP275，无出战宠/装备。11背包：0=8326×1(duration10800)，1=8593×99，2=8115×9，3空（5904已售），4..6=5905..5907，7/8=5908，9/10=5909，11=5910各1。六口袋：0=208lv16variant0 HP121/121 MP35/35；2/3=208lv16variant1 HP126/136；4=327lv38variant1 HP717；5=278lv35variant1 HP514；19=341lv38variant1 HP689，均无装备。T248奖励墓碑b3162d4e-a9ee-4fa7-85f2-18b4a65e124f不重领；806购买/8115复活均已执行不重做。

**新专用1707120702**：最新T415 epoch61，130，lv6/HP22/22/MP15/15/GP12000/free25/SP5，stats=[0,6,5,5,5,3,3,1,5,0,22,15,22,15]，背包/装备/宠物/技能/任务全空。8段真实移动、1次普通攻击/停止、resource2/lv1死亡，B8五次升级+B6经验700、46/BE自然奖励。随后Y加点被位置门禁HTTP409拒绝，零BB、无消费；已正常离线62/close61。latest69,136→68,135但position_valid=false，保存坐标/升级资产待必要重登。原failed报告[evidence/t415-beginner-growth-01](evidence/t415-beginner-growth-01/README.md)保留。T410创建journal `8e0ff428-50be-494a-82b7-4afa105f0ae7`不可重发，三槽占用；本次已正常核初始所选保存。

## 当前实现、证据与未验边界

- **成长分配已接正式角色/Y入口**：ce4f4db，T400纯模型/T401UI/T402会话及root T403。单次BB03 index1..4、真实BC P→P−1，完整预览/取消/共享锁/旧epoch隔离，不本地预测属性。B6/B8自身成长投影及pending冲突已接。T406修复切图最新未决收据丢失，9fae5b9；独审复核通过。
- **默认回归3300 Python/102.072秒，全部默认Node/地图/轨迹通过，无资源跳过**：[T406结果](evidence/t406-regression.json)。覆盖恢复修复与T407工具；不等于实服分配验收。
- **T405真实Chrome159离线合成9组**：正常角色控件、取消/单次意图、消息先于HTTP、B8、历史/旧流/共享锁/390px通过；root核62源/61实际HTTP响应/5图，原报告SHA2d1896fe9bbaf31136b3cdc546fe5c476ec1070374f53ed301fbb3aef047bcc8。[证据](evidence/t405-growth-browser-01/README.md)。仅合成前端。
- **T407真实角色入口/零点与保存有限核对通过**：source/loaded04ecb1d，root核123源/63实际HTTP静态/2图，只有login/select/logout，四属性/HPMP/自由点显示服务器值，零点禁用与Y正常；3704×985保存及9004/GP所选字段一致。原report SHA1162a34c207421c6c23f9a5c10a62be1fd58eabd877ceacfadc4adf4ea70de84。[证据](evidence/t407-growth-entry-02/README.md)。01系统Python缺Playwright在登录前失败、零POST，原报告保留。
- **真实成功BB仍待，升级已有样本**：arlen当前0点，不造非零值。T408复用路线/配置证据，专用lv1可召208lv16但缺已证适合目标；不能把112通路等同可升级，T410已正常新建专用角色入130，T415将用fresh低级目标推进。缺口保留，不重复区域研究，不宣称本环境不可用。
- **已验旧闭环直接复用**：T392普通9004穿脱/刷新/原包、T394所选SQL、T395有限重登（原failed保留）；T398受伤单瓶37741→39543/986→985及T013恢复；T379出售/T383SQL/T384重登；T354卷轴/T359召唤收回与105秒静默/T370SQL。详情沿历史，不为补图重做资产操作。

## 活跃任务、归属与下一步

- root **T416**：公共生产接线、正常I面板/共享门禁、47部分权威投影和恢复；T413 UI与T414会话已审查集成，正在实际dispatcher与默认回归。尚无48实服结果，不把离线等同成功。T414只读复核生产接线，无修改权限。
- **T415**：独立树t415/base d17cacf，仅root-only tools/check_beginner_growth.py、定向unit与任务单。现有slot2正常登录，130短段移动找fresh低级怪、最多5目标/有界真实战斗，取得B8/点数才由正常Y入口一次BB；无创建、奖励、GM、SQL或实服权限。root审查执行。
- T409原件规则root full-source通过；T411纯48/47意图已集成；T412固定只读配置实际31属性/140阈值/31支持，无不可用；可信provider已接，不等于运行内存配置或实服结果。arlen18技能全满级，90SP不能冒充可升级前件。
- T410/T411/T413/T414均交付停写；t414仅临时只读复核。五任务树保留至验收/必要证据归档。root独占公共文件/缓存/真实操作，不与子任务争抢角色。
- 先完成生产接线验证、仅重启自有已离线网关一次，再执行T415正常成长与保存必要核对。单技能分配实际成功前件与新技能学习仍保留，不重复既有区域研究。

## 授权和里程碑清理

用户已明确允许测试服**任意虚拟资产使用，无需逐次审批**；不包括现实付费、删除/重置角色存档、DB/服务端规则概率/GM写入、共享中断、无关玩家交互或公开服务。凭据只在既有helper内存/输入流，不进stdout/argv/报告/截图。原目录只读研究。

**T403里程碑已清t400/t401/t402/t405四工作树及临时本地分支**，原提交与集成cherry完整补丁等价、所有执行者已停、无未提交/独有成果，T405六份var材料先归档，bundle已verify。该次保留main/current；本批新增活跃工作树见上文。[清理证据](evidence/t403-worktree-cleanup.json)，bundle var/milestone-archives/t403/accepted-growth-task-branches.bundle。附件已解除。以后每里程碑同样先归档、核等价与归属再清理，不等完整项目结束。

T415真实失败定位：成长会话复用了装备静止位置门禁；T399原件BB无位置参数/要求，root改为独立成长ready保留完整资产/活着/共享未决检查，空间位置证明仍false供NPC等使用，未把未知位置改真。新增2回归与28成长/36技能会话通过。T417发现390px技能select长选项撑到520px，root CSS约束label/control，待独立Chrome复验。T418原件首技能候选已交付未集成：057 NPC267菜单回避术skill1，真实价格/学习前件需固定只读核验；新角色现有GP12000/SP5，勿沿旧GP0判断。

T417浏览器已root验收集成1f67852，db506d7 CSS复验8组/390px无溢、63source/62HTTP/5图，20个原件（含01/02失败）归档。T418研究集成2019d1e并root full-source通过；T420固定SQL实际skill1=无前置组/3000GP/0SP，已归档、只读console退出，offline62未变。T419正在独立t419树/base db506d7实现既有slot2成长重登/一次BB/保存核对工具（仅新增三指定文件、无实服权限）；t417/t418停写。当前准备T416阶段任务树清理，不等完整项目结束。
