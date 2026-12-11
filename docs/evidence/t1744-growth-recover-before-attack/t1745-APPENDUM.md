# T1745 增量：T1744实际根壳准入门

只读核 `var/t1744/growth_root.py` disabled稿SHA `ad34d4ac659df3af67c858302f8beaeaffefcbdce01ee5add1fd6e5f0850d11b`。公共flow仍为原审 `47c6f8437ad3fa6c3dcfd2cc3e8a9a1ef7410ada05d1aa75eb7319905b5054de`，未再变化。

两处修正已实际落盘：循环339–343行在新增空cycle及召唤前，elapsed≥360000或真实UTClease余量<240秒即只在六口袋态停止batch；prewrite248–249行对summon arm及dispatch同样核elapsed<360000且lease≥240秒，不能仅在进入轮次时通过。原570秒业务门、600秒总量、3轮与动作总计不变。先前450秒开始新一轮的反例现在准入拒绝；不改原已验历史代码或report。

AST只提取两条实际表达式，固定时钟核5组合：359999/240接受、360000/240拒、359999/239.999拒、450000/300拒、0/240.001接受；loop停止和写前允许精确互补。门未包在dispatch专属条件内，所以arm/dispatch都重核。停止发生于append新cycle之前。admission-check01首轮通过；未import根壳或执行main。

已读取root `var/t1744/related01.log`：35项、12.685秒、OK。这是根的相关测试结果，未当成本agent重新运行，也不代替未来现场验证。

此限定增量无剩余确定阻断。240秒是准入预留，并非保证网络/UI/正常清理硬截止：既有HTTP和close异常仍可耗时，总预算如实记录、不强切自有连接。未来固定952桥、来源/租约最终冻结、实际召唤后回复仍由root单独验收。原REVIEW的发现及原manifest保留；新增最终文件清单见manifest-final.json。完成停止。
