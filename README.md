# secp256k1 Scalar Inversion (`n - 2`) — 282-Op Addition Chain (`252 S + 30 M`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25049165.svg)](https://doi.org/10.5281/zenodo.25049165)

Author: **VerifyHash** (<https://verifyhash.com>)  
Date: 2026

A verified, constant-time Fermat addition chain for **secp256k1 (Bitcoin, Ethereum, ECDSA signature generation and constant-time scalar arithmetic)** scalar inversion ($x^{-1} \equiv x^{n-2} \pmod n$):

```text
n     = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
n - 2 = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD036413F
```

## Summary

- **Total operations:** **`282`** (`252` squarings + `30` multiplications)
- **Same length as the previous best listed chain, lower weighted cost:** ties the 282-op chain previously listed on [`additionchains.com`](https://additionchains.com/LargeChains.html) (Brian Smith, Nov 2026, `251S + 31M`) and trades **1 multiplication for 1 squaring** (`252S + 30M`), so the weighted cost is strictly lower for **every `S/M < 1.00`** (equal at `S/M = 1.00`).
- **Listed:** since 10 December 2026 this chain is the one listed for secp256k1 scalar inversion at [`additionchains.com`](https://additionchains.com/LargeChains.html).
- **Against `mmcloughlin/addchain` v0.4.0:** **`-11` ops shorter** (`282` vs `293 = 253S + 40M`), and `-8` ops shorter than Brian Smith's 2017 chain (`290`).
- **Peak live registers:** **`14`** 256-bit registers in-place (`448 bytes` stack; `15` in pure SSA = `480 bytes`).
- Neither chain is proved globally optimal.

Note: `libsecp256k1` (`secp256k1_modinv64`) and RustCrypto `k256` (`invert_odd_mod`) perform scalar inversion via Bernstein–Yang `safegcd` / divsteps rather than Fermat exponentiation; constant-time addition chains remain relevant for constrained/embedded implementations, ZK circuits, and the `additionchains.com` benchmark.

## Cost Comparison Across `S/M` Ratios

| S/M Ratio | Profile | Binary (`255S+195M`) | `addchain` (`253S+40M`) | Previous Best (`251S+31M`, Brian Smith 2026) | **This Chain (`252S+30M`)** | Margin vs Previous Best |
|---:|---|---:|---:|---:|---:|---:|
| **0.70** | Fast squaring | 373.50 | 217.10 | 206.70 | **206.40** | **-0.30 M** |
| **0.75** | Lower bound | 386.25 | 229.75 | 219.25 | **219.00** | **-0.25 M** |
| **0.80** | Standard (`0.8S + M`) | 399.00 | 242.40 | 231.80 | **231.60** | **-0.20 M** |
| **0.85** | Modern x86 | 411.75 | 255.05 | 244.35 | **244.20** | **-0.15 M** |
| **0.92** | Heavy Montgomery | 429.60 | 272.76 | 261.92 | **261.84** | **-0.08 M** |
| **1.00** | Unweighted length (`S + M`) | 450 | 293 | 282 | **282** | **Tie (-1 M)** |

## Files

- `secp256k1_scalar_inv_252s_30m.acc` — Human-readable `addchain`-style schedule (`double`, `shift`, `add`).
- `chain_steps.txt` — Explicit 282-step strictly increasing index representation (`a[k] = a[i] + a[j]`, `a[0] = 1`).
- `secp256k1-scalar-inverse-282.txt` — Strictly increasing one-integer-per-line format (`283` lines, `additionchains.com` format).
- `compare.py` — Side-by-side check against Brian Smith's chain, previously listed on `additionchains.com` (see below).
- `verify.py` — Zero-dependency Python verifier checking all three files from `{1}`, exact `(S, M)` counts, peak live registers, and 100 random 256-bit modular inverses (`inv(x) * x == 1 mod n`).

## Quick Verification

```bash
python3 verify.py
```

## Compare with Brian Smith's chain

```bash
python3 compare.py
```

Downloads Brian Smith's chain (2026), which was listed on [`additionchains.com`](https://additionchains.com/LargeChains.html) before this one and is still served there, and checks it and this repository's chain with the same rules: valid chain from 1, ends at `n - 2`, the same S/M counting, and 200 modular inverses each. It prints both lengths and costs side by side. To use a copy you downloaded yourself: `python3 compare.py <file>`. Zero dependencies.

## Cite

VerifyHash (2026). *secp256k1 scalar inversion (n - 2): a 282-operation addition chain (252 S + 30 M).* Zenodo. <https://doi.org/10.5281/zenodo.25049165>

## License

MIT License — free for use in cryptographic libraries with attribution.
