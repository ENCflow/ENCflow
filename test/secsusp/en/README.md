# test/secsusp — Secondary-flow transport that carries the suspended sediment of a rotating flow toward the centre (susp_secflow)

> English mirror of test/secsusp/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In a closed annular channel with an inner radius of 12 m and an outer radius of 18 m, a flow 1 m deep rotates at
0.5 m/s and entrains suspended sediment from a flat sand bed. The test compares the amount that the secondary-flow
transport of suspended sediment (`susp_secflow = 1` in `&list_geomorph`) carries toward the centre with the theoretical
flux. The amount of suspended sediment that crossed a circle of radius $`R_b`$ inward during 300 s is obtained from the
budget of the bed and the suspended sediment outside the circle (exact, because the transport is conservative), and is
compared with the time integral of the theoretical flux evaluated with the computed depth, velocity and concentration.
The equations are in the [sediment transport supplement](../../../docs/en/users_guide/sediment.md) §4.

On the three judged circles ($`R_b`$ = 14, 14.5 and 15 m), the computed amount is 0.993–1.000 times the theory (with
the vertical-diffusion coefficient $`c_k`$ = 0.2) and 0.996–1.025 times ($`c_k`$ = 0.8); the control without the
secondary-flow transport moves at most 0.7 % of the theoretical amount. The run rotating the other way agrees to a
relative difference of 5e-8, and the residual of the total solids is of order 1e-16 m³. On circles near the walls the
computed amount is smaller than the theory (see Results and Limitations).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the ring, radial section, vertical profiles of the secondary flow and the concentration](figs/setup.svg)

**Figure 1** Setup. (a) Plan. The flow turns clockwise around the annular channel when drawn with north up (the ccw
configuration turns the other way). The dashed lines are the judged circles of radius $`R_b`$ = 14, 14.5 and 15 m.
(b) Radial section. The water surface is slightly higher on the outside, balancing the centrifugal force, and the
secondary flow of the bend goes toward the centre near the bed and outward near the surface (the depth-averaged
computation does not resolve this circulation itself; only its effect enters the transport of suspended sediment).
(c) Assumed vertical profile of the secondary flow: a straight line from $`rU`$ at the bed to $`-rU`$ at the surface.
(d) Vertical profile of the suspended concentration, drawn with the value of $`a`$ at $`R`$ = 15 m after 300 s. The
dashed line is the depth-mean concentration $`C`$.

| Item | Value |
|---|---|
| Domain, grid | 37 m × 37 m (74 × 74 cells, Δx = Δy = 0.5 m) |
| Channel | A ring around the centre of the domain (cell-centre distance $`12 \le R \le 18`$ m; `make_init.py`). Outside is outside the domain mask (a wall) |
| Bed | Flat (z = 0). Soil-layer thickness 1 m, porosity λ = 0.4, submerged specific gravity 1.65 |
| Roughness | n = 0.012 |
| Initial state | A rotating flow of uniform speed $`U_0`$ = 0.5 m/s (user routines `vortex_cw`, `vortex_ccw`). The water surface balances the centrifugal force, $`h = 1 + (U_0^2/g)\ln(R/15\ \mathrm{m})`$ (10 mm higher on the outside). No suspended sediment |
| Suspended sediment | `f_suspend = 1`; equilibrium concentration from the simple formula (`f_esform = 1`, `susp_esa` = 1e-3, $`\tau_{*c}`$ = 0.05); grain size 0.1 mm; settling velocity $`w_f`$ = 5 mm/s (given directly); near-bed concentration coefficient β = 4 |
| Secondary-flow transport | `susp_secflow = 1`. $`N_*`$ = 7.0 (default of `sec_nstar`), $`c_k`$ = 0.2 (default of `susp_ck`; 0.8 in ck) |
| Time | dt = 0.05 s, 300 s. Exchange with the bed every step |
| Output | H, Z, u, v, Hs every 10 s to `result_<config>/` (single-precision bil), the final state to `save_<config>/state.dat` |

There are four configurations with the same terrain and the same initial depth.

| Configuration | Rotation (north up) | Secondary-flow transport | $`c_k`$ | Criteria |
|---|---|---|---|---|
| on | Clockwise | Yes | 0.2 | 1, 3, 4 |
| ccw | Counterclockwise (east–west mirror of on) | Yes | 0.2 | 3, 4 |
| off | Clockwise | No (control) | — | 2, 4 |
| ck | Clockwise | Yes | 0.8 | 1, 4 |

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

**What is compared.** The streamline curvature of a circular flow is $`1/R`$, so the flux of suspended sediment that
crosses a circle of radius $`R_b`$ inward is

```math
Q(R_b, t) = 2\pi R_b\left\langle \alpha_s\,N_*\,\frac{h}{R}\,U\,h_s \right\rangle_{R_b}
```

