#!/usr/bin/env python3
"""OPOv1 RFCOMM probe: read-only queries against OPPO/OnePlus/realme earbuds."""
import socket
import struct
import sys
import time

MAC = sys.argv[1] if len(sys.argv) > 1 else "60:16:F3:00:59:D4"
CHANNELS = [5, 15] + [c for c in range(1, 31) if c not in (5, 15)]


def frame(cmd, payload=b"", seq=0):
    body = bytes([cmd & 0xFF, (cmd >> 8) & 0xFF, seq & 0xFF,
                  len(payload) & 0xFF, (len(payload) >> 8) & 0xFF]) + payload
    length = len(body) + 2
    return bytes([0xAA, length, 0x00, 0x00]) + body


def parse(buf):
    out, i, n = [], 0, len(buf)
    while i < n:
        if buf[i] != 0xAA:
            i += 1
            continue
        j, shift, length = i + 1, 0, 0
        while j < n:
            b = buf[j]
            length |= (b & 0x7F) << shift
            j += 1
            shift += 7
            if not (b & 0x80):
                break
        else:
            break
        if j + length > n:
            break
        body = buf[j + 2:j + length]
        if len(body) >= 5:
            cmd = body[0] | (body[1] << 8)
            plen = body[3] | (body[4] << 8)
            out.append({"cmd": cmd, "seq": body[2],
                        "payload": bytes(body[5:5 + plen]),
                        "raw": bytes(buf[i:j + length])})
        i = j + length
    return out, buf[i:]


def connect(mac):
    for ch in CHANNELS:
        s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM,
                          socket.BTPROTO_RFCOMM)
        s.settimeout(6)
        try:
            s.connect((mac, ch))
        except OSError:
            s.close()
            continue
        print(f"[probe] connected RFCOMM channel {ch}")
        return s, ch
    raise SystemExit("[probe] no RFCOMM channel accepted")


def main():
    sock, ch = connect(MAC)
    seq = 0
    buf = bytearray()

    def send(cmd, payload=b"", note=""):
        nonlocal seq, buf
        seq = (seq + 1) & 0xFF
        f = frame(cmd, payload, seq)
        print(f"TX cmd=0x{cmd:04X} {note:<22} {f.hex(' ')}")
        sock.sendall(f)
        end = time.time() + 1.5
        while time.time() < end:
            sock.settimeout(max(0.05, end - time.time()))
            try:
                data = sock.recv(4096)
            except socket.timeout:
                break
            if not data:
                break
            buf.extend(data)
            frames, tail = parse(buf)
            buf = bytearray(tail)
            for fr in frames:
                pl = fr["payload"]
                asc = "".join(chr(c) if 32 <= c < 127 else "." for c in pl)
                print(f"RX cmd=0x{fr['cmd']:04X} seq={fr['seq']:<3} len={len(pl):<3} "
                      f"hex={pl.hex(' ')}  |{asc}|")

    queries = [
        (0x0100, b"", "capabilities/hello"),
        (0x0103, b"", "product id"),
        (0x0105, b"", "firmware"),
        (0x0106, b"", "battery"),
        (0x010C, b"\x01\x01", "ANC current"),
        (0x010C, b"\x03\x01", "ANC supported levels"),
        (0x010D, b"\x06\x05\x11\x06\x1B\x27\x28", "batch feature status"),
        (0x0130, b"", "prompt volume"),
        (0x0114, b"", "codec"),
        (0x0200, b"", "pushable events"),
    ]
    for cmd, payload, note in queries:
        send(cmd, payload, note)
    sock.close()
    print("[probe] done")


if __name__ == "__main__":
    main()
