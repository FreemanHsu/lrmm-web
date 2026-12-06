# T030 核心拾取网页入口
基线e7c7f67，T028纯模块已交付。必读docs/research/core-pickup.md、docs/CONTRACTS.md、gateway/core_pickup.py、web/gameplay-ui.js/index.html及现有tests。
独占web/gameplay-ui.js、web/index.html；新tests/js/test_core_ui.js、docs/tasks/T030-core-ui-delivery.md。仅这些文件；不改standalone/live-connection/scripts/test.sh/现有tests。共享checkout严格归属，无联网/游戏/控制台/进程/缓存/提交。
约定：ground kind0保持item/count；kind1改resource/variant，不带item/count；每个70新appearance有generation正整数，所有drop保留id/kind/cell/received_ms。kind1不是堆叠。
API /api/core/pickup {epoch,request_id:uuid,expected:{id,kind,resource,variant,cell,generation}}；不另传dropid。返回{kind:'pickup_core',request_id,drop:expected,status:pending/confirmed/rejected/conflict/unconfirmed}，沿inventory_operation SSE与world.inventory_operation共用资产状态。fresh pet事件{type:'pet',pet:fullrecord}更新world.pets[stringstorage:slot]；pet_snapshot事件{complete:false}将flagfalse（当前仅未知91时恢复）。
点击同一靠近拾取按钮可选核心；需要world.pets_snapshot_complete===true、空storage1槽、存活、无pending经济操作。接近保留3次无进展上限/epoch取消，整个接近阶段每次核对原dropgeneration不变，不能自动拾取复用ID新物件。发送expected取初始选择snapshot；服务器最终重检。不预测宠物新增/不在87出现时宣称核心已获得；仅inventory_operation confirmed说明新宠物口袋记录与自己拾取确认齐全，partial等待/失败明确，不能lateHTTP覆盖SSEterminal。
新增只读宠物口袋视图（20槽/已占计数，名称种类、slot、原始variant可不展示给玩家），区分出战与口袋；无召唤/合成/转移/删除操作。没有可靠核心图标继续明确占位而非装作原图；主agent未来补资源，不能把UI称完整。
修订kind1名称/地面列表不显示count；原普通物品/背包/HP行为与原图引用保持。取消操作允许离开选择不发请求；经济pending关闭时不能撤销已发送包。
测试：核心generation变化接近取消、正确expected/UUID、snapshot未完整/容量满禁用、core87不假成功、67先/后UI仅权威显示、SSEconfirmed压过HTTPpending、旧epoch/失败不覆盖新world；HTML纯文本。仅离线node stubs。
主agent负责网关API/事件路由/默认测试注册。交付新测试、代码、限制。
