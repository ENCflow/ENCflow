# test/nhbore — Undular bore splitting from a long-wave step (soliton fission by the non-hydrostatic correction)

> English mirror of test/nhbore/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check sends a step of height $`a`$ in the water level east along a long flat channel and confirms that the one-layer
non-hydrostatic correction splits the front of the step into a train of waves (an undular bore). It compares the height and
speed of the leading wave with the asymptotic values of the KdV undular bore (height $`2a`$, speed $`\sqrt{gH}(1 + a/H)`$),
side by side with a hydrostatic run (which stays a bore). The judgement of `./Run.sh` is a regression that compares
`Log.txt` with the reference. The method is described in [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md).

With the non-hydrostatic correction and $`a/H = 0.1`$, the leading wave grows to $`1.78a`$ at 50 s and $`2.03a`$ at 90 s,
passes $`2a`$ at 85 s and keeps growing. Its speed is $`1.087\sqrt{gH}`$, 1.2 % slower than the asymptotic 1.100. With
$`a/H = 0.2`$ it reaches $`2.57a`$ at 90 s, well above 2. The continuing growth comes from the time step: in runs of
$`a/H = 0.2`$ with half and a quarter of the time step the leading wave is $`2.28a`$ and $`2.17a`$ at 90 s, and
extrapolating the three time steps to a zero time step gives $`2.09a`$, where it almost levels off (section Results).
The hydrostatic run stays a bore with a small crest of $`1.2a`$ at the front, and its speed is 1.6 % faster than the
bore theory.

In runs of $`a/H = 0.2`$ with the advective terms of the vertical acceleration (`f_nh_advection = 1`; not judged), the
height of the leading wave at 90 s extrapolated to a zero time step is $`1.91a`$ ($`2.09a`$ without the terms,
$`2.01a`$ in the fully nonlinear theory). The growth caused by the time step is larger than without the terms: with the
time step of the regression the height is $`2.68a`$ at 90 s (section Results).

In runs with the time centering (`f_time_center = 1`; not judged) the growth caused by the time step disappears. The
leading wave of $`a/H = 0.2`$ at 90 s is $`2.03a`$ and $`2.06a`$ for Δt = 0.02 and 0.01 s ($`2.57a`$ and $`2.28a`$
without it). Together with the advective terms of the vertical acceleration it is $`1.84a`$ and $`1.86a`$, 7–9 %
below the $`2.01a`$ of the fully nonlinear theory (section Results).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, longitudinal section and close-up of the step](figs/setup.webp)

**Figure 1** Setup. (a) Plan (y stretched 10 times). A closed channel with walls on all four sides; at the start the water
is raised by $`a`$ for $`x < 100`$ m. P1–P3 are the record points. (b) Longitudinal section, with the formulas of the initial
surface and velocity. The dashed line is the step of `param20.txt`. (c) Close-up of the step. The surface falls with a tanh
over a width of $`2L = 8`$ m.

| Item | Value |
|---|---|
| Domain | 450 m × 8 m (1800 × 32 cells, Δx = Δy = 0.25 m = H/4) |
| Terrain | flat bed (z = 0), no friction |
| Boundaries | walls on all four sides |
| Initial state | depth H = 1 m with a step a (a/H = 0.1); centre x₀ = 100 m, transition length L = 4 m; velocity of a simple wave travelling east (Theory); user routine `wave_bore` |
| Non-hydrostatic | one-layer non-hydrostatic correction (`f_nonhydrostatic = 1`), CG (`nh_solver = 2`, `nh_tol = 1e-6`) |
| Edge depth | two-sided mean (`f_hcap_upwind = 0`) |
| Time step | Δt = 0.02 s (Courant number 0.29–0.32, the Cn_max of `Log.txt`), adaptive Runge–Kutta |
| Duration | 100 s |
| Record points | x = 100, 200 and 250 m on the centre row (P1–P3; every 0.02 s) |
| Output | `Log.txt` every 1 s, depth maps every 5 s |

There are three configurations. `./Run.sh` runs only `param.txt`; the other two are runs for comparison (not judged).

| Configuration | Difference | Judgement |
|---|---|---|
| `param.txt` | non-hydrostatic, a/H = 0.1 | `Log.txt` compared with the reference |
| `param20.txt` | non-hydrostatic, a/H = 0.2 (user routine `wave_bore20`) | none (figures and table) |
| `param_h.txt` | hydrostatic (`f_nonhydrostatic = 0`), edge depth = upwind depth (`f_hcap_upwind = 2`) | none (figures and table) |

