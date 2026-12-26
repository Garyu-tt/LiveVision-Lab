#!/usr/bin/env python3
"""Metadata-only, range-based audit of the official RoboTAP ZIP64 archive.

Fetches only the ZIP tail and central directory. It never downloads video/pickle
payloads, extracts files, unpickles data, or reads annotations.
"""
from __future__ import annotations
import json
import struct
import urllib.request

URL = "https://storage.googleapis.com/dm-tapnet/robotap/robotap.zip"
EXPECTED_LENGTH = 13_558_087_507

def ranged(start: int, end: int) -> bytes:
    req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}"})
    with urllib.request.urlopen(req, timeout=30) as response:
        data = response.read()
        if response.status != 206:
            raise RuntimeError(f"server ignored Range request: HTTP {response.status}")
        return data

def main() -> None:
    head = urllib.request.urlopen(urllib.request.Request(URL, method="HEAD"), timeout=30)
    length = int(head.headers["Content-Length"])
    if length != EXPECTED_LENGTH:
        raise RuntimeError(f"archive length changed: {length}")
    tail_start = max(0, length - 65_557)
    tail = ranged(tail_start, length - 1)
    loc = tail.rfind(b"PK\x06\x07")
    if loc < 0:
        raise RuntimeError("ZIP64 locator not found")
    locator = struct.unpack_from("<4sLQL", tail, loc)
    zip64_offset = locator[2]
    record = ranged(zip64_offset, zip64_offset + 55)
    z64 = struct.unpack_from("<4sQ2H2L4Q", record)
    count, cd_size, cd_offset = z64[7], z64[8], z64[9]
    central = ranged(cd_offset, cd_offset + cd_size - 1)
    entries = []
    pos = 0
    while pos + 46 <= len(central) and central[pos:pos+4] == b"PK\x01\x02":
        f = struct.unpack_from("<4s6H3L5H2L", central, pos)
        fn_len, extra_len, comment_len = f[10], f[11], f[12]
        name = central[pos+46:pos+46+fn_len].decode("utf-8", "replace")
        extra = central[pos+46+fn_len:pos+46+fn_len+extra_len]
        compressed, uncompressed = f[8], f[9]
        j = 0
        while j + 4 <= len(extra):
            tag, n = struct.unpack_from("<HH", extra, j)
            value = extra[j+4:j+4+n]
            if tag == 1:
                k = 0
                if uncompressed == 0xFFFFFFFF:
                    uncompressed = struct.unpack_from("<Q", value, k)[0]
                    k += 8
                if compressed == 0xFFFFFFFF:
                    compressed = struct.unpack_from("<Q", value, k)[0]
            j += 4 + n
        if not name.endswith("/"):
            entries.append({"name": name, "compressed_bytes": compressed,
                            "uncompressed_bytes": uncompressed})
        pos += 46 + fn_len + extra_len + comment_len
    if len(entries) != count:
        raise RuntimeError(f"central directory count mismatch: {len(entries)} != {count}")
    print(json.dumps({
        "url": URL, "archive_bytes": length, "zip64_entries": count,
        "central_directory_bytes": cd_size, "members": entries,
        "payload_compressed_bytes": sum(x["compressed_bytes"] for x in entries if x["name"].endswith(".pkl")),
        "payload_uncompressed_bytes": sum(x["uncompressed_bytes"] for x in entries if x["name"].endswith(".pkl")),
        "payload_downloaded": False, "extracted": False, "unpickled": False
    }, indent=2))

if __name__ == "__main__":
    main()
