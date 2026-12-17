# test/gwlateral — Lateral groundwater flow against the linearised Boussinesq equation

> English mirror of test/gwlateral/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks that the lateral groundwater flow (`f_gwlateral = 1` in `&list_gwflow`, the nonlinear Boussinesq
equation) follows the solution of the linearised diffusion equation for a small undulation on a flat base. It compares
the spreading of a central mound (the second moment grows at $`4D`$) and the decay rate of a cosine undulation along
narrow strips; in all four configurations the difference from theory is within 0.05 %. The equations are in
[groundwater models §4](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) and the parameters in
the [groundwater chapter](../../../docs/en/users_guide/gwflow.md#lateral-flow-f_gwlateral1-list_gwflow_lateral).

Configuration 2 switches off the transfer of blocked diagonal shares (`f_gw_opening = 0`): the conductance deficit of
the wall columns slows the decay to 0.888 times the interior theory, and the test compares it with a discrete
prediction that includes the deficit. Configurations 3 and 4 use the default transfer (`f_gw_opening = 1`) and check
that the decay rate of strips 3 columns and 1 column wide returns to the interior theory.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan and section of configuration 1, plan and initial undulation of the strips, the 8 edges](figs/setup.webp)

**Figure 1** Setup. (a) Plan of configuration 1. A mound of groundwater storage (σ = 4 m) sits in the middle of a
121 m square with no-flux walls on all four sides. The dashed circle is the spread of the mound at 1800 s
(σ = 14 m). (b) Section through the centre of configuration 1. Groundwater 1 m thick lies on a flat impermeable base,
and the mound is a 2 cm rise of the water table (exaggerated 25 times). (c) Plan of the strips of configurations 2–4
(3 × 40 and 1 × 40). (d) Initial undulation of the strips (a cosine from +4 mm at the north end to −4 mm at the south
end). (e) The 8 edges. In a wall column the outward diagonals are blocked; in a 1-column strip all diagonals are.

| Item | Value |
|---|---|
| Domain and grid | Configuration 1: 121 × 121 cells. Configurations 2, 3: 3 × 40 cells. Configuration 4: 1 × 40 cells. Δx = Δy = 1 m |
| Topography | Flat (z = 0). The bottom of the soil layer, sd0 = 2 m deep, is a flat impermeable base |
| Boundaries | No-flux walls on all four sides (the domain edges) |
| Groundwater | Specific yield sy0 = 0.2, lateral conductivity `gw_ksh_mmh = 36000` (K_sh = 0.01 m/s) |
| Initial groundwater storage | Configuration 1: hg = H0 + A exp(−r²/(2σ²)). Configurations 2–4: hg = H0 + A cos(π s/L). H0 = 0.2 m (saturated thickness 1 m), A = 4 mm, σ = 4 m, L = 40 m, s is the distance from the north end |
| How the initial state is made | An initial water depth of the same shape infiltrates entirely in the first step through Green-Ampt with a very large capacity (`gw_ksv_mmh = 3.6e6`, `gw_psif = 0`) |
| Time step | Configuration 1: dt = 0.5 s. Configurations 2–4: 0.25 s. Groundwater is also updated every step (`dt_gwflow = 0`) |
| Duration and output | Configuration 1: 1800 s, groundwater storage maps (bil, float32) every 300 s. Configurations 2–4: 3600 s, every 600 s |

| Configuration | Parameters → results | Domain | `f_gw_opening` | Quantity compared | Items judged |
|---|---|---|---|---|---|
| 1 | `param.txt` → result | 121 × 121 | 1 (default) | growth of the second moment of the mound | 1, 2 |
| 2 | `param_strip.txt` → result_strip | 3 × 40 | 0 (no transfer) | decay rate against the prediction with the wall deficit | 1, 3 |
| 3 | `param_strip_open.txt` → result_strip_open | 3 × 40 | 1 | decay rate against the interior theory | 1, 3 |
| 4 | `param_line_open.txt` → result_line_open | 1 × 40 | 1 | decay rate against the interior theory | 1, 3 |

The strips run north–south (the j direction) so that the MPI band decomposition cuts across the undulation.

## Theory

