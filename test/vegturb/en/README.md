# test/vegturb — Shear added to the sand by the turbulence in the wakes of stems (fn_vegturb)

> English mirror of test/vegturb/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks the setting that lets the turbulence in the wakes of the stems of a forest make the sand of the bed move more
easily (`fn_vegturb` of `&list_geomorph`). It examines whether the equilibrium concentration of suspended sediment and the bed
load take the values of their formulas when $`c_t U^2`$ is added to the square of the shear velocity that acts on the sand. The
configurations cover channels in which only the shear on the sand changes while the flow stays the same, channels in which the
drag of the trees slows the flow as well, mixed grain sizes, a flow that climbs a step, and the conservation of sand in a pool
with walls on all sides. The formula and the way to prepare the input are in the
[sediment-transport explanation](../../../docs/en/users_guide/sediment.md) and in the chapter on
[vegetation drag](../../../docs/en/users_guide/vegetation.md).

The equilibrium concentration agrees with the formula within a relative 2.4e-7 at all 12 points (4 sections × 3 channels), and
the bed change by bed load agrees within 5.4e-7 of the largest change in all three configurations. The residual of the total
sand in the pool is 1.1e-14 m·cell. This verifies that the formula is built into the model correctly; it does not compare the
formula of the coefficient $`c_t`$ itself with experiments (see Limitations).

**Contents**