Only the hydrostatic configuration uses the upwind edge depth, because with the two-sided mean a grid-scale numerical
oscillation stands behind the bore (developer.md §68.7, §68.38). With the non-hydrostatic correction the dispersion keeps
the front from steepening, and this oscillation does not appear.

The rows "with the advective terms" in the section Results are runs with `f_nh_advection = 1` (the advective terms of
the vertical acceleration; [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md), section 7) added
to `&list_enc` of `param.txt` and `param20.txt` (not judged). The rows "time centering" are runs with
`f_time_center = 1` added there (the advection term of the momentum equation and the edge depth of the continuity
equation taken at the half step; [The ENC grid](../../../docs/en/users_guide/encgrid.md), section 6; not judged).

## Theory

**Simple-wave initial state.** In the hydrostatic shallow water equations, a wave that travels only to the right (a
simple wave) is one whose Riemann invariant of the left-going characteristic, $`u - 2\sqrt{g(H + \eta)}`$, equals the
still-water value $`-2\sqrt{gH}`$ everywhere. The surface and velocity of the step are given by this relation.

```math
\eta_0(x) = \frac{a}{2}\left[1 - \tanh\frac{x - x_0}{L}\right],
\qquad
u_0(x) = 2\left(\sqrt{g\,(H + \eta_0)} - \sqrt{gH}\right)
```

The velocity on the step is 0.306 m/s for $`a/H = 0.1`$ and 0.598 m/s for 0.2. Each point of a simple wave travels at
$`u + \sqrt{g(H + \eta)}`$, faster where the water is deeper, so the front steepens. At the west wall the velocity is 0, so
an expansion wave that brings the surface back to its original level travels east from the wall. Its middle
($`\eta = a/2`$) travels at $`3\sqrt{g(H + a/2)} - 2\sqrt{gH}`$ = 3.36 m/s, slightly behind the front (about 3.40 m/s), and
does not catch the front within 100 s (the rear slope in Figure 2 (a)).

**Hydrostatic: a bore.** In the hydrostatic shallow water equations, the steepened front becomes a bore (a jump in the
surface). The balance of mass and momentum across the jump fixes the speed of a bore running into still water of depth
$`h_1 = H`$ with depth $`h_2 = H + a`$ behind it[^stoker57].

```math
U_b = \sqrt{\frac{g\,h_2\,(h_1 + h_2)}{2\,h_1}}
```

$`U_b/\sqrt{gH}`$ is 1.075 for $`a/H = 0.1`$ and 1.149 for 0.2. The bore keeps the height $`a`$ and has no crest.

**Non-hydrostatic: dispersion.** The dispersion relation of linear waves over a flat bed with the one-layer
non-hydrostatic correction is
([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md), section 2)

```math
\omega^2 = \frac{gHk^2}{1 + (kH)^2/4}
```

Shorter waves travel more slowly, so a front that tends to steepen becomes a train of waves instead of a bore. The shallow
water expansion of the dispersion relation of real water waves, $`\omega^2 = gk\tanh kH`$, is
$`gHk^2[1 - (kH)^2/3 + \cdots]`$; the one-layer correction gives $`gHk^2[1 - (kH)^2/4 + \cdots]`$ (same, section 1).

**KdV undular bore.** In the weakly nonlinear, weakly dispersive KdV equation, the leading wave of the train that splits
from a step approaches, as time goes on, a solitary wave of height $`2a`$[^gurevich74]. Its speed is the speed of a
solitary wave of height $`A`$, $`\sqrt{gH}(1 + A/(2H))`$, with $`A = 2a`$.

```math
\eta_1 \;\to\; 2a,
\qquad
c_1 \;\to\; \sqrt{gH}\left(1 + \frac{a}{H}\right)
```

$`c_1/\sqrt{gH}`$ is 1.100 for $`a/H = 0.1`$ and 1.200 for 0.2. These two values do not depend on the dispersion
coefficient of KdV (the strength of the dispersion sets the spacing and the growth rate of the train), so they apply with
the same values to the one-layer model, whose dispersion is weaker. The leading wave takes time to separate as a solitary
wave, and in the 450 m channel the train is still developing at 100 s.

