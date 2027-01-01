# test/gwsill — Salt below the crest of a cutoff wall does not cross the wall

> English mirror of test/gwsill/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check uses the groundwater salt zone of the two-layer fresh/salt model (`fn_salt`). It confirms that, of the salt
water left on the inland side of the cutoff wall of a subsurface dam, only the part above the crest crosses the wall and
the part below the crest does not. The cutoff wall is represented by raising the aquifer base of the wall cells to the
crest, with the sill rule for a step in the aquifer base, `f_salt_sill = 1`. The computation is compared with the
condition for salt at rest ($`\Phi_s = \eta + \varepsilon\zeta`$ uniform) and with the end state that the rule implies;
the default `f_salt_sill = 0` serves as the control. The method is described in the
[fresh/salt two-layer chapter](../../../docs/en/users_guide/salt.md) (section on cutoff walls and steps in the aquifer
base) and in the [model notes](../../../docs/en/users_guide/salt_models.md) §5.

After 1.5 years, with `f_salt_sill = 1` the salt surface in the cell next to the wall stops at the crest +0.0010 m (the
1 mm dry threshold), and the remaining salt is at rest. With the default 0 it falls to 0.928 m below the crest. In both,
more than a tenth of the inland salt (11.7 % and 14.7 %) crosses the wall: the salt that was above the crest and the
salt that the fresh-water flow pushes above the crest by tilting the interface. This is a physical result,
independent of the rule.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, longitudinal section, sketch of the edge into the wall](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A strip of 3 columns × 18 rows elongated north–south; the northern 2 rows are sea. The
checks use the middle column, and the marked cell is the cell next to the wall. (b) Longitudinal section (middle column)
at the start. All land holds salt water up to sea level and there is no fresh water. The cutoff wall is a cell whose
aquifer base is raised to the crest −1.0 m. (c) Sketch of the salt passing the edge into the wall cell. The hatched part
is the salt that may cross the wall with `f_salt_sill = 1` (the part above the crest).

| Item | Value |
|---|---|
| Domain and grid | 3 columns × 18 rows (Δx = Δy = 20 m, ENC grid). From the north: sea 2 rows, seaward aquifer 5 rows, cutoff wall 1 row, inland aquifer 10 rows |
| Aquifer | base −20 m, ground +5 m (soil 25 m), specific yield 0.2, hydraulic conductivity K = 1×10⁻² m/s, nonlinear Boussinesq lateral flow (`f_gwlateral = 1`) |
| Cutoff wall | soil depth of the wall row = ground − crest = 6 m (aquifer base = crest −1.0 m) |
| Salt | ρf = 1000 kg/m³, ρs = 1025 kg/m³ (ε = 0.025). `f_salt_gw = 1`; no surface salt layer (`f_salt_surf = 0`) |
| Sea | 2 rows of sea mask (ground −5 m). Tide fixed at 0 m |
| Recharge | 2000 mm/yr (constant). Vertical infiltration (Green-Ampt) puts it into the ground within the step |
| Initial state | salt water up to sea level 0 m on all land (in the wall row from the crest to 0 m) |
| Duration | 1.5 years (dt = 36 s). Hg and Hgs maps and the ledger `salt.csv` every 3 months |

There are two configurations, differing only in `f_salt_sill`.

| Configuration | `f_salt_sill` | Criteria |
|---|---|---|
| sill (`param_sill.txt` → `result_sill/`) | 1 | 1, 2, 3, 5 |
| nosill (`param_nosill.txt` → `result_nosill/`) | 0 (default) | 4, 5 |

## Theory

**Two-zone Dupuit approximation.** In each aquifer column, fresh water lies on salt water across a sharp interface, and
vertical flow is neglected[^bear79]. Fresh water flows down the gradient of the water table $`\eta`$, salt water down the
gradient of the driving head $`\Phi_s`$ (the same equations as the two zones of MODFLOW SWI2[^bakker13]).

```math
q_f = -K\,b_f\,\nabla\eta,
\qquad
q_s = -K\,b_s\,\nabla\Phi_s,
\qquad
\Phi_s = \eta + \varepsilon\,\zeta,
\qquad
\varepsilon = \frac{\rho_s - \rho_f}{\rho_f}
```

The salt surface and the water table follow from the outputs Hg and Hgs and the aquifer base $`z - s_d`$. The sum of the
two flows is the lateral groundwater flow plus a buoyancy term.

```math
\zeta = z - s_d + \frac{h_{gs}}{S_y},
\qquad
\eta = z - s_d + \frac{h_g}{S_y},
\qquad
q_f + q_s = -K\,b\,\nabla\eta - K\,b_s\,\varepsilon\,\nabla\zeta
```

**Salt at rest.** Salt water is at rest when $`\Phi_s`$ is uniform. When fresh water flows seaward over the crest, the
water table is lower near the wall, so the salt surface tilts upward toward the wall.

```math
\nabla\Phi_s = 0
\quad\Longrightarrow\quad
\Delta\zeta = -\frac{\Delta\eta}{\varepsilon} = -40\,\Delta\eta
```

Salt pushed above the crest in the cell next to the wall crosses the wall. This is a physical result, with or without
the rule.

**Salt thickness passing an edge.** The salt flux between the upstream cell $`u`$ of an edge (the side with higher
$`\Phi_s`$) and the other cell $`v`$ is set as follows. Where the total and the salt flow the same way, the passing
thickness (the mean of the two saturated thicknesses, capped by the upstream one) is multiplied by the salt fraction of
the upstream cell (water leaving a cell has that cell's composition).

```math
q_s = K\,b_{se}\,\frac{\Phi_{s,u} - \Phi_{s,v}}{\Delta r},
\qquad
b_{se} = \min\!\left(\frac{b_u + b_v}{2},\ b_u\right)\min\!\left(\frac{b_{s,u}}{b_u},\ 1\right)
```

With `f_salt_sill = 1`, on an edge where the upstream base is lower than the other by $`d > 0`$ (the edge from an inland
cell into the wall cell), the salt thickness is reduced to the part above the higher base, and the composition of the
passing water is that of the water above the higher base.

```math
b_{s,u}' = b_{s,u} - d,
\qquad
b_{se} = \min\!\left(\frac{b_u + b_v}{2},\ b_u\right)\min\!\left(\frac{b_{s,u}'}{b_u - d},\ 1\right)
```

Salt passes the edge only when $`b_{s,u}' > \varepsilon_b`$ ($`\varepsilon_b`$ = `salt_eps` = 10⁻³ m, the dry
threshold). On an edge where the salt flows against the total, $`b_{se} = \min((b_{s,u} + b_{s,v})/2,\ b_{s,u})`$, and
the rule replaces $`b_{s,u}`$ with $`b_{s,u}'`$. The formula for the total flow ignores the step with either setting. The
rule is a simplification specific to ENCflow ([model notes](../../../docs/en/users_guide/salt_models.md) §5,
developer.md §154).

**End states.** Let $`n`$ be the cell next to the wall, $`w`$ the wall cell and $`z_c`$ the crest. With
`f_salt_sill = 1`, the salt above the crest crosses until it is thinner than $`\varepsilon_b`$, so the salt surface stops
just above the crest and the remaining salt is at rest. With the default 0, while the wall cell has the lower
$`\Phi_s`$ ($`\zeta_w`$ is the base of the wall cell = the crest), salt below the crest keeps crossing in proportion to
the composition, and it stops when the two $`\Phi_s`$ are equal.

```math
\zeta_n = z_c + \varepsilon_b \quad (\text{sill}),
\qquad
\zeta_n = \zeta_w - \frac{\eta_n - \eta_w}{\varepsilon} \quad (\text{nosill})
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta`$, $`\zeta`$ | water table (fresh-water head) and salt surface (interface elevation) | m |
| $`\Phi_s`$ | driving head of the salt water | m |
| $`\varepsilon`$ | relative density difference (0.025) | — |
| $`\rho_f`$, $`\rho_s`$ | densities of fresh and salt water (1000, 1025) | kg/m³ |
| $`K`$ | hydraulic conductivity (1×10⁻²) | m/s |
| $`b`$, $`b_f`$, $`b_s`$ | saturated thickness (total, fresh, salt) | m |
| $`q_f`$, $`q_s`$ | fresh and salt flow per unit width | m²/s |
| $`z`$, $`s_d`$ | ground elevation and soil depth ($`z - s_d`$ is the aquifer base) | m |
| $`h_g`$, $`h_{gs}`$ | groundwater storage and its salt zone (outputs Hg, Hgs; water-column equivalent) | m |
| $`S_y`$ | specific yield (0.2) | — |
| $`u`$, $`v`$ | upstream cell of an edge and the other cell | — |
| $`b_{se}`$ | salt thickness passing an edge | m |
| $`\Delta r`$ | distance between cell centres | m |
| $`d`$ | step in the aquifer base (other base − upstream base) | m |
| $`\varepsilon_b`$ | dry threshold thickness (`salt_eps` = 10⁻³) | m |
| $`n`$, $`w`$ | inland cell next to the wall and the wall cell (subscripts) | — |
| $`z_c`$ | crest of the cutoff wall (−1.0) | m |

## Pass criteria

For each output in `FILENUMBER.csv` (numbers below 9000), `Check_gwsill.py` computes $`\eta`$ and $`\zeta`$ from Hg and Hgs
of the middle column (the aquifer base of the inland rows is −20 m). $`\zeta_n`$ is the salt surface of the inland cell
next to the wall, and $`z_c = -1.0`$ m.

**1. The salt surface stops at the crest** (sill, last output). Salt above the crest crosses; salt below does not.

```math
\lvert \zeta_n - z_c \rvert \le 0.02\ \mathrm{m}
```

**2. No salt below the crest leaves** (sill, every output except time 0).

```math
\min_t\,(\zeta_n - z_c) \ge -0.02\ \mathrm{m}
```

**3. The remaining salt is at rest** (sill, last output). The spread of $`\Phi_s`$ over the cells of the 10 inland rows
with Hgs > 10⁻³ m.

```math
\max_j \Phi_{s,j} - \min_j \Phi_{s,j} \le 0.002\ \mathrm{m},
\qquad
\Phi_{s,j} = \eta_j + \varepsilon\,\zeta_j
```

**4. The check tells the rule apart** (nosill, last output). Without the sill, salt below the crest also crosses and the
salt surface falls.

```math
z_c - \zeta_n \ge 0.2\ \mathrm{m}
```

**5. The consistency clamp removes no salt** (both). `lost_gw_m3` on the last row of the ledger `salt.csv` (salt removed
by the groundwater consistency clamp) is exactly 0.

There is no comparison with a reference. `Run_MPI.sh N` runs the same checks and, in addition, reruns configuration sill
with the same binary at np = 1 and confirms that the Hg and Hgs maps (`Hg*.bil`) and `Log.txt` are byte-identical.

## Results

![Results: sections after 1.5 years, salt surface next to the wall, spread of Φs, remaining salt](figs/gwsill.webp)

**Figure 2** (a)(b) Longitudinal sections after 1.5 years (elevation −6 to +1 m). (c) Time series of the salt surface
minus the crest in the cell next to the wall. The grey band is the tolerance of criteria 1 and 2, and the dashed line is
the bound of criterion 4. (d) Spread of $`\Phi_s`$ in the inland salt (log scale). The grey area is the tolerance of
criterion 3, judged at the last output of sill. (e) Salt left inland (relative to the start). The dotted line is the
start minus the salt that was above the crest (1 m of the 20 m aquifer, 5 %).

| Criterion | Quantity | Computed | Tolerance | Result |
|---|---|---:|---|---|
| 1 (sill) | last $`\zeta_n - z_c`$ | +0.0010 m | ±0.02 m | pass |
| 2 (sill) | minimum $`\zeta_n - z_c`$ over the outputs | +0.0010 m | at least −0.02 m | pass |
| 3 (sill) | spread of $`\Phi_s`$ in the inland salt (10 cells) | 0.00001 m | at most 0.002 m | pass |
| 4 (nosill) | last $`z_c - \zeta_n`$ | 0.928 m | at least 0.2 m | pass |
| 5 (both) | `lost_gw_m3` | 0 | 0 | pass |

- **sill**: the salt surface approaches the crest from above and never goes below it (Figure 2 (c)). The final
  +0.0010 m is the dry threshold $`\varepsilon_b`$, exactly the end state of the theory.
- **nosill**: the salt surface falls below the crest within 3 months and ends at −1.9283 m. Putting the head difference
  $`\eta_n - \eta_w`$ = 0.02323 m and the salt surface of the wall cell $`\zeta_w`$ = −0.9990 m, both from the last
  output, into the formula above also gives −1.9283 m: the salt stopped when the two $`\Phi_s`$ became equal at 0.09147 m.
- **Both come to rest**: the spread of $`\Phi_s`$ falls inside the tolerance of criterion 3 within half a year and is
  below 10⁻⁵ m after 1.5 years (Figure 2 (d)).
- **Remaining salt**: after 1.5 years the inland salt is 88.3 % of the start in sill and 85.3 % in nosill. Even in sill,
  11.7 % crosses, more than the 5 % that was above the crest at the start: the extra is the salt that the tilt of the
  interface pushes above the crest. What the rule changes is whether salt below the crest crosses, 3.0 % of the initial
  inland salt in this check.
- **The water table differs slightly through the buoyancy term**: the water table in the cell next to the wall is
  +0.1189 m in sill and +0.1397 m in nosill. The formula for the total flow is the same; the difference is in the
  buoyancy term, through the different salt distribution.

## Limitations

- **The total flow ignores the step**: the rule changes only the salt composition, not the formula for the total flow.
  Capping the total passing thickness at the step height as well would double the resistance of flow over a one-cell
  wide cutoff wall compared with the estimate from the harmonic mean of half cells (developer.md §154.2). No check
  compares the water table near the wall with an independent solution.
- **No vertical flow or mixing**: in the Dupuit planar model, the vertical convergence of the flow near the crest and the
  mixing by dispersion are not represented. Salt left below the crest stays forever without dilution.
- **The cutoff wall is an impermeable step**: the wall does not leak and is as thick as a cell (20 m). The resistance of
  flow over the wall depends on the grid spacing ([model notes](../../../docs/en/users_guide/salt_models.md) §12). A thin wall
  between cells that stops salt water is checked in [test/gwwall](../../gwwall/en/README.md).
- **The end value is set by the dry threshold**: the +0.0010 m of sill is the value of `salt_eps`.
- **Not checked**: tides (the tide is fixed), planar spread (the strip is uniform east–west), and walls whose crest is
  well above the initial salt surface. Tides and cutoff walls are covered by [test/gwtide](../../gwtide/en/README.md) and
  the example [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md).
- **The default is 0**: whether to make 1 the default is decided after checking the results of computations that use the
  two-layer model with steps in the base (open item 00ay).

## How to run

```
make
./Run.sh            # inputs → 2 configurations → Check_gwsill.py (about 1 minute or less on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; N ≤ 9 for 18 rows). Byte comparison of configuration sill with np = 1
python3 Fig.py      # Figures 1 and 2 into figs/ (English version: python3 Fig.py en → en/figs/)
```

`Check_gwsill.py` decides pass or fail (no comparison with a reference). The nightly CI runs this case serially and with
MPI (np = 2) (it is not in the CI on every push, because it takes long).

| File | Contents |
|---|---|
| `make_input.py` | writes the sea mask, ground elevation, soil depth and initial salt into `data_gwsill/` (called first by `Run.sh` and `Run_MPI.sh`) |
| `param_sill.txt`, `param_nosill.txt` | the two configurations |
| `Run.sh`, `Run_MPI.sh` | input generation, 2 runs, checks |
| `Check_gwsill.py` | checks (criteria 1–5) |
| `Fig.py` | Figures 1 and 2 |
| `result_sill/`, `result_nosill/` | results (Hg and Hgs maps, `salt.csv`, `FILENUMBER.csv`) |

## Related documents

- [Fresh/salt two-layer model](../../../docs/en/users_guide/salt.md) (section on cutoff walls and steps in the aquifer base), [model notes](../../../docs/en/users_guide/salt_models.md) §5 and §12
- Example [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) — tidal response of a coastal aquifer and a subsurface dam
- [test/gwtide](../../gwtide/en/README.md) — tidal response and the reflection on the seaward side of a cutoff wall
- developer.md §154 (this rule and check), §47.7 (salt carried with the upstream composition), §155 (the tidal-response check and example)
- [Open item 00ay](../../../docs/handoff/00ay.md) — the default of `f_salt_sill`

## References

[^bear79]: Bear, J. (1979): *Hydraulics of Groundwater*. McGraw-Hill, New York. (Sharp-interface approximation and the Ghyben–Herzberg relation)
[^bakker13]: Bakker, M., Schaars, F., Hughes, J. D., Langevin, C. D. and Dausman, A. M. (2013): Documentation of the Seawater Intrusion (SWI2) Package for MODFLOW. *U.S. Geological Survey Techniques and Methods*, 6-A46. (Practical implementation of the two-zone sharp-interface method)
