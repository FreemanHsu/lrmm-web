# T444 root 回避术自用闭环

基于252d36d后的已验SP恢复，专用角色1707120702 epoch86/057(92,112)/lv6/MP15/GP9000/SP1，skill1 lv1 allocated4。root负责可信T442profile、entry/45效果快照生产接线、私有固定98发送、正常I入口共享锁、回归与唯一实服操作。T445仅会话模块/专属测试/任务，T446仅UI模块/专属测试/任务，接口见CONTRACTS末节。

已落root SkillEffectSession/entry helper/Standalone生命周期，5项效果会话+8项entry+4项Standalone定向通过；首次Standalone简化世界缺entity触发invalidator异常，修为owner未知时公开null，新增边界检查通过，不伪造entity。provider按T442原report SHA绑定、1项验证通过。尚无施放API、真实98/MP/99/45或前端效果显示验收，不能称此闭环完成。原self-heal路径保留并在集成后回归。

root私有GameClient固定skill1/self发送已实现，共用原身份绑定/真实Connection锁/错误脱敏helper，旧self-heal入口参数和消息保持；新3项覆盖正确定义字节、排队换身份零写和异常不泄露私有payload。22 guarded transport+20 skill codecs+27原selfheal会话通过。T445/T446基线bfa2ffd活跃，各不改公共文件；对外API/前端仍未开放。

公共接线：SelfEvasionSession替换旧SkillSession基类，trusted provider/capability/API、每包连续性与45先投影后观察；正常I选择/取消/一次确认、共享资产/移动门禁、当前stream/epoch效果事件与恢复快照。治愈面板只显示自己的收据，防止回避术被误报为治愈成功。T445的64项现改经实际api_post路径运行；22 UI groups已主验，新增SSE投影边界检查。接线前默认3605项中7个fixture子项失败，根因与补绑定详CURRENT；默认Node/地图/轨迹均通过无资源跳过。完整接线回归待运行，实服尚未cast。
