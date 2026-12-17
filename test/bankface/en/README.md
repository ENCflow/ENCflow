# test/bankface — bed-load blocking at bank faces and the supply limiter (f_fluvial): dry banks stay unchanged and sediment volume is conserved

> English mirror of test/bankface/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks two rules of the bed load (`f_fluvial = 1` in `&list_geomorph`). The first is the blocking at bank faces: bed load
does not leave a dry cell and is not carried onto ground higher than the water level of the supplying cell (a bank face). The second
is the supply limiter: in a cell where the bed load leaving through several edges at once exceeds the soil layer, the bed load of all
edges leaving that cell is scaled down by the same ratio. With a dam-break flow in a straight channel between dry banks, the case
checks that the bank ground does not move at all ($`z - z_0 = 0`$) and that the sum of the sediment volume in the closed domain stays
at rounding level (1.9e-13 m·cell and 8.2e-14 m·cell; tolerance 1e-9), in a configuration with a thick soil layer and in one with
only 0.5 mm of soil, where the supply limiter acts. The model is described in the chapter
[Sediment and landform change](../../../docs/en/users_guide/geomorph.md#bedload-f_fluvial) and in §3 of the
[notes on sediment transport](../../../docs/en/users_guide/sediment.md#3-bedload-f_fluvial).

The amount of bed change is compared neither with an analytical solution nor with a reference. The checks are the properties that
follow from the two rules (dry banks unchanged, volume conservation, bed and soil moving together, lower bound of the soil layer)
and the fact that the bed moved.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section, longitudinal section, list of configurations](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A straight channel 10 m wide (rows 6 to 15) runs between dry banks 2 m higher than the bed. Walls on all
four sides. The water in the channel is 1.0 m deep upstream and 0.2 m deep downstream of x = 30 m and starts to move at t = 0
(dam-break type). (b) Cross-section (x = 15.5 m). The bank ground is higher than the water level in the channel; bed load from the
channel towards a bank is blocked by rule R2, and bed load from a bank towards the channel by rule R1. (c) Section along the central
row of the channel. (d) List of configurations and common parameters.

| Item | Value |
|---|---|
| Domain, grid | 60 m × 20 m, 60 × 20 cells (Δx = 1 m). Walls on all four sides (closed domain) |
| Terrain | Rows 6 to 15 are the channel (bed $`z_0 = 10 - 0.002\,x`$ m, higher in the west). Rows 1 to 5 and 16 to 20 are dry banks at bed + 2 m (`make_init.py z`) |
| Initial water | Water in the channel only: 1.0 m for x < 30 m (i ≤ 30), 0.2 m downstream. Banks 0. Velocity 0 (`make_init.py h`) |
| Flow | Manning n = 0.03 |
| Soil layer | Differs per configuration (table below) |
| Bed load | Ashida–Michiue formula (`f_qbform = 1`), $`d_{50}`$ = 1 mm, $`\tau_{*c}`$ = 0.05, submerged specific gravity s = 1.65, porosity λ = 0.4, cap on the change per update `fluv_dzmax` = 0.05 m |
| Wetting and drying | Depth threshold for a dry cell $`d_d`$ = 0.001 m (`dd` in `&list_sysparam`; default) |
| Time | Δt = 0.05 s for 60 s (1200 steps). Landform update every step, morfac 1 |
| Output | Final `save*/state.dat` (double precision; read by the checks and the figures), text output at t = 0 and 60 s, maximum depth of the run `H9999.txt` |

| Configuration | Soil depth $`s_{d0}`$ | Criteria |
|---|---|---|
| `param.txt` | 10 m (thick enough that the supply limiter never acts; `save/`, `result/`) | 1 to 5 |
| `param_thin.txt` | 0.5 mm (the supply limiter acts; `save_thin/`, `result_thin/`) | 1 to 5 |

The constants of the terrain and the initial depth are in `make_init.py`, and `Check_bankface.py` imports the same constants
(the `make_init.py` of test/berode has the same contents). $`s_{d0}`$ is written in two places, as `sd0` in `param*.txt` and as the
value that `Run.sh` passes to `Check_bankface.py`; change them together.

## Theory

**Bed-load transport rate.** For each edge, the dimensionless shear stress $`\tau_*`$ is obtained from the depth and velocity
averaged over the two cells, and the Ashida–Michiue formula[^ashida72] gives the dimensionless transport rate $`q_{b*}`$.

```math
\tau_* = \frac{n^2 \lvert\mathbf{V}\rvert^2}{s\, d_{50}\, h^{1/3}},
\qquad
q_{b*} = 17\,\tau_*^{3/2}\left(1 - \frac{\tau_{*c}}{\tau_*}\right)\left(1 - \sqrt{\frac{\tau_{*c}}{\tau_*}}\right),
\qquad
q_b = q_{b*}\sqrt{s\,g\,d_{50}^3}
```

It is 0 for $`\tau_* \le \tau_{*c}`$. The transport through edge k is $`Q_k = q_b\,(u_e/\lvert\mathbf{V}\rvert_e)\,L_k`$, the rate times
the projection of the flow direction on the edge normal $`u_e/\lvert\mathbf{V}\rvert_e`$ and the passage width $`L_k`$. On an edge
between a channel cell and a dry bank cell the averaged depth is half the channel depth, so without the rules bed load would be
computed from an apparent shear stress.

**Blocking at bank faces.** Call the cell that the bed load of edge k leaves the supplier u and the cell it enters the receiver r.
Bed load is taken to roll on the bed surface, and the transport of an edge is set to 0 when either of the following holds.

```math
\mathrm{R1}:\ h_u \le d_d \;\Rightarrow\; Q_k = 0,
\qquad
\mathrm{R2}:\ z_r \ge z_u + h_u \;\Rightarrow\; Q_k = 0
```

R1 says that no bed load leaves a dry cell, R2 that it does not climb onto ground higher than the water level of the supplier.
The edges where R2 applies are bank faces, and only bank erosion (`f_berode`; not used in this case) exchanges sediment across
them. The direction in which both cells are wet and the receiver's ground is lower (a drop) passes. Both are ENCflow's own rules
(developer.md §84.2). In this case the channel depth never reaches the bank height of 2 m (Results) and the banks stay dry, so the
transport is 0 on every edge of the bank cells: by R2 on edges from the channel to a bank, by R1 on edges from a bank to the channel,
and by the zero mean depth on edges between two bank cells. The ground of the bank cells does not change, not even by rounding.

**Supply limiter.** When the bed load $`V_c`$ leaving cell c ($`Q_k`$ positive out of c) exceeds the amount of soil that can leave
in one update, the transport of every edge leaving cell c is multiplied by a scaling factor $`f_c`$.

```math
V_c = \sum_{k} \max(Q_k,\, 0),
\qquad
f_c = \min\left(1,\ \frac{(1-\lambda)\, s_{d,c}\,\Delta x\,\Delta y}{\Delta t_s\, V_c}\right)
```

After scaling, the thickness that leaves does not exceed the soil depth, so the soil after the update is not negative even without
counting the inflow (criterion 5).

```math
\frac{\Delta t_s\, f_c V_c}{(1-\lambda)\,\Delta x\,\Delta y} \le s_{d,c}
```

The cut that keeps a single edge from exceeding the soil depth and the `fluv_dzmax` cap act before this, and the final step that
discards erosion below the bedrock surface (the discarded volume is reported at the end) remains as a catch for rounding. The
order is given in §3 of the notes. The way the factor is applied is ENCflow's own (developer.md §84.1).

**Volume conservation.** The bed moves with the sediment budget[^exner25]. The transport of an edge is multiplied by the factor of
its supplier.

```math
(1 - \lambda)\frac{\partial z}{\partial t} = -\nabla\cdot\mathbf{q}_b
\quad\Longrightarrow\quad
\Delta z_c = -\frac{\Delta t_s}{(1-\lambda)\,\Delta x\,\Delta y}\sum_{k} f_{u(k)}\, Q_k
```

$`u(k)`$ is the supplier of edge k. The two cells of an edge subtract and add the same transport multiplied by the same factor
(the supplier's), so interior edges cancel in the sum over all cells, and wall edges carry no transport. In the closed domain the
sum of the changes over all cells is 0 at every step, and in floating point only rounding errors remain.

```math
\sum_{i,j} \Delta z_{i,j} = 0
```

If the cut at the bedrock surface discards part of an erosion, it no longer balances the deposition at the receivers and this sum
breaks. The supply limiter is the rule that prevents this.

**Co-moving update.** When the bed moves by Δz, the soil depth $`s_d`$ moves by the same Δz, and the bedrock surface $`z - s_d`$ does
not move. $`(s_d - s_{d0}) - (z - z_0)`$ is 0 apart from rounding.

| Symbol | Meaning | Unit |
|---|---|---|
| z, $`z_0`$ | Ground elevation (bed and banks) and its initial value | m |
| $`s_d`$, $`s_{d0}`$ | Soil depth and its initial value | m |
| h | Water depth | m |
| $`\tau_*`$, $`\tau_{*c}`$ | Dimensionless shear stress and its critical value (`fluv_tausc`) | − |
| n | Manning roughness coefficient | m^(−1/3) s |
| $`\mathbf{V}`$ | Velocity (averaged over the two sides of the edge) | m/s |
| s | Submerged specific gravity of the sediment (`fluv_sgrav`) | − |
| $`d_{50}`$ | Representative grain size (`fluv_d50`) | m |
| $`q_{b*}`$, $`q_b`$ | Dimensionless transport rate and transport per unit width (solid volume) | −, m²/s |
| $`Q_k`$, $`L_k`$, $`u_e`$ | Transport through edge k, passage width, velocity component normal to the edge | m³/s, m, m/s |
| u, r | Supplier (upwind) and receiver cells of an edge | − |
| $`d_d`$ | Depth threshold for a dry cell (`dd`) | m |
| $`V_c`$, $`f_c`$ | Bed load leaving cell c and its scaling factor | m³/s, − |
| λ | Porosity of the bed (`fluv_porosity`) | − |
| $`\Delta t_s`$ | Landform time step (here Δt × morfac = 0.05 s) | s |

## Pass criteria

`Run.sh` runs the 2 configurations, judges the final `save*/state.dat` (double precision) of each with
`Check_bankface.py <save directory> <sd0>`, and prints `=== bankface verification PASS ===` when both pass. $`z_0`$ and the dry bank
cells (cells with initial depth 0; rows 1 to 5 and 16 to 20) are obtained from the functions of `make_init.py`.

**1. The sediment volume is conserved** (sum over all cells; unit m·cell).

```math
\left|\sum_{i,j} (z - z_0)\right| < 10^{-9}
```

**2. The dry banks do not move** (cells with initial depth 0).

```math
\max_{\mathrm{bank}}\left|z - z_0\right| = 0
```

**3. Bed and soil move together** (all cells).

```math
\max_{i,j}\left|(s_d - s_{d0}) - (z - z_0)\right| < 10^{-10}\ \mathrm{m}
```

**4. The channel bed moved** (cells with positive initial depth). A check that the computation is not idling.

```math
\max_{\mathrm{channel}}\left|z - z_0\right| > 10^{-4}\ \mathrm{m}
```

**5. The soil does not become negative** (all cells).

```math
\min_{i,j} s_d \ge 0
```

## Results

![Results: maps of bed change of the 2 configurations, profile along the row next to the bank, row maxima, water level and bank height, judged values](figs/result.webp)

**Figure 2** Results (t = 60 s). (a)(b) Maps of the bed change $`z - z_0`$ (common colour scale). Hatching marks the dry banks; the dots
in (b) are cells with bare bedrock ($`s_d \le 10^{-12}`$ m). (c) Bed change along the row next to the bank (row 6). The dashed line is
the bedrock surface of the thin soil, $`z - z_0 = -s_{d0}`$; by the co-moving identity, criterion 5 is the same as the bed not going
below this line. (d) Row maximum of $`\lvert z - z_0\rvert`$. The grey rows of the dry banks are exactly 0 (criterion 2). (e) Water
level along the central row of the channel and the bank ground (thick soil). The dashed line is the initial ground elevation plus the
maximum depth of the run. (f) Values of criteria 1, 3 and 4. Grey is the pass range and the dashed line the threshold.

| Configuration | (1) volume sum (m·cell) | (2) bank maximum (m) | (3) co-update difference (m) | (4) channel maximum (m) | (5) soil minimum (m) |
|---|---|---|---|---|---|
| Thick soil (10 m) | 1.901e-13 | 0 | 1.776e-15 | 1.135e-2 | 9.989 |
| Thin soil (0.5 mm) | 8.171e-14 | 0 | 4.025e-14 | 6.042e-3 | 0 |
| Threshold | < 1e-9 | = 0 | < 1e-10 | > 1e-4 | ≥ 0 |

- Banks: the maximum depth of the run is 1.035 m in the channel (just before the east wall; `H9999.txt`). In every column the bank
  ground is at least 0.965 m higher than the initial ground elevation plus the maximum depth (the bed changes by 12 mm or less), and
  the depth on the banks stays 0 to the 4 printed digits (both configurations). R1 or R2 applies to the edges of the bank cells
  throughout, so criterion 2 is exactly 0 rather than of rounding size.
- Thick soil: the bed change is nearly uniform across the channel (rows of the same column differ by 0.37 mm or less). x = 8 to
  34 m (i = 9 to 34) is scoured; the deepest scour, 11.35 mm (the value of criterion 4), is in the cell at the initial depth step
  (i = 30) of the row next to the bank. x = 34 to 60 m is deposition of up to 7.99 mm (i = 52), and x = 0 to 8 m at the west wall
  also gains up to 3.75 mm. Scour and deposition are 1.493 m³ each (sum of the change of z; the solid volume is 1 − λ times this), and
  the volume sum (criterion 1) is of order 1e-13 of that, about 107 spacings of a double-precision z (1.8e-15 m). Neither the supply
  limiter nor the `fluv_dzmax` cap acts (no warnings at the end).
- Thin soil: at x = 2 to 51 m (i = 3 to 51) the soil is nearly used up (4.1 μm or less remains), and in 380 of these cells at x = 13
  to 51 m ($`s_d \le 10^{-12}`$ m; 377 cells exactly 0) the bedrock is bare. The bed goes down to the bedrock surface
  ($`z - z_0 = -0.5`$ mm) and stops, and the transported sediment settles at the east wall at x = 55 to 60 m (up to 6.04 mm; the value
  of criterion 4) and at the west wall at x = 0 to 2 m. Scour and deposition are 0.248 m³ each, 83 % of all the soil in the channel
  (600 cells × 0.5 mm = 0.300 m³). The supply limiter acts 325,714 times (cell × update; 45 % of the 600 channel cells × 1200
  updates), and the warning about the cut at the bedrock surface (printed when the discarded volume exceeds 1e-9 m³) does not appear.
- Co-moving update (criterion 3): with thick soil the difference is 1.8e-15 m (1 spacing of z) in 1 cell and exactly 0 in the other
  cells. Both z (9.88 to 12.00 m) and $`s_d`$ (9.989 to 10.008 m) lie between 8 and 16, where the spacing of doubles is the same, so
  adding the same Δz almost always rounds the same way. With thin soil the spacing of $`s_d`$ is finer, and the rounding of z
  accumulates over 1200 updates to 4.0e-14 m (about 23 spacings of z).
- The bed change is nearly symmetric about the centre line of the channel; rows j and 21 − j differ by 5.3e-9 m or less (not judged;
  the cause of the deviation from symmetry has not been isolated).
- Computations not in Run.sh (values from running the same 2 configurations with code that has neither R1, R2 nor the supply limiter;
  0.39 mm and 0.57 m³ are also recorded in developer.md §84.2): the $`\max\lvert z - z_0\rvert`$ of the dry banks is 0.39 mm (thick
  soil) and 0.50 mm (thin soil), and the volume sum of the thin soil is 0.95 m·cell (0.57 m³ of solid volume; the records do not
  break the discrepancy down, and it is not isolated here), so criteria 1 and 2 fail. In a configuration with a discharge of
  8 m³/s through the same channel for 120 s, the ground of the dry banks moves by up to 3.9 cm (developer.md §84.2).

## Limitations

- The amount of bed change is compared neither with an analytical solution nor with a reference. Criterion 4 only checks that the
  bed moved. The transport formula is checked in [test/taupart](../../taupart/en/README.md), and the basic volume conservation in a
  closed box in [test/fluvial](../../fluvial/en/README.md).
- The banks are always dry and at least 0.965 m above the water, so banks getting wet or overtopped, the edge of R2 (receiver ground
  and supplier water level at nearly the same height) and a drop with both cells wet and the receiver lower (the direction that
  passes) are not exercised.
- Bank erosion (`f_berode`), which exchanges sediment across bank faces, is not used. The check with bank erosion added to the same
  terrain and flow is [test/berode](../../berode/en/README.md).
- R1 and R2 are ENCflow's own simplification that bed load "does not leave a dry cell and does not climb above the water level"; the
  accuracy of the transport itself near the banks is not checked.
- The supply limiter scales all outflows of a cell by the same ratio, so the split of the outflow between directions stays at the
  ratio before the limiter.
- The domain is closed, so outflow through open boundaries and sediment feed are not exercised
  ([test/sedfeed](../../sedfeed/en/README.md), [test/sedinflow](../../sedinflow/en/README.md)). The computation is short (60 s) with
  morfac 1, so landform acceleration is not exercised either.
- Bedrock incision (`f_rockinc`) after the bedrock is exposed in the thin soil is not used ([test/rockinc](../../rockinc/en/README.md)).

## How to run

```
make
./Run.sh            # serial (2 configurations, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks; default 2; after Run.sh)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English: python3 Fig.py en, in en/figs/)
```

There is no comparison with a reference; `Check_bankface.py` decides pass or fail. `Run.sh` makes the inputs (`zinit.txt`,
`hinit.txt`) with `make_init.py` before the runs and copies `save*/` to `save*_serial/` at the end. `Run_MPI.sh` runs the same
2 configurations on N ranks with the same checks and compares `state.dat` byte by byte with the serial result in `save*_serial/`.
On 2 ranks the band boundary runs along the centre line of the channel (between rows 10 and 11); on 4 ranks the boundaries between
bank and channel (between rows 5 and 6 and between rows 15 and 16) are band boundaries as well.

| File | Contents |
|---|---|
| `param.txt`, `param_thin.txt` | The 2 configurations |
| `make_init.py` | Makes the terrain `zinit.txt` and the initial depth `hinit.txt` (its constants are also used by `Check_bankface.py` and `Fig.py`) |
| `Check_bankface.py` | Criteria 1 to 5 (`Check_bankface.py <save directory> <sd0>`) |
| `Run.sh`, `Run_MPI.sh` | Runs and checks |
| `Fig.py` | Figures 1 and 2 |
| `save*/state.dat` | Final state (double precision; read by the checks and the figures) |
| `save*_serial/` | Serial saves copied by `Run.sh` (for the byte comparison of `Run_MPI.sh`) |
| `result*/` | Text output at t = 0 and 60 s, maximum depth of the run `H9999.txt`, `Log.txt` (Figure 2 (e) reads `Z0000.txt` and `H9999.txt`) |
| `Screen.log` | Screen output (including the warning with the count of the supply limiter) |

## Related documents

- "Bedload (f_fluvial)" in [Sediment and landform change](../../../docs/en/users_guide/geomorph.md#bedload-f_fluvial) — `f_fluvial`,
  transport formulas, treatment of bank faces. The end-of-run warnings (count of the supply limiter, cut at the bedrock surface) are
  in [Output and monitoring](../../../docs/en/users_guide/geomorph.md#output-and-monitoring) of the same chapter
- [Notes on sediment transport](../../../docs/en/users_guide/sediment.md#3-bedload-f_fluvial) §3 (transport formulas, Exner
  equation, order of the safeguards against overshoot, blocking at bank faces)
- developer.md §84.1 (supply limiter), §84.2 (blocking at bank faces), docs/meander_plan.md (design of meandering and bank
  erosion, in Japanese; the two rules are its stage 0)
- [test/fluvial](../../fluvial/en/README.md) (volume conservation of bed load), [test/berode](../../berode/en/README.md) (bank erosion
  on the same terrain), [test/bendsed](../../bendsed/en/README.md) (bed-load direction correction in bends),
  [test/repose](../../repose/en/README.md) (angle-of-repose collapse)

## References

[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^exner25]: Exner, F. M. (1925): Über die Wechselwirkung zwischen Wasser und Geschiebe in Flüssen. *Sitzungsber. Akad. Wiss. Wien, Math.-Naturwiss. Kl.*, 134, 165–204.
