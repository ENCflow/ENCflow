# test/repose — Angle-of-repose avalanching (f_repose)

> English mirror of test/repose/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A dry 45° sand pile (apex 3 m) is placed in a domain enclosed by walls, and only the angle-of-repose avalanching
`f_repose` is updated 600 times without water, to check that the slopes relax to the angle of repose of 30°. The shape
after the collapse is not compared with an analytic solution: the criteria are the conservation of sediment volume,
that the final slopes do not exceed tan30° and the steepest one reaches tan30° (no relaxing too far), that the apex
comes down (the avalanching acts), and the co-update of the soil thickness. The equations are in the
[sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3.

After 60 s (600 updates) the apex comes down from 3.00 m to 2.083 m, and the largest slope between neighbouring cells
stays within 1.7e-8 above tan30° (the criterion allows 1e-4). The apex of the continuous 30° cone with the same volume
is 2.080 m.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: domain, initial ground level near the apex, section through the apex and the avalanching rule](figs/setup.webp)

**Figure 1** Setup. (a) Domain. The sand pile sits in the middle of a closed domain 41 m square. (b) Initial ground
level of the 9 × 9 cells near the apex. It samples the height of a 45° cone at the cell centres: the apex cell is 3 m,
its east, west, north and south neighbours are 2 m, and its diagonal neighbours are 1.59 m. (c) West–east section
through the apex. The dotted line is the initial continuous cone (45°), and the dashed line is the 30° cone with the
same volume (see Theory).

| Item | Value |
|---|---|
| Domain, grid | 41 m × 41 m (41 × 41 cells, Δx = Δy = 1 m); walls on all four sides |
| Ground | a cone in the middle; the height at the cell centre is max(0, 3 − r) (r is the distance (m) from the centre of the domain; flank slope 1.0 = 45°, apex 3 m); `make_init.py` writes it to `zinit.txt` with 6 decimals |
| Water | none (initial depth 0, no rain, no inflow) |
| Avalanching | `f_repose = 1`, angle of repose φ_r = 30° (`repose_phi`), relaxation rate relax = 0.5 (`repose_relax`), cap on the change per edge and update `fluv_dzmax` = 0.05 m, porosity 0.4, soil thickness 10 m; no bed load |
| Time | dt = 0.1 s, 60 s; the ground is updated every step (`dt_geomorph = 0`), so 600 updates |
| Output | H, Z and Sd at 0 and 60 s into `result/`, and the final state into `save/state.dat` |

## Theory

**The avalanching rule.** For each edge $`k`$ of the 8 neighbours, where the height difference between the two cells
exceeds the limit $`\tan\phi_r\,d_k`$ set by the slope of the angle of repose by $`e_k`$, a height $`\delta_k`$ moves
from the higher side to the lower side in each update (developer.md §84.4).

```math
e_k = \max\!\left(\left|z_c - z_n\right| - \tan\phi_r\,d_k,\ 0\right),
\qquad
\delta_k = \frac{\mathrm{relax}}{16}\,e_k
```

$`d_k`$ is the distance between the cell centres: $`\Delta x`$ east–west and north–south, and $`\sqrt{2}\,\Delta x`$ on the
diagonals. The higher side goes down by $`\delta_k`$ and the lower side goes up by the same amount, so the height
difference of the edge shrinks by $`2\delta_k = \mathrm{relax}\cdot e_k/8`$ per update. Even when a cell moves through
its 8 edges at once, its total change is at most $`8\,\mathrm{relax}\,e_{\max}/16 = \mathrm{relax}\,e_{\max}/2`$, so with
relax ≤ 1 it never moves past the excess and does not overshoot (a conservative relaxation). The rule sweeps once per
update, so the avalanching spreads by one cell per update. It acts on wet and dry cells alike and works without bed
load. The change per edge and update is capped by `fluv_dzmax`, but the largest change in this setup is 0.019 m, at the
initial edge between the apex and its diagonal neighbour, so the cap never acts.

This form of relaxation is a simplification of ENCflow's own, and the speed of the avalanching (relax/16 of the excess
per update) is the speed of a numerical relaxation. The default angle of repose of 30° is the customary value shared
with `slide_phi` of slope failure (developer.md §84.4, §62).

**The cone with the same volume.** If the slopes relax to the angle of repose everywhere, the pile approaches the 30°
cone with the same volume. A continuous cone with flank angle $`\alpha`$ and apex $`H_0`$ has the volume
$`\pi H_0^3/(3\tan^2\alpha)`$, so the cone that keeps this volume with the flank angle $`\phi_r`$ has the apex below.

```math
H_1 = H_0\left(\frac{\tan\phi_r}{\tan\alpha}\right)^{2/3} = 3 \times 0.57735^{2/3} = 2.080\ \mathrm{m}
```

