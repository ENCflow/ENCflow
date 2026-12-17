# test/stencil9 — Isotropy of the 9-point creep and dry-erosion curvature, and reassignment at walls

> English mirror of test/stencil9/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Hillslope creep (`f_creep`) and the curvature κ of dry-slope erosion (`f_splash`) are solved with a 9-point Laplacian
over the 8 neighbours with a diagonal share d (`creep_diagratio`, `spl_diagratio`; default 1/3). This case checks that,
on a hill the grid cannot fully resolve (σ = 2Δ), the difference between a near-axis cell and a diagonal cell at the
same distance from the centre stays below 0.3 % (creep) and 0.5 % (curvature) with 9 points and comes out large in the
5-point (d = 0) control; that the decay of strips 1 and 3 cells wide matches the exact discrete solution including the
reassignment at the walls; and that a well-resolved hill stays close to the analytic solution. The formulas and their use
are in the user's guide, [hillslope creep](../../../docs/en/users_guide/geomorph.md#hillslope-creep-f_creep) and
[choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: the σ = 2Δ hill and the compared cells, the 9-point weights, and the reassignment at the walls of a strip](figs/setup.webp)

**Figure 1** Setup. (a) The central part of the hill the grid cannot resolve (σ = 2Δ). For r² = 25 the cells (5, 0) and
(4, 3) are compared, for r² = 50 the cells (7, 1) and (5, 5) (cell offsets from the centre (41, 41)). Green dotted squares
are the near-axis cells turned by 90° (symmetry check). (b) The weights of the 9-point Laplacian (d = 1/3). (c) A strip one
cell wide. The diagonal share blocked by the wall is moved to the axis edge.

| Configuration | File | Terrain, grid | Process | Time |
|---|---|---|---|---|
| gauss | `param_gauss_c9.txt` | well-resolved Gaussian hill (A = 1 m, σ = 10 m = 10Δ, 101 × 101 cells, centre (51, 51); `f_user_routine = "gaussian_hill"`; the same as test/creep) | creep `creep_d = 1` m²/s, d = 1/3 | dt = 0.1 s, 50 s |
| hill | `param_hill_c5.txt`, `param_hill_c9.txt` | unresolved hill z = 10 + exp(−r²/2σ²) (σ = 2 m = 2Δ, 81 × 81 cells, centre (41, 41); `z_hill2.txt`) | creep `creep_d = 1` m²/s, d = 0 (control) and 1/3 | dt = 0.1 s, 4 s |
| strip | `param_strip1_c9.txt`, `param_strip3_c9.txt` | strips 1 and 3 cells wide and 40 m long (walls all round), z = cos(π(j − 0.5)/40) (`z_strip1.txt`, `z_strip3.txt`) | creep `creep_d = 1` m²/s, d = 1/3 | dt = 0.1 s, 100 s |
| splash | `param_hill_s5.txt`, `param_hill_s9.txt`, `param_hill_lc_s5.txt`, `param_hill_lc_s9.txt` | the same hill as hill | only the raindrop term of dry-slope erosion (`spl_kr = 0.003`, `spl_kt = 0`, `spl_ca = 100` m, zero porosity). ℓ = 0 and 2 m (`spl_lc`), d = 0 (control) and 1/3. Rain of 30 mm/h all infiltrates at Green-Ampt 72 mm/h | dt = 1 s, one update (`morfac = 1000`) |

The landform is updated every step (`dt_geomorph = 0`). The hills, strips and coefficients are kept paired in
`make_terrain.py`, `param_*.txt` and `Check_stencil9.py`, and `make` builds `z_*.txt` with `make_terrain.py`. z is read from
the saved final state (`save_<configuration>/state.dat`, double precision).

## Theory

**9-point Laplacian.** With weight $`(1-d)/\Delta^2`$ on the 4 axis neighbours and $`d/(2\Delta^2)`$ on the 4 diagonal
neighbours, the coefficient of $`\nabla^2`$ is 1 for any $`d`$, and the leading error term is

```math
\nabla_9^2 f = \nabla^2 f + \frac{\Delta^2}{12}\left(f_{xxxx} + 6d\,f_{xxyy} + f_{yyyy}\right) + O(\Delta^4)
```

