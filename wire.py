"""Count HTTP response octets after TLS, including headers and chunk framing."""
import io

class WireStream:
    def __init__(self, stream):
        self.stream = stream
        self.size = 0

    def makefile(self, mode):
        parent = self
        class Reader(io.RawIOBase):
            def readable(self):
                return True
            def readinto(self, buffer):
                count = parent.stream.recv_into(buffer)
                parent.size += count
                return count
        return io.BufferedReader(Reader())
