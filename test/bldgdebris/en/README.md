# test/bldgdebris — Building destruction and debris (fn_bldgdebris): volume conservation, one-way coupling and void-ratio feedback

> English mirror of test/bldgdebris/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Rain falls on a slope with a slope break (configuration 5 releases a uniform body of water instead); the building stock is
destroyed by the inundation depth or by the load and becomes debris that flows and deposits. The test checks that the debris
volume is conserved among the three ledgers ([Building destruction and debris](../../../docs/en/users_guide/bldgdebris.md)).
Byte comparisons also check that enabling driftwood at the same time does not change the flow and the driftwood (one-way
coupling), that the feedback to the void ratio conserves the water volume, that a run split by a restart continues
unchanged, and that an empty setting gives the same result as the explicitly written defaults. This is a test of
conservation and byte identity, not a comparison with an analytical solution.

The volume residual is 1.1e-11 m³ or less in all 4 configurations (tolerance 1e-9 m³), and the 6 byte comparisons and the
total-storage time series with and without the feedback all agree. With MPI, the results of configurations 1, 2 and 4 are
byte-identical on 1 rank and on 2 and 4 ranks.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: longitudinal section, plan and destruction factor](figs/setup.webp)

**Figure 1** Setup. (a) Longitudinal section. x < 30 m is a slope with tanθ = 0.4 and x ≥ 30 m is flat; walls close all four
sides. Configurations 1–4 rain on dry ground, and configuration 5 places a body of water 1.5 m deep. The cell of column i
(1–60) covers x = i − 1 to i m, and i = 30 is the last slope cell (z = 0.2 m). (b) Plan. Configurations 4 and 5 set the void
ratio of i ≥ 30 to 0.6 (`gv.txt`). (c) Destruction factor a. It grows once the criterion X exceeds the first threshold c₁ and
reaches 1 at the second threshold c₂.

| Item | Value |
|---|---|
| Domain | 60 m × 20 m (60 × 20 cells, Δx = Δy = 1 m); walls on all four sides (closed domain) |
| Ground | `slope_break`: z = 0.4 (30 − x) for x < 30 m (x at cell centres), z = 0 for x ≥ 30 m |
| Roughness | n = 0.03 |
| Forcing, initial state | configurations 1–4: uniform rain of 200 mm/h on dry ground (3.3 mm in 60 s); configuration 5: uniform depth 1.5 m, no rain |
| Building stock | configurations 1–4: 0.01 m³/m² in all cells; configuration 5: 0.3 m³/m² in the cells with gv < 1 (the 620 cells of i ≥ 30; default) |
| Void ratio | configurations 1–3: gv = 1 everywhere; configurations 4 and 5: gv = 0.6 for i ≥ 30 and 1.0 on the slope (`gv.txt`) |
| Debris properties | configurations 1–4: size 5 mm, apparent specific gravity 0.5 (draft 2.5 mm), destruction rate 2e-5 m/s, sinking share 0.3, grounding deposition rate 0.005 m/s, low-speed deposition below 0.01 m/s; configuration 5: defaults (0.3 m, 0.5, 5e-4 m/s, 0, 0.01 m/s, 0.05 m/s) |
| Steep-slope gravity correction | `f_gravity_correction = 2` |
| Time | Δt = 0.02 s, 60 s; the final state is saved in `save*/` (`f_state_save = 1`) |
| Output | in `result*/`: maps every 60 s (H and, depending on the configuration, Bf, Bd, Bs), period maxima (H9999 and others), ledger `bldgdebris.csv` every 5 s |

| Configuration | File | Criterion and thresholds c₁–c₂ | Difference | Checks |
|---|---|---|---|---|
| 1 | `param.txt` | depth 4–8 mm | no feedback (`f_bdgv = 0`) | (1)–(3) |
| 2 / 2′ | `param_dw.txt` / `param_dwonly.txt` | load 2–6 ×10⁻⁴ m³/s² | driftwood (same setting as configuration 2 of test/driftwood) enabled together / driftwood only | (1)–(3), (4) |
| 3 | `param_rt1.txt` → `param_rt2.txt` | same as configuration 1 | saved at 0–30 s, restored and continued for 30–60 s | (4) |
| 4 / 4′ | `param_gv.txt` / `param_gv0.txt` | depth 4–8 mm | gv = 0.6 for i ≥ 30, with feedback (`f_bdgv = 1`) / without | (1)–(3), (5) |
| 5 / 5′ | `param_min.txt` / `param_minx.txt` | depth 1–3 m (default) | an empty `&list_bldgdebris` and only `fn_gv` / all defaults written out (stock from `bdstock_min.txt`) | (1)–(3), (4) |

