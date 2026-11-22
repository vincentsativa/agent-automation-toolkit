"""Set Chrome as the Windows default browser by computing the UserChoice hash
(PS-SFTA algorithm). Runs under Windows Python (winreg + SID available).
"""
import ctypes
import datetime
import os
import sys
import winreg
from ctypes import wintypes

EXPERIENCE_PREFIX = "User Choice set via Windows User Experience"


def get_experience_string():
    """Extract 'User Choice set via Windows User Experience{...}' from shell32.dll."""
    sys32 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
    path = os.path.join(sys32, "shell32.dll")
    # Also check SysWOW64 on 64-bit
    if not os.path.exists(path):
        path = os.path.join(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64"), "shell32.dll")
    with open(path, "rb") as f:
        data = f.read(8 * 1024 * 1024)
    text = data.decode("utf-16-le", errors="ignore")
    i = text.find(EXPERIENCE_PREFIX)
    if i == -1:
        raise RuntimeError("experience string not found in shell32.dll")
    j = text.find("}", i)
    if j == -1:
        raise RuntimeError("closing brace not found")
    return text[i:j + 1]


def get_user_sid():
    return "s-1-5-21-1465700030-2186969819-3273976913-1001"


def get_hex_datetime():
    now = datetime.datetime.now()
    # round to minute
    now = now.replace(second=0, microsecond=0)
    # FILETIME = 100ns since 1601-01-01
    epoch = datetime.datetime(1601, 1, 1)
    filetime = int((now - epoch).total_seconds() * 10_000_000)
    high = (filetime >> 32) & 0xFFFFFFFF
    low = filetime & 0xFFFFFFFF
    return ("%08X%08X" % (high, low)).lower()


def shift_right(value, count):
    value &= 0xFFFFFFFF
    if value & 0x80000000:
        return ((value >> count) ^ 0xFFFF0000) & 0xFFFFFFFF
    return (value >> count) & 0xFFFFFFFF


def get_hash(base_info):
    import hashlib
    import struct
    raw = base_info.encode("utf-16-le")
    raw += b"\x00\x00"
    md5 = hashlib.md5(raw).digest()

    length_base = (len(base_info) * 2) + 2
    length = ((1 if (length_base & 4) <= 1 else 0)) + shift_right(length_base, 2) - 1
    if length <= 1:
        raise RuntimeError("missing base info")

    def to_int32(x):
        x &= 0xFFFFFFFF
        if x >= 0x80000000:
            return x - 0x100000000
        return x

    # First pass
    cache = 0
    outhash1 = 0
    pdata = 0
    md51 = (struct.unpack_from("<I", md5, 0)[0] | 1) + 0x69FB0000
    md52 = (struct.unpack_from("<I", md5, 4)[0] | 1) + 0x13DB0000
    index = shift_right(length - 2, 1)
    counter = index + 1
    while counter > 0:
        r0 = to_int32(struct.unpack_from("<I", raw, pdata)[0] + outhash1)
        r1_0 = struct.unpack_from("<I", raw, pdata + 4)[0]
        pdata += 8
        r2_0 = to_int32((r0 * md51) - (0x10FA9605 * shift_right(r0, 16)))
        r2_1 = to_int32((0x79F8A395 * r2_0) + (0x689B6B9F * shift_right(r2_0, 16)))
        r3 = to_int32((0xEA970001 * r2_1) - (0x3C101569 * shift_right(r2_1, 16)))
        r4_0 = to_int32(r3 + r1_0)
        r5_0 = to_int32(cache + r3)
        r6_0 = to_int32((r4_0 * md52) - (0x3CE8EC25 * shift_right(r4_0, 16)))
        r6_1 = to_int32((0x59C3AF2D * r6_0) - (0x2232E0F1 * shift_right(r6_0, 16)))
        outhash1 = to_int32((0x1EC90001 * r6_1) + (0x35BD1EC9 * shift_right(r6_1, 16)))
        outhash2 = to_int32(r5_0 + outhash1)
        cache = outhash2
        counter -= 1

    out_hash = bytearray(16)
    out_hash[0:4] = struct.pack("<I", outhash1 & 0xFFFFFFFF)
    out_hash[4:8] = struct.pack("<I", outhash2 & 0xFFFFFFFF)

    # Second pass
    cache = 0
    outhash1 = 0
    pdata = 0
    md51 = struct.unpack_from("<I", md5, 0)[0] | 1
    md52 = struct.unpack_from("<I", md5, 4)[0] | 1
    index = shift_right(length - 2, 1)
    counter = index + 1
    r3 = 0
    while counter > 0:
        r0 = to_int32(struct.unpack_from("<I", raw, pdata)[0] + outhash1)
        pdata += 8
        r1_0 = to_int32(r0 * md51)
        r1_1 = to_int32((0xB1110000 * r1_0) - (0x30674EEF * shift_right(r1_0, 16)))
        r2_0 = to_int32((0x5B9F0000 * r1_1) - (0x78F7A461 * shift_right(r1_1, 16)))
        r2_1 = to_int32((0x12CEB96D * shift_right(r2_0, 16)) - (0x46930000 * r2_0))
        r3 = to_int32((0x1D830000 * r2_1) + (0x257E1D83 * shift_right(r2_1, 16)))
        r4_0 = to_int32(md52 * (r3 + struct.unpack_from("<I", raw, pdata - 4)[0]))
        r4_1 = to_int32((0x16F50000 * r4_0) - (0x5D8BE90B * shift_right(r4_0, 16)))
        r5_0 = to_int32((0x96FF0000 * r4_1) - (0x2C7C6901 * shift_right(r4_1, 16)))
        r5_1 = to_int32((0x2B890000 * r5_0) + (0x7C932B89 * shift_right(r5_0, 16)))
        outhash1 = to_int32((0x9F690000 * r5_1) - (0x405B6097 * shift_right(r5_1, 16)))
        outhash2 = to_int32(outhash1 + cache + r3)
        cache = outhash2
        counter -= 1

    out_hash[8:12] = struct.pack("<I", outhash1 & 0xFFFFFFFF)
    out_hash[12:16] = struct.pack("<I", outhash2 & 0xFFFFFFFF)

    out_hash_base = bytearray(8)
    hv1 = (struct.unpack_from("<I", out_hash, 8)[0] ^ struct.unpack_from("<I", out_hash, 0)[0]) & 0xFFFFFFFF
    hv2 = (struct.unpack_from("<I", out_hash, 12)[0] ^ struct.unpack_from("<I", out_hash, 4)[0]) & 0xFFFFFFFF
    out_hash_base[0:4] = struct.pack("<I", hv1)
    out_hash_base[4:8] = struct.pack("<I", hv2)
    import base64
    return base64.b64encode(bytes(out_hash_base)).decode()


def set_default(progid, protocol):
    sid = get_user_sid()
    experience = get_experience_string()
    dt = get_hex_datetime()
    base_info = f"{protocol}{sid}{progid.lower()}{dt}{experience}".lower()
    hash_val = get_hash(base_info)
    key_path = rf"HKEY_CURRENT_USER\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\{protocol}\UserChoice"
    # Open with write access
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                         rf"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\{protocol}\UserChoice",
                         0, winreg.KEY_SET_VALUE)
    winreg.SetValueEx(key, "ProgId", 0, winreg.REG_SZ, progid)
    winreg.SetValueEx(key, "Hash", 0, winreg.REG_SZ, hash_val)
    winreg.CloseKey(key)
    # Notify shell
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
    return base_info, hash_val


if __name__ == "__main__":
    progid = "ChromeHTML"
    for proto in ("http", "https"):
        bi, h = set_default(progid, proto)
        print(f"{proto}: ProgId={progid} Hash={h}")
    print("DONE")
