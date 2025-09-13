# String Search Algorithms

Homework for Topic 5 **"Search Algorithms"**.  
The goal is to compare the efficiency of three substring search algorithms:

- **Knuth–Morris–Pratt (KMP)**
- **Rabin–Karp**
- **Boyer–Moore**

---

## Task

1. Implement three substring search algorithms.
2. Compare their performance on two text files:
   - `стаття 1.txt`
   - `стаття 2 (1).txt`
3. Measure execution time for each algorithm using **`timeit`**:
   - for an **existing** substring (present in the text);
   - for a **non-existent** substring (absent from the text).
4. Determine the fastest algorithm for each text separately and overall.
5. Write conclusions in the **`results.md`** file in Markdown format.

---

## How to Run

```bash
# Recommended to run as a module so that relative imports work
python -m src.benchmark \
  --files "стаття 1.txt" "стаття 2 (1).txt" \
  --repeats 9 \
  --warmup 2
```

Options:

* `--exists "string"` — an existing substring (optional, if not provided — automatically selected from the middle of the first file).
* `--fake "string"` — a non-existent substring (optional, if not provided — generated automatically using letters+digits).
* `--number N` — how many calls per single `timeit` measurement (default `1`; increase for very fast cases).
* `--outdir out` — where to save results (`results.csv`, `results.md`).

---

## Results

After running, two files will be generated:

* `results.csv` — table of all measurements (`best_sec`, `median_sec`) for each algorithm, file, and substring type (existing / fake).
* `results.md` — summary in Markdown format:

  * winners for each file (by **median** time);
  * overall ranking of algorithms (smaller median = better);
  * automatically generated **conclusions** based on measurements (no hardcoding).

> Note: times in the report are shown in **milliseconds** (ms), calculated as medians from `timeit.repeat` after the warmup phase.
