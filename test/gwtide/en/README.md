# test/gwtide — Tidal response of a coastal aquifer against analytical solutions

> English mirror of test/gwtide/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check compares the amplitude decay and the phase lag with which the tide of the sea is passed into the water table
of an aquifer with analytical solutions: the solution for a semi-infinite aquifer (Jacob, Ferris), the solution for an
aquifer closed at its inland end (the same solution holds on the seaward side of the cutoff wall of a subsurface dam),
and the rise of the mean water table under a large tide (Philip). The tide enters the aquifer only through the
groundwater sea boundary of the fresh/salt two-layer model (`fn_salt`)
([fresh/salt two-layer model](../../../docs/en/users_guide/salt.md), [model notes](../../../docs/en/users_guide/salt_models.md)
§6; lateral flow in [groundwater](../../../docs/en/users_guide/gwflow.md)).

All four configurations pass. In the semi-infinite aquifer, the slopes of the amplitude decay and the phase lag with
distance agree with $`k`$ within 0.02 %, and the diffusivity back-calculated by the tidal method is within +0.05 % of
the given value. The amplitude in each cell is 0.25–0.58 % smaller than the solution and the phase lag is
0.001–0.004 rad larger (a constant offset acquired within the first two cells from the coast). The check also covers
the doubling of the amplitude at a closed end, the inland side of a cutoff wall staying still, and the rise of the
inland mean water table (+0.87 % of the solution).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: sections of the four configurations, cells near the coast, tide](figs/setup.webp)

**Figure 1** Setup. (a)–(d) Longitudinal sections of the four configurations (middle column; vertical exaggeration). In
each, the northern 2 rows are sea and the aquifer is saline up to sea level throughout from the start. The southern end
of the land is a no-flow boundary, and in (c) the aquifer base of the wall row is raised to the crest +1.0 m. The band in
(a) is the fitting range of criterion 1. (e) Cells near the coast. The distance $`x`$ is measured from the centre of the
sea cell next to land. (f) Tide. The last 2 cycles are analysed.

| Item | Value |
|---|---|
| Domain and grid | a strip 3 columns wide elongated north–south (ENC grid). The northern 2 rows are sea (sea mask, ground −5 m), the land aquifer lies to the south |
| Aquifer | specific yield 0.2, hydraulic conductivity K = 1×10⁻² m/s, nonlinear Boussinesq lateral flow (`f_gwlateral = 1`), no vertical infiltration, no recharge |
| Salt | ρf = 1000 kg/m³, ρs = 1025 kg/m³ (ε = 0.025). Saline up to sea level 0 m throughout from the start (`fn_salt_hgs0`). `f_salt_gw = 1`, `f_salt_surf = 0` |
| Tide | sinusoid A sin ωt of the M2 constituent (period 12.42 h) as a polyline of 72 points per cycle, updated every step |
| Boundaries | the southern end of the land and the east and west sides are no-flow boundaries. Groundwater and the sea are connected only through the sea boundary |
| Time | dt = 9 s. 8 cycles (30 cycles for nonlin) |
| Output | Hg and Hgs maps (bil) every 1/72 cycle (621 s) over the last 2 cycles |
| Measurement | all land cells of the middle column |

| Configuration | Aquifer base, ground | Amplitude A | Δx | Land | Cycles | Solution compared | Criteria |
|---|---|---|---|---|---|---|---|
| semi | −20 m, +5 m | 0.5 m | 10 m | 145 rows (12/k) | 8 | semi-infinite aquifer | 1, 2 |
| wall | −20 m, +5 m | 0.5 m | 10 m | 30 rows (L = 2.53/k) | 8 | closed aquifer | 3 |
| dam | −20 m, +5 m | 0.5 m | 10 m | 30 seaward rows, 1 wall row, 20 inland rows | 8 | seaward of the wall: same as wall | 3, 6 |
| nonlin | −5 m, +2 m | 1.0 m | 5 m | 60 rows (5/k) | 30 | rise of the mean water table | 4, 5 |

For semi, wall and dam the diffusivity is D = 1.025 m²/s and the decay length 1/k is 120.78 m. In nonlin the amplitude
is 0.2 of the thickness and the decay length is about 60 m.

## Theory

**Diffusivity of an aquifer saline throughout.** When the aquifer is saline throughout, the salt surface coincides with
the water table ($`\zeta = \eta`$), and the total flow of the two-layer model (lateral flow plus the buoyancy term;
[model notes](../../../docs/en/users_guide/salt_models.md) §5) is $`K(1+\varepsilon)\,b\,\nabla\eta`$. Linearising the
continuity equation about the mean saturated thickness $`b`$ gives a diffusion equation.

