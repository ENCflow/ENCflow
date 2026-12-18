# test/debris — conservation and activity of debris-flow erosion and deposition, equilibrium concentration of uniform flow on slopes, erosion rate of an unsaturated bed

> English mirror of test/debris/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This is a test of the erosion and deposition (E-D) of the single-layer mixture debris-flow model (`f_debris = 1`).
Configurations 1–6 and 8 rain on a closed domain that joins a slope to a flat, run combinations of the E-D law, the
resistance law, pore water and bed load, and check that the solid and water ledgers close and that erosion occurs on
the slope while sediment deposits or arrives downstream (activity). Configurations 7, 10 and 11 compare the
concentration of uniform flow in six channels of different slopes with the equilibrium-concentration formula, and
configuration 9 compares the eroded amount of an unsaturated bed with the formula. Configuration 11 sets the internal
friction angle to 30° and checks that the boundary slope between the stony and immature formulas moves with φ. The
formulas are in [Mixture flow](../../../docs/en/users_guide/massflow.md) §3.

The solid ledger closes within 1.1e-12 m·cell and the water ledger within 4.1e-12 m·cell (tolerance 1e-9). The
concentrations of configurations 7 and 11 agree with the equilibrium concentration within 1.8e-11 and 2.2e-11, that of
configuration 10 within 3.7e-10, and the eroded amount of configuration 9 agrees with the formula within a relative 1.2e-8 (0.04 of
the limit). Configurations 1–6 and 8 have no analytic solution. The activity check looks at deposition or arrival from
column 30, where the slope eases (the slope cell just above the slope break); measured on the flat alone,
configurations 1, 2, 4 and 6 do not reach the thresholds.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: long section of configurations 1–4, 6, 8 and the slope break, plan of configuration 5, channels of configurations 7, 9–11](figs/setup.webp)

**Figure 1** Setup. (a) Long section of configurations 1–4, 6 and 8. A slope of tanθ = 0.4 joins a flat at x = 30 m,
and rain falls on the whole domain. All four edges are walls, so the domain is closed. The dashed line is the base of
the mobile layer of configurations 1–4, the dotted line that of configurations 6 and 8 (0 on the flat). (b) Near the
slope break. Column 30 (x = 29.5 m) is the last slope cell; its steepest slope, taken against the flat column 31, is
0.2, and the equilibrium concentration C∞ (`f_dbed = 1`) drops from 0.54 to 0.24. Check (3) takes columns 1–29 as the
slope and columns 30–60 as downstream, and check (5) looks at the flat, columns 31–60. (c) Plan of configuration 5.
The terrain is transposed so that the flow runs in the j direction and crosses the interfaces of the MPI bands (the
partition in j). Check (3) takes rows 1–40 as the slope and rows 41–60 (the flat only) as downstream. (d) The six
channels of configurations 7 and 9–11 (vertical and horizontal scales differ). For each channel the slope and regime of
configurations 7, 9, 10 and of configuration 11 are written. Water enters at the north end, and the south edge is a free
outflow. The checks use 100–220 m; configurations 7 and 11 also check the outlet side, 221–300 m.

| Item | Configurations 1–4, 6, 8 | Configuration 5 | Configurations 7, 9–11 |
|---|---|---|---|
| Domain | 60 m × 20 m (60 × 20 cells, Δx = 1 m) | 20 m × 60 m (20 × 60 cells) | 13 m × 300 m (13 × 300 cells) |
| Terrain | `slope_break`: slope tanθ = 0.4, flat (z = 0) from x = 30 m | `z_fluv.txt` (`make_fluv.py`): tanθ = 0.4 for y < 40 m, flat to the south | `z_eq.txt`, for configuration 11 `z_eq30.txt` (`make_eq.py`): channels one cell wide in columns 2, 4, …, 12, z = 200 − tanθ (j − 0.5) m; the columns between and outside are 2 m higher than the adjacent channels |
| Mobile layer | 5 m (configurations 6, 8: `sd_gw.txt`, 5 m in columns 1–30 and 0 on the flat) | 2 mm | 5 m |
| Forcing, boundaries | rain 200 mm/h (whole domain); all four edges are walls | same | segment inflow at the north end (row 1), free outflow at the south edge (`f_bc_s = 1`), other edges walls |
| Initial | no water | same | h = 0.05 m in the channels only (no sediment) |
| Roughness | Manning n = 0.03 | same | 0.05 (configuration 10: 0.3) |
| Material | porosity λ = 0.4 (C* = 0.6), specific yield sy0 = 0.2, φ = 35° | same | same (configuration 11: φ = 30°) |
| Stopping | `f_dbstop = 1` (v_stop = w_stop = 0.05 m/s) | same | none |
| Time | dt = 0.02 s; E-D every step | same | same (configuration 9 updates the terrain every 1 s) |
| Steep-slope correction | `f_gravity_correction = 2` (default) | same | same |
| Output | final state `save*/state.dat` | `save_fluv/state.dat` | `save_eq/state.dat`, `save_tk_*/state.dat` |

