# test/swi — the three tanks of the Soil Water Index (fn_swi) compared with a continuous-time reference solution

> English mirror of test/swi/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks the diagnostic module that computes the "Soil Water Index" (SWI), the operational indicator for
sediment-disaster warning, for each cell ([Soil Water Index chapter](../../../docs/en/users_guide/swi.md)). The serial
three tanks of the Japan Meteorological Agency (with the nationally uniform constants) are compared with a reference
solution integrated finely by RK4 (dt = 0.5 s), on the final value, the period maximum, its time and the spatial
uniformity (`Check_swi.py`; there is no comparison with a reference file).

With ENCflow (dt = 60 s) the final value is 0.33 % and the period maximum 0.28 % smaller than the reference
(tolerance 1 %), and the time of the period maximum is 180.0 minutes (reference 180.8 minutes, tolerance ±2 minutes).
Most of the difference comes from the different handling of the 1-minute ramp in the rain table (the reference has
90.25 mm of rain, ENCflow 90.00 mm); time discretization contributes 0.08–0.09 % (`Fig.py` separates the two by
comparing with RK4 for rectangular rain without the ramp; not judged).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: serial three tanks, rain, plan](figs/setup.webp)

**Figure 1** Setup. (a) Serial three tanks. Lateral outflow from the side orifices leaves the tanks, and bottom
seepage moves to the next tank (out of the tanks from tank 3). The orifice heights and coefficients are the nationally
uniform constants and cannot be changed. (b) Rain. The table `prval` is interpolated linearly, so 180–181 minutes is a
ramp from 30 to 0. ENCflow evaluates the intensity at the end time of the step that updates it every minute and holds
it, so the step ending at 181 minutes has intensity 0 and the 0.25 mm of the ramp does not enter (inset). (c) Plan.
The same rain falls on every cell, and every cell makes the same computation.

| Item | Value |
|---|---|
| Domain and grid | 10 km × 8 km, 10 × 8 cells (2 rows per rank even at np = 4), flat (z = 0), roughness 0.03, walls on all sides |
| Rain | Uniform over the domain. 30 mm/h for 0–180 minutes, 0 at 181 minutes (a 1-minute linear ramp), then 3 hours without rain (6 hours in total) |
| SWI | `f_swi = 1`, initial storage `swi0` = 0, 0, 0 (no antecedent rain) |
| Tank constants | Orifice heights L = 15 and 60 mm (tank 1), 15 mm (tanks 2 and 3); outflow coefficients α = 0.10 and 0.15, 0.05, 0.01 /h; seepage coefficients β = 0.12, 0.05, 0.01 /h |
| Time | dt = 60 s (at most the JMA computation interval of 10 minutes), 6 hours. The rain is updated every minute (the default `dt_prupdate`) |
| Output | Swi at 6 hours, final value Swi9998, period maximum Swi9999 and its time Swit9999 (minutes), save file `save/swi.dat` (storage of the three tanks) |

The rain table (`prtype = 1`) is interpolated linearly, so writing (0, 30), (180, 0) meaning a rectangular rain makes
it decrease over 3 hours. This case repeats the end time to make a short 1-minute ramp (developer.md §49).

## Theory

**Serial three tanks.** The serial three tanks of Ishihara and Kobatake[^ishihara79] are used with the constants that
JMA applies nationally (the values for granite)[^okada01]. From the storage $`S_i`$ (mm), the orifice heights $`L`$ (mm)
and the coefficients $`\alpha`$ and $`\beta`$ (1/h), the lateral outflow $`q_i`$ and the bottom seepage $`b_i`$ (mm/h) follow,
and the rain $`R`$ enters tank 1.

```math
q_1 = \alpha_{11}\max(S_1 - L_{11}, 0) + \alpha_{12}\max(S_1 - L_{12}, 0),
\quad
q_2 = \alpha_2\max(S_2 - L_2, 0),
\quad
q_3 = \alpha_3\max(S_3 - L_3, 0),
\qquad
b_i = \beta_i\,S_i
```

```math
\frac{dS_1}{dt} = R - q_1 - b_1,
\qquad
\frac{dS_2}{dt} = b_1 - q_2 - b_2,
\qquad
\frac{dS_3}{dt} = b_2 - q_3 - b_3,
\qquad
\mathrm{SWI} = S_1 + S_2 + S_3
```

This is a piecewise-linear ordinary differential equation whose form changes at the orifice heights; the rain of
30 mm/h passes both orifices of tank 1 (15 mm and 60 mm).

**Reference solution.** `Check_swi.py` integrates these equations by RK4 (dt = 0.5 s). The rain is the linear
interpolation of the table (including the ramp), with a total of $`30 \times 3 + 30 \times (1/60)/2 = 90.25`$ mm. The SWI at
the last time and the maximum of the SWI every 0.5 s with its time are the reference values.

**ENCflow's discretization.** The rain of one step $`R_{step}`$ is first added to tank 1, $`q`$ and $`b`$ are evaluated from
the $`S_1^{*}`$ after the addition and from $`S_2^n`$ and $`S_3^n`$ before the update, and the storages are advanced
explicitly ($`\Delta t_h = \Delta t/3600`$ h; "Discharge equations and units" of the Soil Water Index chapter).

