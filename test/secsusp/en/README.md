# test/secsusp — Secondary-flow transport that carries the suspended sediment of a rotating flow toward the centre (susp_secflow, sec_sat, susp_cmax)

> English mirror of test/secsusp/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In a closed annular channel with an inner radius of 12 m and an outer radius of 18 m, a flow 1 m deep rotates at
0.5 m/s and entrains suspended sediment from a flat sand bed. The test compares the amount that the secondary-flow
transport of suspended sediment (`susp_secflow = 1` in `&list_geomorph`) carries toward the centre with the theoretical
flux. A configuration with the saturation correction of the secondary flow in sharp bends (`sec_sat = 1`) and one with an
upper limit on the volume fraction of suspended sediment (`susp_cmax`) are checked the same way. By default the discharges
that the flow velocity carries are rearranged so that they do not mix across the flow (`f_scalar_flux` in `&list_enc`); two
more configurations switch this off and check that the secondary-flow transport works the same way without it. The amount
of suspended sediment that crossed a circle of radius $`R_b`$ inward during 300 s is obtained from the budget of the bed
and the suspended sediment outside the circle (exact, because the transport is conservative), and is compared with the
time integral of the theoretical flux evaluated with the computed depth, velocity and concentration.
The equations are in the [sediment transport supplement](../../../docs/en/users_guide/sediment.md) §4.

On the three judged circles ($`R_b`$ = 14, 14.5 and 15 m), the computed amount is 0.989–0.996 times the theory (with
the vertical-diffusion coefficient $`c_k`$ = 0.2), 0.993–0.999 times ($`c_k`$ = 0.8) and 1.002–1.051 times (with the
saturation correction); the control without the secondary-flow transport moves at most 0.2 % of the theoretical amount.
The 5 % deviation with the saturation correction is an error of the grid: it shrinks to 0.4 % when the grid spacing is halved.
With a depth-to-radius ratio of 1/15 to 1/14 this channel is a sharp bend, and the saturation correction reduces the
amount that crosses the judged circles to 0.44–0.63 times. The run rotating the other way agrees to a relative
difference of 8e-8, and the residual of the total solids is of order 1e-16 m³. The volume-fraction limit of 0.002 acts
only in the cells in front of the inner wall, and the amount that crosses the judged circles agrees with the run without
the limit to within 0.11 %. Without the rearrangement the ratio is 0.993–1.000 times the theory, and 1.001–1.039 times
with the saturation correction. On circles near the walls the computed amount is smaller than the theory (see Results and
Limitations).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the ring, radial section, vertical profiles of the secondary flow and the concentration, saturation correction](figs/setup.svg)

**Figure 1** Setup. (a) Plan. The flow turns clockwise around the annular channel when drawn with north up (the ccw
configuration turns the other way). The dashed lines are the judged circles of radius $`R_b`$ = 14, 14.5 and 15 m.
(b) Radial section. The water surface is slightly higher on the outside, balancing the centrifugal force, and the
secondary flow of the bend goes toward the centre near the bed and outward near the surface (the depth-averaged
computation does not resolve this circulation itself; only its effect enters the transport of suspended sediment).
(c) Assumed vertical profile of the secondary flow: a straight line from $`rU`$ at the bed to $`-rU`$ at the surface.
(d) Vertical profile of the suspended concentration, drawn with the value of $`a`$ at $`R`$ = 15 m after 300 s. The
dashed line is the depth-mean concentration $`C`$. (e) Saturation correction $`f(\beta)`$ of the secondary flow in sharp
bends (the sat configuration). The circles are read off curve 2 of Fig. 2b of Blanckaert and de Vriend (2010), the solid
line is the fitted formula that the model and this test use, and the dashed line is its asymptote at large $`\beta`$. The
pale yellow band is $`\beta`$ on the judged circles (with $`\alpha_U`$ = 0; see Theory).

