# Comparison of Substring Search Algorithms

## Experiment Setup
- **Pattern (existing)**: `static int`
- **Pattern (non-existent)**: `yHBaNGOFPrhOybLscz`

## Winners per File (by median)
- **стаття 1.txt** · **exists** → *KMP* (0.019 ms)
- **стаття 1.txt** · **fake** → *BoyerMoore* (0.080 ms)
- **стаття 2 (1).txt** · **exists** → *BoyerMoore* (0.572 ms)
- **стаття 2 (1).txt** · **fake** → *BoyerMoore* (0.308 ms)

## Overall Ranking (smaller median is better)
1. **BoyerMoore** — 0.194 ms
2. **KMP** — 0.460 ms
3. **RabinKarp** — 2.442 ms

## Conclusions
- For **стаття 1.txt** (existing pattern) the fastest is *KMP* (0.019 ms).
- For **стаття 1.txt** (non-existent pattern) the fastest is *BoyerMoore* (0.080 ms).
- For **стаття 2 (1).txt** (existing pattern) the fastest is *BoyerMoore* (0.572 ms).
- For **стаття 2 (1).txt** (non-existent pattern) the fastest is *BoyerMoore* (0.308 ms).
- **Overall**, the most stable algorithm is *BoyerMoore* (median 0.194 ms across all cases).