```math
S_y\,\frac{\partial\eta}{\partial t} = \frac{\partial}{\partial x}\!\left(K(1+\varepsilon)\,b\,\frac{\partial\eta}{\partial x}\right)
\quad\Longrightarrow\quad
\frac{\partial\eta}{\partial t} = D\,\frac{\partial^2\eta}{\partial x^2},
\qquad
D = \frac{K(1+\varepsilon)\,b}{S_y}
```

$`D`$ is 2.5 % larger than $`Kb/S_y`$ for fresh water alone: salt water is heavier than fresh water and flows slightly
more for the same difference of fresh-water head.

**Semi-infinite aquifer.** For the sea level $`\eta(0,t) = A\sin\omega t`$, the solution for an aquifer extending
infinitely inland is[^jacob50][^ferris51]

```math
\eta(x,t) = A\,e^{-kx}\sin(\omega t - kx),
\qquad
k = \sqrt{\frac{\omega}{2D}}
```

The amplitude decay and the phase lag advance with the same $`k`$. The tidal method back-calculates $`D`$ from the
amplitude ratio and the phase difference at observation wells with this relation; the slope $`s_a`$ of the log amplitude
and the slope $`s_p`$ of the phase lag give, respectively,

```math
D_a = \frac{\omega}{2\,s_a^2},
\qquad
D_p = \frac{\omega}{2\,s_p^2}
```

**Aquifer closed at the inland end.** Writing $`\eta = \mathrm{Re}[H e^{i\omega t}]`$ with the complex amplitude
$`H(x)`$, the diffusion equation becomes $`i\omega H = D H''`$. The solution with $`H = A`$ at the sea and no flow
($`H' = 0`$) at the closed end $`x = L`$ is

```math
H(x) = A\,\frac{\cosh\kappa(L - x)}{\cosh\kappa L},
\qquad
\kappa = (1 + i)\,k
```

The amplitude at the closed end is $`A/\lvert\cosh\kappa L\rvert`$, twice that of the open aquifer ($`2Ae^{-kL}`$) for
$`kL \gg 1`$. A cutoff wall whose crest is above high water passes no water, so its seaward side follows the same solution
with the wall face as the closed end, and its inland side does not move.

**Mean water table under a large tide.** With a horizontal base, the nonlinear Boussinesq equation for the saturated
thickness $`b = \eta - z_b`$ can be written as diffusion of $`b^2`$. In the periodic steady state the time-mean flow is
zero, so the time mean $`\langle b^2\rangle`$ is everywhere the same as at the sea, and the mean water table at the inland
end, where the amplitude vanishes, lies above sea level[^philip73].

```math
S_y\,\frac{\partial b}{\partial t} = \frac{\partial}{\partial x}\!\left(\frac{K(1+\varepsilon)}{2}\,\frac{\partial b^2}{\partial x}\right)
\quad\Longrightarrow\quad
\langle b^2\rangle = b_0^2 + \frac{A^2}{2},
\qquad
\bar\eta_{\mathrm{end}} = \sqrt{b_0^2 + \frac{A^2}{2}} - b_0
```

With the values of nonlin, $`\bar\eta_{\mathrm{end}}`$ = 0.04975 m. The flow on an edge of the lateral flow is the
arithmetic mean of the two saturated thicknesses times the head difference, which with an equal base is proportional to
$`(b_c^2 - b_v^2)/2`$, so $`\langle b^2\rangle`$ is uniform in the discrete equations as well (the sea-boundary exchange has
the same form). For a sinusoid of amplitude $`a(x)`$, $`\langle b^2\rangle = (b_0 + \bar\eta)^2 + a^2/2`$ (neglecting
harmonics), so the mean water table in between is $`\bar\eta = \sqrt{b_0^2 + A^2/2 - a^2/2} - b_0`$ (solid line in
Figure 2 (f)).

