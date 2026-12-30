"""Locks on the step folders, so that two runs do not write the same results or read results being rewritten.

A step holds its own folder alone (exclusive) and the folders of the steps before it together with others (shared): two
checkerboards of different size run at the same time, swant cc does not start while a swant disp reads its results.
The lock is that of the operating system on the open log.txt of the folder (flock(2)): it ends with the process, also one
that was killed, and leaves no file behind that would have to be removed by hand.  Worker processes inherit the open
file and with it the lock; they end with the main process (swant.resources), so that no run starts beside them.
swant figures reads the results of a step, together with others, and holds its params.yaml alone against a second one.
"""

import fcntl
import os


def acquire(fh, exclusive):
    """Lock the open file fh, without waiting -> whether it could be.  A file system without locks (some network file
    systems) raises OSError."""
    try:
        fcntl.flock(fh, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def holders(path):
    """The processes that hold a lock on path, as "swant disp -c my.yaml (PID 123)", "" for none on this computer
    (/proc/locks lists its locks by process and inode). Without /proc, probe the lock; the holder PID is unknown."""
    if not os.path.exists(path):
        return ""
    inode, out = str(os.stat(path).st_ino), []
    try:
        with open("/proc/locks") as fh:
            locks = [line.split() for line in fh]
    except OSError:
        # macOS has flock but no /proc. Test for either a shared or exclusive
        # holder with a separate open file, releasing the probe when it closes.
        try:
            with open(path) as fh:
                return "" if acquire(fh, exclusive=True) else "another process (holder PID unavailable)"
        except OSError:
            return ""
    for q in locks:
        if q[1] == "FLOCK" and q[5].split(":")[-1] == inode:
            try:
                with open("/proc/%s/cmdline" % q[4]) as fh:
                    command = " ".join(fh.read().replace("\0", " ").split())
            except OSError:  # it has ended, and its worker processes are about to
                command = "a run that was stopped"
            out.append("%s (PID %s)" % (command, q[4]))
    return ", ".join(out)
