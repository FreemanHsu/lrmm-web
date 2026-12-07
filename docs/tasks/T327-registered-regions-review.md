# T327 — 当前四图可选区域导出独立审查

2026-12-07；审查基线 `59c6ecdb610b860d6c1d2cd00a5f9e43b3a2efcd`，工作树 `/Users/jun/.codex/worktrees/t327-registered-regions-review/lrmm-web`，分支 `codex/t327-registered-regions-review`。仅新增本文及两个审查测试，生成物全部在自身 `var/t327/`，不提交。未修改生产模块、公共文档或共享缓存；无网络、SQL、账号配置、SSH、服务进程、journal 或游戏操作。

**结论：本范围未发现阻断问题，可接受 T326 的四图有限资源输入合同。** 已独立核对原 XMP/SCT、22 条矩形、配置字段、057 后缀与单次构建接线。动态 EE、会话恢复、完整碰撞和真实移动反馈不在本审查验收范围。

## 检查一：来源、边界、五字段及静态标签

审读 README、ARCHITECTURE、CURRENT、CONTRACTS、T317/319/320/322/326、59c6ecd diff、生产模块/manifest/接线及原新增 unit/assets。实现固定完整 XMP、完整加密与解码 SCT、cipher、manifest SHA，核原几何与名字/对象表边界，且保持每条 `label,xmin,xmax,ymin,ymax` 顺序及重复标签。生产仅依赖生产模块/manifest/cipher，不导入研究脚本或 fixture。

新增 assets oracle 用 `BytesIO` 顺序跳过原 header、cells、名字表、对象表，以 `int.from_bytes` 单独读取五个 signed16；不调用生产 tail parser、不使用 `REGION_FIELDS` 或研究 fixture 作为期望。全部 22 条记录与生产结果相等。SCT 使用预先生成的256B重复密钥独立解码；全文 SHA 相同，并按 map ID 找唯一原行，再重算行号/绝对偏移/原 hex，全部与 manifest 相同。四图第六字段均为0。

| 图 | 原 tail offset | 原矩形数 | 背景位置原 byte | 未解析 suffix |
|---|---:|---:|---:|---:|
| 057 | 366053 | 5 | 9 | 108B |
| 111 | 358943 | 3 | 0 | 0B |
| 112 | 362457 | 8 | 0 | 0B |
| 130 | 344081 | 6 | 0 | 0B |

另有6项独立 synthetic unit，不复用研究 fixture：非对称坐标、重复255及零label、精确五个键与顺序；第3/4/5/7/8列均非零仍取第6列0，且第6列非规范值拒绝；负label、label256、负/反向/越界坐标拒绝；尾长度、背景值、suffix SHA漂移拒绝。深层验证测试明确临时授权 synthetic pins，生产 pins 未改。

原资源检查未替换生产 pins：四图各变更 header、cell、区域count、背景位置、末字节均在读取SCT前拒绝；原SCT起点、057行位置和末字节漂移均拒绝。完整原源指纹见下表及本地报告。

| 原源 | SHA-256 |
|---|---|
| map/057.xmp | `8d964d7ecbf035e6b6a21e9a315651bdd3f583c90d714c74da4427c1c11d7076` |
| map/111.xmp | `1379048beba7012b73763738d78d15cd41c95b00e3d2dc78f3c6c7401707cc76` |
| map/112.xmp | `a2bcd3b33481c67d5be04ddc68978436fbc660917467170822ffb3e0f617907d` |
| map/130.xmp | `3bb94fc3b4762ecd5024292709b76bbb6b938a96d3054b7449d3d6d2de4330e8` |
| map/176.xmp | `dded784ebdfed2ad09f612cbb83df5ca430d137eca163bea7bf4fc901e4d1428` |
| script/map.sct | `2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87` |

## 检查二：057 opaque、接线、默认与旧176兼容

