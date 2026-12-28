"""Group near-duplicate posts, then split by group so copies never cross sets."""

import re
import zlib

import numpy as np
import pandas as pd

PERMUTATIONS, BANDS = 64, 16
SIMILARITY = 0.7
SHINGLE = 4
_PRIME = (1 << 31) - 1


def _signatures(texts: pd.Series, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    a = rng.integers(1, _PRIME, PERMUTATIONS, dtype=np.uint64)[:, None]
    b = rng.integers(0, _PRIME, PERMUTATIONS, dtype=np.uint64)[:, None]
    out = np.empty((len(texts), PERMUTATIONS), dtype=np.uint64)
    for i, text in enumerate(texts):
        words = re.findall(r"[a-z]+", text.lower())
        shingles = {" ".join(words[j:j + SHINGLE]) for j in range(max(1, len(words) - SHINGLE + 1))}
        hashes = np.fromiter((zlib.crc32(s.encode()) % _PRIME for s in shingles), dtype=np.uint64)
        out[i] = ((a * hashes + b) % _PRIME).min(axis=1)
    return out


def near_duplicate_groups(df: pd.DataFrame) -> np.ndarray:
    """Group ids. Linked: ~70%+ similar descriptions, or same company and title."""
    n = len(df)
    parent = np.arange(n)

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def link(i: int, j: int) -> None:
        parent[find(i)] = find(j)

    sig = _signatures(df["description"])
    rows = PERMUTATIONS // BANDS
    for band in range(BANDS):
        buckets: dict[bytes, list[int]] = {}
        for i in range(n):
            buckets.setdefault(sig[i, band * rows:(band + 1) * rows].tobytes(), []).append(i)
        for members in buckets.values():
            # Compare with every representative seen so far, not only the first one.
            reps: list[int] = []
            for i in members:
                hit = next((r for r in reps if (sig[i] == sig[r]).mean() >= SIMILARITY), None)
                if hit is None:
                    reps.append(i)
                else:
                    link(i, hit)

    same = df["company_name"].fillna("").str.lower().str.strip() + "|" + df["title"].str.lower()
    first: dict[str, int] = {}
    for i, (company, key) in enumerate(zip(df["company_name"], same)):
        if isinstance(company, str):
            link(i, first.setdefault(key, i))
    return np.array([find(i) for i in range(n)])


def assign_sets(groups: np.ndarray, seed: int = 42) -> np.ndarray:
    """70% train, 7.5% tune, 7.5% calibrate (together: validation), 15% test."""
    ids, counts = np.unique(groups, return_counts=True)
    order = np.random.default_rng(seed).permutation(len(ids))
    before = (np.cumsum(counts[order]) - counts[order]) / counts.sum()
    names = np.array(["train", "tune", "calibrate", "test"])
    by_group = dict(zip(ids[order], names[np.searchsorted([0.70, 0.775, 0.85], before, side="right")]))
    return np.array([by_group[g] for g in groups])
