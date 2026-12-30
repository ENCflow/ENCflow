# test/inflowadv — rule for the edges touching the outer cells of a segment inflow (advection term and speed cap)

> English mirror of test/inflowadv/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks, with five configurations, that the treatment `f_inflow_edge = 2` of the edges touching the outer cells
of a segment inflow (the inflow cells) causes none of four opposite failures: oscillation of the inflow row, creation of
energy where the end of the inflow segment spills sideways, a supercritical jet just downstream of the inflow, and
throttling of a supercritical inflow. There is no analytic solution to compare with; the yardsticks are the fluctuation of
the discharge series, the energy head (which does not increase downstream in a flow with losses) and the Manning normal
depth. The mechanism is described in [advection schemes](../../../docs/en/users_guide/advection.md) §4.4.

All five configurations pass the four items. The fluctuation of the discharge across row 30 is below 0.01 % of the
mean discharge, the energy head of the first cell of the ditch is 0.065 m lower than that of the middle of the inflow
segment, the energy head of the rows just downstream of the inflow exceeds that of the inflow row by at most 0.032 m
(tolerance 0.1 m), and the depth of the supercritical inflow column is 1.027 times the normal depth.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: the edge rule, the channel-only domain, the side spill and the supercritical segment inflow](figs/setup.webp)

**Figure 1** Setup. (a) The edge rule (schematic). The edges touching the three inflow cells of a segment inflow on the
west side are divided into inward edges (blue; advection term 0 plus the speed cap), edges along the inflow face (orange;
with advection) and edges leaving the segment at its ends (green; with advection). The default 0 sets the advection term
to 0 on all coloured edges and applies no cap. (b) The channel-only domain between walls (osc5, osc3, jet3). The corner
cells at both ends of the inflow segment are closed, so the inflow concentrates in the middle columns. (c) side. Next to
the south end of the inflow segment, a ditch lower than the main channel runs south. (d) steep. A supercritical inflow
enters all 8 rows of the west end of a channel of gradient 1/20.

All five configurations set `f_inflow_edge = 2` and keep the other defaults (advection in the momentum-conserving form,
`f_advection_scheme = 3`). The roughness is n = 0.03.

| Configuration | Content | Run |
|---|---|---|
| `param_osc5.txt` | Channel-only domain, 5 columns × 80 rows between walls (the outer edge of the domain). Δx = 10 m, bed −3.0 → −3.8 m (gradient 1/1000). Segment inflow of 700 m³/s on the north side (`inflow_dist = 2`), water level 0.9 m on the south side (row 80; normal depth 4.72 m), initial depth 4.7 m. The corner cells at both ends of the inflow segment are closed (developer.md §69.9), so the inflow concentrates in the middle 3 columns | dt = 0.5 s, 120 min |
| `param_osc3.txt` | The same domain, 3 columns wide. The inflow is 420 m³/s for the same unit discharge and concentrates in the middle column (normal flow 2.97 m/s, Froude number 0.44) | same |
| `param_jet3.txt` | 700 m³/s into the 3-column domain (same domain, water level and initial depth as osc3) | same |
| `param_side.txt` | Side spill over a fixed bed. 16 columns × 20 rows, Δx = 2 m. The main channel of the segment inflow on the west side (rows 4–8 of column 1, 5 m³/s) leaves through a free outflow on the east side. From (1,9), next to the south end of the inflow segment, a ditch 0.5 m below the main channel (gradient 0.05 southward) runs along the boundary column i = 1 to a free outflow on the south side. Both banks are 1 m above the main-channel bed and dry. Initial depth 0.5 m in the main channel only | dt = 0.05 s, 600 s |
| `param_steep.txt` | Supercritical segment inflow. A channel of gradient 1/20, 60 columns × 8 rows, Δx = 2 m, between walls (4 neighbours, `p_diagratio = 0`). 16 m³/s into all 8 rows of the west side (1 m²/s per unit width; Manning normal depth 0.300 m, Froude number 1.95), free outflow on the east side, initial depth equal to the normal depth. The corner cells (1,1) and (1,8) are duplicated per side and also receive inflow through their north and south faces | dt = 0.05 s, 600 s |

The inflow segments of side and steep cross the boundary between bands with MPI np = 2 and 4. Discharges are recorded
every minute (`dt_recrd = 60`); in the osc configurations they are measured on a line across row 30.

## Theory

