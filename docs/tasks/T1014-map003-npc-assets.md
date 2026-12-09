# T1014 · 003可见NPC38、963原版外观

2026-12-09；基线 `8d46c7fb`，独立树 `/Users/jun/.codex/worktrees/t1014/lrmm-web`，分支 `codex/t1014-map003-npc-assets`。仅离线资源与窄测试，提交后停止，待root顺序集成正常缓存及页面验收。

## 原源映射与边界

root提供003正常页仍为临时标记的历史线索：epoch657 kind5 `5:0 → resource38`、`5:4 → resource963`。本任务未重新读取实服；这些实体槽不可成为新操作目标。固定注册是 `npc:38` 和 `npc:963`，均由本地1707原SCT独立指向 `np005`，与既有39、210、223共用原INA/AN。没有缺失资源、marked像素、新格式或新渲染机制，无需第二实现。

|资源|名称|原SCT头|物理正文布局|
|---|---|---|---|
|38|守城队长|38 / 守城队长 / 5 / 5 / 0 / 8 / 1|两行非空文字，每行7字段；沿原39的type8严格形状|
|963|新手引导|963 / 新手引导 / 5 / 5 / 0 / 1 / 6|六行非空正文，每行7字段，无菜单行|

builder仅新增两项固定映射、type8精确集合39→38/39及ART_TEXT_LAYOUTS中963一项；不改公共接口、解析布局通则、渲染器、网关、NPC服务或业务白名单。类型8和1在这里仅取外观元数据，不授权攻城或对话功能。

显式只读原目录 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`；没有读取账号配置或凭据。源摘要：

|文件|SHA256|
|---|---|
|MixMaster.exe|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|data/script/N0038.sct|66e799a417ca9b792fbfdb24e2c153c36af18039e17f0777b847a7798e4c1758|
|data/script/N0963.sct|777ccc3db10073f0573da89ff0b38518bf30fa01cefe5f1c5b7d3915b85612ac|
|data/sprite/np005.ina|bab55a3ff60f72ef93523be10ea1c8b15bec5fa932430729d9bd4f234cbb8695|
|data/sprite/np005.an|4c4aec91fa64b0372fe4c72f15d12eafcc3b62bf47206d672e1b48ebb584cc37|

原INA仅action0、direction1、layer0；六帧每帧重复3步，共18步，flags32、rotation0、aux全零、events全-1。直接复用既有每步50ms、末尾回step0等3000ms，总周期3900ms、源锚点及y-7位移。两新PNG均SHA `bd459de3f6e35a8eced2620b85369c89c13dafada50d006560dc73b3c49f841d`，与基线NPC39 PNG逐字相同，身份/名称/原SCT指纹各自保留。

## 有限检查

单次runner通过21项：9个unit（原8+新增精确布局拒绝门）、3个新源资源专项、9个历史catalog检查。新专项完整核两SCT头/行形状与源SHA、全部18步引用和周期、六原帧在两份输出的独立scanline逐像素/透明/锚点比对、坏源拒绝且不发布部分目录。无测试跳过、失败或错误。

修改前独占baseline36与新默认38对照：旧36完整actor序列化字节、36PNG字节完全相同；剔除两新项并恢复原来源插入顺序后，`npc-assets.json`、`npc-assets.js`、`npc-assets-validation.json`三文件也逐字相同。T721历史31资源还原继续核旧摘要；该历史归一不代替上述独立36全量比较。新actor的textures/clips/source_references/timing/placement_offset亦与原39逐字段相同。

九个旧asset测试仅显式catalog集合追加38/963；T721文件数39→41、历史later-additions追加两项。runner以一次独占构建直接调用九项测试方法，使用FunctionTestCase避免旧setUpClass写其它var或依赖缺失共享缓存；未重跑全部旧像素、浏览器或默认全套。`git diff --check`通过。

首次未提权准备因沙箱不允许写授权独立树而失败，mkdir及builder均未生成文件；自动审批允许仅任务树写入后正常完成baseline和后续检查。该准备失败记录为`preparation-notes.json`，不冒充源构建失败或通过。没有游戏网络/API、SQL、登录/移动、网关启停、进程接管、Chrome、共享web缓存或根assets-manifest修改。

## 复现与独有产物

所有生成物仅在本树 `var/t1014-assets/`。共85文件：`baseline/`39、`output/`41、`run_validation.py`、`test-results.json`、`source-evidence.json`、`preparation-notes.json`、`delivery-manifest.json`。manifest逐项列其余84文件路径/字节数/SHA，并明确排除自身；两份构建目录均有完整catalog/validation及全部PNG。source-evidence含五源SHA、原SCT全文/元数据、原INA、六帧边界、基线/新builder SHA；test-results含21项日志、旧36摘要与两新完整actor。

基线是在改代码前运行以下builder产生；重跑runner须保留该baseline：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_npc_assets.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output-dir var/t1014-assets/baseline
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -B var/t1014-assets/run_validation.py
```

第一条在基线8d46c7fb执行，新代码上禁止覆盖已有baseline。当前仅重建新包可把output-dir改为独占新目录；定向两项可追加 `--resource 38 --resource 963`。runner固定LRMM_CLIENT_ROOT/CLIENT_ROOT及不存在的LRMM_CONFIG哨兵，临时测试目录亦限制于自身var。

没有新实服、正常页面或Windows显示验收；Windows显示模式、初相与实际时钟沿旧欠项。root后续集成正常缓存、核当次kind5资源对应原图；本任务不扩服务能力或声称完整地图/NPC验收。原源和生成媒体不入Git、不公开上传。提交后保留树及全部独有产物等待root核补丁等价、manifest及归档；不自行清理。

## Root集成验收

5d1898ae顺序集成，root逐核delivery其余84文件和41份独立重建输出全部相同，基线36全部PNG/actor及catalog与原共享缓存一致。9映射+3新原资源专项通过；首轮测试父临时目录未创建导致0项error，原日志保留，建独占父目录后3项通过，不称产品失败。旧262个非本批缓存文件不变，仅三catalog和两新PNG改动，根清单267项；自有4338网关只读HTTP五文件逐hash核同，196backend源未变，无重启、无游戏登录，仍offline663。

正常Chrome 5项显示检查：历史657实际38/963实体经过正常sync/hydrate和原Gameplay.sprite，两个原atlas实际加载、渲染返回true、原名称显示、没有临时标记回退；root目视003地图两NPC原图。离线静态服务阻断游戏/API，页面素材验收不冒充实服/服务行为/Windows。证据evidence/t1014-root；var/t1014-loaded-runtime.json保留原startup7f57b142并单列新静态包，不将新builder提交冒称后端重载。
