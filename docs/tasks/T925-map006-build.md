# T925 · 006原资源注册与构建

基线为包含本文的root提交，派发精确SHA。必读CURRENT/CONTRACTS、research/t924-next-playable-map.md及evidence/t924-map-frontier/source.json、T795-map113-build、tools/build_world.py/map_registered_regions.py/map-registered-regions.json/build_playable_maps.py、tests/assets/test_map113_export.py及test_map114_export.py。已确认003↔006/006↔023四gate与三zone当前配置根核，原failed查询范围/排序假设报告保留evidence/t924-map006-config；并非实服进入。

独占tools/build_world.py、tools/map_registered_regions.py、tools/map-registered-regions.json；可新tests/unit/test_map006_registration.py、tests/assets/test_map006_export.py、必要有限evidence生成工具及本task/docs/evidence/t925-map006-source.json。可精确扩地图集合/manifest链的既有unit（先列所有修改），不得改变旧10图spec或放宽守卫。不改解析算法。root负责gateway/map_collision.py、web/*、assets-manifest及共享缓存/当前状态，禁止触碰这些公共文件。

按T924精确候选spec增006：马吉利塔西海岸、tile8/second4沿已有处理、12原region、普通11资源，无新格式。独立构建本树var/t925-assets，原客户端只读/Users/jun/Documents/lrmm/client-test/猎人mm客户端；可用主库venv，显式资源位置，缺本地配置不是回归。全网格/ground/初始对象引用与像素/区域保序核一次，复用既有独立reference；旧10图spec不变，全局provenance影响明确。

无游戏/网络/SQL/Chrome/进程操作权、不改原源或共享cache。只交付5输出文件、input/output manifest、root所需新的全局manifest SHA、测试/未验证边界和干净提交；独有var必须声明供清理归档。完成足够root接线后停止，不扩大生态/特殊地区研究。