| Item | Value |
|---|---|
| Domain, grid | 37 m × 37 m (74 × 74 cells, Δx = Δy = 0.5 m) |
| Channel | A ring around the centre of the domain (cell-centre distance $`12 \le R \le 18`$ m; `make_init.py`). Outside is outside the domain mask (a wall) |
| Bed | Flat (z = 0). Soil depth 1 m, porosity λ = 0.4, submerged specific gravity 1.65 |
| Roughness | n = 0.012 |
| Initial state | A rotating flow of uniform speed $`U_0`$ = 0.5 m/s (user routines `vortex_cw`, `vortex_ccw`). The water surface balances the centrifugal force, $`h = 1 + (U_0^2/g)\ln(R/15\ \mathrm{m})`$ (10 mm higher on the outside). No suspended sediment |
| Suspended sediment | `f_suspend = 1`; equilibrium concentration from the simple formula (`f_esform = 1`, `susp_esa` = 1e-3, $`\tau_{*c}`$ = 0.05); grain size 0.1 mm; settling velocity $`w_f`$ = 5 mm/s (given directly); near-bed concentration coefficient β = 4 |
| Secondary-flow transport | `susp_secflow = 1`. $`N_*`$ = 7.0 (default of `sec_nstar`), $`c_k`$ = 0.2 (default of `susp_ck`; 0.8 in ck) |
| Saturation, limit | `sec_sat = 1` in sat and sat0, `susp_cmax = 0.002` in cap. The other configurations use the defaults (no saturation correction, no limit) |
| Discharges carried by the flow velocity | `f_scalar_flux = 0` in on0 and sat0 (carried by the water discharges as they are). The other configurations use the default (rearranged so that they do not mix across the flow) |
| Time | dt = 0.05 s, 300 s. Exchange with the bed every step |
| Output | H, Z, u, v, Hs every 10 s to `result_<config>/` (single-precision bil), the final state to `save_<config>/state.dat` |

There are eight configurations with the same terrain and the same initial depth.

| Configuration | Rotation (north up) | Secondary-flow transport | $`c_k`$ | Saturation, limit | Criteria |
|---|---|---|---|---|---|
| on | Clockwise | Yes | 0.2 | None | 1, 3, 4 |
| ccw | Counterclockwise (east–west mirror of on) | Yes | 0.2 | None | 3, 4 |
| off | Clockwise | No (control) | — | None | 2, 4 |
| ck | Clockwise | Yes | 0.8 | None | 1, 4 |
| sat | Clockwise | Yes | 0.2 | Saturation correction (`sec_sat = 1`) | 1, 4 |
| cap | Clockwise | Yes | 0.2 | Volume-fraction limit 0.002 (`susp_cmax`) | 4, 5 |
| on0 | Clockwise | Yes | 0.2 | None (on, without rearranging the discharges) | 1, 4 |
| sat0 | Clockwise | Yes | 0.2 | Saturation correction (sat, without rearranging the discharges) | 1, 4 |

## Theory

**Transport of suspended sediment.** Suspended sediment with depth-mean concentration $`C = h_s/h`$ moves with the
depth-mean velocity $`\mathbf u = (u, v)`$ plus a velocity $`\mathbf u_d`$ for the part carried by the secondary flow.

```math
\frac{\partial h_s}{\partial t} + \nabla\cdot\left[h_s\left(\mathbf u + \mathbf u_d\right)\right] = E - D,
\qquad
\mathbf u_d = \alpha_s\,r\,(-v,\ u),
\qquad
r = N_*\,h\,\kappa
```

$`r`$ is the ratio of the near-bed transverse velocity to the depth-mean velocity, the same Engelund equilibrium
secondary flow[^engelund74] as in the bed-load `f_secflow` ($`\kappa`$ is the streamline curvature, positive for a left
turn; the coefficient $`N_*`$ = 7.0 follows Asahi et al.[^asahi13]). $`(-v, u)`$ is the velocity rotated 90° to the
left, so $`\mathbf u_d`$ points to the inside of the bend whichever way the flow turns. $`E`$ and $`D`$ are the exchange
with the bed.

**Coefficient $`\alpha_s`$.** The secondary flow has a zero depth mean, so it carries no sediment that is uniform in
the vertical. What it carries is the overlap of the higher concentration near the bed with the inward flow near the
bed. Take the vertical concentration profile as the equilibrium exponential profile with a vertical diffusivity
$`k_z = c_k\,\kappa_K\,u_*\,h`$ (Fujii et al.[^fujii09], eqs. (8)–(10); $`c_k`$ = 0.2), and the secondary flow as a
straight line from $`rU`$ at the bed to $`-rU`$ at the surface (our own simplification):

```math
c(\zeta) = C\,\frac{a\,e^{-a\zeta}}{1 - e^{-a}},
\qquad
u_s(\zeta) = r\,U\,(1 - 2\zeta),
\qquad
a = \frac{w_f\,h}{k_z} = \frac{w_f}{c_k\,\kappa_K\,u_*}
```

