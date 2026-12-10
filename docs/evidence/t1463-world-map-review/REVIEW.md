# T1463 · M大地图最终有限集成审查

**结论：冻结T1461 UI与修后root接线，在本次有限静态/纯检查范围内未发现剩余确定阻断。** 没有运行Chrome、HTTP、网络、游戏、SQL、VM、服务或进程控制；仅写var/t1463。原生dialog行为与视觉由root正常Chrome验收，不把纯DOM模拟计作浏览器通过。

## 原资源和产品边界

T1460生成器与候选除说明docstring外完整AST相同，五固定原源及五解码SHA核验保持。原et009背景frame0/800×600、212完整地图/36非零x、唯一坐标与边界都保留；原action1缺frame1明确作为未知，未引入worldmapcursor或替代原箭头。x=0不会画中心，地图区域不是角色cell、出口或可达路线。build_preview新增固定build调用、.gitignore仅放行UI/CSS源；旧资源未由本审重建或改写。

## 最终UI

web/world-map-ui.js只读状态：online/ready/connected真值、真整数epoch/entry/stream generation、state.map==world.map、主人姓名/type/13-bit entity及owner_motion_eligibility同epoch/entry。实际world不存在entry_generation时不额外要求，若存在则必须一致。_current另保持state/world/player对象与身份字段绑定。

watermark拒更旧stream/epoch或同epoch较旧entry；新epoch允许entry计数重置。clear保留watermark并清context/坐标/可访问标签；同一合法entry的重新同步仍可接受，由现LiveConnection generation/revision/valid与hydrateLive共同限定真实来源。没有将一个可被任意调用的UI方法冒称认证授权。延迟load只画当时context；clear/offline/destroy及身份对象替换不会通过旧image回调恢复点。

图片限定本地PNG dataURL、800×600实际解码尺寸和同一src；失败隐藏image并清marker，不留浮点。索引名通过textContent，未知id与x=0分别给明确说明。4:3容器和百分比标记同缩放体系；图片拖动被阻止，无点击/传送/路径或网络方法。UI不控制shell开关，不修改输入状态。原图未加载时没有提前标记；视觉底图保持静态不代表在线身份。

## 修后公共输入与生命周期

index先载原包/UI再world-player实例化；原生dialog由play-shell管理，M开合及输入/IME/repeat/modifier隔离保留。打开modal时capture阻其它游戏快捷传播，保留原生Tab/按钮/ESC默认操作。ESC是网页可访问性适配，不冒称原证。

首阶段指出的“pointerdown→M开关→pointerup”残留链已修：showModal成功后同步派发world-map-open；world-player保存pointerId，监听事件先清dragging/hover再释放实际capture，三个pointer入口另保留open立即返回。只清本地未提交手势，不取消已发送业务、不暂停服务器。原纯probe增事件后通过；root说明已添加正常Chrome对应反例，其浏览器结果不计本审亲验。

map UI与既有minimap同hydrate sync(state,live.generation)，pagehide/换图/非online/退出清理均接齐。图片回调自身不持网络或旧快照副本推算位置。

## 本轮验证与失败记录

- root-probe01/02/03：实际play-shell与实际三个pointer handler的有限提取，M/输入过滤/modal传播/cancel及新open清理通过；只DOM mock。
- static-check02：十一项builder固定源/依赖/纯地图表正反例、索引顺序/dialog/适配说明、clear/sync检查通过。
- ui-probe02：读取真实T1444 recovered877完整快照结构和真实212项web包，纯DOM中正常057定位通过；后续明确synthetic的新entry111、旧876/877快照、图片error/load、clear后旧回调、身份对象替换、130x0与999未知拒标、destroy均通过。完整原状态JSON前后相同；没有假称新实服或图像视觉验收。
- static-check01失败是探针误要求builder包括docstring逐字同；已核唯一文案差并保留原失败。ui-probe01失败是CSS浮点串57.62500000000001%与手写57.625%的比较，未改产品；改数值极窄1e-12比较后通过，原脚本/日志保留。其余定位无效文件名的rg错误见首阶段记录，不是产品失败。

未重复T1460完整资源六组、T1461八组或默认全套；本审证据不混算他方验证。未知仍是原箭头像素/Windows相位；原生dialog焦点/背景inert、窄屏、布局图片成功/失败与真实正常页零请求属于root Chrome范围。无新实服功能协议、收益、活动宠生命或保存修复声明。

最终来源SHA见final-sources.json，全部本审产物见sha256.json。首阶段PHASE1-REVIEW与指纹原样保留；结束停止。