At $`d = 1/3`$ the bracket becomes $`\nabla^4 f`$ and the leading error no longer depends on the grid direction (isotropic
9-point stencil[^patra06]). d = 0 is the 5-point stencil. In creep cells next to a wall (outside the domain, sea cells), the
diagonal share blocked by the wall is moved to the axis edge crossing the same face. Without this, the diffusivity along a
strip one cell wide is $`1-d`$ times, and along a strip three cells wide on average $`(2(1-d/2)+1)/3`$ times, the true
value (0.667 and 0.889 for d = 1/3).

**Analytic solution for the hill.** The Gaussian hill of creep $`\partial z/\partial t = D\nabla^2 z`$ is

```math
z - z_b = A\,\frac{\sigma^2}{s^2}\exp\left(-\frac{r^2}{2s^2}\right),
\qquad
s^2 = \sigma^2 + 2Dt
```

(infinite domain; for gauss $`z_b = 0`$ and $`s^2`$ = 200 m², for hill $`z_b`$ = 10 m and $`s^2`$ = 12 m²).

**Reading the curvature.** With the rill term off, one update with the raindrop term $`E = P\,k_r(1 + c_a\kappa)`$ gives the
erosion depth $`\Delta z = P\,k_r\,\Delta t_{geo}(1 + c_a\kappa)`$. From the ratio to the erosion depth $`\Delta z_f`$ of the
flat cell (11, 11) far from the hill ($`\kappa = 0`$), $`\kappa = (\Delta z/\Delta z_f - 1)/c_a`$ is read and compared with
the Laplacian of the smoothed hill:

```math
\kappa_{ref}(r) = A\,\frac{\sigma^2}{s_e^2}\exp\left(-\frac{r^2}{2s_e^2}\right)\left(\frac{r^2}{s_e^4} - \frac{2}{s_e^2}\right),
\qquad
s_e^2 = \sigma^2 + \ell^2
```

The compared r² = 25 and 50 both lie on the concave side ($`r^2 > 2s_e^2`$), so the cut-off in $`\kappa = \max(\nabla^2 z, 0)`$
has no effect.

**Grid-direction difference.** From the values v ($`z - z_b`$ or $`\kappa`$) at a near-axis cell a and a diagonal cell b at
the same distance r from the centre, $`\delta = (v_b - v_a)/v_{ref}(r^2)`$ is formed. It is 0 if the scheme is isotropic.

**Exact discrete solution for the strips.** In a strip closed by walls, $`z_0 = \cos(\pi(j-0.5)/40)`$ is an eigenvector of
the 3-point one-dimensional Laplacian with no-flux ends, with eigenvalue $`\lambda = 2D(1-\cos(\pi/40))/\Delta^2`$. One
forward-Euler step multiplies the amplitude by $`1 - \lambda\Delta t`$, so after N = 1000 steps (100 s) the amplitude ratio is
$`(1-\lambda\Delta t)^{N}`$ = 0.539709964 in every cell. This holds only if the diffusivity along the strip is exactly D.

| Symbol | Meaning | Unit |
|---|---|---|
| $`d`$ | diagonal share (`creep_diagratio`, `spl_diagratio`) | − |
| $`\Delta`$ | grid spacing (1 m) | m |
| $`D`$ | creep diffusivity (`creep_d`) | m²/s |
| $`A,\ \sigma,\ z_b`$ | height, width and base level of the hill | m |
| $`r`$ | distance from the centre of the hill | m |
| $`P,\ k_r,\ c_a`$ | rainfall intensity, raindrop coefficient (`spl_kr`), concave amplification length (`spl_ca`) | m/s, −, m |
| $`\kappa,\ \ell`$ | curvature, correlation length (`spl_lc`) | 1/m, m |
| $`\Delta t,\ \Delta t_{geo}`$ | time step, time of one landform update (dt × morfac) | s |
| $`\lambda`$ | discrete eigenvalue of the cosine mode of a strip | 1/s |

## Pass criteria

After running the 9 configurations, ./Run.sh calls `Check_stencil9.py` and exits with 0 if everything passes.

1. **gauss**: $`\lvert z - z_{ana} \rvert < 5\times10^{-3}`$ m in every cell (the same tolerance as test/creep)
2. **hill (creep)**: for 9 points, $`\lvert\delta\rvert < 0.3`$ % at both r² = 25 and 50, and the difference between the
   near-axis cell and the cell turned by 90°, divided by $`\lvert v_{ref} \rvert`$, $`< 10^{-9}`$ (symmetry). For the 5-point
   control, $`\lvert\delta\rvert > 1`$ % at r² = 50 (the detector works; r² = 25 is only printed)