$`\langle\cdot\rangle_{R_b}`$ is the mean over the cells with $`|R - R_b| < \Delta x/2`$; $`h`$, $`U`$ and $`h_s`$ are the
computed values at each time, and $`\alpha_s`$ is obtained from them with the equation above. The theoretical amount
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

**1. The inward amount matches the theory** (on and ck; each of the three circles).

```math
\left|\frac{I_{num}}{I_{th}} - 1\right| < 0.05
```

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

**4. The total solids are conserved** (all four configurations; all cells of the ring; the initial suspended sediment and
bed change are 0).

```math
\left|\sum \left[h_s + (1-\lambda)\,\Delta z\right] A\right| < 10^{-10} \sum h_s\,A
```

There is no comparison with a reference.

## Results

![Results: plan maps of the concentration after 300 s, radial profiles, flux ratio per circle, speed and α_s over time](figs/result.webp)

**Figure 2** (a)(b) Suspended concentration after 300 s (on, off). (c) Radial profile of the concentration after 300 s
(means over 0.5 m rings). (d) $`I_{num}/I_{th}`$ per circle. Black rings mark the judged circles and the grey band the
tolerance. off is divided by the $`I_{th}`$ of on. (e) Ring-mean speed and $`\alpha_s`$ at $`R`$ = 15 m. The dashed line is
the speed if only bottom friction slowed the flow.

| Circle radius $`R_b`$ (m) | 13.0 | 13.5 | **14.0** | **14.5** | **15.0** | 15.5 | 16.0 | 16.5 | 17.0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| on $`I_{num}/I_{th}`$ | 0.311 | 0.796 | **1.000** | **0.995** | **0.993** | 0.972 | 0.948 | 0.899 | 0.765 |
| ck $`I_{num}/I_{th}`$ | 0.471 | 0.798 | **0.996** | **1.025** | **1.006** | 0.969 | 0.929 | 0.860 | 0.693 |
| off $`I_{num}/I_{th}^{\mathrm{on}}`$ | 0.003 | 0.009 | **0.007** | **0.004** | **0.001** | −0.014 | −0.032 | −0.069 | −0.126 |
| on $`I_{th}`$ (m³) | 2.186 | 0.861 | 0.633 | 0.578 | 0.508 | 0.433 | 0.347 | 0.260 | 0.188 |

The bold columns are the judged circles, and all of them pass (criteria 1 and 2). The other circles are for reference.

| Item | Result | Verdict |
|---|---|---|
| 3. Relative difference of $`I_{num}`$ between ccw and on | −4.6e-8, −5.1e-8, −5.7e-8 | Pass |
| 4. Residual of the total solids (on, ccw, off, ck) | −2.8e-17, +1.1e-16, +3.3e-17, +9.7e-17 m³ (the suspended amount is 0.11 m³) | Pass |

- In on the suspended sediment gathers at the inner wall: after 300 s the concentration in the inner ring is 6.5 times
  that of off, and in the outer ring 0.1 times (Figure 2 (c)). The two rings within 1 m of the inner wall gain 17 mm and
  7 mm, and the rings beyond 13.5 m lose 2–3 mm. In off the bed loses 0.1–0.5 mm except in the outer ring (0.5 mm of
  deposition).
- After 300 s, $`\alpha_s`$ at $`R`$ = 15 m is 0.63–0.64 in on ($`a \approx 5.3`$) and 0.21–0.22 in ck
  ($`a \approx 1.3`$). As the flow slows, $`u_*`$ drops and $`a`$ grows, so $`\alpha_s`$ increases with time
  (Figure 2 (e)).
- The closer a circle is to a wall, the further the ratio falls below 1; on the circle 1 m from the inner wall (13.0 m)
  it is 0.31 in on. The suspended sediment carried to the centre builds a steep concentration gradient in front of the
  inner wall, where the face values of the advection (MUSCL, biased upstream) differ from the cell means that the theory
  uses. In cells touching the wall the curvature is not evaluated (it is evaluated only in cells whose four neighbours are
  all wet), so the transport velocity is 0 there as well.
- off also has a small radial transport, inward on the inner circles and outward on the outer circles (13 % of the
  theoretical amount of on at 17.0 m). The concentration of off is highest in the middle of the channel, where the flow
  is fastest, and falls toward both walls; the direction matches numerical diffusion of the advection smoothing it toward
  the walls.
- The speed drops from 0.5 m/s to 0.31 m/s in 300 s, faster than bottom friction alone would slow it (0.41 m/s; see
  Limitations).

## Limitations

- The straight vertical profile of the secondary flow is our own simplification. It has not been compared with the
  Engelund profile or with a shape derived from a logarithmic velocity profile. The exponential concentration profile
  is the equilibrium shape for a diffusivity uniform in the vertical and does not represent the profile where the
  concentration is changing.