**Nonlinear Boussinesq equation.** The lateral flow solves saturated Darcy flow by 8-neighbour differences of the
total head $`H`$[^boussinesq04].

```math
h_{gw} = \frac{h_g}{s_y},
\qquad
H = (z - s_d) + h_{gw},
\qquad
q_k = K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k
```

$`h_e`$ is the saturated thickness at the interface: the mean of the two cells, capped by the thickness on the upstream
(higher-head) side. On a flat base with a small undulation $`\eta = h_g - H_0`$, replacing $`h_e`$ by the saturated
thickness $`\bar h = H_0/s_y`$ gives the diffusion equation.

```math
\frac{\partial \eta}{\partial t} = D\,\nabla^2 \eta,
\qquad
D = \frac{K_{sh}\,\bar h}{s_y} = \frac{0.01 \times 1}{0.2} = 0.05\ \mathrm{m^2/s}
```

**Spreading of the mound (configuration 1).** In a no-flux domain the second moment of the diffusion equation grows at
a constant rate whatever the initial shape, because two integrations by parts give
$`\int r^2 \nabla^2\eta\,dA = 4 \int \eta\,dA`$ (in two dimensions). A Gaussian mound spreads keeping its shape.

```math
\langle r^2 \rangle = \frac{\int r^2\,\eta\,dA}{\int \eta\,dA},
\qquad
\frac{d\langle r^2 \rangle}{dt} = 4D,
\qquad
\eta(r, t) = A\,\frac{\sigma_0^2}{\sigma^2}\exp\left(-\frac{r^2}{2\sigma^2}\right),
\quad
\sigma^2 = \sigma_0^2 + 2Dt
```

The input has $`\langle r^2\rangle = 2\sigma_0^2 = 32`$ m². At 1800 s σ = 14 m, and the mound barely reaches the edges
60 m from the centre.

**The 8-direction discrete operator.** The passage widths $`L_k`$ and distances $`\Delta s_k`$ follow the same
8-direction split as the ENC core[^tada26]. $`d`$ is `gw_diagratio` (default 1/3).

```math
L_{\mathrm{axis}} = (1 - d)\,\Delta,\ \ \Delta s_{\mathrm{axis}} = \Delta,
\qquad
L_{\mathrm{diag}} = \frac{d}{2}\sqrt2\,\Delta,\ \ \Delta s_{\mathrm{diag}} = \sqrt2\,\Delta
```

In the interior $`\sum_k (L_k/\Delta s_k)\,\lvert\boldsymbol\delta_k\rvert^2/\Delta^2 = 4(1-d) + 4 \cdot (d/2) \cdot 2 = 4`$
holds for any $`d`$ ($`\boldsymbol\delta_k`$ is the displacement to the neighbour). The discrete operator therefore also
gives $`d\langle r^2\rangle/dt = 4D`$ exactly until the mound reaches the edges.

**Decay of the strip undulation (configurations 2–4).** In a strip with no-flux walls on all sides, $`\cos(ks)`$ in the
north–south direction is an eigenfunction, and its amplitude decays exponentially.

```math
\eta = A\,e^{-\lambda t}\cos(k s),
\qquad
k = \frac{\pi}{L},
\qquad
\lambda = D\,k^2 = 3.084 \times 10^{-4}\ \mathrm{s^{-1}}
```

**Conductance deficit of the wall columns (configuration 2).** The north–south coefficient of an interior cell is the
sum over 2 axis edges and 4 diagonals, $`2(1-d) + 4 \cdot d/2 = 2`$. A wall column lacks the 2 outward diagonals and has
$`2 - d`$ ($`1 - d/2 = 0.833`$ times the interior), and a 1-column strip with walls on both sides has $`2(1-d)`$
($`1 - d = 0.667`$ times). The decay rate of the strip is predicted from the mean over the columns.

```math
\lambda_{\mathrm{pred}} = D\,k^2\,f_{\mathrm{wall}},
\qquad
f_{\mathrm{wall}} = \frac{2\,(1 - d/2) + (n_x - 2)}{n_x} = \frac{3 - d}{3} = 0.8889
\quad (n_x = 3)
```

