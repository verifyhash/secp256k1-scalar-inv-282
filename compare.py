#!/usr/bin/env python3
"""Side-by-side check: this chain vs the secp256k1 scalar-inversion chain by Brian Smith (2026),
listed on https://additionchains.com/LargeChains.html before this one and still served there.

Both files are checked with the SAME rules:
  - starts at 1, strictly increasing, every entry is the sum of two earlier entries
  - a step is a squaring (S) when it doubles an earlier entry, otherwise a multiplication (M)
  - the last entry equals n - 2
  - evaluating the chain on 200 random x mod n gives the inverse (x * result == 1 mod n)

Usage:  python3 compare.py                 # downloads Brian Smith's chain from additionchains.com
        python3 compare.py <local-file>    # or use a copy you downloaded yourself
Zero dependencies (Python 3 standard library only).
"""
import random, sys, urllib.request

N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
OURS = "secp256k1-scalar-inverse-282.txt"
LISTED_URL = "https://additionchains.com/secp256k1-scalar-inverse-example.txt"

def parse(text):
    return [int(l) for l in text.splitlines() if l.strip() and not l.lstrip().startswith(("#", "//"))]

def check(a):
    assert a[0] == 1, "does not start at 1"
    pos, plan = {1: 0}, []
    for k in range(1, len(a)):
        v = a[k]
        assert v > a[k - 1], f"not strictly increasing at step {k}"
        if v % 2 == 0 and pos.get(v // 2, k) < k:
            plan.append((pos[v // 2], pos[v // 2]))
        else:
            for i in range(k):
                j = pos.get(v - a[i])
                if j is not None and j < k:
                    plan.append((i, j))
                    break
            else:
                raise AssertionError(f"step {k} ({v}) is not a sum of two earlier entries")
        pos[v] = k
    assert a[-1] == N - 2, "last entry is not n - 2"
    S = sum(i == j for i, j in plan)
    rng = random.Random(7)
    for _ in range(200):
        x = rng.randrange(1, N)
        t = [x]
        for i, j in plan:
            t.append(t[i] * t[j] % N)
        assert t[-1] * x % N == 1, "modular check failed"
    return len(plan), S, len(plan) - S

def main():
    if len(sys.argv) > 1:
        listed_src, listed = sys.argv[1], open(sys.argv[1]).read()
    else:
        listed_src = LISTED_URL
        with urllib.request.urlopen(LISTED_URL, timeout=30) as r:
            listed = r.read().decode()
    rows = [("Brian Smith (additionchains.com)", parse(listed)), ("this repository", parse(open(OURS).read()))]
    print(f"{'chain':28} {'length':>6} {'S':>4} {'M':>3} {'0.8S+M':>8} {'0.92S+M':>8}")
    res = []
    for label, a in rows:
        L, S, M = check(a)
        res.append((L, S, M))
        print(f"{label:28} {L:6} {S:4} {M:3} {0.8*S+M:8.2f} {0.92*S+M:8.2f}  valid, ends at n-2, 200/200 inverses OK")
    (L1, S1, M1), (L2, S2, M2) = res
    print(f"\nBrian Smith chain read from: {listed_src}")
    print(f"same length: {L1 == L2}; 0.8S+M difference (Smith - this): {(0.8*S1+M1) - (0.8*S2+M2):.2f}")

if __name__ == "__main__":
    main()
