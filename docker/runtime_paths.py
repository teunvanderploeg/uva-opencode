"""Separate immutable packaged resources from private per-user login state."""
import errno
import os
import sys
from contextlib import contextmanager
from pathlib import Path

FROZEN = bool(getattr(sys, 'frozen', False))
ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
APP = Path(sys.executable).resolve().parent if FROZEN else ROOT
if FROZEN:
    if sys.platform == 'win32':
        STATE = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData/Local')) / 'UvAOpenCode'
    elif sys.platform == 'darwin':
        STATE = Path.home() / 'Library/Application Support/UvAOpenCode'
    else:
        STATE = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share')) / 'uva-opencode'
else:
    STATE = Path(os.environ['UVA_STATE_DIR']) if os.environ.get('UVA_STATE_DIR') else ROOT / '.runtime'
BROWSERS = APP / 'browsers' if FROZEN else STATE / 'browsers'

@contextmanager
def file_lock(path, *, blocking=True):
    with path.open('a+b') as handle:
        try:
            if os.name == 'nt':
                import msvcrt
                if path.stat().st_size == 0:
                    handle.write(b'0')
                    handle.flush()
                handle.seek(0)
                mode = msvcrt.LK_LOCK if blocking else msvcrt.LK_NBLCK
                msvcrt.locking(handle.fileno(), mode, 1)
            else:
                import fcntl
                flags = fcntl.LOCK_EX if blocking else fcntl.LOCK_EX | fcntl.LOCK_NB
                fcntl.flock(handle, flags)
        except OSError as error:
            if not blocking and error.errno in (errno.EACCES, errno.EAGAIN):
                raise RuntimeError('Another bridge is using the mounted browser profile.') from None
            raise
        yield