The depth integral of their product gives the coefficient $`\alpha_s`$ ($`\zeta = z/h`$, $`U = |\mathbf u|`$).

```math
\int_0^1 c\,u_s\,d\zeta = \alpha_s\,r\,U\,C,
\qquad
\alpha_s = 1 - 2\left(\frac{1}{a} - \frac{1}{e^{a} - 1}\right)
```

$`\alpha_s`$ tends to 0 as $`a \to 0`$ (concentration uniform in the vertical) and to 1 as $`a \to \infty`$ (the
suspended sediment gathers at the bed). The friction velocity is the Manning one, $`u_* = \sqrt{g\,n^2\,U^2/h^{1/3}}`$,
and $`\kappa_K`$ = 0.4 is the von Kármán constant.

**Saturation in sharp bends (sat).** $`r = N_* h\kappa`$ is a linear expression derived for bends of small curvature.
In sharp bends, where the ratio $`h/R`$ of the depth to the radius of curvature is large, the secondary flow changes the
vertical profile of the main flow and so weakens itself, and it does not become as strong as the linear expression says
(saturation). `sec_sat = 1` multiplies $`r`$ by the nonlinear correction of Blanckaert and de Vriend[^bdv10], expressed as
a function $`f(\beta)`$ of the bend parameter $`\beta`$.

```math
r = f(\beta)\,N_*\,h\,\kappa,
\qquad
\beta = C_f^{-0.275}\left(\frac{h}{R}\right)^{1/2}\left(\alpha_U + 1\right)^{1/4},
\qquad
f(\beta) = \left[1 + \left(\frac{\beta}{\beta_s}\right)^{m}\right]^{-2/m}
```

$`C_f = g\,n^2/h^{1/3}`$ is the friction coefficient, $`1/R = |\kappa|`$ the streamline curvature, and
$`\alpha_U = (R/U)\,\partial U/\partial n`$ the relative gradient of the speed $`U`$ toward the outside $`n`$ of the bend
(1 for a forced vortex, −1 for a free vortex; it is $`\alpha_s`$ in that paper, written here as $`\alpha_U`$ to keep it apart
from the coefficient of the concentration profile). The model takes $`\partial U/\partial n`$ from central differences
of $`U`$ between cells. $`\beta`$ is eq. (16) of the paper. $`f(\beta)`$ is our own formula, fitted with $`\beta_s`$ = 0.765
and $`m`$ = 4.5 to 32 points read off curve 2 of Fig. 2b of the paper (the correction of the direction of the bed shear
stress); it differs from the points by at most 0.020 (3.8 % relative). $`f`$ is 0.94 at $`\beta`$ = 0.5, 0.52 at 1 and
0.15 at 2, and approaches $`(\beta_s/\beta)^2`$ at large $`\beta`$. For $`\alpha_U < -1`$ we set $`\beta`$ = 0
($`f`$ = 1). In this channel $`C_f`$ = 0.0014, and on the judged circles $`\beta`$ = 1.57–1.63 and $`f`$ = 0.22–0.23
when $`\alpha_U`$ = 0.

**Rearranging the discharges carried by the flow velocity (all configurations except on0 and sat0).** The default
rearrangement (`f_scalar_flux`) changes only the transport by the velocity $`\mathbf u`$. The part carried by the secondary
flow ($`\mathbf u_d`$) is not rearranged, so the theoretical flux above is the same with and without it. What changes is the
numerical diffusion across the flow (larger the more oblique the flow is to the grid;
[test/scalarflux](../../scalarflux/en/README.md)).

**Volume-fraction limit (cap).** `susp_cmax` is an upper limit $`c_{max}`$ on the volume fraction of suspended sediment
$`\phi = h_s/(h + h_s)`$. At each exchange with the bed, the part of $`h_s`$ after the exchange above
$`c_{max}\,h/(1 - c_{max})`$ is moved to the bed on the spot (the same treatment as cmax in XBeach[^xbeach]). Even without
the limit, a warning at the end of the run reports the number of cell updates in which $`\phi`$ before the exchange
exceeded 0.1, with the maximum value and its time (it does not appear in the configurations of this test).

**What is compared.** The streamline curvature of a circular flow is $`1/R`$, so the flux of suspended sediment that
crosses a circle of radius $`R_b`$ inward is

