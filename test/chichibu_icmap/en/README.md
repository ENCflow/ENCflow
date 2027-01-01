# test/chichibu_icmap — Map-file values are not shifted by the window origin under a windowed domain mask (regression and water balance)

> English mirror of test/chichibu_icmap/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check runs the Chichibu basin, whose basin-mask window does not start at the grid origin (1, 1), for 1 hour with
a map file of the interception ratio, compares `Log.txt` with the reference, and compares the domain-mean storage S with
the water balance of the effective rain. It confirms that the values of a map file read over the whole domain are not
shifted by the window origin when they are distributed to the bands. The serial run matches the reference in every
digit, and S matches the water balance to the printed digits. Interception is described under "Rainfall interception" in
[Rainfall and Meteorology](../../../docs/en/users_guide/forcing.md).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: grid and interception map, interception ratio along the columns, rain](figs/setup.webp)

**Figure 1** Setup. (a) The whole grid and the map of the interception ratio α (lighter outside the basin). The dashed
box is the allocated extent of the band arrays; its origin is (76, 14). (b) Interception ratio along the columns: α of
the map file, and the α a band receives when the distribution is shifted by the window origin. The dotted lines are the
basin means. (c) Rain, uniform over the basin. The model updates the intensity every minute and holds it in between.

| Item | Value |
|---|---|
| Terrain | Chichibu basin, 100 m grid of 560 × 300 (the same terrain, basin mask and channel cells as [test/chichibu](../../chichibu/en/README.md); reads `../chichibu/data_chichibu`) |
| Window | computed window: columns 78–499, rows 16–295 (columns and rows of the active cells ± 1). The allocated extent of the band arrays is that ± a halo of 2: columns 76–501, rows 14–297 |
| Interception | fixed interception ratio (`f_icmodel = 1`). The map `Chichibu_100m_icalpha.txt` is a gradient along the columns, α(i) = 0.8 (i − 1)/(nx − 1), with a basin mean of 0.432 |
| Rain | uniform over the basin. A triangle 0 → 200 → 0 mm/h (100 mm in total over 1 hour). The intensity is updated every minute (the default `dt_prupdate`) |
| Boundaries | the default walls (no water leaves the domain) |
| Computation | dynamic wave (`f_govequation = 0`; all terms), Δt = 2.5 s, 1 hour. Roughness 0.02 in the channel cells, 0.15 elsewhere |
| Output | `Log.txt` every 10 minutes (S with all significant digits, plus the column of the largest unit discharge Q_max). Two probes and four transects are recorded every minute (not used for judging) |

**The distribution pathway.** Rank 0 reads the interception map into a temporary array over the whole domain,
`(1:nx, 1:ny)`, and `par_scatter_cell` distributes it to the band of each rank. The maps of initial snow, ice
thickness, conduits, Green-Ampt, salt water, water quality, meteorology, driftwood, debris and BMI set_value are
distributed by the same procedure. If it is mixed up with the procedure for window-shaped arrays `(ish:, jwh1:)`
(`par_scatter_win`), each band receives values shifted by (ish − 1, jwh1 − 1) (developer.md §12, §82). In a run
whose allocated extent starts at (1, 1) (a window near the edge of the grid), the shift is 0 and cannot be seen.

## Theory

**What the run is compared with.** There are two comparisons: the reference `Log.txt` (made after a person checked the
results), and the following water balance of the domain-mean storage S. The water balance confirms, independently of
the reference, that the values of the map file are distributed correctly.

**Water balance.** All boundaries are walls, and there is neither infiltration nor evaporation, so all the rain that
falls on the basin, minus what interception removes, is stored in the basin. The fixed interception ratio removes the
fraction $`\alpha`$ of the precipitation $`P`$ of each cell ($`P_{out} = (1 - \alpha)P`$;
§1 of [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md)). With rain uniform over
the basin, S depends only on the basin-mean interception ratio $`\bar\alpha`$.

```math
S(t) = \frac{1}{N}\sum_{c=1}^{N} h_c(t) = (1 - \bar\alpha)\,P(t),
\qquad
\bar\alpha = \frac{1}{N}\sum_{c=1}^{N} \alpha_c = 0.432
```

At 1 hour, $`S = (1 - 0.432) \times 100\ \mathrm{mm} = 56.80\ \mathrm{mm}`$.

