# T205–208 root 集成记录

生产：独立宠物召唤session/API、owner原包双证观察、共享互斥；前端正常口袋/出战槽选择、确认、取消、明确收到90/未确认/网关未提交反馈、同epoch刷新跨stream飞行锁、旧context隔离。T207独立发现并复验修复4类前端问题，最终15项通过；root再补HTTP明确未提交时保留前操作并只刷新一次，原15项和新增root用例通过。没有改变权威宠物/物品、伪造67或重发。

NPC383采用独立原np028资源；NPC和怪物数字ID隔离，原timing与dy-7由T204交叉确认。root重建web缓存并记assets-manifest/build_preview，5unit+5assets通过。T208两轮实际Chrome离线28像素检查/空召唤UI通过，01截图CSS放大后02修正并复算截图；不是原Windows比对。

验证：var/t205-integrated-default-01.log保留T200历史证据正向unit与新gateway不兼容的失败；修复测试夹具为归档runtime，并加新文件必须拒绝测试，未修改生产绑定。02默认1434Python与全部配置JS通过、无地图资源跳过。T209新增10项独审root另跑通过，T20522/相关148此前agent实跑；计数不叠加声称全量。新前端最后明确网关拒绝修改后只重跑PetUI及15review，T210继续实际Chrome交互，未实际操作宠物。

当前运行PID31196后端仍665360d，磁盘新gateway不能当作已部署；下一实服必须核offline身份后协调自有进程重启并记录新加载版本。全目标未完成；召回/交换、复活A4/9F、跨epoch召唤未确认历史、真实成功/拒绝/中断/SQL保存和原Windows操作均保留。
