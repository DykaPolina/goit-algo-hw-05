# -*- coding: utf-8 -*-
"""
Benchmark of substring search algorithms:
- KMP
- Rabin–Karp
- Boyer–Moore

Recommended run (so that relative imports work):
    python -m src.benchmark \
        --files "стаття 1.txt" "стаття 2 (1).txt" \
        --exists "algorithm" \
        --fake "this_is_a_fake_substring" \
        --repeats 7 --warmup 1

If --exists is not provided, the script will automatically pick a fragment
from the first text file. If --fake is not provided, the script will generate
a string that is guaranteed to be absent from the texts.

Produces:
- results.csv — raw benchmark results
- results.md  — short Markdown report with conclusions
"""

from __future__ import annotations
import argparse
import csv
from dataclasses import dataclass
from statistics import median
from pathlib import Path
import random
import string
import timeit
from typing import Callable, Dict, List, Tuple

from .search_algorithms import kmp_search, rabin_karp_search, boyer_moore_search

ALGORITHMS: Dict[str, Callable[[str, str], int]] = {
    "KMP": kmp_search,
    "RabinKarp": rabin_karp_search,
    "BoyerMoore": boyer_moore_search,
}

@dataclass
class RunResult:
    file: str
    kind: str  # "exists" | "fake"
    algo: str
    best: float
    median: float

def _read_text(fp: Path) -> str:
    """Read text as UTF-8 (ignore undecodable bytes)."""
    return fp.read_text(encoding="utf-8", errors="ignore")

def _pick_existing_pattern(text: str, min_len: int = 8, max_len: int = 24) -> str:
    """
    Pick an 'existing' substring from the given text.
    Prefer a middle region to avoid headers/BOM; normalize whitespace.
    """
    n = len(text)
    if n == 0:
        return ""
    if n <= max_len:
        return " ".join(text.split())
    # take a fragment not from the very beginning to avoid headers/BOM
    start = max(0, n // 10)
    end = min(n - max_len, start + 10_000)
    if end <= start:
        start, end = 0, max(0, n - max_len)
    i = random.randint(start, end)
    L = random.randint(min_len, max_len)
    frag = text[i:i + L]
    return " ".join(frag.split())

def _make_fake_pattern(texts: List[str], length: int = 18) -> str:
    """
    Generate a 'non-existent' substring (letters+digits+[_-]) that does not
    appear in any of the provided texts.
    """
    alphabet = string.ascii_letters + string.digits + " _-"
    while True:
        s = "".join(random.choice(alphabet) for _ in range(length))
        if all(s not in t for t in texts):
            return s

def _time_many_timeit(
    fn: Callable[[str, str], int],
    text: str,
    pattern: str,
    repeats: int,
    warmup: int,
    number: int = 1,
) -> Tuple[float, float]:
    """
    Measure execution time using timeit.

    - warmup: how many warm-up runs (not recorded)
    - repeats: how many measurements to record (we report min and median)
    - number: how many function calls in one timeit run (stabilizes very fast cases)
    """
    # warm-up
    timeit.timeit(
        stmt="fn(text, pattern)",
        setup="pass",
        number=max(0, warmup),
        globals={"fn": fn, "text": text, "pattern": pattern},
    )
    timings = timeit.repeat(
        stmt="fn(text, pattern)",
        setup="pass",
        repeat=max(1, repeats),
        number=max(1, number),
        globals={"fn": fn, "text": text, "pattern": pattern},
    )
    # if number>1 — normalize back to time per single call
    timings = [t / max(1, number) for t in timings]
    return (min(timings), median(timings))

def benchmark(
    files: List[Path],
    exists: str | None,
    fake: str | None,
    repeats: int,
    warmup: int,
    number: int = 1,
) -> Tuple[List[RunResult], Dict[str, float], str, str]:
    """
    Run the benchmark across provided files and algorithms.

    Returns:
        results: per-(file, kind, algo) timing stats
        overall: median-per-algorithm aggregated across all cases
        used_exists: the actual 'existing' pattern used
        used_fake: the actual 'non-existent' pattern used
    """
    texts = [_read_text(f) for f in files]

    used_exists = exists if exists is not None else _pick_existing_pattern(texts[0] if texts else "")
    used_fake = fake if fake is not None else _make_fake_pattern(texts)

    results: List[RunResult] = []
    # for each file and each algorithm — measure for both existing and fake patterns
    for fp, text in zip(files, texts):
        for kind, pat in (("exists", used_exists), ("fake", used_fake)):
            for name, fn in ALGORITHMS.items():
                best, med = _time_many_timeit(
                    fn, text, pat, repeats=repeats, warmup=warmup, number=number
                )
                results.append(RunResult(fp.name, kind, name, best, med))

    # aggregate medians by algorithm — overall stability ranking
    overall: Dict[str, float] = {}
    for algo in ALGORITHMS.keys():
        medians = [r.median for r in results if r.algo == algo]
        overall[algo] = median(medians)

    return results, overall, used_exists, used_fake

def _write_csv(results: List[RunResult], out: Path) -> None:
    """Write raw results to CSV."""
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "kind", "algorithm", "best_sec", "median_sec"])
        for r in results:
            w.writerow([r.file, r.kind, r.algo, f"{r.best:.8f}", f"{r.median:.8f}"])

