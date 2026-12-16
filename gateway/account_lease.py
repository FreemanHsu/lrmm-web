"""Process leases shared by the local user's 1707 checkouts (POSIX)."""
import fcntl
import hashlib
import os
import stat
from contextlib import contextmanager, ExitStack
from pathlib import Path


@contextmanager
def exclusive_gateway(user, runtime, *, directory=None):
    # Independent of cwd, TMPDIR, credentials path, HTTP port and LRMM_RUNTIME.
    directory = directory or Path('/tmp') / f'lrmm-1707-{os.getuid()}'
    directory.mkdir(mode=0o700, exist_ok=True)
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise PermissionError('Unsafe gateway lease directory')
    runtime.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = hashlib.sha256(user.decode('gb18030').strip().casefold().encode()).hexdigest()
    with ExitStack() as stack:
        for path in (directory / (key + '.lock'), runtime / '.gateway.lock'):
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
            stack.callback(os.close, fd)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError('1707 account or runtime already in use') from None
        # Never unlink a lock. Another process may already have opened its inode.
        yield
