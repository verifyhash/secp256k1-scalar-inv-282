#!/usr/bin/env python3
"""Standalone zero-dependency verifier for secp256k1 scalar inversion (n - 2)."""
import os
import random
import re
import sys

MODULUS = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141
TARGET = MODULUS - 2
ACC_FILE = "secp256k1_scalar_inv_252s_30m.acc"
STEPS_FILE = "chain_steps.txt"
INT_FILE = "secp256k1-scalar-inverse-282.txt"


def verify_acc(path):
    ops = []
    tmp_id = 0
    ret_var = None
    with open(path) as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.split("//")[0].strip()
            if not line or re.match(r"^x\s*=\s*1$", line):
                continue
            m = re.match(r"^return\s+(\w+)$", line)
            if m:
                ret_var = m.group(1)
                continue
            m = re.match(r"^(\w+)\s*=\s*double\((\w+)\)$", line)
            if m:
                ops.append((m.group(1), "double", (m.group(2),)))
                continue
            m = re.match(r"^(\w+)\s*=\s*shift\((\w+),\s*(\d+)\)$", line)
            if m:
                ops.append((m.group(1), "shift", (m.group(2), int(m.group(3)))))
                continue
            m = re.match(r"^(\w+)\s*=\s*add\((\w+),\s*(\w+)\)$", line)
            if m:
                ops.append((m.group(1), "add", (m.group(2), m.group(3))))
                continue
            m = re.match(r"^(\w+)\s*=\s*add\(shift\((\w+),\s*(\d+)\),\s*(\w+)\)$", line)
            if m:
                tmp_id += 1
                tv = f"__tmp{tmp_id}"
                ops.append((tv, "shift", (m.group(2), int(m.group(3)))))
                ops.append((m.group(1), "add", (tv, m.group(4))))
                continue
            m = re.match(r"^(\w+)\s*=\s*add\((\w+),\s*shift\((\w+),\s*(\d+)\)\)$", line)
            if m:
                tmp_id += 1
                tv = f"__tmp{tmp_id}"
                ops.append((tv, "shift", (m.group(3), int(m.group(4)))))
                ops.append((m.group(1), "add", (m.group(2), tv)))
                continue
            raise ValueError(f"{path}:{lineno}: unparsed line: {line!r}")

    env = {"x": 1}
    S = M = 0
    last_var = "x"
    for dst, kind, args in ops:
        if kind == "double":
            env[dst] = env[args[0]] * 2
            S += 1
        elif kind == "shift":
            env[dst] = env[args[0]] << args[1]
            S += args[1]
        elif kind == "add":
            a, b = env[args[0]], env[args[1]]
            env[dst] = a + b
            if a == b:
                S += 1
            else:
                M += 1
        last_var = dst

    out_var = ret_var or last_var
    assert env[out_var] == TARGET, f"Exponent mismatch: got {hex(env[out_var])}, want {hex(TARGET)}"

    # Peak live registers (in-place and SSA)
    last_use = {}
    for idx, (dst, kind, args) in enumerate(ops):
        if kind in ("double", "shift"):
            last_use[args[0]] = idx
        else:
            last_use[args[0]] = idx
            last_use[args[1]] = idx
    last_use[out_var] = len(ops)

    live = {"x"}
    peak_ssa = peak_ip = 1
    for idx, (dst, kind, args) in enumerate(ops):
        peak_ssa = max(peak_ssa, len(live | {dst}))
        inputs = [args[0]] if kind in ("double", "shift") else [args[0], args[1]]
        dying = {v for v in inputs if last_use.get(v, -1) == idx}
        peak_ip = max(peak_ip, len(live) if dying else len(live | {dst}))
        live = {v for v in ((live - dying) | {dst}) if last_use.get(v, -1) > idx}

    # 100 random modular inverse checks
    rng = random.Random(20261210)
    for _ in range(100):
        base = rng.randrange(2, MODULUS - 1)
        menv = {"x": base}
        for dst, kind, args in ops:
            if kind == "double":
                a = menv[args[0]]
                menv[dst] = (a * a) % MODULUS
            elif kind == "shift":
                a = menv[args[0]]
                for _ in range(args[1]):
                    a = (a * a) % MODULUS
                menv[dst] = a
            elif kind == "add":
                menv[dst] = (menv[args[0]] * menv[args[1]]) % MODULUS
        assert (menv[out_var] * base) % MODULUS == 1, "Modular inverse check failed!"

    print(f"[PASS] Verified {os.path.basename(path)}")
    print(f"  Target exponent : n - 2 = {hex(TARGET)}")
    print(f"  Operations      : {S + M} total = {S} S + {M} M")
    print(
        f"  Weighted costs  : 0.75S+M={0.75*S+M:.2f} | 0.80S+M={0.80*S+M:.2f} "
        f"| 0.85S+M={0.85*S+M:.2f} | 0.92S+M={0.92*S+M:.2f}"
    )
    print(f"  Peak live regs  : {peak_ip} (in-place, {peak_ip * 32} B) / {peak_ssa} (SSA, {peak_ssa * 32} B)")
    print(f"  Modular checks  : 100/100 exact (inv(x) * x == 1 mod n)")
    assert (S, M) == (252, 30), f"Expected (252, 30), got ({S}, {M})"


def verify_steps(path):
    a = [1]
    S = M = 0
    with open(path) as f:
        for raw in f:
            line = raw.split("#")[0].strip()
            if not line:
                continue
            step, i, j = map(int, line.split())
            assert step == len(a), f"Expected step {len(a)}, got {step}"
            assert 0 <= i <= j < step
            v = a[i] + a[j]
            assert v > a[-1], f"Not strictly increasing at step {step}"
            a.append(v)
            if i == j:
                S += 1
            else:
                M += 1
    assert a[-1] == TARGET, "chain_steps.txt final value != n - 2"
    assert (S, M) == (252, 30)
    print(f"[PASS] Verified {os.path.basename(path)}: {S + M} steps ({S} S + {M} M), strictly increasing == n - 2")


def verify_int_list(path):
    with open(path) as f:
        vals = [int(line.strip()) for line in f if line.strip()]
    assert vals[0] == 1 and vals[-1] == TARGET
    seen = {1}
    S = M = 0
    for idx in range(1, len(vals)):
        v = vals[idx]
        assert v > vals[idx - 1], f"Not strictly increasing at line {idx + 1}"
        if v % 2 == 0 and (v // 2) in seen:
            S += 1
        else:
            ok = any((v - u) in seen for u in vals[:idx])
            assert ok, f"Value {v} at line {idx + 1} is not sum of two earlier entries"
            M += 1
        seen.add(v)
    assert len(vals) - 1 == 282
    print(f"[PASS] Verified {os.path.basename(path)}: {len(vals) - 1} steps ({S} S + {M} M), additionchains.com format == n - 2")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    verify_acc(os.path.join(here, ACC_FILE))
    verify_steps(os.path.join(here, STEPS_FILE))
    verify_int_list(os.path.join(here, INT_FILE))