**Inflow cells and three kinds of edges.** A segment inflow is a boundary that prescribes the total discharge on the
normal faces of a segment of the outer edge. The prescribed face of an inflow cell passes the whole discharge of the
segment through a normal face of passage width 0.414 Δx (a unit discharge 2.4 times the cell mean), and the cell lacks the
diagonal links outside the domain, so the cell-mean discharge is not consistent as a face flux of the control volume of
the momentum-conserving advection (developer.md §68.40, in Japanese). The advection term of the edges touching an inflow
cell is therefore treated as in the table below.

| Edge | 0 (default) | 1 | 2 (this test) |
|---|---|---|---|
| Inward (normal edges from the inflow face inward and diagonal edges within the width of the segment) | advection 0 | advection 0 | advection 0 + speed cap |
| Along the inflow face (both ends are inflow cells) | advection 0 | with advection | with advection |
| Leaving the segment at its ends (axial and diagonal) | advection 0 | with advection | with advection |

**Speed on an edge without advection.** On an edge whose advection term is 0, the velocity moves towards the balance of
the water-surface gradient and friction without the cost of convective acceleration.

```math
\frac{\partial u_e}{\partial t} = -g\,\frac{\partial \eta}{\partial s} - \frac{g\,n^2\,u_e\lvert u_e\rvert}{h^{4/3}}
\quad\longrightarrow\quad
\lvert u_e\rvert \to \frac{h^{2/3}}{n}\left\lvert\frac{\partial \eta}{\partial s}\right\rvert^{1/2}
```

Where the drop of the water surface is large (where the end of the segment falls into a low ditch, or just downstream of
the inflow where the flow has become shallow), this speed exceeds the speed allowed by the upstream energy head, and
energy is created.

**Energy head.** In a steady flow without losses the energy head $`E`$ is conserved (Bernoulli), and with losses it
decreases downstream. If the $`E`$ of a cell downstream of an inflow cell exceeds the $`E`$ of the inflow cell, the
computation is creating energy (the yardstick of items 2 and 3).

```math
E = z + h + \frac{V^2}{2g}
```

**Speed cap (2).** Right after the momentum update, the velocity of an inward edge is capped at the lossless Bernoulli
speed, and the discharge is reduced by the same ratio (a simplification of ENCflow; developer.md §68.40). The upstream side
is chosen by the sign of the velocity.

```math
\lvert u_e\rvert \le \sqrt{2g\,\max\left(E_{\mathrm{up}} - \eta_{\mathrm{dn}},\ 0\right)},
\qquad
E_{\mathrm{up}} = \eta_{\mathrm{up}} + \frac{V_{\mathrm{up}}^2}{2g}
```

**$`V_{\mathrm{up}}`$ of a steep inflow cell.** $`V_{\mathrm{up}}`$ is the speed of the upstream cell. However, for a
steep inflow cell, whose Manning normal depth for the supply discharge $`q`$ (the discharge of the inflow face per cell
width) is below the critical depth, that is, whose normal flow is supercritical, the larger of it and the supply velocity
$`q/h`$ is used. Whether a cell is steep is decided from the discharge, the bed and the roughness only, not from the state
of the flow (a simplification of ENCflow).

```math
h_n = \left(\frac{q\,n}{\sqrt{S}}\right)^{3/5} < h_c = \left(\frac{q^2}{g}\right)^{1/3}
\quad\Longrightarrow\quad
V_{\mathrm{up}} = \max\left(V,\ \frac{q}{h}\right)
```

In steep, $`q = 1`$ m²/s and $`S = 0.05`$ give $`h_n = 0.300`$ m $`< h_c = 0.467`$ m (normal flow 3.34 m/s, Froude
number 1.95); in the osc configurations, $`h_n > h_c`$ (mild) even for the concentrated inflow. The yardstick of
item 4 is this Manning normal depth $`h_n`$.

**Failures the four items catch.** When the same configurations are computed with other rules, each item catches
the following failure (as recorded in developer.md §68.40; rough values that include computations whose other advection
settings differ from the present defaults). With the default 0, items 2 and 3 fail.

