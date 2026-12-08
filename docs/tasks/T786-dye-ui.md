# T786 · 正常染色使用预览与结果

任务基线由root给出。必读T783研究、CONTRACTS最新T784–T787、web/pet-stat-item-ui.js及其DOM测试和gateway/dye_profiles.py。修改范围web/dye-item-ui.js、tests/js/test_dye_item_ui.js及本task；root负责HTML/Gameplay/LiveConnection/shared locks接线，不能改它们。

实现window.DyeItemUI(view)（document或现有全局模式沿pet-stat），公开sync(snapshot,generation)/event(event,generation)/selectSource(slot,record)/cancel()/clear()、busy/getProfile属性按契约。ID dye-item-select(由root外部背包按钮调用可不绑定)、dye-item-confirm/cancel/preview/status；使用选中源、权威profile、当前原色、完整普通记录，预览明确固定颜色和消耗一件，同色也耗；正常文字不显示协议/epoch/资源实现细节。唯一endpoint/body、未明refresh一次不重发、迟到HTTP/旧epoch/代际隔离、历史不补ACK、仅FC实时颜色不等于消费成功。

合成DOM检查正常/取消/同色/色值变化失效/源替换/共享锁/回执重复与恢复等有意义边界，不冒充实服。独立树无私密配置，不联网/游戏/API/SQL/Chrome/进程控制或共享缓存，不改公共文件。交付提交与测试、task记录后停止。