**Transfer (configurations 3, 4).** `f_gw_opening = 1` adds the passage width of the blocked diagonals to the axis edge
that crosses the same interface. $`n_b`$ is the mean number of blocked diagonals at the two cells of the edge (0 to 2).

```math
L_{\mathrm{axis}}' = \left(1 - d + n_b\,\frac{d}{2}\right)\Delta
```

In a wall column $`n_b = 1`$ and the coefficient becomes $`2(1 - d + d/2) + d = 2`$; in a 1-column strip $`n_b = 2`$ and
the axis edge spans the full cell width ($`\Delta`$). Both return to $`f_{\mathrm{wall}} = 1`$. This transfer rule is
specific to ENCflow ([groundwater models §4](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1)).

**Eigenvalue on the grid.** On the discrete strip $`\cos(ks)`$ is an exact eigenvector, and its decay rate is smaller
than $`D k^2`$ by a relative $`k^2\Delta^2/12`$ = 0.051 %. The criteria compare with $`D k^2`$ without this difference.

```math
\lambda_{\mathrm{grid}} = D\,\frac{2\,(1 - \cos k\Delta)}{\Delta^2} = D\,k^2 \times 0.99949
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h_g`$ | groundwater storage (as a water height) | m |
| $`h_{gw}`$, $`\bar h`$ | saturated thickness and its background value (1) | m |
| $`H_0`$, $`A`$ | background storage (0.2) and amplitude of the undulation (0.004) | m |
| $`\eta`$ | undulation of storage $`h_g - H_0`$ | m |
| $`H`$ | total head | m |
| $`z`$, $`s_d`$ | ground elevation (0) and soil-layer thickness (2) | m |
| $`s_y`$ | specific yield (0.2) | — |
| $`K_{sh}`$ | lateral saturated conductivity (0.01) | m/s |
| $`D`$ | linearised diffusivity (0.05) | m²/s |
| $`q_k`$, $`L_k`$, $`\Delta s_k`$ | discharge, passage width and distance of edge $`k`$ | m³/s, m, m |
| $`d`$ | share of the side given to the diagonal edges (`gw_diagratio` = 1/3) | — |
| $`\sigma_0`$, $`\sigma`$ | initial width of the mound (4) and its width at time $`t`$ | m |
| $`k`$, $`L`$ | wavenumber of the undulation $`\pi/L`$ and length of the strip (40) | 1/m, m |
| $`\lambda`$ | decay rate of the undulation | 1/s |
| $`f_{\mathrm{wall}}`$ | north–south conductance of the strip relative to the interior | — |
| $`n_x`$, $`n_b`$ | number of columns of the strip and mean number of blocked diagonals | — |
| $`\Delta`$ | side length of a cell (1) | m |

## Pass criteria

`Check_gwlateral.py` reads Log.txt and the map output Hg*.bil (float32) of each configuration. The undulation is
$`\eta_{ij} = h_{g,ij} - \tilde H_0`$, where $`\tilde H_0`$ is the float32 representation of 0.2.

**1. The initial water infiltrates entirely in the first step, and groundwater storage is conserved** (all
configurations). $`S_{\mathrm{surf}}`$ and $`S_{\mathrm{grnd}}`$ are the domain means of surface water and groundwater
storage in Log.txt, and $`t_n`$ are the times of the records from the second row on.

```math
\max_{n \ge 1} \left\lvert S_{\mathrm{grnd}}(t_n) - S_0 \right\rvert < 10^{-13}\ \mathrm{m},
\qquad
\max_{n \ge 1} S_{\mathrm{surf}}(t_n) = 0,
\qquad
S_0 = S_{\mathrm{surf}}(0) + S_{\mathrm{grnd}}(0)
```

**2. The second moment of the mound grows at 4D** (configuration 1). A least-squares line $`\hat r^2(t)`$ is fitted to
$`\langle r^2\rangle`$ of the 6 frames from 300 to 1800 s, and its slope $`s`$ and the deviation from the line are
checked. $`r`$ is the distance from the cell centre to the centre of the domain.

```math
\left\lvert\frac{s}{4D} - 1\right\rvert \le 0.005,
\qquad
\max_n \left\lvert\langle r^2\rangle_n - \hat r^2(t_n)\right\rvert \le 10^{-3}\left(\langle r^2\rangle_{1800} - \langle r^2\rangle_{300}\right)
```

