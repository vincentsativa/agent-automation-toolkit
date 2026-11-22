#!/usr/bin/env python3
"""Resolve MX records and optionally probe mail hosts for SMTP reachability.

Pure stdlib: needs neither `dig` nor `dnspython`.

    python3 mx_lookup.py example.com                # MX records only
    python3 mx_lookup.py example.com --probe        # + port reachability on 25/587/465/2525
    python3 mx_lookup.py example.com --probe --ports 25,587
    python3 mx_lookup.py example.com --server 8.8.8.8

Exit codes: 0 ok (MX found), 1 no MX or NXDOMAIN, 2 query failed.
"""
import argparse
import random
import socket
import struct


def parse_name(data, i):
    """Decode a DNS name at offset i, following compression pointers."""
    labels = []
    while True:
        length = data[i]
        if length == 0:
            return ".".join(labels), i + 1
        if length & 0xC0 == 0xC0:
            ptr = ((length & 0x3F) << 8) | data[i + 1]
            sub, _ = parse_name(data, ptr)
            if sub:
                labels.append(sub)
            return ".".join(labels), i + 2
        labels.append(data[i + 1:i + 1 + length].decode(errors="replace"))
        i += 1 + length


def query_mx(domain, server=("1.1.1.1", 53), timeout=8):
    tid = random.randint(0, 65535)
    header = struct.pack("!HHHHHH", tid, 0x0100, 1, 0, 0, 0)
    qname = b"".join(bytes([len(p)]) + p.encode() for p in domain.split(".")) + b"\x00"
    packet = header + qname + struct.pack("!HH", 15, 1)  # QTYPE=MX

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    sock.sendto(packet, server)
    data, _ = sock.recvfrom(4096)
    sock.close()

    rcode = data[3] & 0x0F
    ancount = struct.unpack("!H", data[6:8])[0]
    _, i = parse_name(data, 12)
    i += 4  # QTYPE + QCLASS

    found = []
    for _ in range(ancount):
        _, i = parse_name(data, i)
        rtype, _rclass, _ttl, rdlen = struct.unpack("!HHIH", data[i:i + 10])
        i += 10
        if rtype == 15 and rcode == 0:
            pref = struct.unpack("!H", data[i:i + 2])[0]
            host, _ = parse_name(data, i + 2)
            found.append((pref, host))
        i += rdlen
    return rcode, [h for _, h in sorted(found)]


def probe(host, port, timeout=6):
    """Connect and read the SMTP banner. IPv4 explicitly: a v6-only resolution
    makes every port look blocked when the v4 path is fine."""
    try:
        addr = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4]
    except socket.gaierror as exc:
        return f"DNS-FAIL {exc}", None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect(addr)
        banner = sock.recv(160).decode(errors="replace").strip()
        sock.close()
        return f"OPEN {banner[:60]!r}", addr[0]
    except Exception as exc:  # noqa: BLE001 - report the class, never raise
        return f"FAIL {type(exc).__name__}", addr[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("domain")
    ap.add_argument("--server", default="1.1.1.1", help="DNS resolver IP")
    ap.add_argument("--probe", action="store_true", help="test TCP reachability")
    ap.add_argument("--ports", default="25,587,465,2525")
    args = ap.parse_args()

    try:
        rcode, hosts = query_mx(args.domain, (args.server, 53))
    except Exception as exc:  # noqa: BLE001
        print(f"query failed: {type(exc).__name__}: {exc}")
        return 2

    if rcode == 3:
        print("NXDOMAIN: domain does not exist")
        return 1
    if rcode != 0:
        print(f"DNS rcode {rcode}")
        return 2
    if not hosts:
        print("no MX (fall back to A/AAAA, per RFC 5321 implicit MX)")
        return 1

    print(f"MX {args.domain}: {', '.join(hosts)}")
    if args.probe:
        for host in hosts:
            for port in [int(p) for p in args.ports.split(",")]:
                status, ip = probe(host, port)
                print(f"  {host}:{port} [{ip}] {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
