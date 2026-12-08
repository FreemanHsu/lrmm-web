# T791 · 下一个可玩地图入口的最小依赖

基线30eef2f。当前已有057/111/112/130/003/017/059/023地图导出和共用导航/遮挡；实际支持以FEATURES B01/B02及各证据为准，不能把静态接入当实服已验。主线继续新增覆盖，原图全量盘点不阻塞实施。

有限任务：复用tools/research_map130_routes.py、research_return_shop_route.py、docs/research已有地图/任务路线证据，检查上述已导出地图的原始普通出口。选择一个距离既有真实路线近、原资源可用且不要求特殊付费/任务规则的未注册地图，交付可直接实施的源/目的gate关系、进入条件已知边界、原XMP/地砖/对象/region缺口和所需最小文件改动。若未知条件阻碍该候选，记录并选有证据的可逆下一候选，不穷举全部地图。

只读原目录及当前仓库；无实服/SQL/Chrome/网关/配置/共享缓存操作权。独占docs/research/t791-next-map-frontier.md、必要tools/research_next_map_frontier.py、此任务记录和var/t791-research；不修改公共注册或代码、不提交。root独占公共接口并安排独立实现worktree。输出源hash/有限引用、一个明确候选、为什么可实施、必要测试/未知，不猜历史坐标为当前角色位置。现有解析器与加载机制必须复用，避免为新图复制特定代码。

## 交付（2026-12-09）

有限调查完成，待root接入实施：唯一候选113「伊斯凯森林」，111:151→113:151（gate offset891）及113:151→111:151（offset909），复用T085/T088已核普通出口机制与历史现服数字证据。已检查八个指定图全部17条原普通出口，没有扩展全图盘点。

原113为380999B、256²、tile12/second0、1562对象/5组普通单层资源/77初始纹理、10区域/background0/无suffix。XMP/INA/AN容器及初始引用通过，所有源可用；tile12复用112，仅ob257/259新增原对象资源，不需解析器扩展。尚未做像素导出或实服进入，不宣称完整验收；NPC300任务/116与114分支留独立欠项。

报告`docs/research/t791-next-map-frontier.md`给出源/目的格与layer、进入边界、原SHA、完整公共接入文件清单及一次真实往返/移动/恢复验收流程。`tools/research_next_map_frontier.py`复用现有生产解析器，只输出JSON；实际通过产物`var/t791-research/frontier.json` SHA256 `54263e4c87e5ae7b928587651368e1e76c0435f426ac3f5710134f6ebf6bccda`含可直接采用的manifest spec与全13源hash。

未提交、未改公共代码或注册、未做实服/SQL/Chrome/配置/共享缓存操作。没有独立worktree/分支；根归档时保留var/t791-research材料。工作停在有限交付，后续由root安排隔离113实现；不继续穷举。
