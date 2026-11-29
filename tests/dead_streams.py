"""A stream that cannot be written, as standard error is after a hangup."""

import errno
import io


class DeadStream(io.TextIOBase):
    """Every write fails with EIO. Given a descriptor, fileno() returns it,
    so the stream can be pointed at the null device, as a real one is;
    without one, fileno() refuses, so every line fails on its own."""

    def __init__(self, descriptor: int | None = None):
        self.descriptor = descriptor

    def writable(self):
        return True

    def write(self, text):
        raise OSError(errno.EIO, "Input/output error")

    def fileno(self):
        if self.descriptor is None:
            raise io.UnsupportedOperation("fileno")
        return self.descriptor
