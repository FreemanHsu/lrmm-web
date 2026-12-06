# T006 · 事件恢复与经济请求隔离独立复核

状态：**交付待验收**。2026-12-06，主仓库 `b7480d04103461ed7b73508bd98a40ea9f8d67c4` 加主 agent 未提交 T005 集成。仅审查 `gateway/bridge.py`、`gateway/standalone.py`、`web/live-connection.js`；为核验异步提交边界补读 `web/world-player.js` 的 hydrateLive/switchMap 及客户端 send，不扩展为系统审计。

已读 CURRENT、CONTRACTS、T004、T005。没有登录、HTTP 实服请求、操作角色、重启网关、改配置或生成缓存。离线脚本位于 `/tmp`，报告保留关键复现；Python 关闭 bytecode，Bridge 用 `__new__` 避免初始化运行目录，日志仅写临时目录。只交付本报告与 T006 任务记录。

## 结论

共确认三个缺陷，均有可控离线复现。R1/R2/R3 主 agent 已在本次审查中修正，独立复测通过。T004 的关闭哨兵与 HTTP 结束本身有效，但不能单凭服务端测试声称浏览器必然完成重建。没有做真实浏览器 EventSource 或实服验证。

## R1 · P1：断流后的旧异步同步恢复 ready（已修，离线复测通过）

初始位置：`web/live-connection.js:19–21,31–37`，SHA256 `5d5efcf320fcf1527dd288c2b9b707f55f201aa7e2d62854b0975de648043467`。

条件：onopen 已获得 ready 快照，onState 等待地图图片；期间 SSE 断开触发 onerror，再让 onState 完成。onerror 只清 ready/buffer，不更新 generation，旧 sync 继续将 ready 置 true，旧 onopen 也继续置 initialized=true。无需另一次 onopen 即可恢复操作入口；如果 SSE 长期断开，页面可能停留在旧背包/实体而声称在线。等待 `/api/state` 响应期间断流也受同一缺陷影响。

最小修法：SSE 每次 onopen/onerror 更新独立 revision；同步、排队事件及异步渲染都捕获并校验 generation+revision，提交 ready、地图或世界前再检查。只在 sync 返回后校验不够，因为 onState 已可能写入视图。

修后检查：`live-connection.js:10–21,30–46` 增加 valid；`world-player.js` 的 switchMap 图片加载后、hydrateLive await 后也检查 valid。同样复现现在 ready 保持 false。此结论针对旧异步结果复活，不表示失败重试已覆盖（见 R3）。

## R2 · P1：等待 request_lock 的旧经济请求可越过 epoch（已修，离线复测通过）

初始位置：`gateway/standalone.py:280–285` 外层 epoch 检查，`245–247` move_inventory 取锁，`284–285` pickup 取锁。初始文件 SHA256 `b2411d25e02e59c8fcd5f7a2243d7a03bf4338a73ffc9a4cac1b5abd98c3b81c`。

条件：请求携带 epoch=1，通过 api_post 检查，但 request_lock 被另一条等待 send/drain 的请求占用；期间会话/地图换代至 epoch=2 并重新 ready；释放锁。pickup 会按新世界同编号 drop_id 发送；背包操作若源槽完整快照和目标空槽条件恰好相同也能发送。单靠 expected 不构成跨代隔离。

复现直接编译实际 api_post AST，人工控制锁和换代，替身 client 仅记录字节。结果为 epoch=1 的请求在 epoch=2 发送 `810700`，返回 sent=true。此复现证明检查顺序问题，并未声称实服已发生该时序。

最小修法：每个等待锁的入口取锁后重新检查请求 epoch，再读取世界/发包。send_move 同样传入 epoch 并锁内检查。修后 `standalone.py:207,248,284,288` 实现该约束；相同复现得到 ValueError、发包次数0。背包/移动分支已静态确认同样加门，实际离线强制时序运行的是 pickup 分支。

## R3 · P2：全量同步一次失败后，活跃 SSE 永久只缓冲（已修，离线复测通过）

位置：R1修后、R3修前 `web/live-connection.js:24,31–42`（SHA256 `473c88d8e0a19332dd62d55b2f57d0aeb8779003eef0f65a97ac45b6ae1fd080`）。onopen 的 `/api/state` 失败或 sync 抛错，enqueue.catch 只报 failed；initialized 保持 false，source 未关闭，也没有重新取快照。SSE 若继续健康，后续包括 snapshot 在内的有效事件都只加入 buffer，不再尝试恢复，且缓冲可持续增长。

离线条件：让 config 成功，onopen 后第一次 `/api/state` 抛 temporary state fetch failure；随后发送 id=11 的有效 ready snapshot。结果 ready=false、lastId=0，快照未被处理。用户手工重新连接可能恢复，但自动恢复链未闭合。

最小修法：同一 generation/revision 下对全量同步执行有限退避重试，或关闭并重新创建纯 SSE 传输；重试开始/提交时继续检查有效性。不能通过盲目重发经济请求恢复。失败路径也须防止 buffer 无限增长；过期任务的错误不应覆盖当前连接状态。

