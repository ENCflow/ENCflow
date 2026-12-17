# test/taupart — bed-load transport with resistance partitioning on steep gravel beds (f_taupart)

> English mirror of test/taupart/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case verifies the resistance partitioning that multiplies the dimensionless shear stress $`\tau_*`$ passed to the
transport formula by a factor $`\varphi`$ of the relative depth $`h/D_{84}`$ (`f_taupart = 1`), and the effective shear stress
of Ashida and Michiue (`f_taupart = 2`). In uniform flow in a steep channel one cell wide, the steady bed-load rate is
obtained from the ledger of bed load that left through the open eastern boundary, and compared with the capacity evaluated
with the same factor and transport formula from the depth and velocity of the outlet cell. The mechanism is described in the
items "Resistance partitioning on steep gravel beds" and "Effective shear stress" of
[Sediment transport, hillslope and long-term processes](../../../docs/en/users_guide/sediment.md).

In the 7 configurations that carry bed load, the steady rate / capacity is 0.9988–0.9999 (tolerance ±0.5 %). The factor is
$`\varphi`$ = 0.880, 0.707 and 0.216 at $`h/D_{84}`$ = 8.65, 4.33 and 1.00, and the effective-shear factor is 0.351. The
configuration in which $`\varphi\tau_*`$ falls below the critical value ($`h/D_{84}`$ = 0.25) carries no bed load. The
configuration without partitioning is bit-identical to the reference.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section, long profile and measuring procedure](figs/setup.webp)

**Figure 1** Setup. (a) Plan (vertical scale stretched). Flow enters a channel one cell wide (row 4) between dry ground
2 m above the bed from the west-end cell (1, 4); the east edge is a free outflow. Yellow is the window where uniform flow
and an unmoved bed are checked, and orange is the outlet cell where the capacity is evaluated. (b) Cross-section. The mobile
layer (hatched) is 2 m thick everywhere, and below it the ground does not move. (c) Long profile and measuring procedure.
With no sediment feed the bed lowers from the upstream end, but at 1500 s this does not reach the window (Fig. 2 (d)).

