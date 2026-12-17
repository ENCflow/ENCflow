# test/berode — Bank erosion (f_berode) and its coupling with fixation and slump blocks

> English mirror of test/berode/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A dam-break flow in a straight channel between dry banks checks bank erosion, which makes neighbouring cells higher
than the water surface (bank faces) retreat by the shear stress at the toe. There is no comparison with an analytic
solution: the criteria are the conservation of sediment volume, that only the two bank rows next to the channel are
eroded, and the linearity of the erosion law in the coefficient K_b. The test also checks the bank coefficient of
fixation (`f_fixation`) and the shielding by slump blocks (the bank mode of `f_rockfall`). The equations are in the
[sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3.

Doubling K_b makes the volume lost from the banks 1.996 times larger (the criterion is 2 ± 2 %). With fixation also
acting on the banks, they are hardly eroded (1.3e-4 times kb1), and with the toe covered by slump-block talus the bank
erosion is 0.006 times that without shielding.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, long section and cross-section of the bank](figs/setup.webp)

**Figure 1** Setup. (a) Plan. Dry banks 2 m above the bed flank a channel 10 m wide, with walls on all sides. The
initial depth is 1.0 m and 0.2 m on either side of x = 30 m, and the step in the water surface is released at t = 0.
The two yellow rows are the banks next to the channel, the only place where bank erosion should act. (b) Long section
of the channel. (c) Cross-section near the north bank. The ground of the bank cell b is higher than the water surface
of the toe cell w, so the edge between b and w is a bank face. The dashed line is the critical height H_c of collapse
in the slump configurations.

| Item | Value |
|---|---|
| Domain, grid | 60 m × 20 m (60 × 20 cells, Δx = Δy = 1 m); walls on all sides |
| Channel | 10 m wide (rows 6–15); bed slope 0.002 (higher in the west) |
| Banks | dry ground 2 m above the channel bed (rows 1–5 and 16–20) |
| Initial | depth 1.0 m in the channel for x ≤ 30 m and 0.2 m for x > 30 m; the banks are dry |
| Roughness | n = 0.03 |
| Bed load | Ashida–Michiue, d50 = 1 mm, τ*c = 0.05, submerged specific gravity 1.65, porosity λ = 0.4, limit of bed change per update `fluv_dzmax` = 0.05 m, soil thickness 10 m |
| Bank erosion | `f_berode = 1`, τ*c,b = 0.05, m = 1, K_b = 1e-5 m/s (kb1) and 2e-5 m/s (kb2) |
| Time | dt = 0.05 s, 60 s; the bed is updated every step |
| Output | H, Z, Sd (and Ht for slump and slump0) at 0 and 60 s into `result_<configuration>/`; the final state into `save_<configuration>/state.dat` |

