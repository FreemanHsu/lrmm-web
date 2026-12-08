# T738 · 原火球双特效资源与精确像素包

独立worktree基线，必读T735（attach2纠错、两时钟、原像素u16溢出）、T064/T068、tools/selfheal_effect.py/build_selfheal_assets.py与effect.py。目标新增独立固定fireball8-ef021-ef020 RGB565 profile，完整decode11帧/两INA、保留anchors/隐藏flags、sparse像素、keep30/color0400 u16截断；保留旧es017/ef140严格decoder，不全局放宽、不截图近似。root源hash与18窗口已核evidence/t734-t735-root-source-check.json。

只改新tools/fireball_effect.py、tools/build_fireball_assets.py、新tests/unit/test_fireball_effect.py及tests/assets/test_fireball_assets.py和本task。如复用现有模块需只导入不修改，扩范围先消息root。生成仅自有worktree var/t738-assets，必须CLI --output-dir显式隔离；禁止主库web/cache/manifest和原项目写入。输出建议pack {schema_version:1,profile,source_sha256,tick_ms:25,effects:[{resource,attach:2,pass,ticks_per_step,steps:[{frame,visible}],frames:[{x,y,width,height,pixels}]}],sound:{file,sha256,...}}，browser JS window.LRMM_FIREBALL_ASSETS及原0094.wav，manifest输入/输出hash。须向root先报告最终schema。不在本任务实现renderer/动作/接线，不修改.gitignore主白名单，主会按生成缓存机制处理。

严格核所有固定source SHA、INA direction0/action0、完整原frames/flags及PCM94，unknown profile/畸形/截断拒绝且不产生半包；像素单测白底0400/keep30→07df、黑底→0800及各通道边界；必要原资源assets test仅针对独立输出，原cache不改。可读原client资源，不网络/API/SQL/Chrome/进程/原程序/实服，不spawn。交付commit、单元/资源结果、生成独有var目录和hash清单、边界，停止等待root验收归档/清理。Windows视觉与目标动作/额外0010声音明确未验，不假称全部战斗表现。


## 2026-12-08 有限资产交付（待主验收集成）

独立分支 `codex/t738-fireball-assets`，基线 `b6f6e2a`。仅本单与四个指定新增实现/测试文件；未改原 `effect.py`、`selfheal_effect.py`、主库缓存、renderer、共享记录或原客户端。所有写入发生在本任务worktree；未网络/API/SQL/Chrome/实服/服务进程/原程序操作，未派生代理。

最终schema已由root确认：`schema_version=1`、`profile=fireball8-ef021-ef020-rgb565-v1`、`source_sha256`、`tick_ms=25`、`pixel_fields=[x,y,keep,rgb555]`；`effects`按原创建顺序ef021/spl174/pass1、ef020/spl175/pass4保存，每个均attach2、direction0/action0、offset[0,0]，完整steps含frame/flags/visible/events，frames含原x/y/width/height及全部稀疏像素。`ticks_per_step=2`是原timer阈值；`timer_calls_per_tick=1/2`分别保留，禁止把两者均当50ms/步。`completion_step=17/15`，完成归零 `completion_frame=0`；清理为 `cleanup_rule=target_completed_check`，不虚构固定删除ms或统一下一tick。ef020原前8隐藏步未丢弃。metadata保留两原包络、每帧解码hash和统计。

`window.LRMM_FIREBALL_ASSETS` 与CommonJS同值；`sound`含id94、file/sha256、PCM 22050Hz/40435 frames/2ch/16bit及effect_creation触发语义。这里只导出原0094，不导出/伪造目标动作及0010音轨。manifest保存全部11个输入SHA及JS/WAV输出SHA，manifest自身SHA由本交付表记录（避免自引用）。

解码独立profile允许keep0..30与RGB555源贡献，严格使用原移位OR后u16截断，无饱和/逐通道mask/透明近似。白底0400/keep30→07df；黑底→0800。构建逐一认证T735完整11源，严格校验INA唯一启用层0、无rotation/aux、direction0/action0、全部帧/flags/events、AN记录/EOL/offset/像素hash和原PCM94；未知profile/输入篡改/畸形/截断在输出前拒绝。CLI必须显式 `--output-dir`，只允许本checkout的 `var/t738-assets`，拒绝源重叠和输出symlink；先完整stage三文件，JS最后作为可用标志。临时写失败保留已有包、清除临时文件；不宣称多文件发布具备跨进程事务性。

验证：

```sh
python3 -B -m unittest discover -s tests/unit -p test_fireball_effect.py -v
python3 -B -m unittest discover -s tests/assets -p test_fireball_assets.py -v
python3 -B tools/build_fireball_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t738-assets/pack
```

6单元 + 8原资源测试PASS，0 skip（0.415s + 2.842s）。核验11帧89347像素（ef021 73859、ef020 15488），11662个keep30/0400写保留；全帧原锚点/尺寸/独立T735解码SHA匹配，四种背景下逐像素原乘法移位对照。完整65536背景溢出/低绿位向量、逐通道32×32×31组合及跨通道OR边界、全部短样本截断、原AN帧边界截断、非法header/record/EOL/keep/color、未知profile、旧es017/ef140继续严格拒绝，均通过。原INA结构故障注入、11源逐一篡改后无新包且旧包字节不变、三产物各自staging写失败无半包、范围/源重叠/symlink/CLI缺输出拒绝、可复现字节、Node global/CommonJS和manifest哈希通过。

唯一生成文件如下；测试临时目录自动移除，`var/t738-assets/tests`仅空目录。以下均未提交Git，root在清树前须归档必要产物或以相同源复现：

|路径|字节|SHA256|
|---|---:|---|
|`var/t738-assets/pack/0094.wav`|161784|`930f155b6ef021cc50425eabfebc42478397c0c68c3716c63246b17b4b976a93`|
|`var/t738-assets/pack/fireball-assets.js`|1484395|`6b0861831b159a99f34168ca184f8d4e84417902c8fe1aa0ae3eae4d90374d5a`|
|`var/t738-assets/pack/manifest.json`|1362|`b91181185dce2ee3ac272551145288e6e8400fd45195dea11f2f90e7d664f847`|

边界：只交付静态精确双效果资产包，未实现renderer/角色或目标姿态/客户端接线，未再次施法或新增经济实服验证。原Windows视觉、RGB555显示模式、实际tick/清理相位、浏览器像素合成与音频听测、目标mh537 action2的slot10/0010声音未验。不得称完整战斗表现完成。提交后停止，等待主验收/归档/按里程碑安全清树，不自行删除worktree或分支。
