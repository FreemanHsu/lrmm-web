# T208 · NPC383实际离线Chrome验收
root准备并实际运行tests/browser/test_npc_art_offline.py，正常index、随机127.0.0.1静态端口、禁止全部API/外部/WS。用生产GameplayUI.sprite独立synthetic actor，14时间点×方向0/7，共28次；独立typedarray拷贝原图集与按原时序推得的frame比较，全部RGBA差异0，覆盖600/3600ms首帧停顿与单方向fallback。实际空宠物正常UI召唤按钮禁用。
Chrome159.0.8154.58，两轮均PASS，无blocked/page/console/WS错误、server/browser已关闭；01截图受页面canvas全宽CSS放大，像素本身通过。02工具限定320×240显示、补import helper源hash，root复算所有源及截图并查看。两报告均归档evidence/t208-npc-browser-01/02，工作树指纹在各report中；02只代表该时刻源码，不冒充后续改动已测。
明确OFFLINE/SYNTHETIC红标，未登录或操作实际NPC，没验证NPC菜单/奖励，也没有Windows逐帧显示格式对照。T204原资源5unit+5asset由root重跑通过，正式build_preview和assets-manifest现包含NPC383缓存。
