#!/usr/bin/env python3
"""Try the 0x0429 dual-connection verbs (connect/disconnect/remove) and watch
the 0x0112 device list until the target state flips.

  dual.py connect D8:CC:98:78:EB:E0 [order]
  dual.py disconnect D8:CC:98:78:EB:E0 [order]
  dual.py remove D8:CC:98:78:EB:E0 [order]

order: normal (default, display order) | reversed (wire order)
"""

import sys
import time

import anc_test as base

VERB = {"connect": 0x01, "disconnect": 0x02, "remove": 0x03}


def show(devs):
    for d in devs:
        print(f"    {d['name']:<16} {d['mac']} state={d['state']}")
    return {d["mac"]: d["state"] for d in devs}


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in VERB:
        print(__doc__)
        return 2
    verb = sys.argv[1]
    mac = sys.argv[2].upper()
    order = sys.argv[3] if len(sys.argv) > 3 else "normal"
    raw = bytes.fromhex(mac.replace(":", ""))
    if order == "reversed":
        raw = raw[::-1]

    link = base.Link(base.MAC, base.CHANNEL)
    try:
        p = link.request(0x0112, b"", wait=1.5, want=0x8112)
        before = {}
        for c, _, pl in p:
            if c == 0x8112:
                before = show(decode(pl))
        print(f"TX 0x0429 {VERB[verb]:02x} {raw.hex(' ')}  ({order})")
        ack = link.request(0x0429, bytes([VERB[verb]]) + raw, wait=1.5)
        print("ack:", [(f"0x{c:04X}", pl.hex(" ")) for c, _, pl in ack]
              if ack else None)
        for k in range(12):
            time.sleep(1.0)
            p = link.request(0x0112, b"", wait=1.2, want=0x8112)
            pl = next((pl for c, _, pl in p if c == 0x8112), None)
            if pl is None:
                continue
            now = {d["mac"]: d["state"] for d in decode(pl)}
            if now != before:
                print(f"[{k + 1}s] 变化:")
                show(decode(pl))
                before = now
            if now.get(mac) == 2 and len(
                    [s for s in now.values() if s == 2]) == 2:
                print("完成：目标已连接且处于活动状态")
                break
        else:
            print("12 秒内列表没有达到目标状态")
        p = link.request(0x0112, b"", wait=1.2, want=0x8112)
        print("最终:")
        for c, _, pl in p:
            if c == 0x8112:
                show(decode(pl))
    finally:
        link.close()
    return 0


def decode(payload: bytes):
    out = []
    if len(payload) < 2:
        return out
    i = 2
    for _ in range(payload[1]):
        if i + 10 > len(payload):
            break
        nlen = payload[i + 9]
        out.append({
            "mac": ":".join(f"{b:02X}" for b in payload[i:i + 6][::-1]),
            "state": payload[i + 7],
            "flags": payload[i + 8],
            "name": payload[i + 10:i + 10 + nlen].decode("utf-8", "replace"),
        })
        i += 10 + nlen
    return out


if __name__ == "__main__":
    sys.exit(main())
