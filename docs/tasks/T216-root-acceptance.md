# T216 root 实际菜单验收

2026-12-07；不是首次创建/首次入图，不重跑T193。自有39791在offline3完整close2、代码来源核实后停止，端口释放；新42453/session18882加载c4aaff5。真实操作权只给root，新角色1707120701/slot1；旧角色完整02公开行保护摘要保持一致。

## 首轮失败保留

工具c4aaff5/digest14027b8cac9fb8eacb3f1401362c4fb4aa4021fc03d3ff1dda84b1b126524eec。Manager06发出时仍保留lobby，工具错误用character_selection是否清空推断尚未提交，报Unexpected Manager opcode。无Zone、无NPC请求；正常close2仅login/manager，结束offline3。evidence/t216-starter-menu-live-01原报告不改。

436243b只修工具提交后审计：已执行本轮select后的观察允许06，login仍独立严格限制。新增pending lobby下06通过、05拒绝测试，22项mock通过；生产未改、未重启和自动补发。

## 第二轮实际通过

2026-12-06T23:42:41.441046Z至23:42:44.355948Z，Chrome159.0.8154.58。工具436243b21968fc65f43556e64c29a1fc1fe16bf9，digest0b617c918f3d94378b2c62a0c397a9cb987cd4d5e08f0750cf5f6625bc661d70。加载生产c4aaff526341dcb6bf79aa52bf11d1dc0f46621f，gateway字节与工具提交一致。

- 正常页面login/select/NPC383 open/local close/logout五POST，全部200；唯一A6和A7，关闭后A6仍1。当前NPC是kind5/index0/resource383/(134,151)。两项菜单ID0/2与T213原Lua常量一致，choice2禁用，未调用select。
- 新角色130/(134,157)、gold0、HP16、空背包装备宠物技能；服务器43=`430000`完整空任务表，66称号0。初态、关闭前及网页投影一致。资产摘要ff4103795673f4a800c26d609eaf32d0a51eacf4b517e595a9a934914e4bb02c不变。
- offline3→online4→offline5/retry0，last_close4完整login/manager/zone。之后root只读GET再次确认offline5/完整close4；操作权释放。
- 报告evidence/t216-starter-menu-live-02/report.json，SHA f8404f17e81db044bf8bbda712e822e851e283a80333ab6334cb48e3d7bcc085。root复算251源、49资源、1图摘要并查看菜单截图，全部一致。quest-initial.json补有限实际43及66摘要，不保存完整66。

没有领取奖励、移动、消耗、复活、召唤、SQL或原Windows完整视觉对照。实际42/57变化、完整任务面板和持久化仍未验收。历史T200存档只作起点，不冒称当前代码的新SQL。
