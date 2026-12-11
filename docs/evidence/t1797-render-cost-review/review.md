# T1797 绘制成本有限离线审查

结论：找到了可测的首屏资源基线与每帧重复工作，但**没有证明5470ms frame gap / CDP dispatch timeout由这些代码造成，也没有证明所报4.6GB Codex Renderer属于游戏tab**。本轮仅源文件、PNG头部尺寸和纯CPU子集探针；没有浏览器/HTTP/进程检查/实服操作，没有产品改动。

## 优先可测线索

1. **固定的大型首屏资源，不是已证切图泄漏。** `web/index.html` 页尾130个普通同步script合计123,392,993 bytes（117.68MiB）；12个world-data合计7,834,890 bytes（7.47MiB）。最大脚本18,037,576 bytes。资源对象会保留在window，JS嵌套数组实际heap开销不能按源码字节直接等同。本轮只统计已引用文件尺寸，不扩查技能机制/重建资源。全部路径、大小和SHA见inventory.json。
2. **全部角色/NPC atlas在构造时请求。** `web/gameplay-ui.js:10–13` 合并GAMEPLAY_ASSETS/NPC_ASSETS并无条件给92项创建Image，保存在this.images；未按当前可见资源懒加载。独立PNG像素按width×height×4折算224,060,580 bytes（213.68MiB），最大单图2048×4533=35.41MiB。此数字只是RGBA8容量，不是已测解码/显存/RSS；浏览器是否解码、丢弃、共享仍未知。重复切图复用该GameplayUI实例，不是每次重新创建92项。
3. **重复帧工作存在，尚未证明明显长阻塞。** `world-player.js:643–692` 每帧16,384地砖可见性检查、当前全静态对象扫描、layers/queue/闭包/drawOrder新建和排序、实体Object.values、多个HUD textContent/disabled赋值。当前023为2220对象，006为2114、003为498、057为1116。`loop:1118`每RAF都render，paused只停止tick；sim追赶增量上限200ms，避免无限补帧。按代码子集的本地1000次微基准，四图可见297地砖，扫描/队列准备p95约0.057–0.067ms，max<0.4ms；**这不含实际drawImage、GPU、DOM、实体、技能presentation或GC，不能当完整frame性能**，也没有复现秒级停顿。先测完整frame再决定是否优化扫描。
4. **画布回读是条件热点，不能一概归当前地图。** `effects.js:39`、`map-object-renderer.js:121`一类marked RGB565 draw会getImageData→逐像素运算→putImageData，分配区域缓冲并可能带来同步回读。日常023/006/003/057生成地图的marked_textures均为0，普通地图对象走drawImage，故此地图物件分支不是这四图的直接解释。角色效果/marked NPC是否实际绘制及每帧字节数须当前页面采样后才能下结论。

## 没发现的增长证据

- `switchMap`（world-player.js:67–76）每次加载两张图、代次匹配才替换ground/objects/nav/meta；没有追加旧地图Image数组，也不创建新RAF。旧图像可等待浏览器回收，不能从源码证明立即释放。
- `hydrateLive:102` 清remoteActors再重建；移除实体删除条目，transitioning清表。avatar.js缓存上限4；core-icons.js缓存上限64；navigation.js catchupEvents上限200。
- minimap-ui.js只持一份terrain画布，切图clear并在显示时重建；重建会一次画16,384地砖，是可测切图开销，但不是每帧重建。它隐藏时仍更新少量文字，绘制会早退。
- 12份worlds常驻由首屏脚本建立，规模固定。未发现本轮所查正常切图路径无界积累地图数据/独立动画循环；这不是全项目无泄漏证明。

## 最小后续实验建议（本轮未执行）

由root在安全离线、确认属于游戏页后，在同一个已打开tab做短时Performance采样即可，不需重登/重复战斗：分别静止10秒、正常离线拖图10秒、一个已支持地图切换后静止。记录RAF间隔、主线程long task与调用栈、render/tick时间、DOM layout/paint、getImageData次数/区域字节数、JS heap及图片解码；保持对象数量与输入条件可比较。只有frame gap与具体栈/GC/GPU回读重合才建立原因线索。CDP自身超时只能作为外部时间标记，不能替代页内计时。

若先做一项最小产品优化实验，优先考虑**保留既有展示语义的actor atlas按资源首次需要加载+有界缓存**，与原全量Image创建作离线A/B，量化加载量和稳态内存；需要另行授权/资源缺失与切图测试，不在本轮实施。若采样显示DOM重复写入明显，再做HUD值未变化不写入；若显示RGB565回读才是热点，则围绕实际活跃绘制分支测，不直接用近似透明混合替换原像素合同。暂不建议为未经复现的5470ms做全图/动画架构重构。

## 可复核产物

- `python3 -B docs/evidence/t1797-render-cost-review/inventory.py`：只读index引用脚本、地图JSON包装与PNG头，输出inventory.json。
- `node docs/evidence/t1797-render-cost-review/scan-probe.js`：四张现有日常地图、合成固定镜头，CPU可见性/队列子集；输出scan-probe.json。坐标仅微基准输入，非新操作前像。
- 基线任务4307c9b7；实际读取文件指纹见pins.json。未改产品、共享文档或缓存，未提交。
