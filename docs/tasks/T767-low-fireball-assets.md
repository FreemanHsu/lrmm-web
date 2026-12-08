# T767 · low-fireball-assets

目标：以T766已确认的两个原表现族扩展技能8的1–4级；不只去掉5级门禁、不改变权威技能规则。共同root分派冻结提交。必读CURRENT/CONTRACTS末节、research/t766-fireball-level-presentation.md、evidence/t766-fireball-level-source.json（按需查对应字段，勿全量刷进上下文）、T735与现fireball/stun对应实现。

独立worktree，仅允许tools/build_low_fireball_assets.py、tests/unit/test_low_fireball_assets.py、tests/assets/test_low_fireball_assets.py及自己任务。root拥有公共入口/index/world-player/build_preview/.gitignore/共享缓存；不可改其它生产或代理文件。输入输出严格CONTRACTS末尾pack/生命周期API；发生必要契约变更先向root反馈，不私自扩API。禁止游戏/网关/SQL/Chrome/进程/配置/原目录写入/共享缓存构建；无配置/cache不算代码失败。仅自己var/t767-build存输出，必要资源可只读现配置资源路径且不打印秘密；无递归代理。

资源层：原15源pin/SCT两对相等/原33帧160270像素/5actions/3WAV全量核；复用marked parser而不更改高等级限界，防输出路径/损坏资源/未完成包，确定性构建。播放层：两族trigger串联、450ms蓄势、原飞行轴与投影同格、ping-pong/末步归零、移动目标/死亡/离开/同ID换代/暂停/旧epoch和重复receipt，绘制不推进/不触发声音，RGB565溢出/keep30，用户音量与释放；仅必要有意义离线测试。两层并行，纯Node测试可用明确synthetic小pack，完整原包由root集成后实际验证，不能把合成当原素材。

交付本地提交、变更说明、相关测试、必要产物清单/hash和未验证范围。仅进入待验收，root独立审后正常Chrome。低级实际施放/目标action4完整clip/Windows保留欠项，不GM/重置成长或假伤害。任务有限，完成后停止，root里程碑清理。

## 资源层交付 · 2026-12-09（待 root 验收）

共同基线 `aec4a8f`，独立 `codex/t767-low-fireball-assets` / `/Users/jun/.codex/worktrees/t767/lrmm-web`。只新增 `tools/build_low_fireball_assets.py`、同名 unit/assets 测试并更新本任务；原高等级 parser/profile/门禁未修改。冻结 pack 无接口变更：`families.scripts` 为原脚本数字数组 `[170,171]` / `[172,173]`，slots 严格冻结字段；原未对外暴露的 raw44 已在读 SCT 时核对，未擅自添加播放 API。

构建器 `build_low_fireball_assets(client_root, output_dir)` 与 CLI `--client-root/--client-dir`、`--output-dir/--output` 可用。15 源 SHA 与 T766 证据 SHA 全核；四 SCT 的 plaintext/全部六槽/速度及两对相等，三个原资源的 33 帧/160270 像素/5 actions/全部层顺序与事件、frame/像素摘要、keep 分布和 10453 白底溢出像素均核；三 WAV 包含 mono86。全部帧保留，复用 `decode_marked_an(max_frames=19,max_pixels=100000)`，不放宽旧 8 帧高等级上限。

输出仅新建本 checkout `var/t767-build` 子目录，或未来由 root 指定 exact `web/fireball-low`。检查输出/源重叠、symlink、已有隔离目录及固定目标文件类型；全部源校验和 stage 写完后发布，5 个固定文件以 JS 最后作为可用标记，非目标文件保留。与现 stun 相同，既有 exact 发布目录的逐文件 rename 不是跨文件事务，rename 自身失败不声称自动回滚；源码校验或 staged-write 失败不会改既有 pack，不留新半包。

验证：

- `/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_low_fireball_assets.py -v`：6/6，通过，0.025s；仅 synthetic 内容验证路径、发布、逐个 staged-write 故障和竞争目录，不冒充原素材。
- 同命令改 `-s tests/assets`：7/7，通过，3.452s，无 skip；包括 15 源逐个污染拒绝、坏证据拒绝、全帧截断、INA 事件/禁用层/flags 损坏、完整原像素独立乘移位 RGB565 运算、旧 profile 边界、API 两次与 CLI 输出逐字节一致、CommonJS/browser 全局等价。
- `python -B tools/build_low_fireball_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t767-build/verified` 成功，原客户端绝对只读。初次普通 sandbox 测试仅因 worktree 不在写白名单而报 PermissionError；按已授权任务路径提升执行后通过，未为此改产品或写共享缓存。

唯一保留 var 文件如下，全部由上述命令确定性重建；测试 TemporaryDirectory 已清除，无未归档唯一成果。root 验收/归档本任务与代码后可按里程碑规则清理任务树。

|相对 `var/t767-build/verified` 文件|bytes|SHA256|
|---|---:|---|
|0085.wav|17628|772a74c087ba4f41ba327b8f06974f3a110b63713ac90f678ab8e6747380e492|
|0086.wav|31638|9b7ee970e3ad19856cd0b984e83a48f342056df4b36519aafeff6cfc7773fa87|
|0087.wav|28808|481c583737a6f95ec7f0dd4fa77d521e58d113a4a83e29562dffbff8b669ae02|
|low-fireball-assets.js|2644493|f3a66a376bd8f6f194590b14ff8a1d2147d8bac9f8fc226b1f40e0850a2dd918|
|manifest.json|2009|46c888c73463fde70bbb969b015bad6df4ceb468f8e1e6c229e8a8cf53ce671e|

本任务只完成资源层；T768 播放层与 root 集成/正常 Chrome 验收不在上述结果内。低级实际施放、拒绝/随机结果与断线恢复、目标 action4 完整 clip/声音、Windows 时相/听测/RGB555、跨浏览器仍未验。不连游戏/网关/SQL，不使用 Chrome，不改配置/进程/共享缓存/原目录；不递归代理。交付后停止，等待 root 验收。
