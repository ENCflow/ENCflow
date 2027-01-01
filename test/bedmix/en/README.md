# test/bedmix — mixed grain sizes (f_bedmix): limits, theory and balances

> English mirror of test/bedmix/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks the mixed-size computation, which splits the bed load into size classes and keeps the bed composition in one
exchange layer and one substrate (Hirano type[^hirano71];
[the sediment supplement, "Mixed grain sizes"](../../../docs/en/users_guide/sediment.md#mixed-grain-sizes-f_bedmix)). It
compares grain-independent limits with single-size runs, checks static armouring without feed against the theoretical value
and a one-cell formula, recomputes the outflow of each class with Ashida and Michiue's[^ashida72] eqs. (31) and (32), and
checks that the balance of each class closes. It runs 43 configurations on a straight channel, a mesa and a beach.

A mixture with all classes at 3 mm agrees with the single-size bed to 7.1e-15 m. The upstream lowering by static armouring
without feed agrees with the theoretical value $`L_a F_0/(1 - f_{\rm sub})`$ = 0.021971 m, the decay rate of the fine
fraction is 0.16 % below the rate of the one-cell formula, and the outflow of each class is 1.0002 times the formula. The
residuals of the class balances are 1e-15 to 1e-14 of the stock: at most 1.1e-12 m³ on the channel and at most 5.1e-11 m³ on
the mesa and the beach, whose stocks are larger.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup](figs/setup.webp)

**Figure 1** Setup. (a) Straight channel (60 × 9 cells, Δx = 1 m) with section inflow at the west end (unit discharge of the
uniform depth times the width) and free outflow at the east side. The dashed row is the one whose channel width suw sets to
0.6 m; the black dots are the probes of susp. (b) Channel cross-sections (dark = soil). (c) East–west section of the mesa
(dry). rfs and cr have a soil layer 20 m thick; in rfb and rfsea only the top 1 m of the mesa is soil, with rock below, and
in rfsea the cells at x < 10 m are sea cells. (d) Beach: a sea bed with slope 0.02 and a sine shoreline of amplitude 6 m and
wavelength 200 m.

| Channel type | Slope | Uniform depth | Inflow | Soil in the channel | Banks | Last 4 columns |
|---|---|---|---|---|---|---|
| std | 0.002 | 0.5 m | 2.347724 m³/s | 1 m | +2 m, no soil | no soil (fixed bed) |
| deep | 0.001 | 1.0 m | 5.270463 m³/s | 0.5 m | +2 m, no soil | no soil |
| free | 0.002 | 0.5 m | 2.347724 m³/s | 1 m | +2 m, no soil | movable bed (to see the open-boundary outflow) |
| bank | 0.002 | 0.5 m | 2.347724 m³/s | 1 m | +1 m, soil 1 m (movable banks) | no soil |

The channel runs have n = 0.03 and Δt = 0.1 s and start from rest with only the depth given. Bed load uses the Ashida–Michiue
formula (f_qbform = 1), porosity 0.4, submerged specific gravity 1.65, critical value $`\tau_{*cm}`$ = 0.05, and a change
limit per edge and update, fluv_dzmax, of 5 mm (0.5 m on the mesa, 5 cm on the beach). When not given, the exchange-layer
thickness $`L_a`$ is twice the D90 of the initial exchange-layer composition (the upper end of the literature
range[^parker04]). The mesa has 41 × 41 cells (Δx = 1 m) and the rockfall settings of test/rockfall (rf_hc = 4 m, rf_phi =
35°, rf_relax = 0.5, rf_ftalus = 0.3). The beach has 80 × 40 cells (Δx = 2.5 m), water level 0 m, soil 10 m thick and waves
of H = 0.5 m, T = 5 s and wave_dir = 110° (as in param_low of test/wave_shore), with Δt = 0.15 s and a landform update every
1 s with morfac 5.

| Configuration | Type, duration | Grain sizes (exchange-layer fractions) | Key settings | Checks |
|---|---|---|---|---|
| single, equal | std, 600 s | 3 mm, and 3, 3, 3 mm (0.2, 0.3, 0.5) | capacity feed; equal has $`L_a`$ = 5 m (thicker than the soil, so the exchange layer is the whole column) | 1a–1c |
| single_te, equal_te | std, 600 s | as above | Ashida–Michiue effective shear (f_taupart = 2) | 1d, 1e |
| single_tp, equal_tp | std, 600 s | as above | resistance partition (f_taupart = 1); single_tp has fluv_d84 = 3 mm, equal_tp takes D84 from the composition | 1f, 1g |
| tpfix1, tpmix1 and tpfix, tpmix | free, 0.1 s and 100 s | 0.5, 2, 8 mm (0.3, 0.4, 0.3) | resistance partition; tpfix fixes the D84 of the initial composition, 3.8193664156 mm; tpmix takes D84 from the composition | 1h, 1i |
| single_su, equal_su | std, 600 s | 0.5 mm, and 0.5, 0.5, 0.5 mm (1, 0, 0) | suspended load (f_suspend = 1; class 1 in the mixture), capacity feed; equal_su has $`L_a`$ = 5 m | 7a–7c |
| susp | free, 160 s | 0.3, 2, 8 mm (0.3, 0.4, 0.3) | class 1 is suspended, no feed (clear-water inflow), two probes | 8a–8e |
| suw | free, 160 s | as above | channel width 0.6 m in the centre row of susp (rw_suw.txt, width_suw.txt) | 8f |
| sueq | free, 160 s | as above | capacity feed and the equilibrium-concentration feed of the suspended load (inflow_cs_eq) | 8g |
| armor | deep, 600 s | 1, 20 mm (0.5, 0.5) | no hiding (bmix_hiding = 0), no feed; 20 mm is below the threshold and does not move | 2a–2d |
| hide1 → hide2 | free, 100 s → 160 s | 0.5, 2, 8 mm (0.3, 0.4, 0.3) | modified Egiazaroff (default); saved at 100 s and continued, output every 10 s | 3 |
| bcfeed | std, 300 s | as above | capacity feed | 4 |
| bclim | std, 300 s | as above | capacity feed, $`L_a`$ = 2 mm, landform update every 10 s with morfac 10 (the supply limiter acts at the inflow cells) | 4b |
| bank | bank, 300 s | as above | bank erosion and angle-of-repose avalanching, feed 1e-3 m³/s (composition 0.2, 0.5, 0.3) | 5a–5d |
| qbmix | std, 300 s | as above | time series of the feed of each class (qbmix.txt, piecewise linear) | 6 |
| rfs1, rfs3 | mesa, 60 s | 3 mm, and 0.5, 2, 8 mm (0.3, 0.4, 0.3; substrate 0.1, 0.3, 0.6) | rockfall of the soil only (soil 20 m thick) | 9a, 9b |
| rfb1, rfb3 | mesa, 60 s | 3 mm, and 0.5, 2, 8 mm (0.3, 0.4, 0.3; substrate 0.2, 0.4, 0.4) | bedrock failure (rf_bedrock = 1), debris composition rf_frac = 0.05, 0.15, 0.8 | 9c, 9d |
| rfsea1, rfsea3 | mesa, 60 s | as rfb | rfb with sea cells at x < 10 m | 9e, 9f |
| cr1, cr3 | mesa, 60 s | 3 mm, and 0.5, 2, 8 mm (0.3, 0.4, 0.3; substrate 0.1, 0.3, 0.6), $`L_a`$ = 5 cm | depth-dependent creep (creep_hstar = 0.5 m, soil 20 m thick) | 10 |
| ls1, ls3 | beach, 600 s | 0.5 mm, and 0.25, 0.5, 1 mm (0.3, 0.4, 0.3; substrate 0.2, 0.4, 0.4), $`L_a`$ = 0.1 m | wave-driven longshore transport (CERC formula) | 11 |
| rt1 → rt2, surt1 → surt2, rfrt1 → rfrt2 | as bank, susp, rfb3 | the same | saved at 150 s, 80 s, 30 s and restarted | restart |
| nofrac, su_d50, su_wash, rfstop_bank, rfstop_frac | — | — | feed without a composition, a mismatched susp_d50, hillslope erosion f_wash, the rockfall bank mode rf_bank, missing rf_frac | stop |

A pair separated by a comma is compared (the first is the single-size or fixed side); "→" is a continuation from a save.

## Theory

**Exchange layer and substrate (Hirano's equation).** The exchange-layer fraction $`F_k`$ of class $`k`$ changes as

```math
(1-\lambda)\left[\frac{\partial (L_e F_k)}{\partial t} + f_{Ik}\,\frac{\partial (z - L_e)}{\partial t}\right] = -\nabla\cdot\mathbf{q}_k,\qquad L_e = \min(L_a,\ s_d)
```

The interface composition $`f_{Ik}`$ is the substrate composition $`f_k`$ when the interface goes down and the exchange-layer
composition $`F_k`$ when it goes up.

**Transport of each class (Ashida–Michiue eqs. (31) and (32)).** The hiding function has the modified
Egiazaroff[^egiazaroff65] form:

```math
\tau_{*k} = \frac{n^2 V^2}{s\,d_k\,h^{1/3}},\qquad \tau_{*ck} = \tau_{*cm}\,\xi_k,\qquad
\xi_k = 0.85\,\frac{d_m}{d_k}\ \Bigl(\frac{d_k}{d_m} < 0.4\Bigr),\qquad
\xi_k = \left(\frac{\log_{10} 19}{\log_{10}(19\,d_k/d_m)}\right)^2\ \Bigl(\frac{d_k}{d_m} \ge 0.4\Bigr)
```

```math
q_k = F_k\cdot 17\,\tau_{*k}^{3/2}\Bigl(1-\frac{\tau_{*ck}}{\tau_{*k}}\Bigr)\Bigl(1-\sqrt{\frac{\tau_{*ck}}{\tau_{*k}}}\Bigr)\sqrt{s g d_k^3},\qquad d_m = \sum_k F_k d_k
```

**Equal-mobility limit (checks 1 and 7).** If all classes have the same size $`d`$, then $`\tau_{*k} = \tau_*`$, $`d_m = d`$
and $`\xi_k = 1`$, so $`q_k = F_k q`$ ($`q`$ is the single-size transport rate). If the exchange layer is the whole soil
layer ($`L_a > s_d`$), the interface term vanishes; with a uniform $`F_k`$,
$`\nabla\cdot\mathbf{q}_k = F_k\nabla\cdot\mathbf{q}`$, the composition does not change and the bed follows the single-size
equation. The effective-shear factor $`(u_{*e}/u_*)^3`$ uses $`d_m = d`$ and the D84 of the resistance partition is $`d`$
whatever the composition, so both are the same as for a single size. The configurations with suspended load use the
composition 1, 0, 0, so the pickup availability is $`F_1`$ = 1 and the run is the same as single-size bed load plus suspended
load.

**Static armouring (check 2).** When only the fines (class 1) move and no sediment enters the upstream cell, Hirano's
equation applied to that one cell gives (the interface goes down, so $`f_{I1} = f_{\rm sub}`$)

```math
(1-\lambda)\frac{dz}{dt} = -\frac{q F}{\Delta x},\qquad (1-\lambda)L_a\frac{dF}{dt} = -(1-f_{\rm sub})\frac{q F}{\Delta x}
```

and the ratio of the two, $`dz = L_a\,dF/(1-f_{\rm sub})`$, gives the lowering until the fines are gone and the decay rate of
the fine fraction:

```math
\Delta_{\rm low} = \frac{L_a F_0}{1-f_{\rm sub}},\qquad k = \frac{(1-f_{\rm sub})\,q}{(1-\lambda)L_a\Delta x}
```

With $`F_0 = f_{\rm sub}`$ = 0.5, $`\Delta_{\rm low} = L_a`$. $`L_a`$ is the default 2 × D90 = 0.021971 m. $`q`$ is the unit
transport rate of the fines at $`F = 1`$, computed from the output depth and velocity of 60–120 s (mean of columns 1 and 2 in
row 5). For an eastward flow the outflow width is 1 m (the sum over the 3 faces below). This one-cell formula is ENCflow's
own derivation for the check.

**Outflow at the downstream end (check 3).** The amount through the 3 faces of the east open boundary (one axial and two
diagonal, each with passage width $`w = \sqrt{2} - 1`$) is computed from the depth, velocity and composition of the last
cells and integrated with the trapezoidal rule over the outputs every 10 s. In the computation the bed load leaves along the
water discharge of each face (the default of `fluv_route`); for a flow at right angles to the edge, both give
$`q_k \Delta y`$ for the sum of the 3 faces.

```math
G_k = \int_{100\,\rm s}^{160\,\rm s}\sum_{j=3}^{7}\sum_{l=1}^{3} w\,\max\Bigl(0,\ \frac{\mathbf{e}_l\cdot\mathbf{u}}{V}\Bigr)\,q_k\,dt
```

**Grain-independent processes (checks 9 to 11).** Rockfall and talus, depth-dependent creep and longshore transport (CERC
formula) do not depend on the grain size, so the elevation $`z`$ and the soil depth $`s_d`$ are the same as for a single
size. Rockfall carries the composition removed from the top of the supplying column in the order exchange layer → substrate →
bedrock (not capped by the exchange-layer thickness; ENCflow's choice), so the talus shows the substrate composition. The
composition of the debris from the bedrock is rf_frac (given).

| Symbol | Meaning | Unit |
|---|---|---|
| $`F_k`$, $`f_k`$ | fraction of class $`k`$ in the exchange layer and the substrate | — |
| $`f_{Ik}`$ | interface composition | — |
| $`L_a`$, $`L_e`$ | exchange-layer thickness (given) and the actual thickness | m |
| $`s_d`$, $`z`$ | soil depth (thickness of the mobile layer), ground elevation | m |
| $`\lambda`$ | porosity (0.4) | — |
| $`d_k`$, $`d_m`$ | grain size of a class, mean grain size of the exchange layer | m |
| $`\tau_{*k}`$, $`\tau_{*ck}`$, $`\tau_{*cm}`$ | Shields number, its critical value, the critical value of the mean size (0.05) | — |
| $`\xi_k`$ | hiding function | — |
| $`q_k`$, $`q`$ | unit transport rate of a class, unit rate of a single size (or at $`F = 1`$) | m²/s |
| $`n`$, $`V`$, $`h`$ | Manning roughness, speed, depth | s/m^(1/3), m/s, m |
| $`s`$, $`g`$ | submerged specific gravity (1.65), gravity | —, m/s² |
| $`F_0`$, $`f_{\rm sub}`$ | initial fine fraction, fine fraction of the substrate | — |
| $`k`$, $`\Delta_{\rm low}`$ | decay rate of the fine fraction, upstream lowering | 1/s, m |
| $`G_k`$, $`w`$, $`\mathbf{e}_l`$ | amount through the open boundary, passage width of a face, unit vector of a face | m³, m, — |

## Pass criteria

The checks of Check_bedmix.py (numbered as Check prints them). $`\Delta`$ is the largest difference of a value between two
configurations (all cells), $`M`$ the largest change of the terrain (partner configuration), $`R`$ the largest residual of
the class ledgers (stock final − initial − feed + net outflow), $`E`$ the composition error
$`\max(\lvert\sum_k F_k - 1\rvert,\ -\min_k F_k)`$ and $`Q`$ the total net outflow through the open boundaries.

| No. | Configurations | Condition to pass |
|---|---|---|
| 1a, 1d, 1f | equal, equal_te, equal_tp and single size | $`\Delta z < 10^{-10}`$ m, $`M`$ > 1e-3, 1e-4, 1e-4 m |
| 1b | equal | $`\max\lvert F_k - F_{k0}\rvert < 10^{-12}`$ |
| 1c, 1e, 1g | as above | $`\lvert Q_{\rm mix} - Q_{\rm single}\rvert \le 10^{-8} Q_{\rm single}`$; 1e also $`0 < Q_{\rm te} < 0.95\,Q`$, 1g also $`0 < Q_{\rm tp} < (1-10^{-3})\,Q`$ ($`Q`$ of single) |
| 1h | tpfix1, tpmix1 | $`\Delta z < 10^{-10}`$ m, $`M > 10^{-7}`$ m, given D84 minus formula D84 $`\le 10^{-15}`$ m |
| 1i | tpfix, tpmix | $`\Delta z > 10^{-6}`$ m, $`Q_{\rm tpmix} < Q_{\rm tpfix}`$ |
| 7a, 7b, 7c | single_su, equal_su | $`\Delta z < 10^{-10}`$ m ($`M > 10^{-3}`$ m), $`\Delta h_s < 10^{-10}`$ m (largest $`h_s > 10^{-5}`$ m), $`\max(\lvert F_1 - 1\rvert, F_2, F_3) < 10^{-12}`$ |
| 8a–8d | susp | $`R < 10^{-10}`$ m³ (exchange to the suspended load > 1e-3 m³), absolute residual of the suspended ledger < 1e-10 m³ (outflow > 0), difference of the two sides of the exchange $`\le 10^{-10}`$ × bed side, $`E < 10^{-12}`$ |
| 8e | probes of susp | 12 columns with the last header Dm(mm), first and last records within 1e-5 mm of Dm from the composition, change of Dm > 1e-3 mm |
| 8f | suw | the residual and exchange conditions of 8a–8c, initial stock of class 1 < stock of susp − 1 m³ |
| 8g | sueq | at the inflow cells $`\max\lvert\Delta F_1\rvert < 0.02`$ and $`\max\lvert\Delta z\rvert < 10^{-3}`$ m, suspended inflow > 0.1 m³, residuals of both ledgers < 1e-10 m³ |
| 9a, 9c, 9e | 3 and 1 of rfs, rfb, rfsea | $`\Delta`$ of $`z`$, $`s_d`$ and talus thickness < 1e-10 m, $`M`$ > 1 m |
| 9b | rfs3 | $`R < 10^{-10}`$ m³, $`E < 10^{-12}`$, mean 8 mm fraction of the talus (cells raised by more than 0.1 m) > 0.5 |
| 9d | rfb3 | $`R < 10^{-10}`$ m³, absolute value of generation/bedrock lowering − 1 < 1e-9, class ratios of the generation within 1e-9 of rf_frac, $`E < 10^{-12}`$ |
| 9f | rfsea3 | $`R < 10^{-10}`$ m³, amount fallen into the sea cells > 0 for every class |
| 10, 11 | 3 and 1 of cr, ls | $`\Delta`$ of $`z`$ and $`s_d`$ < 1e-10 m, $`M`$ > 0.1 m, $`R < 10^{-10}`$ m³, $`E < 10^{-12}`$, supply limiter does not act |
| 2a | armor | in the 5 rows of the upstream column $`\lvert \Delta_{\rm low} - L_a F_0/(1-f_{\rm sub})\rvert < 10^{-6}`$ m |
| 2b, 2c | armor | fine fraction of the upstream column (all digits of the save) < 1e-6; the output fine fraction (column 1, row 5) decreases monotonically (next value ≤ previous + 1e-4) and its first value > 0.49 |
| 2d | armor | slope $`k_{\rm fit}`$ of $`\ln F`$ over the points of 60–120 s with $`F > 10^{-3}`$ and the formula rate $`k`$ satisfy $`\lvert k_{\rm fit}/k - 1\rvert < 0.03`$ |
| 3 | hide2 | for each class $`\lvert G_{\rm ledger}/G_k - 1\rvert < 0.005`$ ($`G_{\rm ledger}`$ is the ledger outflow of 100–160 s) |
| 4, 4b | bcfeed, bclim | at the inflow cells (column 1) $`\lvert\Delta z\rvert`$ and $`\lvert\Delta F_k\rvert`$ < 1e-12, downstream $`M`$ > 1e-4, 1e-3 m; 4b also the limiter acts, $`R < 10^{-10}`$ m³, $`L_a`$ = 2 mm |
| 5a–5d | bank | $`R < 10^{-10}`$ m³, feed within a relative 1e-9 of 1e-3 m³/s × composition × 300 s, $`E < 10^{-12}`$ in the exchange layer and the substrate, bank rows $`\max\lvert\Delta z\rvert`$ > 1e-3 m |
| 6 | qbmix | feed within a relative 2e-3 of the integral of the time series, $`R < 10^{-10}`$ m³ |

Run.sh also checks that the 5 stop configurations stop at initialisation with the expected message (the feed composition is
given data, so there is no default, and so on), and uses cmp to check that the final saves of the 3 restart pairs (state.dat
and geomorph_bedmix.dat, plus geomorph_rockfall.dat for rfrt) are bit-identical to the straight runs. There is no reference.

## Results

![Comparison with theory and formulas](figs/result_theory.webp)

**Figure 2** Comparison with theory and formulas. (a) Fine fraction of the exchange layer at the upstream end (column 1, row
5) of armor. The output has 4 decimals, so rounding steps show below 1e-3, and it is 0.0000 from 220 s (check 2d uses only
the points with $`F > 10^{-3}`$). The coloured band is the fit window; the dashed line is the formula rate (through the mean
point of the window). (b) Upstream lowering of armor and the static-armouring theory; the dotted line is
$`L_a(F_0 - F)/(1-f_{\rm sub})`$ from the output fraction $`F`$ (reference). (c) Ledger outflow of each class over 100–160 s
in hide2 and eqs. (31) and (32). (d) Profile of the bed change at 600 s (mean of the 5 channel rows); lines are single size,
circles the mixture of 3 classes all at 3 mm.

![Limits and balances](figs/result_checks.webp)

**Figure 3** (a) Largest difference between a mixed-size configuration and its partner in the grain-independent limits (blue;
a difference of 0 is drawn at the bottom), and the largest change of the terrain for reference (orange). (b) Largest
residuals of the class ledgers of the bed and of the suspended ledger. Dashed lines are the tolerances.

| Check | Value | Tolerance |
|---|---|---|
| 1a, 1d, 1f | 7.1e-15, 1.8e-15, 8.9e-15 m (change 0.027, 0.0039, 0.027 m) | 1e-10 m |
| 1b | 6.4e-14 | 1e-12 |
| 1c, 1e, 1g | 1.031131255, 0.1997635599, 1.028861155 m³, the same as the partner in the 10 printed digits; 0.194 times without effective shear, 0.998 times without partition | relative 1e-8 |
| 1h, 1i | 0 (change in one step 9.2e-6 m), D84 = 3.8193664156 mm; at 100 s 4.2e-5 m, outflow 0.5900056 < 0.5900560 m³ | 1e-10 m, 1e-6 m |
| 7a, 7b, 7c | 8.9e-15 m (change 0.112 m), 2.6e-17 m (largest $`h_s`$ 1.4e-3 m), 0 | 1e-10 m, 1e-12 |
| 8a–8d | 6.3e-14 m³ (0.5166 m³ to the suspended load), −8.0e-16 m³ (outflow 0.4474 m³), the two sides of the exchange agree in the 10 printed digits, 2.2e-16 | 1e-10 m³ |
| 8e | 4.4e-6 mm (change of Dm 0.762 mm) | 1e-5 mm |
| 8f | 8.5e-14, −3.0e-15 m³, the exchange 0.4687317281 m³ agrees on both sides to the 10 printed digits, stock 49.572 < 54.000 m³ | 1e-10 m³ |
| 8g | $`\Delta F_1`$ 0.0073, $`\Delta z`$ 1.05e-4 m, suspended inflow 0.4310 m³, residuals 4.8e-13, 2.1e-15 m³ | 0.02, 1e-3 m |
| 9a, 9c, 9e | 8.9e-14, 1.4e-14, 1.4e-14 m (change 4.56, 4.56, 6.00 m) | 1e-10 m |
| 9b, 9d, 9f | residuals 3.6e-12, 8.7e-13, 2.6e-13 m³; 8 mm fraction of the talus 0.599, generation 145.328723 m³ = bedrock lowering (ratio error 7.7e-11), into the sea cells 8.610, 20.933, 69.807 m³ | 1e-10 m³ |
| 10, 11 | 3.6e-15, 7.1e-15 m (change 1.811, 0.384 m), residuals 1.5e-11, 5.1e-11 m³, limiter does not act | 1e-10 m |
| 2a, 2b | 0.021971 m in all 5 rows (theory 0.021971 m), fines 2.0e-13 | 1e-6 m, 1e-6 |
| 2c, 2d | 0.5000 → 0.4571 → 0.4136 → … (monotonic); rates 0.04936 and 0.04944 1/s (−0.16 %) | 3 % |
| 3 | ledger/formula = 1.0002, 1.0002, 1.0002 (0.0820, 0.1080, 0.0613 m³) | 0.5 % |
| 4, 4b | at the inflow cells $`\Delta z`$ 0, 0 m and $`\Delta F`$ 5.0e-16, 4.4e-16 (downstream change 0.0168, 0.0163 m), residual of 4b 5.7e-14 m³ | 1e-12 |
| 5a–5d | 1.0e-12 m³ (stock 299.4 m³), feed 1.2e-16, 2.2e-16, change of the banks 0.2819 m | 1e-10 m³ |
| 6 | relative feed errors 9.3e-5, 3.7e-4, 8.3e-4, residual 4.3e-14 m³ | 2e-3 |

All checks pass, the 5 stop configurations stop, and the 3 restart pairs are bit-identical.

- **In armor the fines decay more slowly than the rate of 60–120 s for the first 40 s or so** (0–50 s in Figure 2a). The flow
  starts from rest; the upstream speed is 0.84 m/s at 10 s and 1.24 m/s at 50 s (values from the outputs). The formula rate
  from the output hydraulics also rises from 0.0096 to 0.050 1/s in that time, and the decay rate of the output fraction over
  each 10 s (0.0090 to 0.049 1/s) follows it. Check 2d avoids this start by using 60–120 s.

- **The outflow of hide2 exceeds the formula by 0.021 to 0.024 % in all 3 classes** (ratios 1.000210, 1.000222, 1.000241;
  values from the results). That is about 1/20 of the tolerance of 0.5 %; the source of the difference has not been examined.
- **The resistance-partition limits (1f, 1h) are checked where the partition has little effect**: the depth in the std
  channel is 0.44 to 0.47 m (single_tp, where there is soil), $`h/D_{84}`$ ≈ 150, and the partition factor is 0.9988 to
  0.9989 (values from the results). The outflow is 0.998 times that without the partition, and the outflows of tpmix and
  tpfix differ by only 9e-5 (relative). Whether the path that takes D84 from the composition follows the formula is not
  checked in shallow flow, where the factor departs from 1 (the partition itself in shallow flow is checked in
  [test/taupart](../../taupart/en/README.md)).
- **The residuals are 1e-15 to 1e-14 of the stock**: the residuals of rfs3, cr3 and ls3 (3.6e-12 to 5.1e-11 m³) are larger
  than on the channel (4.3e-14 to 1.0e-12 m³) because the stock per class is 1.2e4 to 4.8e4 m³, more than 100 times that on
  the channel (66 to 121 m³); relative to the stock they are 3.0e-16 to 8.5e-15 in every configuration (values from the
  results).
- **The class supply limiter acts often**: the mixed-size configurations on the types with 4 soil-free columns at the
  downstream end (std, deep, bank) print "class supply limiter" 26,600 to 356,841 times at the end (excluding the restart
  halves); the configurations of type free do not. The 356,826 times of equal are exactly 3 times the 118,942 times of the
  mobile-layer limiter of single (3 classes), and both appear to be the times the outflow of the 4 soil-free columns (20
  cells × 6000 steps = 120,000 at most) was held at 0. This is not an error, but when a user's run prints the same message
  often, it is a hint to review dt_geomorph or $`L_a`$ (item (3) of the supplement's "Limits of accuracy").
- **MPI**: Run_MPI.sh 2 compares the saves of all configurations byte by byte with the serial saves (not run here). The
  records in developer.md §123.7 and §152.5 have the 66 save files of all configurations byte-identical to the serial run
  with np = 1 to 4 (a computation not in Run.sh). When ranks × threads exceed the number of cores of the
  machine, the computation slows down until it looks stopped
  ([troubleshooting in the installation guide](../../../docs/en/install.md#7-troubleshooting)).

## Limitations

- The limits, static armouring, the one-cell formula and the recomputed formula check that the implementation follows its
  equations; they do not check whether sorting or the speed of armouring match real rivers or flumes. For a comparison with a
  published flume experiment see [examples/joganji_flume](../../../examples/joganji_flume/en/README.md) (the size of the
  change is close to the measurements; its location and the surface grain-size distribution do not match).
- The dependence on the exchange-layer thickness $`L_a`$ (an empirical numerical parameter) and the ill-posedness of the
  Hirano exchange layer (oscillations that grow on finer grids, for example when the bed cuts into a finer substrate) are not
  checked.
- With hiding active, only the outflow at the downstream end (hide2) is compared with the formula; the progress of coarsening
  upstream is not. The direction coefficient $`\gamma_k`$ (coarser classes go down transverse slopes more easily) is not
  checked, since the channel is straight.

- Only class 1 is suspended, and its checks are the limit, the balances and the agreement of the two sides of the exchange;
  there is no comparison with a theory of the concentration profile.
- On the mesa and the beach, where the composition goes is checked only by the coarse fraction of the talus (9b) and the
  debris ratios (9d).

- For MPI only np = 2 is provided in Run_MPI.sh (np = 1, 3 and 4 are computations not in Run.sh; see "MPI" above).

## How to run

```
make
./Run.sh            # serial; about 3 minutes or less on 1 thread; checks + 5 stop configurations + restart cmp
./Run_MPI.sh 2      # MPI (np = 2); checks + byte comparison with the serial saves (save_*_serial)
python3 Fig.py      # figures (English figures: python3 Fig.py en)
```

Run_MPI.sh also compares all configurations byte by byte when Run.sh has run first and made save_*_serial.
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).

| File | Contents |
|---|---|
| make_init.py | input generation (called by Run.sh; zinit_*, hinit_*, sdinit_*, qbmix.txt, rw_suw.txt, width_suw.txt, sw_mesa_sea.txt) |
| param_*.txt | the 43 configurations |
| record_susp.txt | two probes of susp and surt |
| Check_bedmix.py | checks |
| Fig.py | Figures 1–3 (figs/setup.webp, result_theory.webp, result_checks.webp) |
| result_*/, save_*/, screen_*.log | results (save_*_serial are copies for the MPI comparison) |

## Related documents

- [The sediment supplement, "Mixed grain sizes"](../../../docs/en/users_guide/sediment.md#mixed-grain-sizes-f_bedmix)
  (equations, discretisation, limits of accuracy, verification) and
  [the sediment chapter, "Mixed grain sizes"](../../../docs/en/users_guide/geomorph.md#mixed-grain-sizes-f_bedmix)
  (parameters and outputs)
- developer.md §84.19 (agreement on the scope), §119 (stage 1), §121 (effective shear), §122 (suspended load, probes, D84 of
  the resistance partition), §123 (rockfall, creep, longshore transport; §123.7 fixes the capacity feed and the
  equilibrium-concentration feed)
- docs/mixed_sediment_plan.md §6 (plan of the checks)
- [test/dbmix](../../dbmix/en/README.md) (with debris flow), [test/taupart](../../taupart/en/README.md) (effective shear,
  resistance partition), [test/rockfall](../../rockfall/en/README.md) (rockfall and talus),
  [test/wave_shore](../../wave_shore/en/README.md) (longshore transport)

## References

[^hirano71]: Hirano, M. (1971): River-bed degradation with armoring. *Proc. JSCE*, 195, 55–65 (in Japanese; the Japanese title begins with the word "Armoring"). doi:10.2208/jscej1969.1971.195_55 (the exchange-layer concept and the continuity equations per class; uses an exchange-layer thickness of 1 cm, about the largest grain size)
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^egiazaroff65]: Egiazaroff, I. V. (1965): Calculation of nonuniform sediment concentrations. *J. Hydraul. Div. ASCE*, 91(HY4), 225–247. doi:10.1061/JYCEAJ.0001277 (the original hiding function; ENCflow uses the modified form of Ashida and Michiue 1972, eq. (31). The original text has not been seen; the bibliographic data follow the Crossref record)
[^parker04]: Parker, G. (2004): *1D Sediment Transport Morphodynamics with Applications to Rivers and Turbidity Currents*. e-book, Chapter 17, Aggradation and degradation of rivers transporting gravel mixtures. https://hydrolab.illinois.edu/people/parkerg/morphodynamics_e-book.htm (exchange-layer thickness $`L_a = n_a D_{s90}`$ with $`n_a`$ in the range 1 to 2; $`D_{s90}`$ is the D90 of the surface layer. The page gives no year; it is usually cited as 2004)
