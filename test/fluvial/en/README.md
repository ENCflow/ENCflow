# test/fluvial — bed load and the Exner equation (f_fluvial): conservation of sediment volume

> English mirror of test/fluvial/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks that the bed moves under bed load in the landform-change module (`f_fluvial = 1` in `&list_geomorph`; transport
formula of Ashida and Michiue) and that the sediment volume is conserved to rounding in a closed domain. Under the ring wave
spreading from a collapsing water mound placed on still water, the bed moves by up to 1.9 mm, the volume sum $`\sum(z - z_0)`$ is
5.5e-18 m·cell (tolerance 1e-9) and the difference in the co-moving update of bed and soil is 1.1e-14 m (tolerance 1e-10). The
same conservation is checked with hillslope creep and depth-dependent creep added. The model is described in the chapter
[Sediment and landform change](../../../docs/en/users_guide/geomorph.md#bedload-f_fluvial) and in §1 and §3 of the
[notes on sediment transport](../../../docs/en/users_guide/sediment.md).

The amount of bed change is not compared with an analytical solution. Nor is there a reference; the checks are the conservation
law, the co-update identity and the fact that the bed moved.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: water mound in a closed box, section along the central row, list of configurations](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The colour is the initial water level; the dashed circle is the water mound (radius 15 m) and the dashed
horizontal line the central row of (b). (b) Section along the central row. A cosine-shaped water mound 1 m high is placed in the
middle of still water 0.5 m deep. The bed is flat, with a soil layer 10 m thick below it. (c) List of configurations and common
parameters.

| Item | Value |
|---|---|
| Domain, grid | 101 × 101 cells (Δx = 1 m, 101 m square). Walls on all four sides |
| Terrain | Flat bed $`z_0`$ = 0 m, soil depth $`s_{d0}`$ = 10 m (thick enough that the supply limiter and the floor cut never act) |
| Initial water | Still water $`h_0`$ = 0.5 m with a water mound centred at (50.5 m, 50.5 m), $`\eta = h_0 + 0.5\,(1 + \cos 2\pi r/30)`$ (r < 15 m; `f_user_routine = "wave_hump"`). Velocity 0 |
| Flow | Manning n = 0.03 |
| Bed load | Ashida–Michiue formula (`f_qbform = 1`), $`d_{50}`$ = 1 mm, $`\tau_{*c}`$ = 0.05, submerged specific gravity s = 1.65, porosity λ = 0.4, cap on the change per edge and update `fluv_dzmax` = 0.05 m |
| Time | Δt = 0.1 s for 8 s (80 steps). Landform update every step, morfac 1 |
| Output | Final `save*/state.dat` (double precision; read by the checks and the figures), text output at t = 0 and 8 s |

| Configuration | Contents | Criteria |
|---|---|---|
| `param.txt` | Bed load only (saved in `save/`) | 1, 2, 3 |
| `param_creep.txt` | Bed load + hillslope creep (`f_creep = 1`, D = 0.01 m²/s; moves z only; saved in `save_creep/`) | 1, 3 |
| `param_creep_hs.txt` | Bed load + depth-dependent creep (`creep_hstar` = 20 m; moves z and the soil together; saved in `save_creep_hs/`) | 1, 2, 3 |

$`z_0`$ = 0 and $`s_{d0}`$ = 10 m are written both in `param*.txt` and in `Check_fluvial.py` (`Z0`, `SD0`). Change them together.
$`H_c`$ = 20 m of the depth-dependent creep is a test value chosen so that the availability $`1 - e^{-s_d/H_c}`$ = 0.39 at a soil
depth of 10 m is sensitive to changes of the soil depth.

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

It is 0 for $`\tau_* \le \tau_{*c}`$. The transport through edge k is distributed along the water discharge of the edge
$`Q_{w,k}`$ of the shallow-water solver, $`Q_k = (q_b/q_{w,e})\,Q_{w,k}`$ ($`q_{w,e}`$ is the mean of the sizes of the discharge per
unit width of the cells on the two sides; the default of `fluv_route`).

**Exner equation and volume conservation.** The bed moves with the sediment budget[^exner25].

```math
(1 - \lambda)\frac{\partial z}{\partial t} = -\nabla\cdot\mathbf{q}_b
\quad\Longrightarrow\quad
\Delta z_{i,j} = -\frac{\Delta t_s}{(1-\lambda)\,\Delta x\,\Delta y}\sum_{k=1}^{8} Q_k
```

The transport of an edge is computed once per edge, subtracted from the cell on one side and added to the other (antisymmetric),
so interior edges cancel in the sum, and wall edges carry no transport. In a closed box the sum of the changes over all cells is
0 at every step.

```math
\sum_{i,j} \Delta z_{i,j} = -\frac{\Delta t_s}{(1-\lambda)\,\Delta x\,\Delta y}\sum_{i,j}\sum_{k=1}^{8} Q_k = 0
```

The computation forms this sum in floating point, so only rounding errors remain.

**Co-moving update.** When the bed moves by Δz, the soil depth $`s_d`$ moves by the same Δz. The bedrock surface $`z - s_d`$ does
not move with erosion and deposition, so $`(s_d - s_{d0}) - (z - z_0)`$ is 0 apart from rounding. Depth-dependent creep moves the
soil together as well, so the same identity holds, and its flux is the linear creep flux times $`1 - e^{-s_d/H_c}`$.

```math
\mathbf{q}_c = -D\left(1 - e^{-s_d/H_c}\right)\nabla z
```

Linear creep (without `creep_hstar`) moves z only and leaves $`s_d`$ untouched, so the identity does not apply to it. The soil
depth is close to 10 m everywhere (the changes are of millimetres), so the change that depth-dependent creep adds to the bed is
about 0.39 times that of linear creep (Figure 2 (e); not judged).

| Symbol | Meaning | Unit |
|---|---|---|
| z, $`z_0`$ | Bed elevation and its initial value | m |
| $`s_d`$, $`s_{d0}`$ | Soil depth and its initial value | m |
| $`\tau_*`$, $`\tau_{*c}`$ | Dimensionless shear stress and its critical value (`fluv_tausc`) | − |
| n | Manning roughness coefficient | m^(−1/3) s |
| $`\mathbf{V}`$, h | Velocity and depth (averaged over the two sides of the edge) | m/s, m |
| s | Submerged specific gravity of the sediment (`fluv_sgrav`) | − |
| $`d_{50}`$ | Representative grain size (`fluv_d50`) | m |
| $`q_{b*}`$, $`q_b`$ | Dimensionless transport rate and transport per unit width (solid volume) | −, m²/s |
| $`Q_k`$, $`Q_{w,k}`$, $`q_{w,e}`$ | Transport and water discharge through edge k, mean of the sizes of the discharge per unit width of the cells on the two sides | m³/s, m³/s, m²/s |
| λ | Porosity of the bed (`fluv_porosity`) | − |
| $`\Delta t_s`$ | Landform time step (here Δt × morfac = 0.1 s) | s |
| D, $`H_c`$ | Creep diffusivity (`creep_d`) and decay depth of depth-dependent creep (`creep_hstar`) | m²/s, m |

## Pass criteria

`Run.sh` runs the 3 configurations, judges the final `save*/state.dat` (double precision) of each with `Check_fluvial.py`, and
prints `=== fluvial verification PASS ===` when all pass. $`z_0`$ = 0 and $`s_{d0}`$ = 10 m.

**1. The sediment volume is conserved** (3 configurations). Sum over all cells (unit m·cell).

```math
\left|\sum_{i,j} (z - z_0)\right| < 10^{-9}
```

**2. Bed and soil move together** (bed load only, depth-dependent creep). The linear-creep configuration skips this with `nosd`.

```math
\max_{i,j}\left|(s_d - s_{d0}) - (z - z_0)\right| < 10^{-10}\ \mathrm{m}
```

**3. The bed moved** (3 configurations). A check that the computation is not idling.

```math
\max_{i,j}\left|z - z_0\right| > 10^{-4}\ \mathrm{m}
```

## Results

![Results: map of bed change, bed, soil and water level along the central row, judged values, effect of creep](figs/fluvial.webp)

**Figure 2** Results (t = 8 s). (a) Map of the bed change $`z - z_0`$. The dashed circle is the extent of the initial water mound.
(b) Bed and soil change along the central row. The two lines coincide, which is the co-moving update. (c) Water level along the
central row (t = 0 and 8 s). (d) Judged values. Grey is the pass range and the dashed line the threshold; (3) is a lower bound.
(e) Difference between the bed of the configurations with creep and the bed with bed load only (central row; not judged). The
dashed line is 0.39 times the difference with linear creep.

| Configuration | (1) volume sum (m·cell) | (2) co-update difference (m) | (3) largest change (m) |
|---|---|---|---|
| Bed load only | 5.525e-18 | 1.063e-14 | 1.881e-3 |
| + creep | 4.175e-17 | n/a | 1.862e-3 |
| + depth-dependent creep | −1.208e-17 | 1.675e-14 | 1.874e-3 |
| Threshold | < 1e-9 | < 1e-10 | > 1e-4 |

- The volume sum is at the level of 1e-17 of the moved volume (0.412 m³ each of scour and deposition); only rounding remains.
- The centre cell and its 4 axial neighbours do not move. Cells at r = 1.4 to 10.8 m are scoured; the deepest is 1.881 mm in the
  diagonal cell at r = 7.07 m (the value of criterion 3), and 1.825 mm in the cell at r = 7 m on the central row (Figure 2 (b)).
  Outside, at r = 11 to 33 m, sediment is deposited, at most 0.40 mm at r = 12.7 m. There is also a small deposition hump of
  0.2 mm under the wave front at t = 8 s (r ≈ 31 m, water level 0.73 m), and the bed beyond r > 33 m has not moved.
- The pattern has fourfold symmetry; it differs from its 90° rotation and transpose by at most 5e-18 m. It deviates slightly from
  circular symmetry: the bottom of the trough is 3 % deeper in the diagonal direction than along the axes (1.881 mm and
  1.825 mm; a grid-orientation difference, not isolated between the discretization of the flow and that of the transport).
- The bed change is below 1 % of the water depth (0.27 to 0.73 m), and the water volume (S in `result/Log.txt`) stays at
  0.5206 m to the 4 printed digits.
- The `fluv_dzmax` cap, the supply limiter and the floor cut do not act (no warnings at the end).
- Linear creep changes the bed by up to 2.1e-5 m (1.1 % of the largest change), depth-dependent creep by 8.5e-6 m. The ratio
  0.396 is close to the availability $`1 - e^{-10/20}`$ = 0.393 (Figure 2 (e); not judged).
- Computation not in Run.sh (record in developer.md §19.2): a restart round trip (save → restore → save) from a state with a
  changed soil depth gives a byte-identical state.dat.

## Limitations

- The amount of bed change is not compared with an analytical solution; only the conservation law and the identity are checked.
  A comparison with the analytical solution of uniform flow in equilibrium with the sediment feed is still open
  (developer.md §19.2, [docs/handoff/roadmap.md](../../../docs/handoff/roadmap.md), in Japanese). A comparison of the transport
  formula with the bed-load ledger of a uniform-flow channel is in [test/taupart](../../taupart/en/README.md).
- The transient is short (8 s) and the bed change small, so the coupling in which the bed changes the flow and the acceleration
  with morfac (morfac 1) are not exercised.
- The soil is thick, so `fluv_dzmax`, the supply limiter and the floor cut never act. The supply limiter on thin soil is checked in
  [test/bankface](../../bankface/en/README.md).
- The box is closed, so outflow through open boundaries and sediment feed are not exercised
  ([test/sedfeed](../../sedfeed/en/README.md), [test/sedinflow](../../sedinflow/en/README.md)).
- The bed change keeps a grid-orientation difference (3 % at the bottom of the trough). The accuracy of creep
  itself is checked in [test/creep](../../creep/en/README.md) and [test/stencil9](../../stencil9/en/README.md).

## How to run

```
make
./Run.sh            # serial (3 configurations, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks; default 2; after Run.sh)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English: python3 Fig.py en, in en/figs/)
```

There is no comparison with a reference; `Check_fluvial.py` decides pass or fail. `Run.sh` copies `save*/` to `save*_serial/`, and
`Run_MPI.sh` runs the same 3 configurations on N ranks with the same checks and compares `state.dat` byte by byte with the serial
run (on 2 ranks the band interface passes through row j = 51 at the centre of the water mound).

| File | Contents |
|---|---|
| `param.txt`, `param_creep.txt`, `param_creep_hs.txt` | The 3 configurations |
| `Check_fluvial.py` | Criteria 1 to 3 (`Check_fluvial.py <save directory> [nosd]`; `nosd` skips 2) |
| `Run.sh`, `Run_MPI.sh` | Runs and checks |
| `Fig.py` | Figures 1 and 2 |
| `save*/state.dat` | Final state (double precision; read by the checks and the figures) |
| `save*_serial/` | Serial saves copied by `Run.sh` (for the byte comparison of `Run_MPI.sh`) |
| `result*/` | Text output at t = 0 and 8 s and `Log.txt` (Figure 1 reads the initial depth from `result/H0000.txt`) |
| `Screen*.log` | Screen output |

## Related documents

- "Bedload (f_fluvial)" in [Sediment and landform change](../../../docs/en/users_guide/geomorph.md#bedload-f_fluvial) — `f_fluvial`,
  transport formulas, grain size and porosity, cap on the change
- [Notes on sediment transport](../../../docs/en/users_guide/sediment.md) §1 (co-moving update, dimensionless shear stress), §2
  (hillslope creep), §3 (transport formulas and the Exner equation)
- developer.md §19.2 (implementation of bed-load Exner), §19.9 (halo exchange of z before creep), §89.8 (depth-dependent creep)
- [test/bankface](../../bankface/en/README.md) (bank-face blocking and supply limiter), [test/suspend](../../suspend/en/README.md)
  (suspended sediment), [test/wash](../../wash/en/README.md) (hillslope erosion),
  [tutorials/chichibu](../../../tutorials/chichibu/en/README.md) (flow section of the subgrid channel)

## References

[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^exner25]: Exner, F. M. (1925): Über die Wechselwirkung zwischen Wasser und Geschiebe in Flüssen. *Sitzungsber. Akad. Wiss. Wien, Math.-Naturwiss. Kl.*, 134, 165–204.
