import sys, struct, collections
d = open(sys.argv[1], 'rb').read()
off = 0x3b077
chunks = []
while off + 8 <= len(d):
    ctype, size = struct.unpack_from('<Ii', d, off)
    if ctype > 3 or size <= 0 or off + 8 + size > len(d):
        print("Stop bei", hex(off), ctype, size); break
    chunks.append((off, ctype, size))
    off += 8 + size
print("Chunks:", len(chunks), "Ende bei", off, "von", len(d))
print(collections.Counter(c[1] for c in chunks))
for c in chunks[:12]:
    o, t, s = c
    body = d[o+8:o+8+min(s, 48)]
    print(hex(o), "typ", t, "size", s, body.hex(' '))
