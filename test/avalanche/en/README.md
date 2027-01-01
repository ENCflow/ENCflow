# test/avalanche — conservation in entrainment and stopping of a dense-flow snow avalanche (equivalent fluid Voellmy + velocity-proportional entrainment), and entrainment and momentum on a uniform slope

> English mirror of test/avalanche/README.md. The Japanese file is the master copy.

[日本語](../README.md)

With the dense-flow snow avalanche configuration that borrows the sediment-flow model (the Voellmy equivalent fluid
`f_dbres = 4`, the velocity-proportional entrainment `f_dbed = 4` that scours the snow along the path, and stopping
`f_dbstop = 1`), this case checks, through the conservation of the solid ledger and the co-update, the process in
which the snow of the release area takes up the snow along the path, grows, stops below the slope break and deposits
(run 1; the amounts of growth and stopping are not compared with an analytical solution, only that they happen). On
a uniform slope released all at once (runs 2–5), the velocity and flow depth with the entrainment options (momentum
of the entrained snow `f_dbmom`, Hungr's law `f_dbed = 5`, minimum flow depth for entrainment `db_hent`) are compared
with the solution of an ordinary differential equation in time. The reading of the model in snow terms and the
settings are in [snow avalanches (dense flow)](../../../docs/en/users_guide/geomorph_applications.md#5-snow-avalanches-dense-flow)
of the users guide, and the entrainment laws in [mixture flows](../../../docs/en/users_guide/massflow.md) §3.

In run 1 the entrained solids are 1.99 times the released solids (the avalanche grows to 2.99 times the release), all
of it stops by 60 s and deposits around the slope break, and the solid ledger closes to 1.6 × 10⁻¹⁴ m³. In runs 2–5
the velocity and flow depth after 8 seconds agree with the solution within 0.42 %.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan and long section of run 1 (release area, snow cover, slope break), plan and section of runs 2–5 (released snow and entrainable snow)](figs/setup.webp)

**Figure 1** (a), (b) Run 1. A slope of 0.4 joins a flat at the slope break x = 30 m, with snow cover 0.5 m thick
everywhere. The snow of the release area (dark blue) is fluidized at t = 1 s. (c), (d) Runs 2–5. On the whole of a
uniform slope of 0.5, snow 0.5 m thick starts moving at once at t = 0 and takes up the snow 3 m thick below it. The
dot is the centre cell compared with the solution; the dashed frame is the range of the no-entrainment check of
run 5.

Because the avalanche borrows the sediment-flow model, its quantities are read in snow terms: soil depth sd = the
entrainable snow thickness along the path, sediment column hs = the actual volume of the flowing snow, elevation
z = the elevation including the snow surface (z − sd is the ground), `fluv_porosity` λ = the porosity of the snow
(0.1 gives C* = 0.9, hs ≈ snow thickness), failure depth D = the fracture depth of the release area.

| Item | Run 1 (`param.txt`) |
|---|---|
| Domain and grid | 60 m × 20 m, 60 × 20 cells (Δx = 1 m). Walls on all four sides |
| Terrain | `slope_break` (slope tanθ = 0.4 → flat from x = 30 m; `f_gravity_correction = 2`) |
| Snow | snow cover sd₀ = 0.5 m (everywhere; z includes the snow surface), porosity λ = 0.1 |
| Release area | fracture depth D = 0.5 m on the 48 cells i = 3–10, j = 8–13 (`make_init.py` → `dbinit.txt`), fluidized all at once at t = 1 s. Carrier water `db_relsat = 0.15` |
| Resistance | Voellmy (`f_dbres = 4`) μ = 0.2, ξ = 1500 m/s² |
| Entrainment | velocity-proportional (`f_dbed = 4`) δe = 0.05 (the snow surface drops 0.25 m/s at V = 5 m/s). Only cells of dense flow with concentration C ≥ `db_cmin` = 0.02 |
| Stopping | slow coagulation `f_dbstop = 1` (`db_vstop = 0.05` m/s, `db_wstop = 0.1`; stopped snow is fixed into the snow surface z) |
| Time and output | dt = 0.02 s, 60 s. The checks read `save/state.dat` at the end |

| Run | Settings file | Entrainment | Momentum of the entrained snow | Checks |
|---|---|---|---|---|
| 1 | `param.txt` | velocity-proportional δe = 0.05 | not counted (default) | (1)–(5) |
| 2 | `param_sh0.txt` | velocity-proportional δe = 0.02 | not counted (`f_dbmom = 0`) | (a)(b) |
| 3 | `param_shm.txt` | the same | counted (`f_dbmom = 1`) | (a)(b), restart |
| 4 | `param_shh.txt` | Hungr's law (`f_dbed = 5`, `db_er` = 0.02 /m) | counted | (a)(b)(c) |
| 5 | `param_sht.txt` | velocity-proportional + minimum flow depth `db_hent` = 0.6 m (no entrainment, the flow depth being 0.5 m) | counted | (a)(b)(d) |

Runs 2–5 are a uniform slope S = 0.5 of 600 m × 40 m (300 × 20 cells, Δx = 2 m; walls on all four sides; inputs made
by `make_init.py sheet`). The carrier is exchanged together with the snow (`f_dbwet = 1`,
`db_satbed = db_relsat = 1`), and stopping and deposition are off (`f_dbstop = 0`) because the flow depth is compared
with the solution. μ = 0.2, ξ = 1500 m/s², `f_gravity_correction = 2`, dt = 0.005 s, 8 seconds; the velocity u and the
flow depth h_t = h + hs at 8 seconds are written out. `param_shm1.txt` and `param_shm2.txt` are the pair that saves
run 3 at 4 seconds and restores it.

## Theory

**Equivalent fluid and entrainment.** The resistance is the deceleration of the Voellmy law[^voellmy55], and the
entrainment is given as the rate $`E`$ at which the snow surface drops.

```math
a = g_e\,\mu + \frac{g_e\,\lvert\mathbf{V}\rvert^2}{\xi\,h_t},
\qquad
E_4 = \delta_e\,\lvert\mathbf{V}\rvert,
\qquad
E_5 = E_r\,h_t\,\lvert\mathbf{V}\rvert
```

The subscript of $`E`$ is the value of `f_dbed`. The velocity-proportional entrainment has the same form as the
entrainment law of the practical avalanche model RAMMS[^christen08]; with Hungr's law[^hungr95][^qiao23] the flow
depth grows exponentially with the distance travelled. Cells with flow depth below `db_hent` do not entrain.
`f_dbmom = 1` counts the acceleration of the entrained snow from rest to the flow velocity as the deceleration
$`-\mathbf{V}E/h_t`$[^sailer08][^fischer15][^avaframe].

**Conservation in run 1.** Entrained snow lowers sd and z by the same amount (the ground z − sd does not move) and
joins the flowing snow hs. Stopped snow goes back from hs to z and sd. Both keep the solid volume, so for the initial
snow surface $`z_0`$ and snow thickness $`s_{d0}`$

```math
\sum h_s + (1-\lambda)\sum (z - z_0) = 0,
\qquad
s_d - s_{d0} = z - z_0
```

hold (sums over all cells). The amount of growth and the place of stopping have no analytical solution, so the
checks judge, with loose thresholds, that entrainment acted, that the avalanche grew and that it stopped.

**Ordinary differential equation of runs 2–5.** When the whole of a uniform slope moves at once there is no change
along the flow, and the velocity $`u`$ (horizontal) and flow depth $`h_t`$ (vertical) at the centre follow equations
in time alone (the form of the resistance along the slope of `f_gravity_correction = 2`; ENCflow's own arrangement).

```math
\frac{du}{dt} = g\cos^2\theta\,(S-\mu) - \frac{g\,u^2}{\xi\,h_t\cos^2\theta} - m\,\frac{u\,E}{h_t},
\qquad
\frac{dh_t}{dt} = E,
\qquad
\cos^2\theta = \frac{1}{1+S^2}
```

$`m`$ is `f_dbmom` (0 or 1), and $`E`$ is $`\delta_e u`$ (runs 2 and 3), $`E_r h_t u`$ (run 4) or 0 (run 5). The
last term is the acceleration of the entrained snow. The entrained snow joins with its pore water (as bulk volume), so
$`h_t`$ grows at the same rate as the snow surface drops. With Hungr's law $`dh_t/dx = E_r h_t`$, so

```math
h_t = D\,e^{E_r x},\qquad x = \int_0^t u\,dt
```

`Check_sheet.py` integrates these with the explicit Euler method (step 10⁻⁴ s) up to 8 seconds. The snow taken up in
8 seconds is at most 1.3 m, so the entrainable snow (3 m) is not exhausted.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\mu`$, $`\xi`$ | Voellmy friction coefficient, turbulence coefficient | —, m/s² |
| $`g`$, $`g_e`$ | gravitational acceleration (9.8), effective gravity | m/s² |
| $`\mathbf{V}`$, $`u`$ | velocity, velocity at the centre in runs 2–5 (horizontal) | m/s |
| $`h_t`$ | flow depth $`h + h_s`$ (vertical) | m |
| $`E`$ | rate of drop of the snow surface (entrainment) | m/s |
| $`\delta_e`$, $`E_r`$ | coefficient of the velocity-proportional entrainment, growth rate of Hungr's law | —, 1/m |
| $`S`$, $`\theta`$ | slope (0.5), inclination | —, rad |
| $`D`$ | thickness of the released snow (0.5) | m |
| $`\lambda`$ | porosity of the snow (0.1) | — |
| $`z`$, $`z_0`$, $`s_d`$, $`s_{d0}`$ | elevation including the snow surface, its initial value, entrainable snow thickness, its initial value | m |
| $`m`$ | whether the momentum of the entrained snow is counted (`f_dbmom`) | — |

## Pass criteria

**Run 1** (`Check_avalanche.py save`). It reads `save/state.dat` at the end. The released solids are
$`M_r = (1-\lambda)\,D \times 48`$ = 21.6 m³, and the entrained solids are
$`M_e = (1-\lambda)\sum (s_{d0} - s_d)`$ over the cells outside the release area where the snow decreased.

**1. Solid ledger.** Summed over all cells,

```math
\Bigl\lvert \sum h_s + (1-\lambda)\sum (z-z_0) \Bigr\rvert < 10^{-9}
```

**2. Co-update.** Over all cells,

```math
\max \bigl\lvert (s_d - s_{d0}) - (z - z_0) \bigr\rvert < 10^{-10}\ \mathrm{m}
```

**3. Entrainment acts.** $`\min (s_d - s_{d0}) < -0.05`$ m over the slope cells with x < 30 m outside the release
area.

**4. Growth.** $`M_e > 0.2\,M_r`$.

**5. Stopping.** The fraction of snow still flowing $`\sum h_s/(M_r + M_e) < 0.3`$.

(1)–(3) check that the ledger, the co-update and the entrainment work, (4) that the avalanche grows, and (5) that it
has nearly stopped by 60 s.

**Runs 2–5** (`Check_sheet.py`). u at 8 seconds (`result_sh*/u0001.bil`) and h_t = h + hs (`save_sh*/state.dat`) at
the centre cell (150, 10) are compared with the solutions $`u_{ode}`$, $`h_{ode}`$ and $`x_{ode}`$ of the ordinary
differential equation. (a) and (b) are judged for all 4 runs.

**a. Velocity and flow depth.**

```math
\left\lvert \frac{u}{u_{ode}} - 1 \right\rvert < 0.01,
\qquad
\left\lvert \frac{h_t}{h_{ode}} - 1 \right\rvert < 0.01
```

**b. Solid ledger.** Relative to the initial amount of snow ($`N`$ = 6000 is the number of cells),

```math
\Bigl\lvert \sum h_s + (1-\lambda)\sum (z-z_0) \Bigr\rvert < 10^{-9}\,(1-\lambda)(D+3)\,N
```

**c. Volume growth** (run 4).

```math
\left\lvert \frac{\ln(h_t/D)/E_r}{x_{ode}} - 1 \right\rvert < 0.01
```

**d. No entrainment** (run 5). $`\max \lvert s_d - 3 \rvert < 10^{-12}`$ m over all rows of i = 100–200 (the snow
remaining after the released 0.5 m keeps the thickness of the entrainable layer).

**Restart** (`Run.sh`). The last saves (`state.dat`, `swflow_enc.dat` and the private file `geomorph_debris.dat` of
`f_dbmom = 1`) of the pair that saves run 3 at 4 seconds and restores it are bit-identical, by `cmp`, to the saves of
the uninterrupted run.

If all hold, the script prints `=== avalanche check PASS ===` and exits with code 0. There is no comparison with a
reference.

## Results

![Results: run 1 entrained snow thickness, change of the snow surface, long profile, solid ledger and checks](figs/avalanche.webp)

**Figure 2** Run 1 at 60 s. (a) Entrained snow thickness (outside the release area; hatched: release area). (b) Change
of the snow surface (blue: scoured, red: deposit). (c) Long profile averaged over all rows. The two lines of the
change of the snow surface and of the entrainable layer coincide, which is the co-update itself (check (2)).
(d) Solid ledger and the thresholds of checks (4) and (5) (black vertical lines).

| Check | Value | Threshold |
|---|---|---|
| (1) Solid ledger | 1.6 × 10⁻¹⁴ m³ | < 10⁻⁹ |
| (2) Co-update | 3.7 × 10⁻¹⁴ m | < 10⁻¹⁰ m |
| (3) min(sd − sd₀) on the path | −0.446 m (89 % of the layer thickness 0.5 m) | < −0.05 m |
| (4) Entrained / released | 43.0 / 21.6 = 1.99 | > 0.2 |
| (5) Fraction of hs remaining | 0.000 | < 0.3 |

- **Growth and stopping.** The avalanche grows to 2.99 times the release, and no snow is flowing at 60 s. In the long
  profile averaged over all rows the deposit exceeds 5 mm over x = 26–43 m, and the largest deposit is 0.586 m
  (x = 36.5 m). Thin deposits also remain along the sides of the path (deposits over 10 cm from x = 5 m).
- **Scouring.** The largest scoured depth of each column is 0.43, 0.38, 0.23 and 0.13 m at x = 14.5, 19.5, 24.5 and
  28.5 m, shallower further down the slope. The rows scoured by more than 1 cm number 10 at x = 14.5 and 19.5 m,
  wider than the release area (6 rows).
- **The amount of growth changes with numerical options.** Running run 1 with one option of the advection, the opening
  or the transport of substances at a time changed from the default (not in Run.sh), the ratio entrained / released is
  2.82 with `f_dry_head_cap = 2`, 2.49 with `f_advection_bend = 1`, 2.29 with `f_opening_dynamic = 0` or 1, 2.02 with
  `f_advection_lateral = 1`, 1.99 with `f_advection_donor = 3` or `f_dry_head_cap = 3`, and 1.96 with
  `f_scalar_flux = 0`. The threshold 0.2 of check (4) is far below this range, and the
  amount of growth itself is not checked.

![Results: runs 2–5 velocity and flow depth at the centre in time (solution of the ordinary differential equation and the computation at 8 seconds), deviation from the solution with the tolerance, velocity along the centre row](figs/sheet.webp)

**Figure 3** Runs 2–5. (a), (b) Velocity and flow depth at the centre cell. The lines are the solutions of the
ordinary differential equation (the dash pattern tells the run), the dots the computation at 8 seconds. (c) Deviation
from the solution at 8 seconds (checks (a) and (c)) and the tolerance ±1 %. (d) Velocity along the centre row divided
by the solution.

| Run | u (m/s) computed / solution | Difference | h_t (m) computed / solution | Difference | Solid ledger / initial snow |
|---|---|---|---|---|---|
| 2 velocity-proportional, momentum not counted | 14.260 / 14.301 | −0.28 % | 1.752 / 1.759 | −0.38 % | 9.0 × 10⁻¹⁵ |
| 3 velocity-proportional, momentum counted | 9.309 / 9.328 | −0.21 % | 1.433 / 1.438 | −0.29 % | 1.4 × 10⁻¹⁶ |
| 4 Hungr's law, momentum counted | 8.819 / 8.828 | −0.10 % | 1.293 / 1.299 | −0.42 % | 1.6 × 10⁻¹⁴ |
| 5 minimum flow depth (no entrainment) | 10.989 / 11.001 | −0.11 % | 0.500 / 0.500 | 0.00 % | 0 |

- **Momentum.** Counting the acceleration of the entrained snow (run 3) lowers the velocity at 8 seconds from
  14.26 m/s to 9.31 m/s, matching the momentum-conserving solution. The default without it (run 2) matches the
  solution without that term.
- **Hungr's law.** ln(h_t/D)/E_r of run 4 is 47.52 m, −0.44 % from the solution of the distance travelled, 47.73 m.
- **Minimum depth for entrainment.** In run 5 the flow depth does not reach the minimum 0.6 m, so the snow thickness
  in the central part stays at 3 m (change 0).
- **Sign of the deviations.** Velocity and flow depth both come out 0.10–0.42 % below the solution (except the flow
  depth of run 5). The cause has not been isolated. The velocity of the centre row is within 1 % of the solution from
  x = 75–95 m (away from the upstream wall) to 11–13 m before the downstream wall, so the centre cell (x = 299 m) is
  free of the effects of both ends.
- **Restart.** The three save files of the run-3 pair are bit-identical to the uninterrupted run.

## Limitations

- The amount of growth and the place of stopping in run 1 are not compared with an analytical solution, and they
  change by 1.96–2.82 times with numerical options (see the results). There is no comparison with the runout of real
  avalanches.
- The growth and the scouring of run 1 are sensitive to rounding. With an `-Ofast` build (`OPT = fast` in `make.inc`),
  the ratio entrained / released is 2.01 (1.99 with the default build) and the largest scoured depths at x = 19.5 and
  24.5 m are 0.39 and 0.26 m (0.38 and 0.23 m). The checks pass with both builds.
- Powder avalanches are not covered. The release is a scenario with a given fracture depth, and impact pressure is
  converted with the snow density ([snow avalanches](../../../docs/en/users_guide/geomorph_applications.md#5-snow-avalanches-dense-flow)).
  There is no coupling with the snowpack computation (SWE); converting SWE to sd is preprocessing.
- Runs 2–5 are only a uniform slope with no change along the flow, and do not check how thin flow at the margins takes
  up snow and spreads sideways ([mixture flows](../../../docs/en/users_guide/massflow.md) §3). The amount of snow along
  the path, the threshold depth and the grid dependence of an avalanche running down a gully are in
  [examples/snow_avalanche](../../../examples/snow_avalanche/en/README.md).
- The analytical solution of the steady uniform Voellmy flow is checked by run 1 of
  [test/volcano](../../volcano/en/README.md), and the uniform flow with the resistance evaluated along the slope by
  [test/dbslope](../../dbslope/en/README.md).

## How to run

```bash
make
./Run.sh          # generate inputs → run runs 1–5 and the restart pair → checks. About 3 min or less with 1 thread
./Run_MPI.sh 2    # MPI (N ranks, default 2): the same runs and checks → compare the saves with the serial runs
python3 Fig.py    # figures (figs/setup.webp, figs/avalanche.webp, figs/sheet.webp; English version with python3 Fig.py en)
```

Pass or fail is decided by `Check_avalanche.py`, `Check_sheet.py` and the `cmp` of the restart. `./Run.sh` copies
`save/` and `save_sh0`, `save_shm`, `save_shh`, `save_sht` to `*_serial/` after the run, and `./Run_MPI.sh` compares the
MPI saves with them byte by byte (in the default build a mismatch fails the run like the checks and the restart
comparison; in a `make OPT=fast` build it is only a warning; developer.md §172.2).

| File | Contents |
|---|---|
| `make_init.py` | fracture depth of the release area of run 1 (standard output → `dbinit.txt`); with argument `sheet` the inputs of runs 2–5 (`sheet_z.txt`, `sheet_sd.txt`, `sheet_dbinit.txt`) |
| `Check_avalanche.py` | checks (1)–(5) of run 1 (argument: the save directory) |
| `Check_sheet.py` | checks (a)–(d) of runs 2–5 and the solution of the ordinary differential equation |
| `Fig.py` | setup and result figures |
| `save/`, `save_sh*/` | state at the end (read by the checks). `save_shmr/` is the save of the restart pair |
| `result/`, `result_sh*/` | output (`.bil` for runs 2–5) and `Log.txt` |
| `Screen.log` | screen output |

## Related documents

- [Snow avalanches (dense flow)](../../../docs/en/users_guide/geomorph_applications.md#5-snow-avalanches-dense-flow) — reading in snow terms, settings, limits
- [Mixture flows](../../../docs/en/users_guide/massflow.md) — the Voellmy law (§2), velocity-proportional entrainment, Hungr's law, minimum flow depth for entrainment and momentum of the entrained mass (§3)
- developer.md §28.8 (the equivalent-fluid configuration and the design of borrowing it for avalanches), §129 (Hungr's law, minimum flow depth for entrainment, momentum of the entrained mass)
- [test/volcano](../../volcano/en/README.md) (analytical solution of uniform Voellmy flow), [test/slide](../../slide/en/README.md) (instantaneous fluidization), example [examples/snow_avalanche](../../../examples/snow_avalanche/en/README.md)

## References

[^voellmy55]: Voellmy, A. (1955): Über die Zerstörungskraft von Lawinen. *Schweizerische Bauzeitung*, 73, 159–165, 212–217, 246–249, 280–285.
[^christen08]: Christen, M., Bartelt, P., Kowalski, J. and Stoffel, L. (2008): Calculation of dense snow avalanches in three-dimensional terrain with the numerical simulation program RAMMS. *Proc. International Snow Science Workshop 2008, Whistler*, 709–716. <https://arc.lib.montana.edu/snow-science/objects/P__8140.pdf>
[^hungr95]: Hungr, O. (1995): A model for the runout analysis of rapid flow slides, debris flows, and avalanches. *Can. Geotech. J.*, 32, 610–623. doi:10.1139/t95-063 (the form of the entrainment law follows equations (14) and (15) of Qiao et al. 2023; the original paper has not been read)
[^qiao23]: Qiao, Z., Li, T., Simoni, A., Gregoretti, C., Bernard, M., Wu, S., Shen, W. and Berti, M. (2023): Numerical modelling of an alpine debris flow by considering bed entrainment. *Front. Earth Sci.*, 10, 1059525. doi:10.3389/feart.2022.1059525
[^sailer08]: Sailer, R. et al. (2008): *Ann. Glaciol.*, 48, 183–192. doi:10.3189/172756408784700707 (entrainment in SamosAT; equation (14) holds the term accelerating the entrained mass)
[^fischer15]: Fischer, J.-T. et al. (2015): *J. Glaciol.*, 61(229), 875–888. doi:10.3189/2015JoG14J168 (the term −(u/h)q̇ of equation (2))
[^avaframe]: AvaFrame com1DFA theory documentation (Entrainment section) and algorithm documentation. <https://docs.avaframe.org/en/latest/theoryCom1DFA.html>, <https://docs.avaframe.org/en/latest/com1DFAAlgorithm.html> (accessed 2026-11-25; version 2.2.1)
