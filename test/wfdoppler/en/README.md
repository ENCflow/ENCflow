# test/wfdoppler — waves on currents: Doppler shift, conservation of the wave action flux and blocking

> English mirror of test/wfdoppler/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check compares the height of waves travelling on the current in a channel that shoals uniformly (an opposing and a
following current) with the values from the conservation of the wave action flux, using the dispersion relation on a current
solved independently here. It also checks the position of blocking, where the waves can no longer travel against the current,
and the ledger, runs with and without the effect of the current, the unsteady mode, a river-mouth jet that stops waves from
travelling up the river, and the restart. The mechanisms are in the "Change of waves by currents" part of the
[coastal wave field](../../../docs/en/users_guide/wavefield.md) chapter and in §7 of the
[technical notes](../../../docs/en/users_guide/wavefield_models.md).

Regular waves on the opposing current agree with the conservation of the action flux to a relative 1.92e-6, and on the
following current to 1.05e-4 (3.23e-5 with 72 directional bins); the effect of the current makes the energy 1.351 and 0.846
times the value from shoaling alone. Random waves with a period of 1.5 s are blocked at cell 94 (x = 467.5 m), where the
current exceeds the deep-water blocking speed g/(4ω) = 0.585 m/s.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Layout: plan of the channel with an opposing and a following current, longitudinal section, river-mouth jet](figs/setup.webp)

**Figure 1** Layout. (a) Plan of the configuration with the opposing current (vertical scale exaggerated). The current flows west
from sources in the east column (dots), and waves entering at the west side travel east. (b) Configuration with the following
current. The sources move to the west column, and the wall and the long-wave radiation side are swapped. (c) Longitudinal
section of the channel and the ranges of the checked cells. The water level is the result of the base run; it rises by about
0.21 m because of the outflow through the long-wave radiation side in the west. (d) River-mouth jet. A current of 1 m/s leaves a
10 m wide channel through the land into the sea, and waves come from the east. The yellow boxes are the checked ranges.

| Item | Value |
|---|---|
| Domain | channel 600 m × 40 m (120 × 8 cells, Δx = Δy = 5 m). Checks use the second row from the north (uniformity uses all rows) |
| Topography | bed with a uniform slope of 1/400, $`z = -3 + 1.5\,x/600`$ (`z.txt`; −2.994 m in the west end cell, −1.506 m in the east end cell) |
| Flow | sources in the end column with q = 1.2 m²/s (48 m³/s; ramped up over 10 minutes). The opposite side is long-wave radiation (reference level 0), the source side is a wall, north and south are lateral Neumann (`f_bc_n = f_bc_s = 3`). dt = 0.5 s, roughness n = 0.02 |
| Wave boundaries | `wf_bc_side = 1, 0, 2, 2` (incident in the west, absorbing in the east, lateral Neumann in the north and south) |
| Offshore waves | base: random waves $`H_{m0}`$ = 0.05 m, T = 1.5 s. opp, fol: regular waves H = 0.05 m, T = 4 s. All eastward and unidirectional, 40 directional bins |
| Wave field | quasi-steady (default). Solved every `dt_wave` = 600 s, `wf_tol` = 1e-9, `wf_itmax` = 10000 (4000 for opp and fol). Breaking by Baldock et al. (default), `f_wf_current = 1` |
| Effect of the waves on the flow | none (`wf_flow = 0`; the flow does not depend on the wave configuration) |
| Simulated time | 3600 s. Checks use the final output (`*9998.bil`) and the last row of `wavefield.csv` |

There are 13 configurations (parameter files); the item numbers refer to the Pass criteria section.

