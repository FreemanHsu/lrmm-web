"""Read-only ext3 reader scoped to snapshot static assets. Adapted from tools/research_hp_item.py."""
from pathlib import Path
from struct import unpack_from
import struct
from hashlib import sha256

IMAGE = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
DB = '/var/lib/mysql/S_Data/'
ZS = '/root/mm2/server/zs1/'
def digest(data):
    return sha256(data).hexdigest()


class RawExt:
    """Only plain ext partition snapshots; direct + single-indirect blocks."""
    def __init__(self, path):
        self.f = path.open('rb')
        s = self.read(1024, 1024)
        if self.num(s, 56, '<H') != 0xef53:
            raise ValueError('Expected raw ext partition snapshot')
        self.bs = 1024 << self.num(s, 24)
        self.gdt = (1 + self.num(s, 20)) * self.bs
        self.ipg, self.ins = self.num(s, 40), self.num(s, 88, '<H')

    @staticmethod
    def num(b, at, fmt='<I'):
        return struct.unpack_from(fmt, b, at)[0]

    def read(self, at, size):
        self.f.seek(at)
        b = self.f.read(size)
        if len(b) != size:
            raise ValueError('Short image read')
        return b

    def block(self, n):
        return self.read(n * self.bs, self.bs) if n else bytes(self.bs)

    def content(self, n):
        group, pos = divmod(n - 1, self.ipg)
        d = self.read(self.gdt + group * 32, 32)
        inode = self.read(self.num(d, 8) * self.bs + pos * self.ins, self.ins)
        size = self.num(inode, 4)
        if size > 4 * 1024 * 1024:
            raise ValueError('Scoped static file too large')
        blocks = struct.unpack_from('<15I', inode, 40)
        result = bytearray()
        for i in range((size + self.bs - 1) // self.bs):
            if i < 12:
                block = blocks[i]
            elif i - 12 < self.bs // 4:
                block = self.num(self.block(blocks[12]), 4 * (i - 12))
            else:
                raise ValueError('Unsupported double-indirect file')
            result.extend(self.block(block))
        return bytes(result[:size])

    def entries(self, inode):
        data, at = self.content(inode), 0
        while at < len(data):
            child, length, count, _ = unpack_from('<IHBB', data, at)
            if length < 8 or at + length > len(data):
                raise ValueError('Invalid directory record')
            if child:
                yield data[at+8:at+8+count].decode('utf8','replace'), child
            at += length

    def locate(self, path):
        if not path.startswith((DB, ZS+'map/', ZS+'myzone.cfg', ZS.replace('zs1','zs2')+'myzone.cfg')):
            raise ValueError(path)
        inode = 2
        for name in path.strip('/').split('/'):
            inode = dict(self.entries(inode))[name]
        return inode

    def names(self, path):
        return sorted(key for key, _ in self.entries(self.locate(path)) if key not in ('.','..'))

    def load(self, path):
        return self.content(self.locate(path))