- This test checks that the model implements the equations correctly; it does not compare the size of the
  secondary-flow transport of suspended sediment with experiments or observations. The validity of $`\alpha_s`$ and
  $`N_*`$ in real bends and eddies has not been checked.
- Circles closer than 2 m to a wall are not judged (see the table in Results). Because of the steep concentration
  gradient and the treatment of the curvature at the walls, the transport near the walls is smaller than the theory: 1 m
  from the inner wall it is 30 %.
- The result depends on the advection scheme of suspended sediment. With first-order upwind (`f_scalar_scheme = 1`) the
  ratio on the judged circles drops to 0.685–0.827 in on and 0.620–0.687 in ck, and criterion 1 fails (a run not
  included in Run.sh). Numerical diffusion acts against the secondary-flow transport; use the default MUSCL
  (`f_scalar_scheme = 3`).
- The rotating flow decays faster than bottom friction would suggest. Even without friction (a run not included in
  Run.sh), the speed at $`R`$ = 15 m drops from 0.5 to 0.36 m/s in 300 s. The cause (the staircase walls of the ring and
  numerical viscosity of the advection term) has not been investigated. The test evaluates the theoretical flux with
  the computed velocity, so it is not affected by this decay.
- The flow computation keeps the east–west mirror symmetry of this rotating flow only to about 1e-5 (relative) cell by
  cell, with or without the secondary-flow transport. Criterion 3 therefore compares the amounts that crossed the
  circles.
- Only one depth, one grain size and one grid on a flat bed. Convergence with a finer grid has not been checked.
- It cannot be combined with mixed grain sizes (`f_bedmix`), wave-field sediment (`f_wfsed`) or nesting (`fn_nest`)
  ([sediment and landform change](../../../docs/en/users_guide/geomorph.md)).

## How to run

```
make
./Run.sh            # serial (4 runs; about 2 minutes on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English: python3 Fig.py en into en/figs/)
```

There is no comparison with a reference; `Check_secsusp.py` decides pass or fail. `Run.sh` copies the final state to
`save_<config>_serial/`, and `Run_MPI.sh` also checks that the MPI `state.dat` is byte-identical to it.

| File | Contents |
|---|---|
| `make_init.py` | Generates the domain mask (`mask.txt`) and the initial depth (`hinit.txt`). Shares the ring dimensions and coefficients with `Check_secsusp.py` and `Fig.py` |
| `param_on.txt` and 3 others | Parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | Input generation, the four runs, the check |
| `Check_secsusp.py` | The check (criteria 1–4) |
| `Fig.py` | Figures 1 and 2 |
| `result_<config>/` | Output of H, Z, u, v, Hs (every 10 s) |
| `save_<config>/state.dat` | Final state, used by criterion 4 |

## Related documents

- [Sediment transport supplement](../../../docs/en/users_guide/sediment.md) §4 — transport of suspended sediment,
  exchange with the bed, and the secondary-flow transport
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — the parameters `susp_secflow`, `susp_ck`
- developer.md §181 (this feature and this test), §84.3 (secondary-flow term of bed load), §90 (correction of the
  velocity of suspended sediment)
- [test/suspend](../../suspend/en/README.md) (conservation and equilibrium of suspended sediment),
  [test/bendsed](../../bendsed/en/README.md) (secondary-flow term of bed load)
- [examples/tsunami_harbor](../../../examples/tsunami_harbor/en/README.md) (sand gathering at the centre of the eddy in a
  harbor; used in the sensitivity runs)

## References

[^engelund74]: Engelund, F. (1974): Flow and bed topography in channel bends. *J. Hydraul. Div. ASCE*, 100(HY11), 1631–1648. (Cited by Asahi et al. (2013) as the source of the secondary-flow coefficient N* = 7.0; the paper itself not checked)
[^asahi13]: Asahi, K., Shimizu, Y., Nelson, J. and Parker, G. (2013): Numerical simulation of river meandering with self-evolving banks. *J. Geophys. Res. Earth Surf.*, 118(4), 2208–2229. (Eq. (18) states N* = 7.0 [Engelund 1974]. Checked in developer.md §84.12)
[^fujii09]: Fujii, N., Ikeno, M., Sakakiyama, T., Matsuyama, M., Takao, M. and Mukohara, T. (2009): Hydraulic experiment on flow and topography change in harbor due to tsunami and its numerical simulation. *J. JSCE, Ser. B2 (Coastal Eng.)*, 65(1), 291–295 (in Japanese). doi:10.2208/kaigan.65.291 (Eq. (8) is the exponential profile, eq. (9) is $`k_z = \kappa u_* (h + \eta) c_k`$ with $`c_k`$ = 0.2 following Fujii et al. 1998, and eq. (10) is the near-bed concentration. The printed eq. (10) lacks $`k_z`$ in the denominator; by dimensions it reads $`a/(1 - e^{-a})\,\bar C`$)
