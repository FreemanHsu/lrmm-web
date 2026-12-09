# T931 · 543双层原演员的可绘制实现

基线由root派发精确SHA。T929已审543→mh124普通层+mh248 marked层，48 clips/1000步/1984可见引用与16隐藏末步，340 marked帧。只补这一真实自有宠的原绘制，不扩其它物种/技能特效、不重跑整套公式。原源码/输入pin与完整审计由tools/audit_pet543_sources.py复现；必读T929研究、CURRENT/CONTRACTS、现build_gameplay_assets/ina、build_character_creation_preview原45b900层序、fireball_effect标记像素算法、NpcMarkedRenderer以及gameplay-ui.sprite消费接口。

目标：有限核原45b972..45bac5与458f9b相关raw_aux坐标/镜像语义，复用已有PE读取而非全量日志；原证足够即实现独立tools/build_pet543_assets.py（显式client-root/output），web/pet543-renderer.js、对应资源/JS测试及自身task/research。原输入只读，输出独占var/t931，不修改公共builder/renderer/cache/配置/运行网关。未知语义只报告具体字段与所需证据，不丢层/假PNG/隐藏原动作4来称全部已接。

root暂定最小接口：window.Pet543Renderer.validate(pack)、draw(ctx,pack,action,direction,elapsed,position,camera)返回是否处理（离屏/原隐藏也true），无服务器或世界状态写入。pack为固定543/profile/schema，按原顺序每步保留普通层/marked层、原anchor/flip/aux位移/隐藏，六动作八方向；只用原AN/INA。普通层可独立atlas并显式预加载接口，marked必须现场读取目标像素按RGB565混色，不能预合成到透明PNG。若接口需改先通知root，公共gameplay-ui/index/build_preview/assets-manifest由root集成。

验证全引用、层交换、镜像/anchor/隐藏末步、不同背景及marked溢出/keep30；原像素与独立参考比较，旧普通actors/旧NPC不改。动作速度沿现既有基础actor计时并明确Windows尚未对照，声音175/19特效独立欠项。性能有界，不每draw重复全包验证或复制完整数据。输出源/产物hash、复现命令和唯一var清单；必要工具入Git；完成提交后停止待root原像素/正常页集成验收。无游戏/API/SQL/Chrome/网络/进程或共享cache权。

## 已执行交付（待root集成验收）

基线fa2e1a9d，独立543 builder/renderer完成。八方向raw_aux变换、按原层序累加、镜像先写后减的+1边界均已有有限PE证据。六动作八方向不丢层，动作4全保留、动作5隐藏末步处理true。按root收尾要求使用6B/7B固定宽base64原稀疏像素，包28,417,104 bytes、解码21,009,132 bytes缓存一次；validate/draw原签名保持，无atlas依赖。

原源Python五项零skip通过，JS全部1000步×三背景3000整画布参考和8方向裁剪通过。初版测试参考skip字序失败已修并保留，产品共享decoder不动。详见`docs/research/t931-pet543-mixed-rendering.md`的接口/原证/复现/局限；唯一独有产物var/t931及artifact-sha256.json。提交后停止，由root核最终源像素、正常页与浏览器实际性能，未操作真实游戏或公共接线。

## root有限集成验收

620037e3→5fa1be3e，root接normal sprite与首次出现懒加载、固定共享cache构建和默认可选像素回归。两新cache项加入manifest，旧228项及真实字节全部保持。五原源测试无skip、3000参考画布/8裁剪与Chrome159正常48姿态通过，离场零残影/POST；root已查看三张正常画布。证据evidence/t931-pet543-root。第一次浏览器临时heap高，第二次补CDP回收前后测量确认有限窗口稳定，加载增量约2.83MB JS和78.31MB backing；基础页面内存和长期释放仍欠。只验原图/正常离线接线，不冒充新实服、Windows、声音175或19特效。子任务停止，必要var归档后按里程碑清理。