**Intensity held for each minute.** The model evaluates the rain intensity $`I(t)`$ every minute ($`\Delta t_p`$) at
the end of the updating step, $`t_n + \Delta t`$, and holds it until the next update. The cumulative rain the model
applies is the following, and item 2 compares with this $`P_{\mathrm{held}}`$ (with consistent units of $`I`$ and time).

```math
P_{\mathrm{held}}(t) = \sum_{n=0}^{m-1} I(t_n + \Delta t)\,\Delta t_p + I(t_m + \Delta t)\,(t - t_m),
\qquad
t_n = n\,\Delta t_p,
\quad
m = \left\lfloor t / \Delta t_p \right\rfloor
```

On the rising side of the triangle this intensity is smaller than the mean over the interval, so the cumulative rain lags slightly behind the integral
of the piecewise-linear intensity. On the falling side it runs slightly ahead, and the two cancel exactly at 1 hour. At
times $`t_k`$ on whole minutes the difference is as follows ($`T`$ = 60 minutes, $`|dI/dt|`$ = 200 mm/h per
30 minutes).

```math
S(t_k) - (1 - \bar\alpha)\,P(t_k) = -(1 - \bar\alpha)\left(\frac{\Delta t_p}{2} - \Delta t\right)\left|\frac{dI}{dt}\right|\min(t_k,\ T - t_k)
```

This is −0.87 mm at 30 minutes and −0.29 mm at 10 and 50 minutes.

**If the map were shifted.** If each band received values shifted by (ish − 1, jwh1 − 1) = (75, 13), the interception
ratio of cell (i, j) would be α(i − 75), because α is a gradient along the columns. The basin mean would fall to 0.325,
and S at 1 hour would grow by 19 %.

```math
\frac{S'(T)}{S(T)} = \frac{1 - \bar\alpha'}{1 - \bar\alpha} = \frac{1 - 0.325}{1 - 0.432} = 1.19
```

The interception ratio is a gradient rather than a uniform value so that a shift shows in the results.

| Symbol | Meaning | Unit |
|---|---|---|
| $`S`$ | domain-mean storage (mean depth over the active cells; S of `Log.txt`) | m |
| $`N`$, $`h_c`$ | number of active cells (71,486) and the depth of cell $`c`$ | —, m |
| $`\alpha_c`$, $`\bar\alpha`$ | interception ratio of cell $`c`$ and its basin mean | — |
| $`\bar\alpha'`$, $`S'`$ | basin-mean interception ratio and storage with a shifted map | —, m |
| $`P`$, $`I`$ | cumulative rain and rain intensity | mm, mm/h |
| $`P_{\mathrm{held}}`$ | cumulative rain the model applies (intensity held for each minute) | mm |
| $`\Delta t_p`$, $`\Delta t`$ | update interval of the rain (60 s) and time step (2.5 s) | s |
| $`T`$ | duration of the rain (60 minutes) | s |
| ish, jwh1 | first column and row of the allocated extent of the band arrays (76, 14) | — |

## Pass criteria

`Run.sh` makes two judgements, and the run passes if both hold.

**1. Agreement with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number of `result/Log.txt` is
compared with the number at the same position in `reference/Log.txt`. $`a`$ is the run value, $`b`$ the reference
value, and $`q`$ the last printed digit of that number ($`10^{-14}`$ m for S, $`10^{-4}`$ m for h_max, and so on).
Every number must satisfy the following (ULP = 0, RTOL = 0: all printed digits agree).

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

If `param.txt` differs from `reference/param.txt`, the comparison stops as impossible.

**2. Agreement with the water balance** (`Check_icmap.py`). At every 10-minute row $`t_k`$ of `Log.txt` (7 rows from 0
to 60 minutes), S must match the water balance of the Theory section. $`\bar\alpha`$ is the map file averaged over the
valid cells of the basin mask.

```math
\max_k \left| S(t_k) - (1 - \bar\alpha)\,P_{\mathrm{held}}(t_k) \right| \le 10^{-9}\ \mathrm{m}
```

The tolerance of $`10^{-9}`$ m is far looser than the digits to which double precision agrees (the last printed digit,
$`10^{-14}`$ m), and far smaller than the difference a map shifted by the window origin would make
($`1.07 \times 10^{-2}`$ m at 1 hour). This judgement does not change when the reference changes.

