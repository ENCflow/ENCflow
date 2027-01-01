# test/wqdisp — dispersion of water quality (along and across the flow) against the theory of the spreading and a one-dimensional analytical solution

> English mirror of test/wqdisp/README.md. The Japanese file is the master copy.

[日本語](../README.md)

With the dispersion due to the velocity differences over the depth (`wq_disp_l`, `wq_disp_t`; see the
[water-quality chapter](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t)), a cloud of a
substance must spread along and across the flow at exactly the rates given by the coefficients. This test checks it in uniform
flows in three directions relative to the grid, in a domain with side Neumann edges on all four sides, in rivers one cell wide
(straight, bending, diagonal, with levees, with a building porosity), and in rivers one cell wide that carry a substance over 10 km,
against the theory of the spreading and the analytical solution of one-dimensional advection and dispersion.

In uniform flow, the rate of the spreading agrees with the theory to 5 digits in every direction, and so it does in the rows and
columns at side Neumann edges. The spreading along rivers one cell wide is 0.9999 times the theory in straight and diagonal rivers and
1.005–1.012 times in the river that bends, and nearly the same when buildings occupy half of the cells. Two points are unfavourable. The peak concentration of a substance that travelled
10 km is 1.00–1.04 times the analytical solution in the straight and diagonal rivers, but falls to 0.82–0.84 times in the river that
bends, because the numerical diffusion of the advection is added. And when a dispersion with a large ratio of the coefficients along
and across the flow is used in a flow oblique to the grid, the treatment that keeps the concentration from becoming negative
increases the spreading across the flow (1.4–2.5 times at a ratio of 24.7).

**Contents**