修后：`live-connection.js:32–55` 提取 openEvents，在有效同步失败时关闭流、清空缓冲，以250ms起的退避重建纯SSE，最多初次加5次重试；close取消定时器。独立替身定时器复测：第一次失败关闭旧流，下一次成功恢复ready；login仅调用一次；连续失败在6次后停止且流已关闭。未对未返回的挂起fetch做超时试验。

## T004 检查与未发现问题的边界

- `bridge.py:20–27` 在队列满时移除慢监听者、清空积压并放 None；`:118–122,139–142` 读到 None 会退出并 close writer，流循环 drain 有10秒上限。离线真实方法配替身 writer 证明：513条事件触发关闭、无后续 keepalive，健康监听者收到全部513条。
- 成功的 onopen 同步会设置 snapshot 水位，丢弃 id≤last_event_id 的事件、消费较新事件。离线输入 id9/id11、快照水位10，确认只消费11。未发现该正常路径的丢事件问题。
- SSE 重连本身不调用 login 或重新发送经济请求。经济状态来自服务器更新；inventory_move 未确认时，背包移动与拾取相互阻止；相同 request_id 返回已记录状态；不明确背包结果触发重新认证同步，未看到盲目重发分支。上述为本次代码阅读边界，不代替协议与实服资产验收。
- 不把替身 close 当真实浏览器重连验证。未测 OS socket 背压、浏览器 EventSource 定时、地图图像网络失败、运行中旧网关或真实经济结果。初始响应头 drain（bridge.py:115）没有循环 drain 的 timeout，未构造自然可达的慢首包阻塞，因此不单列确定缺陷。

## 关键复现

在仓库根执行；以下 JS 是**初始缺陷**断言，R1 修后应把第一个 ready=true 断言改为 false。R3同样是修前结果；最终修法须用下方重试脚本验证。替身不访问网络。

```javascript
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const context={window:{},performance,fetch(){throw Error('unexpected network')},EventSource:class {constructor(){context.source=this}close(){}}};
vm.runInNewContext(fs.readFileSync('web/live-connection.js','utf8'),context);
const tick=()=>new Promise(r=>setImmediate(r));
const state={mode:'standalone',epoch:1,ready:true,phase:'online',metrics:[],latest:[],world:{clock:{server_tick:1}},last_event_id:10};
async function connection(onState){let events=[];const c=new context.window.LiveConnection(onState,()=>{},()=>{},e=>events.push(e));c.get=async p=>p==='/api/config'?{mode:'legacy'}:structuredClone(state);await c.connect();return {c,source:context.source,events}}
(async()=>{
 let finish;const a=await connection(()=>new Promise(r=>finish=r));a.source.onopen();await tick();a.source.onerror();assert.equal(a.c.ready,false);finish();await a.c.queue;assert.equal(a.c.ready,true);console.log('R1: ready became true after onerror, without another onopen');
 const b=await connection(async()=>{});b.c.get=async()=>{throw Error('temporary state fetch failure')};b.source.onopen();await b.c.queue;b.source.onmessage({data:JSON.stringify({id:11,type:'snapshot',epoch:1,state})});await b.c.queue;assert.equal(b.c.ready,false);assert.equal(b.c.lastId,0);console.log('R3: state fetch failed; later valid snapshot remains buffered, ready=false');
 const c=await connection(async()=>{});c.source.onopen();c.source.onmessage({data:JSON.stringify({id:9,type:'inventory_delta',epoch:1})});c.source.onmessage({data:JSON.stringify({id:11,type:'inventory_delta',epoch:1})});await c.c.queue;assert.equal(c.c.ready,true);assert.equal(c.events.filter(e=>e.type==='inventory_delta').length,1);assert.equal(c.c.lastId,11);console.log('CONTROL: successful snapshot deduplicates id<=watermark and drains newer event');
})().catch(e=>{console.error(e);process.exitCode=1});
```

锁竞态复现（初始预期发送，修后预期 ValueError 且 sent 为空）：

```python
import ast, asyncio, struct
from pathlib import Path
# Compile only the real API method: no imports/settings/init, disk writes or sockets.
source=ast.parse(Path('gateway/standalone.py').read_text())
cls=next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name=='StandaloneBridge')
method=next(n for n in cls.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='api_post')
ns={'struct':struct,'now':lambda:0,'asyncio':asyncio,'ProtocolError':type('ProtocolError',(Exception,),{})}
exec(compile(ast.Module(body=[method],type_ignores=[]),'gateway/standalone.py','exec'),ns)
class Harness:
    api_post=ns['api_post']
    def emit(self,*a,**kw):pass
    def task(self,coro):coro.close()
async def main():
    h=Harness();h.epoch=1;h.request_lock=asyncio.Lock();h.ready=True;h.inventory_move=None
    h.world={'drops':{'7':{'kind':0}},'pickup_pending':{}}
    sent=[]
    class Client:
        async def send(self,payload):sent.append((h.epoch,payload.hex()))
    h.client=Client()
    await h.request_lock.acquire()
    request=asyncio.create_task(h.api_post('/api/pickup',{'epoch':1,'drop_id':7}))
    await asyncio.sleep(0)
    assert not request.done()
    # Model map/session replacement while request waits, then release the lock.
    h.epoch=2;h.world={'drops':{'7':{'kind':0}},'pickup_pending':{}}
    h.request_lock.release()
    result=await request
    assert sent==[(2,'810700')]
    print('R2: epoch=1 request sent pickup in epoch=2:',sent,result)
asyncio.run(main())
```