The pile on the grid is a staircase of the heights at the cell centres, so this value is a guide. The initial volume
on the cells is 28.141 m³, 0.5 % less than the 9π = 28.274 m³ of the continuous cone, and a 30° cone with this volume
sampled at the cell centres has its apex at 2.074 m. The rule only caps the slope of each edge, so the final shape is
not necessarily a cone.

**What is compared.** The criteria do not compare the shape; they check properties that must follow from the rule.
In the closed domain no sediment leaves, so the sum of the changes of the ground is 0. Once the avalanching stops, the
slope of every edge is at most the slope of the angle of repose. The soil thickness $`s_d`$ moves with the ground
(co-update), so $`s_d - s_{d0} = z - z_0`$ holds.

```math
\sum_{i,j}\left(z_{i,j} - z_{0,i,j}\right) = 0,
\qquad
\frac{\left|z_c - z_n\right|}{d_k} \le \tan\phi_r,
\qquad
s_d - s_{d0} = z - z_0
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`z`$, $`z_0`$, $`\Delta z`$ | ground level, initial ground level (`zinit.txt`), their difference | m |
| $`z_c`$, $`z_n`$ | ground levels of the two cells of an edge | m |
| $`d_k`$ | distance between the cell centres ($`\Delta x`$ or $`\sqrt{2}\,\Delta x`$) | m |
| $`\phi_r`$ | angle of repose (30°) | deg |
| $`e_k`$, $`e_{\max}`$ | height difference beyond the limit, and its maximum around a cell | m |
| $`\delta_k`$ | height moved through an edge in one update | m |
| $`\mathrm{relax}`$ | relaxation rate (0.5) | — |
| $`\alpha`$ | initial flank angle (45°) | deg |
| $`H_0`$, $`H_1`$ | initial apex (3 m), and the apex of the 30° cone with the same volume | m |
| $`s_d`$, $`s_{d0}`$ | soil thickness and its initial value (10) | m |

## Pass criteria

`Check_repose.py` reads the ground level $`z`$ and the soil thickness $`s_d`$ from `save/state.dat` and forms the
difference $`\Delta z`$ from `zinit.txt`. Each item is judged by the following inequality.

**1. Volume is conserved.** The sum is over all cells (each cell is 1 m², so the value equals the volume in m³).

```math
\left|\sum_{i,j}\Delta z_{i,j}\right| < 10^{-9}\ \mathrm{m}
```

**2. The final slopes do not exceed the angle of repose.** The maximum is over all pairs of neighbouring cells
(east–west, north–south and the two diagonals). The allowance of $`10^{-4}`$ covers the residual of the relaxation,
which converges geometrically.

```math
\max_{\text{all edges}}\frac{\left|z_c - z_n\right|}{d_k} \le \tan 30^\circ + 10^{-4}
```

**3. The avalanching acts.** The apex (the maximum ground level over all cells) comes down by more than 0.5 m.

```math
3 - \max_{i,j} z_{i,j} > 0.5\ \mathrm{m}
```

**4. The co-update holds.**

```math
\max_{i,j}\left|\left(s_{d,i,j} - 10\right) - \Delta z_{i,j}\right| < 10^{-10}\ \mathrm{m}
```

**5. The slopes relax to the angle of repose and stop there (not too far).** The same largest slope as in criterion 2
does not fall below tan30° by more than $`10^{-3}`$ (about 0.04° in angle). If the avalanching moved sediment until the
slopes were gentler than the angle of repose, this value would drop.

```math
\max_{\text{all edges}}\frac{\left|z_c - z_n\right|}{d_k} \ge \tan 30^\circ - 10^{-3}
```

There is no comparison with a reference.

## Results

![Results: west–east and diagonal sections through the apex, ground level after 60 s](figs/result.webp)

**Figure 2** After 60 s (600 updates). (a) West–east section through the apex, (b) diagonal section. The dotted line is
the initial state, the dashed line is the continuous 30° cone with the same volume (apex 2.080 m), and the fill is the
computation. The horizontal dotted line is the bound of criterion 3 (apex 2.5 m). (c) Ground level of the 9 × 9 cells
near the apex, with the values of criteria 1 and 2 (the largest slopes of the axis and diagonal edges, and the sum of
the changes of the ground).

| Criterion | Quantity | Value | Bound | Result |
|---|---|---|---|---|
| 1 | sum of the changes of the ground Σ(z − z₀) | 2.6e-14 m | absolute value below 1e-9 | pass |
| 2 | largest slope | 0.57735029 (tan30° = 0.57735027) | at most tan30° + 1e-4 | pass |
| 3 | apex | 3.00 → 2.083 m (down by 0.917 m) | down by more than 0.5 m | pass |
| 4 | co-update difference | 2.1e-14 m | below 1e-10 | pass |
| 5 | largest slope | 0.57735029 | at least tan30° − 1e-3 = 0.57635027 | pass |

| Quantity | Value |
|---|---|
| apex height | computed 2.083 m; continuous 30° cone with the same volume 2.080 m; the cone sampled at the cell centres 2.074 m |
| west–east section (eastward from the apex) | 2.083, 1.505, 0.928, 0.351, 0 m (edge slopes 0.577, 0.577, 0.577, 0.351) |
| diagonal section (south-eastward from the apex) | 2.083, 1.312, 0.496, 0 m (edge slopes 0.545, 0.577, 0.350) |
| edges within 1e-3 of tan30° | 20 east–west and north–south, 4 diagonal |
| cells with ground | initially 25 cells (up to 2 cells east, west, north and south of the apex) → finally 45 cells (up to 3 cells) |
| avalanching ledger (`Screen.log`) | 7.86721 m³ (bulk volume), 15,308 edge-updates |
| net volume moved | 4.278 m³ (the sum of the lowering of the cells that end up below their initial level) |

- The sum of the changes of the ground (2.6e-14 m; 2.6e-14 m³ as a volume) and the co-update difference (2.1e-14 m)
  are of the size of rounding errors.
- The largest slope is 0.57735029, on an east–west or north–south edge; it exceeds tan30° by only 1.7e-8 (about
  1/6000 of the allowance of 1e-4). The largest slope of the diagonal edges equals tan30° within rounding. The dzmax
  cap never acts (`Screen.log` has no warning about it).
- In the west–east section, the three edges from the apex are exactly at 30°, and only the edge from the 0.351 m cell
  at the foot to the 0 m cell outside it is gentler than 30° (Figure 2 (a)). A foot finer than one cell cannot be
  represented.
- The final shape is not a cone. In the diagonal section the edge between the apex and its neighbour is 0.545 (28.6°),
  gentler than 30°, and the second edge is at 30° (Figure 2 (b)). The rule only caps the slope of each edge, so slopes
  gentler than the limit remain.
- The apex of 2.083 m differs by 3 mm from the 2.080 m of the continuous cone with the same volume, and by 9 mm from
  the 2.074 m of the cone sampled at the cell centres.
- The avalanching ledger is 7.867 m³, 1.8 times the net volume moved, 4.278 m³. The ledger adds up every volume that
  passes an edge in every update, so sediment handed down several steps from the apex to the foot is counted at each
  step.

## Limitations

- Criterion 5 on relaxing too far only checks that the steepest edge reaches the angle of repose. Other slopes that
  remain gentler than 30° (such as the diagonal section) are not judged (in this computation 24 edges reach within 1e-3
  of tan30°, as in the table above).
- The speed of the avalanching is set by the number of updates and has no physical meaning in time (a numerical
  relaxation that moves relax/16 of the excess per update). Changing dt or `dt_geomorph` changes the shape at a given
  time. The time course of a collapse is not represented.
- The final shape is set by the cap on the slope of each edge and differs from a continuous cone (slopes gentler than
  30° remain in the diagonal directions).
- The pile is dry and there is only one angle of repose; separate angles under water and on land are not possible.
  For the combination with flowing water (collapse of banks, flanks of bars), the examples
  [examples/meander](../../../examples/meander/en/README.md) and [examples/delta](../../../examples/delta/en/README.md)
  use `f_repose`.
- Non-erodible ground (soil thickness 0) does not collapse, and an edge whose supplying side is non-erodible is not
  counted in the ledger either (developer.md §84.14). The soil thickness in this test is 10 m, and no non-erodible
  walls are included.
- Bank erosion is checked by [test/berode](../../berode/en/README.md), and the direction correction of bed load in a
  bend by [test/bendsed](../../bendsed/en/README.md).

## How to run

```
make
./Run.sh            # serial (1 run; at most about 1 minute on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Check_repose.py` judges pass or fail. `Run.sh` copies the final state to
`save_serial/`, and `Run_MPI.sh` also checks that the MPI `state.dat` is byte-identical to it.

| File | Contents |
|---|---|
| `make_init.py` | generates the ground (`zinit.txt`); shares the grid and the dimensions of the cone with `Check_repose.py` and `Fig.py` |
| `param.txt` | parameters |
| `Run.sh`, `Run_MPI.sh` | generate the input, run, judge |
| `Check_repose.py` | the pass criteria (items 1–5) |
| `Fig.py` | Figures 1 and 2 |
| `Screen.log` | screen output; contains the ledger line of the avalanching (`angle-of-repose avalanching moved`) |
| `result/` | output of H, Z and Sd (0 and 60 s) |
| `save/state.dat` | final state; used by the criteria and Figure 2 |

## Related documents

- [Sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3 — bank retreat and collapse (equations of
  bank erosion and angle-of-repose avalanching)
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — the parameters `f_repose`, `repose_phi`,
  `repose_relax`
- developer.md §84.4 (bank erosion and angle-of-repose avalanching), §84.14 (non-erodible supplying sides are not
  counted in the ledgers), §62 (basis of the default values)
- docs/meander_plan.md §3.3 (study of the formulation of the avalanching)
- [test/berode](../../berode/en/README.md), [test/bendsed](../../bendsed/en/README.md),
  [test/bankface](../../bankface/en/README.md)