def _summarize_per_file(results: List[RunResult]) -> Dict[Tuple[str, str], RunResult]:
    """
    For each (file, kind) select the algorithm with the smallest median time.
    """
    winners: Dict[Tuple[str, str], RunResult] = {}
    by_key: Dict[Tuple[str, str], List[RunResult]] = {}
    for r in results:
        by_key.setdefault((r.file, r.kind), []).append(r)
    for key, lst in by_key.items():
        winners[key] = min(lst, key=lambda x: x.median)
    return winners

def _write_markdown(
    results: List[RunResult],
    overall: Dict[str, float],
    exists_pat: str,
    fake_pat: str,
    out: Path
) -> None:
    """
    Write results.md driven purely by measurements:
    - winners per file for existing/non-existent patterns;
    - overall ranking (smaller median is better);
    - auto-generated conclusions (no hardcoded claims).
    """
    winners = _summarize_per_file(results)  # key: (file, kind) -> RunResult
    overall_sorted = sorted(overall.items(), key=lambda kv: kv[1])  # (algo, median)
    fmt_ms = lambda s: f"{s*1000:.3f} ms"
    TOL = 1e-9  # tie tolerance in seconds

    # index by (file, kind)
    by_file_kind: Dict[Tuple[str, str], List[RunResult]] = {}
    for r in results:
        by_file_kind.setdefault((r.file, r.kind), []).append(r)

    def _leaders(lst: List[RunResult]) -> List[RunResult]:
        """Return all leaders within tolerance of the best median."""
        if not lst:
            return []
        m = min(x.median for x in lst)
        return [x for x in lst if abs(x.median - m) <= TOL]

    lines: List[str] = []
    lines.append("# Comparison of Substring Search Algorithms")
    lines.append("")
    lines.append("## Experiment Setup")
    lines.append(f"- **Pattern (existing)**: `{exists_pat}`")
    lines.append(f"- **Pattern (non-existent)**: `{fake_pat}`")
    lines.append("")
    lines.append("## Winners per File (by median)")
    for (fname, kind), r in winners.items():
        # keep 'kind' label for traceability; you can rename to 'existing'/'non-existent' if desired
        lines.append(f"- **{fname}** · **{kind}** → *{r.algo}* ({fmt_ms(r.median)})")
    lines.append("")
    lines.append("## Overall Ranking (smaller median is better)")
    for rank, (algo, med) in enumerate(overall_sorted, 1):
        lines.append(f"{rank}. **{algo}** — {fmt_ms(med)}")
    lines.append("")

    lines.append("## Conclusions")

    files = sorted({f for (f, _) in by_file_kind.keys()})
    for fname in files:
        ex_leaders = _leaders(by_file_kind.get((fname, "exists"), []))
        fk_leaders = _leaders(by_file_kind.get((fname, "fake"), []))

        if ex_leaders:
            if len(ex_leaders) == 1:
                lines.append(f"- For **{fname}** (existing pattern) the fastest is *{ex_leaders[0].algo}* ({fmt_ms(ex_leaders[0].median)}).")
            else:
                algos = ", ".join(sorted({x.algo for x in ex_leaders}))
                med = ex_leaders[0].median
                lines.append(f"- For **{fname}** (existing pattern) **tie** between: *{algos}* (≈ {fmt_ms(med)}).")
        if fk_leaders:
            if len(fk_leaders) == 1:
                lines.append(f"- For **{fname}** (non-existent pattern) the fastest is *{fk_leaders[0].algo}* ({fmt_ms(fk_leaders[0].median)}).")
            else:
                algos = ", ".join(sorted({x.algo for x in fk_leaders}))
                med = fk_leaders[0].median
                lines.append(f"- For **{fname}** (non-existent pattern) **tie** between: *{algos}* (≈ {fmt_ms(med)}).")

    if overall_sorted:
        best_med = overall_sorted[0][1]
        best_algos = [algo for (algo, med) in overall_sorted if abs(med - best_med) <= TOL]
        if len(best_algos) == 1:
            lines.append(f"- **Overall**, the most stable algorithm is *{best_algos[0]}* (median {fmt_ms(best_med)} across all cases).")
        else:
            lines.append(f"- **Overall**, there is a **tie** between: *{', '.join(best_algos)}* (≈ {fmt_ms(best_med)}).")

    lines.append("")
    out.write_text("\n".join(lines), encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description="Benchmark substring search algorithms.")
    parser.add_argument(
        "--files",
        nargs="+",
        default=["стаття 1.txt", "стаття 2 (1).txt"],
        help="Paths to UTF-8 text files."
    )
    parser.add_argument("--exists", type=str, default=None, help="A substring that does exist in the text.")
    parser.add_argument("--fake", type=str, default=None, help="A substring that is guaranteed to be absent.")
    parser.add_argument("--repeats", type=int, default=9, help="Number of timeit repeats (timeit.repeat).")
    parser.add_argument("--warmup", type=int, default=2, help="Number of warm-up runs (timeit).")
    parser.add_argument("--number", type=int, default=1, help="Number of calls per timeit run (stabilizes very fast cases).")
    parser.add_argument("--outdir", type=str, default=".", help="Output directory for results.")
    args = parser.parse_args()

    files = [Path(p) for p in args.files]
    for f in files:
        if not f.exists():
            raise FileNotFoundError(f"File not found: {f}")

    results, overall, used_exists, used_fake = benchmark(
        files=files,
        exists=args.exists,
        fake=args.fake,
        repeats=args.repeats,
        warmup=args.warmup,
        number=args.number,
    )

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    _write_csv(results, outdir / "results.csv")
    _write_markdown(results, overall, used_exists, used_fake, outdir / "results.md")

    # short console summary
    winners = _summarize_per_file(results)
    print("\nWinners per file (by median):")
    for (fname, kind), r in winners.items():
        print(f"- {fname:20s} · {kind:7s} → {r.algo:11s}  median={r.median*1000:.3f} ms")

    overall_sorted = sorted(overall.items(), key=lambda kv: kv[1])
    print("\nOverall ranking (smaller median is better):")
    for rank, (algo, med) in enumerate(overall_sorted, 1):
        print(f"{rank}. {algo:11s}  median={med*1000:.3f} ms")

if __name__ == "__main__":
    main()