仅重建057可选profile一次。原 suffix 逐字节/hex/SHA相等；`background_byte` 类型为int、值9，不是bool。代码没有把该值转成背景开启状态；T317的原loader `==1`条件仍是解释依据。world与validation携带完全相同的metadata，`unparsed_tail_bytes=108`，没有把opaque108算作已解析或补出新语义。

构建期间对原XMP/SCT的第二次读取立即失败；本次两者各读取一次，报告复用已消费hash。生产读取被审计，未读取research/fixture；构建后未导入research模块。包括五图XMP、SCT及057实际使用的资源，共55个原文件SHA前后相等。057五个输出SHA逐项等于root T326归档，未改变地图格、对象或图集。

默认资源路径 `prepare(profile=None)` 在所有 Path 读取及callback会失败的哨兵下返回None；diff显示默认build仍选旧模块，metadata及report新字段均只在启用后添加。两个profile与任何非None的INA/reference（包括False、0、空串/list/dict）混用均在读写前拒绝。旧176当前原源prepare结果与T322归档完整metadata逐字段相等；抽取 `decode_static_sct` 不改变旧176行号、偏移、第六/七列约束或metadata。

依root最新收束要求，**未重复四图默认20输出或旧176三项构建**；此部分复用 `docs/evidence/t326-root-verification` 已完成的167源、20输出及旧176完整构建证据，结合本次diff审读、默认零IO、新原源oracle及057定向构建作兼容性结论。不将root执行的62unit/1+3assets写成本审查自行执行。

## 执行与证据

环境 macOS27.0.1 arm64、Python3.14.4、Pillow13.0.0。两次命令均显式设置 `LRMM_CLIENT_ROOT=/Users/jun/Documents/lrmm/client-test/猎人mm客户端` 与不存在的 `LRMM_CONFIG=$PWD/var/t327/config-must-not-exist.json`，Python为主库现有venv解释器，cwd始终为T327工作树。

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_registered_regions_review.py -v
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_registered_regions_review.py -v
```

6 unit / 0.010秒、1 targeted assets / 3.511秒全部通过，`git diff --check`通过。最初普通sandbox不能创建工作树var目录，未执行测试；按已分派权限提升后仅写自身var完成，未发生自动审批拒绝。

| 本次产物或审查源码 | SHA-256 |
|---|---|
| var/t327/review-report.json | `804080126bfbaceebf2271dc8c9785f37b0e3349e0e38539ec3acf532a5f15d1` |
| var/t327/unit-01.log | `893fef64ba899418cd938b80b30e97fef1dac9742b6f225c4e3b9cd001d04823` |
| var/t327/assets-01.log | `318e18902e27af21aef008cf546e028bc464d2b08940c6d46298dccef5d9e2f9` |
| tests/unit/test_registered_regions_review.py | `e924b8d2403201b4b5b60cefde9225640bc3b8b420558577241f86af18fe1cd1` |
| tests/assets/test_registered_regions_review.py | `9253b1fe0b1006a2cec94e91eafc0b8f0dda0e517510d16f3b99e258425345d2` |
| tools/build_world.py | `600608512ce4ae3a1030af33adffbe2c63c05c953bd2dc2e9629dd50ee6675aa` |
| tools/map_region_assets.py | `38520b653efdbbecb8556ad0e6ffd16a618f39f09d118d59e166418ee6172259` |
| tools/map_registered_regions.py | `694aca020830717c5f69423ddbc9161b76128c13a88353edcf496d47b1aba579` |
| tools/map-registered-regions.json | `f0960f08f6a836a7c26f3499c4c1ae4ca7af16748f863d23eea3716af2266603` |

静态标签0不能证明动态区域为空或同步完成；不新增54发包、导航、服务端配置推断、Windows/浏览器或实服验收。任务交付后停写，待root主审；不继续扩展区域研究。

## 主 agent 验收
集成d5666af；root审读6unit与独立顺序byte oracle/057构建，独立6unit通过，并核agent实际报告SHA及55原源当前SHA一致。归档evidence/t327-review/review.json；定向assets由agent真实执行，root复用该可靠执行证据，未重复构建。T326有限profile已通过独审，直接推进四图移动接线。
