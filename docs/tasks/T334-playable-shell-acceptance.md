# T334 — 正常游玩入口集成验收（root）

基线b470267，T332实现HTML布局/本地shell，T333独审，root拥有world-player.js仅两处标题文案、独立浏览器检查、README/CURRENT/FEATURES/PROGRESS。不得改协议动作，不需要新的经济或旧闭环实服重测。主库网关loaded f18b30a仍offline32/retry1，root唯一live权，子任务禁止连接。

验收：真实Chrome仅本机隔离静态server，阻止所有/api与外域；1440×900首屏地图/登录与正常入口；小屏无整页横溢；调试默认关闭；本地背包/宠物/NPC服务开关不产生请求；技能I与输入焦点语义保持；各原DOM id唯一；已存在UI处理器不丢失，任何状态驱动显隐不被shell覆盖。已验协议与T330真实移动/刷新恢复证据复用，不冒充新布局实服截图。
