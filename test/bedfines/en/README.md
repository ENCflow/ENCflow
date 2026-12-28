# test/bedfines — Ledger of fines in the bed (f_bedfines)

> English mirror of test/bedfines/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In computations that combine bed load and suspended load, this verification checks the ledger of the thickness $`s_f`$ of
the fines in the bed (the part that moves as suspended load): entrainment is limited to this stock, and the fines move
together with the bed load (equal mobility). A dam break in a closed box checks agreement with the run without the
ledger, conservation of the totals of solids and fines, and that a purely coarse bed produces no suspended load; a
straight channel checks that the stock of supplied fines equals the deposit, that capacity feed fixes the inlet, and that
the bed load carries fines in proportion to the composition. The
model is described in "Ledger of fines in the bed (f_bedfines)" of
[Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md).

The configuration with 100 % fines matches the run without the ledger in every byte of the saved files; in the closed box
the residual of the total solids is 1.1e-16 m³ and that of the fines is 2.6e-13 m³. In a coarse channel fed with fines, the stock
equals the thickness of the deposit to within 3.2e-13 m, and with capacity feed the bed elevation and the stock at the
inlet do not move at all. In a channel with 50 % fines, the fraction of fines stays within 8.9e-16 of 0.5 in every cell,
including the thin soil at the downstream end.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan and section of the closed box, schematic of the ledger of one cell, plan of the straight channel and the longitudinal soil thickness](figs/setup.webp)

**Figure 1** (a) Plan of the closed box. A circular cosine water hump sits on still water (contours: initial depth).
(b) Section through the centre of the box. (c) Schematic of the ledger of one cell. Of the soil thickness $`s_d`$, the
part $`s_f`$ is fines; entrainment E and settling D exchange only with $`s_f`$, and the bed load carries fines at the
composition $`ff`$ of the supplying cell. $`s_f`$ is a split of the column thickness; there is no stratigraphy. (d) Plan
of the straight channel and its boundaries. (e) Longitudinal profile of the soil thickness $`s_{d0}`$ and the initial
stock $`s_{f0}`$ of the channel. In bfeed, the exchange layer $`L_a`$ = 20 m is thicker than the soil in every cell, so
the exchange layer is the whole soil.

