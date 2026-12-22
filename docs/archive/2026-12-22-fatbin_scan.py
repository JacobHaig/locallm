"""List the CUDA code a Windows binary carries: every fatbin entry's kind (ELF = SASS for one sm, PTX = JIT-able code for
a virtual arch), its arch, and for PTX its ISA version. Reads local files or members of a remote zip (HTTP Range
requests, nothing written to disk). Never runs the binary.

  python -I fatbin_scan.py file.dll [...]
  python -I fatbin_scan.py https://.../archive.zip [member-suffix ...]   # default: .dll and .exe members
"""
import collections
import io
import re
import struct
import sys
import urllib.request
import zipfile

MAGIC = b"\x50\xed\x55\xba"  # fatbin container, little endian 0xBA55ED50
KIND = {1: "PTX", 2: "ELF"}


class Scan:
    def __init__(self):
        self.buf, self.skip, self.rem = bytearray(), 0, 0
        self.entries, self.containers, self.ptx_versions = collections.Counter(), 0, collections.Counter()

    def feed(self, data):
        self.buf += data
        while True:
            if self.skip:
                k = min(self.skip, len(self.buf))
                del self.buf[:k]
                self.skip -= k
                if self.skip:
                    return
            if self.rem > 0:
                if len(self.buf) < 64:
                    return
                kind, _, hsize, psize = struct.unpack_from("<HHIQ", self.buf, 0)
                if kind not in KIND or not 64 <= hsize <= 4096 or psize > self.rem:
                    self.rem = 0  # not an entry: look for the next container
                    continue
                minor, major, arch = struct.unpack_from("<HHI", self.buf, 24)
                flags = struct.unpack_from("<Q", self.buf, 40)[0]
                if kind == 1 and len(self.buf) < hsize + 256 and len(self.buf) < hsize + psize:
                    return  # wait for the start of the PTX text
                text = bytes(self.buf[hsize:hsize + 256])
                m = re.search(rb"\.version\s+(\d+\.\d+)", text)
                self.entries[(KIND[kind], arch, f"{major}.{minor}", hex(flags))] += 1
                if kind == 1:
                    self.ptx_versions[m.group(1).decode() if m else "compressed"] += 1
                self.skip, self.rem = hsize + psize, self.rem - hsize - psize
                continue
            i = self.buf.find(MAGIC)
            if i < 0:
                del self.buf[:max(0, len(self.buf) - 3)]
                return
            if len(self.buf) < i + 16:
                del self.buf[:i]
                return
            ver, hs, fs = struct.unpack_from("<HHQ", self.buf, i + 4)
            if ver != 1 or hs != 16 or not 0 < fs < 1 << 32:
                del self.buf[:i + 1]
                continue
            self.containers += 1
            del self.buf[:i + 16]
            self.rem = fs

    def report(self, name):
        print(f"{name}: {self.containers} fatbin containers")
        for (kind, arch, ver, flags), n in sorted(self.entries.items()):
            print(f"  {kind} sm_{arch} (header version {ver}, flags {flags}): {n}")
        if self.ptx_versions:
            print("  PTX .version lines:", dict(self.ptx_versions))


class HttpFile(io.RawIOBase):
    BLOCK = 16 << 20

    def __init__(self, url):
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-0"}))
        self.url, self.size = r.geturl(), int(r.headers["Content-Range"].rsplit("/", 1)[1])
        r.read()
        self.pos, self.start, self.data = 0, 0, b""

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = (off, self.pos + off, self.size + off)[whence]
        return self.pos

    def read(self, n=-1):
        n = self.size - self.pos if n is None or n < 0 else min(n, self.size - self.pos)
        out = bytearray()
        while n > 0:
            if not self.start <= self.pos < self.start + len(self.data):
                end = min(self.size, self.pos + self.BLOCK) - 1
                req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
                self.start, self.data = self.pos, urllib.request.urlopen(req).read()
            k = min(n, self.start + len(self.data) - self.pos)
            out += self.data[self.pos - self.start:self.pos - self.start + k]
            self.pos += k
            n -= k
        return bytes(out)


def scan_stream(name, f):
    s = Scan()
    while chunk := f.read(4 << 20):
        s.feed(chunk)
    s.report(name)


def main(args):
    if args[0].startswith("https://"):
        z = zipfile.ZipFile(HttpFile(args[0]))
        suffixes = tuple(args[1:]) or (".dll", ".exe")
        for info in z.infolist():
            print(f"{info.file_size:>12} {info.compress_size:>12} {info.filename}")
        for info in z.infolist():
            if info.filename.lower().endswith(suffixes):
                with z.open(info) as f:
                    scan_stream(info.filename, f)
    else:
        for path in args:
            with open(path, "rb") as f:
                scan_stream(path, f)


if __name__ == "__main__":
    main(sys.argv[1:])
