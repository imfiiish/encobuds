#!/usr/bin/env python3
"""Try ANC mode writes on the buds and read back what they report."""
import socket
import struct
import sys
import time

MAC = "60:16:F3:00:59:D4"
CHANNEL = 5


def frame(cmd, payload=b"", seq=0):
    body = bytes([cmd & 0xFF, (cmd >> 8) & 0xFF, seq & 0xFF,
                  len(payload) & 0xFF, (len(payload) >> 8) & 0xFF]) + payload
    return bytes([0xAA, len(body) + 2, 0x00, 0x00]) + body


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
            out.append((cmd, body[2], bytes(body[5:5 + plen])))
        i = j + length
    return out, buf[i:]


class Link:
    def __init__(self, mac, ch):
        self.s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM,
                               socket.BTPROTO_RFCOMM)
        self.s.settimeout(4)
        self.s.connect((mac, ch))
        self.seq = 0
        self.buf = bytearray()

    def request(self, cmd, payload=b"", wait=1.2, want=None):
        self.seq = (self.seq + 1) & 0xFF
        self.s.sendall(frame(cmd, payload, self.seq))
        end = time.time() + wait
        got = []
        while time.time() < end:
            self.s.settimeout(max(0.05, end - time.time()))
            try:
                data = self.s.recv(4096)
            except socket.timeout:
                break
            if not data:
                break
            self.buf.extend(data)
            frames, tail = parse(self.buf)
            self.buf = bytearray(tail)
            got.extend(frames)
            if want and any(c == want for c, _, _ in frames):
                break
        return got

    def close(self):
        self.s.close()


def mode_index(reply_payload):
    """0x810C payload: status, echo, echo, bitmap(2) -> leaf index."""
    if len(reply_payload) >= 5:
        bm = int.from_bytes(reply_payload[3:5], "little")
        if bm:
            return bm.bit_length() - 1
    return None


def main():
    global MAC, CHANNEL
    if len(sys.argv) > 1:
        MAC = sys.argv[1]
    if len(sys.argv) > 2:
        CHANNEL = int(sys.argv[2])
    link = Link(MAC, CHANNEL)
    got = link.request(0x0106)
    print("battery:", got)
    got = link.request(0x010C, b"\x01\x01")
    cur = None
    for c, _, p in got:
        if c == 0x810C:
            print("current 0x810C:", p.hex(" "))
            cur = mode_index(p)
    print("current index:", cur)

    for idx in (4, 7, 8, 1, 2, 0, 3):
        print(f"--- set index {idx}")
        for c, _, p in link.request(0x0404, b"\x01\x01" + bytes([idx])):
            print(f"   ack 0x{c:04X}: {p.hex(' ')}")
        time.sleep(0.8)
        for c, _, p in link.request(0x010C, b"\x01\x01"):
            if c == 0x010C:
                print(f"   readback: {p.hex(' ')} -> index {mode_index(p)}")
        time.sleep(0.6)
    link.close()


if __name__ == "__main__":
    main()