**Fully nonlinear theory.** In the theory of the undular bore of the fully nonlinear, weakly dispersive shallow water
equations (the Serre equations)[^el06], the height of the leading solitary wave after a long time is $`2.011a`$ for both
$`a/H = 0.1`$ and 0.2 (the solution of Eq. (54) of that paper; `el06_lead` of `Bore.py`). For the steps of this check it
hardly differs from the $`2a`$ of KdV.

**Lower bound of the leading wave of the one-layer correction.** The one-layer non-hydrostatic correction leaves out the
part of the vertical acceleration that is carried by the flow, and a solitary wave of large amplitude travels more slowly
than in the fully nonlinear equations ([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md),
section 2). The leading wave cannot travel more slowly than the bore ($`U_b`$), so the height of the solitary wave of the
one-layer model that travels at $`U_b`$ is a lower bound of the height of the leading wave (an estimate of ENCflow's own).
The bound is $`1.64a`$ for $`a/H = 0.1`$ and $`1.82a`$ for 0.2; for the steps of this check it is below $`2a`$ and does
not explain why the leading wave passes $`2a`$ (the bound passes $`2a`$ for steps from $`a/H`$ of about 0.3 upward).
The asymptotic value of the undular bore of the equations of the one-layer correction themselves has not been derived.
With the advective terms of the vertical acceleration (`f_nh_advection = 1`), the bound of the same estimate falls to
$`1.57a`$ and $`1.64a`$ ($`1.55a`$ and $`1.60a`$ for the solitary wave of the fully nonlinear equations).

**Growth caused by the time step.** The default time integration of ENCflow is first-order accurate, and the amplitude of a wave
that travels in the same direction as the flow grows in proportion to the time step ([test/nhcurrent](../../nhcurrent/en/README.md)
compares this with a formula for a linear wave on a uniform current). The train of an undular bore travels in the same
direction on the flow behind the step. This check shows its size by comparing with runs with half and a quarter of the
time step (it is not compared with a formula). The time centering (`f_time_center = 1`) removes the part proportional
to the time step (the section Results lists runs with it).

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta`$ | surface height (above still water) | m |
| $`a`$ | step height (0.1 or 0.2) | m |
| $`H`$ | still-water depth (1) | m |
| $`x_0`$, $`L`$ | centre (100) and transition length (4) of the step | m |
| $`u`$ | velocity in x | m/s |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`h_1`$, $`h_2`$ | depth ahead of and behind the bore | m |
| $`U_b`$ | bore speed | m/s |
| $`k`$, $`\omega`$ | wavenumber and angular frequency | 1/m, 1/s |
| $`\eta_1`$, $`c_1`$ | height and speed of the leading wave | m, m/s |

## Pass criteria

`Run.sh` compares each number of `result/Log.txt` with the number at the same position of `reference/Log.txt`. $`y`$ is the
computed value, $`y_{\mathrm{ref}}`$ the reference value, and $`q`$ the last printed digit of that number (the finer of the
two prints; $`10^{-14}`$ m for S, $`10^{-4}`$ m for h_max, and so on). The check passes when every number satisfies the
condition below (ULP = 0: all printed digits agree), and the non-numeric items such as the time and the numbers of rows and
columns agree. No relative tolerance is used (RTOL = 0).

```math
\mathrm{round}\!\left(\frac{|y - y_{\mathrm{ref}}|}{q}\right) = 0
```

When `param.txt` differs from `reference/param.txt`, the script stops as "cannot compare". `Run_MPI.sh N` compares an
N-rank run (default 2) with the same serial reference under the same rule. The values of the Theory section (height and
speed of the leading wave) and the runs of `param20.txt` and `param_h.txt` are not part of the judgement.

## Results

![Results: surface profiles, height and speed of the leading wave](figs/bore.webp)

**Figure 2** (a) Surface $`\eta/a`$ along the centre row, shifted down by 2.6 every 20 s. With the non-hydrostatic
correction (blue) the front of the step splits into a train from its head; the hydrostatic run (orange) stays a bore.
(b) Height $`\eta_1/a`$ of the leading wave (every 5 s). The dashed line is the KdV asymptote $`2a`$. (c) Speed of the
leading wave (difference of positions 5 s apart). Solid lines are the speed of a solitary wave of height $`2a`$, dashed
lines the hydrostatic bore speed; the upper pair is for $`a/H = 0.2`$ and the lower for 0.1.

The leading wave is the easternmost maximum with $`\eta > 1.1a`$; its height and position are interpolated with a parabola
through the maximum and its two neighbours (as in `Bore.py`). The number of crests is the number of maxima with
$`\eta > 1.1a`$. The speed is a linear fit to the position of the leading wave in the second half (t ≥ 50 s). Outputs
where the front has passed x = 440 m (10 m before the east wall; 95 and 100 s for $`a/H = 0.2`$) are left out.

| Configuration | $`\eta_1/a`$ (50 s) | $`\eta_1/a`$ (90 s) | Crests (90 s) | Leading-wave speed / $`\sqrt{gH}`$ | Theoretical speed / $`\sqrt{gH}`$ |
|---|---:|---:|---:|---:|---|
| non-hydrostatic a/H = 0.1 (`param.txt`) | 1.775 | 2.030 | 6 | 1.087 | 1.100 (KdV) |
| same, half the time step (`dt = 0.01` in `param.txt`) | 1.746 | 1.963 | 6 | 1.086 | 1.100 (KdV) |
| non-hydrostatic a/H = 0.2 (`param20.txt`) | 2.264 | 2.573 | 11 | 1.184 | 1.200 (KdV) |
| same, half the time step (`dt = 0.01` in `param20.txt`) | 2.149 | 2.283 | 10 | 1.176 | 1.200 (KdV) |
| same, a quarter of the time step (`dt = 0.005` in `param20.txt`) | 2.100 | 2.174 | 9 | 1.172 | 1.200 (KdV) |
| non-hydrostatic a/H = 0.1, with the advective terms (`f_nh_advection = 1`) | 1.736 | 1.980 | 6 | 1.089 | 1.100 (KdV) |
| non-hydrostatic a/H = 0.2, with the advective terms | 2.178 | 2.683 | 11 | 1.207 | 1.200 (KdV) |
| same, half the time step | 2.012 | 2.151 | 10 | 1.185 | 1.200 (KdV) |
| same, a quarter of the time step | 1.946 | 1.996 | 10 | 1.178 | 1.200 (KdV) |
| non-hydrostatic a/H = 0.1, time centering (`f_time_center = 1`) | 1.718 | 1.900 | 5 | 1.085 | 1.100 (KdV) |
| non-hydrostatic a/H = 0.2, time centering | 2.032 | 2.030 | 9 | 1.166 | 1.200 (KdV) |
| same, half the time step | 2.042 | 2.056 | 9 | 1.167 | 1.200 (KdV) |
| non-hydrostatic a/H = 0.2, time centering and advective terms | 1.871 | 1.839 | 9 | 1.169 | 1.200 (KdV) |
| same, half the time step | 1.880 | 1.859 | 9 | 1.171 | 1.200 (KdV) |
| hydrostatic a/H = 0.1 (`param_h.txt`) | 1.200 | 1.186 | 1 | 1.092 | 1.075 (bore) |

**Time step and leading wave.** The height of the leading wave $`\eta_1/a`$ for $`a/H = 0.2`$ with three time steps
(not judged). "Extrapolation" is the value extrapolated to a zero time step with a quadratic in the time step through
the values of the three time steps (a derived quantity).

| Δt (s) | 30 s | 50 s | 70 s | 90 s | Crests (90 s) |
|---|---:|---:|---:|---:|---:|
| 0.02 (`param20.txt`) | 2.032 | 2.264 | 2.420 | 2.573 | 11 |
| 0.01 | 1.976 | 2.149 | 2.227 | 2.283 | 10 |
| 0.005 | 1.950 | 2.100 | 2.149 | 2.174 | 9 |
| Extrapolation (Δt → 0) | 1.92 | 2.06 | 2.08 | 2.09 | — |

The same table for the runs with the advective terms of the vertical acceleration (`f_nh_advection = 1`).

| Δt (s) | 30 s | 50 s | 70 s | 90 s | Crests (90 s) |
|---|---:|---:|---:|---:|---:|
| 0.02 | 1.929 | 2.178 | 2.404 | 2.683 | 11 |
| 0.01 | 1.861 | 2.012 | 2.089 | 2.151 | 10 |
| 0.005 | 1.831 | 1.946 | 1.981 | 1.996 | 10 |
| Extrapolation (Δt → 0) | 1.80 | 1.89 | 1.91 | 1.91 | — |

The same table for the runs with the time centering (`f_time_center = 1`). The lower two rows also have the advective
terms of the vertical acceleration.

| Run | Δt (s) | 30 s | 50 s | 70 s | 90 s | Crests (90 s) |
|---|---|---:|---:|---:|---:|---:|
| time centering | 0.02 | 1.919 | 2.032 | 2.043 | 2.030 | 9 |
| time centering | 0.01 | 1.921 | 2.042 | 2.061 | 2.056 | 9 |
| time centering and advective terms | 0.02 | 1.798 | 1.871 | 1.863 | 1.839 | 9 |
| time centering and advective terms | 0.01 | 1.800 | 1.880 | 1.878 | 1.859 | 9 |

- With the non-hydrostatic correction and $`a/H = 0.1`$, the leading wave grows monotonically, passes the KdV asymptote at
  85 s ($`2.009a`$) and is still growing at 100 s ($`2.067a`$). The value of fully nonlinear theory is also
  $`2.011a`$[^el06], so the growth beyond it is a growth that the theory does not have.
  - The speed is 1.2 % slower than the KdV value and almost the same as the front of the hydrostatic bore (1.092). The
    5-s speed keeps rising from 1.07 to 1.09: the leading wave has not yet fully separated as a solitary wave.
- With $`a/H = 0.2`$, the leading wave passes $`2a`$ at 30 s and is $`2.57a`$ at 90 s. The speed is 1.3 % slower than
  the KdV value.
- **The continuing growth is a growth caused by the time step** (table "Time step and leading wave" above). Each time
  the time step is halved, the leading wave of $`a/H = 0.2`$ at 90 s drops by $`0.290a`$ and $`0.109a`$. The ratio of
  the two differences is 2.2 at 30 s and 2.7 at 90 s: a part proportional to the square of the time step adds to the
  part proportional to the time step (the velocity inside the wave grows as the wave grows). The height extrapolated to
  a zero time step almost levels off at $`2.08a`$–$`2.09a`$ from 70 s on, 4 % above the $`2.011a`$ of the fully
  nonlinear theory. This check does not separate the reasons for the excess (both the part left out of the vertical
  acceleration, which makes a solitary wave of the same speed higher, and the grid spacing Δx = H/4 are possible).
  The runs with the time centering (item below) give a value 1.2–1.6 % below this extrapolation.
  - For every time step the leading wave travels at the speed of the solitary wave of the one-layer model of its
    height. The speed over 70–90 s (difference of the positions at the two times) agrees with the speed given by the
    formula of the Theory section of [test/nhsolitary](../../nhsolitary/en/README.md) for the height over that time to
    −0.22 %, +0.06 % and +0.17 % for Δt = 0.02, 0.01 and 0.005 s, and is 2–3 % slower than the speed of the solitary
    wave of the fully nonlinear equations, $`\sqrt{g(H + \eta_1)}`$.
  - For $`a/H = 0.1`$, too, the leading wave drops with half the time step, to $`1.963a`$ at 90 s and $`1.989a`$ at
    100 s. The height extrapolated linearly from the two time steps is $`1.91a`$ at 100 s (for $`a/H = 0.2`$ the linear
    extrapolation from the same two time steps, $`1.99a`$, is lower than the extrapolation from three, $`2.09a`$, so
    this is also a low estimate).
- **Runs with the advective terms of the vertical acceleration** (`f_nh_advection = 1`; the second table above):
  - With the time step of the regression, the leading wave of $`a/H = 0.2`$ is $`2.68a`$ at 90 s, higher than
    without the terms ($`2.57a`$), because the growth caused by the time step is larger than without the terms. Each
    time the time step is halved, the leading wave at 90 s drops by $`0.532a`$ and $`0.155a`$ ($`0.290a`$ and
    $`0.109a`$ without the terms). The ratio of the two differences is 3.4 (2.7 without the terms): the part
    proportional to the square of the time step is large, and the extrapolation is less certain (the linear
    extrapolation from the two finer time steps gives $`1.84a`$). Why the growth is larger is not understood
    ([open item 00bk](../../../docs/handoff/00bk.md)). Together with the time centering this growth disappears (item
    below).
  - The height extrapolated to a zero time step almost levels off at $`1.91a`$ from 70 s on. This is 5 % below the
    $`2.011a`$ of the fully nonlinear theory, on the other side of the theory from the extrapolation without the terms
    ($`2.09a`$, 4 % above). The speed of the leading wave hardly changes with the terms (1.178 and 1.172 for the second
    half with Δt = 0.005 s). A solitary wave of the same speed is lower in the equations with the advective terms, and
    the leading wave is lower by that much. This check does not separate the reasons for the difference from the
    theory (the grid spacing Δx = H/4, the dispersion coefficient of the one-layer model, and the possibility that
    the asymptote has not been reached at 90 s). The runs that also have the time centering give a value below
    this extrapolation (item below).
  - The leading wave travels at the speed of the solitary wave, of its height, of the one-layer model with the
    advective terms. The speed over 70–90 s agrees with the speed given by the formula with the advective terms of the
    Theory section of [test/nhsolitary](../../nhsolitary/en/README.md) for the height over that time to −0.31 %,
    +0.04 % and +0.15 % for Δt = 0.02, 0.01 and 0.005 s. It is 1.6–1.9 % faster than the speed of the formula
    without the terms and 0.3–1.0 % slower than the speed of the solitary wave of the fully nonlinear equations,
    $`\sqrt{g(H + \eta_1)}`$.
  - For $`a/H = 0.1`$ the leading wave at 90 s is $`1.980a`$ ($`2.030a`$ without the terms) and the speed is 1.089
    (1.087); the difference is small, and no runs with other time steps were made.
  - The limit on the advective terms (`nh_adv_gmax`) acts on 120 cell-steps for $`a/H = 0.2`$ (240 for Δt = 0.01 s,
    424 for 0.005 s), all of them during the transient of the column at the west wall in the first 2 s (the item
    on h_max below), and on none for $`a/H = 0.1`$. CG takes on average 31 and at most 32 iterations for
    $`a/H = 0.1`$, and on average 34 and at most 42 for 0.2.
- **Runs with the time centering** (`f_time_center = 1`; the third table above):
  - The growth caused by the time step disappears. The leading wave of $`a/H = 0.2`$ reaches its maximum,
    $`2.044a`$ at 65 s for Δt = 0.02 s and $`2.061a`$ at 70 s for 0.01 s, and then drops by $`0.013a`$ and
    $`0.006a`$ until 90 s. The two time steps differ at 90 s by $`0.025a`$ (1.2 %), one 11th of the
    difference of $`0.290a`$ without the time centering. There are 9 crests, as in the run without it with
    Δt = 0.005 s.
  - The height at 90 s agrees with the linear extrapolation from the two finer time steps (0.01 and 0.005 s) of the
    runs without the time centering, $`2.065a`$, and is 1.2–1.6 % below the quadratic extrapolation from the three
    time steps, $`2.09a`$ (extrapolating the two time-centered runs with a difference proportional to the square of
    the time step gives $`2.064a`$). The reading is that the coarsest time step of the runs without the time
    centering, where the growth is large, pulls the quadratic extrapolation up. The height is 2.2 % (Δt = 0.01 s)
    and 2.6 % (extrapolated) above the $`2.011a`$ of the fully nonlinear theory. From 70 s to 90 s it changes by
    $`−0.013a`$, $`−0.006a`$ and $`−0.003a`$ for Δt = 0.02 s, 0.01 s and the extrapolation: the finer the time step,
    the closer to level.
  - The leading wave travels at the speed of the solitary wave of the one-layer model of its height. The speed
    over 70–90 s agrees with the speed of the formula of the Theory section of
    [test/nhsolitary](../../nhsolitary/en/README.md) to +0.24 % and +0.26 % for Δt = 0.02 and 0.01 s, and is 1.7 %
    slower than $`\sqrt{g(H + \eta_1)}`$.
  - For $`a/H = 0.1`$ (Δt = 0.02 s) the leading wave is $`1.900a`$ at 90 s and $`1.916a`$ at 100 s and still
    growing ($`0.016a`$ in 10 s). It agrees to 0.2–0.3 % with the linear extrapolation from the two time steps
    of the runs without the time centering ($`1.896a`$ at 90 s, $`1.911a`$ at 100 s). It has not reached
    $`2a`$, and the asymptote cannot be compared within the length of this channel.
  - The run of $`a/H = 0.2`$ that also has the advective terms of the vertical acceleration reaches its maximum,
    $`1.872a`$ at 55 s for Δt = 0.02 s and $`1.883a`$ at 60 s for 0.01 s, and is $`1.839a`$ and
    $`1.859a`$ at 90 s. The large growth of the runs with the advective terms alone ($`2.68a`$ at 90 s with the
    time step of the regression) disappears. The height at 90 s is close to the linear extrapolation from the two
    finer time steps of the runs with the advective terms alone, $`1.84a`$, and 3 % below the quadratic
    extrapolation from the three time steps, $`1.91a`$. It is 7–9 % below the $`2.011a`$ of the fully nonlinear
    theory: the difference from the theory is larger than without the advective terms (+2.2 to +2.6 %). The
    speed over 70–90 s agrees with the speed of the solitary wave of the formula with the advective terms to
    +0.21 % and +0.23 %.
  - No run with another grid was made, so the differences from the asymptote of the theory (+2.2 to +2.6 %
    without the advective terms, −7 to −9 % with them) cannot be separated into the part of the equations
    (the dispersion coefficient of the one-layer model, the treatment of the advective terms of the vertical
    acceleration) and the part of the grid (Δx = H/4).
  - CG takes on average 31 and at most 33 iterations for $`a/H = 0.1`$, on average 34 and at most 41 for 0.2 and
    on average 33 and at most 40 together with the advective terms, as without the time centering. The limit on the
    advective terms (`nh_adv_gmax`) acts on 120 cell-steps (240 for Δt = 0.01 s), the same as without the time
    centering.
- The hydrostatic run stays a bore, and a small crest of constant height ($`1.17a`$–$`1.21a`$ after 30 s) remains at the
  front. A bore of the shallow water equations has height $`a`$ and no crest, so this is an overshoot of the
  discretization. The speed is 1.6 % faster than the bore theory.
- The second-half fit of `Bore.py` also includes the outputs at 95 and 100 s, when the front has reached the east wall, so
  it prints 1.118 for the speed with $`a/H = 0.2`$. The table above gives the values of `Fig.py`, without the wall.
- The non-hydrostatic solver takes on average 31 and at most 33 CG iterations over the 5000 steps, and no step fails to
  converge (screen output of `./Run.sh`).

![Results: the judged values of Log.txt compared with the reference](figs/result_log.webp)

**Figure 3** The judged values of `Log.txt`. (a) Largest depth in the domain, h_max. The dashed line is $`H + 2a`$.
(b) Largest velocity in the domain, V_max. (c) Largest difference from the reference for each column, Runge included (in
units of the last printed digit). The grey band is the tolerance (a difference of 0 only).

| Judged item | Value |
|---|---|
| Rows compared | 101 rows (every 1 s over 0–100 s); numbers of rows and columns agree with the reference |
| Difference from the reference | 0 in all seven columns (S, Runge, ex_flux, Cn_max, h_max, V_max, Q_max): every digit agrees. `Run.sh` prints `PASS: result/Log.txt (identical)` and passes |
| S (domain-mean depth) | 1.02222222222222 m at all times (the amount of water is kept to every printed digit) |
| h_max (100 s) | 1.2067 m (the same as the leading-wave height $`2.067a`$) |

- h_max shows 1.1384 m at t = 1 s and returns to 1.1000 m at 2 s. This is a transient of the column at the west wall
  that lasts less than 1 s. The wall cells are also given the eastward initial velocity, so while the expansion wave leaves
  the wall, the column at the wall rises to 1.12–1.14 m for 0.7–1.0 s only, and the column just east of it drops to
  0.95 m. It does not appear in the hydrostatic configuration. It does not affect the analysis of the front of the step
  (x = 100 m).

## Limitations

- The height and speed of the leading wave are only compared with the values of the Theory section; they are not judged.
  The regression looks at the domain maxima and the mean depth in `Log.txt`, not at the shape of the train itself.
- Only a flat, frictionless channel of uniform width. The friction of a bore running up a river and changes of river width
  and depth are not exercised by this check.
- Only steps that do not break ($`a/H \le 0.2`$). When the step is larger and its front breaks, the breaking switch is
  needed ([test/nhbreak](../../nhbreak/en/README.md)).
- The height of the leading wave changes with the time step (section Results; a part proportional to the time step
  and a part proportional to its square). The height of the regression
  configuration (Courant number 0.3) cannot be compared directly with the asymptote of the theory. With the time
  centering (`f_time_center = 1`) the difference between the time steps falls to 1.2 % (section Results), but those runs
  are not judged. Convergence with other grids (Δx = H/4 here) is not checked by this case.
- The runs with the advective terms of the vertical acceleration (`f_nh_advection = 1`) only compare the two steps on
  this grid and are not judged. Their growth caused by the time step is larger than without the terms. Together
  with the time centering the growth disappears, and the leading wave is 7–9 % below the fully nonlinear theory
  (section Results).
- The dispersion of the one-layer correction departs from real waves by a few per cent for short waves with $`kH`$ of 1–2
  (users guide, section 2). The shorter waves at the back of the train are the more affected.

## How to run

```
make
./Run.sh                   # serial (about 10 min of CPU on one thread); compares Log.txt with the reference (ULP = 0)
./Run_MPI.sh 2             # MPI (2 ranks; 4 ranks with ./Run_MPI.sh 4)
./encflow param20.txt      # a/H = 0.2 (writes result_20/; about 11 min of CPU; not judged)
./encflow param_h.txt      # hydrostatic (writes result_h/; about 7 min of CPU; not judged)
                           # half and a quarter of the time step: set dt to 0.01 or 0.005 in param.txt or param20.txt
                           # and run (2 and 4 times the number of steps)
                           # with the advective terms of the vertical acceleration: add f_nh_advection = 1 to &list_enc of
                           # param.txt or param20.txt and run
                           # with the time centering: add f_time_center = 1 at the same place and run
./Bore.py                  # table of position, height and crest count of the leading wave (result, result_20, result_h)
python3 Fig.py             # draws Figures 1-3 into figs/ (English version: python3 Fig.py en, into en/figs/)
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of CLAUDE.md).
`Fig.py` leaves out the series of `result_20/` and `result_h/` when they are missing.