```math
Q(R_b, t) = 2\pi R_b\left\langle \alpha_s\,N_*\,\frac{h}{R}\,U\,h_s \right\rangle_{R_b}
```

(sat multiplies the bracket by $`f(\beta)`$). $`\langle\cdot\rangle_{R_b}`$ is the mean over the cells with
$`|R - R_b| < \Delta x/2`$; $`h`$, $`U`$ and $`h_s`$ are the computed values at each time, and $`\alpha_s`$ and
$`f(\beta)`$ are obtained from them with the equations above. The theoretical amount
$`I_{th}`$ is the trapezoidal integral of $`Q`$ over the 10 s outputs from 0 to 300 s. The computed amount $`I_{num}`$
comes from the budget of the bed and the suspended sediment in the cells outside the circle ($`R > R_b`$).

```math
I_{num}(R_b) = -\left[(1-\lambda)\,\Delta\!\sum_{R > R_b} z\,A + \Delta\!\sum_{R > R_b} h_s\,A\right]
```

($`\Delta`$ is the change from 0 s to 300 s, $`A`$ the cell area). The exchange with the bed is closed within each
cell and the transport of suspended sediment is conservative, so $`I_{num}`$ is exactly the net amount that passed the
boundary of the outer set of cells. The theoretical flux is evaluated with the computed depth, velocity and
concentration, so the comparison holds even though the flow decays.

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`h_s`$, $`C`$ | Depth, column amount of suspended sediment, depth-mean concentration $`h_s/h`$ | m, m, — |
| $`\mathbf u = (u, v)`$, $`U`$ | Depth-mean velocity and its magnitude | m/s |
| $`\mathbf u_d`$ | Velocity at which the secondary flow carries suspended sediment | m/s |
| $`r`$, $`N_*`$, $`\kappa`$ | Ratio of the near-bed transverse velocity, coefficient (7.0), streamline curvature | —, —, 1/m |
| $`f(\beta)`$, $`\beta`$, $`\beta_s`$, $`m`$ | Saturation correction, bend parameter, fitted coefficients (0.765, 4.5) | — |
| $`C_f`$, $`\alpha_U`$ | Friction coefficient $`g n^2/h^{1/3}`$, relative outward gradient of the speed | — |
| $`\phi`$, $`c_{max}`$ | Volume fraction of suspended sediment $`h_s/(h + h_s)`$ and its upper limit (0.002 in cap) | — |
| $`\alpha_s`$, $`a`$ | Coefficient of the concentration profile and its exponent | — |
| $`c_k`$, $`\kappa_K`$, $`k_z`$ | Vertical-diffusion coefficient (0.2), von Kármán constant (0.4), vertical diffusivity | —, —, m²/s |
| $`w_f`$, $`u_*`$ | Settling velocity (0.005), friction velocity | m/s |
| $`n`$ | Manning roughness coefficient (0.012) | s/m^(1/3) |
| $`\zeta`$, $`c`$, $`u_s`$ | Height above the bed $`z/h`$, vertical profiles of concentration and secondary flow | —, —, m/s |
| $`R`$, $`R_b`$ | Distance from the centre and radius of a judged circle | m |
| $`Q`$, $`I_{th}`$, $`I_{num}`$ | Inward flux, its time integral from theory and from the computation | m³/s, m³, m³ |
| $`z`$, $`\lambda`$, $`A`$ | Bed elevation, porosity (0.4), cell area (0.25) | m, —, m² |

## Pass criteria

`Check_secsusp.py` obtains $`I_{th}`$ and $`I_{num}`$ from the 10 s outputs in `result_<config>/`, and checks
conservation from `save_<config>/state.dat` (double precision). The judged circles are $`R_b`$ = 14, 14.5 and 15 m (at
least 2 m from both walls).

**1. The inward amount matches the theory** (on, ck, sat, on0 and sat0; each of the three circles). For sat and sat0, $`I_{th}`$ evaluates
$`f(\beta)`$ with the computed depth and velocity at each time ($`\alpha_U`$ comes from central differences of the speed
between cells, projected on the outward unit vector from the centre).

```math
\left|\frac{I_{num}}{I_{th}} - 1\right| < 0.05
```

Only for sat the tolerance is 0.06, because the error of the grid on the 14.0 m circle slightly exceeds 5 % (see Results).

