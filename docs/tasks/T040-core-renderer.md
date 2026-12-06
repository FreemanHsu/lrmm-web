# T040 · Core 图标浏览器渲染器

状态：有限独立实现及离线验证完成，待主 agent UI 接入/浏览器验收。2026-12-06，工作树基线 `76104b78582f564af75cf1686827da1961d463b7`。本任务仅写 `web/core-icons.js`、`tests/js/test_core_icons.js` 和本文，不提交；T038 产物只读，未重新构建，未联网游戏、登录、修改共享 UI/网关或调用 imagegen。

## 接口

普通 script 注册 `window.CoreIconRenderer`；Node 同时支持 `require`。manifest 必须为 T038 的 `1707-core-icons-v1` 且 `supported:true`。无依赖、不解释 HTML；测试可注入 canvas、图片加载器与随机数。

```js
const icons = new CoreIconRenderer(manifest, '/core-icons/', {
  colorMode: 'RGB565', // 显式 tint 输出；也可 RGB555
  cacheLimit: 64,
});
const loaded = await icons.load({isCurrent: () => generation === currentGeneration});
if (!loaded.ok) showExplicitPlaceholder(loaded.reason);
const ground = icons.select(419, 0, 'ground', 0);
const result = icons.draw(ctx, ground, worldX, worldY);
// 每个 UI 槽保留自己的 canvas，更新时复用。
const pocket = icons.select(419, 0, 'pocket', record91);
const rendered = icons.render(pocket, slotCanvas);
```

- `load({isCurrent}) -> {ok,reason?}`：异步加载两个原色 atlas 和两个 B5 atlas；检查尺寸、所有 B5 通道0..31、RGB一致、alpha0/255及其与原图一致。缺图、坏元数据/尺寸/像素、canvas不可用明确失败。只有四图完整有效且仍属当前 generation 才设置 `ready=true`。`invalidate()` 清理缓存并废弃正在进行的旧加载；较旧 load 不能覆盖新 load。未加载/加载失败的 draw/render 返回失败，不画假成功图。
- `select(resource, variant, usage, record91=0)`：usage 为 `ground/pocket/portrait`，返回 `{ok:true,resource,variant,usage,record91,source,action,step,frame,layer,direction,tint,texture}`；未知资源、variant非0/1、非法record91、用途或缺帧返回 `{ok:false,reason}`。sex不参与选择。
- `draw(ctx, selection, x, y, {placement,scale=1})`：同步，返回 `{ok,tint,rect,selection}` 或失败。地面默认 placement=`ground`，x/y为未减20的逻辑世界点；矩形左上=`[x,y]+([-20,-20]+source_xy)*scale`，等价于偏移后减原anchor。口袋/头像默认 placement=`ui`，x/y为直接blit左上，不应用地面偏移或anchor。可显式指定 `ui` 绘制原地面矩形做预览。缩放关闭平滑并恢复ctx状态。
- `render(selection, targetCanvas?)`：原尺寸UI像素矩形，返回 `{ok,canvas,selection,tint}`；不裁成40×40。提供target时复用调用者canvas。**不提供target则返回借用的缓存canvas**，后续相同帧绘制可改变其颜色，不应把同一缓存canvas挂在多个DOM槽或当永久快照。
- 原尺寸、`source_xy`、anchor保留于texture；三用途不能套同一中心定位公式。地面最终Canvas投影/遮挡、UI布局原点由集成方决定。

每次随机分支的 `draw`/`render` 都采样一次，`select` 不消费随机数。实现为 `floor(Math.random()*65535)`，值域0..65534，非原客户端全局rand序列。即使采到相同色值，采样仍发生；若色值未变可复用像素结果。record91口袋优先级高于effect随机色，portrait不读该着色分支。

## 像素与缓存

显式tint只读取B5原始整数强度，不使用CSS叠色、不用源RGB逐通道相乘。红分量先 `tint>>>10`，不mask31；分量乘强度后floor，再按RGB555或RGB565位移拼接，最后 `&65535`。RGB565绿采用位移6、解包6bit，保持原整数规则；源透明度完整保留。B5=0、原word=0均仍可不透明。

未tint分支直接使用T038原色PNG，**它是RGB555展开预览，并非所有正常blit的RGB565原版屏幕复现**。未载入巨大raw-words JSON；B5已满足显式着色所需强度与alpha。若后续要求普通原色路径严格RGB565屏幕输出，须另验证普通blit转换并接入raw words，不猜公式。

LRU缓存键仅source/frame，默认最多64、允许1..256；每帧只有一张复用canvas与ImageData，不按随机颜色创建新key。两个source保存固定原图+B5强度；动态颜色不修改源图。UI调用方也应复用每槽targetCanvas。缓存上限不包含调用方自行拥有的目标canvas。

## 离线检查

```sh
node tests/js/test_core_icons.js
```

最终 exit0。测试使用Node内置zlib独立解码T038真实RGBA PNG（五种PNG行过滤），软件Canvas执行实际draw/get/put像素操作；不依赖联网、浏览器、游戏状态或凭据。

验证覆盖：

- 543、419、420、1318、2034、2035，三用途、variant0/1、record91=0/1/255，帧/action/source/step与独立固定映射一致；未知resource/variant/usage/record91失败。
- 实际原色/固定红蓝黄绿色绘制结果逐像素对raw words独立整数参考比较，RGB555/565两模式均覆盖；实际随机0x8000/0xfffe含bit15逐像素检查，另验证0xffff不是保留原色哨兵。
- 原alpha、口袋不透明word0与地面透明空像素分开验证；419地面原31×31、source_xy=[4,4]及偏移后位置，头像40×40/anchor=[20,20]和UI直接原点；274原头像宽度>40，未裁切。
- 随机draw/render每次采样、select不采样、复用同一帧canvas、颜色确实改变、100轮多帧缓存不超限、原atlas/B5哈希不变。
- 缺图、非法尺寸/anchor、过期isCurrent、加载中invalidate、无效随机样本返回失败，且不会将失败加载标记ready。

输入manifest SHA256：`f1bffd70abb26ad45f881639613e34b16753a0b7e80ddd316675b7c1a9abe2d7`。测试要求T038真实产物存在，缺失会直接失败，不以skip冒充像素验证。

## 未验证

浏览器实际Canvas、主UI接入与动态刷新频率尚待主agent验收；Windows运行画面、真实地面最终投影位置、全局随机序列/节奏、正常原色RGB565屏幕输出均未对照。未赋予variant、record91或sex任何未经证实的业务名称。该实现不更改拾取、宠物管理、服务器资产或经济行为。

## 主agent接入与验收追加
已接入地面drawDrops、20槽原核心图标、点击只读fi肖像；独立节点canvas，无多DOM借用缓存；random每次draw更新，缓存有界。Chrome曾发现世界canvas通用width100%使图标被放大，改为原尺寸auto并新增DOM实际尺寸断言；t040-core-icons-browser和两张截图为修后记录。T044进一步原文件证明普通RGB565加载转换G5→2*G5，已在load将RGB555 PNG的可逆5位绿色转换为565展开；不影响B5显式tint。源像素双模式全量参考、黑色/alpha仍通过。Windows运行对照及全局随机序列/调用节奏仍待。
