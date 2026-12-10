# T1463 首轮：root接线与builder

本轮基于dbf443d5及当前未提交M增量，仅审root公共接线和T1460已冻结生成器。尚未审最终T1461 UI；未知/旧代状态、图片失败、布局行为待收到冻结通知后补核。未网络、HTTP、Chrome、游戏、SQL、VM、进程操作，未写公共源/缓存。

当前有限范围未发现确定阻断。builder与T1460最终候选差异仅顶端docstring，余下完整AST相同；固定五原输入（EXE/et009.ina/an/map/h007）及五纯解码依赖保留，SHA先核再解码/输出；只frame0、缺原frame1明确导出；212地图、36非零x、全八列/唯一/数值/界限，x=0保留无假中心。既有path/symlink/源重叠/临时发布门不变。build_preview调用固定缓存输出；.gitignore仅放行新UI/CSS，地图缓存继续受原web忽略规则管理。

index使用原生dialog、明确适配标记文字；资源与UI脚本早于world-player实例化。play-shell M受输入框/contenteditable/IME/repeat/ctrl/alt/meta门，二次M关闭，cancel关闭并同步hidden/aria/focus。modal打开时capture阻断其它快捷监听传播，保留原生Tab/按钮/ESC默认动作；不触已发送业务、不暂停服务器。现document级游戏快捷与该捕获门顺序相容。实际原生modal焦点/inert仍需root正常浏览器验证，纯mock不冒称证明。

world-player新sync与现minimap同hydrate入口、同真实generation；pagehide/换图/非online/退出等clear数量与原minimap保持一致。三个canvas pointer入口在dialog.open时先清dragging并return，纯probe证实不调用pointer/选目标/command。没有新增网络API、传送或地图点击移动。

一个应在正常Chrome覆盖的边界：canvas pointerdown已置dragging并捕获指针，随后M开再M关（期间无pointer事件），再pointerup。show本身未清拖动；现三pointer门只在open时触发，因此静态不能保证原生modal取消旧pointer序列。此处尚无浏览器复现，不标已证实服/产品失败；root已获通知可做一个有限交互反例。

## 有限检查

- root-probe.js/root-probe01.log通过：原play-shell在纯DOM mock中M开合、输入过滤、modal传播门、cancel；抽取三个实际pointer handler验证open前置返回。
- static-check.py/static-check02.log十一项通过：builder除docstring完整AST等价、原源集合/解码SHA、纯map_table正/反例、index顺序/原生dialog/适配文字、clear/sync生命周期。
- static-check01.log保留初次探针误假定整个builder逐字同；实际唯一docstring已读并确认，改为排除该首字符串后的完整AST比较，无产品改动。首次定位还列了不存在旧transport/quickbar猜测文件名，未据路径缺失判断产品错误，实际文件已按rg定位。

不重跑T1460已有六组资源全测或共享build，不将其测试计为本审亲验。来源SHA见phase1-sources.json。本阶段结束，等待root通知最终UI再有限续审。