3. **strip**: $`\lvert z/z_0 - (1-\lambda\Delta t)^N \rvert / (1-\lambda\Delta t)^N < 10^{-9}`$ in every cell with
   $`\lvert z_0 \rvert > 10^{-3}`$ (both widths 1 and 3)
4. **splash (curvature)**: for 9 points, $`\lvert\delta\rvert < 0.5`$ % at both r² = 25 and 50 for each of ℓ = 0 and 2 m,
   and the symmetry difference $`< 10^{-9}`$. For the 5-point control, $`\lvert\delta\rvert > 2`$ % at r² = 25 (r² = 50 is
   only printed)

There is no comparison with a reference (Compare_ref.sh).

## Results

![Results: grid-direction differences (5-point and 9-point), decay of the strips, error of the well-resolved hill](figs/stencil9.webp)

**Figure 2** (a) Grid-direction difference δ of the 5-point control. Dashed lines are the lower bounds of the detector;
hatched bars are values not judged. (b) δ of the 9-point stencil and the tolerance (grey). (c) The cosine mode of the strips
after 100 s (open circles: computed; black line: exact discrete solution; dashed and dotted: without reassignment).
(d) Difference from the analytic solution of the well-resolved hill for every cell, against the distance from the centre
(grey: tolerance < 5e-3 m).

| Quantity | 5-point (d = 0) | 9-point (d = 1/3) | Check |
|---|---:|---:|---|
| creep δ (r² = 25) | −0.492 % (printed only) | −0.012 % | 9-point PASS |
| creep δ (r² = 50) | −1.921 % | −0.032 % | 5-point and 9-point PASS |
| δ of curvature ℓ = 0 (r² = 25) | −8.415 % | −0.266 % | 5-point and 9-point PASS |
| δ of curvature ℓ = 0 (r² = 50) | −14.709 % (printed only) | +0.259 % | 9-point PASS |
| δ of curvature ℓ = 2 m (r² = 25) | +3.269 % | +0.128 % | 5-point and 9-point PASS |
| δ of curvature ℓ = 2 m (r² = 50) | −0.173 % (printed only) | −0.031 % | 9-point PASS |
| symmetry difference of the 9-point stencil | − | 0.0 (all 6) | PASS |
| relative difference of the strip amplitude ratio from the exact discrete solution (width 1 / width 3) | − | 6.2e-15 / 2.5e-14 | PASS |
| largest difference of the well-resolved hill from the analytic solution | − | 7.544e-4 m | PASS |

- The 9-point stencil nearly removes the grid-direction bias. For curvature (ℓ = 0, r² = 25) −8.42 % becomes −0.27 %, and
  for creep (r² = 50) −1.92 % becomes −0.03 %.
- What becomes isotropic is the direction of the error, not its size. In hill with 9 points, the near-axis and diagonal
  cells are both lower than the analytic value, by 0.42–0.43 % (r² = 25) and 0.72–0.75 % (r² = 50) (with 5 points at
  r² = 25: near-axis +0.10 %, diagonal −0.39 %; derived values).
- The largest difference of the well-resolved hill, 7.544e-4 m, is in the cell (1, 51) next to the wall (r = 50 m). The
  analytic solution is for an infinite domain, while the walls keep the volume (the volume in the domain stays at the
  initial 628.318 m³; the sum of the analytic solution inside the domain is 627.873 m³). The largest difference in the
  interior r ≤ 30 m is +1.671e-4 m at the centre (derived values). developer.md §96 records a centre error of +6.3e-5 m and
  a largest difference over all cells of 7.6e-4 m for 5 points (Run.sh does not run gauss with 5 points); at the centre the
  9-point error is larger.
- The strip amplitude ratio is 0.539709963603 in every cell and matches the exact discrete solution to round-off. Without
  the reassignment it would be 0.663 (width 1) and 0.578 (width 3) (derived values), which shows that the diffusivity next
  to the walls equals that of the interior.
- The difference of the 5-point control changes in size and sign with position. For creep at r² = 25 it is −0.49 %, short
  of the 1 % lower bound of the detector, and for curvature ℓ = 2 m at r² = 50 it is −0.17 %. The control is therefore
  judged only at the radius where the difference is large.
