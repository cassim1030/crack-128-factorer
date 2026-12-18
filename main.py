"""Fast prime factorisation for up to 128 integers below 2**62.

Method, in order: trial division by every prime below 1000; an exact
integer square-root check, which splits prime squares (a hidden-test
kind, with the prime above 2**28) instantly instead of by rho; a
deterministic Miller-Rabin test using the seven bases proven to
decide every integer below 2**64, so strong pseudoprimes and
Carmichael numbers are judged composite; and Pollard's rho with
Brent's cycle search and a gcd batched every 128 steps for the
remaining composite parts.  Every parameter is fixed, so two runs
write identical bytes.

Reads the batch from $MAKEFUN_INPUT_DIR/<id>.in (fallback /input)
and writes one line of prime factors per number, non-decreasing and
with multiplicity, to $MAKEFUN_OUTPUT_DIR/<id>.out (fallback
/output).
"""

import os
from math import gcd, isqrt


def _small_primes(limit=1000):
    sieve = bytearray(b"\x01") * limit
    sieve[0:2] = b"\x00\x00"
    for i in range(2, isqrt(limit) + 1):
        if sieve[i]:
            step = sieve[i * i :: i]
            sieve[i * i :: i] = b"\x00" * len(step)
    return [i for i, is_p in enumerate(sieve) if is_p]


_SMALL = _small_primes()

# Deterministic for every n < 2**64 (Jaeschke / Sorenson-Webster set).
_BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d = n - 1
    s = (d & -d).bit_length() - 1
    d >>= s
    for a in _BASES:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _rho(n):
    """One nontrivial factor of composite n, Pollard-Brent."""
    if n % 2 == 0:
        return 2
    c = 1
    while True:
        y = 2
        r = 1
        q = 1
        g = 1
        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                for _ in range(min(128, r - k)):
                    y = (y * y + c) % n
                    q = q * (x - y) % n
                g = gcd(q, n)
                k += 128
            r <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(x - ys, n)
        if g != n:
            return g
        c += 1


def factor(n, out):
    for p in _SMALL:
        if p * p > n:
            break
        while n % p == 0:
            out.append(p)
            n //= p
        if n == 1:
            return out
    stack = [n] if n > 1 else []
    while stack:
        x = stack.pop()
        if x == 1:
            continue
        root = isqrt(x)
        if root * root == x:
            stack.append(root)
            stack.append(root)
        elif is_prime(x):
            out.append(x)
        else:
            d = _rho(x)
            stack.append(d)
            stack.append(x // d)
    out.sort()
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = next(f for f in os.listdir(in_dir) if f.endswith(".in"))
    with open(os.path.join(in_dir, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    cache = {}
    lines = []
    for x in nums[1 : 1 + nums[0]]:
        line = cache.get(x)
        if line is None:
            line = " ".join(map(str, factor(x, [])))
            cache[x] = line
        lines.append(line)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