- [Configurations](#configurations)
- [Theory](#theory)
- [Checks](#checks)
- [Results](#results)
- [Limitations](#limitations)
- [Run](#run)
- [Related documents](#related-documents)

## Configurations

![Layout: clouds in uniform flows in three directions, five rivers one cell wide, three rivers of 10 km](figs/setup.svg)

**Figure 1** Layout. (a) Uniform flows. The gray circles are the initial clouds, the blue ellipses the theoretical spreading after 80
seconds (both 2 standard deviations), and the arrows show the direction of the flow. (b) river and rivergv: five rivers one cell wide in one
domain. The river with levees has water at the level of the river on both sides (light blue). (c) long: three rivers of 10 km in one
domain.

| Configuration | Input | What it checks | Grid | Duration |
|---|---|---|---|---|
| u00, u22, u45 | `param_u00.txt` and so on | Uniform flows at 0°, 22.5° and 45° from east towards north. D_L = 100 h u\*, D_T = 20 h u\* | squares of 10 m; only u22 has 10 m × 8 m | 80 s, Δt = 0.8 s |
| iso | `param_iso.txt` | A dispersion of the same strength in every direction (`wq_disp_t` alone, 30 h u\*) added to a constant mixing `wq_diff` = 5 m²/s | as u22 | as above |
| over | `param_over.txt` | A dispersion too large for the time step (5 times that of u22) is reduced to the limit | as u22 | 40 s, Δt = 0.8 s |
| sharp | `param_sharp.txt` | A sharp cloud of 5 × 5 cells with an elongated dispersion (D_L/D_T = 24.7, 22.5°): range of the concentration, save and restart | squares of 10 m | 80 s, Δt = 0.25 s |
| edge | `param_edge.txt` | In a domain with side Neumann edges (type 3) on all four sides, the rows and columns at the edges spread at the same rate as the others. Flow at 22.5°, coefficients of u22 | 10 m × 8 m | 80 s, Δt = 0.8 s |
| river | `param_river.txt` | Spreading along five rivers one cell wide (D_L = 100 h u\*), and leakage through the levees | squares of 10 m; rivers 10 m or 5 m wide | 80 s, Δt = 0.4 s |
| rivergv | river plus the line `fn_gv` | Buildings occupy half of every cell of river (porosity 0.5, without the drag of the buildings) | as river | as above |
| long | `param_long.txt` | Peak concentration 2.5, 5 and 10 km downstream of a release of 10 minutes (D_L = 200 h u\*) | squares of 50 m; rivers 20 m wide | 3.5 h, Δt = 4 s |

- All except edge and long are uniform flows 2 m deep at 1 m/s with a roughness of 0.03 (h u\* = 0.167 m²/s). The flow equation is the kinematic
  wave, which keeps the flow uniform everywhere. long uses the default flow equation and the default transport scheme, in uniform flow
  2 m deep at 1.18 m/s with a roughness of 0.03.
- edge starts with a flow 2 m deep at 1 m/s over a horizontal bed (default flow equation). The flow stays uniform and only the friction of
  the bed slows it down, to 0.78 m/s after 80 seconds.
- The initial cloud, except in sharp and edge, is a normal distribution with a standard deviation of 25 m and 100 mg/L at its centre. The
  initial concentration of edge is the sum of a front that falls from 100 mg/L to 0 towards the east and one that falls in the same way
  towards the north.
- u00, u22, u45, edge, river, rivergv and long are paired with a run without the lines of the dispersion (names ending in off). In the
  pairs other than long, the advection is first-order upwind (`f_scalar_scheme = 1`), for the reason given in the next section.
- The coefficients are larger than the guide values of real rivers (5.93 h u\* for the dispersion due to the velocity differences over the
  depth, 0.15–0.6 h u\* for the mixing across the river), so that the difference of the spreading is clear. The 200 h u\* of long is within
  the range of the guide values for rivers one cell wide.

## Theory

**Equation of the dispersion.** The coefficients along the flow $`D_L`$ and across it $`D_T`$ are proportional to the depth $`h`$ and the
shear velocity $`u_*`$, and form a tensor aligned with the direction of the flow $`\boldsymbol{e}`$. $`\alpha_L`$ is `wq_disp_l` and
$`\alpha_T`$ is `wq_disp_t`. The shear velocity comes from the Manning formula ($`n`$ is the roughness, $`V`$ the magnitude of the
velocity).

```math
\mathbf{D} = D_T\,\mathbf{I} + (D_L - D_T)\,\boldsymbol{e}\,\boldsymbol{e}^{T},
\qquad
D_L = \alpha_L\,h u_*,
\quad
D_T = \alpha_T\,h u_*,
\quad
h u_* = \sqrt{g}\,n\,V\,h^{5/6}
```

**Rate of the spreading.** In a flow with constant coefficients, the variance of the cloud (the second central moment weighted with the
concentration) grows by $`2 D_L t`$ along the flow and by $`2 D_T t`$ across it, and the covariance of the two directions does not grow.
The computation adds the numerical diffusion of the advection. The first-order upwind scheme is linear in the concentration, so in the
difference between the growth with the dispersion and the growth without it, the numerical diffusion cancels exactly and only the part of
the dispersion remains.

```math
K = \frac{\Delta \sigma^2_{\text{on}} - \Delta \sigma^2_{\text{off}}}{2\,\Delta t}
\quad\Rightarrow\quad
K_L = D_L,\quad K_T = D_T,\quad K_{LT} = 0
```

**Limit of the explicit scheme.** The dispersion is computed on the links to the 8 neighbours. With the components along the grid
$`D_{xx}`$, $`D_{yy}`$ and $`D_{xy}`$, the weights of the east-west, north-south and diagonal links are as follows. In cells where the
stability number $`N_d`$, given by the sum of the weights, exceeds the limit of 0.5, the whole dispersion is multiplied by $`0.5/N_d`$.

```math
S = \frac{\lvert D_{xy} \rvert}{\Delta x\,\Delta y},
\quad
W_x = \frac{D_{xx}}{\Delta x^2} - S,
\quad
W_y = \frac{D_{yy}}{\Delta y^2} - S,
\quad
N_d = 2\,(\lvert W_x \rvert + \lvert W_y \rvert + S)\,\Delta t
```

On a square grid, when $`D_L/D_T`$ exceeds 5.83 ($`= 3 + 2\sqrt{2}`$), $`W_x`$ or $`W_y`$ becomes negative in flows that follow neither the
axes of the grid nor 45°. A link with a negative weight carries the substance from the cell with the lower concentration to the one with
the higher concentration, so its difference is limited to 2 times the differences on both sides, which prevents negative concentrations
(ENCflow's own treatment). sharp goes through this treatment.

**Side Neumann edges (edge).** The same water is taken to continue outside the edge, so the sum of a front that varies from east to west
$`f(x)`$ and one that varies from north to south $`g(y)`$, $`C = f(x,t) + g(y,t)`$, keeps this form while it spreads, also in the rows and
columns at the edges. The square of the width of a front (the second central moment of the position, weighted with the difference of the
concentration between neighbouring cells) grows at the rate $`2 D_{xx}`$ for the east-west front and $`2 D_{yy}`$ for the north-south one.
Because the flow is oblique to the grid, the dispersion also carries the substance across the edges. The amount is
$`\lvert D_{xy} \rvert\,h\,\Delta C`$ per second and per edge ($`\Delta C`$ = 100 mg/L): it leaves at the north and east edges, and the same amount
enters at the south and west edges. The coefficients decrease in proportion to the velocity, which follows this equation ($`U`$ is the initial
velocity).

```math
V(t) = \frac{U}{1 + g\,n^2\,U\,t / h^{4/3}}
```

**One-dimensional analytical solution (long).** In an infinitely long river with cross-section $`A`$ and velocity $`u`$, the concentration at
the distance $`x`$ from a release of constant strength $`M'`$ from time 0 to $`T`$ is obtained by integrating the solution for a point source
over time ($`Q = uA`$).

```math
C = \frac{M'}{Q}\left[F(x,t) - F(x,t - T)\right],
\qquad
F = \frac{1}{2}\left[\mathrm{erfc}\!\left(\frac{x - ut}{2\sqrt{D_L t}}\right)
 - e^{ux/D_L}\,\mathrm{erfc}\!\left(\frac{x + ut}{2\sqrt{D_L t}}\right)\right]
```

## Checks

The checks are made by `Check_wqdisp.py` (theory, range of the concentration, ledger, warnings), `restart_check.sh` (restart), `Run.sh`
(wrong settings) and `Run_MPI.sh` (parallel). K of the uniform flows, edge, river and rivergv is obtained for every interval of 20
seconds.

| | Configuration | Check |
|---|---|---|
| 1 | u00, u22, u45, iso | In every interval, \|K_L − D_L\|, \|K_T − D_T\| and \|K_LT\| ≤ 10⁻⁴ D_L (iso: D_T + `wq_diff` in both directions) |
| 2 | over | Agrees with the coefficients multiplied by 0.5/N_d, with the same tolerance |
| 3 | sharp | The concentration is between 0 and 100 mg/L. K of the last interval: \|K_L/D_L − 1\| ≤ 0.03 along the flow, 1 ≤ K_T/D_T ≤ 1.5 across it |
| 4 | edge | In every cell, \|C(i,j) − C(i,1) − C(1,j) + C(1,1)\| ≤ 10⁻³ mg/L (every row and every column has the same profile). K of the fronts in the rows and columns at the four edges, and the amounts that leave and enter through the edges by dispersion, are 1 ± 10⁻⁴ times the theory |
| 5 | river, rivergv | Ratio of K along the river to D_L: \|ratio − 1\| ≤ 0.03 in the river that bends, ≤ 0.001 in the other 4 |
| 6 | river, rivergv | Concentration of the water outside the levees = 0 |
| 7 | long | Peak concentration ÷ analytical solution: 0.94–1.06 in the straight and diagonal rivers, 0.80–1.06 in the river that bends |
| 8 | 17 runs | Difference between initial amount + input − output and the amount that remains ≤ 10⁻⁶ of the total |
| 9 | 17 runs | The warning that the dispersion was reduced appears in over only |
| 10 | sharp | The final state (state.dat, swflow_enc.dat, wq.dat) of a run saved at 40 s and restarted is byte-identical to that of the straight run |
| 11 | 4 wrong settings | Stop at the start with the reason (negative coefficients [two], the coefficient along the flow smaller than that across it, a dispersion with a direction on a grid without diagonal links, `p_diagratio = 0`) |
| 12 | 17 runs | The output files with N ranks are byte-identical to those with 1 rank and to the serial run |

## Results

![Cloud in the flow at 22.5° and the theoretical ellipses, rates of spreading against the theory, ratio of the spreading of the sharp cloud](figs/result.svg)

**Figure 2** (a) Cloud of u22 after 80 seconds. The lines are the contours of the concentration that correspond to 1 and 2 standard deviations.
The dashed theory is the ellipse obtained by adding $`2 D_L t`$ and $`2 D_T t`$ to the moments of the run without the dispersion; it coincides
with the computation. (b) Rate of the spreading K (with the dispersion − without). (c) Rate of the spreading of sharp divided by the given
coefficients.

| Check | Quantity | Value | Tolerance |
|---|---|---|---|
| 1 | Difference of K from the theory in u00, u22, u45, iso | 1.7×10⁻⁶, 5.0×10⁻⁷, 1.3×10⁻⁷, 4.2×10⁻⁷ D_L | 10⁻⁴ |
| 2 | Difference of K from the theory in over (N_d = 1.372; D_L goes from 83.7 to 30.5 m²/s) | 1.6×10⁻⁷ D_L | 10⁻⁴ |
| 3 | Range of the concentration of sharp, K_L/D_L, K_T/D_T | 0–100 mg/L, 1.002, 1.26 | 0–100, 1 ± 0.03, 1–1.5 |
| 4 | Difference of the profiles of the rows and columns of edge; difference of K of the fronts from the theory | 1.5×10⁻⁵ mg/L; 7.7×10⁻⁶ | 10⁻³ mg/L; 10⁻⁴ |
| | Amounts that leave and enter through the edges by dispersion (theory 133 695 g) | 133 695 g, 133 696 g | 1 ± 10⁻⁴ |
| 5 | Ratio of K to D_L in river: 3 straight rivers and the diagonal one; the river that bends | 0.9999; 1.005–1.012 | 1 ± 0.001; 1 ± 0.03 |
| | The same ratio in rivergv (porosity 0.5) | 1.0000; 1.004–1.008 | as above |
| 6 | Concentration of the water outside the levees | 0 mg/L | 0 |
| 7 | Peak concentration ÷ analytical solution of long (2.5, 5, 10 km): straight | 1.02, 1.02, 1.04 | 0.94–1.06 |
| | diagonal | 1.00, 1.01, 1.02 | 0.94–1.06 |
| | bending | 0.84, 0.83, 0.82 | 0.80–1.06 |
| 8 | Closure of the ledger | 2.8×10⁻⁸ | 10⁻⁶ |

- The differences of checks 1 and 2 have the size of the rounding of the output (single precision) and of the tail of the cloud that
  reaches the edges. The numerical diffusion of the runs without the dispersion (first-order upwind) is 4.6–6.7 m²/s along the flow and
  0–0.6 m²/s across it in the three directions. The value along the flow exceeds the given D_T (3.3 m²/s), but it cancels in the difference.
- The 0.9999 times of river come from the initial velocity, one value for all 5 rivers: in the first few steps, the velocity differs
  slightly from that of the uniform flow. The value does not change with a river as wide as the cell or half as wide, or with levees on
  both sides.
- K_T/D_T of sharp decreases every 20 seconds: 2.35, 1.57, 1.37, 1.26. The narrower the cloud (standard deviation of 1–3 cells), the
  stronger the limiting acts. K_L/D_L is 1.02–1.00.
- The restart (check 10) and the wrong settings (check 11) are all as expected. In parallel (check 12), the results with 1, 2 and 4 ranks
  are byte-identical to the serial run.

![Contours of the concentration in a domain with side Neumann edges on all four sides, and the concentration in the row at the north edge](figs/result_edge.svg)

**Figure 3** edge. (a) Contours of the concentration, gray at the start and blue after 80 seconds. Near the edges, the fronts do not bend: they
advance at right angles to the edges. (b) Concentration in the row at the north edge. The circles are the values of the middle row (without the
part of the north-south front). The dashed theory is a front whose squared width is that of the run without the dispersion plus
$`2 D_{xx} t`$. The three coincide.

- If the dispersion between the cells at the edge and the water outside is not counted, only the rows and columns at the edges spread less (in a
  run changed in this way, K is 0.68–0.94 times the theory and the concentrations of the rows differ by up to 20 mg/L). The amounts that leave
  and enter are equal, so the budget closes even if the ledger does not count them. Check 4 therefore also compares the amounts through the edges
  with the theory.

![Concentration over time in the rivers of 10 km: straight, bending, diagonal](figs/result_river.svg)

**Figure 4** Concentration 2.5, 5 and 10 km downstream of the release in long. Gray: without the dispersion. Blue: with it. Dashed: analytical
solution. Without the dispersion, the peak concentration 10 km downstream is 2.96 times the analytical solution in the straight river and 2.70
times in the diagonal one.

- The peaks up to 4 % too high in the straight and diagonal rivers come from the error of the forward time difference. With the MUSCL
  advection it is a negative diffusion of $`-u^2 \Delta t/2`$, in this run −2.8 m²/s (7 % of D_L). Halving Δt halves this error.
- The low peaks of the river that bends arise because the MUSCL advection falls back to first-order upwind at every bend. Even without the
  dispersion, the numerical diffusion alone lowers the peak to 1.2–1.3 times the analytical solution. With the dispersion, the variance of the
  time series (the square of its spread) becomes 1.45–1.47 times that of the analytical solution.

## Limitations

- **This test checks only that the substance spreads as the given coefficients say.** Whether the coefficients suit a real channel is the
  subject of the [example canal_tracer](../../../examples/canal_tracer/en/README.md), which compares with a tracer experiment in a canal.
- **In a river one cell wide that bends, the numerical diffusion of the advection is added to the dispersion.** It is proportional to velocity
  × grid spacing. In this run (1.18 m/s, cells of 50 m) it is about 18 m²/s on balance. In rivers with a small dispersion coefficient, or with
  large cells, the numerical diffusion is the larger one.
- **When D_L/D_T is larger than 5.83, the spreading across the flow becomes larger than the given value in flows that follow neither the axes
  of the grid nor 45°.** The increase is larger the narrower the cloud, and small when the cloud is wider than a few cells. The spreading along
  the flow does not change in any direction.
- The flows are uniform only. The spreading in flows whose depth or velocity varies from place to place has not been compared with a theory
  (that the concentration does not become negative and that the budget of the mass closes has been checked).
- Runs with bunds of paddy plots or breaches are not part of this test. The conditions for passing no substance are those of `wq_diff`, whose
  checks are in [test/wqsalt](../../wqsalt/en/README.md).

## Run

```bash
make                 # links to encflow / encflow_mpi
./Run.sh             # serial, about 50 seconds
./Run_MPI.sh 2       # MPI
python3 Fig.py en    # figures (needs numpy and matplotlib; the Japanese version is python3 Fig.py)
```

The maps of the input (`data_wqdisp/`) are written by `make_wqdisp.py`, which `Run.sh` calls. The shapes of the clouds and the rivers are also in
this file, and `Check_wqdisp.py` and `Fig.py` read them. The settings without the dispersion and those of rivergv (`wrk_param_*.txt`) are made
from the original ones by `cases.sh`.

## Related documents

- [River dispersion in the water-quality chapter](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t) (parameters and use)
- [Horizontal mixing in the water-quality models](../../../docs/en/users_guide/wq_models.md#7-horizontal-mixing) (mechanism of the dispersion,
  discretization, sources of the coefficients)
- [Example canal_tracer](../../../examples/canal_tracer/en/README.md) (comparison with a tracer experiment in a canal)
- [test/wqsalt](../../wqsalt/en/README.md) (checks of the constant mixing `wq_diff`), [test/tracer](../../tracer/en/README.md) (numerical diffusion of
  the advection)
- [Development record §243](../../../docs/developer/243.md) (in Japanese)
