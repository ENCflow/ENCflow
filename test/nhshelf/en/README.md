# test/nhshelf — Soliton fission of a solitary wave climbing onto a shelf (check of the bottom-slope terms)

> English mirror of test/nhshelf/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check sends a solitary wave ($`a/H = 0.1`$) from a flat part of depth 1 m up a 1:20 slope onto a shelf of depth
0.5 m and confirms, with the non-hydrostatic correction (bottom-slope terms on), that the wave splits into several waves
on the shelf. It compares the number and heights of the waves on the shelf with the prediction of KdV soliton fission,
side by side with runs without the bottom-slope terms, hydrostatic, and with the upwind edge depth. The judgement of `./Run.sh` is a regression that
compares `Log.txt` with the reference. The method is described in
[Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) (bottom-slope terms in section 7).

In the regression configuration (edge depth = two-sided mean, `f_hcap_upwind = 0`) the wave splits into three crests on
the shelf, and the leading crest grows to 0.204 m at 120 s (18 % above the KdV prediction of 0.172 m, and still growing).
The second and third crests are close to the KdV prediction. In comparison runs that change only the edge depth to the
mean capped by the upwind depth (the default 1) or to the upwind depth itself (2), the leading crest keeps decreasing from
0.156 and 0.138 m at 40 s to 0.117 and 0.086 m at 120 s. The bottom-slope terms change the leading crest by −5.8 %. The
hydrostatic run becomes a bore.

## Setup

![Setup: plan, longitudinal section, the grid and the wave width](figs/setup.png)

**Figure 1** Setup. (a) Plan (y stretched 10 times). A closed channel with walls on all four sides; the slope at
x = 120–130 m climbs from a depth of 1 m onto a shelf of 0.5 m. P1–P3 are the record points. (b) Longitudinal section, with
the formulas of the initial solitary wave. (c) The grid and the wave width: the incident solitary wave and the KdV leading
wave on the shelf, drawn as steps of cell values. The half width at half maximum of the leading wave is 0.87 m, only
3.5 cells.

| Item | Value |
|---|---|
| Domain | 400 m × 8 m (1600 × 32 cells, Δx = Δy = 0.25 m = H₁/4) |
| Terrain | flat part of depth H₁ = 1 m for x < 120 m, 1:20 slope at x = 120–130 m, shelf of depth H₂ = 0.5 m for x > 130 m (user routine `shelf_slope`); no friction |
| Boundaries | walls on all four sides |
| Initial state | solitary wave a = 0.1 m (a/H₁ = 0.1), crest at x₀ = 50 m (user routine `wave_solitary`) |
| Non-hydrostatic | one-layer non-hydrostatic correction, bottom-slope terms (`f_nh_slope = 1`), CG (`nh_tol = 1e-6`) |
| Edge depth | two-sided mean (`f_hcap_upwind = 0`); the hydrostatic `param_h.txt` uses the upwind depth (2) |
| Time step | Δt = 0.02 s, adaptive Runge–Kutta |
| Duration | 120 s (the leading wave travels about 240 m on the shelf) |
| Record points | x = 110 m (P1, before the slope), 200 m (P2) and 300 m (P3) on the centre row; every 0.02 s |
| Output | `Log.txt` every 1 s, depth maps every 10 s |

There are three configurations and two comparison runs. `./Run.sh` runs only `param.txt`. The two non-hydrostatic params
use the two-sided mean for the edge depth (`f_hcap_upwind = 0`), so that numerical diffusion does not trim the narrow
waves that grow by dispersion. The hydrostatic `param_h.txt` uses the upwind depth (2) so that the wave on the shelf
becomes a bore.

| Configuration | Difference | Judgement |
|---|---|---|
| `param.txt` | non-hydrostatic, bottom-slope terms on | `Log.txt` compared with the reference |
| `param_v1.txt` | non-hydrostatic, no bottom-slope terms (`f_nh_slope = 0`) | none (figures and table) |
| `param_h.txt` | hydrostatic (`f_nonhydrostatic = 0`), edge depth = upwind depth (`f_hcap_upwind = 2`) | none (figures and table) |
| upwind-depth runs (`result_hc1/`, `result_hc2/`) | `param.txt` with `f_hcap_upwind` set to 1 (the default) and 2; no param files are kept (made in How to run) | none (figures and table) |

## Theory

**Solitary wave.** The initial surface and velocity are the classical solitary wave over depth $`H_1`$[^dd91].