| Item | Box (off, all, mix, coarse, rt1 → rt2) | Channel (feed, bfeed) |
|---|---|---|
| Domain, grid | 101 m × 101 m, 101 × 101 cells (Δx = 1 m). Walls on all four sides | 60 m × 20 m, 60 × 20 cells (Δx = 1 m). The channel, 10 cells wide (rows 6–15), has dry banks 2 m above the bed on both sides |
| Ground | flat (z0 = 0) | slope 0.002 (higher in the west) |
| Initial state | still water h0 = 0.5 m with a water hump (radius 15 m, +1.0 m at the centre) | depth 0.3 m in the channel |
| Boundaries | closed system (no inflow or outflow) | segment inflow Q = 1.7 m³/s through rows 6–15 of the west edge, free outflow at the east edge |
| Soil | $`s_{d0}`$ = 10 m uniform | feed: 0 in columns 1–5 and 55–60 (non-erodible), 10 m in columns 25–50, linear in between. bfeed: 10 m in columns 1–50, 8, 6, 4, 2 m in 51–54, 0 in 55–60 |
| Suspended load | grain size 0.2 mm (settling velocity 2.528 cm/s from Rubey's formula[^rubey33]), simple formula esa = 1e-4, τ*c = 0.05, β = 1 | as on the left (in bfeed τ*c = 100: no entrainment) |
| Bed load | mix, coarse, rt: Ashida–Michiue formula[^ashida72], grain size 2 mm, τ*c = 0.05, limit of the bed change per update 0.01 m | bfeed: as on the left, limit 0.005 m, capacity feed |
| Porosity, roughness | λ = 0.4, Manning n = 0.03 | as on the left |
| Time | Δt = 0.1 s, 8 s (rt1 covers 0–4 s, rt2 4–8 s) | Δt = 0.05 s. feed 1,800 s (output every 10 minutes), bfeed 600 s |

| Configuration | Settings | Checks |
|---|---|---|
| off | suspended load only, no ledger (f_bedfines = 0; the same box as [test/suspend](../../suspend/en/README.md)) | partner of the comparison with all, no Sf output (5) |
| all | suspended load only, with the ledger, 100 % fines (fines_frac0 = 1, $`L_a`$ = 0.01 m) | state.dat byte-identical to off, $`s_f = s_d`$ (1) |
| mix | bed load + suspended load, 50 % fines (fines_frac0 = 0.5, $`L_a`$ = 0.05 m) | range of the stock, conservation of total solids and fines, fines go into suspension, the bed moves (2a)–(2e) |
| coarse | the bed of mix made purely coarse (fines_frac0 = 0) | $`h_s`$ and $`s_f`$ stay exactly 0 while the bed moves (3) |
| rt1 → rt2 | mix saved at 4 s and restarted | saved files byte-identical to mix |
| feed | channel, purely coarse bed (fines_frac0 = 0, $`L_a`$ = 0.01 m), suspended load only, fines at concentration 0.002 in the inflow | the bed does not drop below its initial level, stock = deposit (4a)–(4c) |
| bfeed | channel, 50 % fines ($`L_a`$ = 20 m), only bed load moves, mobile up to the upstream end, capacity feed (fluv_bcfeed = 1) | $`z`$ and $`s_f`$ fixed at the inlet, range of the stock, the bed and the stock move, the composition is kept (6a)–(6e) |

`Run.sh` first generates the channel inputs (`zinit.txt`, `hinit.txt`, `sdinit.txt`, `sdfeed.txt`) with `make_init.py`
(not tracked).

## Theory

**The ledger.** Each cell keeps, of its soil thickness $`s_d`$, the thickness of fines $`s_f`$, with
$`0 \le s_f \le s_d`$. The initial value is $`s_{f0}`$ = fines_frac0 × $`s_{d0}`$. There is no vertical stratigraphy;
$`s_f`$ is the total of the column. The fraction available for entrainment (availability) is the fraction of fines in
the exchange layer, the top $`L_a`$ (fines_la, a numerical mixing thickness) of the soil, with the fines counted from the
top of the exchange layer. In cells whose soil is thinner than $`L_a`$ the whole soil is the exchange layer (the
non-erodible substrate below is not counted), and the availability is the composition $`s_f/s_d`$. The two-component
ledger and the form of the availability are a simplification of ENCflow's own.

```math
f = \min\left(1,\ \frac{s_f}{\min(L_a,\ s_d)}\right)
```

**Exchange with the suspended load.** The entrainment of the exchange equation of suspended load
([sediment transport supplement](../../../docs/en/users_guide/sediment.md) §4; this verification uses the simple formula
$`C_{eq} = \mathrm{esa}\,(\tau_*/\tau_{*c} - 1)`$) is multiplied by $`f`$, and entrainment does not exceed the stock
(morfac = 1).

```math
\Delta h_s = w_f\left(f\,C_{eq} - \beta\,C\right)\Delta t,
\qquad
\Delta h_s \le (1-\lambda)\,s_f,
\qquad
\Delta z = \Delta s_d = \Delta s_f = -\frac{\Delta h_s}{1-\lambda}
```

Both entrainment and settling are fines, so the coarse part $`s_d - s_f`$ does not change.

**Carried with the bed load (equal mobility).** The fraction of fines $`ff_i`$ in the bed load leaving cell $`i`$ starts
from the composition $`f`$ of the exchange layer and is kept within the range where the outflow of fines does not exceed
$`s_f`$ and that of coarse material does not exceed $`s_d - s_f`$ ($`t_{out}`$ is the thickness of bed load leaving the
cell in this update; $`ff_i = 0`$ if $`s_f = 0`$). The bed load on each edge carries fines at the composition of the
supplying cell.

```math
ff_i = \min\left[1,\ \max\left(1 - \frac{s_d - s_f}{t_{out}},\ \min\left(f,\ \frac{s_f}{t_{out}}\right)\right)\right],
\qquad
\Delta s_{f,i} = \frac{\Delta t}{(1-\lambda)A}\left(\sum_{n \to i} ff_n\,Q_{n\to i} - ff_i \sum_{i \to n} Q_{i\to n}\right)
```

The bed elevation changes with the full bed load as before, $`\Delta z_i = \Delta t\,(\sum Q_{n\to i} - \sum Q_{i\to n})/((1-\lambda)A)`$.
Inflow through open boundaries (capacity feed) enters at the receiving cell's own $`ff_i`$. Capacity feed makes up for the
net outflow of the inlet cell, so neither $`z`$ nor $`s_f`$ changes at the inlet.

**Conservation.** In the closed box, the advection of the suspended load does not change its total. The exchange
equation gives $`\Delta h_s + (1-\lambda)\Delta z = 0`$ and
$`\Delta h_s + (1-\lambda)\Delta s_f = 0`$ in every cell, and the bed load adds and removes the same amount on the two
sides of an edge (the fines with the same $`ff`$ too). With no suspended load at the start, the following hold apart from
rounding.

```math
\sum h_s + (1-\lambda)\sum\left(z - z_0\right) = 0,
\qquad
\sum h_s + (1-\lambda)\sum\left(s_f - s_{f0}\right) = 0
```

**Special cases.** For each configuration, the following properties follow from the equations.
- all ($`s_f = s_d`$ = 10 m): $`f = 1`$ whatever the soil thickness, and the limit by the stock equals the limit by the
  soil thickness. The computation performs the same operations as without the ledger, and the results agree byte for
  byte.
- mix ($`s_f`$ = 5 m ≫ $`L_a`$ = 0.05 m): $`f = 1`$, so $`ff`$ of the bed load is also 1 and the bed load carries only
  fines. The coarse part $`s_d - s_f`$ = 5 m does not move, and $`\Delta s_f = \Delta z`$.
- coarse ($`s_f = 0`$): $`f = 0`$, so there is no entrainment and $`h_s`$ stays 0; $`ff = 0`$, so $`s_f`$ also stays 0.
- feed: only the deposited fines can be entrained from the coarse bed, so the bed does not drop below its initial level,
  and $`s_f = z - z_0`$. On the mobile columns ($`s_d \ge L_a`$), $`f = s_f/L_a < 1`$ while the stock is thinner than
  $`L_a`$; on the columns with soil thickness 0 the deposited fines are the whole soil, so $`f = 1`$.
- bfeed: there is no entrainment ($`\tau_{*c}`$ = 100), and $`L_a`$ = 20 m is thicker than the soil in every cell, so
  $`f = s_f/s_d`$ everywhere. The initial composition is 0.5, and since $`t_{out} \le s_d`$,
  $`s_f/t_{out} \ge 0.5 \ge 1 - (s_d - s_f)/t_{out}`$, so $`ff = 0.5`$ satisfies both limits. Every edge carries fines at
  the fraction 0.5 (the capacity feed also enters at the composition of the inlet cell), so
  $`\Delta s_f = 0.5\,\Delta z`$ keeps the composition, and $`s_f = 0.5\,s_d`$ holds in every cell apart from rounding.

| Symbol | Meaning | Unit |
|---|---|---|
| $`s_d`$ | soil thickness (mobile layer; output Sd) | m |
| $`s_f`$, $`s_{f0}`$ | thickness of fines (the stock; output Sf), its initial value | m |
| $`L_a`$ | exchange layer thickness (fines_la) | m |
| $`f`$ | availability for entrainment | − |
| $`ff_i`$ | fraction of fines in the bed load leaving cell $`i`$ | − |
| $`h_s`$, $`C = h_s/h`$ | suspended load thickness (solid volume in the water column / area), concentration | m, − |
| $`C_{eq}`$, $`w_f`$, $`\beta`$ | equilibrium concentration, settling velocity, near-bed concentration factor | −, m/s, − |
| $`\lambda`$ | porosity | − |
| $`z`$, $`z_0`$ | bed elevation, its initial value | m |
| $`Q_{n\to i}`$ | volumetric bed-load flux on an edge (solids) | m³/s |
| $`t_{out}`$ | thickness of bed load leaving a cell in one update | m |
| $`A`$ | cell area (1 m²) | m² |

## Pass criteria

`Check_bedfines.py` reads `save_<configuration>/state.dat` ($`z`$, $`s_d`$, $`h_s`$) and
`save_<configuration>/geomorph_fines.dat` ($`s_f`$). Sums run over all cells (10,201 in the box, 1,200 in the channel)
with Python's `sum`, with $`\lambda`$ = 0.4, $`z_0`$ = 0 in the box and $`s_{f0}`$ = 5 m in mix. The unit is m·cell,
which equals m³ because the cells are 1 m².

**(1) all: 100 % fines equals no ledger.** $`\max\lvert s_f - s_d\rvert < 10^{-12}`$. In addition, `Run.sh` compares
`save_all/state.dat` with `save_off/state.dat` by `cmp` and requires them to be byte-identical.

**(2) mix: conservation in the closed box.** (2a)–(2c) are the following inequalities.

```math
\min_{\text{all cells}}\left(s_f,\ s_d - s_f\right) > -10^{-12},
\qquad
\left|\sum h_s + (1-\lambda)\sum z\right| < 10^{-9},
\qquad
\left|\sum h_s + (1-\lambda)\sum\left(s_f - s_{f0}\right)\right| < 10^{-9}
```

(2d) Fines have gone into suspension: $`\sum (s_f - s_{f0}) < -10^{-6}`$ and $`\max h_s > 10^{-6}`$. (2e) The bed moves:
$`\max\lvert z\rvert > 10^{-6}`$.

**(3) coarse: no suspended load from a purely coarse bed.** $`\max\lvert h_s\rvert = 0`$ and $`\max\lvert s_f\rvert = 0`$
(exactly 0), and $`\max\lvert z\rvert > 10^{-6}`$.

**(4) feed: stock = deposit.** (4a) $`\min (z - z_0) > -10^{-12}`$, (4b) $`\max\lvert s_f - (z - z_0)\rvert < 10^{-9}`$,
(4c) $`\max s_f > 10^{-6}`$. $`z_0`$ is the ground of `make_init.py`.

**(5) No ledger leaves no trace.** `result_off/` has no `Sf*.txt`, and `result_all/` has them.

**(6) bfeed: fixed inlet and fines carried along.** The inlet is column $`i`$ = 1 in channel rows 6–15, and
$`s_{f0} = 0.5\,s_{d0}`$ ($`s_{d0}`$ from `sdfeed.txt`).

```math
\max_{\text{inlet}}\left|z - z_0\right| < 10^{-9},
\qquad
\max_{\text{inlet}}\left|s_f - s_{f0}\right| < 10^{-9},
\qquad
\min_{\text{all cells}}\left(s_f,\ s_d - s_f\right) > -10^{-12}
```

are (6a)–(6c), (6d) is $`\max\lvert z - z_0\rvert > 10^{-6}`$ and $`\max\lvert s_f - s_{f0}\rvert > 10^{-6}`$, and (6e) is
$`\max_{\text{all cells}}\lvert s_f - 0.5\,s_d\rvert < 10^{-12}`$.

**Restart.** `Run.sh` compares `state.dat` and `geomorph_fines.dat` in `save_rt/`, restarted rt1 → rt2, with the saves of
the straight mix run by `cmp` and requires them to be byte-identical. There is no comparison with a reference.

## Results

![Results: changes of the bed and the stock along the box centre row, budget of solids and fines in the box, stock and deposit in feed, changes of the bed and the stock in bfeed](figs/result.webp)

**Figure 2** (a) $`\Delta z`$ at 8 s along the centre row of the box (j = 51), and $`\Delta s_f`$ of mix. The dashed line
of all lies on off, and the circles of mix lie on the line of mix. (b) Totals in the box. The bars are
$`\sum h_s`$, $`(1-\lambda)\sum(z - z_0)`$ and $`(1-\lambda)\sum(s_f - s_{f0})`$ for each configuration, and the
residuals of mix are the values of criteria (2b) and (2c). (c) The stock $`s_f`$ in feed (10, 20, 30 minutes) and
$`z - z_0`$ at 30 minutes. Means of the 10 channel rows; the 10- and 20-minute lines include the 0.1 mm rounding of the
output. (d) $`\Delta z`$ and $`\Delta s_f`$ in bfeed at 10 minutes (means of the 10 channel rows). The dashed line is
$`0.5\,\Delta z`$, the yellow band is the downstream ramp, and the hatched columns have soil thickness 0.

| Item | Configuration | Value | Threshold |
|---|---|---|---|
| (1) | all | $`\max\lvert s_f - s_d\rvert`$ = 0.00e+00, state.dat byte-identical to off | < 1e-12 |
| (2a) | mix | $`\min(s_f, s_d - s_f)`$ = 5.00e+00 m (smallest $`s_f`$ 4.9975 m) | > −1e-12 |
| (2b) | mix | residual of total solids −1.11e-16 | < 1e-9 |
| (2c) | mix | residual of fines −2.58e-13 | < 1e-9 |
| (2d) | mix | $`\sum(s_f - s_{f0})`$ = −1.474 m·cell, $`\max h_s`$ = 4.913e-4 m | < −1e-6, > 1e-6 |
| (2e) | mix | $`\max\lvert z\rvert`$ = 2.502e-3 m | > 1e-6 |
| (3) | coarse | $`\max\lvert h_s\rvert`$ = 0, $`\max\lvert s_f\rvert`$ = 0, $`\max\lvert z\rvert`$ = 1.548e-3 m | = 0, = 0, > 1e-6 |
| (4a) | feed | $`\min(z - z_0)`$ = −3.16e-13 m | > −1e-12 |
| (4b) | feed | $`\max\lvert s_f - (z - z_0)\rvert`$ = 3.16e-13 m | < 1e-9 |
| (4c) | feed | $`\max s_f`$ = 5.874e-3 m | > 1e-6 |
| (5) | off, all | `result_off/Sf*`: 0 files, `result_all/Sf*`: 3 files | 0 files, 1 or more |
| (6a), (6b) | bfeed | at the inlet $`\max\lvert z - z_0\rvert`$ = 0.00e+00, $`\max\lvert s_f - s_{f0}\rvert`$ = 0.00e+00 | < 1e-9 |
| (6c) | bfeed | $`\min(s_f, s_d - s_f)`$ = 0.00e+00 (cells with soil thickness 0) | > −1e-12 |
| (6d) | bfeed | $`\max\lvert z - z_0\rvert`$ = 1.840e-2 m, $`\max\lvert s_f - s_{f0}\rvert`$ = 9.200e-3 m | > 1e-6 |
| (6e) | bfeed | $`\max\lvert s_f - 0.5\,s_d\rvert`$ = 8.88e-16 m | < 1e-12 |
| Restart | rt1 → rt2 | state.dat and geomorph_fines.dat byte-identical to mix | byte-identical |

- **Box.** In off and all the bed and the suspended load have the same value in every cell, and
  $`\sum h_s`$ = 0.8849 m³ balances $`(1-\lambda)\sum z`$ = −0.8849 m³. In mix, erosion is −1.492 m·cell and deposition
  +0.019 m·cell, and the eroded material is in the water as $`\sum h_s`$ = 0.8844 m³.
- **mix does not test the split of the composition.** As in the special cases of the theory, $`f = 1`$; the coarse part
  $`s_d - s_f`$ stays within 2.0e-14 m of 5 m in every cell, and $`\lvert \Delta s_f - \Delta z\rvert`$ is within
  7.6e-15 m. The conservation of fines (2c) becomes the same budget as that of total solids (2b), and only bfeed exercises
  the split 0 < $`ff`$ < 1.
- **coarse.** The bed load only moves sediment around inside the box: erosion of −0.323 m·cell balances deposition of
  +0.323 m·cell (not judged).
- **feed.** Fines settle on the mobile columns (columns 6–54), and the stock thins downstream from 5.86 mm in column 6
  to 4.02 mm in column 54 (means of the 10 channel rows). The total stock is 2.205, 2.515 and 2.524 m·cell at 10, 20 and
  30 minutes (from the Sf output), growing by 0.4 % in the last 10 minutes. The stock is thinner than $`L_a`$ = 10 mm,
  and with the availability for re-entrainment $`f \le`$ 0.59, entrainment and settling are nearly in balance. This
  $`f`$ means $`\beta C < C_{eq}`$, so on the columns with soil thickness 0 (1–5 and 55–60), where $`f = 1`$, entrainment
  exceeds settling, and the stock stays at 0.4–3.0 μm (means of the 10 channel rows).
- **bfeed.** The inlet does not move at all, $`s_f = 0.5\,s_d`$ holds within 8.9e-16 m in every cell, and in cells with
  $`\lvert\Delta z\rvert`$ > 0.1 mm, $`\Delta s_f/\Delta z`$ is 0.500000 to six digits. The channel lowers more downstream
  (−5.9 mm in column 50, −4.9 to −18.4 mm on the downstream ramp, columns 51–54; the maxima of (6d) are ramp cells), and
  the columns 55–60 with soil thickness 0 receive 0.022–0.023 mm of sediment with 50 % fines. The lost sediment
  $`(1-\lambda)\sum(z - z_0)`$ = −1.020595759 m³ agrees in all digits with the net outflow through the open boundaries in
  the log's ledger, 1.020595759 m³.

## Limitations

- The ledger has no stratigraphy; fines buried under a thick coarse deposit are treated as available. Carrying fines
  with the bed load assumes equal mobility, with no selection by grain size, and the coarse side has one grain size.
- The fines are counted from the top of the exchange layer, so in a soil thicker than $`L_a`$ the availability exceeds the
  composition $`s_f/s_d`$ ($`f = 1`$ in mix). The results depend on $`L_a`$. How the availability is defined is in
  developer.md §84.20.
- mix has $`f = 1`$, so the criteria of the closed box do not check the split of the composition (0 < $`ff`$ < 1). bfeed
  checks the split only for $`ff = 0.5`$ (6e); the split of the bed load in a soil thicker than $`L_a`$, where
  $`f = s_f/L_a < 1`$, is not judged (feed exercises this path for the entrainment of suspended load).
- No comparison with an analytic solution of the transport; only conservation, invariants and special cases are judged.
  The equilibrium and adaptation of the exchange of suspended load are checked in
  [test/suspend](../../suspend/en/README.md), bed load and bed change in [test/fluvial](../../fluvial/en/README.md), the
  ledger of capacity feed in [test/sedfeed](../../sedfeed/en/README.md), and mixed sizes with size classes in
  [test/bedmix](../../bedmix/en/README.md).
- The handling of fines in bank erosion, avalanching and hillslope erosion (f_wash) is not exercised in this case.
- The times are short (8 s in the box, 10–30 minutes in the channel), and the morphological factor (morfac) is 1. Long
  computations with the ledger are in [examples/meander](../../../examples/meander/en/README.md)
  (param_fixsuspfines.txt) and [examples/delta](../../../examples/delta/en/README.md).

## How to run

```
make
./Run.sh            # serial (8 runs; at most about 2 minutes on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Check_bedfines.py` and the two `cmp` of `Run.sh` (all against off, restart
against the straight run) judge pass or fail. `Run.sh` copies the final saves to `save_<configuration>_serial/`, and
`Run_MPI.sh` also checks that the MPI `state.dat` and `geomorph_fines.dat` are byte-identical to them (with the default
build and np = 2, all 6 configurations agree). The `WARNING: geomorph:` lines of the log are ledger reports, not errors
(the cumulative fines carried with the bed load, and in bfeed the count of the supply limiter and the amount of capacity
feed). Computations not included in Run.sh: with a
build with strict math flags, the saves of the 6 configurations are recorded as byte-identical between serial and MPI
(np = 2, 4), and -fcheck=all with np = 2 ran to completion (feed shortened to 300 s; developer.md §84.10); with the
`-Ofast` build too, the Log of the 8 configurations with np = 2, 4 is recorded as byte-identical to the serial run
(§68.39).

| File | Contents |
|---|---|
| `make_init.py` | generates the ground (`zinit.txt`), the initial depth (`hinit.txt`) and the soil thickness (`sdinit.txt`, `sdfeed.txt`) of the channel; shares the channel rows and the soil formulas with `Check_bedfines.py` and `Fig.py` |
| `param_off.txt` and 7 others | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | generate the inputs, run the 8 computations, judge, `cmp` |
| `Check_bedfines.py` | the pass criteria (1)–(6) |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | output of H, Z, Sd (and Sf with the ledger). Box: 0 s and 8 s; feed: every 10 minutes; bfeed: 0 and 10 minutes |
| `save_<configuration>/` | final state (`state.dat`, and `geomorph_fines.dat` with the ledger); `save_rt/` is the save of rt1 → rt2 |

## Related documents

- [Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md) — "Ledger of fines in the bed (f_bedfines)":
  how to use it and the parameters `f_bedfines`, `fines_la`, `fines_frac0`
- [Sediment transport supplement](../../../docs/en/users_guide/sediment.md) §4 (exchange equation of suspended load),
  §8 (parameters and the basis of their defaults)
- developer.md §84.10 (design and verification of the ledger), §84.20 (capping the exchange layer of the availability at
  the soil thickness), §122.5 (availability of mixed sizes)
- docs/meander_plan.md §3.6c (study of the design of the ledger)
- [test/suspend](../../suspend/en/README.md), [test/fluvial](../../fluvial/en/README.md),
  [test/sedfeed](../../sedfeed/en/README.md), [test/bedmix](../../bedmix/en/README.md),
  [test/fixation](../../fixation/en/README.md)

## References

[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
