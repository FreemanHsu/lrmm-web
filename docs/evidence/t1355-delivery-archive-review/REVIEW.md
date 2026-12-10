# T1355 · T1346/T1347 归档清理准备

两树具备交给root顺序归档的条件；**尚未创建或核验恢复bundle，因此本报告不表示已经可删除。** 检查时主库HEAD为c3368ad311de101b8273c3979c1e9061fb0fd559，主库有root正在进行的接入修正，本轮未改动。

|工作树|原交付HEAD|主库集成|结果|独有var产物|
|---|---|---|---|---|
|t1346|7193463d17674c40e76f74ef26bcb3d6e175216b|49998914b4499f112e0825ba31a83a3f2efe8c36|clean；stable patch-id相同；3个交付文件blob逐字相同|8文件，23,387字节|
|t1347|3212a52ba0d03bc18ab72a158405b0eb9887c09f|c3368ad311de101b8273c3979c1e9061fb0fd559|clean；stable patch-id相同；3个交付文件blob逐字相同|4文件，1,469字节|

共12个var文件，24,856字节。两个子树父提交均700f20d356d99c05c8fcae9fba0e71c3d0e29aeb，分支分别codex/t1346-native-vitals-observer、codex/t1347-native-passive-relay。Git仍登记两树；未跟踪文件为空，ignored文件全部恰在各自var任务目录，没有其它未归档文件。逐文件大小、SHA256、提交blob、补丁ID和建议目标位置完整列于metadata.json；读取后复核HEAD文件/工作区状态与产物SHA未变。

本次比较的是**原子交付→已接受集成提交**，没有要求root当前后修源码与子提交相同。root当前变更、交叉审查和新增native_capture属于后续接入工作，不应回灌旧树或被清理动作覆盖。

T1346必须保留native_vitals_observer.before-ack-removal.py与对应旧test，以及全部原日志/SHA清单：它们记录最初save_ack字段被根审移除的历史，不能只留最终产品文件。T1347两轮原日志、scope.json、sha256.json同样全部保留。两task随提交可恢复；metadata另记录其完整SHA。没有新增测试失败，本次inventory首轮通过，未覆盖历史日志。

建议root依序：

1. 将完整var/t1346与var/t1347分别归档至var/milestone-archives/<task>/artifacts，保持原字节并逐项核清单；保存metadata.json作为原树→提交→归档位置映射。
2. 为每个准确子HEAD创建恢复引用与delivery.bundle（metadata给出建议路径），以git bundle verify验证，并记录bundle SHA及heads。现在这些只是建议，未创建、未声称存在。
3. 清理前fresh复核两树HEAD/clean、确认不再有使用者，再由root非强制移除工作树并按主chat工具解除对应附件；bundle与归档产物保留。根任务称两树已停，本轮没有检查进程/服务，不能把该授权事实改写为现场进程核验。

只读范围为两树Git元数据、交付task/三个交付文件、各自完整var产物及主库对应Git对象；未访问研究目录、配置、凭据或服务。只写主库var/t1355；未修改任何树/分支/附件，未提交、未创建bundle、未删除。完成停止。
