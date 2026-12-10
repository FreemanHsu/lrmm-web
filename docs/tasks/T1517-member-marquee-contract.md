# T1517 普通世界态右键矩形成员选择共同接口

基线19a5dbe2（游戏后端7b81d87c）。依据T1514同1707十个原窗口及T1027/T986，原右键矩形对主人与当前活动宠的可渲染位置点减镜头作包含边界测试，不用网格中心或sprite碰撞框代替；空框是否全选取决于原悬停实体指针。T1520仅补这个局部纯命中前件，未确认条件不得猜。

交付是正常右键拖框→同一成员选择源→下一次明确左键沿既有移动命令。右键本身不调用任何pickAt、移动、游戏API或改变控制组偏好。root独占world-player输入/绘制接线，子任务无实服、共享cache、公共交叉文件写权限；先候选再顺序集成。无新增后端/API/codec/传输栈。

## 原子选择接口（固定）

`MemberSelectionUI.applyMembers(expected, members)`：

- expected是既有`snapshot()`完整结构 `{mode,epoch,entry_generation,revision,actors:[{slot,generation}]}` 的独立副本。
- members是当前角色运动槽0..3的递增、无重复精确`{slot,generation}`数组，长度0..4。不是活动宠storage slot，不能靠数组下标映射。
- 方法先sync当前context；expected必须与当前snapshot逐字段/类型/完整键精确同值。禁用/失效/未知成员/代次/重复/逆序/额外字段均返回`{applied:false,selection:当前独立snapshot}`且不应用目标集合。sync本身按旧规则处理已发生的上下文变化。
- 成功只调用一次现有`_select`；0个none、1个single、2..4个subset，返回`{applied:true,selection:独立snapshot}`。重复同值无需增revision/通知。此接口不表示原空框一律none；手势层仅在已确认原分支时决定调用。
- 不改旧choose/toggle/selectGroup/storeGroup行为和本地偏好，不另维护成员集合；方法同步完成，无await。

## 矩形纯几何（固定）

新`web/member-marquee.js`导出纯`rectangleMembers(start,end,points)`，三参数只含当前canvas backing坐标。start/end精确`{x,y}`有限数；points为递增无重复0..3精确`{slot,generation,x,y}`有限数列表。无效输入返回null，合法空框返回空数组。按两轴min/max、四边包含命中，输出精确独立`{slot,generation}`数组，不修改输入。不得带网络/DOM/偏好副作用。

普通世界输入root后续接线使用同一canvas CSS→backing换算与同一sim actor.pos−camera坐标；禁止以服务器cell直接代替当前呈现位置。gesture绑定pointerId、epoch/entry、成员代次、原选择revision、全部候选位置及camera/尺寸；变化、断线、失焦、lostcapture、cancel、模态/业务busy/特殊目标选择都清反馈并取消，不恢复旧选择、不派发命令。这是网页有限准入/取消策略，不称原特殊模式已经复刻。仅无组合键、静止当前候选；原组合保留集合/移动中选择仍欠。

右键分流必须在旧camera drag/click分派之前；阻止canvas内contextmenu，不改其它页面区域。既有左键拖镜头/点选与普通左键命令保留。手势可见矩形使用网页绘制，非原素材像素验收。

T1520已确认原hover为最多八层原frame范围及RLE像素命中，现有网页近似pick框不能当原无实体证明。首批明确采用网页输入适配：右键拖框完成后，仅对非空的当前自有位置点集合原子替换；空结果保留当前选择并提示，绝不自称原空框none或原全选。起点不虚称原空地；原起点点击置位/组合保留、完整像素hover及条件全选仍欠。按下不清现选择，完成才替换，是公开的网页交互适配；原位置点和包含边界算法仍逐原证实现。右键短点/不成矩形取消。此决定隔离未知原分支而保持非空框选可操作，无游戏规则或协议变化。

## 验证与实际边界

检查精确选择拒绝、代次/revision竞争、无偏好写入；四方向/四边包含、非整数坐标、逆序/重复/未知数据；正常Chrome的右键零POST、取消/模态/旧代次清理及旧左键/组选择保持。实际移动复用当前现有有界流程与资产守卫，必要设置需root另取fresh前像，不写死历史实体。至少一次新右键入口的成员集合确实影响后续服务器权威移动，不能用离线按钮或旧T1033代替。

总目标与双队列保持；本批不宣称多玩家、原特殊选择全覆盖、Windows像素/时序或活动宠生命保存修复。

## 无DOM手势控制器（固定）

同一member-marquee.js另导出`MemberMarquee`。`begin(event,frame)`/`update(event,frame)`返回boolean，`finish(event,frame)`返回`{status:'selected',expected,members}`或`{status:'empty'|'cancelled'}`；`cancel()`无副作用清内部状态，`rect`只读返回独立`{left,top,right,bottom}`或null。返回selected后也清内部状态。几何函数仍独立可用。

事件为host转换后的`{pointerId,button,buttons,x,y,altKey,ctrlKey,metaKey,shiftKey}`，无DOM对象。只button2开始/完成，保持时buttons==2；任意修饰/不同pointer/失效数据取消。frame精确`{ready,blocked,binding,points,camera,width,height}`，binding为上述snapshot，points为全部合格静止当前成员的屏幕点；camera精确有限`{x,y}`，width/height正整数不超过8192。ready必须true，blocked必须false；points非空。begin时绑定所有这些字段的值，随后frame除只读同值副本外任何改变取消。开始点须在画布内；更新/完成终点夹到0..width−1/height−1；拖动距离需达到6个backing像素才完成，短点取消。原1024×768夹取适配到当前canvas分辨率、6px短点门均为网页输入适配。

控制器不监听事件，不持有DOM、网络、storage、timer或全局world；root负责每次render/事件重取frame并在离开/失焦/模态/手势失效时取消。界面提交只经过applyMembers，拒绝时不会调用command。任何cancel/empty都不能隐式select-all或发请求。
