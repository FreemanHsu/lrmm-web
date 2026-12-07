# T326 — 当前四图区域输入（root实施）

基线714887f；主库root独占tools/build_world.py、map_region_assets.py、新map_registered_regions.py/map-registered-regions.json、新unit/assets/fixture及本文。T323–325在714887f隔离工作树工作，不改这些生产文件。目标将已可玩的057/111/112/130原区域表作为纯计数引擎输入，保持默认构建及旧176 profile不变，不注册新地图、不接导航/会话或发包。

必读T317/319/320/321/322及CONTRACTS。原XMP完整SHA、原SCT完整/解码SHA、每图精确行号/offset/原hex核验；四图均256²，static_label均原第六字段0。区域数057=5、111=3、112=8、130=6，保留原顺序/重复label。057区域表之后单字节9和108B opaque suffix保留，不将9解释为布尔背景开启或解析suffix含义，unparsed_tail_bytes保持108；其余三图精确EOF为0。原loader==1才加载背景的事实沿用T317，不声称完整地图尾或背景还原。

新profile registered-map-regions-static-label-v1仅接受四个精确字符串ID，拒绝混用INA/reference；176旧profile保持原接口和输出。新metadata schema1、scope region_geometry_and_static_label_only，包含五字段原矩形、source_sha256、static_label0、tail诊断/opaque hex+SHA、decoder_provenance独立manifest与cipher来源。固定manifest SHA f0960f08f6a836a7c26f3499c4c1ae4ca7af16748f863d23eea3716af2266603；生产无研究/fixture依赖。XMP/SCT各一次读取，报告复用验证过的hash；共用SCT解码仅提取为decode_static_sct，原176独有行检查不变。

默认profile=None无manifest/SCT读，无额外world/report字段；正式MAPS仍四图。所有生成物在var/t326，未动共享web/cache。输入源/parsed几何/尾边界/完整sourcehash/配置行/manifest漂移拒绝。unit合成完整XMP和SCT解码哨兵的路径明确在测试patch pins，实际原源由assets不mock验证。未加入任意未知XMP/profile宽松fallback。

检查命令：
```sh
.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_map*region*.py' -v
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' LRMM_CONFIG="$PWD/var/t326/config-must-not-exist.json" .venv/bin/python -B -m unittest discover -s tests/assets -p test_map_registered_regions.py -v
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' LRMM_CONFIG="$PWD/var/t322/config-must-not-exist.json" .venv/bin/python -B -m unittest discover -s tests/assets -p test_map_region_assets.py -v
```

初验：62相关unit/0.929秒通过（7新+55既有），日志var/t326-root-unit-01.log。四图原资源assets 1项/22.507秒通过，167原源前后SHA不变；四图default20输出等于T322核验baseline，enabled去metadata后world逐字段相等，8张atlas字节不变，057 unparsed保持108。旧176专项3项/13.390秒通过，完整assets report SHA仍cbfdc9f66e3641013ce881cae09a8fdbbb5c9fd5dbdcf14750e2b176c22f88c6。归档evidence/t326-root-verification；独立审查待。无实服/Windows/浏览器/动态EE/完整碰撞/会话同步验收；static_label0不等于无需动态区域。保留总目标，本子任务不开放任何游戏操作。