| Configuration | Difference from the base | Items |
|---|---|---|
| base `param.txt` (blk) | — | 1, 2, 10 |
| opp | regular waves T = 4 s (not blocked, not breaking) | 3, 6 |
| fol, fol72 | current reversed (eastward from sources in the west column; wall in the west, long-wave radiation in the east), regular waves T = 4 s. fol72 has 72 directional bins | 4, 5 |
| opp_u | opp in the unsteady mode (`wf_mode = 1`) from calm for 2400 s. The current also starts from rest | 6 |
| nocur | no effect of the current (`f_wf_current = 0`) | 7 |
| zero, zero_off | no sources (zero flow), 600 s. `f_wf_current` = 1 and 0 | 8 |
| river, river_nocur | river-mouth jet (120 × 80 cells, Δx = 2.5 m, `z_river.txt`). `f_wf_current` = 1 and 0. Described below the table | 9 |
| rt1 → rt2 | the base saved at 1500 s (between the wave-field updates at 1200 s and 1800 s), restored and continued to 3600 s | 10 |
| bad | `f_wf_current = 2`, 600 s | 11 |

The river-mouth jet has the same type of topography as test/wave_river. A 10 m wide channel with a bed at −1.2 m (rows 39 to
42) runs through land at +1.5 m in the west; beyond the shoreline (x = 100 m) the sea deepens with a slope of 0.02 (depth
0.2 m → 2 m), and the channel continues to x = 150 m, where the depth reaches 1.2 m. 12 m³/s (a velocity of 1 m/s; ramped up over
10 minutes) enters at the west end of the channel; the east side is long-wave radiation for the flow and incident for the waves
(random waves $`H_{m0}`$ = 0.2 m, T = 2.5 s, westward, directional spreading 20°), and the west side is a wall and absorbing for the
waves. dt = 0.25 s, roughness n = 0.025, `wf_tol` = 1e-6, 1200 s.

## Theory

**Dispersion relation on a current (Doppler shift).** A wave on the velocity component $`U_m = \mathbf U\cdot\hat{\mathbf e}_m`$ in the
direction of bin m keeps the offshore angular frequency ω, and its intrinsic angular frequency σ is shifted by the current[^bg68].
From the depth and velocity of the model, the check solves this relation for the bin θ = 0 with Newton's method on the branch that
is continuous as $`U \to 0`$ (doppler in Check_wfdoppler.py; double precision).

```math
(\omega - kU)^2 = g k \tanh kh,\qquad \sigma = \omega - kU,\qquad c_g = \frac{\sigma}{2k}\left(1 + \frac{2kh}{\sinh 2kh}\right)
```

On an opposing current (U < 0) k is larger and σ > ω; on a following current the opposite. ENCflow solves the same relation for
every cell and bin. Keeping ω fixed and solving the wavenumber of each bin directly is specific to ENCflow, and the change of ω
caused by a time-varying current is not included (an ENCflow simplification).

**Blocking.** As the opposing current grows, the line ω − kU becomes tangent to the curve σ₀(k) = √(gk tanh kh), and beyond that
there is no root. At the tangent point $`d\omega/dk = c_g + U = 0`$, and the wave action is not carried upstream. In deep water
($`\sigma^2 = gk`$, $`c_g = g/(2\sigma)`$) the tangent condition and the dispersion relation give the blocking speed in closed form
(0.585 m/s for T = 1.5 s of the base in this check, and 0.975 m/s for T = 2.5 s at the river mouth).

```math
c_g + U = 0,\quad \omega = \sigma + \frac{\sigma^2 U}{g}
\quad\Longrightarrow\quad \sigma = -\frac{g}{2U},\qquad U_b = -\frac{g}{4\omega}
```

This expression is derived here from the dispersion relation above[^bg68] and the tangent condition, not taken from a
reference (in deep water the blocking speed is a quarter of the deep-water phase speed g/ω without a current). The model
treats a bin with no root, or with $`c_g + U \le 0`$, as blocked, records the action reaching it in the ledger as
blocked and removes it.

**Conservation of the wave action flux.** On a current the wave energy is not conserved, but the wave action N = E/σ is[^bg68]. The
model solves the wave action balance (the form of SWAN[^swan] reduced to one frequency; D on the right is the dissipation by
breaking and other processes).

```math
\frac{\partial N_m}{\partial t} + \nabla\cdot\left[(c_{g,m}\hat{\mathbf e}_m + \mathbf U)N_m\right]
+ \frac{\partial (c_\theta N_m)}{\partial\theta} = -\frac{D_m}{\sigma_m}
```