The thresholds and rates of configurations 1–4 are values for an operation test that produce destruction and deposition
within a short run; they are not recommended values for real sites.

## Theory

**Three ledgers and the debris volume.** The building stock $`w_{bs}`$ becomes floating debris $`h_{bd}`$ when destroyed
(the sinking share goes directly to the deposited debris $`w_{bd}`$); floating debris is advected with the same flow as the
water and moves to the deposited debris where the flow is shallow or slow. $`w_{bs}`$ is a column volume per geometric cell
area and $`h_{bd}`$, $`w_{bd}`$ are per void area, so the debris volume in the domain is

```math
Q = \sum_{i,j} A\left[\,w_{bs} + g_v\,(h_{bd} + w_{bd})\,\right]
```

($`A`$: cell area; with no channel width given, the area factor is $`g_v`$). All transfers between the ledgers are internal,
so in a closed domain without dam capture $`Q`$ is conserved
([Building destruction and debris models explained](../../../docs/en/users_guide/bldgdebris_models.md) §3). As
$`A = 1`$ m², the unit m·cell of the checks equals m³.

**Rate of destruction.** The criterion $`X`$ is $`H = h + \max(h_s, 0)`$ for the depth criterion and, for the load criterion,

```math
X = \bigl[h + (1 + s)\max(h_s, 0) + s_{g,\mathrm{log}}\,h_d + s_{g,\mathrm{bd}}\,h_{bd}\bigr]\,V^2
```

(the driftwood term $`s_{g,\mathrm{log}}h_d`$ only when driftwood is enabled; this test has no sediment). With the first and
second thresholds $`c_1`$ and $`c_2`$, the factor and the destroyed amount in one step are

```math
a(X) = \min\left(1,\ \max\left(0,\ \frac{X - c_1}{c_2 - c_1}\right)\right),
\qquad
w = \min\left(w_{bs},\ \mathtt{bd\_wdes}\;a(X)\,\Delta t\right)
```

The sinking share of $`w`$ is added to $`w_{bd}`$ and the rest to $`h_{bd}`$, divided by $`g_v`$ to convert to the void-area
basis. The ramp is a piecewise-linear approximation of fragility functions (washout probability against inundation depth or
fluid force)[^suppasri13][^koshimura09], and advancing the destruction at a rate is a numerical closure of ENCflow's own
(developer.md §63.3). The default thresholds 1–3 m of configuration 5 put their median at the correspondence that wooden
houses are destroyed above 2 m of inundation[^shuto93].

**Void-ratio feedback and the water volume.** With the feedback, the void ratio rises with the destruction ratio
$`d = 1 - w_{bs}/w_{bs0}`$ to

```math
g_v = g_{v0} + (1 - g_{v0})\,f_w\,d
```

($`f_w`$: destructible fraction, 1 in this test). The column quantities on the void-area basis ($`h`$, $`h_{bd}`$, $`w_{bd}`$
and others) are multiplied by $`g_{v,\mathrm{old}}/g_{v,\mathrm{new}}`$, so $`g_v h`$ and $`g_v (h_{bd} + w_{bd})`$ stay the
same and the water and debris volumes are conserved (the procedure itself is tested in
[test/gvchange](../../gvchange/en/README.md)). As only uniform rain $`P`$ enters the closed domain, the total storage of
Log.txt (domain-mean storage height) is, with or without the feedback,

```math
S(t) = \frac{\sum_{i,j} g_v\,h\,A}{\sum_{i,j} A} = P\,t
```

On the flat part where only rain has collected, the depth is $`h = P t / g_v`$, and the depth falls when the feedback raises
$`g_v`$.