```math
\eta = a\,\mathrm{sech}^2\bigl(k\,(x - x_0)\bigr),
\qquad
k = \sqrt{\frac{3a}{4H_1^3}},
\qquad
u = \frac{c\,\eta}{H_1 + \eta},
\qquad
c = \sqrt{g\,(H_1 + a)}
```

**Height of the wave passed onto the shelf.** When the slope is gentle compared with the wave length, the energy flux of
the long wave is kept and the wave height is proportional to the depth to the power $`-1/4`$ (Green's law[^dd91]).

```math
a_2 = a\left(\frac{H_1}{H_2}\right)^{1/4} = 0.119\ \mathrm{m}
```

**KdV soliton fission.** Over the shelf depth $`H_2`$, the wave that has passed over is too wide for its height $`a_2`$ to
stay a single solitary wave. In the KdV equation, the number and heights of the solitary waves born from an initial
shape $`a_2\,\mathrm{sech}^2(x/\ell)`$ follow from the eigenvalue problem of the sech² potential[^dj89]. The width
$`\ell`$ on the shelf is the incident width $`1/k`$ shortened by the speed ratio $`\sqrt{H_2/H_1}`$. With this, the
eigenvalue exponent $`s`$ and the height of the $`n`$-th solitary wave are (derived for this README)

```math
s\,(s + 1) = 2\,\frac{a_2}{a}\left(\frac{H_1}{H_2}\right)^{2} = 2\left(\frac{H_1}{H_2}\right)^{9/4},
\qquad
a_n = a\left(\frac{H_2}{H_1}\right)^{2}(s - n + 1)^2,
\quad
n = 1, \dots, \lceil s \rceil
```

Here $`s = 2.62`$: three solitary waves of heights 0.172, 0.066 and 0.010 m. The leading wave grows as it travels over the
shelf and approaches this height as time goes on. If the incident wave is a solitary wave of the same KdV equation, $`s`$
and $`a_n`$ do not depend on the dispersion coefficient, so they apply with the same values to the one-layer model, whose
dispersion is weaker (users guide, section 1).

**Bottom-slope terms.** The difference is whether terms proportional to the bed slope are added to the pressure equation
of the one-layer non-hydrostatic correction (`f_nh_slope`;
[Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md), section 7). They act only on the slope and
vanish on the flat part and on the shelf.

**Hydrostatic.** Without dispersion, the front of the wave that climbs onto the shelf steepens and becomes a bore. It does
not become a train of solitary waves.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta`$ | surface height (above still water) | m |
| $`a`$ | height of the incident solitary wave (0.1) | m |
| $`H_1`$, $`H_2`$ | depth of the flat part and of the shelf (1, 0.5) | m |
| $`x_0`$ | initial crest (50) | m |
| $`k`$ | inverse width of the solitary wave | 1/m |
| $`c`$, $`u`$ | speed of the solitary wave and velocity | m/s |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`a_2`$ | height passed onto the shelf by Green's law | m |
| $`\ell`$ | width of the wave on the shelf | m |
| $`s`$ | eigenvalue exponent | — |
| $`a_n`$ | height of the $`n`$-th KdV solitary wave | m |

## Pass criteria

`Run.sh` compares each number of `result/Log.txt` with the number at the same position of `reference/Log.txt`. $`y`$ is the
computed value, $`y_{\mathrm{ref}}`$ the reference value, and $`q`$ the last printed digit of that number (the finer of the
two prints; $`10^{-14}`$ m for S, $`10^{-4}`$ m for h_max, and so on). The check passes when every number except column 4,
Runge (the share of edges recomputed by the adaptive Runge–Kutta; excluded because it is sensitive to its threshold),
satisfies the inequality below, and the non-numeric items such as the time and the numbers of rows and columns agree. No
relative tolerance is used (RTOL = 0).

```math
\mathrm{round}\!\left(\frac{|y - y_{\mathrm{ref}}|}{q}\right) \le 1
```

When `param.txt` differs from `reference/param.txt`, the script stops as "cannot compare". `Run_MPI.sh N` compares an
N-rank run (default 2) with the same serial reference under the same rule. The values of the Theory section (number and
heights of the waves on the shelf) and the comparison runs are not part of the judgement.

## Results

![Results: surface profiles, surface on the shelf, height of the leading crest, surface at P1](figs/fission.png)

**Figure 2** (a) Surface $`\eta/a`$ along the centre row for `param.txt`, shifted down by 1.25 every 20 s. The yellow band
is the slope. (b) Surface on the shelf at t = 120 s. The dashed lines are the heights of the KdV solitary waves.
(c) Height of the leading crest (the easternmost maximum), plotted against its position every 10 s. (d) Surface at P1
(before the slope). The reflection from the slope follows the incident wave, and the reflection returned from the west
wall passes again at about 100 s.

| Configuration | Crests on the shelf | Leading crest (m) | 2nd (m) | 3rd (m) | Largest leading crest (m) | Reflection at P1 (m) |
|---|---:|---:|---:|---:|---|---:|
| non-hydrostatic, slope terms on (`param.txt`) | 3 | 0.2037 | 0.0647 | 0.0122 | 0.204 (120 s) | 0.0056 |
| non-hydrostatic, no slope terms (`param_v1.txt`) | 4 | 0.2163 | 0.0635 | 0.0113 | 0.216 (120 s) | 0.0057 |
| hydrostatic (`param_h.txt`) | 1 | 0.0572 | — | — | 0.115 (20 s) | 0.0048 |
| non-hydrostatic, capped by the upwind depth (`result_hc1/`) | 3 | 0.1171 | 0.0480 | 0.0124 | 0.156 (40 s) | 0.0056 |
| non-hydrostatic, upwind depth (`result_hc2/`) | 3 | 0.0861 | 0.0445 | 0.0125 | 0.138 (40 s) | 0.0055 |
| KdV soliton fission (theory) | 3 | 0.172 | 0.066 | 0.010 | — | — |

The crests are counted at t = 120 s along the centre row as maxima with $`\eta > 0.01`$ m on the shelf (x > 135 m); maxima
within 2 m are merged into the higher one (as in `Fission.py`). The reflection at P1 is the largest surface over 22–40 s.

- In the regression configuration (two-sided mean), the leading crest keeps growing to 0.204 m (still growing at 120 s).
  The second and third crests (0.065 and 0.012 m) are close to the KdV prediction (0.066 and 0.010 m), and the leading
  crest exceeds the prediction by 18 %. KdV is a weakly nonlinear approximation, and $`\eta/H_2`$ on the shelf is not
  small (0.2–0.4).
- With the edge depth capped by the upwind depth (the default 1), the leading crest rises to 0.156 m (40 s) after passing
  the slope and then keeps decreasing on the shelf, to 0.117 m at 120 s. With the upwind depth itself (2) it decreases
  from 0.138 m (40 s) to 0.086 m, below the incident height of 0.1 m. Both go in the opposite direction to the KdV
  prediction (growth toward 0.172 m).
- The three runs differ only in the edge depth. The upwind depth (2) makes the mass flux of the continuity equation
  first-order upwind, and the cap (1) makes it upwind only on edges where the two-sided mean exceeds the upwind depth
  (edges whose upwind side is shallower). Their numerical diffusion is likely what trims the narrow leading wave (half
  width at half maximum 3.5 cells).
- The bottom-slope terms change the leading crest by −5.8 % (0.2037 against 0.2163 m) and the second crest by +1.9 %
  (0.0647 against 0.0635 m). Without the slope terms, four maxima are counted (the fourth is a 0.011 m maximum 4 m behind
  the second crest, close to the counting threshold of 0.01 m).
- The hydrostatic run becomes a triangular wave with a steep front (a bore) on the shelf, with a single crest.
- The reflection from the slope is 5.6 mm at P1 (5.6 % of the incident wave), and 4.8 mm for the hydrostatic run. The
  "largest $`\lvert\eta\rvert`$ at 135–150 m" printed by `Fission.py` (0.9 mm) is what remains on the shelf just east of the
  slope at 120 s, not the reflection.

![Results: the judged values of Log.txt compared with the reference](figs/result_log.png)

**Figure 3** The judged values of `Log.txt`. (a) Largest depth in the domain, h_max. After 25 s it is the depth on the 1 m
side; the wave on the shelf does not show up in h_max. (b) Largest velocity in the domain, V_max. (c) Largest difference
from the reference for each column (in units of the last printed digit). The grey band is the tolerance.

| Judged item | Value |
|---|---|
| Rows compared | 121 rows (every 1 s over 0–120 s); numbers of rows and columns agree with the reference |
| Difference from the reference | 0 in all six judged columns (S, ex_flux, Cn_max, h_max, V_max, Q_max): every digit agrees |
| S (domain-mean depth) | 0.65807574185835 m at all times (the amount of water is kept to every printed digit) |

## Limitations

- The number and heights of the waves on the shelf are only compared with the values of the Theory section; they are not
  judged. The regression looks at the domain maxima and the mean depth in `Log.txt`, and the waves on the shelf do not
  even show up in h_max.
- With the upwind edge depth (the default 1 and 2), the leading wave does not grow as KdV predicts and decays on the
  shelf (the comparison runs). The regression configuration uses the two-sided mean, but the users guide calls the upwind
  depth (2) necessary for non-hydrostatic runs with breaking or bores (section 6). Its trimming of short waves that grow by
  dispersion is a trade-off that users need to check for each computation.
- With the two-sided mean the leading crest is still growing at 120 s; the height it settles at is not checked by this
  case.
- The half width at half maximum of the leading wave is 3.5 cells, a narrow wave for this grid. Convergence with other
  grids is not checked by this case.
- The incident solitary wave is given by the classical formula, so in the one-layer model, whose dispersion is weaker, it
  changes its shape a little on the flat part (the model's own solitary wave of the same height is narrower). The
  prediction of the Theory section is a guide to that extent.
- There is only one slope, 1:20. Steeper terrain, where the bottom-slope terms matter more, is not exercised by this check.
- With several OpenMP threads, the order of the sums in the non-hydrostatic solver changes from run to run and the results
  wobble in the last digit (a property found in this case; users guide, section 3). Compare with the reference on one
  thread.

## How to run

```
make
./Run.sh                  # serial (about 17 min of CPU on one thread); compares Log.txt with the reference (ULP = 1, without the Runge column)
./Run_MPI.sh 2            # MPI (2 ranks; 4 ranks with ./Run_MPI.sh 4)
./encflow param_v1.txt    # no slope terms (writes result_v1/; about 14 min of CPU; not judged)
./encflow param_h.txt     # hydrostatic (writes result_h/; about 8 min of CPU; not judged)
sed -e 's/^ *f_hcap_upwind = 0.*/  f_hcap_upwind = 1/' -e "s/'result'/'result_hc1'/" param.txt > param_hc1.txt
./encflow param_hc1.txt   # capped by the upwind depth = the default (writes result_hc1/; about 17 min of CPU; not judged)
sed -e 's/^ *f_hcap_upwind = 0.*/  f_hcap_upwind = 2/' -e "s/'result'/'result_hc2'/" param.txt > param_hc2.txt
./encflow param_hc2.txt   # upwind depth (writes result_hc2/; about 17 min of CPU; not judged)
./Fission.py              # positions and heights of the crests on the shelf (result, result_v1, result_h; result directories can be given as arguments)
python3 Fig.py            # draws Figures 1-3 into figs/ (English version: python3 Fig.py en, into en/figs/)
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of CLAUDE.md).
`Fig.py` leaves out the series of a comparison run whose results are missing.

