# T390 · 普通装备穿脱生产接线

2026-12-07，root独占主库共享文件，基线73e87d2；T388原52a7d21已cherry-pick为fe24d18。T389会话仍隔离开发，尚无本批真实88/89操作。现网关继续loaded c550099，未重启；历史offline48/close47，不作为新鲜状态。

正常背包内增加一次穿上/脱下的选择、限制、预览、取消与结果入口；顶层snapshot与当前epoch SSE接入EquipmentUI。共享入口互斥包括物品、商店、宠物、奖励、技能与移动；默认不替换占用装备、不让客户端指定脱下目标格、不依据HTTP推测成功。

root对T388全152行UI、测试及交付说明核查后顺序集成。新增生产dispatcher测试覆盖equipment_operation旧/未来epoch、旧generation、重复ID及未ready阻断；真实页面paint组测试覆盖兄弟HTTP完成后解锁及装备未决期间的反向门禁。全部42条默认Node命令通过，日志var/t390-equipment-all-js.log；装备新增24组（含原被动测试），卷轴19组及出售24组通过。仅合成DOM/传输，不是浏览器或实服证据。

接线首遍卷轴回归失败：旧测试按const salePaint提取代码，新接线已改为actionUIs。更新夹具加载实际EquipmentUI并提取当前组，保留原断言，暴露真实PetUI.paint内已有兄弟通知导致递归。生产组增加同步防重入，所有原始bound paint一轮调用，finally解除保护；专属真实生产模块回归通过。不是单改期望消除失败。

后台root接线待T389交付核查后验证：EquipmentSession替代ShopSaleSession，可信provider绑定T387已核配置，独立HTTP入口与完整snapshot，所有当前成功投影包之后传实际before/after并核连续性。尚未执行默认Python全量、本批实际Chrome、实服穿脱、断线或保存验收；不把UI/纯模型标为完整装备已验。
