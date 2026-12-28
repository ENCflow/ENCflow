# test/fixation — Fixation of inner-bank bars (f_fixation)

> English mirror of test/fixation/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A bar in a straight channel checks whether fixation grows on a bar that dries at low water, and whether the bar resists
erosion once a flood submerges it. The growth of the degree of fixation $`a`$ and its decay under water are compared with
analytic solutions, and the effects of fixation (the bar is not eroded, $`a`$ returns to 0 when the bar is eroded, the
roughness slows the flow, suspended sediment settles) are judged by comparison with configurations without fixation and
by inequalities. That a subsidence of the ground as a whole (prescribed bed motion) is not counted as erosion is checked
by agreement with the configuration without the subsidence. The equations are in "Fixation" of the
[sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3.

The degree of fixation of the dry bar and banks at 10 minutes matches the analytic value 0.811124 within 4.0e-14 in the
saved values, and the decay of the submerged bar matches the analytic solution within a relative 6.4e-13. During the
20 minutes of the flood, the bar without fixation loses 2.5 mm on average, and the bar fixed with c_τ = 100 is not eroded
in a single cell. Lowering the ground uniformly by 0.2 m during the flood leaves the degree of fixation and the change of
the ground equal, to round-off, to those of the run without the subsidence.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section, inflow hydrograph, profile of soil thickness](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The southern 3 rows (rows 13–15) of a channel 10 m wide (rows 6–15) form a bar 0.1 m above
the bed, and dry banks 2 m above the bed lie on both sides. Discharge is given to rows 6–12 of the western column, and the
east edge is a free outflow. The hatched columns have soil thickness 0 (non-erodible), and the criteria look only at the
dashed reach (columns 26–49). (b) Cross-section in the judged reach. The low-water depth of 0.06 m is shallower than the
height of the bar, so the bar is dry. The dashed line is an example of the flood surface (off at 20 minutes), which
submerges the bar. (c) Inflow discharge. (d) Soil thickness. The non-erodible columns at both ends and the ramps stop
the scour at the inflow end, which has no sediment supply, and at the free-outflow east end.

| Item | Value |
|---|---|
| Domain, grid | 60 m × 20 m (60 × 20 cells, Δx = Δy = 1 m); walls on the north, south and west; free outflow on the east edge (`f_bc_e = 1`) |
| Channel | 10 m wide (rows 6–15); bed slope 0.002 (higher in the west); dry banks 2 m above the bed on both sides (rows 1–5, 16–20) |
| Bar | the southern 3 rows of the channel (rows 13–15), 0.1 m above the bed |
| Initial | depth 0.06 m in the channel except the bar (rows 6–12); the bar and the banks are dry |
| Inflow | rows 6–12 of column 1 (split evenly over the 7 cells); 0.1 m³/s for 0–10 minutes, rising to 1.7 m³/s over 10–11 minutes, then constant |
| Roughness | n = 0.03 |
| Bed load | Ashida–Michiue formula, d50 = 2 mm, τ*c = 0.05, submerged specific gravity 1.65, porosity 0.4, cap on the bed change per update `fluv_dzmax` = 0.005 m |
| Soil thickness | 0 (non-erodible) in columns 1–5 and 55–60, 10 m in columns 25–50, linear ramps in between (same in all rows) |
| Fixation | fixation time T_fix = 0.1 h = 360 s (`fix_tfix`), `morfac` = 1; the coefficients of each configuration are in the table below |
| Time | dt = 0.05 s, 30 minutes (1800 s); the ground is updated every step |
| Output | H, V, Z and Sd (and Fx with fixation) at 0, 10, 20 and 30 minutes into `result_<configuration>/`, and the final state into `save_<configuration>/` (with `geomorph_fixation.dat` when fixation is on) |

| Configuration | Difference | Criteria |
|---|---|---|
| off | no fixation (`f_fixation = 0`) | 3, 6 |
| on | fixation; c_τ = 100 (`fix_ctau`), dz_reset = 0.1 m (`fix_dzreset`) | 1, 2, 3, 5, 7, 9 |
| weak | c_τ = 0.5, dz_reset = 0.002 m | 2, 4, 5 |
| decay | on + decay under water T_dec = 0.1 h = 360 s (`fix_tdec`) | 9 |
| rough | on + roughness increment ratio c_n = 2 (`fix_cn`) | 7 |
| susp_off | off + suspended sediment (grain size 0.2 mm, inflow concentration 0.002 from 11 minutes) | 8 |
| susp_on | on + suspended sediment (equilibrium concentration by the linear excess-shear formula; `f_esform = 1`) | 8 |
| susp_on2 | on + suspended sediment (Itakura–Kishi formula; `f_esform = 2`) | 8 |
| susp_on3 | on + suspended sediment (pickup function of van Rijn; `f_esform = 3`, default coefficient) | 8 |
| susp_mix | susp_on with rearranged discharges for the suspended sediment (`f_scalar_flux = 1`, the default) + transverse mixing of natural size, 0.15 h u* (`susp_disp_t = 0.15`) | 11 |
| sub | on + prescribed bed motion (`fn_bedmotion`): between 20 and 21 minutes, while the bar is submerged, all cells subside equally by 0.2 m (twice dz_reset) | 10 |
| rt1 → rt2 | rough split into two runs at 10 minutes; rt2 restarts from the save of rt1 | 1, restart agreement |

susp_off, susp_on, susp_on2 and susp_on3 do not rearrange the discharges that carry the suspended sediment (`f_scalar_flux = 0`).
In a straight channel, only the numerical error by which the diagonal links mix the sediment with the neighbouring rows brings
suspended sediment onto the bar. The default rearrangement removes that error, so hardly any sand would arrive (susp_mix), and the
capture of sand by the fixed bar could not be checked.

## Theory

**Growth and decay of the degree of fixation.** In a dry cell (depth at or below the dry threshold) the degree of
fixation $`a`$ approaches 1 with the fixation time $`T_{\mathrm{fix}}`$, and under water it decreases with the decay time
$`T_{\mathrm{dec}}`$ (developer.md §84.6, §84.13).

```math
a \leftarrow 1 - (1 - a)\,e^{-\Delta t_m/T_{\mathrm{fix}}}\quad(\text{dry}),
\qquad
a \leftarrow a\,e^{-\Delta t_m/T_{\mathrm{dec}}}\quad(\text{wet})
```

$`\Delta t_m`$ is the interval of the morphological update (including `morfac`). In a cell that stays dry from $`a = 0`$,
$`a = 1 - e^{-t/T_{\mathrm{fix}}}`$, and at the end of the low water (t = 600 s) it takes the value below.

```math
a(600\ \mathrm{s}) = 1 - e^{-600/360} = 0.811124397
```

on has no decay under water, so $`a`$ of the bar stops at its value $`a_{\mathrm{on}}`$ at the time of submersion $`t_w`$.
The bar of decay decreases exponentially from there.

```math
a_{\mathrm{decay}}(1800\ \mathrm{s}) = a_{\mathrm{on}}\,e^{-(1800 - t_w)/T_{\mathrm{dec}}},
\qquad
t_w = -T_{\mathrm{fix}}\ln\left(1 - a_{\mathrm{on}}\right)
```

**Effect on erosion.** Bed load whose supplying side is a fixed cell is computed with the critical shear stress of the
Ashida–Michiue formula[^ashida72] replaced by $`\tau_{*c}(1 + c_\tau a)`$ (0 below the threshold). $`a`$ of the receiving
cell is not used, so deposition on a fixed cell is not hindered. Under water, $`a`$ returns to 0 when the accumulated
erosion depth below the fixed surface $`z_{\mathrm{ref}}`$ (the ground level when the cell was last dry, pushed up by
deposition) exceeds dz_reset.

```math
\tau_{*c} \;\to\; \tau_{*c}\left(1 + c_\tau\,a\right),
\qquad
a \to 0\quad\left(\text{when}\ z_{\mathrm{ref}} - z > dz_{\mathrm{reset}}\right)
```

The dimensionless shear stress on the bar during the flood, estimated from the cell values, is 0.11–0.18 and exceeds
τ*c = 0.05. With c_τ = 100 and $`a \approx 0.84`$ the threshold becomes 4.2 and the bar is not eroded; with c_τ = 0.5 it is
0.071 and the bar is eroded.

**Roughness and suspended sediment.** With c_n > 0, the Manning coefficient in the friction term of the flow becomes
$`n(1 + c_n a)`$ (the dimensionless shear stress of sediment transport is evaluated with the original $`n`$). For suspended
sediment only the erosion term (the equilibrium concentration) is reduced with the same c_τ, and settling is unchanged.
The linear excess-shear formula (`f_esform = 1`) and the pickup function of van Rijn (`f_esform = 3`)[^vanrijn19] raise
their threshold to $`\tau_{*c,s}(1 + c_\tau a)`$, and the Itakura–Kishi formula (`f_esform = 2`)[^itakura80], which has no
threshold, divides the equilibrium concentration by $`1 + c_\tau a`$ (developer.md §84.8, §214).

```math
n \;\to\; n\left(1 + c_n\,a\right),
\qquad
C_{eq} \;\to\; \frac{C_{eq}}{1 + c_\tau\,a}\quad(\text{Itakura–Kishi})
```

**ENCflow's own treatment.** The degree of fixation $`a`$ with c_τ is a continuous relaxation of the binary treatment of
Asahi et al.[^asahi13], which removes cells whose dry duration exceeds a threshold from the computation as floodplain;
c_τ → ∞ corresponds to it. T_fix and c_τ have no standard values in the literature, so they have no defaults
(developer.md §84.12). The reset by accumulated erosion depth, the decay under water, and the effects on roughness and
suspended sediment are simplifications of ENCflow's own.

**Subsidence of the ground as a whole.** When the ground subsides in an earthquake, the fixed surface (the surface layer
held by roots) moves with it, so the displacement is not erosion. The displacement that the prescribed bed motion adds to
the ground level $`z`$ is also added to $`z_{\mathrm{ref}}`$, and $`z_{\mathrm{ref}} - z`$ does not change. If all cells
move equally, the slopes of the ground and of the water surface and the depths do not change, and the boundaries (inflow
of discharge and free outflow) do not depend on the elevation, so the flow, the degree of fixation and the change of the
ground are those of the run without the subsidence.

**What is compared.** Growth and decay are compared with the analytic solutions above, the effects with the
configurations without fixation (off, susp_off), and the subsidence with the configuration without it (on); properties
that must follow from the rules are also checked ($`a = 0`$ in
wet cells, $`0 \le a \le 1`$, and the reset invariant $`z_{\mathrm{ref}} - z \le dz_{\mathrm{reset}}`$).

| Symbol | Meaning | Unit |
|---|---|---|
| $`a`$ | degree of fixation (output Fx) | — |
| $`\Delta t_m`$ | interval of the morphological update (here dt = 0.05 s) | s |
| $`T_{\mathrm{fix}}`$, $`T_{\mathrm{dec}}`$ | fixation time (360) and decay time under water (360 in decay) | s |
| $`t_w`$ | time at which a bar cell is submerged | s |
| $`a_{\mathrm{on}}`$ | final saved value of the bar in on (the value frozen at submersion) | — |
| $`\tau_{*c}`$, $`\tau_{*c,s}`$ | critical dimensionless shear stress of bed load and suspended sediment (0.05) | — |
| $`c_\tau`$ | increment ratio of the critical shear stress by fixation (100 in on, 0.5 in weak) | — |
| $`z`$, $`z_{\mathrm{ref}}`$ | ground level and fixed surface | m |
| $`dz_{\mathrm{reset}}`$ | erosion depth of the reset (0.1 in on, 0.002 in weak) | m |
| $`n`$, $`c_n`$ | Manning coefficient (0.03) and roughness increment ratio (2 in rough) | s/m^(1/3), — |
| $`C_{eq}`$ | equilibrium concentration of suspended sediment | — |

## Pass criteria

`Check_fixation.py` reads the text outputs (Fx, Z, H, V) of `result_<configuration>/` and `state.dat` (ground level) and
`geomorph_fixation.dat` ($`a`$ and $`z_{\mathrm{ref}}`$) of `save_<configuration>/`. The cells are, within the judged
reach (columns 26–49), the bar (the 72 cells of rows 13–15), the always-wet channel (rows 6–12) and the banks next to the
channel (rows 5 and 16). $`\Delta z`$ is the change of the ground from 10 to 30 minutes (`Z0003.txt` − `Z0001.txt`).
Each item is judged by the following inequality.

**1. Growth law** (saved values of rt1 at 10 minutes, and the text output of on at 10 minutes).

```math
\max_{\text{bar, banks}}\left|a^{\mathrm{rt1}} - 0.811124397\right| < 10^{-9},
\qquad
\max_{\text{bar, banks}}\left|a^{\mathrm{on}}_{\mathrm{Fx}} - 0.811124397\right| < 10^{-4}
```

**2. $`a`$ of the always-wet channel is 0** (outputs of on and weak at 10, 20 and 30 minutes, and the final saved values): $`\max_{\text{channel}}\lvert a\rvert = 0`$.

**3. The fixed bar is not eroded** (on and off). $`N`$ is the number of bar cells; 36 is half of the bar cells of the judged
reach.

```math
\min_{\text{bar}}\Delta z^{\mathrm{on}} \ge 0,
\qquad
N\left(\Delta z^{\mathrm{off}} < -0.001\ \mathrm{m}\right) \ge 36
```

**4. $`a`$ returns to 0 when the bar is eroded** (final saved values of weak).

```math
N\left(a^{\mathrm{weak}} = 0\right) \ge 1\quad(\text{bar}),
\qquad
\max_{\text{bar, channel}}\left(z_{\mathrm{ref}} - z\right) \le 0.002\ \mathrm{m}
```

**5. $`a`$ lies between 0 and 1** (all cells of the outputs of on and weak at 0–30 minutes): $`0 \le a \le 1`$.

**6. No traces without fixation** (off). `result_off/` has no Fx output, and `save_off/` has no `geomorph_fixation.dat`.

**7. The roughness slows the flow and the discharge is kept** (on and rough at 30 minutes). $`\overline{V}`$ is the mean
speed on the bar, and $`Q_{\mathrm{sec}}`$ is the mean over the columns of the judged reach of the section discharge
approximated with the cell-centre $`V`$ and $`h`$ (for each of on and rough).

```math
\frac{\overline{V}^{\mathrm{rough}}}{\overline{V}^{\mathrm{on}}} < 0.7,
\qquad
\left|\frac{Q_{\mathrm{sec}}}{1.7\ \mathrm{m^3/s}} - 1\right| < 0.05,
\qquad
Q_{\mathrm{sec}} = \frac{1}{24}\sum_{i=26}^{49}\sum_{j=6}^{15} V_{i,j}\,h_{i,j}\,\Delta y
```

**8. Suspended sediment settles on the fixed bar** (each of susp_on, susp_on2 and susp_on3). The mean on the right-hand
side is that of the bar of susp_off.

```math
\min_{\text{bar}}\Delta z > 0,
\qquad
\overline{\Delta z} > \overline{\Delta z}^{\,\mathrm{off}} + 0.02\ \mathrm{m}
```

**9. Decay under water** (final saved values of decay and on). $`t_w`$ is obtained from the saved value of on as
$`-360\ln(1 - a^{\mathrm{on}})`$.

```math
\max_{\text{bar}}\left|\frac{a^{\mathrm{decay}}}{a^{\mathrm{on}}\,e^{-(1800 - t_w)/360}} - 1\right| < 10^{-3},
\qquad
\max_{\text{banks}}\left|a^{\mathrm{decay}} - a^{\mathrm{on}}\right| = 0,
\qquad
\max_{\text{channel}}\left|a^{\mathrm{decay}}\right| = 0
```

**10. A subsidence is not counted as erosion** (final saved values of sub and on; all cells).

```math
\max\left|a^{\mathrm{sub}} - a^{\mathrm{on}}\right| < 10^{-9},
\qquad
\max\left|z^{\mathrm{sub}} - \left(z^{\mathrm{on}} - 0.2\ \mathrm{m}\right)\right| < 10^{-9}\ \mathrm{m}
```

**11. Without the transverse mixing by the numerical error, the suspended sediment does not reach the interior of the
bar** (susp_mix). The mean on the right-hand side is that of the bar of susp_off.

```math
\min_{\text{bar}}\Delta z \ge 0,
\qquad
\overline{\Delta z} > \overline{\Delta z}^{\,\mathrm{off}} + 0.02\ \mathrm{m},
\qquad
\max_{\text{rows 14, 15}}\Delta z \le 0.001\ \mathrm{m}
```

`Run.sh` also checks that `state.dat` and `geomorph_fixation.dat` of `save_rt/`, restarted as rt1 → rt2, are
byte-identical to the straight run rough. There is no comparison with a reference.

## Results

![Results: time course of fixation, change of the bar, speed at 30 minutes, change of the ground by row](figs/result.webp)

**Figure 2** (a) Degree of fixation in the judged reach. The points are the means of the outputs, and the vertical bars
the range over the cells. The dashed line is the analytic solution while dry, and the thin lines are the analytic
solutions for the mean $`a_{\mathrm{on}}`$ of on (frozen after submersion) and decay (decaying after submersion). (b)
$`\Delta z`$ of the 72 bar cells of the judged reach. The black bars are the means, and the open circles are the cells of
weak reset to $`a = 0`$. (c) Speed by row at 30 minutes. (d) $`\Delta z`$ by row. (c) and (d) are means over the judged
reach, and the grey band marks the rows of the bar.

| Criterion | Quantity | Value | Bound | Result |
|---|---|---|---|---|
| 1 | error of $`a`$ at 10 minutes (saved / text) | 4.04e-14 / 2.44e-5 | 1e-9 / 1e-4 | pass |
| 2 | largest $`a`$ in the channel | 0 | 0 | pass |
| 3 | smallest Δz of the bar in on / cells below −1 mm in off | 0 / 58 cells (mean −2.5 mm) | at least 0 / at least 36 | pass |
| 4 | cells with a = 0 in weak / largest z_ref − z | 11 / 1.992 mm | at least 1 / at most 2 mm | pass |
| 5 | range of $`a`$ | 0–0.9933 | 0–1 | pass |
| 6 | Fx output and saved file of off | none | none | pass |
| 7 | ratio of the bar speeds / section discharge | 0.241/0.509 = 0.474 / on 1.745, rough 1.712 m³/s | below 0.7 / 1.7 ± 5 % | pass |
| 8 | smallest and mean Δz of the bar (susp_on / susp_on2 / susp_on3) and the mean of susp_off | 0.5, 40.6 mm / 0.6, 53.4 mm / 0.1, 57.2 mm and +2.9 mm | smallest positive, means differ by more than 20 mm | pass |
| 9 | relative deviation of decay / differences in banks and channel | 6.43e-13 / 0, 0 | below 1e-3 / 0 | pass |
| 10 | difference of $`a`$ between sub and on / remainder of the ground-level difference after removing the subsidence | 0 / 2.5e-13 m | 1e-9 / 1e-9 m | pass |
| 11 | smallest and mean Δz of the bar / largest Δz of rows 14 and 15 in susp_mix | 0, 25.5 mm / 0.2 mm | at least 0, means differ by more than 20 mm / at most 1 mm | pass |
| restart | saves of rt1 → rt2 and rough | byte-identical | identical | pass |

| Configuration | a of the bar (means at 10, 20, 30 minutes) | mean Δz of the bar (mm) | range of Δz of the bar (mm) | Δz of row 12 (mm) | Δz of row 13 (mm) |
|---|---|---:|---|---:|---:|
| off | — | −2.5 | −6.1 to +0.4 | −6.2 | −3.2 |
| on | 0.811, 0.838, 0.838 | +25.9 | 0 to +82.5 | −89.5 | +77.7 |
| weak | 0.811, 0.803, 0.709 | +6.4 | −42.6 to +36.2 | −36.7 | +28.4 |
| decay | 0.811, 0.185, 0.035 | +25.9 | 0 to +82.5 | −89.5 | +77.7 |
| rough | 0.811, 0.839, 0.839 | +6.9 | 0 to +25.3 | −29.4 | +20.6 |
| susp_off | — | +2.9 | −5.1 to +16.5 | −47.7 | +13.7 |
| susp_on | 0.811, 0.838, 0.838 | +40.6 | +0.5 to +118.3 | −160.9 | +114.7 |
| susp_on2 | 0.811, 0.838, 0.838 | +53.4 | +0.6 to +157.3 | −266.1 | +149.4 |
| susp_on3 | 0.811, 0.845, 0.845 | +57.2 | +0.1 to +187.9 | −949.3 | +166.5 |
| susp_mix | 0.811, 0.838, 0.838 | +25.5 | 0 to +79.9 | −115.1 | +76.3 |

- At 10 minutes $`a`$ matches the analytic solution within 4.0e-14 in the saved values in every cell of the bar and the
  banks; the error of 2.4e-5 in the text output is the rounding of the 4-decimal print. The banks that stay dry follow the
  analytic solution at 20 and 30 minutes too (0.964326, 0.993262). $`a`$ of the bar in on stops at 0.830–0.846, and the
  times of submersion obtained back from it are 638–673 s (while the inflow rises and just after).
- In off, 58 of the 72 cells are eroded deeper than 1 mm, and 5 of them deeper than 5 mm. Row 13 next to the channel is
  eroded most (row mean −3.2 mm; −2.3 and −2.1 mm in rows 14 and 15).
- In on, bed load carried from the channel settles on row 13, the channel side of the bar (row mean +78 mm, at most
  +83 mm), and the neighbouring channel row 12 is scoured by 90 mm. A fixed cell accepts deposition but not erosion, so a
  single flood of 20 minutes builds a ridge about 0.08 m high along the edge of the bar with a trench beside it. The flow
  gathers in row 12 (speed 0.874 m/s; 0.748 m/s in off), and the ground of bar rows 14 and 15 does not change. This shape
  is not judged.
- In weak, 7 cells of bar row 14 and 4 cells of row 15 are eroded and reset to $`a = 0`$ (Δz from −43 to −3 mm). The cells
  not reset have Δz from −2 to +36 mm and $`a`$ of 0.83–0.85, so the open circles of Figure 2 (b) lie below the filled ones.
  The largest $`z_{\mathrm{ref}} - z`$, 1.992 mm, lies just below the bound of 2 mm that the reset rule keeps.
- The bar of decay is not eroded even when $`a`$ has decayed to 0.033–0.037, and its ground in the judged reach equals that
  of on within 0.1 mm. The dimensionless shear stress on the bar (at most 0.161 by the estimate) does not reach the
  decayed threshold $`0.05(1 + 100 \times 0.033) = 0.21`$, so this test checks the decay law but not the decay acting on
  erosion.
- The speed on the bar in rough is 0.474 times that in on. The section discharge approximated with the cell-centre values
  is +2.7 % in on, +0.7 % in rough and +0.6 % in off, so on keeps a margin of 2.3 % to the allowance of 5 %.
- With suspended sediment, the fixed bar gains in every cell (means +40.6 to +57.2 mm), and the difference from the bar
  without fixation (+2.9 mm) is 1.9–2.7 times the bound of 20 mm. The bar without fixation gains in row 13 (+14 mm) and is
  eroded in rows 14 and 15 (−3.0 and −2.0 mm). On the fixed bar too, most of the deposit is in row 13; rows 14 and 15 gain
  +0.1 to +10 mm, and the smallest gains of +0.1 mm (susp_on3) and +0.5 and +0.6 mm (the other two) are close to the bound
  of 0.
- **The suspended sediment that settled on this bar was carried there by the numerical error.** In a straight channel
  hardly any water flows towards the bar, so only transverse mixing can bring suspended sediment onto it. In susp_on,
  row 13 gains 37 mm and row 14 gains 6 mm more than in on, which has no suspended sediment (+77.7 mm in row 13, deposited
  from bed load). What carried this sediment is the numerical error by which the diagonal links mix it with the
  neighbouring rows ([effects of numerical diffusion](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-impact)).
  In susp_mix, which adds transverse mixing of natural size (0.15 h u*) to the default calculation, where the error is
  removed (`f_scalar_flux = 1`), row 13 is almost the same as in on (+76.3 mm) and rows 14 and 15 gain at most 0.2 mm. Even with the stronger
  mixing of 0.6 h u*, row 13 gained 82 mm and row 14 0.4 mm (a computation not included in Run.sh). Sand of 0.2 mm
  settles before it is mixed into the interior.
- In susp_on3 the channel is scoured by 0.95 m in row 12 (6 times susp_on, 4 times susp_on2), and the run warns that the
  volume concentration exceeded the dilute limit of 0.1 (at most 0.146). The formula takes the shear by the roughness of
  the grains, but this configuration evaluates it with the roughness of the channel, n = 0.03, so the pickup comes out
  large (by an estimate at a speed of 0.9 m/s and a depth of 0.3 m, about 6 times that with the grain roughness of
  0.0117 for sand of 0.2 mm). In a real computation, use the grain roughness `sed_rn` together with this formula
  ("Pickup in fast flows" of the [supplement](../../../docs/en/users_guide/sediment.md)). This test looks only at the
  fixed bar; the scour of the channel is not judged.
- In sub the submerged bar subsides by 0.2 m within one minute, and yet its $`a`$ keeps the mean of 0.838 and the change of
  the ground is that of on. A program that does not move the fixed surface with the ground counts this subsidence as
  erosion: $`a`$ returned to 0 in every cell of the bar, and 30 of the 72 cells were then eroded by more than 1 mm (smallest
  Δz −3.3 mm after removing the subsidence; a computation not included in Run.sh).
- Outside the judged reach, the column just downstream of the non-erodible columns (column 6) is scoured in the flood
  (0.29 m in on), and the largest depth in the screen output (0.57 m at 30 minutes of on) is there. The ramps reduce this
  scour but do not remove it (a reach that is not judged).

## Limitations

- T_fix and c_τ have no standard values in the literature, and the test uses only c_τ = 100 and 0.5, which give clear
  differences (intermediate values are not checked).
- For the decay under water only the law of $`a`$ is checked, not the renewed erosion of a decayed bar (see Results).
- The shape in which fixed cells act as a sink for bed load and the edge of the bar grows (the ridge in row 13 and the
  trench in row 12) follows from the rules of the model (deposition is not hindered, only erosion is stopped) and is not
  judged. Vertical deposition on bars in real rivers comes mainly from the fine fraction of suspended sediment
  (developer.md §84.7).
- Item 8 checks only that the fixed bar captures the suspended sediment that arrives. The amount that arrives is set by
  the mixing of the numerical error (item 11), so the thickness of the deposit is not checked as a prediction.
- There is a single flood in a straight channel. The development of a meandering channel under repeated floods and low
  water is shown by `param_fix.txt` and `param_fixsusp.txt` of the example
  [examples/meander](../../../examples/meander/en/README.md).
- Only a subsidence that is equal in all cells is checked. A subsidence that varies in space changes the slopes, and with
  them the flow and the sediment transport, so it cannot be compared with the run without the subsidence.
- Fixation does not act on angle-of-repose avalanching. Its effect on bank erosion (`fix_ctau_bank`) is checked by fix0
  and fix1 of [test/berode](../../berode/en/README.md).

## How to run

```
make
./Run.sh            # serial (13 runs; at most about 10 minutes on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Check_fixation.py` and the restart comparison of `Run.sh` judge pass or fail.
`Run.sh` copies the final states to `save_<configuration>_serial/`, and `Run_MPI.sh` also checks that the MPI
`state.dat` and `geomorph_fixation.dat` are byte-identical to them (with the default build and np = 2, all 11
configurations agree). A computation not included in Run.sh: the saves of serial and MPI (np = 2, 4) runs built with
strict math flags (-O2 -ffp-contract=off) are byte-identical (developer.md §84.6, §84.8), and np = 2, 4 are recorded as
byte-identical to the serial run with the `-Ofast` flags too (§84.13).

| File | Contents |
|---|---|
| `make_init.py` | generates the ground (`zinit.txt`), the initial depth (`hinit.txt`) and the soil thickness (`sdinit.txt`); shares the rows of the channel and the bar and the columns of the judged reach with `Check_fixation.py` and `Fig.py`. With `bm` it also makes the displacement history of configuration sub (`bm_*.txt`) |
| `param_off.txt` and 12 others | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | generate the inputs, carry out the 13 runs, judge, compare the restart |
| `Check_fixation.py` | the pass criteria (items 1–11) |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | output of H, V, Z, Sd and Fx (0, 10, 20, 30 minutes) |
| `save_<configuration>/` | final state (`state.dat`, `geomorph_fixation.dat`); `save_rt1/` is the save of rt1 at 10 minutes |

## Related documents

- [Sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3 — the equations of fixation, and how to use
  it and choose its values
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — the parameters `f_fixation`, `fix_tfix`,
  `fix_ctau`, `fix_dzreset`, `fix_cn`, `fix_tdec`
- [Numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md) §2, §3 — the numerical
  error that mixes suspended sediment with the neighbouring rows, and how to remove it
- [Prescribed bed motion](../../../docs/en/users_guide/bedmotion.md) §10 — displacement of the ground and the rules that
  measure erosion
- developer.md §84.6 (fixation), §84.8 (capture of suspended sediment and dynamic roughness), §84.13 (decay under water
  and the bank coefficient), §84.12 (checking the coefficients against the literature), §84.7 (conveyance of the rows
  next to the walls), §214 (the pickup function of van Rijn), §219 (displacement of the prescribed bed motion and the
  reference level of erosion), §255 (rearranged discharges and the transverse mixing of suspended sediment)
- docs/meander_plan.md §3.4 (study of fixation)
- [test/berode](../../berode/en/README.md), [test/bendsed](../../bendsed/en/README.md),
  [test/repose](../../repose/en/README.md)

## References

[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^itakura80]: Itakura, T. and Kishi, T. (1980): Open channel flow with suspended sediments. *J. Hydraul. Div. ASCE*, 106(HY8), 1325–1343. (implemented in the form of eqs. (3)–(5) of chapter 4 of the iRIC textbook "Practical river hydraulics")
[^vanrijn19]: van Rijn, L. C., Bisschop, R. and van Rhee, C. (2019): Modified sediment pick-up function. *J. Hydraul. Eng.*, 145(1), 06018017. doi:[10.1061/(ASCE)HY.1943-7900.0001549](https://doi.org/10.1061/%28ASCE%29HY.1943-7900.0001549)
[^asahi13]: Asahi, K., Shimizu, Y., Nelson, J. and Parker, G. (2013): Numerical simulation of river meandering with self-evolving banks. *J. Geophys. Res. Earth Surf.*, 118(4), 2208–2229. (§2.4, eq. (33): cells whose dry duration exceeds T_Land are incorporated into the floodplain and removed from the computational domain; the ratio of T_Land to the return period of floods separates the development of meanders; developer.md §84.12)