- developer.md §96 records that with `-Og -fcheck=all` on MPI np = 2 the 9 configurations ran without runtime errors and
  passed the check, and that the release state.dat of MPI np = 1, 2 and 4 was byte-identical to the serial run for all 9
  configurations (records outside Run.sh).

## Limitations

- The grid-direction difference is looked at only on one hill (σ = 2Δ) at two radii. Isotropy at other wavelengths rests on
  the analytic values in the user's guide, [choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md) (for
  d = 1/3, the decay rates at 45° and 0° differ by +0.05 % at wavelength 8Δ and by +0.89 % at 4Δ).
- Values of d other than 0 and 1/3 (for example 0.586) are not run.
- The curvature check is a single update with only the raindrop term; the grid direction of the slope S of the rill term
  (steepest descent over 8 neighbours) is not examined.
- The curvature Laplacian does not reassign neighbours blocked by walls; their contribution is set to 0. The reassignment
  check on strips covers creep only, and the curvature next to walls shows up in the edge columns of
  [test/splashsat](../../splashsat/en/README.md) (3.0 % below the analytic value).
- The tolerance of 5e-3 m for the well-resolved hill leaves a margin of about 7 times the actual largest difference,
  7.544e-4 m.
- MPI (./Run_MPI.sh) runs the 9 configurations on N ranks after Run.sh and applies the same check and a byte comparison
  with the serial `save_*_serial/state.dat`. For a configuration without a serial save, the comparison is skipped with a WARNING.

## How to run

```bash
make              # links to the executables and z_*.txt (make_terrain.py)
./Run.sh          # 9 configurations → Check_stencil9.py (about 2 s elapsed)
./Run_MPI.sh 2    # after Run.sh: the check on MPI and a byte comparison with the serial state.dat
python3 Fig.py    # figs/setup.webp, stencil9.webp (argument en: English version in en/figs/)
```

`Check_stencil9.py` decides pass/fail, and ./Run.sh exits with 0 when everything passes. The arguments `gauss`, `hill`,
`strip` and `splash` check only part of it. At the end, Run.sh copies `save_<configuration>/` to
`save_<configuration>_serial/` (for the comparison in Run_MPI.sh). Fig.py reads `z_*.txt` and
`save_<configuration>/state.dat`, so run it after ./Run.sh.

| File | Contents |
|---|---|
| `make_terrain.py` | builds `z_hill2.txt`, `z_strip1.txt`, `z_strip3.txt` (run by `make`) |
| `param_*.txt` | the 9 configurations (`_c5`, `_s5`, `_lc_s5` are the 5-point controls) |
| `Run.sh` / `Run_MPI.sh` | run and check |
| `Check_stencil9.py` | criteria 1–4 |
| `Fig.py` | draws Figures 1 and 2 |
| `save_<configuration>/` | final state `state.dat` (`_serial` are the copies made by Run.sh) |
| `result_<configuration>/` | terrain and other output and `Log.txt` |
| `Screen.log` | screen output of the 9 configurations |

## Related documents

- [Landform change: hillslope creep](../../../docs/en/users_guide/geomorph.md#hillslope-creep-f_creep) (`creep_diagratio`),
  [dry-slope erosion](../../../docs/en/users_guide/geomorph.md#dry-slope-erosion-f_splash) (`spl_diagratio`),
  [explanation §2](../../../docs/en/users_guide/sediment.md#2-hillslope-creep-f_creep),
  [choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md)
- developer.md §96 (design, implementation and verification records of the 9-point stencils), §16.6 (the rule of the
  reassignment at walls) (in Japanese)
- [test/creep](../../creep/en/README.md) (analytic solution of creep), [test/splashsat](../../splashsat/en/README.md)
  (curvature next to walls), [test/splashlc](../../splashlc/en/README.md) (curvature correlation length)

## References

[^patra06]: Patra, M. and Karttunen, M. (2006): Stencils with isotropic discretization error for differential operators. *Numer. Methods Partial Differ. Equ.*, 22(4), 936–953. doi:10.1002/num.20129 (stencils whose lowest-order discretisation error is isotropic; checked against the bibliographic record and abstract. That the ENC partition rule gives d = 1/3 follows from the modified equation in developer.md §96)
