"""Sum of divisors for up to 128 integers below 2^62, fast.

Reads /input/<id>.in when present (otherwise stdin) and writes one
sigma(X) per line to /output/<id>.out (otherwise stdout). Small
factors are stripped by trial division, primality is decided by a
deterministic Miller-Rabin test valid below 2^64, and stubborn
composites are split with Brent's variant of Pollard's rho. Sigma is
then the product over prime powers of (p**(e+1)-1)//(p-1).
"""

import math
import os
import sys
from collections import Counter

# Deterministic Miller-Rabin bases for n < 2^64.
BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def small_primes(limit=100000):
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            step = i
            start = i * i
            sieve[start:limit + 1:step] = b"\x00" * ((limit - start) // step + 1)
    return [i for i in range(limit + 1) if sieve[i]]


PRIMES = small_primes()
# Chunked primorials: one C-speed gcd per chunk tells us whether any
# prime in that chunk divides the number, so trial division only runs
# on chunks that actually hit. This strips every factor up to 100000
# for a few microseconds per number.
CHUNKS = []
for _start in range(0, len(PRIMES), 512):
    _group = PRIMES[_start:_start + 512]
    _product = 1
    for _p in _group:
        _product *= _p
    CHUNKS.append((_product, _group))


def is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d = n - 1
    r = 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in BASES:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def pollard_brent(n):
    """Return a nontrivial factor of composite n."""
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    y, c, m = 2, 1, 256
    g, r, q = 1, 1, 1
    gcd = math.gcd
    while g == 1:
        x = y
        for _ in range(r):
            y = (y * y + c) % n
        k = 0
        while k < r and g == 1:
            ys = y
            for _ in range(min(m, r - k)):
                y = (y * y + c) % n
                q = q * abs(x - y) % n
            g = gcd(q, n)
            k += m
        r <<= 1
        if r > (1 << 22):  # unlucky polynomial; restart with another
            y, c, r, q = y + 1, c + 2, 1, 1
    if g == n:
        g = 1
        while g == 1:
            ys = (ys * ys + c) % n
            g = gcd(abs(x - ys), n)
        if g == n:
            return pollard_brent(n)
    return g


def factor_into(n, out):
    if n == 1:
        return
    root = math.isqrt(n)
    if root * root == n:
        factor_into(root, out)
        factor_into(root, out)
        return
    if is_prime(n):
        out.append(n)
        return
    d = pollard_brent(n)
    factor_into(d, out)
    factor_into(n // d, out)


def sigma(n, cache):
    if n in cache:
        return cache[n]
    rest = n
    counts = Counter()
    for product, group in CHUNKS:
        if rest == 1 or group[0] * group[0] > rest:
            break
        if math.gcd(rest, product) == 1:
            continue
        for p in group:
            if p * p > rest:
                break
            while rest % p == 0:
                counts[p] += 1
                rest //= p
    if rest > 1:
        factors = []
        factor_into(rest, factors)
        counts.update(factors)
    total = 1
    for p, e in counts.items():
        total *= (pow(p, e + 1) - 1) // (p - 1)
    cache[n] = total
    return total


def solve_text(text):
    values = [int(tok) for tok in text.split()]
    if not values:
        return ""
    count = values[0]
    numbers = values[1:1 + count]
    cache = {}
    return "\n".join(str(sigma(x, cache)) for x in numbers) + "\n"


def main():
    inputs = []
    if os.path.isdir("/input"):
        inputs = sorted(f for f in os.listdir("/input")
                        if f.endswith(".in"))
    if inputs:
        os.makedirs("/output", exist_ok=True)
        for name in inputs:
            with open(os.path.join("/input", name), encoding="utf-8") as fh:
                result = solve_text(fh.read())
            out_name = name[:-3] + ".out"
            with open(os.path.join("/output", out_name), "w",
                      encoding="utf-8") as fh:
                fh.write(result)
    else:
        sys.stdout.write(solve_text(sys.stdin.read()))


if __name__ == "__main__":
    main()