In a steady state that is uniform alongshore, for unidirectional waves without dissipation, the action flux is constant. Taking
cell $`i_0`$ as the reference, the theoretical energy in each cell is given by the formula below; without a current ($`U = 0`$,
$`\sigma = \omega`$) it reduces to the conservation of the energy flux $`c_g E`$ (shoaling). The discrete steady solution evaluates
the flux with the values at the centre of the sending cell, so it satisfies this conservation law at cell centres.

```math
\frac{(c_g + U)E}{\sigma} = \mathrm{const}
\quad\Longrightarrow\quad
E_i = E_{i_0}\,\frac{\sigma_i\,(c_{g,i_0} + U_{i_0})}{\sigma_{i_0}\,(c_{g,i} + U_i)}
```

**Refraction by the current.** The refraction speed in direction space gains terms with the velocity gradient (x east, y north;
the same form as SWAN[^swan] and XBeach[^xbeach]). In fol the source column coincides with the incident column, and the velocity
doubles within one cell (the u of a source cell is half, as a mean of its faces), so this term spreads about 3 % of the
unidirectional waves into the neighbouring bins (±Δθ) (in the first-order upwind scheme in direction space θ = 0 is an extremum,
so the limited second-order correction does not act). The spread part is transported in x more slowly, at
$`c_g\cos\Delta\theta + U`$, and downstream the refraction by depth turns it back to θ = 0, so the total energy deviates from the
one-dimensional theory in proportion to $`\Delta\theta^2`$. In opp the sources are outside the checked range (at the east end), and
the agreement is at the rounding level.

```math
c_\theta = \frac{\sigma}{\sinh 2kh}\left(\frac{\partial h}{\partial x}\sin\theta - \frac{\partial h}{\partial y}\cos\theta\right)
+ \cos\theta\left(\sin\theta\frac{\partial u}{\partial x} - \cos\theta\frac{\partial u}{\partial y}\right)
+ \sin\theta\left(\sin\theta\frac{\partial v}{\partial x} - \cos\theta\frac{\partial v}{\partial y}\right)
```

