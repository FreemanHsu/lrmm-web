# T1665 显式地图 motion / flow 候选

仅candidate三指定模块与新unit，未改公共源码/对方候选，未执行现场。默认map_id='003'保留原范围；新map只接受严格字符串003/023。

接口：
- motion.motion_proof(..., *, phase, map_id='003')：before/after必须都为显式map；原_core AST完全不变。
- MotionLedger(..., *, prepared_active=False, map_id='003')：全部5处motion_proof调用传绑定map。check拒map变化；from_checkpoint继承前驱map，拒改map/epoch/entry，原raw/SSE/recall/digest链保持。
- run_growth_once(..., map_id='003')、fresh_scope(..., map_id='003')。context绑定initial地图。023只六口袋、owner20/SP3或21/SP4、普通208正整数level>=20/完整满HPMP，禁止prepared_active；003既有初始/准备态/checkpoint门不变。023首次fresh必须得到hooks.check返回的full_assets_verified及motion.full_motion_verified，空dict不能放行。
- candidate_for(map_id='003')：003逐字返回旧CANDIDATE；023核当前world.map且仅resource197，所有既有身份代次/距离<=24/native路径<=25/metadata几何原样。新root的arm和dispatch必须同用candidate_for('023')，不能继续用旧CANDIDATE；旧root可继续原常量。
- current_target / settlement_batch / threshold_proof / terminal均显式传map_id。20秒结算、一次发送、候选等待、回收、600秒、cycle规则未另扩；root的共享预算须同选map_id。真正006/023入口、路线、原包完整资产及现场身份由root和既有guard负责，本模块不创造新entry。

验证：check01.log 6新+10旧=16首轮过，含原真实923和原准备态收回、8checkpoint。candidate-js01.log 6个纯JS几何断言通过，无浏览器。兼容核旧CANDIDATE字节不变、motion._core/motions/selected_events/payload AST不变、4个pure调用明确kwargs。

T1664冻结两真实模块逐SHA复制独占dependency，仅loader AST对ROOT定位，无代码/守卫替身。combine01.log 18项全过：前16复验，再加synthetic023原66正确map字段+真实assets/motion初始组合，以及synthetic197纯结算/threshold/terminal kwargs组合。synthetic023不是实际路线、目标、伤害或奖励；entry callback仅核固定synthetic原66与输入，不冒称完整未来routeentry。023尚无实际结果。本轮无失败；所有原日志完整保留。

交付candidate.patch、candidate三模块/newunit、source-pins.json、compatibility.json、combination-result.json、manifest。依赖两模块的SHA在combination-result。根顺序集成后负责正常完整入口与执行。已冻结停止。