**2. Without the secondary-flow transport nothing is carried to the centre** (off; $`I_{th}`$ is that of on on the same
circle).

```math
\left|I_{num}^{\mathrm{off}}\right| < 0.03\,I_{th}^{\mathrm{on}}
```

**3. The result does not depend on the sense of rotation** (ccw and on; each of the three circles). Cell-by-cell mirror
agreement is not checked (see Limitations).

```math
\left|\frac{I_{num}^{\mathrm{ccw}}}{I_{num}^{\mathrm{on}}} - 1\right| < 10^{-5}
```

**4. The total solids are conserved** (all eight configurations; all cells of the ring; the initial suspended sediment and
bed change are 0).

```math
\left|\sum \left[h_s + (1-\lambda)\,\Delta z\right] A\right| < 10^{-10} \sum h_s\,A
```

**5. The limit acts and does not change the transport in the middle of the channel** (cap; the 31 outputs from 0 to
300 s). In every output the maximum volume fraction over the cells of the ring satisfies
$`\max\phi \le c_{max}\,(1 + 10^{-6})`$, in at least one output $`\max\phi \ge c_{max}\,(1 - 10^{-6})`$ (the limit
acted; the outputs are single precision, hence the relative margin of $`10^{-6}`$), and on each of the three circles

```math
\left|\frac{I_{num}^{\mathrm{cap}}}{I_{num}^{\mathrm{on}}} - 1\right| < 0.01
```

There is no comparison with a reference.

## Results

![Results: plan maps of the concentration after 300 s, radial profiles, flux ratio per circle, speed and α_s over time, maximum volume fraction, bed change](figs/result.webp)

**Figure 2** (a)(b) Suspended concentration after 300 s (on, off). (c) Radial profile of the concentration after 300 s
(means over 0.5 m rings). (d) $`I_{num}/I_{th}`$ per circle. Black rings mark the judged circles and the grey band the
tolerance. off is divided by the $`I_{th}`$ of on. (e) Ring-mean speed and $`\alpha_s`$ at $`R`$ = 15 m. The dashed line is
the speed if only bottom friction slowed the flow. (f) Maximum volume fraction $`\phi`$ over time (on, sat, cap; in each
the maximum lies in a cell within 0.5 m of the inner wall). The dashed line is the limit of cap. (g) Bed change after
300 s (means over 0.5 m rings).

| Circle radius $`R_b`$ (m) | 13.0 | 13.5 | **14.0** | **14.5** | **15.0** | 15.5 | 16.0 | 16.5 | 17.0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| on $`I_{num}/I_{th}`$ | 0.430 | 0.931 | **0.989** | **0.989** | **0.996** | 0.975 | 0.954 | 0.908 | 0.794 |
| ck $`I_{num}/I_{th}`$ | 0.570 | 0.942 | **0.999** | **0.993** | **0.995** | 0.981 | 0.961 | 0.920 | 0.808 |
| sat $`I_{num}/I_{th}`$ | 0.384 | 1.132 | **1.051** | **1.002** | **1.007** | 1.001 | 0.895 | 0.742 | 0.759 |
| on0 $`I_{num}/I_{th}`$ | 0.311 | 0.796 | **1.000** | **0.995** | **0.993** | 0.972 | 0.948 | 0.899 | 0.765 |
| sat0 $`I_{num}/I_{th}`$ | 0.336 | 0.971 | **1.039** | **1.030** | **1.001** | 0.961 | 0.813 | 0.640 | 0.666 |
| off $`I_{num}/I_{th}^{\mathrm{on}}`$ | 0.001 | 0.002 | **0.002** | **0.001** | **0.001** | −0.001 | −0.001 | −0.002 | −0.005 |
| on $`I_{th}`$ (m³) | 1.637 | 0.738 | 0.642 | 0.584 | 0.509 | 0.434 | 0.347 | 0.260 | 0.185 |
| sat $`I_{th}`$ (m³) | 0.582 | 0.227 | 0.264 | 0.299 | 0.316 | 0.317 | 0.317 | 0.287 | 0.173 |
| Ratio of $`I_{num}`$, sat to on | 0.318 | 0.374 | 0.436 | 0.520 | 0.628 | 0.749 | 0.857 | 0.902 | 0.899 |

The bold columns are the judged circles, and all of them pass (criteria 1 and 2). The other circles are for reference.

