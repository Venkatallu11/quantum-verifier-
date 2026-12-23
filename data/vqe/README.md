# VQE evidence through Task 99

[Source revision](https://github.com/Venkatallu11/quantum-chemistry-vqe/tree/7c5ec0c9b9962427ca406f90ba0cd5cbc2d54b5b/research/forging)
on `research/forging-85-92`. The audit reports evidence and never authorizes hardware.

## Where the work stopped

* **H4 hardware.** The [Task 73 analysis](https://github.com/Venkatallu11/quantum-chemistry-vqe/blob/7c5ec0c9b9962427ca406f90ba0cd5cbc2d54b5b/vqe/task73_hw_analysis_results.json)
  is copied unchanged. It covers 81 new and three reused Forte Enterprise 1 circuits.
  The frame-free correction reduced absolute error from 23.837 to 3.461 kcal/mol,
  above the 1 kcal/mol benchmark. The 0.864 estimate used exact-state information.
  This audit checks coverage and reads point estimates. It does not refit raw counts.
* **Tasks 85–92.** A projected H4 reanalysis reached 0.00245 with classical refinement,
  but a classical Krylov control did better. H8 interference signs helped diagnose
  reconstruction without establishing an energy advantage.
* **Tasks 93–95.** Full classical spin-density updates improved the H8 solver.
  Computing the full density requires access to the state coefficients.
* **Tasks 96–99.** The sampled alternative estimates selected coherences with 38 masks,
  shrinks noisy entries using population bounds and averages later updates. Nine updates
  each use 944 + 38 × 64 = 3,376 simulated shots, matching the population control.
  These are idealized samples from computed probabilities. The stress test mixes in
  2% uniform density. Neither panel measures device noise.

## Replayed H8 results

Mean absolute energy errors and gains in kcal/mol. Positive gain means lower
candidate error. The classical column uses weight 0.5 on fresh and 0.75 on
stress, matching each panel's source comparison. Population weights are 0.75
and 1 respectively. Weight 1 was the best of three stress settings by mean error.

| Panel | Candidate | Population | Random signs | Classical | Gain vs population (95% CI) |
|---|---:|---:|---:|---:|---:|
| Fresh | 0.228090 | 0.232759 | 0.238091 | 0.221974 | 0.004669 (0.003959 to 0.005383) |
| Stress | 0.228129 | 0.232542 | 0.237990 | 0.222448 | 0.004413 (0.003554 to 0.005283) |

Each CSV contains six spacings × 100 paired seeds (5000–5099 or 9000–9099).
Average across spacings within seed, then bootstrap those 100 paired means
10,000 times. Intervals condition on these spacings and do not adjust for
multiple comparisons or control selection. Repeated classical values are deterministic.

Removing any one spacing left at least 0.002691 fresh and 0.001732 stress
mean gain (rounded). At 1.98 Å the candidate lost by 0.012856 and 0.018810.
At 2.025 Å under stress, 77 vs 67 draws fell below 0.25, with a paired
difference interval of −2 to +22 percentage points. At 2.08 Å zero stress
candidate draws passed. The overall gain does not establish quantum advantage.

**Next experiment.** Freeze the solver and compare exact selected entries,
sampled entries, population-only and full density near 1.98 Å on new spacings.
Test whether the mask selection itself explains the loss before adding shots.

## Reproduce

From the verifier root with NumPy installed, run

```sh
python -m core.vqe
python -m unittest discover -s tests -p test_vqe.py
```

To repeat the simulations with Python 3.12, NumPy 2 and SciPy 1.17, use a
separate clean VQE checkout at the pinned revision. The runner overwrites
its generated work directories. Set VQE to the checkout's absolute path.

```sh
(cd "$VQE/research/forging" && python -c 'from spin_run import fresh, run; [run(d) for d in fresh]')
python -m core.vqe --checkout "$VQE"
```

The CLI reads local result files only. MCP always uses the bundled snapshot.
The two CSVs retain four error columns from each regenerated panel. See
`PANELS` and `extract` in [core/vqe.py](../../core/vqe.py) for exact mappings.
The fresh classical reference comes from column five of controls.txt.
Compare against [spin.csv](https://github.com/Venkatallu11/quantum-chemistry-vqe/blob/7c5ec0c9b9962427ca406f90ba0cd5cbc2d54b5b/research/forging/results/spin.csv)
using avg_bounded on fresh and bounded on stress.