| Configuration | Settings | E-D and resistance laws | Added process | Time | Checks |
|---|---|---|---|---|---|
| 1 | `param.txt` | `f_dbed = 1` relaxation to the Takahashi-type equilibrium concentration (δe = 0.0007, δd = 0.05), `f_dbres = 1` Coulomb + Manning | — | 30 s | (1)–(3) |
| 2 | `param_eg.txt` | `f_dbed = 2` Egashira–Ashida, `f_dbres = 2` Egashira constitutive law (grain size 0.05 m, restitution coefficient 0.85) | — | 30 s | (1)–(3), eg |
| 3 | `param_tk.txt` | `f_dbed = 3` Takahashi–Nakagawa, `f_dbres = 3` stony type (d_L = 0.01 m, δe = 0.005, δd = 0.5) | — | 120 s | (1)–(3), eg |
| 4 | `param_tkwet.txt` | same as 3 | pore-water entrainment `f_dbwet = 1` (s_b = 1) | 60 s | (1)–(4), wet |
| 5 | `param_fluv.txt` | same as 1 | bed load `f_fluvial = 1` (Ashida–Michiue formula[^ashida72], grain size 2 mm) | 30 s | (1)–(3), fluv |
| 6 | `param_gw.txt` | same as 1 | pore water `f_dbwet = 2` with the groundwater computation (Green-Ampt[^green11], infiltration capacity 1e-6 mm/h) | 30 s | (1)–(5), gw |
| 7 | `param_eq.txt` | `f_dbed = 1` (δe = 0.02, δd = 0.05), `f_dbres = 0` Manning only | sediment in the inflow | 120 s | `Check_debris_eq.py` |
| 8 | `param_gw3.txt` | same as 1 | the pore water of 6 changed to `f_dbwet = 3` (exchange of retained water), initial groundwater `gw_sat0 = 0.5` in the soil of the slope | 30 s | (1)–(6), gw3 |
| 9 | `p_tk_un_a`, `_b`, `p_tk_ug_a`, `_b`, `p_tk_sg_1`, `_0` (written by `make_tk.py`) | `f_dbed = 3` (d_L = 0.05 m, δe = 0.0001, δd = 0.5), `f_dbres = 0` | unsaturated-bed erosion formula `f_dbunsat = 1` (K = 0.01) and `f_dbimm = 1`; clear water flows in | 30 s and 31 s | `Check_debris_tk.py` rate, same |
| 10 | `p_tk_eq0`, `p_tk_eq1` (same) | `f_dbed = 3` (δe = 0.2), `f_dbres = 0`, roughness 0.3 | `f_dbimm = 0` and 1; inflow with the same hs/h as configuration 7 | 120 s | `Check_debris_tk.py` eq |
| 11 | `param_eq30.txt` | same as 7 (φ = 30°) | sediment in the inflow | 120 s | `Check_debris_eq.py` (the φ = 30° set) |

The inflow discharge of configurations 7 and 11 is the value at which the Manning uniform depth of water alone is
0.05 m (in both, from 0.105 m³/s in channel 1 to 0.019 m³/s in channel 6). The inflowing sediment is given as the sediment volume per water
volume, hs/h, and is 0.95 times the equilibrium hs/h (0.95 in channel 1 because of the constraint hs/h < 1, and 0.01 in
channel 6, where C∞ = 0). The mixture concentration of the inflow, hs/(h + hs), is 0.90–0.97 times C∞ and approaches
C∞ downstream. The resistance is Manning only because with Coulomb + Manning the yield balances gravity at C = C∞ and
uniform flow cannot persist (developer.md §28.15).

Configuration 11 is configuration 7 with the internal friction angle set to 30° and the slopes 0.60, 0.20, 0.13, 0.12,
0.10 and 0.02 (`make_eq.py z 30`). For φ = 30° the boundary slope between the stony and immature formulas is 0.114, so
the channels of 0.13 and 0.12 are stony and the channel of 0.10 is immature (with the boundary of φ = 35°, 0.138, the
channels of 0.13 and 0.12 would also use the immature formula).

Configuration 9 runs the same settings twice, to 30 s and to 31 s, and reconstructs the last terrain update from the
two saved states. un has no groundwater computation and `db_satbed = 0.8` (unsaturated); ug has the groundwater
computation and `gw_sat0 = 0.5` (unsaturated). sg has `gw_sat0 = 1` (saturated) and runs `f_dbunsat = 1` and 0 to
30 s. The roughness 0.3 of configuration 10 calms the flow. The equilibrium concentration of `f_dbed = 3` follows the
slope of the flow surface, so fluctuations of the flow pass straight into the concentration; with the roughness 0.05 of
configuration 7, roll waves make the concentration fluctuate by 1e-2 to 1e-4 (the description in `make_tk.py`; a
computation not in Run.sh). The inflow discharge is multiplied by 0.05/0.3 to keep the same uniform depth.

## Theory

**Mixture and exchange with the bed.** The flow is a single-layer mixture of surface water $`h`$ and the sediment as a
thickness $`h_s`$. The exchange with the bed is the solid increment $`\Delta h_s`$, which moves the bed elevation $`z`$
and the mobile-layer thickness $`s_d`$ by the same amount.

```math
h_t = h + h_s, \qquad C = \frac{h_s}{h_t}, \qquad \Delta z = \Delta s_d = -\frac{\Delta h_s}{C_*}, \qquad C_* = 1 - \lambda
```

Rain carries no sediment and no solids cross the walls of the closed domain, so the following two hold up to
round-off (sums over all cells; the cell area is 1 m², hence the unit m·cell). The bed load of configuration 5 (Exner
equation) also moves $`z`$ and $`s_d`$ together and leaves $`\sum(z - z_0)`$ unchanged in a closed domain, so the same
relations hold.

```math
\sum h_s + (1-\lambda)\sum (z - z_0) = 0, \qquad (s_d - s_{d0}) - (z - z_0) = 0
```