- [Set-up](#set-up)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limitations](#limitations)
- [Running](#running)
- [Related documents](#related-documents)

## Set-up

![Layout: plan of the three channels and of the trees, plan of the pool](figs/setup.svg)

**Figure 1** Layout. (a) Plan of the one-cell-wide channels A, B and C; the dry ground between them only separates the flows.
The tree symbols show only which channel has more trees. (b) Plan of the pool. The mound of water in the west collapses and
climbs the step in the east.

| Item | Channels (ik, vr, mx, bl, mb) | Pool (box, cons) |
|---|---|---|
| Domain, grid | 350 m × 5000 m (7 × 100 cells, 50 m) | 41 m × 41 m (41 × 41 cells, 1 m) |
| Terrain | three channels with a slope of 0.002 and dry ground between them (+5 m) | gentle undulation (±2 cm) and a step 0.45 m high in the east |
| Flow | uniform flow 1 m deep; roughness 0.03 | water level 0.8 m and a mound of water 0.6 m high; roughness 0.025 |
| Boundaries | uniform-flow discharge from the north; at the southern end the uniform-flow level (ik, vr, mx) or free outflow (bl, mb) | walls on all sides |
| Trees | A none; B 0.1 stems/m² with a diameter of 0.2 m ($`c_t`$ = 0.0042); C 0.3 stems/m² with a diameter of 0.3 m ($`c_t`$ = 0.0152) | $`c_t`$ = 0–0.04 (different in each cell) |
| Time | dt = 5 s; ik and mx 4 hours, vr 16 hours, bl and mb 2 hours | dt = 0.05 s; box 4 s, cons 10 s |

| Configuration | Drag on the flow | Extent of the trees | Sediment | Items judged |
|---|---|---|---|---|
| ik | none (velocity 1.49 m/s) | south of row 31 | suspended, 0.2 mm, Itakura–Kishi (`f_esform = 2`) | 0, 1 |
| vr | yes (1.49, 0.96, 0.55 m/s) | everywhere | suspended, 0.3 mm, van Rijn pickup function (`f_esform = 3`) and `f_suspbeta = 1` | 0, 1 |
| mx | none | everywhere | mixed sizes 0.2 and 2 mm (fractions 0.4 and 0.6); size class 1 is suspended | 0, 1 |
| bl | none | south of row 31 | bed load, 0.5 mm, Ashida–Michiue | 2 |
| mb | none | south of row 31 | bed load of mixed sizes 0.5 and 5 mm (fractions 0.4 and 0.6, hiding by the modified Egiazaroff formula) | 2 |
| box | none | inside a circle | bed load, 1 mm, Meyer-Peter and Müller, cap at upward steps (`fluv_stepcap = 1`), distribution on the geometric pass widths (`fluv_route = 0`) | 3 |
| cons | none | inside a circle | both bed load, 0.5 mm, and suspended sediment, 0.2 mm | 4 |

The configurations without the drag on the flow (`fn_vegdrag1`) serve to change only the shear on the sand while the flow stays
uniform; a real computation takes both. With `fn_vegturb` and no drag, a warning appears at the start. The grain roughness is
`sed_rn` = 0.012 in all configurations.

## Theory

The square of the shear velocity that acts on the sand is the sum of the part of the bed friction and the part of the
turbulence in the wakes of the stems.

```math
u_{*s}^2 = \frac{g\,n_s^2\,U^2}{h^{1/3}} + c_t\,U^2,
\qquad
\tau_{*} = \left[\frac{n_s^2\,U^2}{s\,d\,h^{1/3}} + \frac{c_t\,U^2}{s\,g\,d}\right](1 + S^2)^{7/6}
```

$`c_t`$ follows from the formula for the energy of the wake turbulence (Tanino and Nepf[^tanino08jfm], as given in Eq. (25) of
Tseng and Tinoco[^tseng21]) and the coefficient 0.19 that converts turbulent energy into shear.

```math
c_t = 0.19\,\frac{k_t}{U^2} = 0.19 \times 1.2\left[\frac{C_D\,\phi}{(1 - \phi)\,\pi/2}\right]^{2/3},
\qquad
\phi = \frac{\pi}{4} N d_t^2
```

`Check_vegturb.py` inserts this into the following formulas for the comparison.

- **Equilibrium of suspended sediment**: in a uniform steady flow the concentration $`C = h_s/h`$ is
  $`C_{eq}(\tau_*)\,F/\beta`$. $`C_{eq}`$ is the Itakura–Kishi formula or the van Rijn pickup function, $`F`$ is the fraction of
  size class 1 for mixed sizes (0.4 in mx), and $`\beta`$ is the settling coefficient (different from 1 only in vr). The shear
  velocity in $`\beta`$ uses the flow roughness alone; the vertical mixing by the stem turbulence is not counted.
- **Budget of bed load**: bl, mb and box update the bed only once, at the end. From the depth and the velocity at that time the
  bed load $`q_b(\tau_*)`$ of each edge is built with the formula, and the difference between what enters and leaves each cell is
  compared with the bed change. The depth, velocity and $`c_t`$ of an edge are the means of the cells on its two sides. The
  edge transport of box is built with the projection of the velocity and the geometric pass width, so only box is computed with
  `fluv_route = 0`. bl and mb, channels with flow in one direction, keep the default (1), which follows the water discharge.
- **Climbing a step** (`fluv_stepcap = 1`): at an edge that climbs a step higher than half the depth of the supplying cell, the
  part of the friction and the part of the turbulence are each capped by the value of the supplying cell itself.

| Symbol | Meaning | Unit |
|---|---|---|
| $`U`$, $`h`$, $`S`$ | velocity, depth, bed slope | m/s, m, — |
| $`n_s`$ | grain roughness (`sed_rn`; the flow roughness where it is smaller) | s/m^(1/3) |
| $`c_t`$ | coefficient of the turbulence in the wakes of the stems (`fn_vegturb`) | — |
| $`u_{*s}`$, $`\tau_*`$ | shear velocity that acts on the sand, dimensionless shear stress | m/s, — |
| $`N`$, $`d_t`$, $`\phi`$, $`C_D`$ | number of trees per unit area, stem diameter, volume fraction of the stems, drag coefficient of the stems (1.25) | stems/m², m, —, — |
| $`k_t`$ | energy of the wake turbulence per unit mass | m²/s² |
| $`s`$, $`d`$, $`g`$ | submerged specific gravity of the sand (1.65), grain size, gravitational acceleration (9.8) | —, m, m/s² |
| $`h_s`$, $`C`$, $`C_{eq}`$, $`\beta`$, $`F`$ | suspended sediment per unit area, depth-mean concentration, value of the equilibrium formula, settling coefficient, fraction of size class 1 | m, —, —, —, — |
| $`q_b`$, $`\lambda`$ | bed load per unit width, porosity (0.4) | m²/s, — |

## Criteria

`Check_vegturb.py` examines the following from `save_<configuration>/state.dat` (depth, suspended sediment and bed in double
precision) and the velocity in `result_<configuration>/` (single precision). The formulas are evaluated with the computed depth
and velocity.

**0. Uniform and steady** (ik, vr and mx; rows 18–28 and 55–65). $`h_n`$ and $`U_n`$ are the depth and velocity of the uniform
flow; $`t_1`$ and $`t_2`$ are half the computed time and its end.

```math
\max\left(\left|\frac{h}{h_n} - 1\right|,\ \left|\frac{U}{U_n} - 1\right|\right) \le 10^{-5},
\qquad
\max\left|\frac{h_s(t_1)}{h_s(t_2)} - 1\right| \le 10^{-5}
```

**1. Equilibrium concentration** (ik upstream of and among the trees, vr and mx among the trees; 3 channels).

```math
\max\left|\frac{h_s}{h}\,\frac{\beta}{C_{eq}\,F} - 1\right| \le 2 \times 10^{-5}
```

**2. Budget of bed load** (all 100 rows of bl and mb, including the open face at the southern end) and **3. edges in all
directions** (box, without the two columns next to the walls). $`\Delta z_q`$ is the bed change that follows from the budget of
the bed load of the edges built with the formula. In box the test also confirms that there are edges at which the cap at the step
acted on the part of the friction and on the part of the turbulence.

```math
\frac{\max|\Delta z - \Delta z_q|}{\max|\Delta z|} \le 10^{-5}
```

**4. Conservation** (cons). The test also confirms that sediment was entrained ($`\max h_s > 10^{-6}`$ m) and that the bed
changed ($`> 10^{-4}`$ m).

```math
\left|\sum h_s + (1-\lambda)\sum \Delta z\right| < 10^{-10}\ \mathrm{m \cdot cell},
\qquad
\max\left|\Delta s_d - \Delta z\right| < 10^{-12}\ \mathrm{m}
```

`Run.sh` also confirms that settings that cannot be used stop at the start with a message that gives the reason (a run with
neither bed load nor suspended sediment, combinations with `f_taupart = 2` and with `f_wfsed = 1`, negative values). There is no
comparison with a reference.

## Results

![Results: suspended concentration along the channels, the two parts of the shear, bed load, and the judged values with their limits](figs/result.svg)

**Figure 2** (a) Suspended concentration in ik. The flow is the same in the 3 channels. (b) The two parts of the dimensionless
shear stress in the judged sections. (c) Bed load in bl. The circles are the bed change summed from the north, the lines the
value of the formula with the depth and velocity. (d) Judged values and their limits.

| Item | Result (A, B, C) | Judgement |
|---|---|---|
| 0. deviation from uniform flow, change of the concentration in time (largest of the 3 configurations) | 7.1e-6, 0 | pass |
| 1. equilibrium concentration, ik (upstream of the trees) | 6.4e-9, 6.2e-9, 2.4e-8 | pass |
| 1. equilibrium concentration, ik (among the trees) | 6.3e-9, 7.8e-9, 8.2e-9 | pass |
| 1. equilibrium concentration, vr | 1.1e-8, 6.3e-8, 2.4e-7 | pass |
| 1. equilibrium concentration, mx | 3.3e-8, 9.4e-8, 1.8e-7 | pass |
| 2. budget of bed load, bl | 1.3e-7, 2.0e-7, 1.7e-7 | pass |
| 2. budget of bed load, mb | 5.4e-7, 2.2e-7, 1.7e-7 | pass |
| 3. edges in all directions, box (2027 edges with bed load; the cap acts on 43 for the friction and on 38 for the turbulence) | 1.0e-7 | pass |
| 4. residual of the total sand, difference of the simultaneous update (cons) | −1.1e-14 m·cell, 6.7e-15 m | pass |

- In ik, where the flow is the same, the stem turbulence raises the dimensionless shear stress from 0.97 to 3.86 (B) and 11.4
  (C) and the concentration from 0.74 % to 2.5 % and 4.9 %. The bed load (bl) becomes 11 and 64 times as large.
- In vr, which has the drag as well, the velocity drops to 0.64 and 0.37 times and the part of the friction from 0.65 to 0.27 and
  0.09, but the part of the turbulence adds 0.80 and 0.94, and the shear on the sand is 1.6 times that of the channel without
  trees. A computation without the part of the turbulence gives 0.4 and 0.14 times instead. Whether a forest protects the sand or
  lets it be scoured is reversed by this term.

## Limitations

- The test verifies that the formula is built into the model correctly. Whether the formula of the coefficient $`c_t`$ fits real
  forests is not examined here. The original formula was made from flume experiments with arrays of upright cylinders that emerge
  from the water; its range is a stem Re > 120 and a ratio of diameter to spacing < 0.56.
- The stem turbulence is added only to the shear that acts on the sand. The effect of stronger vertical mixing that slows the
  settling of the sand ($`\beta`$ in vr), the local scour around single stems, and the protection of the sand by roots and
  undergrowth are not included.
- The part of the turbulence does not enter the toe of eroding banks, the capacity of bedrock abrasion, the feed at equilibrium
  concentration (`inflow_cs_eq`), or the test of which size classes can move in a debris flow. In vr, where the trees stand near
  the inlet, the inflow enters at the equilibrium value without the part of the turbulence and approaches the new equilibrium
  farther downstream.
- The channel configurations have flow in one direction. Directions and steps are examined by the single update of box.

## Running

```
make
./Run.sh            # serial (7 runs; about 20 s on 4 cores)
./Run_MPI.sh 2      # MPI (N ranks, default 2)
python3 Fig.py en   # draws Figures 1 and 2 into en/figs/ (python3 Fig.py draws the Japanese version into figs/)
```

`Check_vegturb.py` gives the pass/fail judgement (needs numpy). `Run.sh` runs as many configurations at the same time as there are
cores, one thread each, and copies the final states to `save_<configuration>_serial/`. `Run_MPI.sh` also compares whether the
`state.dat` of the MPI runs is byte-identical to them.

| File | Content |
|---|---|
| `make_init.py` | generates the terrain, depth, $`c_t`$ and drag maps of the channels and the pool; shares the dimensions with `Check_vegturb.py` and `Fig.py` |
| `param_ik.txt` and 6 others | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | input generation, the 7 runs, the judgement, check of the settings that must stop |
| `Check_vegturb.py` | judgement (items 0–4) |
| `Fig.py` | Figures 1 and 2 |

## Related documents

- [Sediment-transport explanation](../../../docs/en/users_guide/sediment.md) §3 and §4 — the formulas of bed load and suspended
  sediment
- [Vegetation drag](../../../docs/en/users_guide/vegetation.md) — the drag of the trees `fn_vegdrag1` and its limits
- developer.md §208 (turbulence in the wakes of stems, this test; in Japanese)
- [test/vegdrag](../../vegdrag/en/README.md) (drag of trees), [test/suspbeta](../../suspbeta/en/README.md) (pickup function,
  settling coefficient, grain roughness), [test/overfall](../../overfall/en/README.md) (cap at upward steps)
- Example [tsunami_deposit](../../../examples/tsunami_deposit/en/README.md) (sediment transport by a tsunami on a coast with a
  forest)

## References

[^tanino08jfm]: Tanino, Y. and Nepf, H. M. (2008): Lateral dispersion in random cylinder arrays at high Reynolds number. *Journal of Fluid Mechanics*, 600, 339–371. (cited from Eq. (25) of Tseng and Tinoco 2021)
[^tseng21]: Tseng, C.-Y. and Tinoco, R. O. (2021): A two-layer turbulence-based model to predict suspended sediment concentration in flows with aquatic vegetation. *Geophysical Research Letters*, 48(3), e2020GL091255. doi:10.1029/2020GL091255 (Eq. (25) for $`k_t`$, Eq. (27) for the sum of the bed friction and the stem turbulence)
