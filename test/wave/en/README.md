# test/wave — a water mound spreading over still water (minimal shallow-water example and baseline regression case)

> English mirror of test/wave/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In a flat, frictionless square tank closed by walls, a mound of water raised in the middle of still water collapses
and spreads, and the screen output (`Log.txt`) is compared with the reference as a regression test. No terrain,
boundary condition, rain or friction is used; only the pressure and advection terms of the shallow water equations
and the eight-direction exchange of the ENC grid act, so any change to the numerical scheme shows up directly in the
results. [Tutorial 1](../../../tutorials/wave/en/README.md) uses this case as its material and explains how to run
it, how to read the screen output, the structure of the parameter file, and what the fine oscillation at the wave
front is.

There is no comparison with an analytical solution. As physical yardsticks, the water volume of the closed tank (mean
depth 1.02101897412350 m) stays the same in all 15 printed digits at every time, and the wave front travels at
1.02 times the long-wave speed of the still water, 3.13 m/s (3.19 m/s). The water levels in the 0° and 45°
directions from the centre differ by up to 2.7 cm, at the fine oscillation behind the front.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, section along the middle row, the eight directions of a cell](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The four sides of the 100 m square tank are impermeable walls. A mound of water of
radius 15 m stands in the middle. The dashed line is the middle row where Figure 2 takes its section. (b) Section
along the middle row (t = 0). A cosine-shaped mound 1 m high sits on still water 1 m deep. (c) The eight edges of one
cell of the ENC grid. Water is exchanged with the four neighbours sharing a side and the four sharing a corner.

| Item | Value |
|---|---|
| Domain | 100 m × 100 m (385 × 385 cells, Δx = Δy = 0.26 m) |
| Terrain and roughness | flat (z = 0), Manning roughness n = 0 (no friction) |
| Boundaries | default impermeable walls on all four sides (`&list_bound` is empty) |
| Initial state | still water h₀ = 1 m with a cosine-shaped mound 1 m high and 15 m in radius (`f_user_routine = "wave_hump"`); velocity 0 |
| Time step | dt = 0.05 s. The Courant number is only displayed; the run does not stop when it exceeds 1 (`f_check_cfl = 0`) |
| Duration | 8 s |
| Output | screen (`Log.txt`) every 0.5 s, water level E and depth H every 1 s. S is printed with all digits and the Q_max column is shown |
| `&list_enc` | gravity correction, excess-outflow reduction and the edge-depth cap (`f_hcap_upwind`) 0, `p_diagratio = 0.578`, threshold of the adaptive Runge–Kutta 1.2 |

The values written in `&list_enc` differ from the defaults (gravity correction 2, outflow reduction 1,
`f_hcap_upwind = 1`, `p_diagratio` = 2/(2+√2) ≈ 0.586, threshold 1.5). Written values stay put when a default
changes, but items not written (such as the advection scheme `f_advection_scheme` = 3) follow the defaults, so a
change of those defaults also changes the comparison with the reference. `p_adv_upwind_index = 1.0` is a coefficient
of scheme 1 only and has no effect in this case.

| Configuration | Difference | How it is run |
|---|---|---|
| `param.txt` | baseline configuration | `./Run.sh`; compared with the reference |
| `param_cap.txt` | changes `f_dry_head_cap` from the default 4 to 1 (results in `result_cap/`) | by hand |
| `en/param.txt` | `param.txt` with its comments translated into English (same values) | by hand |

## Theory

**Equations solved.** In a flat, frictionless tank, what remains of the shallow water equations is the continuity
equation and an equation of motion with only the advection and pressure terms
([primer on the shallow water equations](../../../docs/en/users_guide/shallow_water.md) §2).

```math
\frac{\partial h}{\partial t} + \nabla\cdot(h\mathbf{u}) = 0,
\qquad
\frac{\partial \mathbf{u}}{\partial t} + (\mathbf{u}\cdot\nabla)\,\mathbf{u} = -\,g\,\nabla h
```

**Initial mound.** With $`r`$ the distance from the centre of the tank (50 m, 50 m), a cosine-shaped mound is put on
the still water.

```math
h(r, 0) = h_0 + \eta_0(r),
\qquad
\eta_0(r) = \frac{a}{2}\left(1 + \cos\frac{\pi r}{R}\right) \quad (r < R),
\qquad
\eta_0(r) = 0 \quad (r \ge R)
```

**Conservation of the water volume.** The tank is closed by walls, so the water volume does not change. The S on the
screen (mean depth over all cells) stays at the still water plus the volume of the mound.

```math
S = h_0 + \frac{1}{L^2}\int_0^R \eta_0(r)\,2\pi r\,dr
  = h_0 + \frac{a R^2}{L^2}\left(\frac{\pi}{2} - \frac{2}{\pi}\right)
  = 1.021019\ \mathrm{m}
```

The screen value of 1.02101897412350 m is this integral taken as a sum over cells, and it agrees to 8 digits.

**Wave speed.** Small waves travel at the long-wave speed of the still water [^stoker57].

```math
c_0 = \sqrt{g\,h_0} = 3.13\ \mathrm{m/s}
```

The mound in this test is as high as the water is deep, so the wave is nonlinear. Behind the front the water level is
higher and the water is moving, so the front steepens as it goes and travels a little faster than $`c_0`$. No
analytical solution is compared; $`c_0`$ serves as the yardstick.

**Courant number.** The Cn_max on the screen is the largest $`(\lvert V \rvert + \sqrt{g h})\,\Delta t / \Delta x`$
over the cells ([Courant number and how to choose the time step](../../../docs/en/users_guide/courant.md)). At t = 0
the velocity is 0 and the depth 2 m, so it is $`\sqrt{19.6} \times 0.05 / 0.2597 = 0.852`$.

**Isotropy.** The ENC grid exchanges water with the four neighbours sharing a side and the four sharing a corner
[^tada26]. Whether the concentric wave spreads in the same way in every direction is seen from the water levels in the
0° (east) and 45° (north-east) directions from the centre.

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`\mathbf{u}`$ | depth and velocity | m, m/s |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`h_0`$ | depth of the still water (1) | m |
| $`a`$, $`R`$ | height (1) and radius (15) of the mound | m |
| $`r`$ | distance from the centre of the tank | m |
| $`\eta_0`$ | initial height of the water level above the still water | m |
| $`L`$ | side length of the tank (100) | m |
| $`S`$ | mean depth over all cells (the S on the screen) | m |
| $`c_0`$ | long-wave speed of the still water | m/s |
| $`V`$ | speed (magnitude of the velocity) | m/s |
| $`\Delta x`$, $`\Delta t`$ | grid spacing (100/385) and time step (0.05) | m, s |
| $`r_f`$ | radius of the wave front (the outermost point on the middle row where the level exceeds the still water + 1 cm; mean of both sides) | m |

## Pass criteria

`./Run.sh` runs `./encflow param.txt` through the shared [Run_case.sh](../../Scripts/Run_case.sh) and compares
`result/Log.txt` with `reference/Log.txt` using [Compare_ref.sh](../../Scripts/Compare_ref.sh). There is no check
against an analytical solution.

**1. Same configuration.** `param.txt` must match `reference/param.txt` apart from comments (from `!` to the end of
the line) and white space. Otherwise the comparison is skipped as not comparable (SKIP, exit code 2).

**2. Log.txt matches.** A byte-identical file passes (identical). Otherwise the number of lines and the number of
tokens on each line must agree, and every token, including column 4 (Runge, the fraction of steps using the adaptive
Runge–Kutta), must satisfy the following. For a numeric token (a trailing % removed), the difference $`n_q`$, counted
in units $`q`$ of one last printed digit (the finer of the two values), must be 0 (`ULP=0`: agreement in every printed
digit). A text token (a time such as `0:00:00.50`) must be the same string.

```math
n_q = \left\lfloor \frac{\lvert a - b \rvert}{q} + 0.5 \right\rfloor = 0
```

$`a`$ and $`b`$ are the reference and the present values. For example, S is printed with 14 decimals, so
$`q = 10^{-14}`$; Cn_max has 4 decimals, so $`q = 10^{-4}`$.

**MPI.** `./Run_MPI.sh N` runs on N ranks and compares with the same reference by the same rule (`ULP=0`, all
columns). No script judges `param_cap.txt`. If a hand-run `result_cap/Log.txt` exists, `Fig.py` counts its
differences from the reference by the same rule and overlays them in Figure 4 (f).

## Results

![Results: water level along the middle row, and the difference between directions](figs/profile.webp)

**Figure 2** (a) Water level along the middle row (y = 50 m). The mound collapses into an outgoing ring wave; the
centre drops 0.28 m below the still water at t = 4 s and recovers to 0.94 m by t = 8 s. (b) Water level at t = 8 s
from the centre towards the east (0°) and the north-east (45°). The dotted line is the position reached from the
initial front at the long-wave speed of the still water.

![Results: distribution of the water level and the largest depth over the period](figs/map.webp)

**Figure 3** (a)(b) Distribution of the water level (t = 2 and 8 s). (c) Largest depth over the period (H9999).

![Results: radius of the wave front, screen output, difference from the reference](figs/log.webp)

**Figure 4** (a) Radius of the wave front $`r_f`$ and $`r_f(0) + c_0 t`$. (b)–(e) Time series of the screen output and
the reference. (f) The differences of check 2 (largest per column, Runge included). The grey band is the tolerance
(no difference).

| Quantity | Value |
|---|---|
| Check | `result/Log.txt` is byte-identical to the reference (identical); pass |
| Mean depth S | 1.02101897412350 m, the same on all 17 lines |
| Radius of the wave front $`r_f`$ | 14.03 m (t = 0) → 38.96 m (t = 8 s) |
| Speed of the wave front (t = 1–8 s) | 3.19 m/s (1.02 times $`c_0`$ = 3.13 m/s) |
| h_max | 2.0000 m (t = 0) → minimum 1.1997 m (t = 6.5 s) → 1.2094 m (t = 8 s) |
| Largest V_max | 1.0805 m/s (t = 2 s) |
| Largest Cn_max | 0.8929 (t = 1.5 s) |
| Water level at the centre | 0.7194 m (t = 4 s), 0.6596 m at the lowest of the 1 s outputs (t = 5 s), 0.9445 m (t = 8 s) |
| Wave crest at t = 8 s | 0°: 1.2019 m (r = 37.40 m), 45°: 1.1976 m (r = 37.47 m) |
| ex_flux | 0 at all times |
| Runge | 0 % → 35.0 % (t = 8 s) |

- The water volume does not change in the 15 printed digits. The conservation of the closed tank holds in the
  discrete equations too.
- The wave front travels at 1.02 times $`c_0`$ (Figure 4 (a)). The dotted line at t = 8 s is at 39.1 m and nearly
  coincides with the computed 38.96 m.
- In the 0° and 45° directions the front is at 38.96 m and 38.94 m and the crest is 1.2019 m and 1.1976 m, so the
  wave is nearly concentric. The phase of the fine oscillation behind the front, however, shifts between the
  directions, and the water levels differ by up to 2.7 cm at r = 35.6 m (Figure 2 (b)).
- This oscillation is numerical dispersion at the scale of the grid and shrinks when the grid is refined (the
  supplement of the tutorial). In the distribution of the water level (Figure 3 (b)) it appears as thin stripes on the
  outer edge of the ring.
- The largest depth over the period is the initial depth inside the initial mound (2 m at the centre), around 1.2 m
  where the wave has passed, and stays 1 m in the four corners the wave does not reach.
- The `Log.txt` and output files of a hand-run `param_cap.txt` (`f_dry_head_cap = 1`) are byte-identical to the
  results of `param.txt`. In a flat tank wet everywhere, neither cap acts (developer.md §68.16).

## Limitations

- This test is not compared with an analytical solution. The check is only agreement with the reference; whether the
  reference is sound is decided by a person looking at the yardsticks above (conservation of the volume, the speed of
  the front, isotropy). The reference is updated (`./Run.sh -u`) by a person only after that check (the absolute rules
  of CLAUDE.md).
- The equations are hydrostatic shallow water equations, so the front of a wave as high as the water is deep turns
  towards a bore. The dispersion of real water waves (the front flattening and splitting into a wave train) is not
  represented. The non-hydrostatic correction is checked in the supplement of the tutorial and in
  [test/nhbore](../../nhbore/en/README.md), the dispersion relation in [test/nhwave](../../nhwave/en/README.md).
- Terrain, friction, wet–dry boundaries, boundary conditions and rain are not used. The speed of a bore is checked in
  [test/dambreak](../../dambreak/en/README.md), friction in [test/uniflow](../../uniflow/en/README.md).
- With dt = 0.05 s, Cn_max is 0.89, which leaves little margin. A coarser time step makes the oscillation at the front
  larger (Step 1 of the tutorial, "Coarsening the time step").

## How to run

Run everything directly in `test/wave` (do not move into `en/` even when reading the English version). To use the
input with English comments, give `./encflow en/param.txt`; this does not replace the regression test against the
reference. The output directory (`result/`) is the same as for the master copy, so use a separate working copy if you
want to keep and compare the results separately.

```
make
./Run.sh                  # serial; compares Log.txt with the reference (about 35 s)
./Run_MPI.sh 2            # MPI (N ranks, default 2); compares with the same reference
./encflow param_cap.txt   # check of f_dry_head_cap = 1 (result_cap/; run by hand)
python3 Fig.py            # draws Figures 1-4 into figs/ (python3 Fig.py en draws the English ones into en/figs/)
```

It is compared with the reference. `Compare_ref.sh` decides pass or fail (`ULP=0`, all columns).

| File | Contents |
|---|---|
| `param.txt` | baseline configuration (has a reference) |
| `param_cap.txt` | configuration with `f_dry_head_cap = 1` (results in `result_cap/`) |
| `en/param.txt` | English translation of the comments of `param.txt` (same values). The regression test uses the master `param.txt` |
| `Run.sh`, `Run_MPI.sh` | run and comparison with the reference (`ULP=0`, all columns) |
| `reference/` | the reference `Log.txt` and `param.txt` (`env/` records the environment that made them) |
| `Plot_wave.plt` | shows the water level, largest depth and velocity in turn with gnuplot (interactive) |
| `Fig.py` | Figures 1–4 |
| `result/` | results (water level E and depth H every 1 s, `Log.txt`) |

## Related documents

- [Tutorial 1: wave](../../../tutorials/wave/en/README.md) — the tutorial built on this case: how to run, the screen
  output, coarse and fine time steps, the adaptive Runge–Kutta, transmissive boundaries, oblique walls, and what the
  oscillation at the front is
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — the items of `&list_enc` and their defaults
- [The shallow water equations and the dynamic, diffusion and kinematic waves](../../../docs/en/users_guide/shallow_water.md)
  — the equations solved
- [Courant number and how to choose the time step](../../../docs/en/users_guide/courant.md) — how to read Cn_max
- developer.md §68.16 (`f_dry_head_cap`)
- [test/dambreak](../../dambreak/en/README.md), [test/nhwave](../../nhwave/en/README.md),
  [test/stg](../../stg/en/README.md)

## References

[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (the speed of long waves in shallow water)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the passage-width allocation)