**One-way coupling, restart and defaults.** Without the feedback, the debris module only reads the quantities of the flow and
the driftwood ($`h`$, $`V`$, $`h_d`$) and does not overwrite them, so `state.dat` and `driftwood.dat` should be the same with
and without the module. A restart saves and restores 6 components ($`h_{bd}`$, $`w_{bd}`$, $`w_{bs}`$, $`w_{bs0}`$,
$`g_{v0}`$, $`g_v`$) in `bldgdebris.dat`. An empty `&list_bldgdebris` puts the default into every item (developer.md §63.9).

| Symbol | Meaning | Unit |
|---|---|---|
| $`w_{bs}`$, $`w_{bs0}`$ | building stock (remaining, initial; per geometric cell area) | m³/m² |
| $`h_{bd}`$, $`w_{bd}`$ | floating and deposited debris (per void area) | m³/m² |
| $`g_v`$, $`g_{v0}`$ | void ratio (current, initial) | — |
| $`A`$ | cell area (1 m²) | m² |
| $`X`$, $`c_1`$, $`c_2`$ | criterion, first and second thresholds | m or m³/s² |
| $`a`$, $`w`$ | destruction factor, destroyed amount in one step | —, m³/m² |
| $`d`$, $`f_w`$ | destruction ratio, destructible fraction | — |
| $`h`$, $`h_s`$, $`h_d`$, $`V`$ | depth (per void area), sediment column, floating driftwood, velocity | m, m, m, m/s |
| $`s`$, $`s_{g,\mathrm{log}}`$, $`s_{g,\mathrm{bd}}`$ | submerged specific gravity of sediment, specific gravity of wood, apparent specific gravity of debris | — |
| $`P`$, $`S`$ | rain intensity (200 mm/h), total storage (domain-mean storage height) | m/s, m |

## Pass criteria

`Check_bldgdebris.py <save>` reads the final state `<save>/bldgdebris.dat` and judges the following with sums over all cells
$`k`$ (configurations 1, 2, 4 and 5: `save`, `save_dw`, `save_gv`, `save_min`).

**1. Debris volume conservation.**

```math
\left\lvert\,\sum_k (h_{bd,k} + w_{bd,k})\,g_{v,k} + \sum_k w_{bs,k} - \sum_k w_{bs0,k}\,\right\rvert < 10^{-9}\ \mathrm{m^3}
```

**2. Destruction and deposition occur.** The deposited debris $`w_{bd}`$ is an amount per void area, so it is multiplied
by $`g_v`$ to give a volume.

```math
\sum_k (w_{bs0,k} - w_{bs,k}) > 10^{-3}\ \mathrm{m^3},
\qquad
\sum_k w_{bd,k}\,g_{v,k} > 10^{-3}\ \mathrm{m^3}
```

**3. Debris is carried.** The debris east of the edge between columns $`e`$ and $`e+1`$ ($`x = e`$ m) minus the debris
destroyed there,

```math
N_e = \sum_{k:\ i_k > e} \bigl[(h_{bd,k} + w_{bd,k})\,g_{v,k} - (w_{bs0,k} - w_{bs,k})\bigr]
```

($`i_k`$: the column of cell $`k`$), is the net volume carried east across the edge, because the debris volume is
conserved in the closed domain (negative: carried west). It does not depend on where houses are destroyed, so it also
applies to configurations 1, 4 and 5, where the destruction is on the flat part. Regardless of direction and place, some
edge must satisfy

```math
\max_{1 \le e \le 59}\,\lvert N_e \rvert > 10^{-3}\ \mathrm{m^3}.
```

**4. Byte identity.** `Run.sh` compares with `cmp`: `state.dat` and `driftwood.dat` of configurations 2 and 2′ (one-way
coupling), `bldgdebris.dat` and `state.dat` of configuration 3 and configuration 1 (restart), and `state.dat` and
`bldgdebris.dat` of configurations 5 and 5′ (defaults).

**5. Total storage agrees.** `Run.sh` compares the time and S columns of `Log.txt` of configurations 4 and 4′ (the 7 lines
after the header, every 10 s) as text with `diff` and requires them all to be the same (`f_disp_debug = 1` prints S with 14
decimals).

