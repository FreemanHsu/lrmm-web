"""Orthogonal neighbors in a 256 by 256 movement grid."""

def neighbors(i):
    if i >= 256:
        yield i-256
    if i < 65280:
        yield i+256
    if i % 256:
        yield i-1
    if i % 256 != 255:
        yield i+1
