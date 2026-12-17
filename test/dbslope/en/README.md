# test/dbslope — Uniform mixture flow with the resistance laws evaluated along the slope (five resistance laws)

> English mirror of test/dbslope/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A debris-flow mixture flows at a constant discharge down a strip with a gradient of tan 30°, and the uniform-flow
depth in the middle of the strip is compared with the analytic solution. The five resistance laws are Voellmy,
Egashira, the stony type of Takahashi and Nakagawa, and their bedload-like collective flow (with the first and the
second power of (d/h)). Each is compared with the analytic solution of setting 2 of the steep-slope gravity correction
`f_gravity_correction` (the resistance is evaluated with the along-slope speed and the bed-normal thickness; the
default) and with that of setting 1 (the horizontal form). The mechanism is explained in
[Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §2.3 and in
[Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) §2.

In all 10 cases the mean depth in the window matches the analytic solution within 0.04 %. On the 30° slope,
the uniform flow of setting 2 is 11–21 % deeper than that of setting 1 at the same discharge. This difference is far
larger than the tolerance of the check (0.5 %), so the check fails if the two forms are mixed up.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, long section and the quantities of the layer on the slope](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The mixture flows into the 8 cells of the west side of a 150 m × 8 m strip, and the
depth is judged in the window x = 60–100 m. Walls surround the strip, and the flow piles up at the east end. (b) Long
section (true scale). (c) The quantities of the layer on the slope (schematic). The variables of ENCflow are the
horizontal speed $`V`$ and the vertical depth $`h`$; setting 2 re-evaluates the resistance with the along-slope speed
$`V_s`$ and the bed-normal thickness $`h\cos\theta`$.

| Item | Value |
|---|---|
| Terrain | a strip of uniform slope, 150 m × 8 m (150 × 8 cells, Δx = 1 m), gradient tan 30° = 0.577, descending east (along x) |
| Grid | 4 neighbours (`p_diagratio = 0`) |
| Boundaries | walls all around; a segment inflow into the 8 cells of the west side (4 m³/s of water with sediment, shared evenly with `inflow_dist = 0`) |
| Mixture | no exchange of sediment (`f_dbed = 0`); the concentration stays at the inflow value. Submerged specific gravity s = 1.65, C* = 1 − λ = 0.6 |
| Initial state | dry slope |
| Run | dt = 0.02 s, 90 s; the outputs are the water depth H and the sediment thickness Hs at 90 s |
| Judging window | x = 60–100 m (40 columns × 8 rows = 320 cells) |

There are 10 cases: the 5 resistance laws × `f_gravity_correction` 1 and 2. A name such as `stony_g2` means the stony
type with setting 2. The inflowing sediment is given as the ratio $`c_s`$ to the volume of water, so the concentration
is $`C = c_s/(1 + c_s)`$ and the unit-width mixture discharge is $`q = 4(1 + c_s)/8`$ m²/s.

| Resistance law | Settings | Concentration C | Unit-width mixture discharge q |
|---|---|---:|---:|
| voellmy | `f_dbres = 4`, μ = 0.1, ξ = 200 m/s² | 0.444 | 0.9 m²/s |
| egashira | `f_dbres = 2`, φ = 35°, d = 0.05 m, e = 0.85 | 0.444 | 0.9 m²/s |
| stony | `f_dbres = 3`, d = 0.05 m (stony type, C > 0.4 C*) | 0.444 | 0.9 m²/s |
| collective | `f_dbres = 3`, d = 0.05 m (bedload-like collective flow, C ≤ 0.4 C*; the default `db_immexp = 1`) | 0.200 | 0.625 m²/s |
| collective2 | `f_dbres = 3`, `db_immexp = 2`, d = 0.2 m | 0.200 | 0.625 m²/s |

Only collective2 uses a grain size of 0.2 m. The squared form has a smaller resistance, and with 0.05 m roll waves grow
on the uniform flow at a Froude number of 1.9, so the depth in the window fluctuates by a little over 2 % (the mean
still matches the analytic solution within 0.03 %; developer.md §28.18). With 0.2 m the flow is subcritical with a
Froude number of 0.7–0.8, and the uniform flow does not fluctuate.

## Theory

**Resistance along the slope and the horizontal deceleration.** If the resistance stress $`\tau`$ acts opposite to the
along-slope velocity $`\mathbf V_s`$, converting the force per area of slope into the force per horizontal area gives
the following deceleration of the horizontal velocity (derived for ENCflow; developer.md §101).

```math
\frac{\tau}{\rho_m\,h_t\cos\theta\,|\mathbf V_s|}\,\mathbf V,
\qquad
r = \frac{|\mathbf V_s|}{|\mathbf V|} = \sqrt{1 + (\hat{\mathbf V}\cdot\nabla z)^2}
```

Relative to the resistance of the horizontal form (1), the yield is multiplied by $`1/(r\cos\theta)`$, the resistance
proportional to the square of the speed (the turbulent term of Voellmy, the laminar law of Egashira, the stony type and
the squared form of the collective flow) by $`r/\cos^3\theta`$, and the first-power form of the collective flow by
$`r/\cos^2\theta`$. For flow in the direction of steepest descent $`r = 1/\cos\theta`$, so the factor on the yield is 1
and the factor $`f_v`$ on the resistance proportional to the square of the speed is $`1/\cos^4\theta = 1.78`$
($`1/\cos^3\theta = 1.54`$ for the first-power form).

**Balance of uniform flow.** In uniform flow in the direction of steepest descent, the driving force and the resistance
written with the horizontal velocity $`V = q/h_t`$ and the vertical depth $`h_t`$ balance. Writing every resistance law
with a yield friction coefficient $`\mu_y`$, a coefficient $`c_r`$ of the resistance proportional to the square of the
speed and its depth exponent $`m`$,

```math
g_e\tan\theta = g_e\,\mu_y + f_v\,c_r\,\frac{V^2}{h_t^{\,1+m}},
\qquad
g_e = g\cos^2\theta
\quad\Longrightarrow\quad
h_t^{\,3+m} = \frac{f_v\,c_r\,q^2}{g_e\,(\tan\theta - \mu_y)}
```

where $`f_v`$ is the factor above for setting 2 and 1 for setting 1. The factor on the yield is 1 for both, so the ratio
of the depths of 2 and 1 depends only on $`f_v`$.

```math
\frac{h_t(2)}{h_t(1)} = f_v^{1/(3+m)} =
\begin{cases}
\cos^{-4/3}\theta = 1.211 & (m = 0:\ \text{Voellmy}) \\
\cos^{-4/5}\theta = 1.122 & (m = 2) \\
\cos^{-3/4}\theta = 1.114 & (m = 1)
\end{cases}
```

Uniform Voellmy flow with setting 2, written with the along-slope speed and the bed-normal thickness, is
$`V_s^2 = \xi\,h_t\cos\theta\,(\sin\theta - \mu\cos\theta)`$, the same equation as the uniform Voellmy flow of
RAMMS[^christen10].

**Coefficients of each resistance law.** The table gives the horizontal form (1); it transcribes the acceleration form of
each law of `f_dbres`[^voellmy55][^egashira93][^tn91]. $`\beta = sC/(1 + sC)`$ is the submerged weight fraction of the
solids, and $`f_{b0}`$ is the coefficient of the laminar law of Egashira.

| Resistance law | Yield $`\mu_y`$ | Coefficient $`c_r`$ | $`m`$ | $`f_v`$ of 2 |
|---|---|---|---:|---|
| Voellmy | $`\mu`$ | $`g_e/\xi`$ | 0 | $`\cos^{-4}\theta`$ |
| Egashira | $`\tan\phi\,\beta\,(C/C_*)^{1/5}`$ | $`f_{b0}\,d^2/(1 + sC)`$ | 2 | $`\cos^{-4}\theta`$ |
| Stony type | $`\tan\alpha'\,\beta`$ | $`A'\,((1 - C)/C)^{2/3}\,d^2/(1 + sC)`$ | 2 | $`\cos^{-4}\theta`$ |
| Collective flow (d/h)¹ | $`\tan\alpha'\,\beta`$ | $`d/0.49`$ | 1 | $`\cos^{-3}\theta`$ |
| Collective flow (d/h)² | $`\tan\alpha'\,\beta`$ | $`d^2/0.49`$ | 2 | $`\cos^{-4}\theta`$ |

```math
f_{b0} = \frac{25}{4}\left\{k_f\,\frac{(1 - C)^{5/3}}{C^{2/3}} + k_d\,\frac{\sigma}{\rho}\,(1 - e^2)\,C^{1/3}\right\},
\qquad
k_f = 0.16,\quad k_d = 0.0828,\quad \frac{\sigma}{\rho} = s + 1
```

The constants of Takahashi and Nakagawa are $`\tan\alpha' = 0.45`$ and $`A' = 4`$ (the values of the original equations,
fixed in the code). The resistance of the collective flow uses the first power of (d/h) as printed in eqs. (24) and (25) of the
original paper by default; derived from the uniform-flow equation (3) of the same paper it is the second power (the
same form as eq. (31) of Takahashi, Nakagawa and Yamashiki; `db_immexp = 2`; massflow.md §2, developer.md
§28.18)[^tn91][^tny91].

| Symbol | Meaning | Unit |
|---|---|---|
| $`\theta`$ | inclination of the slope (30°) | — |
| $`h_t`$ | vertical depth of the mixture, $`h + h_s`$ | m |
| $`h`$, $`h_s`$ | vertical thicknesses of water and sediment (the outputs H and Hs) | m |
| $`V`$, $`V_s`$ | horizontal speed and along-slope speed | m/s |
| $`r`$ | $`V_s/V`$ ($`1/\cos\theta`$ in the direction of steepest descent) | — |
| $`q`$ | unit-width mixture discharge (horizontal) | m²/s |
| $`C`$, $`C_*`$ | sediment concentration, and the concentration of the deposit (0.6) | — |
| $`s`$ | submerged specific gravity of the sediment (1.65) | — |
| $`g`$, $`g_e`$ | gravitational acceleration (9.8) and the effective gravity $`g\cos^2\theta`$ | m/s² |
| $`\mu`$, $`\xi`$ | friction coefficient (0.1) and turbulence coefficient (200) of Voellmy | —, m/s² |
| $`\phi`$, $`d`$, $`e`$ | internal friction angle (35°), grain size, restitution coefficient of the particles (0.85) | —, m, — |
| $`\mu_y`$, $`c_r`$, $`m`$ | yield friction coefficient, coefficient of the resistance proportional to the square of the speed, its depth exponent | —, depends on the law, — |
| $`f_v`$ | factor of setting 2 on the resistance proportional to the square of the speed (1 for setting 1) | — |
| $`\rho_m`$, $`\tau`$ | density of the mixture and the resistance stress | kg/m³, Pa |

## Pass criteria

`Check_dbslope.py` takes H and Hs from the last output (90 s) of each case. For the 320 cells whose centres lie in the
window $`60 \le x \le 100`$ m it forms the mixture depth $`h_{t,c} = h_c + h_{s,c}`$ and the concentration
$`C_c = h_{s,c}/h_{t,c}`$, and from them the mean $`\langle h_t\rangle`$, the standard deviation $`\sigma_{h_t}`$ (square
root of the population variance) and the mean concentration $`\langle C\rangle`$. $`h_t^{\mathrm{ana}}`$ is the analytic
solution of the Theory section (different equations for 2 and 1), and $`C_{\mathrm{in}}`$ is the inflow concentration.

**1. The uniform flow in the window matches the analytic solution** (10 cases). The error of the mean depth, the
coefficient of variation in the window and the deviation of the concentration are checked.

```math
\left|\frac{\langle h_t\rangle}{h_t^{\mathrm{ana}}} - 1\right| \le 0.005,
\qquad
\frac{\sigma_{h_t}}{\langle h_t\rangle} \le 0.02,
\qquad
\left|\langle C\rangle - C_{\mathrm{in}}\right| \le 10^{-3}
```

The water depth is printed with 4 decimals (0.1 mm), so rounding shifts the concentration by about $`10^{-4}`$.

**2. Settings 2 and 1 can be told apart** (5 resistance laws). The ratio of the two analytic solutions must differ from 1
by at least 5 %. Measuring a run of setting 2 with the equation of setting 1 is then off by more than 20 times the
tolerance of item 1, so mixing up the two forms makes item 1 fail.

```math
\left|\frac{h_t^{\mathrm{ana}}(2)}{h_t^{\mathrm{ana}}(1)} - 1\right| \ge 0.05
```

There is no comparison with a reference.

## Results

![Results: long profiles, margins of item 1, and the ratio of 2 to 1](figs/result.webp)

**Figure 2** (a) Long profile of the vertical mixture depth at 90 s (mean of the 8 rows). Solid lines are setting 2,
dashed lines setting 1, and the short black lines are the analytic solutions in the window. (b) The three values of
item 1 divided by their tolerances (log scale; below 1 passes). (c) Ratio of the depths of 2 and 1. Open circles are
the analytic solution, dots the computation.

| Case | $`\langle h_t\rangle`$ (m) | Analytic (m) | Error | Coeff. of variation | Concentration (inflow value) |
|---|---:|---:|---:|---:|---:|
| `voellmy_g1` | 0.2039 | 0.2040 | −0.011 % | 0.0002 | 0.4444 (0.4444) |
| `voellmy_g2` | 0.2471 | 0.2471 | +0.005 % | 0.0001 | 0.4444 (0.4444) |
| `egashira_g1` | 0.2185 | 0.2185 | −0.001 % | 0.0003 | 0.4444 (0.4444) |
| `egashira_g2` | 0.2452 | 0.2452 | +0.035 % | 0.0034 | 0.4444 (0.4444) |
| `stony_g1` | 0.2858 | 0.2858 | −0.004 % | 0.0022 | 0.4444 (0.4444) |
| `stony_g2` | 0.3206 | 0.3206 | −0.005 % | 0.0002 | 0.4444 (0.4444) |
| `collective_g1` | 0.3285 | 0.3285 | −0.000 % | 0.0000 | 0.2000 (0.2000) |
| `collective_g2` | 0.3659 | 0.3659 | −0.006 % | 0.0000 | 0.2001 (0.2000) |
| `collective2_g1` | 0.3925 | 0.3925 | −0.002 % | 0.0000 | 0.2000 (0.2000) |
| `collective2_g2` | 0.4404 | 0.4404 | +0.006 % | 0.0000 | 0.2000 (0.2000) |

- In all 10 cases the mean depth in the window matches the analytic solution within 0.04 % (the largest is +0.035 % in
  `egashira_g2`, less than 1/10 of the tolerance of item 1, 0.5 %). The concentration deviates by at most
  $`7 \times 10^{-5}`$, the size of the print rounding.
- The computed ratio of the depths of 2 and 1 is 1.1139–1.2116 and matches the analytic ratio (1.1139–1.2114) within
  0.04 %. At the same discharge, the uniform flow of 2 is 11–21 % deeper than that of 1.
- The largest coefficients of variation in the window are 0.0034 in the supercritical `egashira_g2` (Froude number 2.4)
  and 0.0022 in `stony_g1` (1.9), 1/6 and 1/9 of the tolerance 0.02. In these two cases fluctuations grow downstream of
  the window: in `stony_g1` the coefficient of variation over x = 100–120 m is 0.011, and from x = 112 m downstream the
  row mean departs from the analytic solution by more than 2 % in places (the green dashed line in Figure 2(a)). Only
  the window is judged, so moving the window downstream would shrink the margin.
- The front of the flow piling up at the east wall moves upstream with time. At 90 s it has gone farthest in the
  subcritical `collective2_g2` (Froude number 0.7), where the depth departs from the analytic solution by more than 2 %
  from x = 123 m downstream, about 23 m from the downstream end of the window (100 m). A longer run would let it reach the
  window.

## Limitations

- The check covers only uniform flow in the direction of steepest descent on a uniform slope aligned with a grid axis.
  How $`r`$ acts when the mixture flows obliquely across the slope (the yield multiplied by up to $`1/\cos\theta`$) is
  not checked. The construction is the same as that of the factor on the Manning friction, which is checked for other
  directions in [test/slopefric](../../slopefric/en/README.md).
- In the direction of steepest descent the factor on the yield is 1, so this check shows no difference between the yield
  of 2 and 1. Stopping that depends only on the yield (a rigid slide) is checked by
  [test/dbonset](../../dbonset/en/README.md).
- Only 4 neighbours are used. With 8 neighbours, the nonlinearity "lowered gradient × yield" of the diagonal edges makes
  the uniform flow of laws with a yield depart from the one-dimensional analytic solution (see the note in
  [test/volcano](../../volcano/en/README.md), developer.md §28.8).
- Coulomb + Manning (`f_dbres = 1`) and the constant stopping stress (`f_dbres = 5`) are not included. Their Manning term
  gets the same factor of setting 2 as water flow (developer.md §93).
- Exchange of sediment (erosion and deposition), the curvature term (`f_dbcurv`) and the advance of a steep front are
  not covered. The check uses only the values in the window at 90 s, not the flow piling up at the east wall.
- Voellmy of the inertia-free bed layer (`f_bedslide`) stays in the horizontal form (developer.md §101).

## How to run

```
make
./Run.sh            # serial (10 cases; CPU about 1 minute or less with 1 thread)
./Run_MPI.sh 2      # MPI (if Run.sh was run first, compares state.dat of each case byte by byte with the serial result)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Check_dbslope.py` judges pass or fail against the analytic solution.
`Run.sh` copies `save_<case>/` to `save_<case>_serial/` for the byte comparison of `Run_MPI.sh`. In the default build a
difference in this comparison fails the run; in a `make OPT=fast` build it only warns (developer.md §172.2).

| File | Contents |
|---|---|
| `make_init.py` | writes the terrain `d_slope/z.txt` and the settings `p_<case>.txt` (the argument `list` prints the case names); shares the constants with `Check_dbslope.py` and `Fig.py` |
| `Check_dbslope.py` | items 1 and 2 (the argument `table` also prints the table of values) |
| `Run.sh`, `Run_MPI.sh` | generate the inputs, run the 10 cases, judge |
| `Fig.py` | Figures 1 and 2 |
| `result_<case>/` | results; the criteria use H and Hs at 90 s |

## Related documents

- [Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §2.3 (factors on the resistance laws of
  mixture flows) and §6.2 (limitations)
- [Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) §2 — the resistance laws
  (`f_dbres`) and `db_immexp`
- developer.md §101 (resistance of mixture flows along the slope), §93 (friction along the slope), §28.8 (Voellmy and the
  note on 8 neighbours), §28.18 (the squared form of the collective flow)
- [test/slopefric](../../slopefric/en/README.md) — friction of water flow and sediment shear (slope direction and number
  of neighbours)
- [test/volcano](../../volcano/en/README.md) — uniform Voellmy flow and the runout with a constant stopping stress
- [test/dbonset](../../dbonset/en/README.md) — a rigid slide on a slope (the yield threshold)

## References

[^voellmy55]: Voellmy, A. (1955): Über die Zerstörungskraft von Lawinen. *Schweizerische Bauzeitung*, 73, 159–165, 212–217, 246–249, 280–285.
[^christen10]: Christen, M., Kowalski, J. and Bartelt, P. (2010): RAMMS: Numerical simulation of dense snow avalanches in three-dimensional terrain. *Cold Reg. Sci. Technol.*, 63, 1–14.
[^egashira93]: Egashira, S. (1993): Mechanism of stopping and deposition of debris flow (2). *J. Jpn. Soc. Erosion Control Eng.*, 46(2) (in Japanese). (original form of the constitutive law and yield stress of Egashira et al. 1989)
[^tn91]: Takahashi, T. and Nakagawa, H. (1991): Prediction of stony debris flow induced by severe rainfall. *J. Jpn. Soc. Erosion Control Eng.*, 44(3), 12–19 (in Japanese). (resistance laws (22) to (25))
[^tny91]: Takahashi, T., Nakagawa, H. and Yamashiki, Y. (1991): Formation and erosion of debris fan that is composed of sediment mixtures. *Annuals, Disaster Prevention Research Institute, Kyoto University*, 34 B-2, 355–372 (in Japanese). <https://repository.kulib.kyoto-u.ac.jp/dspace/handle/2433/72336> (resistance of the bedload-like collective flow, eq. (31))
