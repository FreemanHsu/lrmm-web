# T068 · 自疗原资源构建
基线35cb170；实施中，交付仅待主验。必读CURRENT/CONTRACTS/T064研究。范围：tools/selfheal_effect.py、tools/build_selfheal_assets.py、tests/assets/test_selfheal_assets.py、docs/tasks/T068-selfheal-assets.md；独占生成var/t068-selfheal-assets。无真实游戏、SQL、网络、生产缓存权限；不修改公共文件。保持服务器权威。依接口实现、测试、源指纹和未验证边界归档；不可用离线替代实服/Windows证据。

## 2026-12-07 有限交付，待主验

已实现独立 `selfheal6-ef140-rgb565-v1` decoder/build：不导入或修改es017实现，不使用猴子patch；keep0..30无溢出窄子集，keep30只允许color0且保留每个写入。输出契约 `LRMM_SELF_HEAL` global、CommonJS同值、原字节 `0095.wav`。42原INA步完整保留，tick25/每步2tick、completion_step41/cleanup_next_tick、2050重置frame0/2075删除/名义2100、20 actor步交替50/25总750均分别记录。元数据包括21帧独立像素hash、完整11个T064来源SHA、统计与限制。

构建认证全部11份EXE/SCT/INA/AN/WAV原文件，再生成；未知来源、原文件重叠、范围外输出和输出文件symlink均拒绝。两文件先完整写入同目录临时文件，再os.replace发布原WAV、最后JS作为可用标识；临时写入失败保留旧产物并清理临时文件。CLI可显式指定主后续集成的web/selfheal；本子任务只运行var/t068-selfheal-assets/pack和其tests临时子目录。未改公共文件、原项目或主缓存，未提交。

验证命令（本机系统python3，不需要Pillow）：

```sh
python3 -B -m unittest discover -s tests/assets -p test_selfheal_assets.py -v
python3 -B tools/research_selfheal_visual.py --full-source --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
python3 -B tools/build_selfheal_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t068-selfheal-assets/pack
```

11项PASS（3.092秒，无skip）：全部183322像素逐帧坐标/尺寸/hash/keep统计/通道贡献与独立T064归档一致，四种RGB565背景逐像素对照原乘法移位算术；全部24332 keep30记录保留且全部65536背景满足dest&ffdf。还覆盖严格非整数/范围/溢出、每个短样本截断点、tail、header/record/EOL边界、11个来源逐项篡改后不产生输出、可复现字节和Node browser-global/CommonJS加载。注入临时JS写入100字节后抛OSError，确认已有有效JS/WAV原字节保留且临时文件全部清理。独立现有es017 decoder与blend继续拒绝keep30。

full-source checker PASS：PE窗口、SCT映射、全部ef140像素/时间线、四个角色action3、WAV95均复验。旧test_effect.py回归尝试在import阶段因系统Python无PIL未执行；未生成旧effect缓存，请主用项目依赖环境回归旧套件。

发现T064正文包络x[-73,64)笔误，已通知主：其原始逐帧archive和本次原文件均为frame13(-57+123)=66、frame14(-59+124)=65。实际计算的metadata.bounds=[-73,-204,66,8]；本子任务不改公共报告。

产物SHA256：

- selfheal-assets.js：`3830f4d9d7be6b553be64d33022fac1b903fe1758288f25682240914934755fd`
- 0095.wav：`bfda132b4936c6ff754f2eb055ea39f82cc09c12bb7c50bb7c5eabc6713d69c8`
- tools/selfheal_effect.py：`aeed5183f18a3bf226ce0aa108439433717784077c4084f6b46898f448ed85b5`
- tools/build_selfheal_assets.py：`beca51ea31744fa35c37ab0cd34c344ee4575e95c143f12198a6d339ecbfa591`
- tests/assets/test_selfheal_assets.py：`ef91de7e576fabf0b2a6200898d73af4f7a58cc7a1017f2709bec6e20cb214cc`

边界：仅静态来源/离线资源构建；未验原Windows逐帧、运行时speed、首尾tick实际呈现、RGB555显示模式、浏览器混合/音频延迟、实服表现或其他角色/目标/技能。资源pack不操作HP/MP，不发协议，不将动画当服务器成功证据。主验及T069/T070接入另行完成。

主复验：11项全源资源测试及原es017的5项回归通过；主已构建web/selfheal，原AN包络修正、原子发布和SHA均核对。