**6. The result does not depend on the number of ranks (MPI).** `Run_MPI.sh` runs configurations 1, 2 and 4 on 1 rank and
on N ranks with the same MPI executable and requires `state.dat` and `bldgdebris.dat` to be byte-identical by `cmp`. Checks
(1)–(3) are also applied to the N-rank results.

The check of each configuration prints a summary line ending in `(<save>): PASS ==`; when all pass,
`=== bldgdebris verification PASS ===` is printed and `Run.sh` ends with exit code 0. When checks (1)–(3) and (6) pass,
`Run_MPI.sh` prints `=== bldgdebris MPI verification PASS ===` and ends with exit code 0.

## Results

![Results: criterion and thresholds, longitudinal profiles of debris, values of the checks](figs/result.webp)

**Figure 2** Final state (60 s). (a)–(c) Period maximum of the criterion X (mean of the 4 rows of H9999 and Fd9999). Yellow
is the ramp between the thresholds c₁ and c₂, and the dotted line is the depth of rain alone P t / gv (gv at its final
value). Fd9999 is written only to the digit of 1e-4 m³/s². (d)–(f) Longitudinal profiles of the destroyed stock, floating
debris and deposited debris (row means; floating and deposited are multiplied by gv to give values per geometric area;
mm = 10⁻³ m³/m²). (g) Values of checks (1)–(3). Triangles are the absolute volume residuals, labelled with their signed
values. (h)–(k) The quantity Nₑ of check (3), plotted at the edge position x = e m. Yellow is the range |Nₑ| ≤ 10⁻³ m³ in
which check (3) fails (thinner than the line in configuration 5), and the diamond marks the largest |Nₑ|.

| Configuration | (1) volume residual (m³) | (2) destroyed / deposited (m³) | (3) largest absolute Nₑ (m³) | (4)(5) | Result |
|---|---:|---|---|---|---|
| 1 depth criterion | 2.3e-14 | 0.0209 / 0.00628 | 4.89e-3 (x = 31 m, eastward) | — | pass |
| 2 driftwood + debris (load criterion) | 3.6e-15 | 0.0507 / 0.0186 | 4.96e-3 (x = 28 m, eastward) | `state.dat`, `driftwood.dat` identical to 2′ | pass |
| 3 restart | — | — | — | `bldgdebris.dat`, `state.dat` identical to configuration 1 | pass |
| 4 void-ratio feedback | 5.0e-14 | 0.0751 / 0.0444 | 9.68e-3 (x = 32 m, eastward) | S(t) identical to 4′ | pass |
| 5 defaults | −1.1e-11 | 15.99 / 4.43 | 1.22 (x = 29 m, westward) | `state.dat`, `bldgdebris.dat` identical to 5′ | pass |

- The volume residuals are at most 6e-14 times the initial stock (12 m³ in configurations 1–4, 186 m³ in configuration 5);
  the largest, configuration 5, is 1/90 of the tolerance.
- In configuration 1 the maximum depth exceeds c₁ = 4 mm only in the 5 cells just below the slope break where the flow from
  the slope collects (i = 31–35; 13.7, 11.8, 9.1, 6.2 and 4.2 mm). The flat part far from the slope holds only the 3.3 mm of
  rain, does not reach c₁ and is not destroyed. Destruction occurs in these 5 cells, 97 % of it in i = 31–33 where the depth
  exceeds c₂ = 8 mm. The debris stays up to i = 36 (1e-8 m one cell beyond the destroyed range).
- In configuration 2 the maximum load grows down the slope and reaches 7.1e-4 m³/s² in the first flat cell i = 31.
  Destruction occurs in i = 12–31 (x = 11–31 m), and floating debris is carried to i = 36.
- In configuration 4 the depth of rain alone, P t / gv = 5.6 mm, exceeds c₁, so the whole flat part (i = 30–60) is
  destroyed. The feedback raises gv to 0.6009–0.626, and the far-field depth is 5.5 mm (= P t / 0.6026; the dotted line in
  Figure 2 (c)), lower than the 5.6 mm (= P t / 0.6) of 4′ without feedback. Even so, S(t) is the same text as 4′ at all 7
  times and differs from P t by 4.4e-15 m or less. The destroyed volume is 0.8 % smaller than in 4′ (0.0757 m³) (a
  comparison not in Run.sh).
