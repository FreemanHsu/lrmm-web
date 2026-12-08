# T795 · 113伊斯凯森林注册与独立原资源构建

必读T791研究/evidence、CONTRACTS顶部、tools/build_world.py/map_registered_regions.py/map-registered-regions.json/build_playable_maps.py、T599/T604任务、现有map017/route注册与资源测试。共同基线由root分派。

独占tools/build_world.py、tools/map_registered_regions.py、tools/map-registered-regions.json；可新增tests/unit/test_map113_registration.py、tests/assets/test_map113_export.py、必要tools/record_t795_map113_evidence.py及本任务。必要既有测试精确集合更新可改tests/unit/test_map_registry.py、test_map_registered_regions.py、地图注册相关文件，但必须保留旧八图内容/哈希断言，不放宽守卫；如需其它生产文件先报告root。不得改gateway/map_collision.py、web/*、assets-manifest、build_preview；root统一接线与主缓存。

按T791 JSON spec原样增加113，label原伊斯凯森林，采用已有离线preview政策。无需改任何解析算法。只构建本任务var/t795-assets，原资源只读/Users/jun/Documents/lrmm/client-test/猎人mm客户端；主库venv可执行，无本地配置也可显式client-root。禁止修改共享web缓存或旧项目。验证全网格/初始对象引用/区域保序和新图原像素，复用现有独立参考；旧八图spec保持，报告全局manifest新hash对旧缓存provenance影响。新图五导出文件和有hash清单保留var，root集成前归档。无实服/SQL/Chrome/进程。交付干净提交、测试、输入输出manifest、旧未改证明与未验证边界，停止。