| File | Content |
|---|---|
| `param.txt` | parameters of the regression case (non-hydrostatic, bottom-slope terms on, two-sided mean edge depth) |
| `param_v1.txt`, `param_h.txt` | runs for comparison (no slope terms, hydrostatic) |
| `Run.sh`, `Run_MPI.sh` | run and comparison with the reference |
| `reference/` | the `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Fission.py` | tabulates the positions and heights of the crests on the shelf from the centre row of the last output (shares the terrain formula with `shelf_slope`) |
| `Fig.py` | Figures 1–3 (uses the terrain formula of `Fission.py`) |
| `result/` | results (`Log.txt`, depth every 10 s, `probes/`) |

## Related documents

- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md), section 7 — bottom-slope terms (Version 2); section 3 — the solver and the OpenMP caveat
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — list of `f_nh_slope` and `f_hcap_upwind`
- developer.md §69.5 (bottom-slope terms and this case), §69.11 (two-sided mean edge depth for the non-hydrostatic
  configurations), §68.7 (upwind edge depth)
- [test/nhbore](../../nhbore/en/README.md) (soliton fission over a flat bed), [test/nhsolitary](../../nhsolitary/en/README.md),
  [test/nhbreak](../../nhbreak/en/README.md)

## References

[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore. (solitary-wave formulas and the shoaling of long waves)
[^dj89]: Drazin, P. G. and Johnson, R. S. (1989): *Solitons: An Introduction*. Cambridge University Press, Cambridge. (inverse scattering of the KdV equation and the solitary waves born from a sech² initial state)