| File | Content |
|---|---|
| `param.txt` | parameters of the regression case (non-hydrostatic, a/H = 0.1) |
| `param20.txt`, `param_h.txt` | runs for comparison (a/H = 0.2, hydrostatic) |
| `Run.sh`, `Run_MPI.sh` | run and comparison with the reference |
| `reference/` | the `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Bore.py` | tabulates, from the depth along the centre row, the front position, the position and height of the leading wave, the crest count and the second-half speed. Also prints the height of the leading wave of fully nonlinear theory (`el06_lead`) |
| `Fig.py` | Figures 1–3 (uses the functions of `Bore.py`) |
| `result/` | results (`Log.txt`, depth every 5 s, `probes/`) |

## Related documents

- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md), sections 1 and 2 — frequency dispersion and the dispersion relation of the one-layer model; section 7 — advective terms of the vertical acceleration
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — list of `f_nonhydrostatic` and `f_hcap_upwind`
- [The ENC grid](../../../docs/en/users_guide/encgrid.md), section 6 — time integration and the time centering (`f_time_center`)
- [Limits of the hydrostatic approximation](../../../docs/en/users_guide/shallow_water.md#hydrostatic) — what the shallow water equations cannot represent (shows the figure of this case)
- developer.md §69.8 (this case), §68.7 and §68.38 (upwind edge depth and the setting of the hydrostatic configuration), §114 (values for a/H = 0.2),
  §165 (lower bound of the leading wave, growth caused by the time step, and the advective terms of the vertical acceleration),
  §166 (time centering)
- Open items [00bk](../../../docs/handoff/00bk.md) (what remains for the advective terms of the vertical acceleration) and
  [00bj](../../../docs/handoff/00bj.md) (what remains for the time centering)
- [test/nhsolitary](../../nhsolitary/en/README.md), [test/nhshelf](../../nhshelf/en/README.md), [test/nhbreak](../../nhbreak/en/README.md),
  [test/nhwave_nh](../../nhwave_nh/en/README.md), [test/dambreak](../../dambreak/en/README.md)

## References

[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (mass and momentum balance across a bore)
[^gurevich74]: Gurevich, A. V. and Pitaevskii, L. P. (1974): Nonstationary structure of a collisionless shock wave. *Sov. Phys. JETP*, 38, 291–297. (leading wave 2a of the KdV undular bore)
[^el06]: El, G. A., Grimshaw, R. H. J. and Smyth, N. F. (2006): Unsteady undular bores in fully nonlinear shallow-water theory. *Phys. Fluids*, 18, 027104. (undular bore in fully nonlinear shallow water theory; the height of the leading solitary wave is Eq. (54))
