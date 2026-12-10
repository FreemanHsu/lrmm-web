# T1672 · actual927 原PLAN拒绝复现

只读原report/execution tar及本地纯Node；原报告failed不改，无现场/浏览器/网络/SQL/公共修改。三执行源SHA逐成员核同且当前字节同：test_map113_live.py、web/navigation.js、world-player.js。

原failure为 `Navigation preview refused: No bounded safe normal party segment`。末正常已完成local=[116,142]（parent观察/最后段目标），原snapshot的75为C[111,143]→T[116,142]。纯重放明确采用该local完成前提，不一般化target为server arrival。

原未改PLAN与仅插桩版输出同错误：30条可达门格A*路线各8前缀、共240检查，目标x116/y134..141；local native全部ok，reported native全部stalled于x114/y137..141。加邻格2次同类拒，共242次native_guard。没有身份/长度/metadata失败。4个邻格完全过原checked双native/17与49点/metadata门，但都不满足剩余A*cost严格下降：当前135.35533905932732；115,143为137.35533905932732；116,143为136.35533905932732；117,142为135.7695526217004；117,143为136.7695526217004。故是原reported障碍加逐步严格成本下降的规划局限，不是无A*路。

原8→1前缀已全部试过，再套相同candidate_guard无助。仅诊断邻域半径2/3且保留门仍失败；不建议无限扩大。最窄候选为显式、单次安全邻格桥接，再证明假设正常75后的第二普通短段可降低原剩余成本；必须保留原checked和总预算/seen。actual未执行此候选。

`hypothetical-single-side-step.json` 明确actual=false/sent=false：若未来正常75真实为C116,142→T117,142且local完成，原PLAN可下一次选116,134，双native均9点通过。它不是未来包/到达保证，不可填回actual；必须拿真实75/HTTP/fullassets后重新规划，失败停止。

extract.py从原tar固定三源；replay.js为纯Node原函数重放；replay.json有全部246检查和相邻成本，bounded-candidate-diagnostic.json/三轮log保留原失败。本任务不代替root完整资产或释放审计；本次始终003未到006，不称保存。T1675随后单独候选，不覆盖本原证。