**3. The strip undulation decays exponentially at the predicted rate** (configurations 2–4). The amplitude $`a(t)`$
is the projection of the undulation on $`\cos(\pi(j - 1/2)/n_y)`$. The decay rate $`\lambda`$ comes from the first
(600 s) and last (3600 s) frames, and $`f_{\mathrm{wall}}`$ is 0.8889 for configuration 2 and 1 for configurations 3
and 4. $`\lambda_n`$ is the decay rate between consecutive frames.

```math
a(t) = \frac{2}{n_x n_y}\sum_{i,j}\eta_{ij}\cos\frac{\pi (j - 1/2)}{n_y},
\qquad
\lambda = \frac{\ln\left(a_{600}/a_{3600}\right)}{3000\ \mathrm{s}},
\qquad
\left\lvert\frac{\lambda}{D\,k^2 f_{\mathrm{wall}}} - 1\right\rvert \le 0.005,
\qquad
\frac{\max_n \lambda_n - \min_n \lambda_n}{\lambda} \le 0.005
```

There is no regression comparison with a reference.

## Results

![Results: growth of the second moment, profiles, decay along the strips, ratios judged](figs/result.webp)

**Figure 2** (a) Second moment of configuration 1. The dashed line is the theory growing at $`4D`$ from the input
$`\langle r^2\rangle`$ = 32 m², and the grey wedge is the slope tolerance ±0.5 %. (b) Undulation of every cell of
configuration 1 against the distance from the centre, with the continuum solution. (c) Decay of the amplitude in
configurations 2–4 (log scale). The solid line is the interior theory $`D k^2`$ and the dashed line the prediction with
the wall deficit. (d) Ratios judged and the tolerance (grey band). Open circles are the ratios to the eigenvalue on the
grid (reference).

| Configuration | Quantity judged | Computed | Theory or prediction | Ratio | Result |
|---|---|---:|---:|---:|---|
| 1 | slope of the second moment (300–1800 s) | 0.200007 m²/s | 4D = 0.2 m²/s | 1.00004 | pass |
| 1 | deviation from the line | 0.0327 m² | limit 0.300 m² | — | pass |
| 2 | decay rate λ | 2.74015e-4 1/s | D k² × 0.8889 = 2.74156e-4 | 0.99949 | pass |
| 3 | decay rate λ | 3.08273e-4 1/s | D k² = 3.08425e-4 | 0.99951 | pass |
| 4 | decay rate λ | 3.08272e-4 1/s | D k² = 3.08425e-4 | 0.99950 | pass |

- In every configuration the surface water is gone after the first step, and groundwater storage
  $`S_{\mathrm{grnd}}`$ keeps all printed digits of its initial value at all times (0.20002746560068 m in
  configuration 1, 0.2 m in configurations 2–4). The spread of the interval decay rates along the strips is 1.1e-5 to
  1.8e-5, so the decay is exponential.
- The decay rate of configuration 2 is 0.888 times the interior theory and matches the prediction with the wall deficit
  within 0.05 %. The deficit without the transfer depends on the strip width: the prediction is 0.667 times for a
  1-column strip and 0.992 times for a 40-column strip.
- In configurations 3 and 4 the transfer brings the decay rate back to $`D k^2`$, also for the 1-column strip that would
  decay at 0.667 times without it.
- The remaining 0.05 % in configurations 2–4 is explained by the eigenvalue on the grid (0.99949 times); the ratios to
  the eigenvalue are 1.000001 to 1.000021 (Figure 2 (d)).
- The slope of configuration 1 matches 4D within 4e-5 because two effects cancel. An independent discrete model that
  solves the same flux formula in double precision (an estimate not run by Run.sh; its centre value matches the
  computation to 5 digits) gives a slope of 4D × 1.0007.
  - The nonlinearity (the interface saturated thickness changes with the undulation) adds +0.07 %.
  - The way the criteria read the output (subtracting $`\tilde H_0`$ from the float32 output) biases cells whose
    undulation exceeds the rounding step by about −3e-9 m, and the $`r^2`$ weighting lowers the slope by −0.06 %. Both
    are less than a seventh of the 0.5 % tolerance.