`Run_MPI.sh N` compares an N-rank run (2 by default) with the same serial reference under the same condition, and makes
the same water-balance judgement.

## Results

![Results: storage and effective rain, residual of the water balance, largest depth, largest unit discharge](figs/result.webp)

**Figure 2** (a) Domain-mean storage S. Open circles are the reference, dots the run. The solid line is the water
balance with the correct α, the dashed line the water balance with a shifted map. (b) The difference between S and the
water balance $`(1 - \bar\alpha)P`$. The line is the prediction from the intensity held for each minute; item 2 looks
at the difference between the dots and the line. (c) Largest depth. (d) Largest unit discharge.

| Time | S (m) | h_max (m) | V_max (m/s) | Q_max (m²/s) | Difference from the reference | Difference from the water balance (m) |
|---|---|---|---|---|---|---|
| 0:30 | 0.02753346125213 | 0.9566 | 7.2529 | 1.2783 | 0 (all digits match) | 4.5e-15 |
| 1:00 | 0.05680255616484 | 6.4294 | 17.9024 | 31.7551 | 0 (all digits match) | 3.5e-15 |

- The serial run matches the reference in every digit of all 7 rows and all columns (item 1).
- At every output time S matches the water balance with the intensity held for each minute within
  $`4.5 \times 10^{-15}`$ m (item 2; Figure 2 (b)). The difference is smaller than the last printed digit of S
  ($`10^{-14}`$ m).
  - At 1 hour it equals the effective rain of 56.80 mm.
- If the map were shifted by the window origin, S at 1 hour would grow by 19 % according to the water balance (dashed
  line in Figure 2 (a)). developer.md §82 records that S grew by 20 % in the shifted run. Both item 1 (ULP = 0) and
  item 2 (a difference of $`1.07 \times 10^{-2}`$ m at 1 hour) clearly tell this difference apart.

## Limitations

- Of the map-file pathways, only the interception ratio is exercised by a run. The other maps that use the same
  procedure (snow, ice thickness and so on) are not run individually.
- α varies only along the columns, so a shift in the rows alone would not show. The check relies on the shift in the
  columns (75 columns).
- Comparison with the reference (item 1) detects that the results have changed. The water balance (item 2) is evidence
  only for S; the evidence that h_max, V_max and Q_max are correct is the check a person made when the reference was
  created.
- The water balance looks only at the basin mean, so it does not detect a distribution error that leaves the mean
  interception ratio unchanged (cells swapped, for example).
- The boundaries are walls and no water leaves the basin within 1 hour. The outflow is not checked.
- Only the 10-minute rows of `Log.txt` are compared. The probe and transect records and the map outputs are not.

## How to run

```
make
./Run.sh            # serial (about 1 minute). Compares Log.txt with the reference (ULP = 0) and judges the water balance
./Run_MPI.sh 2      # MPI (2 ranks; 4 ranks with ./Run_MPI.sh 4)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

The reference is recreated with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of
CLAUDE.md).

| File | Contents |
|---|---|
| `param.txt` | parameters. The terrain, basin mask, channel cells and interception map are read from `../chichibu/data_chichibu` |
| `Run.sh`, `Run_MPI.sh` | run, compare with the reference (item 1) and judge the water balance (item 2) |
| `Check_icmap.py` | item 2 (water balance; standard library only; builds $`\bar\alpha`$ and $`P_{\mathrm{held}}`$ from `param.txt` and the map file) |
| `reference/` | the `Log.txt` and `param.txt` compared against, and the build record (`env/`) |
| `Fig.py` | Figures 1 and 2 |
| `result/` | results (`Log.txt`, depth every 10 minutes, `probes/`, `fluxes/`) |

## Related documents

- [Rainfall and Meteorology](../../../docs/en/users_guide/forcing.md) — settings of rainfall interception
  (`&list_intercept`) and precipitation (`&list_precip`)
- [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) §1 — the formula and
  default of the fixed interception ratio
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — the columns of `Log.txt` (definition of S)
- [test/chichibu](../../chichibu/en/README.md) — regression case of the same basin (without interception)
- developer.md §82 (window reading, and this regression and its fix), §11 and §12 (band and window arrays, mixing up
  the distribution procedures)
