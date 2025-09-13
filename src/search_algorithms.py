# -*- coding: utf-8 -*-
"""
Substring search algorithms:
- Knuth–Morris–Pratt (KMP)
- Rabin–Karp
- Boyer–Moore (bad-character + good-suffix)

All functions return the index of the first occurrence of `pattern` in `text`,
or -1 if not found. If `pattern` is empty, they return 0.
"""

from __future__ import annotations
from typing import List

# ---------- KMP ----------

def _kmp_prefix(pattern: str) -> List[int]:
    """Build the prefix-function (PI / LPS array) for KMP."""
    pi = [0] * len(pattern)
    j = 0
    for i in range(1, len(pattern)):
        while j and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
            pi[i] = j
    return pi

def kmp_search(text: str, pattern: str) -> int:
    """Return first index of `pattern` in `text` using KMP, or -1 if absent."""
    if not pattern:
        return 0
    pi = _kmp_prefix(pattern)
    j = 0
    for i in range(len(text)):
        while j and text[i] != pattern[j]:
            j = pi[j - 1]
        if text[i] == pattern[j]:
            j += 1
            if j == len(pattern):
                return i - j + 1
    return -1

# ---------- Rabin–Karp ----------

def rabin_karp_search(text: str, pattern: str, base: int = 256, mod: int = 1_000_000_007) -> int:
    """Return first index of `pattern` in `text` using Rabin–Karp, or -1 if absent."""
    n, m = len(text), len(pattern)
    if m == 0:
        return 0
    if m > n:
        return -1

    # precompute base^(m-1) % mod
    h = pow(base, m - 1, mod)

    # initial hashes
    p_hash = 0
    t_hash = 0
    for i in range(m):
        p_hash = (p_hash * base + ord(pattern[i])) % mod
        t_hash = (t_hash * base + ord(text[i])) % mod

    for i in range(n - m + 1):
        if p_hash == t_hash:
            # verify to avoid false positives due to collisions
            if text[i:i + m] == pattern:
                return i
        if i < n - m:
            # rolling hash: remove left char, add next char
            t_hash = (t_hash - ord(text[i]) * h) % mod
            t_hash = (t_hash * base + ord(text[i + m])) % mod
            t_hash %= mod
    return -1

# ---------- Boyer–Moore ----------

def _bm_bad_char(pattern: str) -> List[int]:
    """Build the bad-character shift table."""
    ALPH = 256
    table = [-1] * ALPH
    for i, ch in enumerate(pattern):
        table[ord(ch) % ALPH] = i
    return table

def _bm_good_suffix(pattern: str) -> (List[int], List[int]):
    """
    Build good-suffix shift helpers.
    Returns:
        suffix: for each length k of a matched suffix, the start index of a
                suffix in pattern that matches the last k chars (or -1)
        prefix: prefix[k] is True if a prefix of length k is also a suffix
    """
    m = len(pattern)
    suffix = [-1] * m
    prefix = [False] * m
    for i in range(m - 1):
        j = i
        k = 0
        while j >= 0 and pattern[j] == pattern[m - 1 - k]:
            j -= 1
            k += 1
            suffix[k] = j + 1
        if j == -1:
            prefix[k] = True
    return suffix, prefix

def _bm_move_by_good_suffix(j: int, m: int, suffix: List[int], prefix: List[bool]) -> int:
    """
    Compute the good-suffix shift when a mismatch happens at position j.
    j: index in pattern where mismatch occurred (0-based)
    m: pattern length
    """
    k = m - 1 - j  # length of the matched suffix
    if suffix[k] != -1:
        return j - suffix[k] + 1
    for r in range(j + 2, m):
        if prefix[m - r]:
            return r
    return m

def boyer_moore_search(text: str, pattern: str) -> int:
    """Return first index of `pattern` in `text` using Boyer–Moore, or -1 if absent."""
    n, m = len(text), len(pattern)
    if m == 0:
        return 0
    if m > n:
        return -1

    bad = _bm_bad_char(pattern)
    suffix, prefix = _bm_good_suffix(pattern)

    i = 0
    while i <= n - m:
        j = m - 1
        while j >= 0 and text[i + j] == pattern[j]:
            j -= 1
        if j < 0:
            return i
        # bad-character shift
        bc_idx = ord(text[i + j]) % 256
        x = j - bad[bc_idx]
        # good-suffix shift
        y = 0
        if j < m - 1:
            y = _bm_move_by_good_suffix(j, m, suffix, prefix)
        i += max(1, max(x, y))
    return -1
