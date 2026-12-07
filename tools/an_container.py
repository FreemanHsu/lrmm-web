"""Pure AN container boundaries, following 1707 loader 0x45ab5d..0x45ac19.

No I/O or pixel decoding. A marked frame's payload is NOT ordinary RGB555 RLE.
The native marker is sticky for the whole AN; mixed kinds are reported, not
declared safe to render. Strict EOF is our validation policy, not native behavior.
"""
import struct


class ANContainerError(ValueError):
    pass


def parse_an_container(data: bytes) -> dict:
    if not isinstance(data, bytes):
        raise TypeError('AN input must be bytes')
    pos = 0

    def read(fmt):
        nonlocal pos
        size = struct.calcsize(fmt)
        if pos + size > len(data):
            raise ANContainerError(f'truncated header at {pos}: need {size}')
        result = struct.unpack_from(fmt, data, pos)
        pos += size
        return result

    count, = read('<I')
    if count > (len(data) - 4) // 2:
        raise ANContainerError('frame count exceeds remaining container bytes')
    frames = []
    marked_seen = False
    for index in range(count):
        start = pos
        first, = read('<H')
        marked = first == 0x7531
        if marked:
            marked_seen = True
            first, = read('<H')
        frame = dict(index=index, offset=start, marked=marked,
                     native_marked_flag=marked_seen)
        if first == 0x7530:
            frame.update(kind='empty_marker', marker_hex='3075',
                         header_bytes=pos-start, payload_offset=pos, payload_bytes=0)
        else:
            y, width, height, size = read('<hHHI')
            x = first if first < 0x8000 else first - 0x10000
            if size > len(data) - pos:
                raise ANContainerError(f'payload exceeds file at frame {index}, offset {pos}, size {size}')
            frame.update(kind='marked' if marked else 'ordinary',
                         marker_hex='3175' if marked else None,
                         anchor=[x, y], dimensions=[width, height],
                         header_bytes=pos-start, payload_offset=pos, payload_bytes=size)
            pos += size
        frame['next_offset'] = pos
        frames.append(frame)
    if pos != len(data):
        raise ANContainerError(f'unexpected AN tail at {pos}: {len(data)-pos} bytes')
    nonempty_kinds = {f['kind'] for f in frames if f['kind'] != 'empty_marker'}
    return dict(frame_count=count, frames=frames, consumed_bytes=pos, tail_bytes=0,
                marked_seen=marked_seen, mixed_kinds=len(nonempty_kinds) > 1)
