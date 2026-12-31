import os
import shutil
from contextlib import suppress

StrPath = str | os.PathLike[str]


def _is_incomplete(src: StrPath, dst: StrPath) -> bool:
    try:
        return os.path.getsize(dst) < os.path.getsize(src)
    except OSError:
        return False


def copy_file(src: StrPath, dst: StrPath, *, follow_symlinks: bool = True) -> StrPath:
    """
    `shutil.copy2`, but it doesn't leave a truncated file at `dst` if copying fails,
    for example because the disk is full.

    A complete copy is kept, even if its metadata could not be copied.

    Can be used as the `copy_function` of `shutil.move` and `shutil.copytree`.
    """
    dst_existed = os.path.lexists(dst)
    try:
        return shutil.copy2(src, dst, follow_symlinks=follow_symlinks)
    except BaseException:
        if not dst_existed and _is_incomplete(src, dst):
            # the original error is more helpful than a failing cleanup
            with suppress(OSError):
                os.unlink(dst)
        raise
