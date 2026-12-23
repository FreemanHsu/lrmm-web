"""Condense aggregate workload evidence without session or credential material."""
from pathlib import Path
import json
import sys

def pct(series):
    if not series.get('n'): return '–'
    return '/'.join(str(series.get(k,'–')) for k in ['p50','p95','p99'])

def write(reports, path):
    lines=['# 分级压测记录','',
        '每个场景时延按 p50/p95/p99 排列，时间为毫秒。世界步和两类存档单位为微秒。CPU 百分比为服务进程单核口径，RSS 为峰值 MiB。阶段结束快照与订阅的最大事件号差分普通端和慢端。空样本不作零值。','']
    for r in reports:
        h=r['resource']
        status=r.get('stopped') or r.get('stop') or ('世界步超限' if h['steps'].get('p95',0)>=50000 else '完成')
        lines.extend([f"## {r['simulated']} 人 · {r['layout']} · 每人 {r['pets_per_player']} 宠 · {status}",'',
        f"登录就绪 {r['observed']['ready']}。世界步 {pct(h['steps'])}，超时 {h['overruns']} 次。待存峰值 {h['pending_max']}，通道峰值 {h['channel_max']}/16，溢出 {h['overflow']}。CPU {pct(h['cpu'])}%，峰值 {h['cpu']['p100']}%，RSS 峰值 {h['rss']['p100']/1024:.1f} MiB。数据库锁等待并发峰值 {h['locks']['p100']}，等待中查询年龄峰值 {h['age']['p100']}ms。位置存档 {pct(h['checkpoints'])}，资产事务 {pct(h['commits'])}。",'',
        '|场景|秒|HTTP/s|失败/请求|HTTP|帧/s|正常帧年龄|慢帧年龄|末尾落差|世界步|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for p in [r['setup'],*(r.get('phases') or []),r['cleanup']]:
            times=p.get('service',{}).get('steps',{})
            lines.append(f"|{p['phase']}|{p['seconds']:.1f}|{p['requests_per_second']:.1f}|{p['fail']}/{p['requests']}|{pct(p['latency_ms'])}|{p['frames_per_second']:.1f}|{pct(p['frame_age_ms'])}|{pct(p['slow_age_ms'])}|{p['max_snapshot_gap']}/{p['slow_snapshot_gap']}|{pct(times)}|")
        lines.append('')
        for p in r.get('phases') or []:
            detail={**p['errors'],**p['counts']}
            if detail:lines.append('- '+p['phase']+' '+', '.join(f'{k}={n}' for k,n in sorted(detail.items())))
        lines.append('')
    path.write_text('\n'.join(lines).rstrip()+'\n')

if __name__=='__main__':
    write([json.loads(Path(p).read_text()) for p in sys.argv[1:]],Path(__file__).with_name('MEASUREMENTS.md'))
