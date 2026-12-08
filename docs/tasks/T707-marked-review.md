# T707 · marked NPC 有限独立复核

2026-12-08；root 指定基线 `390f633`，T706 源提交 `683d22d` 已集成。本文仅为待 root 验收的独立静态复核，不替代正常网页接线或浏览器验收。复核期间 root 正在修改正常构建与接线；下列 builder 行号和路径条件指本次读取的 T706 版本，不声称覆盖其随后修改。

## 结论

在两套固定资源、不可变资源对象、不透明场景和直接画布像素坐标这一既有契约内，未发现可据现有代码确认的像素混合、逐帧裁剪或 NPC 命名空间阻断缺陷。无需因本报告重做 T706 的全量原件扫描或经济验证。正常接线、网页实际输出和构建新增路径仍由 root 验收。

确认两个构建失败边界：写入阶段不是双文件事务；现有符号链接拒绝不覆盖硬链接。这是代码可直接推出的限制，未执行故障注入，未发现当前工作目录已存在对应危险输出。

## 复核范围与依据

只读检查 `docs/tasks/T706-marked-npc-art.md`、`docs/evidence/t706-npc-marked-art.json` 的调用链与结论、`web/npc-marked-renderer.js`、`tools/build_npc_marked_assets.py`、`tests/assets/test_npc_marked_assets.py`、`tests/js/test_npc_marked_renderer.js`，并有限查看 `tools/effect.py`、`tools/build_npc_assets.py` 和 `tools/research_npc_marked_art.py` 中对应实现。

- **混合**：renderer 第 7–11、51–53 行与 `effect.blend_rgb565` 一致：源 RGB555 通道直接贡献，目标绿色最低位丢弃，`floor(D5 * keep / 30)`，输出绿色放到 bit 6。没有再次乘源 alpha；有记录的黑色参与混合，缺失记录不改值。actor 校验第 30–31 行先排除 keep 范围外及任意目标溢出。原寄存器 oracle 及真实帧输出检查复用 T706 已留存结果；本次没有重新声称完成原屏幕逐像素等价验证。
- **裁剪与锚点**：renderer 第 43–56 行按当前纹理 `dx/dy/w/h` 求边界，限制到整张画布，并再次过滤稀疏记录；不会误用固定小人框裁掉高光柱，也没有追加前通道的 `y-7`。全部离屏返回 true 与接口约定一致。JS 用例已有左侧裁剪、完全离屏、空隙不变与黑色记录检查；所有四边及真实浏览器状态未在本次重新执行。
- **命名空间**：`MARKED_VERIFIED` 与普通 `VERIFIED` 分开；builder 使用 `npc_key(resource)` 得到 `npc:1348` / `npc:1420`，输出到独立 `NPC_MARKED_ASSETS`；renderer 第 14–20 行同时限制 profile、schema、resource/source、key、无 atlas 和固定时间线。没有仅按 sprite 数字误认普通怪物的证据。当前 profile 名中的 `1707` 是 builder/renderer/证据一致的标识，不据任务编号另推版本错误。
- **源与构建入口**：builder 第 20–46 行先验证固定 EXE、全部六源 SHA、单方向/单层/非镜像的 INA 引用，再复用严格 marked decoder；两套完整解析及序列化都发生在创建输出目录与写文件之前。原实现第 82–86 行解析真实路径、限定本 checkout 的 `var/t706-marked-npc`、拒绝与 client root 重叠及目标文件符号链接。源缺失/变化零发布的已有测试覆盖可信，但其含义不延伸至下述写入故障。

## 具体风险与可复现边界

### 1. 写入失败可留下部分输出（低风险构建完整性缺口）

位置：`tools/build_npc_marked_assets.py:89–92`。两份 payload 生成后，依次直接 `write_text` 到 JSON、JS；现有文件也会先截断。若第二次写入抛出 `OSError`，第一份已更新，第二份可能保持旧内容或被截断；调用虽失败，目录不是旧版本或新版本二选一的完整状态。

可复现依据：在测试专用临时输出中，令 `Path.write_text` 仅对 `npc-marked-assets.js` 抛错，JSON 写入走原方法，调用 builder 后检查两输出；或用模拟写入中断检查单文件截断。这是建议的受控复现方式，本次未运行。当前 `test_source_changes_and_missing_sources_publish_nothing` 在更早的读取/校验阶段失败，不能证明写盘原子性。

影响限于构建产物一致性，不能据此认定原件受损或已发布页面有问题。root 正常构建接线应保证构建失败不进入发布/manifest 成功路径；若增加写入事务保障，应在完整 staging 成功后切换发布单位，而非仅把两个单文件替换称为双文件事务。

### 2. 硬链接不受符号链接检查保护（条件性原件保护边界）

位置：同文件第 82–86、92 行。`Path.resolve()` 和 `is_symlink()` 检查路径及符号链接，不检查 inode 链接数。若允许输出目录中某个同名输出预先是另一文件的硬链接，`write_text` 会修改同一 inode，原始目标目录即使不在 output 路径下也会改变。

可复现依据：仅使用两个临时目录，在一个放哨兵文件，再把它硬链接为另一个目录里的 `npc-marked-assets.json`；它不是 symlink，路径互不包含，但写输出会改变哨兵。不得以真实客户端文件作此复现。本次未创建硬链接、未检查或修改原目录；没有证据表明实际缓存采用了此布局。

这不否定已测的 symlink 拒绝，也不阻断干净输出目录的当前接线；但不能把现有检查描述成对所有既有文件别名都安全。若需要这种保护，向同目录新临时文件写入后替换目标，可避免直接改写目标 inode；与上一项的双文件事务是不同问题。

### 3. renderer 的调用前提仍须由接线满足（已声明边界）

位置：`web/npc-marked-renderer.js:35–56`。

- `getImageData` / `putImageData` 直接处理画布像素，不能继承 `drawImage` 的 transform、缩放或 clip 语义。当前实现只裁整张 canvas；若接线使用 DPR 缩放、世界坐标 transform 或局部 clip，需要相应适配。按声明的世界减相机直接像素坐标调用时，这不是已发现的裁剪错误。
- 不检查背景 alpha 并保留读出的 alpha；透明背景中混入的 RGB 可能仍不可见，随后合成也不代表不透明原 framebuffer。必须在场景不透明背景已绘制后、正确 Y 顺序位置调用。读取受污染 Canvas 的异常会继续抛出，不能被上层误记为已成功。
- `WeakSet` 只按 actor 对象身份记录校验；随后原地改像素、纹理或资源身份不会再次校验。T706 明确把 pack 视作只读，因此按现有契约不是产品缺陷；热替换资源应换对象，不能把预校验当运行期防篡改或 SHA 认证。

## 未验证与交接

本次没有运行测试或 builder，没有浏览器、网络、账号、实服、SQL、缓存、Git 或服务进程操作；唯一写入为本报告。未复核 root 正在进行的 gameplay/index/build_preview 接线与新输出白名单；未量测 18 MB JS 包的浏览器解析、首次全 actor 校验和每帧背景读回性能。Windows 当前显示模式、初始动画相位、选择变色、普通 NPC 双通道外观仍沿用既有欠项，不能据此次有限复核标完成。

root 可将本报告作为 T707 的独立复核证据，结合正常构建及实际网页结果验收；报告不要求新增全量研究、经济操作或审批节点。完成提交后由 root 统一归档及里程碑清理，本子任务不自行操作分支或工作树。
