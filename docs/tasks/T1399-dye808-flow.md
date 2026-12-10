# T1399 · 同图808正常购买与染色流程

基线728c8474，依据T1396以及T1392已归档原配置/历史9C/精确头像资源前件。仅增加显式`run808(x,raw)`；808尚无本任务实际购买/施用/保存。root独占认证、租约、加载身份、前像、最终原包审计、正常退出。

实现沿用现`_Dye807Flow`，内部材料仅真int807/808，808+prepared拒绝。808要求fresh完整slot2/1707120702/type0/Lv20、111、色23017、GP7982724、空装备、六口袋无活动宠、无808及空袋槽、精确染色能力。完整资产由真实`Dye807Assets(...,prepared=False,item=808)`核；两proof显式`item=808`，不修改helper时界/归一规则。808最多300秒、12次同图移动，只有当前66开店、一次808普通购买、关闭、一次染色、完成后一次resync；没有283/transfer/其它业务。两个807入口仍原资格/预算/默认proof调用；三入口共享失败后禁止重入，807不允许借808启动后继续。

完整9C保留重复行与原编号，选择第一个当前808行；mode0/tax100/正价≤500、count1与ordinary-808-v1严格匹配。购买85/BE证明后的实际袋槽是染色源，不预定13或目录2/15。染色期待23017→22176，真实FC/源85与完整public receipt验证；未知/部分/拒绝不重发、不恢复补ACK。before/body/request_count及原样after先留候选，候选不代表guard通过。取消和硬刷新零POST，恢复业务计数只100/105各1。头像固定`0:0:0:22176`、hair-layer4-v2及已加载图片检查；不生成或改缓存。

## 对root的精确接口与标签

入口`run808(x,raw)`，root钩子仍仅`x.dye807_boundary(stage,before,after)`的`fresh`、`resync_before`、`recovered`。不创建浏览器、登录、CLI、连接、服务、退出或清理栈。

808报告键：`dye808_started`、`dye808_candidates`、`dye808_purchase`、`dye808_dye`、`dye808_buy_cancel_zero_POST`、`dye808_use_cancel_zero_POST`、`dye808_reload_zero_POST`、`dye808_status`。终态字符串为`observed_purchase_different_color_recovery_requires_root_review`。没有旧807别名；807报告标签原样。

808快照：`dye808_fresh`、`dye808_before_buy`、`dye808_purchase_candidate_unvalidated`、`dye808_purchased`、`dye808_before_use`、`dye808_use_candidate_unvalidated`、`dye808_dyed`、`dye808_before_reload`、`dye808_reloaded`、`dye808_recovered_before_validation`、`dye808_final`。截图另含`dye808_buy_cancel`、`dye808_use_cancel`、`dye808_changed_color`、`dye808_recovered`及`dye808_purchased`。候选元数据`step/validated=false/before/body/request_count`对应原样after快照；不是成功副本。EXTRA807追加T1396/本任务，原helper与测试已在闭包。

## 有限验证和原失败

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1399/run_combined.py`：48项通过，19真实helper+29 flow（旧23+新增6）。独占冻结副本只加载provider/helper/fixture，不提交其文件，不修改本树产品；默认整套未运行。两成功synthetic组合（FC→85、85→FC）和两缺BE/FC反例调用真实购买/染色模型、完整资产/原包proof，非mock资产。页面/导航/root认证为内存替身；因此不证明真实页面操作、实服结果、Windows视觉、保存或活动宠回滚。占13后实际新源19仅合成反例，执行不硬编码此槽。原806 `assets/choose/proofs/run/main`五函数逐字相等检查通过，80723旧检查全部通过。

- `legacy-01.log`首轮4 errors：批量标签替换误触共享hook及对象构造测试未给旧item身份；修固定hook、测试显式item807后`legacy-02.log`23项通过。原日志保留。
- `controls-01.log`28项通过（当时尚未追加整链test）。
- `combined-01.log`首轮4子例失败：808 synthetic fixture沿历史shop能力，未发布808能力。测试改用真实`shop_session.shop_capabilities()`冻结provider投影；没有放松生产能力门。`combined-02.log`48项通过，原失败未改。

冻结依赖：T1397 `shop_purchase_profile.py` SHA9398d2f80bb24137aafc6c86ce0fd4d8949181904d04c1dd031a7d319ded3526；T1398 `dye807_assets.py` SHA5503c71ddd1b80a05978a61091b2ade32ce62b52cd87cb795d4b2c4a9b29c81d；真实fixture SHA db44d6967ef226438a81deb12c8d544f920b72320511fd24f793a93e84a7f794。来源与本交付文件/全部日志指纹见独占`var/t1399/SHA256.json`。本任务无网络/SQL/凭据/浏览器/游戏/服务/配置/共享缓存读写操作；仅授权源码与脱敏证据读取、树内实现和离线检查。交付后停止待root顺序验收。
