import socket, struct, sys, uuid

MAC = "60:16:F3:00:59:D4"

def de(payload, t=0x35):
    return bytes([t, len(payload)]) + payload

def query(pat):
    attrs = de(b"\x0a\x00\x00\xff\xff")
    params = de(pat) + struct.pack(">H", 0xFFFF) + attrs + b"\x00"
    pdu = b"\x06" + struct.pack(">HH", 0x0001, len(params)) + params
    s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_SEQPACKET, 0)
    s.settimeout(10); s.connect((MAC, 1)); s.send(pdu)
    data = s.recv(65535); s.close()
    return data

def parse_de(buf, i=0):
    t = buf[i]; i += 1
    n = t & 7
    if n == 5: ln = buf[i]; i += 1
    elif n == 6: ln = struct.unpack(">H", buf[i:i+2])[0]; i += 2
    elif n == 7: ln = struct.unpack(">I", buf[i:i+4])[0]; i += 4
    else: ln = 1 << n
    return t, buf[i:i+ln], i + ln

def seq_items(buf):
    out, i = [], 0
    while i < len(buf):
        t, v, i = parse_de(buf, i); out.append((t, v))
    return out

def uuid_of(t, v):
    if t == 0x19: return f"{int.from_bytes(v,'big'):04x}-0000-1000-8000-00805f9b34fb"
    if t == 0x1c: return str(uuid.UUID(bytes=v))
    return v.hex()

def show(d):
    pid, plen = d[0], struct.unpack(">H", d[3:5])[0]
    body = d[5:5+plen]
    i = 0
    n = 0
    if body[0] == 0x36: n = body[1]; i = 2
    print(f"pdu=0x{pid:02x} count={n} bytes={len(body)}")
    k = 0
    while i < len(body):
        t, v, i = parse_de(body, i)
        rec = {"attrs": []}
        for at, av in seq_items(v):
            if at >> 3 == 1:
                aid = int.from_bytes(av, "big") if av else 0; continue
            if at >> 3 == 6:
                val = seq_items(av)
                if aid == 0x0001: rec["classes"] = [uuid_of(x, y) for x, y in val]
                elif aid == 0x0004:
                    ps = []
                    for pt, pv in val:
                        if pt >> 3 != 6: continue
                        it = seq_items(pv)
                        ps.append((uuid_of(*it[0]), int.from_bytes(it[1][1], "big") if len(it) > 1 else None))
                    rec["proto"] = ps
                elif aid == 0x0006: rec["lang"] = av
                else: rec["attrs"].append((hex(aid), av.hex()))
        print(f" rec{k}: classes={rec.get('classes')} proto={rec.get('proto')} other={rec['attrs'][:4]}")
        k += 1

print("=== pattern 0x0100 (browse all)")
show(query(b"\x19\x01\x00"))
print("=== pattern vendor 0000079a")
show(query(b"\x1c" + uuid.UUID("0000079a-d102-11e1-9b23-00025b00a5a5").bytes))