- Unfavourable point: after time 0, $`\langle r^2\rangle`$ is 1.95 to 2.01 m² above the theory line (note in Figure 2 (a)).
  - In the first step the surface-flow computation runs before the groundwater, so the initial water depth (0.2 m)
    spreads once as shallow-water flow before it infiltrates. The estimated spreading of one step from rest is
    $`4 g h \Delta t^2`$ = 1.96 m².
  - The centre undulation is 0.980 times the continuum solution at 300 s and 0.995 times at 1800 s (Figure 2 (b)).
    The criteria look only at the slope, so this offset is not judged.

## Limitations

- Only the linear range of a small undulation (2 % of the background) on a flat base is checked. Strongly nonlinear
  flow with a large undulation, a sloping base and flow that saturates and seeps out are outside the test (saturation
  of a slope and the steady water table are in [test/gwtani](../../gwtani/en/README.md), the mound under recharge in
  [test/gwmound](../../gwmound/en/README.md)).
- The initial storage is made by infiltrating surface water, so the surface-flow spreading of the first step is
  included (the last item of the results). The slope of the second moment is insensitive to it, and the shape of the
  profile (Figure 2 (b)) is not judged.
- The strips run along a grid axis only. Diagonal strips and blocking by out-of-domain masks or sea cells are not
  exercised by this test (blocking is counted by the same rule).
- The layer-2 lateral flow and the subsurface saltwater zone of the two-layer salt model use the same passage widths
  but are not run here (layer-2-only lateral flow is configuration 5 of test/gwtani).
- Vertical infiltration (Green-Ampt) only makes the initial state; no rain or recharge is given.

## How to run

```
make
./Run.sh            # serial (4 runs, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks, default 2; configurations 2-4 have 40 rows, so N <= 20)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English ones in en/figs/)
```

There is no reference; `Check_gwlateral.py` decides pass or fail (the exit code of Run.sh). `Run_MPI.sh` runs the
same criteria and also compares the map output (Hg*.bil) and Log.txt (without the Runge column) byte for byte with
np = 1 of the same binary. The CI runs it serially and with MPI (np = 2) on every push.

| File | Contents |
|---|---|
| `make_init.py` | writes the initial water depth maps (data_gwlateral/h_gauss.txt, h_strip.txt, h_line.txt); Run.sh and Run_MPI.sh call it first |
| `param.txt`, `param_strip.txt`, `param_strip_open.txt`, `param_line_open.txt` | parameters of configurations 1–4 |
| `Run.sh`, `Run_MPI.sh` | input generation, the 4 runs, the checks |
| `Check_gwlateral.py` | criteria (items 1–3) |
| `Fig.py` | Figures 1 and 2 (computes the second moment and amplitudes with the same functions as the criteria) |
| `result/`, `result_strip/`, `result_strip_open/`, `result_line_open/` | results (Log.txt, Hg*.bil, FILENUMBER.csv) |

## Related documents

- [Groundwater models §4](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) — equations of
  the lateral flow, stability condition, wall conductance and transfer
- [Groundwater chapter](../../../docs/en/users_guide/gwflow.md#lateral-flow-f_gwlateral1-list_gwflow_lateral) —
  `f_gwlateral`, `gw_ksh_mmh`, `gw_diagratio`, `f_gw_opening`
- [Choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md) — why d = 1/3 for the lateral flow
- developer.md §16.1 (design of the lateral flow), §16.6 (this test, the wall conductance deficit, implementation of
  the transfer), §98 (passage widths shared by the groundwater layers)
- [test/gwtani](../../gwtani/en/README.md), [test/gwmound](../../gwmound/en/README.md),
  [test/uniflow](../../uniflow/en/README.md) (transfer in the shallow-water flow)

## References

[^boussinesq04]: Boussinesq, J. (1904): Recherches théoriques sur l'écoulement des nappes d'eau infiltrées dans le sol et sur le débit des sources. *J. Math. Pures Appl.*, 10, 5–78.
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (The original paper of the ENC grid: eight-neighbourhood connected collocated grid and the split of passage widths.)
