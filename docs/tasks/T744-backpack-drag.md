# T744 · 正常背包拖放预览

状态：已分派，待验收。共同基线3dc4aaa，隔离codex/t744-backpack-drag，树/Users/jun/.codex/worktrees/t744/lrmm-web。
目标：正常背包增加拖至空槽的整堆移动预览，以及已有3704拆分/合并、普通单件交换的拖放入口；drop绝不发请求，沿用已有显式确认与权威结果。不得增加未经协议验证的物品类别。保持点击/键盘/手机现有可用入口。
必读README、ARCHITECTURE、CURRENT、CONTRACTS背包/共享锁、T005/T102/T106/T108/T633/T634、docs/research/inventory-split-merge.md、web/gameplay-ui.js、inventory-transfer-ui.js、world-player.js对应初始化/门禁、tests/js/test_inventory_ui.js和test_inventory_transfer_ui.js。
已确认：背包移动、3704拆合、普通单件交换各有既有协议与经济证据；仅入口改动复用，不重新研究所有药物。拖放需记录epoch/stream/generation与完整源/目标快照，期间更新/新entry/锁/关闭/取消不得留下可发送旧预览；不可信外部DataTransfer不能制造动作；取消零POST。无网络请求/扣量乐观状态。
独占范围：新增web/inventory-drag-ui.js、tests/js/test_inventory_drag_ui.js、本任务；可最小改web/gameplay-ui.js、web/inventory-transfer-ui.js暴露受守卫预览方法，先告知root接口。不得改world-player.js、index.html、scripts/test.sh、共享契约/总状态（root接线）。不得改网关或任何生成缓存。
交付可操作组件和有意义离线测试（合法/非法目标、拖后状态变化、跨entry、共享锁、重复drop、取消、拖出/关闭），说明root接线调用及原版交互差异。不强制协议立即执行语义，明确web保留确认。无真实Chrome/API/SQL/进程/登录/配置/共享缓存/原目录修改。提交+测试+未验界限，停止树并列独有var，root待验收后清理。