| Item | Result | Verdict |
|---|---|---|
| 3. Relative difference of $`I_{num}`$ between ccw and on | −6.4e-8, −6.8e-8, −7.2e-8 | Pass |
| 4. Residual of the total solids (on, ccw, off, ck, sat, cap, on0, sat0) | +8.3e-17, +4.2e-17, −1.1e-17, −7.6e-17, −1.1e-16, +8.3e-17, −2.8e-17, −5.2e-17 m³ (the suspended amount is 0.10–0.11 m³) | Pass |
| 5. Maximum volume fraction in cap (31 outputs) | 0.0020000; the limit is reached in the 22 outputs from 50 to 260 s | Pass |
| 5. Relative difference of $`I_{num}`$ between cap and on | −0.0010, −0.0008, −0.0006 | Pass |

- In on the suspended sediment gathers at the inner wall: after 300 s the concentration in the inner ring is 7.8 times
  that of off, and in the outer ring 0.1 times (Figure 2 (c)). The two rings within 1 m of the inner wall gain 19 mm and
  6 mm, and the rings beyond 13.5 m lose 2–3 mm. In off the bed loses 0.2–0.4 mm except in the outer ring (0.1 mm of
  deposition).
- After 300 s, $`\alpha_s`$ at $`R`$ = 15 m is 0.63–0.64 in on ($`a \approx 5.3`$) and 0.21–0.22 in ck
  ($`a \approx 1.3`$). As the flow slows, $`u_*`$ drops and $`a`$ grows, so $`\alpha_s`$ increases with time
  (Figure 2 (e)).
- The closer a circle is to a wall, the further the ratio falls below 1; on the circle 1 m from the inner wall (13.0 m)
  it is 0.43 in on. The suspended sediment carried to the centre builds a steep concentration gradient in front of the
  inner wall, where the face values of the advection (MUSCL, biased upstream) differ from the cell means that the theory
  uses. In cells touching the wall the curvature is not evaluated (it is evaluated only in cells whose four neighbours are
  all wet), so the transport velocity is 0 there as well.
- off also has a slight radial transport, inward on the inner circles and outward on the outer circles (at most 0.5 % of the
  theoretical amount of on, at 17.0 m). The concentration of off is highest in the middle of the channel, where the flow
  is fastest, and falls toward both walls; the direction matches numerical diffusion of the advection smoothing it toward
  the walls. In a run without the rearrangement (not included in Run.sh) it is 10 % on the same circle.
- The speed drops from 0.5 m/s to 0.31 m/s in 300 s, faster than bottom friction alone would slow it (0.41 m/s; see
  Limitations).
- On the judged circles of sat after 300 s, $`\alpha_U`$ is −0.31 to 0.70 and $`\beta`$ is 1.42–1.87, so $`f(\beta)`$ is
  0.17–0.28 ($`\alpha_U`$ and $`\beta`$ are larger on the inner circles). The amount carried to the centre is 0.32–0.90
  times that of on, smaller on the inner circles. After 300 s the concentration in the inner ring is 0.39 times that of on
  (3.1 times that of off); the two rings within 1 m of the inner wall gain 4.3 mm and 3.1 mm (19 mm and 6 mm in on), and
  the rings beyond 15.5 m lose 1.3–2.7 mm (Figure 2 (g)).
- The ratio of sat is 1.051 on the 14.0 m circle, 6 % larger than in on (0.989). It is an error of the grid spacing. In a run
  with half the grid spacing and half the time step (0.25 m, 0.025 s; not included in Run.sh) the ratios on the three circles
  approach 1 (1.004, 1.004 and 1.002). In sat0, without the rearrangement, the ratios are 1.039, 1.030 and 1.001, and 1.011,
  0.998 and 0.998 with half the grid spacing. That the excess is not an error in implementing the formula or in the time
  integration was checked with sat0 (the $`r`$ computed with the model's formula and the $`r`$ of the check agree to within
  0.5 % at the output times, and integrating over outputs every 1 s changes the ratio by less than 0.2 %).
- Without the rearrangement the ratios of on0 are 1.000, 0.995 and 0.993, within 1.2 % of on. The part carried by the
  secondary flow is not rearranged, so rearranging the part carried by the flow velocity does not change the secondary-flow
  transport. Without the rearrangement, the numerical diffusion across the flow moves the suspended sediment gathered at the
  centre back outward, so the ratios fall on the circles near the walls (0.31 at 13.0 m and 0.77 at 17.0 m, against 0.43 and
  0.79 in on).
