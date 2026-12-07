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

- root：T416技能分配正式入口已离线验收，尚无真实48；T415实际自然成长后暴露加点位置门禁已修，loaded网关尚为7363922（未加载db506d7修复）。负责公共接口/集成/真实测试/证据与清理。
- **唯一活跃子任务T419**：独立t419树/base db506d7，仅新增成长重登工具、定向unit、任务单。正常选既有slot2核T415 lv6/free25/GP12000/SP5保存，正常Y一次BB与随后重登核消费；无实服/SQL/凭据/进程/cache权限。root审查后执行，不创建/奖励/移动/战斗。
- T413/T414纯UI/会话已集成、主库独审；T417 Chrome复验8组通过，原失败20文件全归档。T418原件首技能学习路径已确认；T420真实只读成本skill1=3000GP/0SP/无前置组，console退出且offline62未变。新角色已有足够GP/SP，但尚需正常到057及当前NPC267与学习闭环实现。
- 下一步先完成T419真实BB/保存，随后正常学习→技能分配闭环；只调查具体阻碍项，复用130→057已验机制（383奖励不是免费出口，不能盲重发旧角色墓碑）。

## 授权和里程碑清理

用户已明确允许测试服**任意虚拟资产使用，无需逐次审批**；不包括现实付费、删除/重置角色存档、DB/服务端规则概率/GM写入、共享中断、无关玩家交互或公开服务。凭据只在既有helper内存/输入流，不进stdout/argv/报告/截图。原目录只读研究。

**T416里程碑已清7套任务工作树/临时分支：t410/t411/t413/t414/t415/t417/t418**。全部停写、工作树干净、原提交与cherry完整补丁逐字等价；T417全部20份var先归档；bundle已verify。保留main/current与活跃t419，不推送、不改历史。[清理证据](evidence/t416-worktree-cleanup.json)，bundle `var/milestone-archives/t416/accepted-task-branches.bundle`，附件已解除。更早T403清理沿历史记录。已清任务成果仍在主库，整体功能真实验收缺口不随清理消失。