The ground and the flow are the same as in [test/bankface](../../bankface/en/README.md) (`make_init.py` has the same
contents as bankface's). There are six configurations.

| Configuration | Difference | Criteria |
|---|---|---|
| kb1 | K_b = 1e-5 m/s | 1, 2, 3, 4 |
| kb2 | K_b = 2e-5 m/s | 1, 2, 3, 4 |
| fix0 | kb1 + fixation (T_fix = 0.001 h, c_τ = 100); bank increment ratio c_τ,b = 0 (`fix_ctau_bank = 0`) | 5 |
| fix1 | as fix0 with c_τ,b = c_τ (`fix_ctau_bank = −1`; default) | 5 |
| slump | kb1 + the bank mode of rockfall and talus (`f_rockfall = 1`, `rf_bank = 1`, H_c = 1.5 m, talus angle of repose 35°) + shielding h_cover = 0.1 m | 6, 7, 8 |
| slump0 | as slump without shielding (h_cover = 0) | 6, 7 |

## Theory

**Bank faces and the retreat rate.** An edge between a wet cell w and a neighbour b whose ground is at or above the
water surface $`z_w + h_w`$ is called a bank face (bed load does not cross it; developer.md §84.2). A bank face
retreats at a rate $`E_b`$ set by how far the dimensionless shear stress of the toe cell w, $`\tau_{*w}`$, exceeds the
critical value of the bank, and the eroded volume moves to the toe.

```math
E_b = K_b\,\max\!\left(\frac{\tau_{*w}}{\tau_{*c,b}} - 1,\ 0\right)^{m},
\qquad
Q_{b\to w} = (1-\lambda)\,E_b\,h_w\,L_k
```

By the definition of a bank face, the submerged bank height is always the toe depth $`h_w`$. $`Q_{b\to w}`$ is a flux
of solid volume; through the Exner equation it lowers the ground of the bank cell and puts the same volume on the toe
cell (later carried by bed load). The lowering of a bank per edge and update is capped by `fluv_dzmax`. K_b is a
calibration value; there is no standard value in the literature, so it has no default (developer.md §84.4).

**What is compared.** There is no analytic solution; the test checks the following properties. In a closed domain no
sediment leaves, so the sum of the ground changes is zero. The soil thickness $`s_d`$ moves with the ground (co-moving
update), so $`s_d - s_{d0} = z - z_0`$. For the same toe shear stress, the retreat is proportional to K_b, so the ratio
of the volumes lost with 2K_b and K_b is close to 2.

```math
\sum_{i,j}\left(z_{i,j} - z_{0,i,j}\right) = 0,
\qquad
\frac{V(2K_b)}{V(K_b)} \approx 2,
\qquad
V = -\sum_{\mathrm{bank}}\Delta z\,\Delta x\,\Delta y
```

**Bank coefficient of fixation.** The degree of fixation $`a`$ of a dry cell grows toward 1 with the time constant
$`T_{\mathrm{fix}}`$ and raises the critical value of the bank (developer.md §84.13).

```math
a \leftarrow 1 - (1 - a)\,e^{-\Delta t/T_{\mathrm{fix}}},
\qquad
\tau_{*c,b} \;\to\; \tau_{*c,b}\left(1 + c_{\tau,b}\,a_b\right)
```

With $`T_{\mathrm{fix}}`$ = 0.001 h (3.6 s), $`a`$ of the dry banks approaches 1 within seconds. With
$`c_{\tau,b}`$ = 100 the critical value becomes about 5, and the toe shear stress cannot erode the banks. With
$`c_{\tau,b}`$ = 0 the critical value of the banks does not change, and the channel cells are always wet with
$`a = 0`$, so fix0 is the same computation as kb1.

**Slump blocks.** A cohesive bank fails in blocks when the height of its face exceeds a limit; the fallen blocks
cover the toe and stop bank erosion until the flow carries them away (Asahi et al.[^asahi13], Parker et al.[^parker11]).
In the bank mode, the excess of the step $`z_b - z_w`$ over the critical height $`H_c`$ moves to the toe by
$`\mathrm{relax}\cdot(z_b - z_w - H_c)/16`$ per update, and the moved volume is stacked as talus of thickness $`h_t`$
(steps below the water surface do not collapse). The talus decreases by outflows such as bed load (removal of the
blocks), and at a toe with talus the shear stress reaching the bank face is reduced.

```math
\tau_{*w} \;\to\; \tau_{*w}\left(1 - \frac{h_t}{h_{\mathrm{cover}}}\right)^{+}
```

This is the grid form of the block-cover coefficient of Asahi et al.[^asahi13], written with the ratio of talus
thickness to block size (developer.md §84.17). The volume left as talus is smaller than the total collapse by the amount
removed.

| Symbol | Meaning | Unit |
|---|---|---|
| $`z`$, $`z_0`$, $`\Delta z`$ | ground level, initial ground level, their difference | m |
| $`s_d`$, $`s_{d0}`$ | soil thickness and its initial value (10) | m |
| $`h_w`$ | depth of the toe cell (submerged bank height) | m |
| $`\tau_{*w}`$ | dimensionless shear stress of the toe cell | — |
| $`\tau_{*c,b}`$ | critical dimensionless shear stress of the bank (0.05) | — |
| $`E_b`$, $`K_b`$, $`m`$ | bank retreat rate, erosion rate coefficient, exponent (1) | m/s, m/s, — |
| $`Q_{b\to w}`$ | flux of solid volume from the bank to the toe | m³/s |
| $`L_k`$ | passage width of the edge | m |
| $`\lambda`$ | porosity (0.4) | — |
| $`V`$ | volume lost from the banks (sum over the two bank rows next to the channel) | m³ |
| $`a`$, $`a_b`$ | degree of fixation, and that of the bank cell | — |
| $`T_{\mathrm{fix}}`$, $`c_{\tau,b}`$ | time constant of fixation and the bank increment ratio | h, — |
| $`H_c`$ | critical height of collapse of a bank face (1.5) | m |
| $`h_t`$, $`h_{\mathrm{cover}}`$ | talus thickness and the thickness that fully shields the bank face (0.1) | m |

## Pass criteria

`Check_berode.py` reads the ground level $`z`$ and the soil thickness $`s_d`$ from `save_<configuration>/state.dat` and
forms the difference $`\Delta z`$ from `zinit.txt`. The banks next to the channel are the 120 cells of rows 5 and 16;
the banks away from it are rows 1–4 and 17–20. Each item is judged by the following inequality.

**1. Volume is conserved** (kb1, kb2). The sum is over all cells.

```math
\left|\sum_{i,j}\Delta z_{i,j}\right| < 10^{-9}\ \mathrm{m^3}
```

**2. Only the banks next to the channel are eroded** (kb1, kb2).

```math
\Delta z < 0\quad(\text{all 120 cells of rows 5 and 16}),
\qquad
\max_{\text{rows 1–4, 17–20}}\left|\Delta z\right| = 0
```

**3. The erosion law is linear in K_b** (kb1 and kb2). $`V`$ is the volume lost from rows 5 and 16.

```math
\left|\frac{V_{\mathrm{kb2}}}{V_{\mathrm{kb1}}} - 2\right| < 0.04
```

**4. The co-moving update holds** (kb1, kb2).

```math
\max_{i,j}\left|\left(s_{d,i,j} - 10\right) - \Delta z_{i,j}\right| < 10^{-10}\ \mathrm{m}
```

**5. The bank coefficient of fixation works** (fix0, fix1). The ground of fix0 equals kb1 exactly, and the banks of
fix1 are hardly eroded.

```math
\max_{i,j}\left|z^{\mathrm{fix0}}_{i,j} - z^{\mathrm{kb1}}_{i,j}\right| = 0,
\qquad
V_{\mathrm{fix1}} < 0.05\,V_{\mathrm{kb1}}
```

**6. Conservation holds with slump blocks too, and talus lies only at the toe** (slump, slump0). In addition to the
inequalities of items 1 and 4, `result_<configuration>/Ht9998.txt` (the final talus thickness $`h_t`$) is checked.

```math
\min_{i,j} h_t \ge 0,
\qquad
\max_{\text{outside the channel (not rows 6–15)}} h_t = 0
```

**7. Talus shields the bank from erosion** (slump and slump0). $`B`$ is the bank-erosion ledger of `Screen.log`
(`bank erosion moved`).

```math
B_{\mathrm{slump}} < 0.1\,B_{\mathrm{slump0}}
```

**8. Talus is carried away** (slump). $`R`$ is the rockfall ledger (`rockfall moved`; bulk volume).

```math
0 < \sum_{i,j} h_{t,i,j}\,\Delta x\,\Delta y < R_{\mathrm{slump}}
```

There is no comparison with a reference.

## Results

![Results: profile of bank lowering, values of the criteria, cross-section after collapse, talus at the toe](figs/result.webp)

**Figure 2** After 60 s. (a) Ground change of the north bank row next to the channel (the south row is the same). The
dashed kb2 divided by 2 lies on kb1. (b) Values of criteria 3, 5, 7 and 8 (dots) and their limits (bars). Criterion 3
is drawn in the equivalent form $`\lvert V_{\mathrm{kb2}}/V_{\mathrm{kb1}}/2 - 1\rvert < 0.02`$. (c) Cross-section of
slump at x = 15.5 m. The 2 m banks collapse and the step falls to H_c. (d) Talus thickness at the toe (the north row of
the channel).

| Configuration | Σ(z − z₀) (m³) | Bank loss V (m³) | Δz of the banks next to the channel (mm) | Co-moving difference (m) | Result |
|---|---:|---:|---|---:|---|
| kb1 | −1.0e-13 | 0.36568 | −5.96 to −0.07 | 0 | pass (1, 2, 4) |
| kb2 | −1.2e-13 | 0.72985 | −11.88 to −0.14 | 1.8e-15 | pass (1, 2, 4); ratio 1.9959 (3) |
| fix0 | −1.0e-13 | 0.36568 | same as kb1 (z difference 0) | — | pass (5) |
| fix1 | −6.7e-13 | 0.00005 | −0.01 to 0 | — | pass (5; 1.3e-4 times kb1) |

| Configuration | Σ(z − z₀) (m³) | Co-moving difference (m) | Rockfall ledger R (m³) | Bank-erosion ledger B (m³) | Final talus Σht (m³) | Result |
|---|---:|---:|---:|---:|---:|---|
| slump | −3.6e-13 | 1.8e-15 | 30.447 | 0.00149 | 20.717 | pass (6, 7, 8) |
| slump0 | +2.9e-13 | 1.8e-15 | 30.301 | 0.26594 | 20.570 | pass (6; control of 7) |

- All 120 bank cells next to the channel are eroded and the banks away from it do not move at all. The lowering is
  largest near the initial step in the water surface (x = 31.5 m; −5.96 mm for kb1) and smallest at the ends of the
  domain (−0.07 mm).
- The loss ratio is 1.9959; its deviation from 2 ($`\lvert V_{\mathrm{kb2}}/V_{\mathrm{kb1}}/2 - 1\rvert`$ = 0.0021) is
  a tenth of the tolerance. With twice K_b more sediment accumulates at the toe and the flow changes slightly, so the
  ratio is slightly below 2.
- The ground of fix0 does not differ from kb1 by a single bit. The bank loss of fix1 is 5e-5 m³: the banks are eroded
  only in the first few steps, while their $`a`$ is still small.
- In slump and slump0 the 2 m banks exceed H_c = 1.5 m and collapse at once; the bank rows move by −0.254 m on
  average and the toe rows by +0.251 m. After the collapse the step is 1.47–1.50 m high, matching H_c (Figure 2 (c)).
- Talus lies only in the toe rows, 0.10–0.25 m thick after 60 s. It is thinnest near the initial step
  (x = 31–33 m), where the flow is fastest. Of the 30.45 m³ that collapsed, outflows such as bed load have carried away
  9.73 m³ (criterion 8: 20.717 < 30.447).
- With shielding (slump), the talus at the toe stays at or above h_cover = 0.1 m along the whole reach (minimum
  0.100 m), and the bank faces are fully shielded. The bank-erosion ledger is 0.0056 times that without shielding
  (limit of criterion 7: 0.1). The bank erosion of slump0 without shielding (0.266 m³) is smaller than that of kb1
  without collapse (0.366 m³).
- The minimum talus of slump only just reaches h_cover; with a slightly stronger flow the shielding would become
  partial. The test does not judge the amount of bank erosion under partial shielding.

## Limitations

- The form of the erosion law and the value of K_b are not checked (K_b is a calibration value). The test looks only
  at properties of the discretisation: conservation, selectivity and linearity.
- The flow is a 60 s dam break, and the toe shear stress changes with time. There is no comparison with the retreat
  rate $`E_b`$ itself under a constant shear stress.
- The banks are straight and aligned with the grid axes. Bank retreat in bends is seen in the example
  [examples/meander](../../../examples/meander/en/README.md).
- Fixation is used only in the extreme setting where $`a`$ of the banks reaches 1 at once (T_fix = 3.6 s); the amount of
  bank erosion while $`a`$ grows is not judged. Fixation itself is checked by [test/fixation](../../fixation/en/README.md).
- The critical height of collapse (1.5 m) is lower than the initial bank step (2 m), and the collapse stops when the
  step matches H_c. The sequence of a meandering channel, where pool scour makes the step higher until it collapses,
  is not checked (the example examples/meander, `param_cohesive_slump.txt`).
- The collapse by the angle of repose (`f_repose`) is checked by [test/repose](../../repose/en/README.md), and blocking of
  bed load at bank faces by [test/bankface](../../bankface/en/README.md).

## How to run

```
make
./Run.sh            # serial (6 runs; at most about 1 minute on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Check_berode.py` judges pass or fail. Criteria 7 and 8 read the ledger lines
of `Screen.log`. Each rank prints its own ledger lines, so under MPI the lines of one run are summed. Running two
`Run_MPI.sh` at the same time in the same directory mixes the run blocks and gives a wrong judgement (developer.md
§84.17). `Run.sh` copies the final states to `save_<configuration>_serial/`, and
`Run_MPI.sh` also checks that the MPI `state.dat` and `geomorph_rockfall.dat` are byte-identical to them.

| File | Contents |
|---|---|
| `make_init.py` | generates the ground (`zinit.txt`) and the initial depth (`hinit.txt`); shares the channel rows and dimensions with `Check_berode.py` and `Fig.py` |
| `param_kb1.txt` and 5 others | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | generate the inputs, run the 6 configurations, judge |
| `Check_berode.py` | the pass criteria (items 1–8) |
| `Fig.py` | Figures 1 and 2 |
| `Screen.log` | screen output; criteria 7 and 8 and Figure 2 read its ledger lines of bank erosion and rockfall |
| `result_<configuration>/` | output of H, Z, Sd (and Ht for slump and slump0) at 0 and 60 s |
| `save_<configuration>/state.dat` | final state; used by the criteria and Figure 2 |

## Related documents

- [Sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3 — equations of bank retreat and collapse,
  slump blocks and fixation
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — the parameters `f_berode`, `berode_kb`,
  `berode_tausc`, `berode_m`, `berode_hcover`, `fix_ctau_bank`, `rf_bank`
- developer.md §84.4 (bank erosion and collapse by the angle of repose), §84.13 (bank coefficient of fixation), §84.17
  (slump blocks), §84.2 (blocking at bank faces)
- docs/meander_plan.md §3.3 and §3.3b (design study of bank erosion and slump blocks; Japanese)
- [test/bankface](../../bankface/en/README.md), [test/repose](../../repose/en/README.md),
  [test/fixation](../../fixation/en/README.md), [test/bendsed](../../bendsed/en/README.md)

## References

[^asahi13]: Asahi, K., Shimizu, Y., Nelson, J. and Parker, G. (2013): Numerical simulation of river meandering with self-evolving banks. *J. Geophys. Res. Earth Surf.*, 118(4), 2208–2229. (Slump blocks in §2.3, and the block-cover coefficient of eqs. (27)–(28); developer.md §84.17)
[^parker11]: Parker, G., Shimizu, Y., Wilkerson, G. V., Eke, E. C., Abad, J. D., Lauer, J. W., Paola, C., Dietrich, W. E. and Voller, V. R. (2011): A new framework for modeling the migration of meandering rivers. *Earth Surf. Process. Landforms*, 36(1), 70–86. (A framework that treats the migration of the eroding bank and of the depositing bank with separate relations; checked against the abstract)