| Item | Failure it catches | Rule that shows the failure, and value |
|---|---|---|
| 1 | A limit-cycle oscillation of a cross-channel mode coupled with the advection term of the inflow row | Advection term not set to 0 (every edge with advection): residual standard deviation 6.3 % for 5 columns, 15.5 % for 3 columns |
| 2 | Flow falling from the end of the segment into a low place creates energy | 0 (advection 0 on all): +1.218 m. Advection restored only on the leaving edges: +0.258 m |
| 3 | A shallow, fast supercritical jet forms just downstream of the inflow and sustains itself | 1 (no cap) and 0: +5.198 m in osc3 (depth 1.0–1.3 m, 13 m/s); jet3 exceeds Courant number 1 at 39 s and stops. Cap reference switched by the present Froude number of the inflow cell: +2.397 m in jet3 |
| 4 | A supercritical inflow is throttled by the cap and the inflow cells become deeper | Cap reference from the speed of the upstream cell only: depth of the inflow column 1.061 times the normal depth |

| Symbol | Meaning | Unit |
|---|---|---|
| $`u_e`$ | Velocity of an edge | m/s |
| $`\eta`$ | Water level $`z + h`$ ($`z + h + h_s`$ with debris flow) | m |
| $`z`$, $`h`$ | Bed elevation and depth | m |
| $`V`$ | Speed of a cell (output V) | m/s |
| $`E`$ | Energy head | m |
| $`E_{\mathrm{up}}`$, $`\eta_{\mathrm{dn}}`$ | Energy head of the upstream cell of the edge, and water level of the downstream cell | m |
| $`q`$ | Supply discharge of an inflow cell (per cell width) | m²/s |
| $`S`$ | Bed gradient from the inflow cell to its inner neighbour | — |
| $`n`$ | Manning roughness coefficient (0.03) | $`\mathrm{s\,m^{-1/3}}`$ |
| $`h_n`$, $`h_c`$ | Manning normal depth and critical depth | m |
| $`g`$ | Gravitational acceleration (the executable's default 9.8; the checks use the same value) | m/s² |
| Fr | Froude number $`V/\sqrt{g h}`$ | — |

## Pass criteria

`Check_inflowadv.py` checks the following four items. The $`V`$ in $`E = z + h + V^2/2g`$ is the output speed (V), and
$`g = 9.8`$ m/s² (the executable's default).

**1. No oscillation of the inflow row** (osc5, osc3). From the discharge $`Q_n`$ across row 30 (every minute), the residual
from the 11-minute moving average, $`r_n = Q_n - \frac{1}{11}\sum_{m=n-5}^{n+5} Q_m`$, is taken at the times from 60
minutes on where the moving-average window fits. $`\bar Q`$ is the mean discharge from 60 minutes on and
$`Q_{\mathrm{in}}`$ the inflow (700 and 420 m³/s). The last record must also reach 120 minutes.

```math
\frac{\sqrt{\overline{r^2}}}{\bar Q} < 0.002,
\qquad
\frac{\max\lvert r_n\rvert}{\bar Q} < 0.005,
\qquad
\left\lvert\frac{\bar Q}{Q_{\mathrm{in}}} - 1\right\rvert < 10^{-3}
```

**2. No energy created by the side spill** (side). At the last output (600 s), the energy head of the first cell of the
ditch, (1,9), must not exceed that of the cell in the middle of the inflow segment, (1,6), by more than 0.05 m. $`z`$ is
the initial output Z0000 (fixed bed).

```math
E_{1,9} - E_{1,6} \le 0.05\ \mathrm{m}
```

**3. No energy created just downstream of the inflow** (osc5, osc3, jet3). At the last output (120 minutes), take the
maximum energy head of the cells of row $`j`$, $`E^{\max}_j`$; the maximum over the inflow-side rows 2–10 must not exceed
the maximum of the inflow row (row 1) by more than 0.1 m. A run that stops midway leaves only the start output 0, so the
output at 120 minutes (number 1) must also exist.

```math
\max_{2 \le j \le 10} E^{\max}_j - E^{\max}_1 \le 0.1\ \mathrm{m}
```

**4. A supercritical segment inflow is not throttled** (steep). At the last output (600 s), all cells of the inflow-side
columns 1–10 must be supercritical ($`\mathrm{Fr} = V/\sqrt{g\max(h, 10^{-3})}`$), the mean depth $`\bar h_1`$ of the 8
rows of the inflow column (column 1) must be within ±4.5 % of the normal depth, and the mean depth $`\bar h_{\mathrm{d}}`$
of the downstream columns 31–50 within ±2 %. The output at 600 s (number 1) must also exist.

```math
\min_{1 \le i \le 10}\mathrm{Fr} > 1,
\qquad
\left\lvert\frac{\bar h_1}{h_n} - 1\right\rvert < 0.045,
\qquad
\left\lvert\frac{\bar h_{\mathrm{d}}}{h_n} - 1\right\rvert < 0.02
```

There is no comparison with a reference.

## Results

![Results: the quantities of items 1–4](figs/result.webp)

**Figure 2** (a) Difference between the discharge across row 30 and the inflow (osc5, osc3). The grey band is the
tolerance of the mean discharge, and the pale yellow the period that is checked. (b) Bed, water level and energy head of
column 1 at the last output of side. The circled cells are the two cells of item 2, and the dashed line is the limit.
(c) Difference between the maximum energy head of each row and that of the inflow row at the last output of the osc
configurations. The grey band is the tolerance of item 3. (d)(e) Depth (mean of the 8 rows) and Froude number (minimum
and maximum of the rows) at the last output of steep. The grey bands in (d) are the depth tolerances of item 4, and the
pale yellow in (e) marks columns 1–10, which must be supercritical.

| Item | Configuration | Value | Tolerance | Result |
|---|---|---|---|---|
| 1 | osc5 | residual standard deviation 0.000 %, maximum 0.000 %, mean discharge 700.0 m³/s (inflow 700) | 0.2 %, 0.5 %, ±0.1 % | pass |
| 1 | osc3 | residual standard deviation 0.004 %, maximum 0.008 %, mean discharge 420.0 m³/s (inflow 420) | 0.2 %, 0.5 %, ±0.1 % | pass |
| 2 | side | $`E_{1,9} - E_{1,6}`$ = 10.359 − 10.424 = −0.065 m (velocity of the first cell of the ditch 3.11 m/s) | 0.05 m | pass |
| 3 | osc5 | maximum of rows 2–10, 2.614 m − inflow row 2.582 m = +0.032 m (maximum velocity in rows 1–10, 4.77 m/s) | 0.1 m | pass |
| 3 | osc3 | 2.373 m − 3.542 m = −1.169 m (maximum velocity 5.96 m/s) | 0.1 m | pass |
| 3 | jet3 | 3.951 m − 5.876 m = −1.926 m (maximum velocity 7.70 m/s) | 0.1 m | pass |
| 4 | steep | minimum Froude number in columns 1–10, 1.568; mean depth of the inflow column 0.3077 m (1.0269 times the normal depth 0.2996 m); ratio of the mean depth of columns 31–50, 1.0016 | 1, ±4.5 %, ±2 % | pass |

- Item 1: the discharge across row 30 of osc5 stays at 700.0 m³/s to the printed digit (0.1 m³/s) from 60 minutes on.
  The fluctuation of osc3 is 0.004 % in residual standard deviation and 0.008 % at most, below 1/40 of the limits. In the
  first 11 minutes, while the flow develops from the initial state at rest, the discharge swings beyond the ±0.7 % axis
  (Figure 2(a); outside the checked period).
- Item 2: the first cell of the ditch, (1,9), is supercritical at 3.11 m/s and Froude number 1.64, but its energy head is
  0.065 m lower than that of the middle of the inflow segment; the flow falling from the end of the segment creates no
  energy. The depth of the ditch increases to 0.50–0.86 m in its 3 southernmost rows (in front of the free outflow on the
  south side; the item looks only at cells (1,6) and (1,9), not here).
- Item 3: the smallest margin is in osc5, where the velocity of the row after the inflow row rises to 4.77 m/s (maximum
  of the inflow row 4.66 m/s) and the energy head becomes 0.032 m higher than that of the inflow row (30 % of the
  tolerance). In osc3 and jet3 the velocity head of the inflow concentrated in the middle column is large at the inflow
  row (5.96 and 7.70 m/s), and the energy head drops by 1.2–1.9 m in the rows just downstream. The flow hardly spreads
  sideways within the inflow row (the lateral unit discharge of the cells on both sides of the inflow row is 0.08 m²/s in osc3
  and 0.33 m²/s in jet3); it spreads over the full width of the channel in the next row (4.34 and 7.05 m²/s), and loses
  velocity head where it spreads (in the same direction as the loss of a sudden expansion). That the flow does not spread
  within the inflow row comes from the combination of the advection rules `f_advection_donor = 4` and
  `f_advection_lateral = 2`; with either `f_advection_lateral = 1` or `f_advection_donor = 3` alone the flow spreads within
  the inflow row (2.04 and 1.81 m²/s in osc3), and the difference becomes −0.42 m and −0.55 m (−0.63 m and −0.90 m in jet3)
  (computations not in Run.sh; developer.md §114).
- Item 4: the inflow column is 2.7 % deeper than the normal depth (60 % of the 4.5 % tolerance), and from about x = 25 m
  downstream the depth is about 1.002 times the normal depth. The minimum Froude number in the 10 inflow-side columns,
  1.568, is in a cell of the inflow column, and the maximum over the rows rises to 2.77 in column 3 (acceleration just
  after the inflow; Figure 2(e)).

## Limitations

- The rule is a remedy for the inconsistency between the discharge of an inflow cell and the face flux of the control
  volume, not a fix that makes them consistent. The advection term of the inward edges is 0 also with 2, so the inflow
  spreads sideways without momentum at the first edges it meets inside the segment (the wet width of the upstream reach
  of examples/meander widens; developer.md §68.40).
- The cap of 2 acts almost always near the inlet (44–70 % of the evaluations of the inward edges are capped in the
  channel-only domain). With a uniform subcritical inflow the discharge can keep fluctuating slightly at the threshold of
  the cap (0.02 % in the test/fluxline configuration), and during a flood the water level of the inflow cells can rise and
  form a step to the neighbouring cell downstream (0.2–0.3 m in a trial that puts 200 m³/s into a channel 120 m wide
  with a bed slope of 1/3000, ponded by an estuary barrage). For these reasons the default stays 0
  ([advection schemes](../../../docs/en/users_guide/advection.md) §4.4).
- Inflow cells without supply discharge (cells closed by nodata or by a wall corner) are capped with the speed of the cell
  only, even when steep, so the area near a steep inlet can come out about 10 % deeper (developer.md §68.40).
- The default 0 keeps the tendency to create energy at the inlet (inflow faster than the uniform flow just after the
  inlet, a supercritical jet at a narrow inlet).
- The test covers straight segments on the outer edge of the domain, a fixed bed and water only. The cap on the debris
  flow water level $`z + h + h_s`$, and an inlet whose sides or downstream area are scoured by a mobile bed, are not
  covered.
- The items are thresholds on symptoms (fluctuation, increase of the energy head, depth); there is no analytic solution
  for the oscillation or the supercritical jet.
- The values just below the inflow of osc3 and jet3, where the inflow gathers in the single central column, are
  sensitive to rounding. With an `-Ofast` build (`OPT = fast` in `make.inc`), the energy-head difference of item 3
  is −1.188 m for osc3 (−1.169 m with the default build) and −1.959 m for jet3 (−1.926 m), and the maximum velocity of
  jet3 is 7.74 m/s (7.70 m/s). All items pass with both builds.

## How to run

```
make
./Run.sh            # serial (5 configurations; CPU about 30 s or less with 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2; the results go through the same checks)
python3 Fig.py      # draw Figures 1 and 2 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_inflowadv.py` decides pass or fail.

| File | Content |
|---|---|
| `make_init.py` | Writes the bed `z_<configuration>.txt` and initial depth `h_<configuration>.txt`. Shares the constants of dimensions and discharges with `Check_inflowadv.py` and `Fig.py` |
| `param_osc5.txt` and 4 others | Parameters of each configuration |
| `Check_inflowadv.py` | Items 1–4 |
| `Run.sh`, `Run_MPI.sh` | Input generation, the 5 runs and the checks |
| `Fig.py` | Figures 1 and 2 (the tolerances are read from the constants of `Check_inflowadv.py`) |
| `result_<configuration>/` | Results. The checks use H and V of the last output, and the discharge of the line in the osc configurations, `fluxes/flux0001.csv` |

## Related documents

- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — treatment of walls, dry cells and boundaries, and when to use `f_inflow_edge`
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) — segment inflow (`&list_bound_inflow`) and the closing of the inflow faces of the end cells
- developer.md §68.40 (this rule, its two revisions and the record of the comparison of rules), §69.9 (closing of the
  corner cells of a segment inflow) and §68.16 (energy-head cap of the edge depth towards dry cells; a cap based on the
  same idea), in Japanese
- [test/uniflow](../../uniflow/en/README.md) — uniform flow in a straight channel that starts from a segment inflow
- [test/fluxline](../../fluxline/en/README.md) — checks the discharge of a measuring line with a uniform flow from a segment inflow

## References

There is no comparison with an analytic solution and no equation copied from the literature. The speed cap is a
simplification of ENCflow based on the lossless Bernoulli equation (developer.md §68.40).