- The maximum volume fraction is 0.0042 in on (at 100 s) and 0.0013 in sat (at 130 s), in each case in a cell within
  0.5 m of the inner wall. The limit of cap acts only in cells within 0.6 m of the inner wall; 4–96 cells are at the
  limit in each output (most at 60 s). The excess is moved to the bed on the spot, so the deposit in front of the inner
  wall is more concentrated than in on (21 mm in the inner ring on average and at most 69 mm in a cell, against 19 mm
  and 26 mm in on). At the end the run prints
  `WARNING: geomorph: susp_cmax = 0.002 moved the excess suspended sediment to the bed in 240635 cell-updates`.

## Limitations

- The straight vertical profile of the secondary flow is our own simplification. It has not been compared with the
  Engelund profile or with a shape derived from a logarithmic velocity profile. The exponential concentration profile
  is the equilibrium shape for a diffusivity uniform in the vertical and does not represent the profile where the
  concentration is changing.
- This test checks that the model implements the equations correctly; it does not compare the size of the
  secondary-flow transport of suspended sediment with experiments or observations. The validity of $`\alpha_s`$,
  $`N_*`$ and $`f(\beta)`$ in real bends and eddies has not been checked.
- The saturation correction $`f(\beta)`$ is our own formula fitted to points read off a figure; it differs from the points
  by at most 0.020 (3.8 % relative). Curve 2 is the correction of the direction of the bed shear stress (the direction of
  bed load); using it also for the secondary-flow transport of suspended sediment is our own choice. The paper's
  correction is a ratio to the linear solution of de Vriend, and ENCflow applies it to the $`r`$ of the Engelund
  expression ($`N_*`$ = 7.0; our own choice). The lag with which the secondary flow develops and decays behind the
  curvature at the entrance and exit of a bend (eqs. (19) and (20) of the paper) is not included. For $`\alpha_U < -1`$
  (flows that slow outward faster than a free vortex) no correction is applied.
- The volume-fraction limit is a simple treatment that moves the excess to the bed on the spot (the same as cmax in
  XBeach); it does not represent the slower settling of dense suspensions (the Richardson–Zaki formula[^rz54]) or density
  effects. The limit acts only at the exchange with the bed (every `idt_geomorph` steps), and the volume fraction can
  exceed it during the advection of suspended sediment. In the configurations of this test the volume fraction stays
  below 0.1 (at most 0.0042), so the 0.1 warning is not checked here. With mixed grain sizes (`f_bedmix`) the limit
  cannot be used (the run stops at the start) and the warning does not appear.
- Circles closer than 2 m to a wall are not judged (see the table in Results). Because of the steep concentration
  gradient and the treatment of the curvature at the walls, the transport near the walls is smaller than the theory: 1 m
  from the inner wall it is 40 %.
- The result depends on the advection scheme of suspended sediment. With first-order upwind (`f_scalar_scheme = 1`) the
  ratio on the judged circles drops to 0.885–0.912 in on and 0.871–0.908 in ck, and criterion 1 fails (a run not
  included in Run.sh). Numerical diffusion acts against the secondary-flow transport; use the default MUSCL
  (`f_scalar_scheme = 3`).
- The rotating flow decays faster than bottom friction would suggest. Even without friction (a run not included in
  Run.sh), the speed at $`R`$ = 15 m drops from 0.5 to 0.36 m/s in 300 s. The cause (the staircase walls of the ring and
  numerical viscosity of the advection term) has not been investigated. The test evaluates the theoretical flux with
  the computed velocity, so it is not affected by this decay.
- The flow computation keeps the east–west mirror symmetry of this rotating flow only to about 1e-5 (relative) cell by
  cell, with or without the secondary-flow transport. Criterion 3 therefore compares the amounts that crossed the
  circles.
- Only one depth, one grain size and one grid on a flat bed. That the result approaches the theory on a finer grid has been
  checked only for the two configurations with the saturation correction (sat, sat0; see Results).
- It cannot be combined with mixed grain sizes (`f_bedmix`), wave-field sediment (`f_wfsed`) or nesting (`fn_nest`)
  ([sediment and landform change](../../../docs/en/users_guide/geomorph.md)).

## How to run

```
make
./Run.sh            # serial (8 runs; about 6 minutes on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English: python3 Fig.py en into en/figs/)
```

