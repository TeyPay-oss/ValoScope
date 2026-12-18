import sys, struct, collections
d = open(sys.argv[1], 'rb').read()
def fstr(b, o):
    n = struct.unpack_from('<i', b, o)[0]; o += 4
    if n >= 0:
        s = b[o:o+n].rstrip(b'\0').decode('latin1'); o += n
    else:
        s = b[o:o-2*n].decode('utf-16-le').rstrip('\0'); o += -2*n
    return s, o
off = 0x3b077; evs = []
while off < len(d):
    t, size = struct.unpack_from('<Ii', d, off)
    body = d[off+8:off+8+size]
    if t == 3:
        o = 0
        eid, o = fstr(body, o); grp, o = fstr(body, o); meta, o = fstr(body, o)
        t1, t2, dsz = struct.unpack_from('<IIi', body, o); o += 12
        evs.append((grp, meta, t1, t2, dsz, body[o:o+dsz]))
    off += 8 + size
c = collections.Counter(e[0] for e in evs)
print(c)
for g in c:
    sample = [e for e in evs if e[0] == g][:3]
    for e in sample:
        print(g, "| meta:", e[1][:60], "| t:", e[2], e[3], "| data", e[4], e[5][:80].hex(' '))
        try: print("   txt:", e[5][:200].decode('utf8', 'replace'))
        except Exception: pass
