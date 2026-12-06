# T076 · manager 首次拒绝有限静态研究

状态：静态研究完成，待主审，未提交。起点 `9afa807`；只写本任务单、`docs/research/login-manager-rejection.md`、`tools/research_login_manager_rejection.py`。

已定位 manager opcode0结果构建、一次性键验证、billing/登录中心确认、重复记录替换、关闭排队、1707选择区服后的连接顺序。已确认原客户端及服务端对result2继续角色列表，而网关只接受1；这是一项可独立修正的兼容性缺口。T055/T074未保存实际manager结果码，**尚不能判定其重试根因，也未声称已修复**。

交付含结果白名单、最小无秘密诊断建议、三个可执行文件SHA、45个静态窗口及260个合成结果投影检查。`python3 tools/research_login_manager_rejection.py` 和 `--full-source` 均已通过，待主复核；未产生网络、登录、SQL、认证包输出、生产修改或账号资产变化。配套源码未找到，服务端结论来自离线带符号ELF；其运行版本一致性本轮未验证。补充核对非秘密 `systemmessage.sct`：原result2提示为 `@ 断开连接`，但原代码仍继续发02；工具归档资源SHA并在full-source核对ID2。

下一步：主审是否仅增加结构化stage/result诊断，并把严格2字节响应的1/2作为角色列表继续条件；其余结果、有限重试和连接关闭保持。未知4不随同放宽，真实观察只能在主独占已授权范围执行。

主审：报告及原1/2分派阅读通过，45锚含systemmessage源与260合成投影full-source复验PASS。真实旧失败码仍未知，当前Login/Manager运行ELF尚待核对。