```math
S_1^{*} = S_1^n + R_{step},
\qquad
S_1^{n+1} = S_1^{*} - (q_1 + b_1)\,\Delta t_h,
\qquad
S_2^{n+1} = S_2^n + (b_1 - q_2 - b_2)\,\Delta t_h,
\qquad
S_3^{n+1} = S_3^n + (b_2 - q_3 - b_3)\,\Delta t_h
```

The rainfall intensity is evaluated from the table every minute at the end time of the updating step and held
(developer.md §82.2). With dt = 60 s every step is an update; the step ending at 180 minutes has 30 mm/h and the step
ending at 181 minutes has 0, so the total is 90.00 mm (the surface depth S in the Log is 0.0900 m from 3 hours on).

**Breakdown of the difference (not judged).** `Fig.py` also computes RK4 with a rectangular rain of 90 mm without the
ramp, and a Python reproduction of ENCflow's discretization. The reproduction agrees with the output Swi9998, Swi9999
and Swit9999 to all printed digits, and with the tank storages in `save/swi.dat` within a relative
$`1\times10^{-16}`$. The difference from the reference splits into the part from the ramp (rectangular RK4 − reference)
and the part from time discretization (ENCflow − rectangular RK4).

| Symbol | Meaning | Unit |
|---|---|---|
| $`S_1`$, $`S_2`$, $`S_3`$ | Tank storage | mm |
| $`L_{11}`$, $`L_{12}`$, $`L_2`$, $`L_3`$ | Orifice heights (15, 60, 15, 15) | mm |
| $`\alpha_{11}`$, $`\alpha_{12}`$, $`\alpha_2`$, $`\alpha_3`$ | Lateral outflow coefficients (0.10, 0.15, 0.05, 0.01) | 1/h |
| $`\beta_1`$, $`\beta_2`$, $`\beta_3`$ | Bottom seepage coefficients (0.12, 0.05, 0.01) | 1/h |
| $`q_i`$, $`b_i`$ | Lateral outflow and bottom seepage | mm/h |
| $`R`$, $`R_{step}`$ | Rainfall intensity and the rain of one step | mm/h, mm |
| SWI | Soil Water Index (sum of the three tanks) | mm |
| $`\Delta t`$, $`\Delta t_h`$ | Time step (60 s) and its value in hours | s, h |

## Pass criteria

After the run, `Run.sh` calls `Check_swi.py result`, and the run passes if all 4 items below hold.
$`\mathrm{SWI}_{ref}(t_{end})`$ is the reference value at 6 hours, and $`\mathrm{SWI}_{ref,max}`$ and $`t_{ref,max}`$ are the reference
maximum and its time (minutes). Every item is checked on all 80 cells.

**(1) Final value.** Every cell value $`x`$ of `Swi9998` satisfies

```math
\frac{\lvert x - \mathrm{SWI}_{ref}(t_{end})\rvert}{\mathrm{SWI}_{ref}(t_{end})} < 0.01
```

**(2) Period maximum.** Every cell value $`x`$ of `Swi9999` satisfies

```math
\frac{\lvert x - \mathrm{SWI}_{ref,max}\rvert}{\mathrm{SWI}_{ref,max}} < 0.01
```

**(3) Time of the period maximum.** Every cell value $`t`$ (minutes) of `Swit9999` satisfies $`\lvert t - t_{ref,max}\rvert \le 2`$ minutes.

**(4) Spatial uniformity.** The rain is uniform, so in each of `Swi9998` and `Swi9999` the maximum and minimum over all
cells are equal.

## Results

![Results: reference tanks and SWI, around the maximum, breakdown of the difference from the reference](figs/swi.webp)

**Figure 2** Results. (a) Reference SWI (black) and tank storages (coloured lines), and ENCflow's period maximum (○),
final value (□) and final tank storages (◆). The pale band is the 3 hours of rain. (b) Around the maximum. The grey box
is the tolerance of criteria (2) and (3) (the reference maximum ±1 %, ±2 minutes). Dots are the reproduction of
ENCflow's discretization (every minute) and the dashed line is RK4 with the rectangular rain. (c) Relative difference
from the reference and its breakdown. The grey band is the tolerance ±1 % of criteria (1) and (2).

| Item | ENCflow | Reference value | Judgement |
|---|---|---|---|
| (1) Final value SWI (6 hours) | 69.792 mm | 70.024 mm (relative −0.33 %, tolerance ±1 %) | Pass |
| (2) Period maximum | 82.265 mm | 82.493 mm (relative −0.28 %) | Pass |
| (3) Time of the period maximum | 180.0 minutes | 180.8 minutes (difference 0.8 minutes, tolerance ±2 minutes) | Pass |
| (4) Spatial uniformity | max − min = 0 | 0 | Pass |
| Final tanks (`save/swi.dat`) | S₁ 38.430, S₂ 27.511, S₃ 3.851 mm | Reference 38.667, 27.507, 3.850 mm | Not judged |
| Breakdown: final value | Ramp −0.25 %, time discretization −0.08 % | Sum −0.33 % | Not judged |
| Breakdown: period maximum | Ramp −0.18 %, time discretization −0.09 % | Sum −0.28 % | Not judged |

