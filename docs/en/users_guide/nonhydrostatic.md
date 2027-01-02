# Non-hydrostatic correction (one-layer model) (supplement to the shallow water chapter)

> English mirror of docs/users_guide/nonhydrostatic.md. The Japanese file is the master copy.

[Back to the shallow water chapter](swflow.md) | [Back to the user's guide index](../users_guide.md)

This page explains the equations, the algorithm and the range of validity of
the research option "one-layer non-hydrostatic correction"
(`f_nonhydrostatic = 1`) of the shallow water computation. It gives the
ideas behind the parameters (`nh_*`, `f_nh_*`) listed under
"Non-hydrostatic correction (research option)" in the
[shallow water chapter](swflow.md), in enough detail to understand what the
settings mean. The design history, the alternatives considered and the
numerical experiments (for developers) are in docs/nonhydrostatic_plan.md
and docs/developer.md §69 (in Japanese). The models and papers the
implementation drew on are listed in §10. Settings for each purpose, what the
correction cannot do and the limits of its accuracy are in §8.

**Contents**

1. [Why non-hydrostatic: frequency dispersion](#1-why-non-hydrostatic-frequency-dispersion)
2. [Equations of the one-layer non-hydrostatic model](#2-equations-of-the-one-layer-non-hydrostatic-model)
3. [Algorithm: projection at the end of the step (fractional step)](#3-algorithm-projection-at-the-end-of-the-step-fractional-step)
4. [Where the correction degrades to hydrostatic (mask)](#4-where-the-correction-degrades-to-hydrostatic-mask)
5. [Active set: solving only where needed (`f_nh_adaptive = 1`)](#5-active-set-solving-only-where-needed-f_nh_adaptive--1)
6. [Wave breaking (`f_nh_breaking`, `nh_break_visc`)](#6-wave-breaking-f_nh_breaking-nh_break_visc)
7. [Bottom-slope terms (`f_nh_slope`), moving bottom (`f_nh_bottom`) and advective terms of the vertical acceleration (`f_nh_advection`)](#7-bottom-slope-terms-f_nh_slope-moving-bottom-f_nh_bottom-and-advective-terms-of-the-vertical-acceleration-f_nh_advection)
8. [Range of validity and practical points](#8-range-of-validity-and-practical-points)
9. [Changes that altered results (for comparing with earlier versions)](#9-changes-that-altered-results-for-comparing-with-earlier-versions)
10. [Models and literature the implementation drew on](#10-models-and-literature-the-implementation-drew-on)

## 1. Why non-hydrostatic: frequency dispersion

The hydrostatic shallow water equations (SWE) assume that pressure is
proportional to the depth below the surface (vertical acceleration is
neglected), and on a flat bed the phase speed of small linear waves is
$`\sqrt{gH}`$ whatever the wavelength. The true dispersion relation of
surface waves is

```math
\omega^2 = g\,k\,\tanh(kH)
```

and, as its shallow-water expansion $`\omega^2 = gHk^2\,[1 - (kH)^2/3 + \cdots]`$
shows, **shorter waves travel more slowly** (frequency dispersion).
Phenomena in which this is essential cannot be reproduced by the SWE in
principle:

- soliton fission and undular bores of tsunamis running up rivers (the
  competition between nonlinear steepening and dispersion),
- generation and near-field propagation of landslide tsunamis (the horizontal
  scale of the source is not large compared with the depth),
- solitary waves and weak bores in reservoirs and ponds.

Rainfall runoff, river floods, inundation, storm surges and ordinary
long-wave tsunamis do not need it. The default is the hydrostatic ENC; when
the option is off no array is allocated and nothing is called, so the
results are bitwise identical to before.
An elementary account of where the hydrostatic assumption breaks down is
in the primer, under
[Limits of the hydrostatic approximation](shallow_water.md#hydrostatic).
The difference between deep-water, intermediate and long waves is explained
in the [primer on waves and currents on the coast](coastal_waves.md#deep-shallow).

### Numerical versus physical dispersion

A finite-difference grid has
"numerical dispersion" of its own: on a one-dimensional C grid the long-wave
expansion is $`\omega^2 = gHk^2\,[1 - (k\Delta x)^2/12 + \cdots]`$. Compared
with the physical dispersion of the one-layer model,
$`[1 - (kH)^2/4 + \cdots]`$, **the two are equal at
$`\Delta x = \sqrt{3}\,H \approx 1.7H`$**.

| $`\Delta x / H`$ | numerical / physical dispersion |
|---:|---:|
| 2.0 | 1.33 |
| 1.0 | 0.33 |
| 0.5 | 0.083 |
| 0.25 | 0.021 |

On a grid with $`\Delta x > 1.7H`$ the correction is buried in numerical
dispersion and meaningless; **practical use assumes $`\Delta x \lesssim H/2`$**
(for a tsunami running up a 10 m deep river, $`\Delta x \approx`$ 2.5–5 m).
The cost is set by this resolution requirement rather than by the solver.
The measured numerical dispersion of the ENC grid ([test/nhwave](../../../test/nhwave/en/README.md)) is +0.07 to +0.33% in the period relative to the continuous theory
($`k\Delta x`$ = 0.13–0.18), clearly distinguishable from the target of the
one-layer model (12% at $`kH = 1`$).

## 2. Equations of the one-layer non-hydrostatic model

![Vertical structure, time step and mask of the one-layer model](../../figs/nonhydro_scheme_en.svg)

**Figure 1:** Vertical structure, procedure of a time step and active set of the one-layer model (schematic). (a) Vertical-velocity arrows start at the water surface and bed. The triangle on a separate axis shows the non-hydrostatic component q at the dashed vertical section: linear from zero at the surface to q_b at the bed. (b) The flat-bed baseline proceeds from the hydrostatic predictor through projection to continuity. See §7 for extensions with bed slope and bed acceleration. (c) A single-grid example: select seeds among the candidate cells, then expand the margin around them. On a nested child boundary strip, φ supplied by the parent is treated as known (`nest_nh = 1`, the default).

### Derivation of the equations

The variables are those of figure 1 (a): $`h`$ depth, $`z_b`$ bottom,
$`\eta = z_b + h`$ surface, $`\mathbf{u}`$ depth-averaged horizontal velocity,
$`q(z)`$ the deviation from hydrostatic pressure (non-hydrostatic pressure).
The one-layer model assumes **$`q`$ linear in the vertical** (0 at the
surface, $`q_b`$ at the bottom) and represents the vertical velocity by the
mean of its surface value $`w_s`$ and bottom value $`w_b`$ (the same
approximation as the Keller-box one-layer model)[^sz03].

**Vertical momentum.** The layer-averaged vertical acceleration is driven by
the non-hydrostatic pressure at the bottom (density 1; the part of the vertical
acceleration carried by the flow, the advective part, is omitted, and its effect is
described under "[The omitted advective part](#the-omitted-advective-part)" below).

```math
h\,\frac{\partial \bar w}{\partial t} = q_b,
\qquad
\bar w = \frac{w_s + w_b}{2}
```

**Kinematic conditions and continuity within the layer.** From
$`w_s = \partial\eta/\partial t + \mathbf{u}\cdot\nabla\eta`$,
$`w_b = \partial z_b/\partial t + \mathbf{u}\cdot\nabla z_b`$ and
$`w_s - w_b = -h\,\nabla\cdot\mathbf{u}`$,

```math
\bar w = -\frac{h}{2}\,\nabla\cdot\mathbf{u}
+ \mathbf{u}\cdot\nabla z_b + \frac{\partial z_b}{\partial t}
```

**Horizontal momentum.** Averaging the horizontal gradient of the
non-hydrostatic pressure over the depth (Leibniz rule, $`q = 0`$ at the
surface) gives

```math
\frac{\partial \mathbf{u}}{\partial t} + \cdots
= \underbrace{-\,g\nabla\eta - \cdots}_{\text{hydrostatic part } \mathbf{a}^{*}}
\;-\;\frac{1}{2}\nabla q_b \;-\; \frac{q_b}{2h}\,\nabla\bigl(h + 2 z_b\bigr)
```

**The potential φ.** With $`\phi := -q_b/2`$, $`h`$ frozen within the step and
the vertical momentum written with the acceleration
$`\mathbf{a} = \partial\mathbf{u}/\partial t`$,

```math
\boxed{\;
\mathbf{a} = \mathbf{a}^{*} + \nabla\phi + \frac{\phi}{h}\nabla(h + 2z_b),
\qquad
\phi = \frac{h^2}{4}\,\nabla\cdot\mathbf{a}
\;-\;\frac{h}{2}\,\mathbf{a}\cdot\nabla z_b
\;-\;\frac{h}{2}\,\ddot z_b
\;}
```

The three terms on the right correspond to **Version 1 (flat bed; the
default)**, **the bottom-slope terms (`f_nh_slope = 1`)** and **the
moving-bottom acceleration term (`f_nh_bottom = 1`)** (§7). On a flat bed,
with $`\beta := h^2/4`$,

```math
\phi = \beta\,\nabla\cdot\mathbf{a},
\qquad
\mathbf{a} = \mathbf{a}^{*} + \nabla\phi
\;\;\Longrightarrow\;\;
\bigl(1 - \beta\nabla^2\bigr)\,\phi = \beta\,\nabla\cdot\mathbf{a}^{*}
```

That is, the non-hydrostatic correction applies an **implicit dispersive
filter** to the hydrostatic acceleration $`\mathbf{a}^{*}`$. For a Fourier
mode $`\hat a = \hat a^{*}/(1 + (kH)^2/4)`$: the filter damps (never
amplifies) the acceleration of short waves, so it creates no new fast waves
and the CFL condition is unchanged.

### Dispersion relation

On a flat bed, linearised,
$`\partial u/\partial t = -g\,\partial\eta/\partial x + \partial\phi/\partial x`$,
$`\phi = (H^2/4)\,\partial^2 u/\partial x\partial t`$ and
$`\partial\eta/\partial t = -H\,\partial u/\partial x`$ give

```math
\omega^2 = \frac{gHk^2}{1 + (kH)^2/4}
```

![Dispersion relation and bottom-motion filter](../../figs/nonhydro_dispersion_en.svg)

**Figure 2:** Linear-wave dispersion and the bottom-displacement filter. (a) Dimensionless phase speed over a flat bed; (b) transfer from bed displacement to the water surface. kH is wavenumber times depth. Legends identify each model and its curve formula. The pale-blue band in (a) marks kH ≲ 2, where the phase-speed error stays within 3 %. The green dashed curve in (b) is the comparison using an unsmoothed bottom-acceleration source; it changes sign at kH > 2 (§7).

Figure 2 (a) compares this with the exact solution. The phase-speed error is
+0.9 / +2.5 / +1.8 / −3.7 % at $`kH = 0.5 / 1 / 2 / 3`$, with a maximum of +3.0 % at $`kH \approx 1.4`$. A quadratic pressure
profile (Green–Naghdi type, $`1/(1 + (kH)^2/3)`$)[^jeschke17] is
more accurate at $`kH = 0.5 / 1`$ (−0.06 / −0.76 %) but degrades to −5.7 / −13 % at
$`kH = 2 / 3`$, and in a projection method its time derivative becomes
ambiguous. For the trailing waves of soliton fission ($`kH`$ = 1–2) the linear
profile is not worse, and it needs only one scalar, so **the linear profile
$`\beta = h^2/4`$ is used**.

### The omitted advective part

The vertical momentum equation above takes the layer-averaged vertical acceleration
as the local rate of change $`\partial\bar w/\partial t`$. The vertical acceleration including the part carried by
the flow (advection) is, on a flat bed,

```math
\frac{D\bar w}{Dt}
= -\frac{h}{2}\left[\,\nabla\cdot\frac{\partial\mathbf{u}}{\partial t}
+ \mathbf{u}\cdot\nabla\,(\nabla\cdot\mathbf{u}) - (\nabla\cdot\mathbf{u})^2\right]
```

The ENCflow correction keeps only the first term in the brackets (the $`\mathbf{a}`$ in
$`\phi = \beta\,\nabla\cdot\mathbf{a}`$ is the local rate of change of the velocity
$`\partial\mathbf{u}/\partial t`$: the hydrostatic acceleration $`\mathbf{a}^{*}`$, which includes advection, plus
the correction). Omitting the second and third terms is a simplification made by ENCflow; `f_nh_advection = 1` puts
these two terms in (§7; omitted by default). With all three terms, and
with the Version 2 pressure term $`(\phi/h)\nabla h`$ in the horizontal momentum, the equations become the
Serre / Green–Naghdi equations[^serre53][^gn76] with the dispersion coefficient 1/3 replaced by 1/4. Small-amplitude
waves on water at rest (the dispersion relation above) are determined by the first term alone. The two omitted terms
matter for waves on a current and for waves of large amplitude.

**Waves on a current.** For a small-amplitude wave on a uniform current $`U_0`$ the hydrostatic acceleration is the
sum of advection and the surface slope, $`a^{*} = -U_0\,\partial u/\partial x - g\,\partial\eta/\partial x`$,
and the correction multiplies it by $`1/(1 + (kH)^2/4)`$. Together with the continuity equation
$`(\omega - U_0 k)\,\eta = Hk\,u`$ this gives the dispersion relation

```math
(\omega - U_0 k)\left[\,\omega\left(1 + \frac{(kH)^2}{4}\right) - U_0 k\,\right] = gHk^2
```

This differs from the relation that has the still-water form in the frame moving with the current,
$`(\omega - U_0 k)^2\,(1 + (kH)^2/4) = gHk^2`$ (the one-layer relation with the two omitted terms). At the same
wavenumber, and for $`U_0`$ smaller than the wave speed, the intrinsic angular frequency
$`\sigma = \omega - U_0 k`$ is shifted by the following amount ($`c = \sigma/k`$ is the phase speed in the moving
frame, positive for a wave travelling with the current and negative for a wave travelling against it).

```math
\frac{\Delta\sigma}{\sigma} \approx -\,\frac{U_0}{c}\,\frac{\mu}{2\,(1 + \mu)},
\qquad
\mu = \frac{(kH)^2}{4}
```

A wave of a given period is computed shorter when it travels with the current and longer (faster) when it travels
against it. In [test/nhcurrent](../../../test/nhcurrent/en/README.md) (Froude number 0.16, $`kH \approx 1`$ in still
water) the wavenumbers of the two relations differ by +1.3 % for the following current and −5.2 % for the opposing
current, and the measured wavenumbers agree with the relation above to −0.1 % (following) and −0.7 % (opposing). The
differences from the exact dispersion relation are −0.7 % (following) and −10.9 % (opposing; the −5.4 % error of the
one-layer model and the error of the omitted terms add up in the same direction). The difference is proportional to
$`\mu`$, so it is small for long waves ($`kH \ll 1`$) such as flood waves and the main body of a tsunami, and large
for short waves travelling against a current. A run with `f_nh_advection = 1` follows the relation that has the
still-water form in the frame moving with the current (in the same test the measured wavenumbers agree with it to
−0.06 % for the following current and −1.1 % for the opposing current). The difference from the exact dispersion
relation shrinks to −6.4 % for the opposing current, and widens to −1.9 % for the following current because the
cancellation with the omitted terms is gone.

### Speed of large-amplitude waves and undular bores

![Speed of large-amplitude waves](../../figs/nonhydro_solitary_en.svg)

**Figure 3:** Speed of large-amplitude waves (the curves are the formulas below). (a) Speed $`F = c/\sqrt{g h_0}`$ of a solitary wave of height $`a`$ on still water of depth $`h_0`$. The default relation and the one with the bottom-slope terms stay below $`\sqrt{2.5} \approx 1.58`$ (horizontal dotted line) however high the wave. (b) Lower bound of the height of the leading wave of an undular bore, in units of the step $`h_2 - h_1`$. With the default and with the bottom-slope terms, no solitary wave can keep up with a bore whose Froude number exceeds 1.58 ($`h_2/h_1 > 1.79`$, vertical dotted line). The green band is the leading wave in the theory of undular bores of the Serre equations (1.99–2.01).

**Speed of a solitary wave.** The particle velocity of the wave itself plays the role of the advecting flow. The speed
$`c`$ of a solitary wave of height $`a`$ on still water of depth $`h_0`$ is, with $`\varepsilon = a/h_0`$,
$`F = c/\sqrt{g h_0}`$ and $`s = 1/(1 + \varepsilon)`$ (own derivation, developer.md §165.4),

```math
F^2 = \frac{5\,(1 + 2s)}{3s^3 + 6s^2 + 4s + 2}
\quad (\text{default}),
\qquad
F^2 = \frac{5\,(1 + s)^2}{2\,(1 + 2s + 3s^2 + 4s^3)}
\quad (\text{with the bottom-slope terms})
```

```math
F^2 = \frac{2\,\bigl[\varepsilon - \ln(1 + \varepsilon)\bigr]}{\ln(1 + \varepsilon) - (1 - s^2)/2}
\quad (\text{with the advective terms}),
\qquad
F^2 = 1 + \varepsilon
\quad (\text{with the advective and bottom-slope terms})
```

The solitary wave of the Serre / Green–Naghdi equations has $`F^2 = 1 + \varepsilon`$[^serre53][^el06], and the
relation with the advective terms (`f_nh_advection = 1`) and the bottom-slope terms (`f_nh_slope = 1`) together
coincides with it. For small amplitude the default relation is $`F^2 \approx 1 + \varepsilon - \varepsilon^2/3`$, the
one with the bottom-slope terms $`1 + \varepsilon - \varepsilon^2/4`$ and the one with the advective terms
$`1 + \varepsilon - \varepsilon^2/12`$. With the default relation, the higher the wave, the more it lags, and
$`F < \sqrt{2.5} \approx 1.58`$ however high the wave. The relation with the advective terms has no such bound (figure 3 (a)).

| $`a/h_0`$ | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.75 | 1.0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| default | 1.0472 | 1.0893 | 1.1270 | 1.1608 | 1.1912 | 1.2548 | 1.3047 |
| with the bottom-slope terms (`f_nh_slope = 1`) | 1.0476 | 1.0906 | 1.1295 | 1.1646 | 1.1964 | 1.2632 | 1.3156 |
| with the advective terms (`f_nh_advection = 1`) | 1.0484 | 1.0940 | 1.1370 | 1.1779 | 1.2169 | 1.3071 | 1.3889 |
| $`\sqrt{1 + \varepsilon}`$ (Serre / Green–Naghdi) | 1.0488 | 1.0954 | 1.1402 | 1.1832 | 1.2247 | 1.3229 | 1.4142 |
| difference of the default | −0.15 % | −0.56 % | −1.2 % | −1.9 % | −2.7 % | −5.1 % | −7.7 % |
| difference with the advective terms | −0.04 % | −0.13 % | −0.28 % | −0.45 % | −0.64 % | −1.2 % | −1.8 % |

**The leading wave of an undular bore.** The leading wave of an undular bore (depth $`h_1`$ ahead, $`h_2`$ behind)
cannot travel slower than the bore itself. With the bore speed estimated by the classical hydraulic-jump relation
$`\mathrm{Fr}^2 = (h_2/h_1)(h_2/h_1 + 1)/2`$, the leading wave has to be higher than the solitary wave of that
speed. This lower bound (own estimate) is given below in units of the step $`h_2 - h_1`$ (figure 3 (b)).

| $`h_2/h_1`$ | 1.1 | 1.2 | 1.3 | 1.4 | 1.5 | 1.6 | 1.7 | 1.8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Froude number of the bore | 1.07 | 1.15 | 1.22 | 1.30 | 1.37 | 1.44 | 1.51 | 1.59 |
| default | 1.64 | 1.82 | 2.05 | 2.38 | 2.88 | 3.76 | 5.93 | none |
| with the bottom-slope terms | 1.62 | 1.77 | 1.97 | 2.25 | 2.67 | 3.42 | 5.22 | none |
| with the advective terms | 1.57 | 1.64 | 1.72 | 1.80 | 1.88 | 1.96 | 2.04 | 2.13 |
| solitary wave with $`F^2 = 1 + \varepsilon`$ | 1.55 | 1.60 | 1.65 | 1.70 | 1.75 | 1.80 | 1.85 | 1.90 |

In the theory of undular bores of the Serre equations the leading wave is about 2.0 times the step (1.99–2.01 for
$`h_2/h_1`$ = 1.05–1.43)[^el06]. With the default correction, the larger the step, the higher the leading wave has to
become before it can keep up with the bore, and for $`h_2/h_1 > 1.79`$ (Froude number above 1.58) no solitary wave can
keep up. For undular bores with a Froude number above 1.3, the leading wave is computed higher and later than in
reality because this property comes on top of the absence of damping by breaking (§8, "[Bores](#bores-dam-break-sudden-gate-opening-the-front-of-a-tsunami-running-up-a-river)"). With `f_nh_advection = 1` the
lower bound drops to 1.6–2.1 times the step, and the limit beyond which no solitary wave can keep up disappears.

## 3. Algorithm: projection at the end of the step (fractional step)

As in figure 1 (b), each step has three stages.

1. **Hydrostatic predictor (unchanged).** The momentum equation (adaptive
   Runge–Kutta, momentum-conservative advection, friction, levees,
   structures, boundary conditions) is solved as before, giving the edge
   velocities $`u^{*}_e`$ and fluxes.
2. **Projection (`nh_project`; only when enabled).** From the total
   hydrostatic acceleration of the step
   $`a^{*}_e = (u^{*}_e - u^{n}_e)/\Delta t`$ (which includes advection,
   friction and the RK stages), the cell potential $`\phi`$ is solved
   iteratively, the edge velocities are corrected and the fluxes rebuilt.
3. **Continuity (unchanged).** The depth is updated with the corrected
   fluxes. Both cells see the same flux, so mass conservation stays exact.

### Discrete form

The edge-to-cell divergence $`D`$ is weighted by the per-direction passage widths $`l_k`$ of the
ENC grid (a static width for each of the 8 directions; $`A = \Delta x\Delta y`$), and the cell-to-edge gradient $`G`$
uses the same difference as the pressure term (distance between cell centres $`L_k`$). Unlike the momentum and
continuity equations, the projection does not move the diagonal width blocked by a wall to the axis edges
([Passage width](passage_width.md#4-reassignment----handing-blocked-shares-back-to-open-directions)); an edge across a wall
is simply dropped.

```math
(D\,a)_i = \sum_{k=1}^{8} \pm\,a_k\,\frac{l_k}{A},
\qquad
(G\,\phi)_e = \frac{\phi_n - \phi_c}{L_k}
```

The equation to solve is a nine-point linear system per cell $`i`$
($`\beta_i = (h_i^n)^2/4`$ is frozen within the step; the sum runs over the
non-hydrostatic edges only).

```math
\phi_i - \beta_i \sum_{k} w_k\,(\phi_{n_k} - \phi_i) = \beta_i\,(D a^{*})_i,
\qquad
w_k = \frac{l_k}{A\,L_k}
```

Multiplied by $`1/\beta_i`$, the form
$`\phi_i/\beta_i + \sum_k w_k(\phi_i - \phi_{n_k}) = (Da^{*})_i`$ is symmetric
positive definite. The correction is

```math
u^{n+1}_e = u^{*}_e + \Delta t\,\frac{\phi_n - \phi_c}{L_k},
\qquad
mn_e = u^{n+1}_e\,h_e
```

where $`h_e`$ is exactly the edge depth the momentum equation used for its
face flux. In the one-dimensional flat-bed linear analysis the semi-discrete
dispersion relation is **exactly**
$`\omega^2 = gH\Lambda/(1 + \beta\Lambda)`$ ($`\Lambda`$: eigenvalue of the
discrete Laplacian); in [test/nhwave_nh](../../../test/nhwave_nh/en/README.md) the periods of the middle row for $`kH`$ = 0.25–2 match
the theory within 0.12%.

### Solver and iteration counts

The equations above are simultaneous linear equations, one for each cell to be solved, and are solved by an iterative
method at every step. `nh_solver` selects the method.

| `nh_solver` | Method | With the bottom-slope terms (`f_nh_slope = 1`; §7) | Use |
|---|---|---|---|
| 3 (default) | the conjugate gradient method[^hestenes52] with diagonal preconditioning | the equations including the slope terms are solved once, by the BiCGStab method[^vorst92] with the same preconditioning | ordinary runs |
| 2 | the conjugate gradient method (CG) without preconditioning | the flat-bed equations are solved by CG, the slope terms are added to the right-hand side, and this is repeated (Picard iteration) | reproducing the results of earlier versions |
| 1 | the Jacobi method | the equations including the slope terms are solved | comparison |

**Preconditioning** turns the equations into a form with the same answer that the iteration solves sooner. The number of
iterations is governed by the **condition number** of the matrix (the ratio $`\kappa`$ of the largest to the smallest
eigenvalue); for the conjugate gradient method it is roughly proportional to $`\sqrt{\kappa}`$.

- At uniform depth, $`\kappa \approx 1 + \beta\Lambda_{\max} = 1 + (H/\Delta x)^2`$ because of the identity term (on
  square cells the largest eigenvalue of the discrete Laplacian is $`\Lambda_{\max} = 4/\Delta x^2`$), and it does not
  depend on the number of cells.
- Where the depth varies strongly in space, the coefficient $`1/\beta = 4/h^2`$ of the identity term varies too, and the
  condition number without preconditioning grows to the order of the square of the ratio of the largest to the smallest
  depth of the solved cells, $`(h_{\max}/h_{\min})^2`$ ($`h_{\min}`$ goes down to `nh_hmin`). This is why runs that solve
  the shallow water at a shoreline together with a deep lake or sea need many iterations with `nh_solver = 2`.
- **Diagonal preconditioning** divides the residual of each row by its diagonal coefficient before choosing the next search
  direction (also called Jacobi preconditioning). This removes the variation of the coefficients: the condition number then
  depends on the largest depth only and does not exceed $`2 + 1.5\,(h_{\max}/\Delta x)^2`$ (square cells; an upper bound
  derived from the sum of the weights, $`\sum_k w_k \le 3/\Delta x^2`$). For symmetric positive definite matrices, dividing
  by the diagonal is known to be close to the best choice among all rescalings of the rows and columns[^sluis69].

When the matrix is set up for a grid ($`\Delta x`$ = 5 m) on a slope of 0.4 that descends to a depth of 40 m, with a depth of
0.1 m in the shallowest cell (a trial calculation), the condition number is 150,000 without preconditioning and 66 with the
diagonal preconditioning. With the bottom-slope terms the matrix is no longer symmetric and the conjugate gradient method
cannot be used. The BiCGStab method also works for matrices that are not symmetric but, unlike the conjugate gradient
method, it is not guaranteed to converge. With the coefficients of ENCflow the diagonal is always positive (at least 1 in
the form multiplied by $`\beta_i`$), so the diagonal preconditioning can always be formed.

The mean number of iterations per step is as follows.

| Calculation | 3 (default) | 2 |
|---|---:|---:|
| verification cases and examples on a flat bed | 14–83 | 13–83 |
| a breaking wave running up a slope ([test/nhbreak](../../../test/nhbreak/en/README.md)) | 29 | 104 |
| a fault tsunami in 2000 m of water ([examples/tsunami_fault](../../../examples/tsunami_fault/en/README.md), with the acceleration term) | 14 | 215 |
| landslide tsunamis in depths of 0.1–40 m ([examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md), with the bottom-slope terms) | 37–83 | 630–1,760 |

Where the depth is almost uniform the two counts are nearly the same, and they grow roughly in proportion to
$`H/\Delta x`$ (in the example of bores in a meandering flume,
[tsunami_meander](../../../examples/tsunami_meander/en/README.md), from 82 to 157 on average when the grid is refined from
2 cm to 1 cm). One iteration of the BiCGStab method computes two matrix-vector products. The Jacobi method converges
slowly for $`\Delta x \ll H`$ (416 sweeps on average in test/nhwave_nh, with some steps stopping at the cap of 500) and is
kept for comparison.

Convergence is judged by the root of the sum of squares of the residual (the mismatch left when the computed $`\phi`$ is put
into the equations): it has to fall to `nh_tol` (1e-6 by default) times that of the right-hand side. Method 3 measures the
residual in the units of $`\phi`$ (the form above, multiplied by $`\beta_i`$). Method 2 measures it in the form multiplied by
$`1/\beta_i`$, which gives more weight to the residual of shallow cells and less to that of deep cells.

A step in which the iteration has not converged within `nh_itmax` iterations (500 by default) prints a warning
(`swflow_enc_nh: CG did not converge in 500 iterations`; `BiCGStab did not converge in …` for the BiCGStab method) and
continues with the solution reached so far. If the warning keeps appearing, raise the cap; when the default 3 does not
converge, 2 can be tried as well. The mean and maximum iteration counts and the number of steps that did not converge are
printed at the end of the run (`swflow_enc_nh: steps …, iterations avg … max …, … not converged …`; with settings that solve
the equations several times in a step, the counts are the totals of the step).

Inner products are
deterministic sums of row partial sums in a fixed order, so **with the same
executable the results are bitwise identical for any number of threads and
MPI ranks** ([Parallel execution](parallel.md)). Earlier versions in which this
did not hold for runs with the bottom-slope terms (`f_nh_slope = 1`) are listed
in the table of §9.
Communication inside the iteration is one halo exchange per matrix-vector
product plus the reduction of the inner products.

### Why once, at the end of the step

(1) Inside the Runge–Kutta stages the
iterative solve would run once per stage and would require a two-pass
structure that completes the predictor on all edges first. (2) An "edge-local
implicit correction" (freezing the neighbours' contributions and solving a
scalar per edge) is nothing but the first sweep of a Jacobi iteration on the
elliptic equation and, at the required resolution $`\Delta x \lesssim H/2`$,
delivers only 1/3–1/9 of the target correction (linear analysis;
developer.md §69, plan §4). An elliptic correction acts on the neighbourhood
simultaneously, so it has to be iterated.

### Cost

Solved on the whole domain, the computation time compares with that of the hydrostatic run as follows (default
`nh_solver = 3`).

| Calculation | Iterations (mean per step) | Times the hydrostatic run |
|---|---:|---:|
| standing wave ([test/nhwave_nh](../../../test/nhwave_nh/en/README.md); $`10^4`$ cells, one thread) | 52 | 1.2 |
| collapse of a circular mound (supplement of the [wave tutorial](../../../tutorials/wave/en/README.md); depth 1 m, $`\Delta x`$ = 0.29 m, 0.14 m) | 29, 75 | 1.4, 2.5 |
| bores in a meandering flume ([examples/tsunami_meander](../../../examples/tsunami_meander/en/README.md)) | 73–82 | 1.4–2.5 |
| fault tsunami ([examples/tsunami_fault](../../../examples/tsunami_fault/en/README.md), with the acceleration term) | 14 | 1.2 |
| landslide tsunamis ([examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md), with the bottom-slope terms, without and with the acceleration term) | 37–83 | 1.1–1.5 |

With `nh_solver = 2` the factor is 1.8 for the fault tsunami and 2.5–5.3 for the landslide tsunamis, which need many
iterations. With the active set (§5) the regions of long waves, steady flow and inundation carry no cost.
Memory is added only when the non-hydrostatic correction is used: the arrays for the iteration take about 11 real numbers
per cell (about 14 with the bottom-slope terms).

## 4. Where the correction degrades to hydrostatic (mask)

![Shore-normal section: where the correction is solved and where it falls back to hydrostatic](../../figs/nonhydro_zones_en.svg)

**Figure 4:** A shore-normal section: where the correction is solved and where it falls back to hydrostatic (schematic; the bathymetry and the wave are illustrative). The top bar shows the treatment by location. From the left: a forced boundary and its margin (§4), the candidate cells solved non-hydrostatically (§4; the blue bar below is the range solved by the active set, §5), breaking cells and their margin (§6), water shallower than `nh_hmin` (§4) and dry cells. Where the correction falls back to hydrostatic, $`\phi = 0`$ and the shallow water equations are computed unchanged.

As in figures 1 (c) and 4, the non-hydrostatic correction is solved only on the
**candidate cells** that satisfy all of the following; elsewhere $`\phi = 0`$
(hydrostatic). Edges touching a cell outside the mask are not corrected (an
edge is as valid as the less valid of its two cells).

| Condition | Reason |
|---|---|
| valid cell ($`x > 0`$) and not in the sea mask (`sw`) | cells forced by the tide stay hydrostatic |
| $`h \ge`$ `nh_hmin` (default 0.1 m) | wet/dry fronts, very shallow water and bores after breaking are treated hydrostatically (dissipated as bores by the momentum-conservative advection) |
| no buildings (`gv = 1`), no sub-grid channel width or cross-section σ | the operator does not include them, so such cells are excluded with every setting (also with `f_nh_slope` and the other options) |
| not a breaking cell or its margin (§6) | the one-layer model cannot represent breaking, so it switches to hydrostatic |
| not within `nh_bc_margin` cells of a forced boundary (prescribed-stage cells, and cells with reach-inflow, free-outflow, radiation or lateral Neumann faces; with 0, $`\max(2, \lceil 2H/\min(\Delta x, \Delta y)\rceil)`$ from the maximum initial depth $`H`$ over valid cells) | prescribed fluxes and stages interfere with the projection and blow up at the boundary |
| in a nested child grid, not in the band | with `nest_nh = 1` (the default) the band holds the parent's $`\phi`$ as known (Dirichlet) values, with 0 it is hydrostatic ($`\phi = 0`$) ([Nesting](nest.md)) |
| edge: both cells are candidates, the edge is not a wall of a channel levee (breached edges included) or a [seawall](geoinfo.md#seawall), and its passage width is not zero | the momentum equation overwrites the velocity and discharge of a wall edge to close it; adding the correction would carry water across the closed wall |

The intended spatial structure is "offshore and in-river = non-hydrostatic
→ shoaling, breaking, very shallow water = hydrostatic → run-up and
inundation" (figure 4).

### Choosing the size of the water body

The strip next to a forced boundary that stays hydrostatic is called the **margin** of the forced boundary (left end of
figure 4). With the automatic setting (`nh_bc_margin = 0`, the default) its width is about twice the largest initial depth,
whatever the size of the water body: for a depth of 40 m, a little over 80 m from an open edge. Walls have no margin.

Inside the margin, waves travel at the hydrostatic speed. They do not separate by wavelength, so they do not lose height in
that way. In a water body that is narrow for its depth, the waves therefore stay too high even with the correction switched
on. The table below comes from trial runs of a landslide tsunami in a lake 40 m deep
([examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md); the east, north and south edges are open)
with different sizes of the lake. It compares the highest level of the first 40 seconds at four points in the lake with a
run in a lake of 800 m × 800 m (with the bottom-slope terms and the acceleration term).

| Water body | Cells solved non-hydrostatically (share of the wet cells) | Slope failure (A of the example) | Submarine landslide (C of the example) |
|---|---|---|---|
| 600 m × 200 m | 12 % (30 m between the north and south margins) | 28–50 % higher | 11–33 % higher |
| 700 m × 400 m (the example) | 48 % (230 m) | within 1.1 % | within 7.1 % |

In the 600 m × 200 m lake the waves come out between the hydrostatic run and the run in the large lake.

Choose the size in this order.

1. Estimate the width of the margin (twice the largest depth).
2. Move the open edges away until both the source of the waves (a moving bottom, the area of a failure, a hump of the
   initial level, and so on) and the places where you want to read the waveform lie clear of the margins. In the example,
   85 m of water are left between the margin and each side of the 60 m wide slide.
3. Check the share of the cells solved non-hydrostatically on the screen right after the start of the run.

```text
  forced-boundary cells kept hydrostatic (stage / open faces + margin 16 cells)
  wet cells outside this margin, where the correction applies: 48 % (3818 of 8000 cells with h >= nh_hmin)
```

When the share is below 25 %, a warning (`swflow_enc_nh: the correction applies to only …`) is printed. The 25 % is a rule
of thumb of ENCflow's own. The share counts the cells with a depth of at least `nh_hmin` at the start of the run over the
whole water body. Even above 25 %, the wave source and the places of interest stay hydrostatic if they lie in the margin.
Runs that start without water print no share.

Narrowing the margin (a smaller `nh_bc_margin`) is no substitute for a larger water body. In the 600 m × 200 m run of the
table with a margin of 2 cells, the waves later than 45 seconds became about twice as large as in the 800 m × 800 m run at a
point about 50 m from the east edge. The open edges are made to let long waves through, and they appear to reflect part of
the short waves, which travel more slowly.

## 5. Active set: solving only where needed (`f_nh_adaptive = 1`)

In the spirit of the adaptive Runge–Kutta, the iteration runs only on the
cells where dispersion matters (figure 1 (c); the blue bar of figure 4). The Green function of the elliptic correction
$`(1 - \beta\nabla^2)\phi = s`$ is $`\exp(-r/\sqrt{\beta}) = \exp(-2r/H)`$, so
**the e-folding distance is $`H/2`$** and cells more than a few depths away
are effectively unaffected.

**Detector.** The ratio of the correction to the hydrostatic acceleration

```math
\chi_i = \frac{|\beta_i (D a^{*})_i|}{\bar a^{*}_i + |\beta_i (D a^{*})_i|}
\;\approx\; \frac{(kH)^2/4}{1 + (kH)^2/4}
```

($`\bar a^{*}_i`$ is the RMS of $`|a^{*}|`$ over the 8 edges). It does not
depend on the amplitude and is close to zero for long waves and steady flow. With `f_nh_advection = 1` the term $`N`$
of §7, and with `f_nh_bottom = 1` the source of the bottom acceleration, enter the numerator, so it is not zero in a
steady flow whose depth or velocity varies in space, or over a moving bottom. Cells
with $`\chi >`$ `nh_chi_on` (default 0.06, the level of a 3% phase-speed
difference from hydrostatic) become **seeds**. Because a ratio also picks
up round-off-level short waves, an absolute floor `nh_amin` and a floor
`nh_arel` relative to the domain maximum of the correction are applied.
`nh_detector = 2` is the absolute form $`|\beta Da^{*}|/g`$ (for comparison).

**Margin.** The seeds are dilated `nh_margin` times over the 8
neighbours. With 0, the count is
$`\max(2, \lceil 2H_{\max}/\min(\Delta x,\Delta y)\rceil)`$, using the maximum
candidate depth of the step and the smaller grid spacing (about four decay distances $`H/2`$).

**Iteration.** The iteration runs on seeds plus margin only; outside, $`\phi = 0`$
for a single grid. On a nested child boundary strip, the parent supplies known
$`\phi`$ values with `nest_nh = 1` (the default). The active set is decided anew in every step and keeps no state between
steps (the values saved for a restart are under "[Restrictions, restart and nesting](#restrictions-restart-and-nesting)" in §8).

The difference from the whole-domain solution decays exponentially with the
margin: in a hump-wave test (developer.md §69.2) it was 9.4e-4 / 4.0e-4 / 1.0e-4 m for margins of
4 / 8 / 16 cells (0.02–0.2% of the 0.47 m correction).

## 6. Wave breaking (`f_nh_breaking`, `nh_break_visc`)

The one-layer model does not break waves. Run without a switch, a breaking
solitary wave on a beach (the experiment of Synolakis[^synolakis87], $`a/H = 0.28`$, [test/nhbreak](../../../test/nhbreak/en/README.md)) keeps
its shape to the shoreline, then runs up as a thin tongue, and the run-up
$`R/H`$ becomes 0.71 (1.7 times the experimental law 0.42; 1.64 with the edge
depth capped at the mean, `f_hcap_upwind = 1`). As in hybrid Boussinesq models[^tonelli09][^tissier12] and SWASH[^smit13], **cells detected
as breaking are therefore made hydrostatic, so the wave dissipates as a bore
through the momentum-conservative advection** ([Advection
schemes](advection.md)).

### Detection (`nh_break_type`)

| Type | Criterion | Notes |
|---|---|---|
| 1 | surface rise rate $`\partial\eta/\partial t > \alpha\sqrt{gh}`$ ($`\alpha`$ = 0.6; neighbouring cells $`\beta`$ = 0.3; kept until the crest passes) | SWASH type[^smit13]. Has state. It also fires on the grid of [test/nhbreak](../../../test/nhbreak/en/README.md) ($`\Delta x = H/4`$; run-up in table D of that README) |
| 2 | Froude number $`\lvert V\rvert/\sqrt{gh} >`$ `nh_break_fr` (0.6) | local, stateless |
| 3 | surface slope $`\lvert\nabla\eta\rvert >`$ `nh_break_slope` (0.3; maximum over the 8 neighbours) | **default**; local, Galilean invariant, stateless |

### Breaking margin and edge depth

The `nh_break_margin` cells around a breaking cell (0: automatic,
$`\max(2, \lceil 2H/\min(\Delta x, \Delta y)\rceil)`$ from the maximum candidate depth $`H`$ of the step) are also made hydrostatic, so that the non-hydrostatic
pressure does not keep pushing the breaking front: the whole wave up to the
crest is dropped, not only the face. The one-cell spike at a bore front (the
two-cell mean edge depth becomes small at the front; [Advection
schemes](advection.md) §5) turns into a blow-up at the switch, so
**runs with the breaking switch require `f_hcap_upwind = 2`** (not checked at start-up). Runs of undular bores without
the switch do not need it ([test/nhbore](../../../test/nhbore/en/README.md) uses the two-sided mean, 0).

### Dissipation in the breaking zone (`nh_break_visc`)

The switch alone
provides only the dissipation of the bore jump condition and cannot
represent the energy lost by a plunging breaker (the converged run at $`\Delta x = H/8`$ in the table below is +45 %
above the experimental law, and still +18 % with friction $`n = 0.01`$). Breaking cells
(margin included) are given an eddy viscosity

```math
\nu_b = \texttt{nh\_break\_visc}\;B\;h\sqrt{gh}\;|\nabla\eta|,
\qquad
B = \mathrm{clip}\!\left(\frac{|\nabla\eta| - s}{s},\,0,\,1\right),
\quad s = \texttt{nh\_break\_slope}
```

which dissipates through the diffusion term $`\nabla\cdot(\nu\nabla\mathbf{u})`$
of the momentum equation ([Diffusion term](diffusion.md)). It is the $`\nu = B\,\delta_b^2\,h\,\partial\eta/\partial t`$
of Kennedy et al.[^kennedy00] made local and stateless with the kinematics of a
progressive wave, $`\partial\eta/\partial t \approx c\,|\partial\eta/\partial x|`$;
1.44, corresponding to the literature constant $`\delta_b = 1.2`$, is the
reference value (default 0 = off). It acts only with `f_nh_breaking = 1`. $`\nu_b`$ is computed after the projection and
added to the diffusion term of the next step (a lag of one step). The diffusion term is computed for this viscosity
even with `f_diffusion_term = 0`. The added viscosity is capped at the stability limit of the explicit diffusion term,
and the first time it is capped a line is printed to the standard output.

### Run-up heights reached

The table gives the run-up $`R/H`$ of [test/nhbreak](../../../test/nhbreak/en/README.md) (experimental law 0.42). The
test differs from the defaults: `nh_hmin = 0.05` m, `nh_break_slope = 0.2`, `nh_break_margin = 8`. The
$`\Delta x = H/8`$ column is a recorded calculation of test/nhbreak, not re-run with the current code.

| Configuration | $`\Delta x = H/4`$, dt 0.02 | $`\Delta x = H/8`$, Cr 0.07 |
|---|---:|---:|
| hydrostatic | 0.39 (early bore formation on the flat part) | 0.33 |
| non-hydrostatic, no switch | 0.71 | — |
| non-hydrostatic + switch | 0.56 | 0.61 (0.50 with friction $`n`$ = 0.01) |
| same + friction $`n`$ = 0.01 + eddy viscosity 1.44 | — | **0.46** (+9%) |

The 0.56 of the test setting is a cancellation of the time-step error (+10% in the record)
and the numerical dissipation on the flat part (−15% in the record). With time centering (`f_time_center = 1`;
[ENC grid](encgrid.md) §6) the run-up of this configuration is 0.49 whatever the time step (the same as the value
of the run without it extrapolated to zero time step). In the hydrostatic configuration the run-up still falls by
14–17 % when the time step is quartered, even with time centering (see the results of test/nhbreak). **For a quantitative
evaluation of breaking and run-up, check convergence at Cr ≲ 0.1 and
$`\Delta x \lesssim H/8`$, and use friction $`n \approx 0.01`$ together with the
eddy viscosity 1.44.** Even then, run-up heights with breaking carry an
uncertainty of ±10–20%.

## 7. Bottom-slope terms (`f_nh_slope`), moving bottom (`f_nh_bottom`) and advective terms of the vertical acceleration (`f_nh_advection`)

### Bottom-slope terms (Version 2, `f_nh_slope = 1`)

The terms
$`-(h/2)\,\mathbf{a}\cdot\nabla z_b`$ and $`(\phi/h)\nabla(h + 2z_b)`$ of §2 are
added. Using the identity of the 8-direction ENC weights,
$`\sum_k l_k d_k\,\mathbf{n}_k\mathbf{n}_k^{\mathsf T}/(2A) = I`$,
$`\mathbf{a}\cdot\nabla z_b`$ is discretised at the cell, and

```math
\phi_i = \frac{h_i}{4}\sum_k w^d_k\,(h_i - \Delta z_k)\,a_k^{\rm out},
\qquad
a_e = a^{*}_e + \frac{\phi_n - \phi_c}{L_k} + (\phi_c + \phi_n)\,\sigma_e,
\quad
\sigma_e = \frac{\Delta(h + 2z_b)}{2 h_e L_k}
```

(which reduces to $`\beta D a`$ on a flat bed). So that the coefficients do not grow too large at large steps,
$`h_i - \Delta z_k`$ is floored at 0 and $`\sigma_e`$ is limited by $`\lvert\Delta(h + 2z_b)\rvert \le h_e`$ (limits of
ENCflow's own). With the slope terms the matrix is no longer symmetric, so the default `nh_solver = 3` solves the
equations including the slope terms by the BiCGStab method. `nh_solver = 2` solves the flat-bed equations by the conjugate
gradient method, adds the slope terms to the right-hand side and repeats this (Picard iteration); the iterations about
double on a flat bed, and in the landslide-tsunami example with depths of 0.1–40 m the equations are solved 6–28 times per
step on average (§3). On a 1:20 slope and shelf
([test/nhshelf](../../../test/nhshelf/en/README.md)) the difference from Version 1 is about 6% on the leading
crest (2% on the second crest), so the default is 0; it is a research option for abrupt
bathymetry (shelf edges, submarine landslides).

### Moving-bottom acceleration term (`f_nh_bottom = 1`)

When the bottom moves (landslide
tsunami `f_bedslide`, [prescribed bed motion](bedmotion.md), morphological
change, updates of $`z`$ through the API), $`\partial z_b/\partial t`$ itself is
already handled by the hydrostatic part ("move $`z`$ without changing $`h`$, so
the surface rises with it"). What the non-hydrostatic correction adds is the
inertial reaction to accelerating the water column vertically, which gives
the attenuation of short waves when a bottom displacement is mapped to the
surface (the filter $`1/\cosh kH`$ of Kajiura[^kajiura63]). With the naive source
$`-(h/2)\ddot z_b`$ the bottom-to-surface filter is

```math
F_{\rm naive}(k) = \frac{1 - \beta k^2}{1 + \beta k^2}
```

which changes sign for $`kH > 2`$ and is −1 at the grid scale. Coupled with an
inertialess bed layer (Voellmy type) this blew up through a one-step positive
feedback: grid-scale surface disturbance → bed-layer response → $`\ddot z_b`$
→ surface. Therefore half of the source is smoothed with the same Helmholtz
operator,

```math
S_i = -\frac{h_i}{4}\bigl(\ddot z_{b,i} + \ddot z_{s,i}\bigr),
\qquad
(1 + \beta L)\,\ddot z_s = \ddot z_b
\;\;\Longrightarrow\;\;
F(k) = \frac{1}{(1 + \beta k^2)^2}
```

(figure 2 (b)). It matches $`1/\cosh kH`$ up to the $`k^4`$ coefficient, is
non-negative at all wavenumbers and vanishes at the grid scale. $`\ddot z_b`$
is a second difference against the previous step's $`z`$ kept privately by the
module (one-step lag; it responds to every process that moves $`z`$), and one
extra solve is done only in steps in which the bottom moved. For a
Hammack-type[^hammack73] prescribed uplift ([test/nhbottom](../../../test/nhbottom/en/README.md), configuration 1)
the leading wave height is
4.8% above the exact (potential-flow) solution (hydrostatic +46%,
without the acceleration term +17%; the linear theory of the model differs from the exact solution by +3.5%). Coupled with an inertialess bed layer
(configuration 2 of the same case; case C of [examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md)) a
self-excited oscillation trapped at the cut-off frequency $`\sqrt{4g/H}`$ of
the one-layer model remains at the foot of the slope, so do not use the
water level directly above the deposit.

### Advective terms of the vertical acceleration (`f_nh_advection = 1`)

The second and third terms $`N`$ of "[The omitted advective part](#the-omitted-advective-part)" in §2 are added to the
right-hand side of the pressure equation. This takes the layer-averaged vertical acceleration as the derivative
following the flow, $`D\bar w/Dt`$, instead of the local rate of change.

```math
\phi = \beta\,\bigl(\nabla\cdot\mathbf{a} + N\bigr),
\qquad
N = \mathbf{u}\cdot\nabla(\nabla\cdot\mathbf{u}) - (\nabla\cdot\mathbf{u})^2
\;\;\Longrightarrow\;\;
\bigl(1 - \beta\nabla^2\bigr)\,\phi = \beta\,\bigl(\nabla\cdot\mathbf{a}^{*} + N\bigr)
```

The left-hand side of the equation to be solved does not change; $`\beta N`$ is added to the right-hand side. $`N`$ is
computed from the velocity at the start of the step, $`\mathbf{u}^{n}`$, with the divergence $`D`$ of §3 and a central
difference based on the same identity of the 8-direction weights as the bottom-slope terms ($`u^{\rm out}_k`$ is the
outward velocity on edge $`k`$ and $`n_k`$ the cell beyond it).

```math
N_i = \sum_{k=1}^{8} \frac{w^d_k}{2}\,u^{\rm out}_k\,\bigl[(D\mathbf{u})_{n_k} - (D\mathbf{u})_i\bigr] - (D\mathbf{u})_i^{\,2}
```

Because $`\mathbf{a}^{*}`$ is the acceleration over the step, $`N`$ is also taken half a step ahead, by extrapolating
with the value of the previous step: $`\tfrac{3}{2}N^{n} - \tfrac{1}{2}N^{n-1}`$ (second-order Adams–Bashforth). Using
$`N^{n}`$ alone made the part of the amplitude of a wave on a current that changes in proportion to the time step
("[Time step](#time-step)" in §8) larger, and building $`N`$ from the predicted velocity $`\mathbf{u}^{*}`$ was unstable at the
wavelength of the grid spacing (developer.md §165.7). The added terms are the flat-bed part of the vertical
acceleration of the Serre / Green–Naghdi equations[^serre53][^gn76]; the way they are built into the projection
(added to the right-hand side, the extrapolation, and the limit below) is ENCflow's own. Three things change.

- **Waves on a current**: the dispersion relation on a uniform current takes the still-water form in the frame moving
  with the current, $`(\omega - U_0 k)^2\,(1 + (kH)^2/4) = gHk^2`$. In
  [test/nhcurrent](../../../test/nhcurrent/en/README.md) the measured wavenumbers agree with this relation to −0.06 %
  (following current) and −1.1 % (opposing current); without the terms the differences are +1.2 % and −5.9 %.
- **Waves of large amplitude**: the speed of a solitary wave comes close to $`\sqrt{g(h_0 + a)}`$ (table in §2). The
  solitary wave $`a/H = 0.28`$ of [test/nhsolitary](../../../test/nhsolitary/en/README.md) agrees with the relation
  with the advective terms within 0.13 % and travels 0.15–0.42 % slower than $`\sqrt{g(H + a)}`$ (0.9–1.2 % without
  the terms).
- **The leading wave of an undular bore**: the height it needs in order to keep up with the bore (table in §2)
  drops. In the straight flume of [examples/tsunami_meander](../../../examples/tsunami_meander/en/README.md) (bore
  Froude number 1.32) the first wave at 8 m goes from 2.42 to 1.95 times the step (1.31 times in the measurement).

Points to note and limitations:

- **Flat-bed form.** The part carried by the flow along a bottom slope,
  $`\mathbf{u}\cdot\nabla(\mathbf{u}\cdot\nabla z_b)`$, is not included (even together with `f_nh_slope = 1`, only the
  $`N`$ above is added). For short waves on a current over a slope the omitted part remains.
- **The error of the one-layer model itself remains.** A short wave travelling against a current is still computed
  longer than it really is with the advective terms (−6.4 % from the exact dispersion relation for the opposing
  current of [test/nhcurrent](../../../test/nhcurrent/en/README.md)). For a wave travelling with the current the
  cancellation with the omitted terms is gone, and the difference from the exact dispersion relation widens from
  −0.7 % to −1.9 %.
- **With the default time integration the growth of waves caused by the time step (§8) remains, and becomes larger for
  waves of large amplitude.** In
  [test/nhsolitary](../../../test/nhsolitary/en/README.md) the crest of the solitary wave of $`a/H = 0.28`$ at 60 s is
  1.18, 1.05 and 1.00 times its initial value for Δt = 0.02, 0.01 and 0.005 s (1.10, 1.02 and 0.98 times without the
  terms), and its difference from the value extrapolated to a zero time step is 1.2 to 1.5 times that without the
  terms. In [test/nhbore](../../../test/nhbore/en/README.md) the leading wave of the undular bore of $`a/H = 0.2`$ at
  90 s is 2.68, 2.15 and 2.00 times the step (2.57, 2.28 and 2.17 times without the terms), and 1.91 times (2.09
  times) when extrapolated. For linear waves on a uniform current the change is almost the same (§8). Why the
  difference opens for waves of large amplitude is not understood. When wave heights are to be read from a run,
  compare it with a run with half the time step.
  Used together with the time centering `f_time_center = 1` ([ENC grid](encgrid.md) §6), this growth is gone. The crest of
  the same solitary wave at 60 s is 0.950 and 0.954 times its initial value for Δt = 0.02 and 0.01 s. The leading wave of
  the same undular bore at 90 s is 1.84 and 1.86 times the step (2.03 and 2.06 times with the time centering
  and without the advective terms), 7–9 % below the theory of the Serre equations (2.01 times).
- **No breaking dissipation.** The first wave of an undular bore that starts to break is still computed higher than
  measured with the advective terms (1.95 against 1.31 times in the example above).
- **Limit `nh_adv_gmax`.** The vertical acceleration produced by $`N`$, $`(h/2)\lvert N\rvert`$, is limited to
  `nh_adv_gmax` times the gravitational acceleration (default 0.5; 0 for no limit). At a step in the initial water
  level (just after a gate is opened) and at the corners of a staircase wall the velocity changes over one grid
  spacing, $`N`$ becomes large, and without the limit grid-scale spikes appear in the water level. The limit does not
  act inside waves ($`(h/2)\lvert N\rvert`$ inside a solitary wave, estimated with the profile of the Serre equations,
  is 0.01 times the gravitational acceleration for $`a/h_0`$ = 0.28, 0.04 times for 0.5 and 0.10 times for 0.75). The
  number of cell-steps in which the limit acted is printed to standard output at the end of the run
  (`advective terms limited by nh_adv_gmax in N cell-steps`).
  In the straight flume of [examples/tsunami_meander](../../../examples/tsunami_meander/en/README.md), changing the
  limit to 0.25, 1 or none changes the first-wave height by no more than 0.06. In the meandering flume with an
  upstream tank, a run without the limit develops spikes of the water level near the corners where the flume joins
  the tank (cells with a depth of 0.01 to 0.06 m where the depth is 0.2 to 0.3 m, velocities of up to 2.9 m/s), and
  its result cannot be used. The limit is not a value with a physical basis; it is a numerical
  setting for the corners of walls.
- **First step and restart.** The first step of a run and a cell that has just started to be solved non-hydrostatically
  have no value of the previous step and use $`N^{n}`$ alone. A restart reads the saved $`N^{n-1}`$ and continues with it
  ([Restart](restart.md#agreement-with-an-uninterrupted-run)).
- **What has been checked.** Accuracy has been checked for linear waves on a uniform current, a solitary wave and an
  undular bore on a flat bed, and the example of bores in flumes. The combinations with `f_nh_slope = 1`,
  `f_nh_adaptive = 1` and `f_nh_bottom = 1` have only been checked for running without stopping, agreement of serial
  and MPI results and array bounds; the combination with `f_nh_breaking = 1` only for running without stopping and
  array bounds. Accuracy on slopes and in run-up has not been examined. The combination with nesting has not been
  checked.
- **Cost.** Each step adds two sums over the 8 directions per cell (the divergence and its advection) and one halo
  exchange, and two band-sized arrays (three together with `f_nh_slope = 1`). Where the number of solver iterations
  does not change, the computing time was 1.01 to 1.05 times that without the terms in
  [test/nhsolitary](../../../test/nhsolitary/en/README.md) and 1.00 times for the following current of
  [test/nhcurrent](../../../test/nhcurrent/en/README.md) (1 thread). In four configurations of
  [examples/tsunami_meander](../../../examples/tsunami_meander/en/README.md) the solver iterations fell from 73–82
  to 65–73 on average, and the computing time hardly changed (0.99 to 1.00 times that without the terms, measured over
  the first 0.4 to 1 s with 2 threads).

## 8. Range of validity and practical points

### Settings by purpose

The grid needs $`\Delta x \le H/2`$ (the verification used $`H/4`$–$`H/8`$); on coarser grids the correction is buried
in numerical dispersion (§1). A hydrostatic strip (margin) remains next to open edges and boundaries with a prescribed
level, so make the water body large enough for the wave source and the places of interest to lie clear of it
([Choosing the size of the water body](#choosing-the-size-of-the-water-body)). `f_nonhydrostatic = 1` alone solves
Version 1 (the flat-bed equations) on the
whole domain, without the breaking switch. Add the following settings according to the purpose.

| What you want | Setting | Explained in |
|---|---|---|
| dispersive waves without breaking or bores (soliton fission on shelves and slopes, for example) | the two-sided mean edge depth, `f_hcap_upwind = 0` | [Edge depth](#edge-depth-f_hcap_upwind) |
| solve only where dispersion matters, with no cost in regions of long waves, steady flow and inundation | `f_nh_adaptive = 1` | §5 |
| waves breaking on a slope, and run-up | `f_nh_breaking = 1` and the `f_hcap_upwind = 2` it requires. For a quantitative run-up, add `nh_break_visc = 1.44` and friction $`n \approx 0.01`$, and check convergence at Cr ≲ 0.1 and $`\Delta x \lesssim H/8`$ | §6 |
| bores (dam break, sudden gate opening, the front of a tsunami running up a river) | once the breaking switch acts it does not release, and the bore becomes hydrostatic. Without the switch the first wave comes out higher and later than in reality (`f_nh_advection = 1` removes part of this) | [Bores](#bores-dam-break-sudden-gate-opening-the-front-of-a-tsunami-running-up-a-river) |
| abrupt bathymetry (shelf edges, submarine landslides) | `f_nh_slope = 1` | §7 |
| a moving bottom (the near field of landslide tsunamis, prescribed bed motion, and so on) | `f_nh_bottom = 1` | §7 |
| correct the speed of short waves travelling against a current and of waves of large amplitude (solitary waves, the leading wave of an undular bore with a Froude number above 1.2) | `f_nh_advection = 1` | §7 |
| read the heights of waves of large amplitude | compare with a run with half the time step, or use the time centering `f_time_center = 1` (Courant number 0.5 or less) | [Time step](#time-step) |
| use the correction in a nested child grid | keep the default `nest_nh = 1` (the band receives the parent's $`\phi`$) | [Nesting](#restrictions-restart-and-nesting) |

### Edge depth (`f_hcap_upwind`)

For dispersive waves without breaking or bores (soliton fission on shelves and slopes, for example), use the two-sided
mean, `f_hcap_upwind = 0`. The default 1 (the mean capped by the upwind depth) and 2 (the upwind depth) trim narrow
waves by numerical diffusion (in [test/nhshelf](../../../test/nhshelf/en/README.md) the leading crest grows past the KdV
prediction with 0 and decays on the shelf with 1 and 2). With the breaking switch, 2 is required (§6).

### Bores (dam break, sudden gate opening, the front of a tsunami running up a river)

The breaking switch replaces the place where it acts with a hydrostatic bore. The front of a hydrostatic bore keeps
meeting the surface-slope criterion, so once the switch acts it does not release. Starting from a step in the initial
water level, it acts at the start of the computation and the result equals the hydrostatic run. Starting from a smooth
water surface, the front becomes a hydrostatic bore and loses its wave train from the moment the slope of the front
face of the first wave of the undular bore exceeds the criterion. A state in which the first wave breaks while the wave
train is kept (a weakly breaking undular bore) cannot be represented.

Where the first wave starts to break (bore Froude number above about 1.3), a run without the switch computes the first
wave higher and later than it really is. There are three reasons.

1. There is no breaking dissipation.
2. The part of the vertical acceleration that is carried by the flow is left out, so waves of large amplitude travel
   more slowly, and the first wave grows higher in order to keep up with the bore (§2; at least 2.4 times the step at
   Froude number 1.3, against about 2.0 times in the theory of the Serre equations).
3. The first wave grows according to the time step ([Time step](#time-step) below).

In a comparison with flume experiments in meandering channels (an undular bore of Froude number 1.32) the first wave in
the straight flume was 1.1 to 1.9 times the measured one, and the measurements fell between the hydrostatic run and the
non-hydrostatic run without the switch ([examples/tsunami_meander](../../../examples/tsunami_meander/en/README.md);
halving the time step lowers the first wave by only 1 %, so reasons 1 and 2 are the main ones in that example).
`f_nh_advection = 1` (§7) removes reason 2. In the straight flume of the same example the first wave 8 m from the gate
drops from 2.42 to 1.95 times the step (1.87 times with the bottom-slope terms as well), and the delay of the arrival
behind the hydrostatic run shrinks from 1.0 to 0.3 in dimensionless time. The measured first wave is 1.31 times the
step; what remains is the breaking dissipation of reason 1, which `f_nh_advection = 1` does not provide either.

### Time step

![Time step and waves of large amplitude](../../figs/nonhydro_timestep_en.svg)

**Figure 5:** Time step and waves of large amplitude. (a) Leading wave of the undular bore $`a/H = 0.2`$ of [test/nhbore](../../../test/nhbore/en/README.md) at 90 s (in units of the step); (b) crest of the solitary wave $`a/H = 0.28`$ of [test/nhsolitary](../../../test/nhsolitary/en/README.md) at 60 s (in units of the initial crest). Orange is without the advective terms, blue with the advective terms of the vertical acceleration (`f_nh_advection = 1`). Filled circles are the default time integration, squares the time centering (`f_time_center = 1`), and open circles the values extrapolated to a zero time step by the quadratic through the three time steps. The dashed line in (a) is the theory of undular bores of the Serre equations (2.01).

The default time integration of ENCflow is first-order accurate; the amplitude of a wave that travels in the same
direction as the flow grows in proportion to the time step, and a wave that travels against the flow decays (formula in
[ENC grid](encgrid.md) §6; [test/nhcurrent](../../../test/nhcurrent/en/README.md) checks it with waves on a uniform
current). It acts in the same direction on waves whose own velocity is large: the leading wave of an undular bore and a
solitary wave of large amplitude grow according to the time step (figure 5). For the step $`a/H = 0.2`$ of
[test/nhbore](../../../test/nhbore/en/README.md) (Courant number 0.3) the leading wave is $`2.57a`$ at 90 s and
$`2.28a`$ and $`2.17a`$ with half and a quarter of the time step, and the height extrapolated from the three to a zero
time step almost levels off at $`2.09a`$ (the theory of the Serre equations[^el06] gives $`2.01a`$). The crest of the
solitary wave $`a/H = 0.28`$ of [test/nhsolitary](../../../test/nhsolitary/en/README.md) rises by 10 % in 60 s, and by
2 % with half the time step. When wave heights are read from a run, check them against a run with half the time step.

With `f_nh_advection = 1` the change for linear waves on a current is almost the same (+0.0108 /s against +0.0109 /s for
the following current of the same test), and the growth of waves of large amplitude becomes larger (§7).

The time centering `f_time_center = 1` ([ENC grid](encgrid.md) §6) takes the advective terms and the edge depths of the
continuity equation at the half step and removes this change in proportion to the time step. The leading wave of the
same step is then $`2.03a`$ at 90 s and $`2.06a`$ with half the time step, and the crest of the same solitary wave at
60 s is 0.944 and 0.947 times its initial value (0.951 times when the default time integration is extrapolated from three
time steps to a zero time step). With the time centering keep the Courant number at 0.5 or less. The position and height
of a bore (a discontinuity of the water level) are not improved by the time centering
([test/dambreak](../../../test/dambreak/en/README.md)). The numerical spike at the front of a hydrostatic bore is lowered by the
viscosity that acts only at the front (`f_bore_visc = 1`; [ENC grid](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there) §6.5).

### Cells next to a side wall

![In the rows next to a side wall the crests of the non-hydrostatic run come out lower](../../figs/nonhydro_wall_en.svg)

**Figure 6:** Rows next to a side wall. (a) Edges used by the projection operator (plan view). A cell in the row next to the wall only drops the three edges across the wall (one axis, two diagonal), and the remaining edges keep their per-direction passage widths (the axis edge along the wall is 0.414Δ; the hydrostatic predictor hands the blocked diagonal width over and uses 0.707Δ). (b) Height of the first crest divided by that of the centre row, for the undular bore in the straight flume of [examples/tsunami_meander](../../../examples/tsunami_meander/en/README.md) and the solitary wave $`a/H = 0.1`$ of [test/nhsolitary](../../../test/nhsolitary/en/README.md) (range over 5–60 s).

In the cell next to a wall of the domain mask and in the cell beside it, the wave crests of the non-hydrostatic run are
lower than at the centre of the channel (figure 6 (b); 8 % and 3 % for the undular bore in the straight flume of
[examples/tsunami_meander](../../../examples/tsunami_meander/en/README.md); the difference is about 1 % in the
hydrostatic run). The flat-tank tests show the same tendency (in [test/nhsolitary](../../../test/nhsolitary/en/README.md)
the crest of the solitary wave in the row next to the wall is 2.0–2.4 % below the centre row, and in the standing wave
of [test/nhwave_nh](../../../test/nhwave_nh/en/README.md) the level of the wall row at 40 s is 0.85 times the centre
row).

The projection operator differs in the wall row from the interior (figure 6 (a); the discrete form of §3 simply drops the
diagonal edges across the wall), which probably plays a part, but the cause has not been isolated (00af in
docs/handoff.md; a different issue from 00aa, short waves growing in the wall rows with non-hydrostatic plus MUSCL).
Allow for this when reading wave heights along a bank.

### Restrictions, restart and nesting

- **Restrictions**: the correction cannot be combined with debris flow (`f_debris`), nor with the two-way exchange of
  paddy storage (`f_pd_exchange = 1`) or resolved paddy plots (`fn_pd_plot`) (the run stops at start-up).
- **Restart**: the values carried to the next step are saved, and a restart (`f_state_restore = 1`) reads them and continues,
  so it agrees with an uninterrupted run ([Restart](restart.md#agreement-with-an-uninterrupted-run)). Only the values of the
  functions in use are saved.
  - The automatic width of the margin along forced boundaries (`nh_bc_margin = 0`, the default). The restarted run uses the
    same width as the first run.
  - The bottom-acceleration term (`f_nh_bottom = 1`): $`z_b`$ and $`\partial z_b/\partial t`$ of the previous step.
  - Breaking criterion 1: the cells that were breaking in the previous step.
  - The advective terms (`f_nh_advection = 1`): $`N^{n-1}`$ of the previous step.
  - The breaking eddy viscosity (`nh_break_visc > 0`): $`\nu_b`$ used by the diffusion term of the next step.
  - $`\phi`$ passed to nested child grids.

  A restart from a saved state without these values (saved by a hydrostatic run, or by an earlier version) is announced on
  the screen. The width of the margin is then set from the largest depth of the saved state, and the other values start as in
  the first step of a run, so the run does not agree with an uninterrupted run. `f_state_restore = 2`, which reads the state
  as the initial condition of a new time axis, starts in the same way (without the message).
- **Nesting**: with `nest_nh = 1` (the default) the band of a child grid receives the parent's $`\phi`$ as Dirichlet
  values, and with `nest_nh = 0` it is hydrostatic ($`\phi = 0`$) ([Nesting](nest.md); the parent–child identity test
  is the nh configuration of [test/nest_identity](../../../test/nest_identity/en/README.md), and
  [examples/nest_reflect](../../../examples/nest_reflect/en/README.md) compares the treatments of the band).

### What the correction cannot do, and limits of accuracy

The limits given in the sections above are gathered here.

- **Coarse grids**: for $`\Delta x > 1.7H`$ the correction is buried in numerical dispersion and is meaningless (§1).
- **Short waves**: the phase-speed error of the one-layer model is within 3 % for $`kH \lesssim 2`$ (figure 2 in §2).
- **Waves of large amplitude**: with the default relation solitary waves travel too slowly (−1.2 % at
  $`a/h_0 = 0.3`$, −7.7 % at 1) and the leading wave of an undular bore comes out too high (§2). `f_nh_advection = 1`
  reduces the differences (§7).
- **Short waves on a current**: a short wave travelling against a current is computed longer than it really is (§2;
  with `f_nh_advection = 1` the error of the one-layer model itself remains, §7). The part carried by the flow along a
  slope is not in the advective terms either (§7).
- **Breaking**: the one-layer model does not break waves; the breaking switch makes the breaking zone hydrostatic.
  Run-up heights with breaking carry an uncertainty of ±10–20 % (§6), and a weakly breaking undular bore cannot be
  represented ([Bores](#bores-dam-break-sudden-gate-opening-the-front-of-a-tsunami-running-up-a-river)).
- **Time step**: with the default time integration, waves of large amplitude grow according to the time step
  ([Time step](#time-step)).
- **Next to a side wall**: in the row next to a wall and the row beside it the wave crests come out lower; the cause has
  not been isolated ([Cells next to a side wall](#cells-next-to-a-side-wall)).
- **Where the correction stays hydrostatic**: cells with buildings, a sub-grid channel width or a cross-section, the
  sea mask, water shallower than `nh_hmin` and the margin of forced boundaries are computed hydrostatically (§4). In a
  water body that is narrow for its depth the margins cover most of it and the waves do not become low enough
  ([Choosing the size of the water body](#choosing-the-size-of-the-water-body)).
- **Moving bottom with an inertialess bed layer**: coupled with an inertialess bed layer, a self-excited oscillation
  remains at the foot of the slope; the water level directly above the deposit cannot be used (§7).
- **What has been verified**: the [verification cases](#verification-cases) compare with the linear dispersion relation,
  solitary waves, the asymptotic value of an undular bore, the fission on a shelf (the KdV prediction), waves on a uniform
  current and the exact solution for a prescribed uplift, and [test/nhbreak](../../../test/nhbreak/en/README.md) compares
  the run-up with Synolakis's run-up law from experiments. Two examples compare with flume experiments.
  - [tsunami_meander](../../../examples/tsunami_meander/en/README.md) (bores travelling in meandering channels): the
    breaking bore agrees with the hydrostatic run, and the first wave of the undular bore is 1.1 to 1.9 times the measured
    one ([Bores](#bores-dam-break-sudden-gate-opening-the-front-of-a-tsunami-running-up-a-river)).
  - [monai_valley](../../../examples/monai_valley/en/README.md) (a tsunami running up a narrow valley): with the breaking
    switch the train of short waves behind the main wave disappears and the highest run-up is 15 % below the measurement
    (9 % below in the hydrostatic run). Without the switch a part of the train appears, but the first crest is up to 19 %
    higher than measured, and on a finer grid the run diverged and stopped in shallow water next to a wall.

  No test or example compares with observations of real tsunamis or of tsunamis running up rivers.

### Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default). The full list is in the
table of the [shallow water chapter](swflow.md); only the basis of the
defaults is given here.

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| nh_hmin | 0.1 m | cells shallower than this stay hydrostatic | **empirical** wet/dry fronts, very shallow water and bores after breaking are left to the momentum-conservative advection as bores (§4). Must exceed dd |
| nh_solver | 3 (the conjugate gradient method with diagonal preconditioning; BiCGStab with the bottom-slope terms) | iterative method | **verification case** the number of iterations is nearly the same as with 2 (no preconditioning) on flat beds, and one ninth to one fortieth of it in the fault and landslide tsunami examples (§3). [test/nhbottom](../../../test/nhbottom/en/README.md) checks that methods 2 and 3 reach the same solution |
| nh_tol / nh_itmax | 1e-6 / 500 | convergence criterion and iteration cap | **numerical** at uniform depth the condition number does not depend on the number of cells ($`\kappa \approx 1 + (H/\Delta x)^2`$), so the cap is generous; it can be too small for `nh_solver = 2` when the shallow water at a shoreline is solved together with deep water. A step that does not converge prints a warning and continues (§3) |
| nh_bc_margin / nh_margin / nh_break_margin | 0 (automatic $`\max(2, \lceil 2H/\min(\Delta x, \Delta y)\rceil)`$) | margin around forced boundaries, seeds and breaking cells; $`H`$ is the maximum initial depth over valid cells for `nh_bc_margin` (a restart keeps the width set by the first run), and the maximum candidate depth of the step for the other two | **derived** four times the e-folding distance $`H/2`$ of the Green function (§5); in the hump-wave test the margins 4 / 8 / 16 cells differ by 9.4e-4 / 4.0e-4 / 1.0e-4 m |
| nh_chi_on | 0.06 | detection threshold of the active set (dispersion ratio $`\chi`$) | **derived** from the dispersion relation of §2: the value of $`(kH)^2/4 / (1 + (kH)^2/4)`$ at a 3% phase-speed difference from hydrostatic |
| nh_amin / nh_arel | 1e-5 m/s² / 1e-3 | absolute and relative floors of the detector | **numerical** keeps the ratio detector from picking up round-off-level short waves (§5) |
| nh_break_type / nh_break_slope | 3 / 0.3 | breaking detector (surface slope) | **verification case** a local, Galilean-invariant, stateless detector; the run-up in [test/nhbreak](../../../test/nhbreak/en/README.md) is compared with the experimental law (§6) |
| nh_break_alpha / nh_break_beta | 0.6 / 0.3 | thresholds of detector 1 (surface rise rate) | **literature value** SWASH defaults[^smit13] |
| nh_break_fr | 0.6 | threshold of detector 2 (Froude number) | **empirical** |
| nh_break_visc | 0 (reference 1.44) | breaking eddy-viscosity coefficient $`\delta_b^2`$ (acts only with `f_nh_breaking = 1`) | **literature value** $`\delta_b = 1.2`$ → 1.44[^kennedy00]; $`R/H`$ = 0.46 in a recorded calculation of [test/nhbreak](../../../test/nhbreak/en/README.md) (experimental law 0.42; §6) |
| f_nh_slope | 0 | bottom-slope terms (Version 2) | **verification case** about 6% difference from Version 1 on the leading crest in [test/nhshelf](../../../test/nhshelf/en/README.md); off by default because it matters only at abrupt bathymetry and adds work to the iteration (§7) |
| f_nh_bottom | 0 | moving-bottom acceleration term | **verification case** leading wave height 4.8% above the exact solution in [test/nhbottom](../../../test/nhbottom/en/README.md) (+17% without); off by default since it acts only when the bottom moves (§7) |
| f_nh_advection | 0 | advective terms of the vertical acceleration | **verification case** in [test/nhcurrent](../../../test/nhcurrent/en/README.md) the measured wavenumbers agree with the relation of the frame moving with the current to −0.06% with the current and −1.1% against it (+1.2% and −5.9% without); the solitary wave $`a/H = 0.28`$ of [test/nhsolitary](../../../test/nhsolitary/en/README.md) is only 0.15–0.42% slower than $`\sqrt{g(H+a)}`$ (0.9–1.2% without); off by default because the growth of waves of large amplitude caused by the time step becomes 1.2–1.5 times as large and the wavenumber of a wave travelling with the current moves away from the exact dispersion relation (§7) |
| nh_adv_gmax | 0.5 | limit on the vertical acceleration produced by the advective terms (multiple of the gravitational acceleration) | **numerical** five times the value inside a solitary wave (0.10 for $`a/h_0 = 0.75`$), so it does not act on waves, and it suppresses the grid-scale spikes at a step in the initial water level and at wall corners; in the straight flume of [examples/tsunami_meander](../../../examples/tsunami_meander/en/README.md) the first wave differs by no more than 0.06 among 0.25, 0.5, 1 and no limit (§7) |

### Verification cases

The READMEs of the cases give the figures, tables and the list of derived cases.

| Case | Content | Key result |
|---|---|---|
| [nhwave](../../../test/nhwave/en/README.md) / [nhwave_nh](../../../test/nhwave_nh/en/README.md) | standing waves in a closed basin | hydrostatic numerical dispersion < 1%; non-hydrostatic periods within 0.12% of theory (middle row; $`kH`$ = 0.25–2) |
| [nhsolitary](../../../test/nhsolitary/en/README.md) | propagation of a solitary wave | after 60 s the shape RMS is 3.3%; the speed is +0.08% from the solitary-wave formula of the one-layer model (§2) (−0.12% for $`a/H`$ = 0.28, which is 1.2% slower than $`\sqrt{g(H+a)}`$; with `f_nh_advection = 1` it is only 0.42% slower, and the growth of the crest caused by the time step is 1.2–1.5 times as large; with `f_time_center = 1` the growth caused by the time step is gone); hydrostatic turns into a bore |
| [nhbore](../../../test/nhbore/en/README.md) | undular bore splitting from a step | the leading wave grows monotonically and exceeds the KdV asymptote $`2a`$[^gurevich74] ($`2.01a`$ in the fully nonlinear theory[^el06]) ($`2.03a`$ at 90 s for $`a/H`$ = 0.1, $`2.57a`$ for 0.2); the continuing growth is caused by the time step: $`2.28a`$ and $`2.17a`$ with half and a quarter of the time step for 0.2, and $`2.09a`$ extrapolated to a zero time step ($`2.68a`$, $`2.15a`$ and $`2.00a`$, and $`1.91a`$ extrapolated, with `f_nh_advection = 1`); with `f_time_center = 1` it does not keep growing and peaks at $`2.04a`$ ($`2.06a`$ with half the time step; $`1.87a`$ with `f_nh_advection = 1` as well); the speed is 1.2% below the asymptote |
| [nhshelf](../../../test/nhshelf/en/README.md) | solitary wave climbing onto a shelf | splits into 3 crests on the shelf (KdV also predicts 3); with the two-sided mean edge depth (`f_hcap_upwind = 0`) the leading crest grows to 0.204 m (KdV: 0.172 m); it decays with 1 and 2; hydrostatic gives a bore with 1 crest |
| [nhcurrent](../../../test/nhcurrent/en/README.md) | linear waves on a uniform current | the measured wavenumber agrees with the dispersion relation of the scheme of §2 within −0.1% with the current and −0.7% against it (+1.2% and −5.9% from the relation of the frame moving with the current); the change of amplitude caused by the time step agrees with the linear analysis within 2%; the configurations with `f_nh_advection = 1` agree with the relation of the frame moving with the current to −0.06% and −1.1%; in the configurations with `f_time_center = 1` the factor of the amplitude over 40 m stays within 0.1% when the time step is halved |
| [nhbreak](../../../test/nhbreak/en/README.md) | run-up of a breaking solitary wave | table in §6 |
| [nhbottom](../../../test/nhbottom/en/README.md) | prescribed uplift and submarine landslide | leading wave height 4.8% above the exact solution (1.2% above the model's linear theory); the acceleration term matters in the near field of the landslide. A run saved halfway and restarted is bit-identical to an uninterrupted run. The iterative methods 2 and 3 reach the same solution (depths within 1e-12 m) |
| [nest_identity](../../../test/nest_identity/en/README.md) | parent–child identity of nested grids | the interior of a non-hydrostatic child (band = parent's $`\phi`$ as known cells, `nest_nh = 1`) matches the parent within 1e-10 |
| [wallpond](../../../test/wallpond/en/README.md) | a pond behind the walls | in the short-wave configuration `nh`, the strip level is the same with and without a pond behind channel levees and seawalls, and the pond level does not move (the projection adds no discharge on wall edges) |

### Related examples

Settings that use the correction on real and idealised terrain.

- [examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) -- slope failure (A) and submarine
  landslide (C) with `f_nh_slope = 1` and, in addition, `f_nh_bottom = 1`
  (param_*_nh0 / param_*_nh); near-field comparison with hydrostatic, the
  choice of the size of the lake, and indicative run times.
- [examples/tsunami_fault](../../../examples/tsunami_fault/en/README.md) -- fault tsunami (prescribed bed motion) with
  the correction and the acceleration term (param_nh.txt). Even for an uplift
  and subsidence 15–30 km wide in 2000 m of water ($`kH`$ ≈ 0.4–0.8) dispersion during
  propagation lowers the leading wave by 13–24%, while the acceleration term
  contributes only −2% above the source.
- [examples/nest_reflect](../../../examples/nest_reflect/en/README.md) -- non-hydrostatic parent and child grids;
  the default of holding the parent's $`\phi`$ in the band (`nest_nh = 1`)
  against making the band hydrostatic.
- [examples/tsunami_meander](../../../examples/tsunami_meander/en/README.md) -- flume experiments of bores in
  meandering channels (Kobayashi et al. 2019, 2021) computed with the hydrostatic and the non-hydrostatic model and
  compared with the measured wave heights along the banks; shows that the first wave of the undular bore is computed
  higher and later than measured, and that, for a bore, the breaking switch does not release once it acts and leaves
  a hydrostatic bore. `make adv` runs the configurations with `f_nh_advection = 1`; the first wave at 8 m in the
  straight flume goes from 2.42 to 1.95 times the step (1.31 times in the measurement).
- [examples/monai_valley](../../../examples/monai_valley/en/README.md) -- scale-model experiment of a tsunami running up a
  narrow valley, computed with the hydrostatic model and with the non-hydrostatic model with (`nhbr`) and without (`nh28`)
  the breaking treatment, and compared with the measured levels and run-up.

## 9. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the changes that altered the results of the non-hydrostatic correction are listed (newest
first). The development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Development record |
|---|---|---|---|
| 2027-01-02 | The default of the iterative method, `nh_solver`, changed from 2 (the conjugate gradient method without preconditioning) to 3 (the conjugate gradient method with diagonal preconditioning; the BiCGStab method with the bottom-slope terms) (§3) | Runs that do not set `nh_solver` change by the accuracy at which the iteration stops (`nh_tol`). Between methods 2 and 3 the water levels at the probes of the example [landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) differ by less than 0.2 mm, and the tables in the README of the example [tsunami_meander](../../../examples/tsunami_meander/en/README.md) do not change to the digits printed. Where small differences grow the change is larger: in a bottom layer that keeps moving for a long time, the volume still moving at 120 s in run A of landslide_tsunami goes from 5,070 to 4,920 m³ (also 4,920 m³ with the convergence criterion tightened to 1e-11), and in an unstable run with grid-scale spikes the size of the spikes and how long they last change. With `nh_solver = 2` the results are the same as before | §69.16 |
| 2027-01-01 | A restart (`f_state_restore = 1`) now carries over the margin width along forced boundaries that the first run set automatically (`nh_bc_margin = 0`), the values that the bottom-acceleration term, breaking criterion 1, the advective terms and the breaking eddy viscosity keep for the next step, and the $`\phi`$ passed to nested child grids (§8) | Only restarted runs change; they now agree with an uninterrupted run. The width used to be set again from the largest depth at the time of the restart, and the first step ran without the carried values. In the settings of submarine landslides (configuration 2 of [nhbottom](../../../test/nhbottom/en/README.md) and the example [landslide_tsunami](../../../examples/landslide_tsunami/en/README.md)) with a lake of 600 m × 200 m, saved at 17 s and restarted, the depth at 40 s differed by up to 0.3–0.7 m (less than 1 mm for the waves on a current of [nhcurrent](../../../test/nhcurrent/en/README.md)). States saved by earlier versions can still be read, but they lack these values, so the run starts as before (and a message appears on the screen) | §69.14 |
| 2026-12-19 | A negative width of the active-set margin `nh_margin` or of the breaking margin `nh_break_margin` now stops the run at start-up (`nh_break_margin` used to stop it only for type 2, the Froude number) | Runs given a negative value used to run with the automatic margin; they now stop. Giving 0 (automatic) gives the same results as before | §186.2 |
| 2026-12-19 | Fixed a bug by which the projection of the non-hydrostatic correction also added discharge on the wall edges of seawalls (`seawall0`, `fn_seawall`) (the edges of channel levees were already left uncorrected) | In runs that use the non-hydrostatic correction together with seawalls, the correction carried water across the closed wall between the sea side and the land side (in the configuration `nh_swet` of the verification case [wallpond](../../../test/wallpond/en/README.md), the pond level moved by 3 mm in 30 s and the strip level departed by 13 mm from the run without a pond). Run them again. Runs without seawalls do not change | §186.1 |
| 2026-12-04 | Fixed a bug by which a run with the bottom-slope terms (`f_nh_slope = 1`) on several OpenMP threads could mix the coefficients of another cell and direction into the velocity correction (work variables were missing from the private list of a parallel loop) | Such runs on two or more threads gave results that changed from run to run (in the non-hydrostatic configurations of the example [landslide_tsunami](../../../examples/landslide_tsunami/en/README.md), most output files changed and the stopped and moving volumes of the submerged bottom layer moved by 5 %). Run them again. Runs on one thread and runs with `f_nh_slope = 0` (the default) do not change | §164 |

The § numbers of the development record are sections of docs/developer.md.

## 10. Models and literature the implementation drew on

No conceptual novelty is claimed for this feature. The design follows the
practical line of existing one-layer non-hydrostatic models and of the prior
work on local adaptivity. What is specific to ENCflow is the combination
with the 8-direction ENC grid, the momentum-conservative advection[^sd03] and the
adaptive Runge–Kutta, the dispersion-based detector $`\chi`$ with a margin set
from the decay distance, the solver built on deterministic sums (bitwise
reproducible across thread and rank counts), and the zero-overhead
integration when the option is off.

| Model / study | What this implementation took from it | Differences |
|---|---|---|
| **SWASH**[^sz03][^zijlema11] | the one-layer approximation with a linear pressure profile (Keller box) and its dispersion relation $`\omega^2 = gHk^2/(1 + (kH)^2/4)`$; the idea of switching locally to hydrostatic at breaking and the thresholds $`\alpha`$ = 0.6, $`\beta`$ = 0.3 of criterion 1[^smit13] | SWASH is multi-layer and semi-implicit. ENCflow is one layer only, with an explicit hydrostatic predictor and an 8-direction grid; the default breaking criterion is the surface slope |
| **NEOWAVE**[^yamazaki09][^yamazaki11] | the very architecture: one layer, staggered grid, conservative advection plus a pressure correction at the end of the step; treating the flow after breaking as a bore | NEOWAVE limits the non-hydrostatic region by grid nesting; ENCflow limits it cell by cell with the active set (which can also be combined with nesting) |
| the semi-implicit hydrostatic-predictor / non-hydrostatic-corrector splitting[^casulli98][^casulli99] | the archetype of the fractional step "keep the hydrostatic step as the predictor and project the velocities with a pressure-Poisson-type correction" | three-dimensional and semi-implicit; here depth-averaged one layer with an explicit predictor |
| **Firdaus & Behrens**[^firdaus26] | the locally adaptive non-hydrostatic extension: solve the elliptic problem only in a detected region and switch to the SWE at breaking. The closest prior work to the active set of §5 | their detectors are the level ratio $`\lvert\eta/d\rvert`$ and the velocity (threshold 0.001, one-element extension), the discretisation is RK-DG and the vertical profile quadratic; ENCflow uses the dispersion ratio $`\chi`$ and a margin based on the Green-function decay distance |
| quadratic pressure profile[^jeschke17][^firdaus25] | comparison with the Green–Naghdi-type dispersion relation (§2) | **not adopted**: worse for $`kH`$ = 1–2, and the time derivative becomes ambiguous in a projection method |
| **GeoClaw-Bouss**[^berger24] | the idea of limiting the region where the dispersive terms are solved | per AMR refinement patch; ENCflow does not refine the grid and limits the region cell by cell (active set) |
| hybrid Boussinesq/NSWE models[^tonelli09][^tissier12][^kazolea18], **FUNWAVE-TVD**[^shi12] | the mechanism of dropping the dispersive terms in the breaking zone and dissipating through the shallow-water bore (§6); the knowledge that the stability and grid dependence of the switch are the main difficulties | — |
| breaking eddy viscosity[^kennedy00][^zelt91] | $`\nu = B\,\delta_b^2\,h\,\partial\eta/\partial t`$ and the constant $`\delta_b = 1.2`$ (§6) | $`\partial\eta/\partial t`$ replaced by $`\lvert\nabla\eta\rvert`$ through the kinematics of a progressive wave; stateless |
| hyperbolic relaxation[^escalante19][^munoz26] | considered as an alternative that avoids the elliptic solve | **not adopted**: the artificial pressure wave speed cuts dt by a factor 3–10, and in an integrated model every process would pay for it |

Sixteen of the references follow the list in the design document docs/nonhydrostatic_plan.md §13; the other fourteen
(the two by Casulli, Kennedy et al., Zelt, Kajiura, Hammack, Synolakis, Gurevich and Pitaevskii, El et al., Serre,
Green and Naghdi, Hestenes and Stiefel, van der Vorst, and van der Sluis) were added for this guide and the verification cases (check against the originals when citing).

[^sz03]: Stelling, G. S. and Zijlema, M. (2003): An accurate and efficient finite-difference algorithm for non-hydrostatic free-surface flow with application to wave propagation. *Int. J. Numer. Meth. Fluids*, 43, 1–23.
[^zijlema11]: Zijlema, M., Stelling, G. and Smit, P. (2011): SWASH: An operational public domain code for simulating wave fields and rapidly varied flows in coastal waters. *Coastal Eng.*, 58, 992–1012.
[^smit13]: Smit, P., Zijlema, M. and Stelling, G. (2013): Depth-induced wave breaking in a non-hydrostatic, near-shore wave model. *Coastal Eng.*, 76, 1–16.
[^yamazaki09]: Yamazaki, Y., Kowalik, Z. and Cheung, K. F. (2009): Depth-integrated, non-hydrostatic model for wave breaking and run-up. *Int. J. Numer. Meth. Fluids*, 61, 473–497.
[^yamazaki11]: Yamazaki, Y., Cheung, K. F. and Kowalik, Z. (2011): Depth-integrated, non-hydrostatic model with grid nesting for tsunami generation, propagation, and run-up. *Int. J. Numer. Meth. Fluids*, 67, 2081–2107.
[^casulli98]: Casulli, V. and Stelling, G. S. (1998): Numerical simulation of 3D quasi-hydrostatic, free-surface flows. *J. Hydraul. Eng.*, 124, 678–686.
[^casulli99]: Casulli, V. (1999): A semi-implicit finite difference method for non-hydrostatic, free-surface flows. *Int. J. Numer. Meth. Fluids*, 30, 425–440.
[^firdaus26]: Firdaus, K. and Behrens, J. (2026): Locally adaptive non-hydrostatic shallow water extension for moving bottom-generated waves. *Int. J. Numer. Meth. Fluids*, doi:10.1002/fld.70021. Also: Two-dimensional locally adaptive non-hydrostatic extension of shallow water equations. arXiv:2606.27562.
[^firdaus25]: Firdaus, K. et al. (2025): Non-hydrostatic model for simulating moving bottom-generated waves: a shallow water extension with quadratic vertical pressure profile. *Int. J. Numer. Meth. Fluids*, doi:10.1002/fld.5393.
[^jeschke17]: Jeschke, A., Pedersen, G. K., Vater, S. and Behrens, J. (2017): Depth-averaged non-hydrostatic extension for shallow water equations with quadratic vertical pressure profile: equivalence to Boussinesq-type equations. *Int. J. Numer. Meth. Fluids*, 84, 569–583.
[^berger24]: Berger, M. J. and LeVeque, R. J. (2024): Implicit adaptive mesh refinement for dispersive tsunami propagation. *SIAM J. Sci. Comput.*, 46, B554–B578.
[^tonelli09]: Tonelli, M. and Petti, M. (2009): Hybrid finite volume – finite difference scheme for 2DH improved Boussinesq equations. *Coastal Eng.*, 56, 609–620.
[^tissier12]: Tissier, M., Bonneton, P., Marche, F., Chazel, F. and Lannes, D. (2012): A new approach to handle wave breaking in fully non-linear Boussinesq models. *Coastal Eng.*, 67, 54–66.
[^kazolea18]: Kazolea, M. and Ricchiuto, M. (2018): On wave breaking for Boussinesq-type models. *Ocean Modelling*, 123, 16–39.
[^shi12]: Shi, F., Kirby, J. T., Harris, J. C., Geiman, J. D. and Grilli, S. T. (2012): A high-order adaptive time-stepping TVD solver for Boussinesq modeling of breaking waves and coastal inundation. *Ocean Modelling*, 43–44, 36–51.
[^kennedy00]: Kennedy, A. B., Chen, Q., Kirby, J. T. and Dalrymple, R. A. (2000): Boussinesq modeling of wave transformation, breaking, and runup. I: 1D. *J. Waterw. Port Coast. Ocean Eng.*, 126, 39–47.
[^zelt91]: Zelt, J. A. (1991): The run-up of nonbreaking and breaking solitary waves. *Coastal Eng.*, 15, 205–246.
[^escalante19]: Escalante, C., Dumbser, M. and Castro, M. J. (2019): An efficient hyperbolic relaxation system for dispersive non-hydrostatic water waves and its solution with high order discontinuous Galerkin schemes. *J. Comput. Phys.*, 394, 385–416.
[^munoz26]: Muñoz-Moncayo, C. and Ketcheson, D. I. (2026): Adaptive, efficient, and scalable water wave modeling with dispersive hyperbolic systems. arXiv:2606.12162.
[^kajiura63]: Kajiura, K. (1963): The leading wave of a tsunami. *Bull. Earthq. Res. Inst.*, 41, 535–571.
[^hammack73]: Hammack, J. L. (1973): A note on tsunamis: their generation and propagation in an ocean of uniform depth. *J. Fluid Mech.*, 60, 769–799.
[^synolakis87]: Synolakis, C. E. (1987): The runup of solitary waves. *J. Fluid Mech.*, 185, 523–545.
[^gurevich74]: Gurevich, A. V. and Pitaevskii, L. P. (1974): Nonstationary structure of a collisionless shock wave. *Sov. Phys. JETP*, 38, 291–297.
[^el06]: El, G. A., Grimshaw, R. H. J. and Smyth, N. F. (2006): Unsteady undular bores in fully nonlinear shallow-water theory. *Phys. Fluids*, 18, 027104.
[^serre53]: Serre, F. (1953): Contribution à l'étude des écoulements permanents et variables dans les canaux. *La Houille Blanche*, (3), 374–388; (6), 830–872. (The fully nonlinear, weakly dispersive one-layer equations and their solitary wave)
[^gn76]: Green, A. E. and Naghdi, P. M. (1976): A derivation of equations for wave propagation in water of variable depth. *J. Fluid Mech.*, 78, 237–246.
[^hestenes52]: Hestenes, M. R. and Stiefel, E. (1952): Methods of conjugate gradients for solving linear systems. *J. Res. Natl. Bur. Stand.*, 49, 409–436. doi:10.6028/jres.049.044.
[^vorst92]: van der Vorst, H. A. (1992): Bi-CGSTAB: a fast and smoothly converging variant of Bi-CG for the solution of nonsymmetric linear systems. *SIAM J. Sci. Stat. Comput.*, 13, 631–644. doi:10.1137/0913035.
[^sluis69]: van der Sluis, A. (1969): Condition numbers and equilibration of matrices. *Numer. Math.*, 14, 14–23. doi:10.1007/BF02165096.
[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354. (momentum-conservative advection; [Advection schemes](advection.md))
