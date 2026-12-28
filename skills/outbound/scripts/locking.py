"""OS locks close on crash. Do not hold a SQLite transaction over network I/O."""

import os
from contextlib import contextmanager


@contextmanager
def single_writer(db, job):
    path = db.execute("PRAGMA database_list").fetchone()[2]
    with open(path + "." + job + ".lock", "a+b") as f:
        try:
            if os.name == "nt":
                import msvcrt

                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("another coordinator is running " + job) from exc
        yield