**Effective coast.** The sea boundary exchanges water according to the difference between the head at the centre of the
sea cell (the tide) and the head of the land cell. The effective coast is therefore at the centre of the sea cell (half a
cell offshore of the land edge), and $`x`$ is measured from there.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta`$, $`\zeta`$ | water table and salt surface | m |
| $`A`$, $`\omega`$ | tidal amplitude and angular frequency ($`2\pi`$/12.42 h) | m, 1/s |
| $`K`$ | hydraulic conductivity (1×10⁻²) | m/s |
| $`\varepsilon`$ | relative density difference $`(\rho_s - \rho_f)/\rho_f`$ (0.025) | — |
| $`b`$, $`b_0`$ | saturated thickness, and at mean sea level | m |
| $`S_y`$ | specific yield (0.2) | — |
| $`D`$ | diffusivity | m²/s |
| $`k`$ | decay wavenumber ($`1/k`$ is the decay length) | 1/m |
| $`x`$ | distance from the centre of the sea cell next to land | m |
| $`L`$ | distance to the closed end (wall: the face of the southern end of the land; dam: the northern face of the cutoff wall) (305 m) | m |
| $`H`$, $`\kappa`$ | complex amplitude and complex wavenumber | m, 1/m |
| $`s_a`$, $`s_p`$ | slopes of the log amplitude and of the phase lag with distance | 1/m |
| $`z_b`$, $`b_c`$, $`b_v`$ | aquifer base, and the saturated thicknesses of the two cells of an edge | m |
| $`\langle\cdot\rangle`$, $`\bar\eta`$ | time mean and mean water table | — , m |

## Pass criteria

For each land cell of the middle column, `Check_gwtide.py` fits the water table $`\eta = z_b + h_g/S_y`$ over the 144
outputs of the last 2 cycles by least squares to the expression below, and obtains the amplitude $`\hat A`$ and the phase
lag $`\hat\varphi`$ of the fundamental. The linear trend $`s`$ absorbs the slow change of the mean water table still going
on inland (as in removing the trend in tidal analysis).

```math
\eta(t) \approx m + s\,\frac{t - \bar t}{T} + a_1\cos\omega t + b_1\sin\omega t + a_2\cos 2\omega t + b_2\sin 2\omega t,
\qquad
\hat A = \sqrt{a_1^2 + b_1^2},
\qquad
\hat\varphi = -\mathrm{atan2}(a_1,\ b_1)
```

**1. The slopes match k** (semi). For the slopes $`s_a`$ and $`s_p`$ of linear fits of $`-\ln\hat A`$ and $`\hat\varphi`$
against $`x`$ over the cells with $`0.5/k \le x \le 5/k`$ (equivalent to the tidal-method $`D`$ within ±2 %)

```math
\left|\frac{s_a}{k} - 1\right| \le 0.01,
\qquad
\left|\frac{s_p}{k} - 1\right| \le 0.01
```

**2. The values in each cell match the semi-infinite solution** (semi; each cell with $`x \le 5/k`$).

```math
\max_x \left|\frac{\hat A}{A e^{-kx}} - 1\right| \le 0.015,
\qquad
\max_x \left|\hat\varphi - kx\right| \le 0.02\ \mathrm{rad}
```

**3. The values in each cell match the closed-aquifer solution** (wall: the 30 land rows; dam: the 30 rows seaward of
the cutoff wall; $`L`$ = 305 m in both).

```math
\max_x \left|\frac{\hat A}{\lvert H(x)\rvert} - 1\right| \le 0.015,
\qquad
\max_x \left|\hat\varphi + \arg H(x)\right| \le 0.02\ \mathrm{rad}
```

**4. Mean water table at the inland end** (nonlin). $`\bar\eta`$ is the simple mean of the 144 outputs of the southernmost
land cell.

```math
\left|\frac{\bar\eta_{\mathrm{end}}}{\sqrt{b_0^2 + A^2/2} - b_0} - 1\right| \le 0.03
```

**5. ⟨b²⟩ is uniform** (nonlin; the 60 land rows). $`\langle b^2\rangle`$ is the mean of $`(\eta - z_b)^2`$ over the 144 outputs.

```math
\frac{\max_x\langle b^2\rangle - \min_x\langle b^2\rangle}{A^2/2} \le 0.03
```

**6. The inland side of the cutoff wall does not move** (dam). The Hg map of the wall row and the 20 inland rows (all 3
columns) is byte-identical to that of the first output in all 144 analysed outputs.

The tolerances are larger than the estimates of the leading spatial discretisation error $`(k\Delta x)^2/12`$ = 0.06 % and
the temporal one $`\omega\Delta t/4`$ = 0.03 %, so that differences between compilers, optimisation and numbers of ranks do
not make the check fail. There is no comparison with a reference. `Run_MPI.sh N` runs the same checks and, in addition,
reruns the four configurations with the same binary at np = 1 and confirms that the Hg and Hgs maps (`Hg*.bil`) and
`Log.txt` are byte-identical.

## Results

![Results: amplitude decay, phase lag, errors, reflection at the closed end, rise of the mean water table](figs/gwtide.webp)

**Figure 2** (a)(b) Amplitude and phase lag of semi. The yellow band is the fitting range of criterion 1. (c)(d) Errors
of criteria 2 and 3. The grey bands are the tolerances. (e) Amplitude of wall and dam and the solution with reflection at
the closed end. The points of dam inland of the cutoff wall have zero amplitude. (f) Mean water table of nonlin. The grey
band is the tolerance of criterion 4, and the solid line is the uniform-⟨b²⟩ relation computed from the computed amplitude.

| Configuration | Criterion | Quantity | Computed | Tolerance | Result |
|---|---|---|---:|---|---|
| semi | 1 | slope of the amplitude / k − 1 (tidal-method D) | −0.01 % (1.0252 m²/s, +0.02 %) | ±1 % | pass |
| semi | 1 | slope of the phase lag / k − 1 (tidal-method D) | −0.02 % (1.0255 m²/s, +0.05 %) | ±1 % | pass |
| semi | 2 | maximum amplitude error for x ≤ 5/k | 0.58 % | 1.5 % | pass |
| semi | 2 | maximum phase-lag error for x ≤ 5/k | 0.0038 rad | 0.02 rad | pass |
| wall | 3 | maximum amplitude and phase-lag errors | 0.57 %, 0.0037 rad | 1.5 %, 0.02 rad | pass |
| dam | 3 | maximum amplitude and phase-lag errors seaward of the wall | 0.57 %, 0.0037 rad | 1.5 %, 0.02 rad | pass |
| dam | 6 | outputs in which Hg of the wall and inland rows differs | 0 (of 144) | 0 | pass |
| nonlin | 4 | mean water table at the inland end / solution − 1 | +0.87 % (0.05018 m, solution 0.04975 m) | ±3 % | pass |
| nonlin | 5 | spread of ⟨b²⟩ / (A²/2) | 0.08 % | 3 % | pass |

- **Constant offset near the coast**: the amplitude is 0.25 % smaller than the solution in the cell next to the sea and
  0.48 % smaller in the second cell, and beyond that it stays 0.52–0.58 % smaller while decaying at the same rate as the
  solution (Figure 2 (c)). The phase lag also has a constant offset of 0.003–0.004 rad from the second cell on. The slopes
  agree, so the tidal-method $`D`$ is not affected. The offset is larger than the discretisation estimate (0.06 %), and
  its cause is not isolated in this check (the coastal cells of the east and west columns of the strip are corners of the
  domain, where the conveyance of the exchange with the sea becomes 5/6; [open item 00au](../../../docs/handoff/00au.md).
  The relation to the offset is not checked).
- **Distant cells**: from 5/k to 8.5/k (outside the criteria) the amplitude error stays within 1.1 % and the phase-lag
  error within 0.0033 rad. Beyond 8.5/k, where the amplitude falls below 0.1 mm, the fitted values depart strongly from
  the solution (Figure 2 (a)(b)). There the amplitude is at most 50 times the step of the water level in the float32
  output (about 2×10⁻⁶ m), and the output rounding and the slow change of the mean water table appear to affect the fit
  (not isolated).
- **Reflection at the closed end**: the amplitude at the closed end of wall is 0.0794 m (solution 0.0799 m), 2.00 times
  that of the open aquifer. The seaward side of the cutoff wall in dam has the same values as wall, and the wall row
  (Hg = 0, staying dry) and the inland water table (0.0000 m) do not move.
- **Rise of the mean water table**: the mean water table of nonlin rises inland from 0.85 cm in the cell next to the sea
  (amplitude 0.9165 m) to 5.02 cm at the southern end. ⟨b²⟩ is nearly uniform at 25.5044–25.5048 m², but about 0.9 % of
  $`A^2/2`$ larger than the sea value $`b_0^2 + A^2/2`$ = 25.5000 m², which corresponds to the +0.87 % at the southern end
  (cause not isolated).
- **The mean water table of semi is still changing**: the time constant $`(2L/\pi)^2/D`$ of the mean water table is about
  19 cycles over the domain of semi, so inland the mean water table is still changing in the 8-cycle run. Without the
  linear trend in the fit, the phase shifts by 0.02 rad in cells farther than 4/k from the sea (developer.md §155.1). Over
  the domain of nonlin (5/k) the time constant is about 3 cycles, so it settles in 30 cycles.

## Limitations

- **Confined and semi-confined aquifers**: groundwater is a single unconfined layer (storage is the specific yield). The
  tidal response of a confined aquifer, which propagates far inland through elastic storage, is not represented.
- **Shape of the coast**: the coast is a vertical cliff, and the sea is a prescribed head of salt water over the full depth
  down to the base of the land aquifer. The rise of the mean water table by a sloping beach[^nielsen90] and the seepage face at
  low tide are not represented.
- **Aquifers with fresh water**: fresh water only flows out to the sea, and only salt water enters from the sea. The
  response of aquifers with a fresh-water lens or a salt wedge is examined in the example
  [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) (the amplitude is 3 % smaller than the solution near the
  coast, and $`D`$ from the decay and the lag agrees within about 1 %; [open item 00ay](../../../docs/handoff/00ay.md)).
- **Strip and middle column**: only the middle column of the 3-column strip is judged; planar spreading and coastlines
  oblique to the grid are not checked.
- **The cutoff wall is impermeable**: the wall is represented by raising the aquifer base and does not leak, and this check has
  no tide overtopping the crest. The tidal response across a wall that leaks is checked in
  [test/gwwall](../../gwwall/en/README.md), and the salt on the inland side of a cutoff wall in
  [test/gwsill](../../gwsill/en/README.md).

## How to run

```
make
./Run.sh            # inputs → 4 configurations → Check_gwtide.py (about 20 seconds or less on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; N ≤ 16 because of the 32-row grid). Byte comparison of the 4 configurations with np = 1
python3 Fig.py      # Figures 1 and 2 into figs/ (English version: python3 Fig.py en → en/figs/)
```

`Check_gwtide.py` decides pass or fail (no comparison with a reference). The CI runs this case on every push, serially and
with MPI (np = 2).

| File | Contents |
|---|---|
| `make_input.py` | writes the sea mask, ground elevation, soil depth, initial salt and the tide `&list_tide` into `data_gwtide/` (called first by `Run.sh` and `Run_MPI.sh`) |
| `param_semi.txt`, `param_wall.txt`, `param_dam.txt`, `param_nonlin.txt` | the four configurations |
| `Run.sh`, `Run_MPI.sh` | input generation, 4 runs, checks |
| `Check_gwtide.py` | checks (criteria 1–6) |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | results (Hg and Hgs maps of the last 2 cycles, `FILENUMBER.csv`) |

## Related documents

- [Fresh/salt two-layer model](../../../docs/en/users_guide/salt.md), [model notes](../../../docs/en/users_guide/salt_models.md) §6 (groundwater sea boundary)
- [Groundwater](../../../docs/en/users_guide/gwflow.md) (lateral flow), [tide and sea level](../../../docs/en/users_guide/tide.md)
- Example [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) — the tidal method and the tidal response across the cutoff wall of a subsurface dam
- [test/gwwall](../../gwwall/en/README.md) — the tidal response across a thin cutoff wall that leaks
- [test/gwsill](../../gwsill/en/README.md), [test/freshlens](../../freshlens/en/README.md) — salt on the inland side of a cutoff wall, fresh-water lens of an island
- developer.md §155 (this check and the example), §154 (cutoff walls and steps in the aquifer base)
- [Open item 00au](../../../docs/handoff/00au.md) (corner conveyance of the sea boundary), [00ay](../../../docs/handoff/00ay.md) (remaining items on tidal response and subsurface dams)

## References

[^jacob50]: Jacob, C. E. (1950): Flow of ground water. Chapter 5 in Rouse, H. (ed.), *Engineering Hydraulics*. John Wiley and Sons, New York. (Not consulted; cited from Ferris 1951. The tidal solution is on p. 365.)
[^ferris51]: Ferris, J. G. (1951): Cyclic fluctuations of water level as a basis for determining aquifer transmissibility. Paper for the Brussels Assembly of the International Union of Geodesy and Geophysics, August 1951 (in the proceedings published by the International Association of Hydrology). Checked against the version released in advance by the U.S. Geological Survey in April 1952 (16 p., https://pubs.usgs.gov/publication/70133368).
[^philip73]: Philip, J. R. (1973): Periodic nonlinear diffusion: an integral relation and its physical consequences. *Australian Journal of Physics*, 26(4), 513–520. (Abstract only.)
[^nielsen90]: Nielsen, P. (1990): Tidal dynamics of the water table in beaches. *Water Resources Research*, 26(9), 2127–2134. (Bibliographic data only.)
