# T1301 · 已验配置与UI交付清理

T1294 0806036f→e67e6321、T1295 8ffeb244→320c079c分别stable patch-id核同、集成祖先和原41ac191c单提交范围核同；两树clean、lsof无使用者。10份独有var产物逐SHA核对已归档evidence/t1294-delivery与t1295-delivery，再复制var/milestone-archives对应files。两delivery.bundle verify/heads/prerequisite祖先核同后非强制删除树及预期HEAD分支；只解绑本主session这两条已清理附件。解绑后两bundle再次verify且SHA相同。

evidence/t1301-cleanup保存完整before/after附件映射、脚本及恢复清单。T1297/1298/1299活跃树/附件全部保留，无服务操作、角色操作或旧树重建。侧聊指定T948…T970旧16附件在本次fresh列表仍无残留，原恢复映射和bundle未改动。
