"""R21: RGB-only packet builder for public RBO development/holdout material.
No independent blinding: a custodian must separate archive/private receipt from observers.
Public source: Martin-Martin, Eppner, Brock, Zenodo 1036660, CC BY 4.0.
"""
import argparse
import collections
import hashlib
import io
import json
import re
import struct
import tarfile
import tempfile
import zlib
from decimal import Decimal
from pathlib import Path

SIG = b"\x89PNG\r\n\x1a\n"
MAX_FRAME = 8 * 1024 * 1024
MAX_FRAMES = 3000
MAX_ARCHIVE = 1024 * 1024 * 1024
TEXT = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}
PATTERN = re.compile(r"(laptop\d{2}_o)/camera_rgb/(\d{6})-(\d+\.\d{3})\.png")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def file_sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def chunk(k, b):
    return struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k+b))

def sanitize(b):
    require(len(b) <= MAX_FRAME and b.startswith(SIG), "bad PNG")
    p, header, data, removed, ended, closed = 8, None, [], [], False, False
    while p < len(b):
        require(p+12 <= len(b), "truncated chunk")
        n, k = struct.unpack_from(">I4s", b, p)
        require(p+12+n <= len(b), "truncated data")
        payload = b[p+8:p+8+n]
        require(zlib.crc32(k+payload) == struct.unpack_from(">I", b, p+8+n)[0], "CRC")
        p += n+12
        if k == b"IHDR":
            require(header is None and p == 33 and n == 13, "header order")
            w,h,depth,color,comp,filt,interlace = struct.unpack(">IIBBBBB", payload)
            require((w,h,depth,color,comp,filt,interlace)==(640,480,8,2,0,0,0), "unsupported RGB format")
            header = payload
        elif k == b"IDAT":
            require(header is not None and not closed, "IDAT order")
            data.append(payload)
        elif k == b"IEND":
            require(n == 0 and data and p == len(b), "bad end or trailing data")
            ended = True
            break
        elif k in TEXT:
            require(header is not None, "metadata before header")
            closed = closed or bool(data)
            removed.append(k.decode("ascii"))
        else:
            raise ValueError("unsupported PNG chunk")
    require(ended and header is not None, "missing IEND")
    # Validate bounded decoded stream, reject extra streams/trailing data.
    # Canonical single IDAT and recompression remove original chunk boundaries
    # and compression encoding, but retain scanline filters and pixel content.
    expected = 480*(1+640*3)
    d = zlib.decompressobj()
    raw = d.decompress(b"".join(data), expected+1)
    require(len(raw)==expected and d.eof and not d.unused_data and not d.unconsumed_tail, "bad image stream")
    require(all(raw[i] <= 4 for i in range(0, expected, 1921)), "bad filter")
    clean = SIG+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(raw, 6))+chunk(b"IEND",b"")
    return clean, removed, sha(raw)

def dump(p, x):
    with p.open("x", encoding="utf-8") as f:
        json.dump(x, f, indent=2, allow_nan=False)
        f.write("\n")

def build(archive, expected_sha, root):
    require(archive.stat().st_size <= MAX_ARCHIVE, "archive too large")
    require(file_sha(archive)==expected_sha, "archive digest")
    root.mkdir(mode=0o700)  # fail if exists; incomplete roots must not be used
    packet = root/"packet"
    packet.mkdir(mode=0o700)
    frames, skipped = {}, collections.Counter()
    with tarfile.open(archive, "r|gz") as t:
        for m in t:
            match = PATTERN.fullmatch(m.name)
            if not match:
                skipped["non_rgb_member"] += 1
                continue
            require(m.isfile() and m.size <= MAX_FRAME, "nonregular/oversize frame")
            seq, number, stamp = match.groups()
            i = int(number)
            require(i not in frames and len(frames)<MAX_FRAMES, "duplicate/too many frames")
            raw = t.extractfile(m).read()
            clean, removed, stream_sha = sanitize(raw)
            name = f"frame_{i:06d}.png"
            with (packet/name).open("xb") as f:
                f.write(clean)
            frames[i] = dict(seq=seq, original=m.name, stamp=stamp, file=name,
                             source_sha256=sha(raw), packet_sha256=sha(clean),
                             scanline_sha256=stream_sha, removed=removed)
    rows = [frames[i] for i in sorted(frames)]
    require(len(rows)>1 and list(sorted(frames))==list(range(len(rows))), "frame sequence")
    require(len({r["seq"] for r in rows})==1, "mixed sequences")
    ms = [int(Decimal(r["stamp"])*1000) for r in rows]
    require(all(0<b-a<=50 for a,b in zip(ms,ms[1:])), "timestamp gap/order")
    index = {"schema":1,"frames":[{"file":r["file"],"elapsed_ms":m-ms[0]} for r,m in zip(rows,ms)]}
    dump(packet/"index.json", index)
    dump(root/"private_receipt.json", {"archive_sha256":expected_sha,"frames":rows,
          "index_sha256":file_sha(packet/"index.json"),"skipped":dict(skipped)})
    result = audit(root)
    dump(root/"complete.json",result)
    return result

