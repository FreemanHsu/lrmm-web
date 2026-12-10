# 实际864离线增量核对（停止，未通过全资产）

原f944… partial_assets.py保持不变；partial_assets_next.py仅移除`now.mono - fresh.bridge_ms <= 1000`，保留实际start≤snapshot≤now、新UTC/mono均≤180秒及差≤1秒。源码SHA为238190dd10e935c691b825cdc338aa93259eeb9d0404755d66e5d8510b4aa716。

replay864.py直接使用实际report.clock_start、fresh_clock、fresh_complete及完整raw，不改时间、不造新fresh。真实snapshot读取延迟2399.0581669807434ms，仍在本次实际登录窗口内；原1秒门无协议依据，不能阻断合法已捕获状态。原report failed、login/select/logout零业务、normalclose865原件保持。

下一实际门停止于`Active nonvital field changed`。该比较的确定差异是543 active0 budget：862由袋0转换保留的派生view为3，864新的完整active67为0；旧origin地址1:0，新origin0:0。没有为此改预算/删字段或继续放门。原14stats仅HP13096→13106、MP221→231，maxHP65535/maxMP295不变；三3709时效35046→35044。原包及逐byte差异见actual864-difference.json。

不能据此声称全部其它守卫已通过：本次在budget比较处停止，后续原120B61及全资产比较未放行。该字段需root另按已证原存储域序列化规则判断；本任务不自行扩大允许字段、不追加新时限、不登录/重放召唤。

actual864-result.json保存真实输入SHA、两实际区间、时钟、next源码及原拒绝stack；actual864-01.log保留原结果。report SHA8af1c79b877eb9da6c3ade9f4ce30633251393fc34f7f1b0b05afe8d4ff2f751，raw SHA4c4d6d0307165317c98fa50a059149aa46146f2663d97d5c548709e6b9a4f759。完成停止。
