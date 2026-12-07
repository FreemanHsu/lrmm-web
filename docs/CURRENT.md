# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。**总目标未完成，不报整体百分比。** [功能矩阵](FEATURES.md)、[公共契约与授权](CONTRACTS.md)、[统一进展](PROGRESS.md)。本批历史见[tasks/T394-407-current-history.md](tasks/T394-407-current-history.md)，以及[tasks/T409-415-current-history.md](tasks/T409-415-current-history.md)，更早沿其索引。不要把历史运行状态当现在。

## 仓库与运行

- 唯一主库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`；main保留143063a，无remote/适用AGENTS；实际HEAD/改动以Git为准。
- 自有网关 **PID7824，父7804，启动session8069，cwd主库，仅127.0.0.1:18800**。loaded **777ad8716d09b929b7ac41b7aee7d8add671591b**，84 Python文件逐字核：[运行证据](evidence/t429-loaded-runtime.json)。旧自有PID98494在fresh核offline66/close65后正常TERM退出，五端口无占用才重启。旧奖励原文件SHA5686f870…仍逐字未变。
- 当前fresh事实：**offline68/retry0/world=null/ready=false/connected=false，last_close67完整关闭login/manager/zone，zone_connections0**。T429 grant01在第一次地图点击等待MOVE时超时，只有login/select/logout，零MOVE/零A6/零奖励；原失败报告保留于`var/t429-grant-01`。正常地图已观察8种新增怪物atlas加载，但点击具体截获原因尚未实证。root持有T429唯一操作权，租约`var/t429-root-lease.json` active，目标slot2/1707120702、一次383奖励/130→057、正常关闭及独立重登。工具须fresh核T419保存的完整前态，未通过前不发奖励。其它agent均停写、无实服权限。
- 正常启动 `LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`。配置/生成缓存可用，不依赖Windows客户端启动；不公开服务、不重复迁移。实际浏览器工具用`.venv/bin/python`，系统python缺Playwright。

## 当前角色与资产

**arlen1707**：最新T407 epoch57，2026-12-07 11:13:37–40 UTC，slot0/type0/lv200，111/(176,116)，GP4172224835，HP39543/39543，MP915/915，free_points0，四属性1116/907/716/705。20背包/11装备/8宠（3出战+5口袋）。全字段与原宠记录保存在T407报告，不凭旧摘要猜新状态。

- 普通3704背包18×**985**，T398唯一消费后本次正常重登所选字段一致；9004×1装备6（option8/10，synergy194/24，duration0）、背包19空及GP亦一致。本次零BB/零资产操作，仅login/select/logout。
- 其他已知物品6162槽5×1、107槽6×3、170槽10×1、806槽17×1未用；装备11合法9485有时效，协议装备0..14，不能裁成1..10。其他时效/宠物保存语义不由本次有限核对宣称完成。

**专用1707120701**：本批未操作，最后T384 epoch47，uid1/slot1/type0，serial7716319698333339649，057/(107,108)，lv1/HP16/16/GP275，无出战宠/装备。11背包：0=8326×1(duration10800)，1=8593×99，2=8115×9，3空（5904已售），4..6=5905..5907，7/8=5908，9/10=5909，11=5910各1。六口袋：0=208lv16variant0 HP121/121 MP35/35；2/3=208lv16variant1 HP126/136；4=327lv38variant1 HP717；5=278lv35variant1 HP514；19=341lv38variant1 HP689，均无装备。T248奖励墓碑b3162d4e-a9ee-4fa7-85f2-18b4a65e124f不重领；806购买/8115复活均已执行不重做。

**新专用1707120702**：最新T419 epoch65，130/(68,135)，lv6/HP22/22/MP15/15/GP12000/free24/SP5，stats=[0,7,5,5,5,3,3,1,5,0,22,15,22,15]，背包/装备/宠物/技能/任务全空。T415已真实8段移动、1怪resource2/lv1死亡、五级连升/XP700；当时加点HTTP409零BB原失败保留。修复后T419 epoch63正常Y预览取消零POST，再唯一BB/BC确认力量6→7/free25→24；epoch65正常重登全部所选资产/GP/SP/stats保存一致，正常offline66/close65。[真实证据](evidence/t419-allocate-01/README.md)。T419 reentry01参数误填、登录前零POST失败也保留；reentry02通过。T410创建journal不可重发，三槽占用；旧两角色完整02本次仍不变。

## 当前实现、证据与未验边界

- **成长分配已接正式角色/Y入口**：ce4f4db，T400纯模型/T401UI/T402会话及root T403。单次BB03 index1..4、真实BC P→P−1，完整预览/取消/共享锁/旧epoch隔离，不本地预测属性。B6/B8自身成长投影及pending冲突已接。T406修复切图最新未决收据丢失，9fae5b9；独审复核通过。
- **默认回归3300 Python/102.072秒，全部默认Node/地图/轨迹通过，无资源跳过**：[T406结果](evidence/t406-regression.json)。覆盖恢复修复与T407工具；不等于实服分配验收。
- **T405真实Chrome159离线合成9组**：正常角色控件、取消/单次意图、消息先于HTTP、B8、历史/旧流/共享锁/390px通过；root核62源/61实际HTTP响应/5图，原报告SHA2d1896fe9bbaf31136b3cdc546fe5c476ec1070374f53ed301fbb3aef047bcc8。[证据](evidence/t405-growth-browser-01/README.md)。仅合成前端。
- **T407真实角色入口/零点与保存有限核对通过**：source/loaded04ecb1d，root核123源/63实际HTTP静态/2图，只有login/select/logout，四属性/HPMP/自由点显示服务器值，零点禁用与Y正常；3704×985保存及9004/GP所选字段一致。原report SHA1162a34c207421c6c23f9a5c10a62be1fd58eabd877ceacfadc4adf4ea70de84。[证据](evidence/t407-growth-entry-02/README.md)。01系统Python缺Playwright在登录前失败、零POST，原报告保留。
- **真实成功BB与正常保存通过T419**：source b511792/loaded43e1551，唯一BB、匹配BC/current receipt、正常Y取消与确认、二次正常登录保存；root核各173源/64HTTP静态和4图。请求216d170e-27f8-4b0a-a4b4-2c4faf6fbf41，不重发。实际断线未决BB/拒绝/死亡/四属性机制全覆盖与SQL仍未验。
- **已验旧闭环直接复用**：T392普通9004穿脱/刷新/原包、T394所选SQL、T395有限重登（原failed保留）；T398受伤单瓶37741→39543/986→985及T013恢复；T379出售/T383SQL/T384重登；T354卷轴/T359召唤收回与105秒静默/T370SQL。详情沿历史，不为补图重做资产操作。

## 活跃任务、归属与下一步

- root：T427角色独立奖励会话/Standalone已实现，T424模型与T426持久注册表已审查集成；默认回归已通过、已重载；T429 grant01移动前失败，已正常下线，尚未发送新奖励；root修复驱动的空地点击检查并补点击诊断。真实旧journal字节复制到临时目录严格校验、全局水位推进后旧投影和墓碑不变，实际源未写：[兼容证据](evidence/t427-legacy-compatibility.json)。
- 定向96项生产Connection/会话/注册测试通过；新增6项覆盖A→B→A保存未知结果与匹配重登。扩大回归发现旧合成fixture省略选角身份/entering生命周期，新门禁正确拒绝；已补真实fixture身份和阶段，不放松生产门禁。相关56项通过；最终默认3461 Python/113.318秒及全部默认Node/地图/轨迹通过，无资源跳过，失败日志保留。详见[T427](tasks/T427-character-reward-integration.md)。
- T425已集成af604c6/832b087，主cache/manifest补130实际已见8种怪物（合计15种），原像素/方向/动作引用4项root检查通过，无跳过；63份任务产物已归档，真实正常页面随下次入图核验。[证据](evidence/t425-root-integration.json)。
- T429已交付停写：原82f743e集成eef657d，root全文审查并复跑14项定向通过；独占工具/测试/记录均已主库。工作树`t429`保留供本次实服验收边界。正常登录slot2→实际移动靠近383→原菜单→唯一奖励/130→057→正常退出；独立重登验证保存。公共UI/API既有形状不变，root另核私有耐久字节。agent无实服操作权。
- T421纯学习49/46+BE模型已集成、被动49投影已接；正常NPC267学习发送仍未开放，后续接通真实学习和SP分配。T419/T421/T422/T424/T425/T426/T428均停写；T427已清6套旧worktree/分支，7对提交补丁逐字等价、干净、独有var先归档；保留本批待实服验收T429、main和主分支。

## 授权和里程碑清理

用户已明确允许测试服**任意虚拟资产使用，无需逐次审批**；不包括现实付费、删除/重置角色存档、DB/服务端规则概率/GM写入、共享中断、无关玩家交互或公开服务。凭据只在既有helper内存/输入流，不进stdout/argv/报告/截图。原目录只读研究。

**T427里程碑已清6套：t419/t421/t422/t424/t425/t426**。T425含manifest共64档案文件逐字归档，63payload hash复核，六分支bundle验证；附件已解除。保留main/current及本批待实服验收t429。[清理证据](evidence/t427-worktree-cleanup.json)。

**T416里程碑已清7套任务工作树/临时分支：t410/t411/t413/t414/t415/t417/t418**。全部停写、工作树干净、原提交与cherry完整补丁逐字等价；T417全部20份var先归档；bundle已verify。保留main/current与活跃t419，不推送、不改历史。[清理证据](evidence/t416-worktree-cleanup.json)，bundle `var/milestone-archives/t416/accepted-task-branches.bundle`，附件已解除。更早T403清理沿历史记录。已清任务成果仍在主库，整体功能真实验收缺口不随清理消失。