- In the reference, tank 1 passes the 15 mm orifice at 30.9 minutes and the 60 mm orifice at 148.9 minutes, peaks at
  68.7 mm at 180.5 minutes just after the rain stops, and falls below 60 mm at 220.2 minutes. Tank 2 passes its 15 mm
  orifice at 196.2 minutes. Tank 3 only rises to 3.85 mm in 6 hours and does not reach its orifice (15 mm).
- After the rain, the water of tank 1 moves to tanks 2 and 3 while the total decreases, and the SWI goes from its
  maximum of 82.5 mm to 70.0 mm at 6 hours.
- The 0.8-minute difference in the time of the period maximum comes entirely from the handling of the ramp. RK4 with
  the rectangular rain without the ramp also peaks at 180.0 minutes.
- The difference from time discretization is −0.08 to −0.09 %, less than a tenth of the 1 % tolerance. Conversely, this
  judgement does not catch changes below 1 % in the discretization or the handling of the rain.

## Limitations

- The reference solution integrates the same equations finely; it checks the time integration and the implementation
  of the tank equations. It does not check the reproduction of JMA's official product. The official computation (the
  20-minute steps of the appendix, with the rain added afterwards) has a different discretization, and a trial shows
  differences of 2–4 % in the period maximum (dt = 600 s) ([Soil Water Index chapter](../../../docs/en/users_guide/swi.md#discharge-equations-and-units)).
- There is only one rain, a constant 30 mm/h. The outflow $`q_3`$ from the orifice of tank 3 does not act and is not
  checked.
- Bit-for-bit agreement of the SWI and `swi.dat` through save → restart (the run split at 3 hours) is recorded in
  developer.md §49.2 (a computation not included in Run.sh). The statistics of the maximum (Swi9999, Swit9999) are not
  saved and are counted afresh in the interval after a restart.
- In a `make OPT=fast` build, the byte comparison of `Run_MPI.sh` with the serial run only prints a warning on a
  mismatch and does not count toward pass or fail (in the default build it fails the run; developer.md §172.2).
- The combination with constant-ratio interception (`f_icmodel = 1`) is not checked in this case.

## How to run

```
make
./Run.sh            # serial (under 1 s of elapsed time) → Check_swi.py
./Run_MPI.sh 2      # MPI (N ranks, default 2; the bands can be split up to 4 ranks) → Check_swi.py and the byte comparison with serial
python3 Fig.py      # draw Figures 1 and 2 into figs/ (python3 Fig.py en draws the English versions into en/figs/)
```

`Check_swi.py` decides pass or fail (criteria (1)–(4)). There is no reference.
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).
For the comparison with MPI, `Run.sh` copies `save/` and the three Swi outputs (`Swi9998`, `Swi9999`, `Swit9999`) to
`save_serial/`. `Run_MPI.sh N` makes the same judgement (1)–(4) with N ranks (2 by default) and compares
`save/state.dat`, `save/swi.dat` and the three Swi outputs byte for byte with the serial copies in `save_serial/`. In
the default build a mismatch fails the run; in a `make OPT=fast` build it only prints a warning (developer.md §172.2).

| File | Contents |
|---|---|
| `param.txt` | Parameters (rain table, `&list_swi`) |
| `Run.sh`, `Run_MPI.sh` | Run and `Check_swi.py`, copy of the serial results (`save_serial/`) and comparison with MPI |
| `Check_swi.py` | Criteria (1)–(4) (includes the reference RK4; standard library only) |
| `Fig.py` | Figures 1 and 2 (the reference constants and functions are read from `Check_swi.py`) |
| `result/` | Results (`Swi0000`, `Swi0001`, `Swi9998`, `Swi9999`, `Swit9999`, Log.txt and others) |
| `save/`, `save_serial/` | Save at 6 hours (`swi.dat` holds the tank storages) and the serial copy to compare with MPI |

## Related documents

- [Soil Water Index chapter](../../../docs/en/users_guide/swi.md) — `&list_swi`, discharge equations and units, discretization, output, restart
- developer.md §49 (implementation, check against the original sources, verification and the caution on the rain table of the Soil Water Index), §82.2 (the time at which the rainfall intensity is held)

## References

[^ishihara79]: Ishihara, Y. and Kobatake, S. (1979): Runoff model for flood forecasting. *Bull. Disaster Prev. Res. Inst., Kyoto Univ.*, 29(1), No. 260, 27–43. (the serial three-tank model Fig. 8; values identified for five basins Table 1; values by geology Table 5)
[^okada01]: Okada, K., Makihara, Y., Shimpo, A., Nagata, K., Kunitsugu, M. and Saitoh, K. (2001): Soil Water Index (SWI) (in Japanese). *Tenki*, 48(5), 349–356. (JMA's operation; the appendix gives the tank model's structure, computation and constants)
