# T555 · 当前地图仓库与普通商店的原版外观

2026-12-08；分派基线 d2b6d71，独立树 `/Users/jun/.codex/worktrees/t555/lrmm-web`，分支 `codex/t555-service-npc-appearance`。仅离线资源实现，未操作游戏、API、SQL、Chrome、进程、账号配置或主库缓存。正常浏览器与实服视觉由 root 集成验收；本报告不宣称 Windows 动态视觉等价。

## 可交付结果

| NPC resource | 原 SCT 名称 | 原 sprite/INA/AN | SCT menu_type | 原帧/INA步 | 循环总时长 |
|---|---|---|---|---|---|
|84|仓库管理员|4 → np004.ina → np004.an|3|4 / 16|3800ms|
|90|普通道具商人|44 → np044.ina → np044.an|2|8 / 23|4150ms|

`tools/build_npc_assets.py` 默认注册表现含16/17/28/84/90/267/383。新增独立 `npc:84` / `npc:90`，不占怪物数字键。正常 `tools/build_preview.py` 已调用默认 builder，`web/index.html` 已加载 npc-assets.js，`gameplay-ui.js` 已将 NPC_ASSETS 合并并按 kind5 选择命名空间；无需修改公共 UI。root 重建正常缓存后即可走同一图集通路。T552-02 的实体 key5:15、key5:16 与位置是主任务既有实服证据，本轮未重新观察。

只增加资源映射与 SCT 形状支持；不改 service 授权、协议、range、经济操作。旧测试两处集合断言新增84/90已获root扩大文件归属；原像素、时序和行为断言均保留，没有通过放宽断言掩盖失败。

## SCT 布局依据

N0084首行字段为 `84 / 仓库管理员 / 4 / 5 / 1 / 3 / 4`。后续6个物理行均7列；第三个物理行全空，4条非空正文后1条菜单。N0090为 `90 / 普通道具商人 / 44 / 5 / 0 / 2 / 2`，后续3行列数分别1、6、7，内容仅第一列非空。

复用T203/T204/T265已验NPC独立表、第三字段→np%03d.ina加载链；EXE仍由现有verify_exe固定为 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。本轮仅补查阻碍接入的文本布局：4215b3写 `09 0d 0a 00` 分隔符；4f9024..4f9040跳过连续分隔符；4216f7记录正文数量；4217a4..4217ad对1<type<51继续读取菜单。因此空TAB行不计正文，未补齐TAB列也不改变有效token。

解析器没有泛化为任意type2/3：只允许resource84/type3/body4及resource90/type2/body2的精确已见物理行数、列数、空行位置和空尾列；额外内容、少行、非空尾列、错正文数、同type未知resource均拒绝。构建仍在解析前检查每个源SHA，全部资源验证完成后才发布输出。

## 原图像与时钟

两份INA均action0、direction1、只启用layer0、flags32、辅助偏移0、事件-1、无旋转/镜像。np004 stride4，帧序列0/1/2/3各重复4步；np044 stride8，帧0重复2步，其余1..7各3步。全部引用均在对应AN范围，无缺失或空帧。

np004四帧边界均(x,y,w,h)=(-22,-89,43,98)，导出dx=-22/dy=-96/anchor=[22,96]。np044保留8帧各自边界，宽37..41、高95..97，x=-24..-20、y=-86..-84；逐帧原边界、anchor、像素摘要见证据。原屏幕y-7只应用一次，不裁切、不缩放、不归中、不合成方向。

复用已验25ms tick、2tick/INA步，两个SCT的loop flag均5；先播放16×50ms或23×50ms，再追加3000ms原step0 hold。NPC90首原帧100ms，其余150ms；不把23步补成24步。独立counter/deadline模型对两周期每25ms核验通过；初始墙钟相位、停顿补步和Windows运行表现仍未验证。

## 验证与复建

29项通过（8 mapping unit、10既有NPC asset、5石碑asset、6新增service asset），1.522s。新增验证覆盖实际SCT/源SHA/精确代码窗口、所有INA引用与镜像、12帧所有RGBA像素及透明、原锚点、两周期时钟、缺失/损坏文件及越界引用不发布、默认manifest、原5NPC完整导出JSON和PNG一致。像素期望用既有独立scanline参考解码器pixels生成RGB555，未与构建器共用decode_words。已查看两张导出图集，84为蓝发仓库管理员，90为黄发粉裙商人；这只验证离线图集可见内容。

```sh
cd /Users/jun/.codex/worktrees/t555/lrmm-web
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_npc_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t555-assets/catalog
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_npc_asset_mapping.py -v
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_npc_assets.py -v
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_skill_npc_assets.py -v
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_service_npc_assets.py -v
```

固定源与输出SHA、原引用、逐帧像素摘要、旧5NPC完整actor/PNG摘要已提交 `docs/evidence/t555-service-npc-source.json`（SHA256 `5fa3da6053e7f0d4a17b497c9288d1305c2834cf38451a8a5ff6679918e7be6b`），无原游戏文件或生成图集入Git。原资源目录只读且可显式重建；未读取账号配置。

## 里程碑归档交接

独有输出都在 `var/t555-assets/`：baseline/ 是修改前旧5NPC导出，catalog/ 是7NPC导出，tests.log 为29项实际运行日志，archive-manifest.json记录除自身外全部文件字节数与SHA。临时测试目录已自动清理。root 清理此树前需先归档该目录和本任务提交、核实成果集成等价及无独有未存成果。此agent完成提交后停工，不删除工作树/分支，不进行实服或缓存验收。下一交付边界是root重建正常缓存并在实际地图确认两者图集显示、正常移动反馈与恢复流程；不为此重复已通过的离线历史研究。

## root 集成与缓存（1148754 后）

0c11fdd已cherry-pick为1148754；root独立跑8 mapping unit、10 NPC asset、5 skill NPC asset、6 service NPC asset，29通过无skip（分别0.027/0.755/0.675/0.267s）。以显式原client-root、--output-dir web定向构建成功；assets-manifest只更新三NPC目录文件并加入84/90 atlas，旧5PNG及完整actor JSON逐字/结构核对不变。根证evidence/t555-root-cache-build.json记录来源、前后产物及manifest指纹。无网关或实服操作；T556/T557分别准备离线像素及真实地图显示验收，未因资源检查通过宣称视觉完成。