**Unsteady mode and ledger.** Wave action is conserved even in a time-varying current (an adiabatic invariant), so the model keeps
its state as wave action and carries it over unchanged when the current changes. The ledger (`wavefield.csv`) counts action × ω;
in the steady base run the difference between inflow and outflow equals the sum of breaking and blocking (the inflow and outflow of
the ledger include the exchange through the lateral Neumann sides). The unsteady run (opp_u) uses cumulative quantities (J), and
the ledger closes while the current spins up. Breaking follows Baldock et al.[^baldock98]; the breaker height
$`H_b = (0.88/k)\tanh(\gamma kh/0.88)`$ falls as k grows on the opposing current, so the waves steepened before the blocking point
break.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\omega`$, $`\sigma`$ | offshore angular frequency 2π/T, intrinsic angular frequency | 1/s |
| $`k`$, $`c_g`$ | wavenumber, intrinsic group velocity | 1/m, m/s |
| $`U`$, $`U_m`$, $`U_b`$ | velocity of the current (x component, eastward positive), component in the bin direction, blocking speed | m/s |
| $`h`$, $`z`$ | water depth, bed elevation | m |
| $`E`$, $`N`$ | wave energy (regular waves ρgH²/8, random waves $`\rho g H_{m0}^2/16`$), wave action E/σ | J/m², J s/m² |
| $`H`$, $`H_{m0}`$ | wave height (regular waves), significant wave height (output Wh) | m |
| $`c_\theta`$, $`\Delta\theta`$ | refraction speed in direction space, width of a directional bin (2π/40) | rad/s, rad |
| $`D_m`$ | dissipation in a bin (breaking) | W/m² |
| $`\rho`$, $`g`$, $`\gamma`$ | density of sea water (1025), gravitational acceleration (9.8), breaker index (0.78) | kg/m³, m/s², — |

## Pass criteria

`Run.sh` checks the following 11 items, and the case passes when all hold. Items 2 to 9 are checked by `Check_wfdoppler.py` on the
second row from the north of the final output (uniformity on all rows). $`H_0`$ = 0.05 m is the offshore wave height, and $`E(H)`$ is
$`\rho gH^2/8`$ for regular waves and $`\rho gH^2/16`$ for random waves.

**1. Agreement with the reference** (base; `../Scripts/Run_case.sh`, `Compare_ref.sh`). The numbers in `Log.txt`, `wavefield.csv`,
`Wh9998.txt` and `u9998.txt` in `result/` are compared with the numbers in the same positions in `reference/` (all columns,
including column 4 of `Log.txt`, Runge). $`a`$ is the result, $`b`$ the reference and $`q`$ the last printed digit; every
printed digit must agree (ULP = 0). When `param.txt` differs from `reference/param.txt`, the comparison stops as not comparable.

```math
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) = 0
```

**2. Blocking** (base). Let $`i_b`$ be the first cell where the dispersion relation of the bin θ = 0 has no root or
$`c_g + U \le 0`$, and $`i_m`$ the first cell with $`i > 1`$ where $`H_{m0} < 0.1\,H_0`$. $`D_b`$ is the breaking dissipation in the output
(Wb), and $`i_1`$ is the last cell with $`i < i_b`$ and $`D_b \le 10^{-6}\max D_b`$. The theoretical value $`E_i^{\mathrm{th}}`$ follows the
formula in the Theory section, with the offshore waves $`E(H_0)`$ in cell 1 as the reference.

```math
\lvert i_m - i_b\rvert \le 1,\qquad \max_{i > i_b} H_{m0,i} \le 0.06\,H_0,\qquad
\max_{1 \le i \le i_1}\frac{\lvert E_i - E_i^{\mathrm{th}}\rvert}{E_i^{\mathrm{th}}} \le 3\times10^{-3},\qquad
\left\lvert\frac{E_1}{E(H_0)} - 1\right\rvert \le 5\times10^{-3}
```

In the last row of the ledger, blocked > 0, $`\lvert\mathrm{imbalance}\rvert \le 10^{-6}`$ × inflow, and breaking > blocked. For the
alongshore uniformity, the difference of the wave height between rows over cells 1 to $`i_b - 1`$ is at most $`2\times10^{-3}H_0`$ =
1e-4 m.

**3. Action flux on the opposing current** (opp). The difference of the wave height between rows is at most 1e-4 m, the relative
difference over cells 1 to 115 with cell 1 as the reference is at most $`10^{-5}`$, and the incident cell holds the offshore energy:

```math
\max_{1 \le i \le 115}\frac{\lvert E_i - E_i^{\mathrm{th}}\rvert}{E_i^{\mathrm{th}}} \le 10^{-5},
\qquad \lvert E_1 - E(H_0)\rvert \le 10^{-5}\,E(H_0)
```

**4. Action flux on the following current** (fol). The difference of the wave height between rows is at most 1e-4 m, and the
relative difference over cells 3 to 117 with cell 3 as the reference is at most $`2\times10^{-4}`$ (cells 1 and 2, with the sudden
change of the velocity at the source column, are excluded).

**5. Convergence with the directional bins** (fol72). The maximum $`w`$ of the relative difference over cells 3 to 117 decreases in
proportion to the square of the bin width: $`w_{40}/w_{72} \ge 0.8\,(72/40)^2 = 2.59`$.

**6. Unsteady mode** (opp_u and opp). After 40 minutes the maximum relative difference of the wave height (all cells) is at most
$`10^{-6}`$. In all of at least 10 rows of `wavefield.csv`, the cumulative ledger has $`\lvert\mathrm{imbalance\_J}\rvert/\mathrm{in\_J} \le 10^{-9}`$.

**7. Without the effect of the current** (nocur and base). The wave height at x = 552.5 m (cell 111) is at least $`0.5\,H_0`$ in nocur
and less than $`0.1\,H_0`$ in the base.

**8. Zero flow** (zero and zero_off). The maximum difference of the wave height over all cells is 0 (agreement to the output
precision).

**9. River-mouth jet** (river and river_nocur). The mean wave height of the cells with x = 20 to 80 m in the channel rows 39 to 42 is
at least $`0.2\,H_{m0}`$ in river_nocur and at most $`0.02\,H_{m0}`$ in river ($`H_{m0}`$ = 0.2 m). The maximum wave height at x = 100 to
200 m in the same rows is larger in river, and blocked > 0 in the ledger of river.

**10. Restart** (`Run.sh`). `state.dat`, `swflow_enc.dat` and `wavefield.dat` in `save_rt/` and `Wh9998.bil` and `u9998.bil` in
`result_rt2/` of rt1 → rt2 are byte-identical to the straight run (`save_all/`, `result/`), including the accumulated blocking.

**11. Invalid setting** (`Run.sh`). `f_wf_current = 2` stops with the message "f_wf_current must be 0 or 1".

## Results

![Results: wave height of regular waves and theory, relative difference from the action flux, velocity, σ/ω, unsteady mode](figs/result_flux.webp)

**Figure 2** Regular waves on the opposing (opp) and following (fol) current (second row from the north). (a) Wave height, with the
theory from the conservation of the action flux (solid) and shoaling without the effect of the current (dashed). (b) Relative
difference from the theory (the grey band is the tolerance of fol and fol72, the dashed line that of opp). (c) Velocity in the
model. (d) σ/ω from the independently solved dispersion relation. (e) Relative difference between the unsteady solution after
40 minutes and the quasi-steady solution. (f) Imbalance of the cumulative ledger of the unsteady run.

![Results: blocked random waves, group velocity and opposing current, relative difference, ledger](figs/result_block.webp)

**Figure 3** Base (random waves, T = 1.5 s). (a) Wave height, with the theory without dissipation and the run without the effect of
the current (nocur). (b) Intrinsic group velocity and speed of the opposing current; they meet at the blocking point. (c) Relative
difference from the theory with the offshore waves as the reference. Yellow is the checked range (upstream of breaking), grey the
tolerance. (d) Ledger of the last update (action × ω).

![Results: wave height around the river-mouth jet, wave height along the channel, jet speed and blocking speed](figs/result_river.webp)

**Figure 4** River-mouth jet. (a)(b) Wave height with and without the effect of the current. The white boxes are the checked
ranges. (c) Wave height averaged over the 4 channel rows (the grey band is the tolerance with the effect, the dashed line the
check without it). (d) Velocity in the channel and the blocking speed at the local depth (T = 2.5 s).

| Configuration | Quantity | Value | Tolerance |
|---|---|---|---|
| base | cell where blocking starts / where the height falls below 0.1 $`H_0`$ | 94 / 94 (x = 467.5 m) | difference ≤ 1 |
| base | maximum wave height beyond blocking (cells 95 to 120) | 0.0026 m | 0.003 m |
| base | relative difference upstream of breaking (cells 1 to 63) / $`E_1/E(H_0) - 1`$ | 2.28e-3 / 2.3e-3 | 3e-3 / 5e-3 |
| base | ledger: inflow / outflow / breaking / blocked | 30.11 / 1.934 / 27.25 / 0.922 W | blocked > 0, breaking > blocked |
| base | ledger imbalance ÷ inflow / uniformity (cells 1 to 93) | 7.8e-9 / 1.1e-6 m | 1e-6 / 1e-4 m |
| opp | relative difference (cells 1 to 115) / $`E_1/E(H_0) - 1`$ / uniformity | 1.92e-6 (cell 2) / 2.0e-6 / 1.7e-7 m | 1e-5 / 1e-5 / 1e-4 m |
| fol | relative difference (cells 3 to 117) / uniformity | 1.05e-4 (cell 117) / 8.6e-7 m | 2e-4 / 1e-4 m |
| fol72 | maximum relative difference / ratio to 40 bins | 3.23e-5 / 3.26 | ratio ≥ 2.59 |
| opp_u | relative difference from the quasi-steady solution / ledger imbalance ÷ inflow (40 rows) | 2.1e-7 / 2.4e-15 | 1e-6 / 1e-9 |
| nocur | wave height at x = 552.5 m (nocur / base) | 0.0496 / 0.0021 m | ≥ 0.025 / < 0.005 m |
| zero | maximum difference of the wave height from zero_off | 0 | 0 |
| river | mean wave height in the channel (with / without the effect) | 0.0000 / 0.0617 m | ≤ 0.004 / ≥ 0.04 m |
| river | maximum on the jet (with / without) / blocking in the ledger | 0.383 / 0.200 m / 127 W | with > without / > 0 |

- The 4 regression files agree with the reference in every digit, the 5 restart files are byte-identical, and `f_wf_current = 2`
  stops.
- On the opposing current (opp) U = −0.375 → −0.674 m/s, k = 0.362 → 0.517 1/m and σ/ω = 1.086 → 1.222. The energy in cell 115 is
  1.505 times that in cell 1 and 1.351 times the shoaling value without the effect of the current. On the following current (fol)
  U = 0.365 → 0.655 m/s and σ/ω = 0.932 → 0.859, and the energy in cell 117 is 0.938 times that in cell 3 and 0.846 times the
  shoaling value.
- The relative difference of opp is about 1e-6 everywhere (the cause is not isolated). That of fol grows downstream and reaches 0.53
  of the tolerance at cell 117 (Figure 2 (b)). With 72 directional bins it is 3.23e-5, and the ratio 3.26 is almost the same as
  $`(72/40)^2`$ = 3.24. In the source cell of fol u = 0.181 m/s (half of the neighbour), and the wave height falls from 0.0500 m in
  cell 1 to 0.0475 m in cell 2 (outside the check).
- In the base, blocking starts where the velocity passes the deep-water blocking speed 0.585 m/s, from 0.5845 m/s in cell 93 to
  0.5880 m/s in cell 94. In cell 93 $`c_g + U`$ is 0.017 m/s, and the wavenumber is 3.8 times the deep-water value without a current.
  The wave height grows to 0.0903 m (1.81 $`H_0`$) before the blocking point and breaks from cell 64. Of the difference of
  28.17 W between inflow and outflow, breaking removes 96.7 % and blocking 3.3 %.
- The smallest margins are the height of the small waves left beyond the blocking point (0.0026 m in cell 100; 0.86 of the
  tolerance) and the relative difference upstream of breaking (0.76 of the tolerance). The relative difference includes the part
  that turns near the blocking point and returns to the incident cell, and is the same size as the increase of the energy in the
  incident cell (2.3e-3). Beyond cell 64 breaking takes the result away from the theory, and the relative difference approaches 1
  (Figure 3 (c); not checked).
- In the unsteady run (opp_u) the action ledger closes within 2.4e-15 of the inflow in all 40 rows, also while the current spins
  up.
- At the river mouth the velocity in the channel (mean 0.98 m/s over x = 20 to 80 m) exceeds the blocking speed of 0.972 m/s at the
  local depth of 1.23 m, and the waves stop at the river mouth (as blocking by the dispersion relation, without a cut-off like
  wave_vmax of fn_wave). The wave height on the jet is 1.9 times that without the effect of the current. The imbalance of the
  ledger of river is 2.8e-5 of the inflow (not checked; `wf_tol` = 1e-6).

## Limitations

- The comparison with theory covers only the steady one-dimensional case that is uniform alongshore (unidirectional waves, the
  stretch without dissipation). For the focusing of waves by refraction on the river-mouth jet, only the comparison of larger and
  smaller with and without the effect is checked, not a theory.
- Blocked waves only have their action removed; reflection at the blocking point (conversion to shorter waves) is not represented.
  With one representative period, blocking happens to all of the energy at once (real waves are blocked from the short components
  of the spectrum first).
- The offshore angular frequency ω is constant; the change of ω caused by a time-varying current is not included (also during the
  spin-up of the current in opp_u).
- Where the current changes sharply (near the sources, at the edge of a jet), unidirectional waves spread a few percent into the
  neighbouring bins. The deviation decreases with the square of the bin width (fol72).
- The size of breaking before the blocking point (the Baldock et al. formula) is not compared with measurements or theory. Only the
  closure of the ledger and breaking > blocked are checked.
- Near blocking, the action of bins whose group velocity and current cancel moves slowly, and the quasi-steady iteration converges
  slowly (about 7000 iterations in an update while the current develops in this channel, about 2000 for the river-mouth jet;
  `wf_itmax` = 10000 and 3000).
- The waves do not act on the flow (`wf_flow = 0`). The two-way coupling of waves and currents is checked in cur of
  [test/wfcurrent](../../wfcurrent/en/README.md).

## How to run

```
make
./Run.sh            # serial + reference comparison + 11 checks (about 8 minutes or less with one thread)
./Run_MPI.sh 2      # MPI (2 ranks; the channel has 8 rows, so np ≤ 4)
python3 Fig.py      # draws Figures 1-4 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