- In configurations 4 and 5, which have gv < 1, the destroyed volumes 0.0751 m³ and 15.99 m³ split into 0.0444 m³ and
  4.43 m³ deposited and 0.0307 m³ and 11.56 m³ floating (both as volumes multiplied by gv; the breakdown of check (1)).
- In configurations 1 and 4, Nₑ of check (3) (Figure 2 (h)–(k)) is a peak of debris destroyed on the flat part and carried
  east, largest at the edges x = 31 m and 32 m. In configuration 2, debris destroyed on the slope is carried east, and
  4.86e-3 m³ also crosses the edge at the slope break x = 30 m. The margin over the threshold 1e-3 m³ is 4.9 times in
  configuration 1, the smallest.
- In configuration 5, 8.6 % of the stock (16.0 m³) is destroyed and gv rises to 0.632–0.635. Debris is also carried west to
  the middle of the slope (i = 16), where nothing is destroyed (1.22 m³ westward across the edge x = 29 m; the value of
  check (3)), and the deposits gather near the east wall (maximum 61 mm; Figure 3).
- In configurations 2 and 5, negative hbd of magnitude 1.4e-75 or less remains in the cells at the front of the floating
  debris (too small to affect the ledger sums or the figures).
- With `Run_MPI.sh` at N = 2 and 4, `state.dat` and `bldgdebris.dat` of configurations 1, 2 and 4 are byte-identical to
  1 rank (check (6)), and checks (1)–(3) also pass. In the default build they are also byte-identical to the results of
  the serial `Run.sh` (in a `make OPT=fast` build this comparison is outside the checks).
- The amounts change with the choices of the flow computation (computations not in Run.sh: the param files copied, only
  values in `&list_enc` changed, run serially). The destroyed / deposited volumes of configuration 2 are 0.0859 / 0.0415 m³
  with the steep-slope gravity correction set to 1 (0.0507 / 0.0186 with the 2 of this test; developer.md §93), and
  0.0482 / 0.0177 and 0.0873 / 0.0426 m³ with the dynamic reassignment of blocked openings set to 1 and 2 (default 3;
  developer.md §68.38, §68.41). With the gravity correction set to 1, configuration 1 gives 0.0232 / 0.00699 m³ and
  configuration 4 gives 0.0776 / 0.0741 m³. The largest debris column in configuration 5 (hbd + wbd, near the east wall)
  is 0.0811 m with `f_advection_lateral = 1`, and 0.102 m with the four advection values set to `f_advection_donor = 3`,
  `f_advection_bend = 1`, `f_advection_lateral = 1` and `f_dry_head_cap = 3` (0.0612 m with the defaults; developer.md
  §114). All of them pass checks (1)–(3), with values of check (3) of 4.61e-3 to 1.24 m³.

![Results: plan distribution of debris](figs/bldgdebris.webp)

**Figure 3** Plan distribution of the final state (rows are configurations; columns are the destroyed stock wbs₀ − wbs,
floating debris hbd and deposited debris wbd; hbd and wbd per void area as written, mm = 10⁻³ m³/m²). The dotted line is the
slope break x = 30 m. Configurations 1, 2 and 4 are nearly uniform in y; configuration 5 is two-dimensional, with deposits
gathering near the east wall.

## Limitations

- Whether the amounts and places of destruction and deposition are right is not judged (there is no solution to compare
  with). The amounts are set by the thresholds and rates, and the values of configurations 1–4 are for an operation test.
  The validity of the default thresholds and rates is also outside this test; an application to a realistic site is the
  example [examples/tsunami_town](../../../examples/tsunami_town/en/README.md).