| Item | Value |
|---|---|
| Domain | 500 m × 8 m (500 × 8 cells, Δx = Δy = 1 m) |
| Channel | Row 4, one cell wide. The other rows are dry ground 2 m above the bed (the dry rows on both sides are for the MPI decomposition) |
| Bed slope S | 0.05 (higher in the west) |
| Roughness n | 0.03 |
| Discharge | Section inflow at the west-end cell (1, 4), Q = 0.469545 m³/s (the same unit discharge as the supercritical configuration of test/uniflow) |
| Downstream end | Free outflow at the east edge (`f_bc_e = 1`). Bed load leaves at the capacity of the outlet cell's hydraulics and is recorded in the ledger |
| Initial depth | Manning normal depth 0.190 m along the whole channel |
| Bed load | `f_fluvial = 1`, Ashida–Michiue formula (MPM formula in d19_mpm and te_mpm), d50 = 0.01 m (0.08 m in te_cap), τ*c = 0.05, s = 1.65, porosity 0.4, `fluv_dzmax` = 0.005 m |
| Mobile layer | 2 m everywhere (`sd0`). No feed at the upstream end (`fluv_bcfeed = 0`) |
| Duration | dt = 0.1 s. Each configuration runs twice, to 1500 s and to 3000 s (Run.sh makes the 3000-s param by replacing tt and dir_result) |
| Measurements | Window x = 250–400 m (1500 s), outlet cell (500, 4) (3000 s), ledger of the east edge (the last value of each run's screen output) |

There are 11 configurations. They differ from `param.txt` (off) only in the values of `&list_geomorph` below.

| Configuration | `f_taupart` | Transport formula | D84 (m) | d50 (m) | $`h/D_{84}`$ | Factor | Items judged |
|---|---|---|---|---|---|---|---|
| off (param.txt) | 0 | Ashida–Michiue | — | 0.01 | — | 1 | 1, 2, 3 |
| d044 | 1 | Ashida–Michiue | 0.044 | 0.01 | 4.33 | φ = 0.707 | 1, 2 |
| d19 | 1 | Ashida–Michiue | 0.19 | 0.01 | 1.00 | φ = 0.216 | 1, 2 |
| d76 | 1 | Ashida–Michiue | 0.76 | 0.01 | 0.251 | φ = 0.042 (φτ* < τ*c) | 1, 2 |
| d0 | 1 | Ashida–Michiue | 0 (= 2.2 d50 = 0.022) | 0.01 | 8.65 | φ = 0.880 | 1, 2 |
| d19_mpm | 1 | MPM | 0.19 | 0.01 | 1.00 | φ = 0.216 | 1, 2 |
| te | 2 | Ashida–Michiue | — | 0.01 | — | f_e = 0.351 | 1, 2 |
| te_cap | 2 | Ashida–Michiue | — | 0.08 | — | f_e = 1 (capped) | 1, 2 |
| excl | 1 with `fluv_taufac = 0.5` | Ashida–Michiue | — | 0.01 | — | — | 4 (stop) |
| te_excl | 2 with `fluv_taufac = 0.5` | Ashida–Michiue | — | 0.01 | — | — | 4 (stop) |
| te_mpm | 2 | MPM | — | 0.01 | — | — | 4 (stop) |

$`h/D_{84}`$ and the factors are the values at the depth of the outlet cell at 3000 s (0.190–0.191 m), i.e. the values used
by item 2 (the factor column of the `Check_taupart.py` output).

## Theory

**Uniform flow.** In supercritical uniform flow the depth and velocity follow from Manning's formula[^chow59]. Since the
influence of the downstream end does not travel upstream in supercritical flow, the flow is uniform from the inflow cell to
near the downstream end.

```math
q = \frac{1}{n}\,h_n^{5/3}\,S^{1/2}
\quad\Longrightarrow\quad
h_n = \Bigl(\frac{q\,n}{S^{1/2}}\Bigr)^{3/5} = 0.190\ \mathrm{m},
\qquad
V_n = \frac{q}{h_n} = 2.47\ \mathrm{m/s},
\qquad
\mathrm{Fr} = \frac{V_n}{\sqrt{g\,h_n}} = 1.8
```

**Dimensionless shear stress.** The default `f_gravity_correction = 2` evaluates $`\tau_*`$ with the speed along the slope
and the depth normal to the ground. Its factor on the plain formula is
$`(1 + (\hat{\mathbf V}\cdot\nabla z)^2)(1 + \lvert\nabla z\rvert^2)^{1/6}`$, which for flow down a uniform slope is
$`(1 + S^2)^{7/6}`$ = 1.0029 (developer.md §93).

```math
\tau_* = \frac{n^2\,V^2}{s\,d\,h^{1/3}}\,(1 + S^2)^{7/6}
```

**Transport formulas.** The solid bed-load rate per unit width is the dimensionless rate $`q_b^*`$ times
$`\sqrt{s g d^3}`$. On the left is the Ashida–Michiue formula[^ashida72] and in the middle the MPM formula[^mpm48]; both are 0
for $`\tau_* \le \tau_{*c}`$.

```math
q_b^* = 17\,\tau_*^{3/2}\Bigl(1-\frac{\tau_{*c}}{\tau_*}\Bigr)\Bigl(1-\sqrt{\frac{\tau_{*c}}{\tau_*}}\Bigr),
\qquad
q_b^* = 8\,(\tau_* - \tau_{*c})^{3/2},
\qquad
q_b = q_b^*\,\sqrt{s\,g\,d^3}
```

**Resistance partitioning (`f_taupart = 1`).** On gravel and boulder beds where the depth is less than a few D84, the form
drag of boulders and steps makes up most of the total resistance, and a transport formula driven by the total $`\tau_*`$
overestimates the transport by orders of magnitude[^nitsche11]. Rickenmann and Recking[^rickenmann11] reduced the slope by
the ratio of a reference resistance $`f_0`$ of small-scale roughness to the total resistance $`f_{\mathrm{tot}}`$, which grows
as the relative depth falls (Ferguson's equation[^ferguson07]; $`a_1`$ = 6.5, $`a_2`$ = 2.5).

```math
\sqrt{\frac{8}{f_0}} = a_1\Bigl(\frac{h}{D_{84}}\Bigr)^{1/6},
\qquad
\sqrt{\frac{8}{f_{\mathrm{tot}}}} = \frac{a_1\,a_2\,(h/D_{84})}{\sqrt{a_1^2 + a_2^2\,(h/D_{84})^{5/3}}}
```

Taking the ratio of the two leaves a factor that depends on the relative depth only. In uniform flow $`\tau_*`$ is
proportional to the slope, so reducing the slope is the same as multiplying $`\tau_*`$ by the factor. ENCflow multiplies the
$`\tau_*`$ passed to the transport formula by this factor and keeps the critical value $`\tau_{*c}`$ of the particles. The
exponent $`e`$ is `taupart_e` (default 1.5, the value of Nitsche et al.[^nitsche11]) and $`D_{84}`$ is `fluv_d84` (0 means
$`2.2\,d_{50}`$).

```math
\varphi = \Bigl(\frac{f_0}{f_{\mathrm{tot}}}\Bigr)^{e/2}
= \Bigl\{1 + \Bigl(\frac{a_1}{a_2}\Bigr)^2\Bigl(\frac{h}{D_{84}}\Bigr)^{-5/3}\Bigr\}^{-e/2},
\qquad
q_b = q_b^*(\varphi\,\tau_*)\,\sqrt{s\,g\,d^3}
```

$`\varphi`$ acts most strongly near the threshold of the transport formula. In d19, $`\varphi`$ = 0.216, but because
$`\varphi\tau_*`$ = 0.124 is close to $`\tau_{*c}`$, the transport is 0.034 times that without the factor (Fig. 2 (b)).

**Effective shear stress (`f_taupart = 2`).** The effective friction velocity $`u_{*e}`$ is obtained from eq. (11) of
Ashida and Michiue[^ashida72], and only the leading $`\tau_*^{3/2}`$ of their eq. (23) is replaced by the effective shear
stress $`\tau_{*e}^{3/2}`$. The two threshold factors keep the total $`\tau_*`$. Since $`u_*`$ is the Manning closure
($`u_*^2 = g n^2 V^2/h^{1/3}`$), the transport is the plain formula times a factor $`f_e`$.

```math
D = \frac{V}{u_{*e}} = 6.0 + 5.75\log_{10}\frac{h}{d\,(1 + 2\tau_*)},
\qquad
f_e = \Bigl(\frac{u_{*e}}{u_*}\Bigr)^3 = \min\Bigl(1,\ \frac{h^{1/3}}{g\,n^2 D^2}\Bigr)^{3/2},
\qquad
q_b = f_e\,q_b^*(\tau_*)\,\sqrt{s\,g\,d^3}
```

Where $`u_{*e}`$ would exceed $`u_*`$ (a flat bed without form drag) and where $`D \le 0`$, $`f_e`$ = 1. The original paper
also sets $`u_{*e} = u_*`$ in the flat-bed and antidune regime (eq. (38)). te_cap is a coarse gravel with d50 = 0.08 m that
falls into this cap.

**Obtaining the steady rate.** The face of the free-outflow east edge evaluates its capacity from the depth and velocity of
the outlet cell itself and adds what passes to the ledger $`L(t)`$ (cumulative solid volume; developer.md §89.12). The
ledger over 0–1500 s includes the start-up, so the steady rate is taken from the difference between two times. The
capacity it is compared with is evaluated with the formulas above from the depth and velocity of the outlet cell at 3000 s.
The mean depth and velocity of the window are not used, because $`\varphi`$ is sensitive to the depth and the depth
difference from the outlet cell alone shifts the result by 1–2 % (developer.md §89.30).

```math
q_{\mathrm{run}} = \frac{L(3000\ \mathrm{s}) - L(1500\ \mathrm{s})}{1500\ \mathrm{s}}
```

This quantity has no analytical solution. It is compared with the capacity obtained by putting the computed hydraulics
into the same formula. In other words, the case checks that the bed load through the open-boundary face is computed as the
transport formula with the factor says, and that it is added to the ledger correctly.

| Symbol | Meaning | Unit |
|---|---|---|
| $`q`$ | Unit discharge (0.469545) | m²/s |
| $`h`$, $`V`$ | Depth and velocity | m, m/s |
| $`h_n`$, $`V_n`$ | Manning normal depth and velocity | m, m/s |
| $`S`$ | Bed slope (0.05) | — |
| $`n`$ | Manning roughness coefficient (0.03) | s/m^(1/3) |
| $`g`$ | Gravitational acceleration (executable default 9.8) | m/s² |
| $`s`$ | Submerged specific gravity of the sediment (1.65) | — |
| $`d`$ | Grain size d50 (0.01; 0.08 in te_cap) | m |
| $`D_{84}`$ | 84th-percentile grain size (`fluv_d84`) | m |
| $`\tau_*`$, $`\tau_{*c}`$ | Dimensionless shear stress and its critical value (0.05) | — |
| $`q_b^*`$, $`q_b`$ | Dimensionless transport rate and solid transport rate per unit width | —, m²/s |
| $`f_0`$, $`f_{\mathrm{tot}}`$ | Friction factors of the reference and total resistance | — |
| $`a_1`$, $`a_2`$ | Coefficients of Ferguson's equation (6.5, 2.5) | — |
| $`e`$ | Exponent of the partitioning (`taupart_e` = 1.5) | — |
| $`\varphi`$ | Factor on $`\tau_*`$ | — |
| $`u_*`$, $`u_{*e}`$ | Friction velocity and effective friction velocity | m/s |
| $`D`$ | Right-hand side of eq. (11) ($`V/u_{*e}`$) | — |
| $`f_e`$ | Factor on the transport, $`(u_{*e}/u_*)^3`$ | — |
| $`L(t)`$ | Ledger of bed load through the open boundaries (net outflow, solid) | m³ |

## Pass criteria

`Check_taupart.py` judges items 1 and 2, and `Run.sh` judges items 3 and 4. $`W`$ is the 150 cells of the window (the
channel row over x = 250–400 m), an overbar is the mean over $`W`$, and $`\sigma_h`$ is the standard deviation of the depth
over $`W`$.

**1. Uniform flow, and the bed of the window has not moved** (the 8 configurations other than the stop configurations; last
output of the 1500-s run).

```math
\left|\frac{\bar h}{h_n} - 1\right| \le 0.02,
\qquad
\left|\frac{\bar V\,\bar h}{q} - 1\right| \le 0.01,
\qquad
\frac{\sigma_h}{\bar h} \le 0.01,
\qquad
\max_{W}\,\lvert z(1500\ \mathrm{s}) - z(0)\rvert \le 0.005\ \mathrm{m}
```

**2. The steady rate equals the capacity of the formula** (the same 8 configurations). $`h_{\mathrm{out}}`$ and
$`V_{\mathrm{out}}`$ are the values of the outlet cell (500, 4) in the last output of the 3000-s run; $`\varphi`$ applies only
to the `f_taupart = 1` configurations and $`f_e`$ only to the `f_taupart = 2` configurations, and both are 1 elsewhere. The
$`g`$ in $`\sqrt{s g d^3}`$ is 9.81, and the $`g`$ in the formula of $`f_e`$ is 9.8.

```math
\tau_{*,\mathrm{out}} = \frac{n^2 V_{\mathrm{out}}^2}{s\,d\,h_{\mathrm{out}}^{1/3}}\,(1 + S^2)^{7/6},
\qquad
q_{\mathrm{f}} = f_e\,q_b^*(\varphi\,\tau_{*,\mathrm{out}})\,\sqrt{s\,g\,d^3}\times 1\ \mathrm{m},
\qquad
\left|\frac{q_{\mathrm{run}}}{q_{\mathrm{f}}} - 1\right| \le 0.005
```

A configuration with $`q_{\mathrm{f}} = 0`$ ($`\varphi\tau_{*,\mathrm{out}} \le \tau_{*c}`$) must have $`q_{\mathrm{run}} = 0`$
(exactly 0). In addition, te must have $`0.2 < f_e < 0.6`$, and te_cap must have $`f_e = 1`$ (capped).

**3. The configuration without partitioning is bit-identical to the reference** (off). `Compare_ref.sh` compares
`result/Log.txt` with `reference/Log.txt`. Identical bytes pass. Otherwise the numbers are compared one by one and
must show zero difference (ULP = 0, RTOL = 0). If `param.txt` differs from `reference/param.txt` (ignoring comments
and blanks), the comparison stops without comparing.

**4. Combinations stop at initialisation** (excl, te_excl, te_mpm). A configuration passes when the executable ends with a
non-zero exit code and the screen output contains the stop message (`requires fluv_taufac = 1` for excl,
`f_taupart = 2 requires fluv_taufac = 1` for te_excl, `requires f_qbform = 1` for te_mpm).

`Run_MPI.sh N` checks the regression of param.txt (ULP = 0, RTOL = 0, as in the serial run), and that the `Log.txt` of
d19 and te is byte-identical to the serial `Log_d19_serial.txt` and `Log_te_serial.txt` left by `Run.sh`.

## Results

![Results: value of item 2, factor curves, effective-shear factor and bed change](figs/result.webp)

**Figure 2** (a) Value judged by item 2 (steady rate / capacity of the formula from the outlet h, V). The grey band is the
±0.5 % tolerance. (b) The partitioning factor $`\varphi`$ (dashed) and how much it changes the transport (solid: Ashida–Michiue,
dotted: MPM; $`\tau_*`$ is the outlet value of off, 0.580). The dots are the ledger rate of the runs divided by the capacity of
the formula without the factor; d76 carries no bed load. (c) The effective-shear factor $`f_e`$ as a function of the grain
size (depth and velocity are the outlet values of te). Grey is the range judged for te. (d) Long profile of the bed change
along the channel. Grey is the tolerance of item 1 (window, 1500 s).

| Configuration | $`\bar h/h_n`$ | $`\bar V\bar h/q`$ | $`h_{\mathrm{out}}`$ (m) | $`\varphi\tau_{*,\mathrm{out}}`$ | Factor | $`q_{\mathrm{run}}`$ (m³/s) | $`q_{\mathrm f}`$ (m³/s) | Item 2 ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| off | 1.0002 | 0.9976 | 0.1902 | 0.5798 | 1 | 0.019476 | 0.019487 | 0.9994 |
| d044 | 1.0005 | 0.9981 | 0.1905 | 0.4074 | 0.7070 | 0.010130 | 0.010137 | 0.9993 |
| d19 | 1.0012 | 0.9994 | 0.1906 | 0.1244 | 0.2158 | 0.000656 | 0.000656 | 0.9999 |
| d76 | 1.0018 | 1.0001 | 0.1907 | 0.0241 | 0.0419 | 0 | 0 | no bed load |
| d0 | 1.0002 | 0.9976 | 0.1903 | 0.5087 | 0.8802 | 0.015345 | 0.015363 | 0.9988 |
| d19_mpm | 1.0012 | 0.9994 | 0.1907 | 0.1244 | 0.2159 | 0.000653 | 0.000653 | 0.9999 |
| te | 1.0007 | 0.9985 | 0.1906 | 0.5760 | 0.3514 | 0.006766 | 0.006769 | 0.9995 |
| te_cap | 1.0012 | 0.9995 | 0.1906 | 0.0721 | 1 | 0.001529 | 0.001530 | 0.9993 |

The factor column is $`\varphi f_e`$. Item 3 passes with `result/Log.txt` byte-identical, and item 4 passes with all 3
configurations stopping with their messages.

- The item-2 ratio is 0.9988–0.9999; the largest deviation is −0.12 % in d0 (a quarter of the tolerance). The
  $`\sqrt{s g d^3}`$ of the judged formula uses $`g`$ = 9.81, which differs from the $`g`$ of the executable (default 9.8), so
  this difference alone makes the ratio 0.05 % smaller.
- Relative to the capacity of the formula without the factor, the ledger rate is 0.79 times in d0, 0.53 times in d044,
  0.35 times in te, and 0.034 times in d19 (0.053 times in d19_mpm with the MPM formula).
- Because of the start-up, the mean ledger rate over 0–1500 s is 0.6 % above the steady rate in off. The ledger of d76 is
  the same 3.41e-5 m³ at 1500 s and 3000 s (moved only during the start-up), and the difference is exactly 0.
- In item 1 the mean depth is within 0.2 % of the normal depth and the discharge within 0.3 %. The coefficient of variation
  of the depth is 0.00025 or less.
- The largest bed change in the window is 0.70 mm in off at 1500 s (x = 397 m), 0.10 mm in d0 and 0 elsewhere. The value
  of off is not the upstream lowering but the tail of the lowering toward the outlet (Fig. 2 (d)). At 3000 s, which is not
  judged, it is 4.2 mm in off, close to the 5 mm tolerance.
- The upstream lowering (where |Δz| > 1 mm) reaches, at 1500 s, x = 163 m in off, 141 m in d0, 111 m in d044, 104 m in te,
  74 m in te_cap, 33 m in d19 and 31 m in d19_mpm. Counted with |Δz| > 0.01 mm, off reaches 212 m. By 3000 s, off and d0
  have used up the 2 m mobile layer at the upstream end (in the 3000-s runs the soil-depth limiter acts 2808 times in off
  and 65 times in d0).
- The outlet cell drops because of the property of the free-outflow boundary (developer.md §89.22): in off by 3.2 cm at
  1500 s and 3.3 cm at 3000 s, in d0 by 1.6 cm, and by 0.3 cm or less elsewhere. Since the capacity is evaluated from the
  outlet depth and velocity at that time, this does not affect item 2.
- The limit `fluv_dzmax` on the bed change per step acts on 7412 edges in off, 3356 in d0 and 1489 in d044. The counts are
  the same in the 1500-s and 3000-s runs, so all of it happens before 1500 s.
- The long profile of the upstream lowering in d19 and d19_mpm has a stepped oscillation over 2–3 cells (Fig. 2 (d),
  x = 15–40 m). It is not judged.

## Limitations

- The case does not compare the transport formulas or the partitioning with measurements. It checks the agreement with the
  capacity obtained by putting the computed hydraulics into the same formula (consistency of the implementation and the
  ledger). How strongly the factors act is set by the formulas, whose validity rests on the field-data evaluations of the
  original papers[^rickenmann11][^nitsche11].
- The partitioning does not change the flow resistance (n is given). The problem that a constant n equivalent to the grain
  size overpredicts the velocity on shallow gravel and boulder beds remains (the item on the related flow-side issue in the
  [guide](../../../docs/en/users_guide/sediment.md)).
- Only uniform flow in a channel one cell wide with constant slope is covered. Non-uniform flow, bedforms, spatial variation
  of the relative depth and the slope-factor settings 0 and 1 are not exercised.
- The path that obtains D84 from the composition of the exchange layer with mixed grain sizes, and the application of the
  effective shear stress to the size fractions, are checked in [test/bedmix](../../bedmix/en/README.md). The paths where the
  factor acts on the toe of bank erosion (`f_berode`) and on the cover capacity of bedrock incision (`f_rockinc`) are not
  checked (only this case and test/bedmix use `f_taupart` in test/).
- Item 1 is judged at 1500 s only. The bed change in the window at 3000 s is not judged (4.2 mm in off, as above).
- The MPI checks cover only the two configurations d19 and te and the regression.

## How to run

```
make
./Run.sh            # serial (16 runs and 3 stop checks; about 18 min or less on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

Only the `Log.txt` of param.txt (off at 1500 s) is compared with the reference. Pass or fail is decided by `Compare_ref.sh`
(item 3), the stop checks in `Run.sh` (item 4) and `Check_taupart.py` (items 1 and 2).

| File | Contents |
|---|---|
| `make_init.py` | Generates the ground and initial depth. Shares the constants of size, slope, roughness, discharge and window with `Check_taupart.py` and `Fig.py` |
| `param.txt` | off (no partitioning, 1500 s). Compared with the reference |
| `param_<configuration>.txt` | Parameters of each configuration (1500 s). `Run.sh` makes `param_*_t2.txt` (3000 s) |
| `Run.sh`, `Run_MPI.sh` | Input generation, regression, the 16 runs, stop checks, judgement |
| `Check_taupart.py` | Judgement (items 1 and 2) |
| `Fig.py` | Figures 1 and 2 |
| `reference/` | `Log.txt` and `param.txt` of off |
| `result[_<configuration>][_t2]/` | Results. The last outputs of H, V and Z are used for the judgement and the figures |
| `Screen_<configuration>[_t2].log` | Screen output. The last value of "net bed load out through open boundaries" is the ledger $`L(t)`$ |
| `Log_d19_serial.txt`, `Log_te_serial.txt` | Serial `Log.txt` left by `Run.sh` (for the byte comparison of `Run_MPI.sh`) |

## Related documents

- [Sediment transport, hillslope and long-term processes](../../../docs/en/users_guide/sediment.md) — partitioning, effective shear stress, transport formulas, slope factor
- developer.md §89.30 (partitioning and the design of this case), §121 (effective shear stress), §89.12 (open-boundary ledger), §93 (slope factor),
  §89.22 (free-outflow outlet)
- [docs/mountain_stream_plan.md](../../../docs/mountain_stream_plan.md) §14 (in Japanese) — comparison of candidate partitioning methods and the decision
- [test/uniflow](../../uniflow/en/README.md) (supercritical uniform flow with the same unit discharge), [test/bedmix](../../bedmix/en/README.md) (`f_taupart` with mixed grain sizes)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Uniform flow by Manning's formula and the distinction between subcritical and supercritical flow by the Froude number)
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64.
[^rickenmann11]: Rickenmann, D. and Recking, A. (2011): Evaluation of flow resistance in gravel-bed rivers through a large field data set. *Water Resour. Res.*, 47, W07538. doi:10.1029/2010WR009793 (reference resistance eq. (23); partitioning and transport eq. (32))
[^ferguson07]: Ferguson, R. (2007): Flow resistance equations for gravel- and boulder-bed streams. *Water Resour. Res.*, 43, W05427. doi:10.1029/2006WR005422 (from the reference list and eq. (10a) of Rickenmann & Recking 2011; the paper itself not read)
[^nitsche11]: Nitsche, M., Rickenmann, D., Turowski, J. M., Badoux, A. and Kirchner, J. W. (2011): Evaluation of bedload transport predictions using flow resistance equations to account for macro-roughness in steep mountain streams. *Water Resour. Res.*, 47, W08513. doi:10.1029/2011WR010645 (comparison of five partitioning methods; the method of Rickenmann & Recking is eqs. (15)–(18), the slope reduction eq. (26), e = 1.5)
