"""Rank original map music against short clean system recordings, offline."""
from array import array
import argparse
import math
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('bgm', type=Path)
parser.add_argument('clips', nargs='+', type=Path)
args = parser.parse_args()


def envelope(path):
    pcm = array('h')
    pcm.frombytes(subprocess.check_output(['ffmpeg','-loglevel','error','-i',path,
                                           '-ac','1','-ar','4000','-f','s16le','-']))
    if sys.byteorder == 'big':
        pcm.byteswap()
    # 20 ms mean absolute amplitude, log scale, no peak normalisation.
    return [math.log1p(sum(map(abs, pcm[i:i+80]))/80) for i in range(0,len(pcm)-79,80)]


def match(signal, sample):
    n = len(sample)
    mean = sum(sample)/n
    weights = [v-mean for v in sample]
    norm = math.sqrt(sum(x*x for x in weights))
    if n < 50 or norm < 1e-6:
        raise ValueError('need at least 1 second of nonconstant audio')
    # Compare each full window. Wraparound, rate drift and overlapping effects are not modelled.
    total = sum(signal[:n])
    energy = sum(x*x for x in signal[:n])
    best = (-1,0)
    for i in range(len(signal)-n+1):
        if i:
            a,b = signal[i-1],signal[i+n-1]
            total += b-a
            energy += b*b-a*a
        variance = energy-total*total/n
        if variance > 1e-6:
            score = sum(map(float.__mul__, weights, signal[i:i+n])) / (norm*math.sqrt(variance))
            best = max(best,(score,i))
    return best


samples = [(p.name, envelope(p)) for p in args.clips]
result = {name:[] for name, _ in samples}
for track in sorted(args.bgm.glob('*.mp3')):
    signal = envelope(track)
    for name, sample in samples:
        score, block = match(signal,sample)
        result[name].append((score,track.name,block))
print('clip\tfile\tstart_s\tr\tcandidates')
for name, ranks in result.items():
    for r,file,i in sorted(ranks, reverse=True)[:3]:
        print(f'{name}\t{file}\t{i/50:.2f}\t{r:.4f}\t{len(ranks)}')