def audit(root):
    packet = root/"packet"
    receipt = json.loads((root/"private_receipt.json").read_text())
    idx = json.loads((packet/"index.json").read_text())
    rows = receipt["frames"]
    require(file_sha(packet/"index.json")==receipt["index_sha256"], "index digest")
    require(set(p.name for p in packet.iterdir())=={"index.json"}|{r["file"] for r in rows}, "unexpected file")
    require(set(idx)=={"schema","frames"} and idx["schema"]==1 and len(idx["frames"])==len(rows),"index schema")
    origin = int(Decimal(rows[0]["stamp"])*1000)
    for i,(r,item) in enumerate(zip(rows,idx["frames"])):
        require(item=={"file":f"frame_{i:06d}.png","elapsed_ms":int(Decimal(r["stamp"])*1000)-origin}
                and item["file"]==r["file"], "index row")
        p=packet/r["file"]
        require(p.is_file() and not p.is_symlink(),"not regular packet file")
        raw=p.read_bytes()
        clean,removed,stream_sha=sanitize(raw)
        require(not removed and clean==raw and sha(raw)==r["packet_sha256"]
                and stream_sha==r["scanline_sha256"],"packet digest or metadata")
    return {"frames":len(rows),"verified_frames":len(rows),"elapsed_ms":idx["frames"][-1]["elapsed_ms"],
            "packet_files":len(rows)+1,"excluded_members":receipt["skipped"]["non_rgb_member"],
            "removed_metadata_chunks":sum(len(r["removed"]) for r in rows),
            "packet_bytes":sum(p.stat().st_size for p in packet.iterdir()),
            "scope":"RGB-only transport qualification, not independent blinding or perception accuracy"}

def selftest():
    h=struct.pack(">IIBBBBB",640,480,8,2,0,0,0)
    raw=b"\0"*(480*1921)
    head=SIG+chunk(b"IHDR",h)
    tail=chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")
    plain=head+tail
    clean,removed,s= sanitize(head+chunk(b"tEXt",b"answer\0SECRET")+tail)
    require(clean==sanitize(plain)[0] and removed==["tEXt"] and s==sha(raw),"metadata strip")
    bad=[plain+b"SECRET",plain[:-1],head+chunk(b"tRNS",b"bad")+tail,
         head+chunk(b"IDAT",zlib.compress(raw)+b"SECRET")+chunk(b"IEND",b""),
         plain[:35]+bytes([plain[35]^1])+plain[36:]]
    for x in bad:
        try: sanitize(x)
        except ValueError: pass
        else: raise AssertionError("bad PNG accepted")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d); a=p/"fixture.tar.gz"
        with tarfile.open(a,"w:gz") as t:
            for name,b in [("laptop01_o/camera_rgb/000001-123.033.png",plain),
                           ("laptop01_o/joint_states.csv",b"SECRET"),
                           ("../../SECRET.txt",b"SECRET"),
                           ("laptop01_o/camera_rgb/000000-123.000.png",plain)]:
                m=tarfile.TarInfo(name); m.size=len(b); t.addfile(m,io.BytesIO(b))
        r=build(a,file_sha(a),p/"out")
        require(r["frames"]==2 and r["excluded_members"]==2 and r["elapsed_ms"]==33,"fixture")
        (p/"out/packet/extra.csv").write_text("SECRET")
        try: audit(p/"out")
        except ValueError: pass
        else: raise AssertionError("unexpected file accepted")
    return {"metadata_strip":1,"bad_png_rejected":5,"archive_isolation":1,"unexpected_file_rejected":1}

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["build","audit","selftest"])
    a.add_argument("--archive",type=Path); a.add_argument("--sha256"); a.add_argument("--root",type=Path)
    x=a.parse_args()
    print(json.dumps({"build":lambda:build(x.archive,x.sha256,x.root),
                      "audit":lambda:audit(x.root),"selftest":selftest}[x.mode](),indent=2))