T004 正常路径复现（`PYTHONDONTWRITEBYTECODE=1 python3 /tmp/t006-stream-review.py`）：

```python
import asyncio, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path('gateway').resolve()))
from bridge import Bridge, HTTP_PORT
async def main():
    with tempfile.TemporaryDirectory() as tmp:
        b=Bridge.__new__(Bridge);b.serial=0;b.events=[];b.listeners=set();b.log=Path(tmp)/'events.ndjson'
        healthy=asyncio.Queue(maxsize=1024);b.listeners.add(healthy)
        reader=asyncio.StreamReader();reader.feed_data(f'GET /api/events HTTP/1.1\r\nHost: 127.0.0.1:{HTTP_PORT}\r\n\r\n'.encode());reader.feed_eof()
        class Writer:
            closed=False;drains=0;data=b''
            def write(self,data):self.data+=data
            async def drain(self):
                self.drains+=1
                if self.drains==1:
                    for n in range(513):b.emit('inventory_delta',slot=n%80)
            def close(self):self.closed=True
        w=Writer();await asyncio.wait_for(b.http(reader,w),1)
        assert w.closed and b.listeners=={healthy} and healthy.qsize()==513
        assert b'data:' not in w.data and b'keepalive' not in w.data
        print('CONTROL: overflow closes HTTP writer, removes slow listener, delivers all 513 events to healthy listener')
asyncio.run(main())
```

实测输出：

```text
R1: ready became true after onerror, without another onopen
R2: epoch=1 request sent pickup in epoch=2: [(2, '810700')] {'sent': True}
R1 FIX: old hydration cannot restore ready after onerror
R2 FIX: stale epoch request rejected after lock; no send
R3: state fetch failed; later valid snapshot remains buffered, ready=false
CONTROL: successful snapshot deduplicates id<=watermark and drains newer event
CONTROL: overflow closes HTTP writer, removes slow listener, delivers all 513 events to healthy listener
```

## R3 修后关键复现

以下替身定时器立即执行退避回调，不模拟真实等待时长；不访问网络。

```javascript
const fs=require('fs'),vm=require('vm'),assert=require('assert');
let timer=null,sources=[],posts=0;
const context={window:{},performance,setTimeout(fn){timer=fn;return 1},clearTimeout(){timer=null},EventSource:class{constructor(){sources.push(this)}close(){this.closed=true}}};
vm.runInNewContext(fs.readFileSync('web/live-connection.js','utf8'),context);
const state={mode:'standalone',epoch:1,ready:true,phase:'online',metrics:[],latest:[],world:{clock:{server_tick:1}},last_event_id:10};
(async()=>{
const c=new context.window.LiveConnection(async()=>{},()=>{},()=>{});let fail=true;
c.get=async p=>{if(p==='/api/config')return{mode:'standalone'};if(fail)throw Error('temporary');return structuredClone(state)};c.post=async()=>{posts++;return{}};
await c.connect();sources.at(-1).onopen();await c.queue;assert(sources[0].closed);assert(timer);assert(!c.ready);
fail=false;const retry=timer;timer=null;retry();sources.at(-1).onopen();await c.queue;assert(c.ready);assert.equal(posts,1);console.log('R3 FIX: closes failed stream, retries snapshot, ready=true; login only once');
c.close();fail=true;await c.connect();let attempts=0;for(;;){sources.at(-1).onopen();await c.queue;attempts++;if(!timer)break;const run=timer;timer=null;run();assert(attempts<=6)}assert.equal(attempts,6);assert(!c.ready);assert(sources.at(-1).closed);console.log('R3 FIX: stops after 6 failed attempts; failed stream closed');
})().catch(e=>{console.error(e);process.exitCode=1});
```

结果：

```text
R3 FIX: closes failed stream, retries snapshot, ready=true; login only once
R3 FIX: stops after 6 failed attempts; failed stream closed
```

## 最终复核取样指纹

对应本次三项修法的离线复核。工作树正在集成，后续改动须另验。

- `gateway/bridge.py`：`9b4244b27929ec4adeaa1fe0f00f11283efef616d344932d108ba52204228840`
- `gateway/standalone.py`：`34ba19daaa233f5aefd8327f4f7b7c1b2b2276bd01d3428e4f3a303b29d2813c`
- `web/live-connection.js`：`6081fa435507e78fc7930bd5ed4e4c63e94b6442542ed84559c4ac073d32e890`
- `web/world-player.js`：`49d75d0fc36c311235883035872490006999791b0fe2ea10a4777dc49c781c5f`