There is no comparison with a reference; `Check_secsusp.py` decides pass or fail. `Run.sh` copies the final state to
`save_<config>_serial/`, and `Run_MPI.sh` also checks that the MPI `state.dat` is byte-identical to it.

| File | Contents |
|---|---|
| `make_init.py` | Generates the domain mask (`mask.txt`) and the initial depth (`hinit.txt`). Shares the ring dimensions and coefficients with `Check_secsusp.py` and `Fig.py` |
| `param_on.txt` and 7 others | Parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | Input generation, the eight runs, the check |
| `Check_secsusp.py` | The check (criteria 1–5) |
| `Fig.py` | Figures 1 and 2 |
| `result_<config>/` | Output of H, Z, u, v, Hs (every 10 s) |
| `save_<config>/state.dat` | Final state, used by criterion 4 |

## Related documents

- [Sediment transport supplement](../../../docs/en/users_guide/sediment.md) §4 — transport of suspended sediment,
  exchange with the bed, the secondary-flow transport, the saturation correction and the volume-fraction limit
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — the parameters `susp_secflow`, `susp_ck`,
  `sec_sat`, `susp_cmax`
- developer.md §182 (this feature and this test), §183 (saturation in sharp bends `sec_sat` and the volume-fraction
  limit `susp_cmax`), §84.3 (secondary-flow term of bed load), §90 (correction of the velocity of suspended sediment), §255
  and §262 (rearranging the discharges carried by the flow velocity)
- [test/scalarflux](../../scalarflux/en/README.md) (rearranging the discharges, and the numerical diffusion across the flow)
- [test/suspend](../../suspend/en/README.md) (conservation and equilibrium of suspended sediment),
  [test/bendsed](../../bendsed/en/README.md) (secondary-flow term of bed load)
- [examples/tsunami_harbor](../../../examples/tsunami_harbor/en/README.md) (sand gathering at the centre of the eddy in a
  harbor; used in the sensitivity runs)

## References

[^engelund74]: Engelund, F. (1974): Flow and bed topography in channel bends. *J. Hydraul. Div. ASCE*, 100(HY11), 1631–1648. (Cited by Asahi et al. (2013) as the source of the secondary-flow coefficient N* = 7.0; the paper itself not checked)
[^asahi13]: Asahi, K., Shimizu, Y., Nelson, J. and Parker, G. (2013): Numerical simulation of river meandering with self-evolving banks. *J. Geophys. Res. Earth Surf.*, 118(4), 2208–2229. (Eq. (18) states N* = 7.0 [Engelund 1974]. Checked in developer.md §84.12)
[^bdv10]: Blanckaert, K. and de Vriend, H. J. (2010): Meander dynamics: A nonlinear model without curvature restrictions for flow in open-channel bends. *J. Geophys. Res.*, 115, F04011. doi:10.1029/2009JF001301 ($`\alpha_s`$ of eq. (15) ($`\alpha_U`$ in this document), the bend parameter of eq. (16), and the nonlinear correction of curve 2 in Fig. 2b (values read off the figure))
[^xbeach]: XBeach documentation, Input parameters (https://xbeach.readthedocs.io/en/latest/input_parameters.html): cmax (upper limit on the sediment concentration; default 0.1)
[^rz54]: Richardson, J. F. and Zaki, W. N. (1954): Sedimentation and fluidisation: Part I. *Trans. Inst. Chem. Eng.*, 32, 35–53. (Settling velocity $`w = w_0 (1 - C)^{4.65}`$, 39 % slower at a volume fraction of 0.1; the paper itself not checked)
[^fujii09]: Fujii, N., Ikeno, M., Sakakiyama, T., Matsuyama, M., Takao, M. and Mukohara, T. (2009): Hydraulic experiment on flow and topography change in harbor due to tsunami and its numerical simulation. *J. JSCE, Ser. B2 (Coastal Eng.)*, 65(1), 291–295 (in Japanese). doi:10.2208/kaigan.65.291 (Eq. (8) is the exponential profile, eq. (9) is $`k_z = \kappa u_* (h + \eta) c_k`$ with $`c_k`$ = 0.2 following Fujii et al. 1998, and eq. (10) is the near-bed concentration. The printed eq. (10) lacks $`k_z`$ in the denominator; by dimensions it reads $`a/(1 - e^{-a})\,\bar C`$)