- Volume conservation is checked in a closed domain without dam capture and without a channel width. Outflow through edge
  boundaries or the sea mask and capture by dams are not checked (for the budget, see
  [Building destruction and debris](../../../docs/en/users_guide/bldgdebris.md#output-and-monitoring), "Output and
  monitoring").
- Refloating (`bd_wfloat`), a distribution of the destructible fraction (`fn_bdfrac`) and the sediment term
  $`(1 + s)h_s`$ of the load are not used. The added mass of driftwood enters the load only in configuration 2.
- Check (3) looks only at whether debris is carried (the net volume across some edge); it does not judge how far the debris
  reaches or whether it is carried from the slope to the flat part.
- That the result does not depend on the number of ranks (check (6)) is checked with configurations 1, 2 and 4; the restart
  (configuration 3) and the defaults (configuration 5) run only serially. Agreement with the serial build is judged only
  in the default build (in a `make OPT=fast` build the last digits can change between builds, so it only warns).
- The void-ratio feedback is checked through conservation of the water volume (S(t)) and of the debris volume (check (1)).
  The unit test of the procedure that changes the void ratio is [test/gvchange](../../gvchange/en/README.md).

## How to run

```
make
./Run.sh            # serial (configurations 1 → 2, 2′ → 3 → 4, 4′ → 5, 5′; about 1 minute or less on 1 thread)
./Run_MPI.sh 2      # MPI (configurations 1, 2, 4 on 1 rank and on N ranks; default N = 2; 20 rows, so N ≤ 10)
python3 Fig.py      # draws Figures 1–3 in figs/ (English version: python3 Fig.py en, in en/figs/)
```

There is no comparison with a reference. Pass or fail is judged by `Check_bldgdebris.py` and by the byte comparisons and the
S(t) comparison in `Run.sh`. `Run_MPI.sh` runs configurations 1, 2 and 4 on 1 rank and on N ranks with the same
executable (the 1-rank results are moved to `save*_np1/` and `result*_np1/`), applies `Check_bldgdebris.py` to the N-rank
results, and requires byte identity with 1 rank (check (6)). It also compares with the `save*_serial/` left by `Run.sh` using
`cmp`; in the default build a difference fails the run (in a `make OPT=fast` build the last digits can change between
the serial and MPI builds, so it only warns; developer.md §172.2). The
nightly CI (`.github/workflows/nightly.yml`) runs `Run.sh` and `Run_MPI.sh 2`.

| File | Contents |
|---|---|
| `param.txt` and the other `param_*.txt` | parameters of configurations 1–5′ |
| `gv.txt` | void ratio of configurations 4 and 5 (1.0 on the slope, 0.6 for i ≥ 30) |
| `bdstock_min.txt` | building stock of configuration 5′ (0.3 m³/m² in the cells with gv < 1) |
| `Run.sh`, `Run_MPI.sh` | runs and checks |
| `Check_bldgdebris.py` | checks (1)–(3) |
| `Fig.py` | Figures 1–3 |
| `save*/`, `result*/` | final states (`bldgdebris.dat`, `state.dat` and others) and output |

## Related documents

- [Building destruction and debris](../../../docs/en/users_guide/bldgdebris.md) — destruction criterion (`f_bdcrit`), sinking share, void-ratio feedback, recommended values by pattern
- [Building destruction and debris models explained](../../../docs/en/users_guide/bldgdebris_models.md) §1–§3 — criterion and rate, void-ratio feedback, area bases and volume budget
- developer.md §63 (design, §63.6 verification records, §63.9 defaults)
- [test/gvchange](../../gvchange/en/README.md) (procedure that changes the void ratio), [test/driftwood](../../driftwood/en/README.md) (driftwood; configuration 2 uses the same setting), [test/bldgdrag](../../bldgdrag/en/README.md) (drag of building clusters)

## References

[^shuto93]: Shuto, N. (1993): Tsunami intensity and disasters. In: Tinti, S. (ed.), *Tsunamis in the World*, Kluwer, 197–216. (tsunami intensity vs. house damage)
[^suppasri13]: Suppasri, A., Mas, E., Charvet, I., Gunasekera, R., Imai, K., Fukutani, Y., Abe, Y. and Imamura, F. (2013): Building damage characteristics based on surveyed data and fragility curves of the 2011 Great East Japan tsunami. *Nat. Hazards*, 66(2), 319–341.
[^koshimura09]: Koshimura, S., Oie, T., Yanagisawa, H. and Imamura, F. (2009): Developing fragility functions for tsunami damage estimation using numerical model and post-tsunami data from Banda Aceh, Indonesia. *Coastal Eng. J.*, 51(3), 243–273.
