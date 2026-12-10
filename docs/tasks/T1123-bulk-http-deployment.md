# T1123 · 自有网关加载有界批量复活HTTP入口

状态：T1122主审集成9f74c741、28相关HTTP/SSE/选角检查通过；已完成实际安全更新。原session3290正常退出130，自有进程/端口释放后新session62231、gateway72782/SSH72781，加载9f74c741。207后端、274缓存、28HTTP逐指纹核同，初始offline783；后续C7完成后offline786属于T1114 actual03。具体前后原证见evidence/t1123-deployment。只允许root在fresh offline、无其他HTTP使用者、精确进程来源/加载源/缓存/实际页面全部核同后，正常关闭自有session3290及其SSH，确认端口释放再运行既有start.sh。禁止杀未知进程或争抢端口。

本轮预期唯一后端差异为gateway/bridge.py，C7业务/前像/完整20槽/报价/最高费守卫不变。T1114 actual02失败及545源已归档，T1121以冻结真实HTTP处理代码和实际7468B body复现读取正文及api_post之前拒绝，零C7/BE/A4、资产不变和normalclose781→offline782已独审核同。只有重新加载并核207后端/274缓存/28实际HTTP指纹后，才建立新的fresh角色lease。

原actual01捕获次数错误、actual02产品HTTP体上限错误均不改为成功；随后新流程独立报告。脚本var/t1123_preflight.py、t1123_deploy.py均为已有T1117核验链的有限复用，仅旧部署/输出路径、目的与预期一文件diff变化。原服务状态必须执行时再读，不能用本task的PID/epoch直接操作。
