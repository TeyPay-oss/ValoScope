import sys, math, collections, re
p = sys.argv[1]
d = open(p, 'rb').read()
print("size", len(d))
def hexdump(b, off=0, n=512):
    for i in range(0, min(n, len(b)), 16):
        chunk = b[i:i+16]
        print(f"{off+i:08x}  {chunk.hex(' '):<48}  {''.join(chr(c) if 32<=c<127 else '.' for c in chunk)}")
hexdump(d[:512])
def entropy(b):
    c = collections.Counter(b); n = len(b)
    return -sum(v/n*math.log2(v/n) for v in c.values())
for i in range(0, len(d), len(d)//16):
    print(f"entropy @{i:>10}: {entropy(d[i:i+65536]):.3f}")
strs = re.findall(rb'[ -~]{6,}', d[:2_000_000])
print(len(strs), "strings in first 2MB; first 80:")
for s in strs[:80]: print(s[:120])