Pass or fail is decided by the comparison with the reference (item 1), `Check_wfdoppler.py` (items 2 to 9) and the comparisons in
`Run.sh` (items 10 and 11). The longest runs are the two river-mouth configurations (120 × 80 cells) and the base and restart configurations,
where blocking converges slowly. `Run_MPI.sh` runs the base on N ranks, compares it with the serial reference at ULP = 0 and checks item 2, compares the
fields and `wavefield.csv` of the river-mouth jet (whose two-dimensional velocity gradients cross the rank boundaries) byte for
byte with a 1-rank run of the same binary, and checks the restart on N ranks. The reference is regenerated with `./Run.sh -u` only
after a person has checked the results (absolute rule 1 in CLAUDE.md). CI runs the case nightly in serial, with MPI (np = 1, 2
and 4) and with the `-fcheck=all` build (it is not in the CI for every push).

| File | Content |
|---|---|
| `make_z.py` | generates the topography `z.txt` and `z_river.txt` (the inputs are committed) |
| `param.txt` and `param_*.txt` | parameters of each configuration (13 files) |
| `Run.sh`, `Run_MPI.sh` | runs and checks (items 1 to 11) |
| `Check_wfdoppler.py` | checks (items 2 to 9; solves the dispersion relation independently; standard library only) |
| `reference/` | the `Log.txt`, `wavefield.csv`, `Wh9998.txt`, `u9998.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1 to 4 (uses the readers and the dispersion function of `Check_wfdoppler.py`) |
| `result*/` | results. The checks use the final output (`*9998.bil`) and `wavefield.csv` |

## Related documents

- [Coastal wave field](../../../docs/en/users_guide/wavefield.md) — change of waves by currents (`f_wf_current`), cost and convergence, scope
- [Technical notes on the coastal wave field](../../../docs/en/users_guide/wavefield_models.md) §7 — Doppler shift and blocking, wave action balance, cost and convergence (§5 for breaking)
- developer.md §90.7 and §90.8 (implementation and verification of stage W3)
- [test/wfshoal](../../wfshoal/en/README.md) (shoaling, refraction and breaking without currents), [test/wfcurrent](../../wfcurrent/en/README.md) (two-way coupling of waves and currents),
  [test/wave_river](../../wave_river/en/README.md) (the river-mouth rule of fn_wave)

## References

[^bg68]: Bretherton, F. P. & Garrett, C. J. R. (1968) Wavetrains in inhomogeneous moving media. Proc. R. Soc. Lond. A 302, 529–554.
[^swan]: Booij, N., Ris, R. C. & Holthuijsen, L. H. (1999) A third-generation wave model for coastal regions: 1. Model description and validation. J. Geophys. Res. 104(C4), 7649–7666.
[^xbeach]: Roelvink, D., Reniers, A., van Dongeren, A., van Thiel de Vries, J., McCall, R. & Lescinski, J. (2009) Modelling storm impacts on beaches, dunes and barrier islands. Coastal Engineering 56, 1133–1152. Formulations and defaults are from the XBeach manual (xbeach.readthedocs.io) and the public source code (params.F90).
[^baldock98]: Baldock, T. E., Holmes, P., Bunker, S. & Van Weert, P. (1998) Cross-shore hydrodynamics within an unsaturated surf zone. Coastal Engineering 34, 173–196.