**Water ledgers.** The pore-water entrainment of configuration 4 (`f_dbwet = 1`) adds $`\lambda s_b \lvert \Delta z \rvert`$ to
the surface water on erosion and removes the same proportion on deposition (the water side of the source term of the
continuity equation of the total volume of Takahashi, Nakagawa and Yamashiki[^tny91]; the original treats the deposited
layer as saturated, and applying $`s_b`$ on deposition too is ENCflow's own simplification). Configuration 6 (`f_dbwet = 2`) fills the capacity added by deposition,
$`s_y \Delta z`$, from the local surface water into the groundwater storage $`h_g`$, and on erosion returns the pore water
of the eroded layer from the storage to the surface water. Configuration 8 (`f_dbwet = 3`) adds the exchange of the
retained water $`w_r = \lambda - s_y`$ that moves with the soil. Options 2 and 3 are ENCflow's own simplifications. The
total water is conserved in the following forms, from left to right for configurations 4, 6 and 8.

```math
\sum h + \lambda s_b \sum (z - z_0) = R, \qquad \sum h + \sum h_g = R, \qquad \sum h + \sum h_g + w_r \sum (z - z_0) = R + h_{g0} + S
```

$`R`$ is the total rain (4.0 m·cell for the 60-s configuration 4, 2.0 m·cell for the 30-s configurations 6 and 8),
$`h_{g0} = 0.5\,s_y \sum s_{d0}`$ = 300 m·cell is the initial groundwater storage of configuration 8, and $`S`$ is the
retained water that could not be taken from the surface water and the storage on deposition, printed at the end of the
computation. The infiltration capacity is nearly 0, so the storage changes only through the E-D exchange. On the flat of
configurations 6 and 8 the initial mobile layer is 0 and the soil consists only of deposit, so $`h_g = s_y s_d`$ holds as
long as the surface water suffices (with `f_dbwet = 0` the pores of the deposit stay empty).

**Relaxation to the equilibrium concentration (configurations 1, 5–8, 11).** `f_dbed = 1` erodes or deposits at a rate
proportional to the speed toward the equilibrium concentration $`C_\infty`$ of the slope $`\theta`$ (the steepest slope of the
terrain, D∞[^tarboton97])[^takahashi07]. $`c_\infty`$ is the stony-type formula (with the cap), and the immature formula
$`6.7\,c_\infty^{\,2}`$ is used only where it comes out smaller than the stony type[^tny91].

```math
c_\infty = \min\left(\frac{\tan\theta}{s(\tan\phi - \tan\theta)},\ 0.9\,C_*\right), \qquad
C_\infty = c_\infty\ (6.7\,c_\infty \ge 1), \quad 6.7\,c_\infty^{\,2}\ (6.7\,c_\infty < 1) \quad (\tan\theta > 0.03), \qquad
C_\infty = 0\ (\tan\theta \le 0.03)
```

The boundary slope between the two formulas is $`s\tan\phi/(6.7 + s)`$; with $`s = 1.65`$ it is 0.138 for
$`\phi = 35^\circ`$ and 0.114 for $`\phi = 30^\circ`$.

```math
\Delta h_s = C_*\,i\,\Delta t, \qquad i = \delta_e\,\frac{C_\infty - C}{C_* - C_\infty}\,\lvert\mathbf{V}\rvert\ (C < C_\infty), \qquad
i = \delta_d\,\frac{C_\infty - C}{C_*}\,\lvert\mathbf{V}\rvert\ (C > C_\infty)
```

In uniform flow in a straight channel, $`C`$ approaches $`C_\infty`$ downstream and the exchange stops at $`C = C_\infty`$ (a
fixed point). The time constant of the approach is $`T_a = h(C_* - C_\infty)/(C_*\delta_e\lvert\mathbf{V}\rvert)`$
(developer.md §28.15); configurations 7 and 11 set δe to 0.02, about 30 times the default, to make it a few seconds.
The stony-type formula is derived from a force balance; the coefficient 6.7, the rule for choosing the immature formula
and the cap $`0.9C_*`$ come from Takahashi, Nakagawa and Yamashiki (1991)[^tny91], and the boundary 0.03 between the
immature type and bedload from Takahashi et al. (2001)[^tnsk01].

**Equilibrium concentration of the Takahashi–Nakagawa law (configuration 10).** In `f_dbed = 3`, $`\theta`$ is the slope of
the flow surface $`\eta = z + h + h_s`$, and the equilibrium concentration uses the stony-type $`c_\infty`$ (with the cap) at
all slopes. `f_dbimm = 1` replaces it on gentle slopes with the value of the bedload-like collective flow[^tny91].

```math
c_\infty = \min\left(\frac{\tan\theta}{s(\tan\phi - \tan\theta)},\ 0.9\,C_*\right), \qquad C_\infty = 6.7\,c_\infty^{\,2}\ (6.7\,c_\infty < 1), \qquad
C_\infty = c_\infty\ (6.7\,c_\infty \ge 1)
```

Erosion is $`\delta_e (C_\infty - C)/(C_* - C_\infty)\cdot q_T/d_L`$ and deposition carries the inertia factor
$`(1 - \lvert\mathbf{V}\rvert/(p\,v_c))^4`$ ($`q_T = \lvert\mathbf{V}\rvert h_t`$); every formula vanishes at $`C = C_\infty`$[^tn91], so
the concentration of uniform flow settles at $`C_\infty`$. Unlike `f_dbed = 1`, there is no region with $`C_\infty = 0`$.

**Erosion rate of an unsaturated bed (configuration 9).** `f_dbunsat = 1` uses, for erosion in cells whose bed is
unsaturated, the single-grain-size form of Takahashi–Nakagawa eq. (10)[^tn91] (derived in eqs. (8)–(11) of
[^tny91]). $`c_\infty`$ is the stony type and $`C_\infty`$ is the equilibrium concentration of `f_dbimm = 1`.

```math
i = \frac{K}{s}\sqrt{g h_t}\,\sin^{3/2}\theta\left(1 - \frac{C}{c_\infty}\right)^{1/2}\frac{C_\infty - C}{c_\infty}\,\frac{h_t}{d_L}, \qquad
f_x = C_*\,i\,\Delta t_g
```

The formula contains no velocity, so it can be checked from saved states alone. $`z`$ changes only at the terrain
updates every $`\Delta t_g`$ = 1 s, and erosion adds solids to $`h_s`$ without changing $`h`$, so two states one update
apart, a (30 s) and b (31 s), give the eroded amount of the last update and the state just before it
($`\sin\theta = \tan\theta/\sqrt{1 + \tan^2\theta}`$).

```math
f_x = C_*(z_a - z_b), \qquad h_s = h_{s,b} - f_x, \qquad \eta_j = z_{a,j} + h_{b,j} + h_{s,j}, \qquad \tan\theta_j = \frac{\eta_j - \eta_{j+1}}{\Delta y}
```

**Activity (configurations 1–6 and 8).** There is no analytic solution. Rain water carries no sediment, so it erodes
the slope ($`C_\infty`$ = 0.54) and deposits near the slope break, where the slope eases and $`C_\infty`$ drops, and on the
flat ($`C_\infty = 0`$). The checks only look for erosion and for deposition or arrival of sediment downstream.
Configurations 2–4 look at the arrival through $`h_s`$ (according to the description in `Check_debris.py`, in a dilute
sheet flow the equilibrium slope is nearly 0 and the bed deposit on the flat is slow). The E-D laws of configurations 2–4
(Egashira–Ashida[^morpho2dh], Takahashi–Nakagawa[^tn91]) and their resistance laws (the Egashira constitutive
law[^egashira93], the Takahashi–Nakagawa stony type) are in [Mixture flow](../../../docs/en/users_guide/massflow.md)
§2 and §3.

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`h_s`$, $`h_t`$ | depth of surface water, sediment in the flow as a thickness, mixture depth | m |
| $`C`$ | mixture concentration | — |
| $`C_*`$, $`\lambda`$ | solid volume fraction of the bed 0.6, porosity 0.4 | — |
| $`z`$, $`z_0`$ | bed elevation, initial elevation | m |
| $`s_d`$, $`s_{d0}`$ | mobile-layer thickness, initial thickness | m |
| $`h_g`$, $`h_{g0}`$ | groundwater storage, sum of the initial storage (m·cell) | m |
| $`s_y`$, $`w_r`$ | specific yield 0.2, retained water $`\lambda - s_y`$ = 0.2 | — |
| $`s_b`$ | saturation of the deposit (`db_satbed`) | — |
| $`R`$, $`S`$ | total rain, shortfall of retained water | m·cell |
| $`s`$, $`\phi`$ | submerged specific gravity of sediment 1.65, internal friction angle 35° (30° in configuration 11) | —, ° |
| $`\theta`$ | slope (`f_dbed = 1`: steepest slope of the terrain; 3: slope of the flow surface) | — |
| $`C_\infty`$, $`c_\infty`$ | equilibrium concentration, stony-type equilibrium concentration | — |
| $`\delta_e`$, $`\delta_d`$ | erosion and deposition coefficients | — |
| $`\mathbf{V}`$ | velocity | m/s |
| $`i`$ | erosion rate (rate of bed lowering) | m/s |
| $`K`$, $`d_L`$ | coefficient of the unsaturated-bed erosion formula 0.01, grain size 0.05 m | —, m |
| $`\Delta t_g`$, $`f_x`$ | interval of terrain updates 1 s, solid thickness taken up in one update | s, m |

## Pass criteria

`Run.sh` passes when all three check scripts pass. There is no comparison with a reference.

**Configurations 1–6 and 8 (`Check_debris.py`).** Sums and maxima run over all cells (over the flat for check (5)).
$`i`$ is the column number, and the cell centre is at x = i − 0.5 m. Lengths are in m and sums in m·cell. Checks (1) and
(2):

```math
\left\lvert \sum h_s + (1-\lambda)\sum (z - z_0) \right\rvert < 10^{-9}, \qquad \max \left\lvert (s_d - s_{d0}) - (z - z_0) \right\rvert < 10^{-10}
```

Check (3) requires both of the following. Configurations 2–4 (eg, wet) replace the second with the downstream arrival
$`\max_{i \ge 30} h_s > 10^{-4}`$. Configuration 5 (fluv) takes rows 1–40 as the slope and rows 41–60 as downstream, and
lowers the second threshold to $`0.5\times10^{-3}`$ (the mobile layer is only 2 mm thick).

```math
\min_{i \le 29}\,(z - z_0) < -10^{-3}, \qquad \max_{i \ge 30}\,(z - z_0) > 10^{-3}
```

Check (4) is, for configurations 4 (wet), 6 (gw) and 8 (gw3) in this order, as follows. $`S`$ is read from the line
`retained pore water shortfall` printed at the end of `Screen_gw3.log`.

```math
\left\lvert \sum h + \lambda s_b \sum (z - z_0) - R \right\rvert < 10^{-9}, \qquad \left\lvert \sum h + \sum h_g - R \right\rvert < 10^{-9}
```

```math
\left\lvert \sum h + \sum h_g + w_r \sum (z - z_0) - R - h_{g0} - S \right\rvert < 10^{-9}
```

Check (5) applies to configurations 6 and 8, check (6) to configuration 8 only.

```math
\max_{i \ge 31} \left\lvert h_g - s_y s_d \right\rvert < 10^{-10}, \qquad \sum_{i \ge 31} h_g > 10^{-4}, \qquad
\left\lvert w_r \sum (z - z_0) \right\rvert > 10^{-6}
```

**Configurations 7 and 11 (`Check_debris_eq.py`).** For row j (j − 0.5 m from the north end) of channel k (column 2k),
the following is checked. Configuration 11 is compared with the formula of φ = 30° (second argument 30).

```math
\max_{100 \le j \le 220} \left\lvert \frac{C_j}{C_\infty(\tan\theta_j)} - 1 \right\rvert \le 10^{-9}, \qquad \tan\theta_j = \max_{n} \frac{z_j - z_n}{\ell_n}
```

$`\tan\theta_j`$ is the largest downhill slope of the final bed to the eight neighbours ($`\ell_n`$ is the distance between
centres; the neighbour outside the open south edge is supplied as $`2z_{300} - z_{299}`$). The steepest slope in the code
is D∞, but in a straight channel with higher ground on both sides it gives the same value. Channel 6 ($`C_\infty = 0`$)
is checked for $`C \le 10^{-12}`$. The check also confirms that the local slope of each channel lies in the intended
regime (configuration 7: cap, stony, stony, immature, immature, C∞ = 0; configuration 11: cap, stony, stony, stony,
immature, C∞ = 0). On the outlet side, j = 221–300, the same deviation must be at most 1e-3
(channel 6: C ≤ 1e-12), and the bed change of the outlet row must differ from the mean bed change over 100–220 m by at
most 1e-3 m. Without supplying the elevation outside the open edge, the downhill slope of the outlet row would be 0 and
C∞ = 0 would drop the sediment (developer.md §28.15); the check is there to catch that.

**Configuration 9 (`Check_debris_tk.py` rate, same).** For un and ug each, in cells j = 2–298 of each channel with
$`C < C_\infty`$ (the deposition side depends on the velocity and is not checked), the eroded amount $`f_x`$ is compared with
the formula value $`\hat f_x`$.

```math
\left\lvert f_x - \hat f_x \right\rvert \le 10^{-9}\,\hat f_x + 2\times10^{-13}\ \mathrm{m}
```

2e-13 m is the round-off of deriving $`f_x`$ from differences of $`z`$ at an elevation of 200 m (a few units of the last
place of z). Each channel must have at least 100 checked cells, and the cap, stony and bedload-like collective flow
regimes must all appear over the channels. same requires that the two `state.dat` files of sg are byte-identical, that
the bed is saturated (max |hg − sy0 sd| < 1e-9), and that erosion occurs (min (z − z0) < −1e-6 m).

**Configuration 10 (`Check_debris_tk.py` eq).** The same inequality as configuration 7 (100–220 m, limit 1e-9) is
checked with the slope replaced by that of the flow surface, $`\tan\theta_j = \eta_j - \eta_{j+1}`$ ($`\Delta y`$ = 1 m). The
regimes must be cap and stony with `f_dbimm = 0`, and with 1 channels 4–6 must be bedload-like collective flow.

## Results

![Results: long sections of bed change and sediment in the flow for configurations 1–4, 8](figs/profile.webp)

**Figure 2** Long sections of the final states of configurations 1–4 and 8 (mean of the 20 rows; configurations 5 and
6 are in the results table). (a) Bed change. The slope is eroded uniformly and thinly (mean over columns 1–25:
configuration 1 −2.5 mm, 2 −1.8 mm, 3 −12.2 mm, 4 −11.2 mm, 8 −4.8 mm), and sediment deposits in column 30
(configuration 1 +1.95 mm, 4 +2.86 mm, 8 +5.36 mm; configuration 2 −0.43 mm). Configuration 3 has a deposit of
+21.4 mm in column 31, the first column of the flat. The grey band is the activity threshold ±1 mm. (b) Sediment in the
flow. It is carried in a nearly constant amount on the slope and drops sharply past the slope break. Grey is below
0.1 mm, the arrival threshold of configurations 2–4.

![Results: maps of bed change and mixture depth for configuration 1](figs/map.webp)

**Figure 3** Configuration 1 at 30 s. (a) Bed change (red is deposition, blue is erosion). It is nearly uniform across
the slope (the difference between rows in the same column is at most 0.19 mm), and deposition is confined to columns 30
and 31. (b) Mixture depth h + hs. The water depth on the flat is at most 4.1 mm.

![Results: checked values of configurations 1–6, 8 relative to tolerances and thresholds](figs/ledger.webp)

**Figure 4** Checked values of configurations 1–6 and 8. (a) Conservation ledgers divided by the tolerance (below 1 in
grey passes). All are at most 4e-3. (b) Activity values divided by the threshold (above 1 in grey passes). The hollow
squares are the same quantities taken on the flat alone (columns 31 and beyond); they are not judged. Configurations 1,
2, 4 and 6 fall below 1 (configuration 5 is not drawn because its checked region is already the flat).

| Configuration | (1) total solids (m·cell) | (2) co-moving update (m) | (3) min dz on the slope (m) | (3) downstream value (m) | value on the flat alone (m; not judged) | (4)–(6) |
|---|---|---|---|---|---|---|
| 1 | 8.837e-14 | 4.441e-14 | −2.808e-3 | max dz 1.972e-3 (column 30) | max dz 6.213e-4 | — |
| 2 | −4.220e-13 | 3.997e-14 | −1.890e-3 | max hs 2.596e-4 (column 30) | max hs 1.291e-10 | — |
| 3 | −8.797e-13 | 1.235e-13 | −1.414e-2 | max hs 1.162e-2 (column 30) | max hs 9.754e-4 | — |
| 4 | 2.069e-13 | 7.727e-14 | −1.575e-2 | max hs 5.262e-4 (column 30) | max hs 5.703e-6 | (4) 8.615e-14 |
| 5 | −1.041e-12 | 9.304e-14 | −2.000e-3 | max dz 6.443e-4 (row 41) | same (rows 41–60 are the flat) | — |
| 6 | 1.648e-13 | 3.730e-14 | −2.747e-3 | max dz 2.123e-3 (column 30) | max dz 5.739e-4 | (4) −5.773e-14, (5) 1.355e-20 m, Σhg 1.669e-3 |
| 8 | −8.571e-14 | 3.642e-14 | −5.106e-3 | max dz 5.386e-3 (column 30) | max dz 1.277e-3 | (4) −4.036e-12, (5) 2.711e-20 m, Σhg 4.167e-3, (6) 0.5351 |

- The ledgers close within round-off in all seven configurations (solids at most 1.05e-12 m·cell, the co-moving update
  at most 1.24e-13 m, water at most 4.04e-12 m·cell). The water ledger of configuration 8 closes only with the
  retained-water term w_r Σdz = −0.535 m·cell (the initial groundwater storage is 300 m·cell and the shortfall of
  retained water is 0).
- The downstream value of the activity check is the value of column 30 in all of configurations 1–4, 6 and 8. Column 30
  is a slope cell with an initial elevation of 0.2 m; against the flat cell downstream its steepest slope is 0.2, and C∞
  drops to 0.24. The concentration of configuration 1 is 0.49 in columns 27–29 (below C∞ = 0.54, so erosion
  continues), 0.27 in column 30 and 0.01 in column 31 (derived values). Measured on the flat alone, configurations 1, 2,
  4 and 6 do not reach the thresholds. Configuration 5 checks the flat alone and reaches 0.644 mm against the threshold
  0.5 mm (the last slope row 40 has a deposit of 1.767 mm).
- The flow is a thin sheet flow. In the screen output of configuration 1 the maximum speed is 0 up to 15 s and
  0.18 m/s at 20 s, and the maximum depth at 30 s is 4.1 mm. The flow does not move until 18 s, when the depth of the
  200 mm/h rain reaches the threshold depth of movement dd = 1 mm (default), so in the 30-s configurations the flow moves only in the
  last 12 s or so.
- In configuration 2 the sediment has not crossed the slope break at 30 s (column 30 is net erosion, and hs on the flat
  is 1.3e-10 m).
- Configuration 3 (120 s) forms a deposit of at most 22.0 mm (row mean 21.4 mm) in column 31, the first column of the
  flat, and hs reaches column 34 (the range above 1e-6 m). Stopped at 60 s (a computation not in Run.sh), the maximum hs
  from column 30 on is 0.005 mm, short of the 0.1-mm threshold of check (3). According to developer.md §89.28, between
  30 and 100 s the low-speed stopping acts in the cell just above the slope break and dams the sediment.
- In configuration 4 (60 s) the surface water Σh = 6.629 m·cell exceeds the total rain 4.0. The difference 2.629 is
  exactly the entrained pore water λ s_b |Σdz| = 0.4 × 6.572. Configuration 3 at the same 60 s (a computation not in
  Run.sh) has Σdz −1.974 m·cell (min dz −3.65 mm), and the −6.572 m·cell (−15.75 mm) of configuration 4 is 3.3 times as
  much. The only difference between the two is `f_dbwet = 1`.
- The min dz −2.000e-3 m of configuration 5 is exactly the thickness of the mobile layer, which is used up in 740 of the
  800 slope cells (derived value). The screen output warns that the bed-load supply limiter (mobile-layer thickness)
  fired in 11 cell updates.
- On the flat of configuration 6, hg = sy0 sd holds to 1.4e-20 m. With `f_dbwet = 0` (a computation not in Run.sh) it
  becomes 1.24e-4 m and check (5) fails, while the other checks still pass.
- The surface water of configuration 8, Σh = 3.070 m·cell, is larger than the 1.984 m·cell of configuration 6, and the
  erosion and deposition are larger too (min dz −5.1 mm against −2.7 mm, max dz +5.4 mm against +2.1 mm). In the
  ledger, the decrease of the groundwater storage 0.535 and the retained water 0.535 add to the rain 2.0 (eroding the
  half-saturated soil releases pore water to the surface).

![Results: equilibrium concentration and concentration deviation for configurations 7, 10, 11](figs/eq.webp)

**Figure 5** Equilibrium concentration. (a) The C∞ formulas (thick solid: `f_dbed = 1` with φ = 35°; thin solid:
`f_dbed = 1` with φ = 30°; dashed and dotted: `f_dbed = 3` with `f_dbimm = 0` and 1) and the mean concentration over
100–220 m. The grey dash-dotted line is the formula with the boundary fixed at 0.138 for φ = 30° (between 0.114 and 0.138 the
immature formula exceeds the stony type). tanθ = 0.02 of configurations 7 and 11 has C∞ = 0, and its concentration is
at most 8e-174 (triangle at the bottom). (b) |C/C∞ − 1| along channels 1–5 of configuration 7. From
the inflow at 0.90–0.97 C∞ it falls below 1e-9 within 20–73 m and grows again from 10–42 m before the outlet. Grey is
the accepted range. (c) Checked values (maximum over 100–220 m).

| Channel of configuration 7 | tanθ | Regime | C∞ | $`\lvert C/C_\infty - 1 \rvert`$ (100–220 m) | same (221–300 m) | outlet-row bed change − mean (m) | mean bed change over 100–220 m (m) |
|---|---|---|---|---|---|---|---|
| 1 | 0.60 | cap | 0.540000 | 6.7e-16 | 4.4e-16 | −5.7e-5 | −0.097826 |
| 2 | 0.25 | stony | 0.336545 | 1.8e-11 | 2.1e-6 | +4.3e-5 | −0.042272 |
| 3 | 0.15 | stony | 0.165227 | 4.4e-13 | 1.5e-5 | −5.0e-5 | −0.016494 |
| 4 | 0.10 | immature | 0.068313 | 9.2e-13 | 5.9e-5 | −4.9e-5 | −0.006110 |
| 5 | 0.05 | immature | 0.014553 | 1.0e-12 | 1.8e-4 | −2.4e-5 | −0.001231 |
| 6 | 0.02 | C∞ = 0 | 0 | C = 7.7e-174 | C = 1.8e-233 | 0 | 0 |

| Channel of configuration 11 | tanθ | Regime | C∞ | $`\lvert C/C_\infty - 1 \rvert`$ (100–220 m) | same (221–300 m) | outlet-row bed change − mean (m) | mean bed change over 100–220 m (m) |
|---|---|---|---|---|---|---|---|
| 1 | 0.60 | cap | 0.540000 | 6.7e-16 | 6.7e-16 | −5.7e-5 | −0.097826 |
| 2 | 0.20 | stony | 0.321219 | 2.2e-11 | 2.5e-7 | −4.4e-7 | −0.039436 |
| 3 | 0.13 | stony | 0.176121 | 9.0e-13 | 2.2e-5 | −7.8e-5 | −0.017814 |
| 4 | 0.12 | stony | 0.159019 | 5.3e-13 | 2.9e-5 | −8.4e-5 | −0.015757 |
| 5 | 0.10 | immature | 0.108002 | 1.0e-12 | 5.3e-5 | −8.3e-5 | −0.010090 |
| 6 | 0.02 | C∞ = 0 | 0 | C = 7.7e-174 | C = 1.8e-233 | 0 | 0 |

| Channel of configuration 10 | tanθ | C∞ with `f_dbimm = 0` (regime) | $`\lvert C/C_\infty - 1 \rvert`$ | C∞ with `f_dbimm = 1` (regime) | $`\lvert C/C_\infty - 1 \rvert`$ |
|---|---|---|---|---|---|
| 1 | 0.60 | 0.540000 (cap) | 2.4e-15 | 0.540000 (cap) | 2.4e-15 |
| 2 | 0.25 | 0.336545 (stony) | 3.7e-10 | 0.336545 (stony) | 3.7e-10 |
| 3 | 0.15 | 0.165227 (stony) | 2.1e-13 | 0.165227 (stony) | 7.9e-14 |
| 4 | 0.10 | 0.100975 (stony) | 2.9e-13 | 0.068313 (bedload-like collective flow) | 2.3e-13 |
| 5 | 0.05 | 0.046605 (stony) | 5.3e-13 | 0.014553 (bedload-like collective flow) | 1.0e-12 |
| 6 | 0.02 | 0.017820 (stony) | 5.5e-13 | 0.002128 (bedload-like collective flow) | 7.9e-13 |

- The concentration of configuration 7 over 100–220 m agrees with the equilibrium-concentration formula built by the
  check script within 1.8e-11. The largest value, in channel 2, is the remainder of the relaxation from the inflow at
  the upstream end of the reach (row 100). Channels 3–5 show a sawtooth fluctuation of 1e-13 to 1e-12 (the cause has
  not been isolated).
- The bed of configuration 7 lowers uniformly, and the mean lowering over 100–220 m agrees in all six printed digits
  with the amount needed to bring the initial clear water of depth 0.05 m to the concentration C∞,
  h0 C∞/((1 − C∞) C*) (derived value). The local slope stays at the intended tanθ to nine digits.
- The largest deviation on the outlet side is 1.8e-4 (channel 5), 0.18 of the limit 1e-3. Near the outlet the local
  slope of the bed changes slightly (in the outlet row 0.050007 for channel 5 and 0.600048 for channel 1), and a
  relaxation lag remains between its C∞ and the concentration carried from upstream (the description in
  `Check_debris_eq.py`; whether this alone sets the size of the deviation has not been isolated). The bed change of the
  outlet row agrees with the mean over the reach within 6e-5 m.
- The concentrations of the 0.13 and 0.12 channels of configuration 11 agree with the stony-type C∞ (0.176 and 0.159)
  within 9.0e-13 and 5.3e-13. The formula with the boundary fixed at 0.138 would give the immature 6.7 c∞², 0.208 and
  0.169, which are 1.18 and 1.07 times larger. Run with code that fixes the boundary at 0.138 (a computation not in
  Run.sh), these two channels deviate by 0.18 and 0.065 and fail, while the other four channels pass.
- With `f_dbimm = 1` in configuration 10, the equilibrium concentrations of channels 4–6 become 0.677, 0.312 and 0.119
  times the stony-type values. In channel 6 the inflow concentration (0.0099) is above the equilibrium concentration
  (0.0021), and deposition brings it down to equilibrium. The largest deviation is 3.7e-10 in channel 2, a margin of
  2.7 times to the limit. The discharge of configuration 10 is 1/6 of that of configuration 7.

![Results: erosion of configuration 9 and the unsaturated-bed erosion formula](figs/rate.webp)

**Figure 6** Configuration 9 (no groundwater computation, the update from 30 s to 31 s). (a) Erosion in one update
(dots) and the formula value (line) along the channel. It is large near the north end where clear water enters and
nearly constant downstream of 100 m. (b) Difference between the erosion and the formula value. The difference is at most
1e-14 m in every channel, at most 0.04 of the limit (grey).

| Channel of configuration 9 | tanθ | Regime | Checked cells | C/C∞ | Relative difference (no groundwater computation) | Relative difference (with) | Ratio to the limit |
|---|---|---|---|---|---|---|---|
| 1 | 0.60 | cap | 297 | 0.017–0.560 | 1.7e-11 | 1.4e-11 | 0.01 |
| 2 | 0.25 | stony | 297 | 0.014–0.378 | 4.6e-11 | 4.4e-11 | 0.02 |
| 3 | 0.15 | stony | 297 | 0.019–0.377 | 1.1e-10 | 1.0e-10 | 0.03 |
| 4 | 0.10 | bedload-like collective flow | 297 | 0.022–0.364 | 2.7e-10 | 2.7e-10 | 0.04 |
| 5 | 0.05 | bedload-like collective flow | 297 | 0.026–0.310 | 1.4e-9 | 1.4e-9 | 0.04 |
| 6 | 0.02 | bedload-like collective flow | 297 | 0.030–0.230 | 1.2e-8 | 1.2e-8 | 0.04 |

- The relative difference is the maximum of |fx/formula − 1|. The gentler the channel, the smaller the erosion in one
  update (4.9e-4 to 1.24e-3 m in channel 1, 6.6e-7 to 8.3e-7 m in channel 6), and the larger, relatively, the unit of
  the last place of z at an elevation of 200 m, 2.8e-14 m. The ratio to the limit is the same with and without the
  groundwater computation.
- On a saturated bed (sg), the `state.dat` files with `f_dbunsat = 1` and 0 are byte-identical (max |hg − sy0 sd| = 0;
  the bed is lowered by up to 5.67 cm, so erosion does occur).

## Limitations

- Configurations 1–6 and 8 test conservation and activity; they do not compare the amounts of erosion and deposition
  or the run-out with literature or experiments. The δe = 0.005 of configurations 3 and 4 is a calibration value that
  secures activity in the thin flow of this test, 50 times the value applied to Horadani, 0.0001 (the description in
  `param_tk.txt`).
- Activity check (3) looks at deposition or arrival from column 30, where the slope eases (the slope cell just above the
  slope break), and does not judge that sediment reaches the flat. On the flat alone (column 31 on), configurations 1,
  2, 4 and 6 do not reach the thresholds. Only configuration 5 judges the flat alone.
- The flow is a sheet flow 1–5 mm deep, comparable with the threshold depth of movement dd = 1 mm. Cells with h ≤ dd put all their
  sediment on the bed, so in a sheet flow on a slope the cells can alternate between flowing and stopping
  (developer.md §28.14). The sensitivity to dd has not been checked.
- Configurations 7 and 9–11 use straight uniform channels one cell wide and compare the implementation of the
  equilibrium concentration (the fixed point) and of the erosion-rate formula with formulas that the check scripts build
  independently. The validity of the relaxation speed (δe, δd), curved flow and lateral spreading are not checked.
- At the upstream end of the checked reach of configurations 7 and 11 (100 m), a tail of the relaxation from the inflow
  (0.95 times the concentration) remains, and it lasts longer in denser flow. A channel of slope 0.25 with φ = 30°
  (C∞ = 0.463) leaves 9.3e-9 at 100 m, above the limit 1e-9 (a computation not in Run.sh; below 1e-13 downstream of
  140 m), so channel 2 of configuration 11 has the slope 0.20 (C∞ = 0.321, close to the 0.337 of the 0.25 channel of
  configuration 7).
- Configuration 9 looks only at the erosion side (C < C∞). The formula of the deposition side contains the velocity and
  cannot be checked from saved states alone.
- The boundary 0.03 between the immature type and bedload is the value of Takahashi et al. (2001)[^tnsk01], but that
  paper classifies the flow types by the slope of the water surface, while `f_dbed = 1` uses the steepest slope of the
  terrain (ENCflow's own simplification). The bedload formula below 0.03 is not implemented, and C∞ = 0 there.
  The Egashira–Ashida formula of `f_dbed = 2` is taken through the Morpho2DH manual, and the
  original (Egashira and Ashida 1992) has not been checked.
- The exchanges of `f_dbwet = 2` and 3 and the stopping `f_dbstop` are ENCflow's own simplifications and numerical
  closures, not literature formulas.
- Instantaneous fluidization and the slope-stability check are tested in [test/slide](../../slide/en/README.md), the
  equivalent fluid without exchange in [test/volcano](../../volcano/en/README.md), and the uniform depth of mixture flow
  in [test/dbslope](../../dbslope/en/README.md).

## How to run

```
make
./Run.sh            # serial (17 runs, about 5 minutes or less)
./Run_MPI.sh 2      # MPI (N ranks, default 2)
python3 Fig.py      # Figures 1–6 into figs/ (English version into en/figs/ with python3 Fig.py en)
```

There is no comparison with a reference. `Check_debris.py`, `Check_debris_eq.py` and `Check_debris_tk.py` decide
pass or fail. `Run.sh` copies the final states to `save*_serial/`, and `Run_MPI.sh` runs the same 17 cases on N ranks,
applies the same checks and compares each `state.dat` byte by byte with this serial result. In the default build a
difference fails the run; in a `make OPT=fast` build it only warns, because fast-math can move the last
digits (developer.md §28.3, §172.2). For configuration 5 alone, the `state.dat` of np = N and np = 1 of the same MPI
build are compared, and a difference fails (the regression of the z and sd halos at band interfaces; developer.md
§28.13).

| File | Content |
|---|---|
| `param.txt`, `param_eg.txt`, `param_tk.txt`, `param_tkwet.txt`, `param_fluv.txt`, `param_gw.txt`, `param_eq.txt`, `param_gw3.txt`, `param_eq30.txt` | settings of configurations 1–8 and 11 |
| `make_fluv.py` | terrain `z_fluv.txt` of configuration 5 (constants paired with the fluv mode of `Check_debris.py`) |
| `sd_gw.txt` | mobile layer of configurations 6 and 8 (5 m in columns 1–30, 0 on the flat; paired with the gw and gw3 modes of `Check_debris.py`) |
| `make_eq.py` | terrain `z_eq.txt` of configurations 7, 9 and 10, terrain `z_eq30.txt` of configuration 11 (argument `z 30`) and initial depth `h_eq.txt` |
| `make_tk.py` | settings `p_tk_*.txt` of configurations 9 and 10 (the argument `list` prints the case names) |
| `Run.sh`, `Run_MPI.sh` | input generation, the 17 runs, the checks |
| `Check_debris.py` | checks (1)–(6) of configurations 1–6 and 8; the second argument is the mode (eg, wet, fluv, gw, gw3), and gw3 takes the screen output as the third |
| `Check_debris_eq.py` | checks of configurations 7 and 11 (configuration 11 with the arguments `save_eq30 30`) |
| `Check_debris_tk.py` | checks of configurations 9 and 10 (rate, same, eq) |
| `Fig.py` | Figures 1–6 (recomputes the checked values with the same constants, ranges and formulas as the check scripts) |
| `save*/` | final `state.dat` (used by the checks and the figures); `save*_serial/` are the copies used by `Run_MPI.sh` |
| `Screen.log`, `Screen_gw3.log`, `Screen_eq.log`, `Screen_eq30.log`, `Screen_tk_*.log` | screen output (the shortfall of retained water of configuration 8 is in `Screen_gw3.log`) |
| `result/` | output; configurations 1–6 and 8 write to the same directory, so the output of configuration 8, run last, remains |

## Related documents

- [Mixture flow](../../../docs/en/users_guide/massflow.md) §2 (resistance laws and stopping), §3 (erosion and deposition laws, pore water), §7 (verification cases)
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — settings of debris flow and slope failure (`f_debris`, `f_dbed`, `f_dbres`, `f_dbwet`, `f_dbstop`) and bed load
- [Groundwater](../../../docs/en/users_guide/gwflow.md) — Green-Ampt and the initial saturation of layer 1 `gw_sat0`
- [docs/debris_plan.md](../../../docs/debris_plan.md) (Japanese only) — design and the remaining literature checks
- developer.md §28.1–28.7 (structure, real bugs, verification record, Egashira and Takahashi–Nakagawa laws,
  pore-water entrainment), §28.13 (real bug of the halos with bed load), §28.14 (sheet flow on slopes and the threshold
  depth), §28.15 (equilibrium concentration of uniform flow on slopes and the row on the open boundary), §28.17
  (exchange of retained water and initial groundwater), §28.18 (unsaturated-bed erosion formula, bedload-like collective
  flow on gentle slopes), §89.24, §89.28 (one-sided differences for the slope along the flow and of the flow surface),
  §92 (D∞), §93, §101 (friction and resistance laws along the slope), §176.1 (boundary slope between the stony and
  immature types, and configuration 11)
- [test/slide](../../slide/en/README.md), [test/volcano](../../volcano/en/README.md), [test/dbslope](../../dbslope/en/README.md)

## References

[^takahashi07]: Takahashi, T. (2007): *Debris Flow: Mechanics, Prediction and Countermeasures*. Taylor & Francis, Leiden. (equilibrium concentration, erosion-rate coefficient)
[^tn91]: Takahashi, T. and Nakagawa, H. (1991): Prediction of stony debris flow induced by severe rainfall. *J. Jpn. Soc. Erosion Control Eng.*, 44(3), 12–19 (in Japanese). (Erosion formulas (10) and (12), deposition formulas (14), (27) and (28), resistance laws (22) to (25), and the values applied to Horadani: K = 0.01, δe = 0.0001, δd = 0.5, p = 1/3, δ'd = 0.1.)
[^tny91]: Takahashi, T., Nakagawa, H. and Yamashiki, Y. (1991): Formation and erosion of debris fan that is composed of sediment mixtures. *Annuals, Disaster Prevention Research Institute, Kyoto University*, 34 B-2, 355–372 (in Japanese). <https://repository.kulib.kyoto-u.ac.jp/dspace/handle/2433/72336> (Continuity equation of the total volume and its source term, eq. (5); derivation of the unsaturated-bed erosion formula, eqs. (8) to (11); equilibrium concentration of the bedload-like collective flow, eq. (12); the cap 0.9c*; δe = 0.0007; resistance of the bedload-like collective flow, eq. (31); continuity equation of the coarse particles, eq. (6); erosion and deposition velocities and resistance with the mean grain size over the whole flow depth d_L, eqs. (16) to (18) and (29); grain-size sorting with the flow depth divided into layers, eqs. (23) to (26).)
[^tnsk01]: Takahashi, T., Nakagawa, H., Satofuka, Y. and Kawaike, K. (2001): Flood and sediment disasters triggered by 1999 rainfall in Venezuela; A river restoration plan for an alluvial fan. *Journal of Natural Disaster Science*, 23(2), 65–82. <https://jsnds.sakura.ne.jp/jnds/23_2_2.pdf> (classification of the flow types by the water-surface slope, eqs. (10) to (12))
[^morpho2dh]: Takebayashi, H.: Morpho2DH ver.2 Solver Manual. iRIC Project. (governing equations and defaults of the Egashira model)
[^egashira93]: Egashira, S. (1993): Mechanism of stopping and deposition of debris flow (2). *J. Jpn. Soc. Erosion Control Eng.*, 46(2) (in Japanese). (original form of the constitutive law and yield stress of Egashira et al. 1989)
[^tarboton97]: Tarboton, D. G. (1997): A new method for the determination of flow directions and upslope areas in grid digital elevation models. *Water Resour. Res.*, 33(2), 309–319. (D∞)
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24.
