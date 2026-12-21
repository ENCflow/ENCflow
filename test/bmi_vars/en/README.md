# test/bmi_vars — The feature-dependent BMI variable lists, and get and set of groundwater storage and snow water equivalent

> English mirror of test/bmi_vars/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A BMI variable list carries only the variables whose producing feature is enabled on that grid
([bmi/README.en.md "Feature-dependent variables"](../../../bmi/README.en.md#feature-dependent-variables-present-only-when-the-feature-is-enabled)).
This case opens three configurations from Python, no features (none), bucket groundwater with snow (full), and Green-Ampt
groundwater with snow (ga), and checks the contents of the variable lists, the values returned by get for the groundwater
storage $`h_g`$ and the snow water equivalent swe, which sets are accepted or rejected, and that a set of a different value
takes effect. Every cell holds the same value, so the values got at 30 s can be compared to a relative 1e-9 with analytical
values: in full the ones that grow by a constant amount each step, in ga those obtained by stepping the discrete Green-Ampt
infiltration formula.

In this run, checks A–F and the static driver all pass. The deviation of $`h_g`$ and swe in Log.txt from the analytical values
and the recursion is at most 4.4e-15 m, within the rounding of the 14 decimals of the Log. The Log.txt of the run with a
same-value set agrees with the run without a set in all 8 lines, in both full and ga. In the full run that sets $`h_g`$ and swe
plus 0.01 m at 30 s, both agree at 60 s with the values of the run without a set plus 0.01 m to within 2.4e-17 m, and $`h`$ is
the same as in the run without a set. When $`h_g`$ is set plus 0.01 m in ga, the infiltration in the next step agrees to within
2.4e-18 m with the value of the Green-Ampt formula that takes the set $`h_g`$ as the cumulative infiltration, 1.3916e-6 m (the
$`h_g`$ before the set would give 1.6036e-6 m).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: stores and fluxes of the three configurations, and the BMI variable lists per configuration](figs/setup.webp)

**Figure 1** (a) Stores and fluxes per configuration, seen in the column of one cell. The bed is flat with walls on all four
sides and the precipitation and initial depth are uniform, so every cell holds the same value and no horizontal flow occurs. In
none the precipitation enters the surface water $`h`$ as rain. In full and ga the air temperature is −5 °C, so all precipitation
becomes snow swe, and the surface water moves into the groundwater storage $`h_g`$ by infiltration (full: bucket, ga:
Green-Ampt). (b) The BMI variable lists and the acceptance of set per configuration (the rules that test_vars.py checks). Coloured
cells are variables in the lists. A set of $`h_g`$ is accepted in ga (Green-Ampt) as in full (bucket).

| Item | Value |
|---|---|
| Domain, grid | 21 × 21 cells, Δx = Δy = 5 m (105 m square), ENC grid |
| Bed, roughness | Flat (z = 0), roughness coefficient rn0 = 0.03 |
| Boundaries | Walls on all four sides (closed domain) |
| Initial state | Depth $`h_0`$ = 0.05 m (uniform), at rest |
| Precipitation | Constant 36 mm/h (prtype = 1; the values at 0 s and 100 s are both 36 mm/h) |
| Run length | Δt = 0.5 s, until 60 s (120 steps) |
| Output | Log.txt every 10 s (f_disp_debug = 1 prints the storage columns in full), distribution files H, Hg, Sw (and Sd in ga) every 30 s, period maximum H9999 |

| Configuration | Enabled features | Parameters | Outputs, inputs | Checks |
|---|---|---|---|---|
| `param_none.txt` | None | — | 12, 4 | A, D |
| `param_full.txt` | Bucket groundwater (f_gwvertical = 1), air temperature, snow | gw_infil_mmh = 10 mm/h, gw_capacity = 0.2 m, temp0 = −5 °C, snow_swe0 = 100 mm | 14, 6 | B, D, E |
| `param_ga.txt` | Green-Ampt groundwater (f_gwvertical = 2), air temperature, snow | gw_ksv_mmh = 10 mm/h (default), gw_psif = 1e-4 m, sd0 = 1 m, sy0 = 0.2, temp0 and snow_swe0 as in full | 15, 6 | C, F |

## Theory

**Analytical values.** All cells are alike and there is no flow, so the same amount moves in each cell at every step. In full
the infiltration is $`K\Delta t`$ and the snow increment $`P\Delta t`$, and after $`n`$ steps

```math
h_g^{\,n} = nK\Delta t,\qquad
\mathrm{swe}^{\,n} = \mathrm{swe}_0 + nP\Delta t,\qquad
h^{\,n} = h_0 - nK\Delta t
```

At 30 s ($`n`$ = 60), $`h_g`$ = 8.333e-5 m, swe = 0.1003 m and $`h`$ = 0.049917 m; at 60 s, $`h_g`$ = 1.667e-4 m,
swe = 0.1006 m and $`h`$ = 0.049833 m. In none the rain enters the surface water directly, $`h = h_0 + Pt`$ (0.0506 m at 60 s).

**Bucket infiltration.** The surface water moves at the infiltration capacity $`K`$ into a store of capacity $`c`$
([groundwater models](../../../docs/en/users_guide/gwflow_models.md) §2).

```math
\Delta h_g = \min\left(K\,\Delta t,\ h,\ c - h_g\right) = K\,\Delta t
```

$`K\Delta t`$ = 1.39e-6 m is far smaller than $`h`$ (about 0.05 m) and $`c - h_g`$ (about 0.2 m), so each step moves $`K\Delta t`$.

**Green-Ampt infiltration.** The piston-flow formula in which the capillary suction at the wetting front raises the
infiltration capacity[^green11] is used (same page, §3).

```math
f_v = K_{sv}\left(1 + \frac{\psi_f\,\Delta\theta}{F_{\mathrm{eff}}}\right),\qquad
\Delta h_g = \min\left(f_v\,\Delta t,\ h,\ s_d\,\Delta\theta - h_g\right)
```

$`\Delta\theta`$ is the specific yield sy0, $`F_{\mathrm{eff}} = \max(F, K_{sv}\Delta t)`$, and the cumulative infiltration $`F`$
is the storage $`h_g`$ itself (the model keeps no state besides $`h_g`$). The groundwater update interval dt_gwflow is not given,
so the time step in the formula is Δt. In ga $`\psi_f`$ = 1e-4 m. At the first step $`F_{\mathrm{eff}} = K_{sv}\Delta t`$, so
$`\psi_f\Delta\theta + K_{sv}\Delta t`$ = 2.14e-5 m infiltrates; after that $`f_v`$ approaches $`K_{sv}`$ as $`h_g`$ grows. Stepping
this formula $`n`$ times from $`h_g = 0`$, $`h = h_0`$ gives the analytical values of ga (ga_step in test_vars.py; "the recursion"
below): $`h_g`$ = 1.2937e-4 m at 30 s (where $`f_v`$ is 1.15 times $`K_{sv}`$) and 2.2243e-4 m at 60 s. The infiltration of one step is
far smaller than $`h`$ and $`s_d\Delta\theta - h_g`$ (about 0.2 m), so the $`\min`$ picks $`f_v\Delta t`$ at every step.

**Snow.** The air temperature $`T`$ is at or below the snow threshold snow_t_snow (default 0 °C), so all precipitation becomes
snow and swe grows by $`P\Delta t`$ each step. The degree-day[^hock03] melt
([rainfall and meteorology models](../../../docs/en/users_guide/forcing_models.md) §4)

```math
\Delta W_{\mathrm{melt}} = \min\left(\mathrm{SWE},\ D\,\max(T - T_{\mathrm{melt}},\,0)\,\frac{\Delta t}{86400}\right) = 0
```

is 0, because $`T`$ = −5 °C is below the melt threshold $`T_{\mathrm{melt}}`$ (default 0 °C).

**Storage columns of Log.txt.** When groundwater or snow is enabled, Log.txt prints the cell means of $`h`$ (S_surf), $`h_g`$
(S_grnd) and $`h + h_g + \mathrm{swe}`$ (S_total). The domain is closed and all precipitation becomes snow, so

```math
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + P\,t,\qquad S_{\mathrm{total}}(0) = h_0 + \mathrm{swe}_0 = 0.15\ \mathrm{m}
```

Since $`h_g`$ and swe enter these columns, the comparison of all lines of Log.txt in checks E and F catches changes of the cell
means of $`h_g`$ and swe within 14 digits.

**Set of a different value.** In full, raising $`h_g`$ and swe by $`\delta`$ = 0.01 m at 30 s leaves $`c - h_g`$ at about 0.19 m, much
larger than $`K\Delta t`$, so the infiltration stays $`K\Delta t`$. The melt stays 0 as well, so the later increments are the same as in
the run without a set (ref), and at 60 s

```math
h_g = h_g^{\mathrm{ref}} + \delta,\qquad
\mathrm{swe} = \mathrm{swe}^{\mathrm{ref}} + \delta,\qquad
h = h^{\mathrm{ref}}
```

Only the $`K\Delta t`$ chosen by the $`\min`$ enters the update of $`h`$, so $`h`$ is the same down to the rounding. $`h_g`$ and swe
are summed in a different order, so they may differ by the rounding (about 1e-16 m).

In ga only $`h_g`$ is raised by $`\delta`$. The cumulative infiltration $`F`$ is $`h_g`$ itself, so the infiltration in the next step is
set by the replaced value; with $`h_g`$ at 30 s,

```math
\Delta h_g = K_{sv}\left(1 + \frac{\psi_f\,\Delta\theta}{h_g + \delta}\right)\Delta t = 1.3916\times10^{-6}\ \mathrm{m}
```

Computed with the $`h_g`$ before the set it would be 1.6036e-6 m, 15 % larger. The domain is closed and all precipitation is snow,
so $`h + h_g`$ is constant in each cell, and at 60 s $`h + h_g`$ exceeds that of the run without a set by $`\delta`$.

**Rules of the variable lists.** The 12 base outputs (h, z, pre, e, vv, qq, ux, uy, hmax, vvmax, qqmax, rn) and 4 base inputs
(h, z, pre, rn) exist in every case. When groundwater is enabled, the groundwater storage $`h_g`$ (`soil_water__leq-depth`), and
when snow is enabled, the snow water equivalent swe (`snowpack__liquid-equivalent_depth`) are added to both the outputs and the
inputs; when a feature uses the soil thickness (here Green-Ampt), the soil thickness sd (`soil__thickness`) is added to the
outputs only. Variables of disabled features are absent, and get and set fail as for an unknown name (no zero field is
returned). Being in the input list (existence) and having set accepted (acceptance) are separate, but a set of $`h_g`$ is
accepted with any vertical model when groundwater is enabled (the bucket, Green-Ampt and no vertical model keep no groundwater
state besides $`h_g`$, so a replacement leaves nothing inconsistent). A set of a negative value is rejected for both variables. An accepted set is a replacement applied once to the land cells at the start of
the next step ([When external inputs take effect](../../../bmi/README.en.md#when-external-inputs-take-effect)).

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$ | Surface water depth | m |
| $`h_g`$ | Groundwater storage (layer 1, column-equivalent) | m |
| swe | Snow water equivalent (the distribution file Sw is in mm) | m |
| $`K`$ | Bucket infiltration capacity gw_infil_mmh = 10 mm/h | m/s |
| $`K_{sv}`$ | Vertical saturated conductivity of Green-Ampt gw_ksv_mmh (default 10 mm/h) | m/s |
| $`\psi_f`$ | Capillary pressure head at the wetting front gw_psif (default 0; 1e-4 m in ga) | m |
| $`\Delta\theta`$ | Moisture deficit (= specific yield sy0 = 0.2) | — |
| $`F`$, $`F_{\mathrm{eff}}`$ | Cumulative infiltration (= $`h_g`$) and its regularized value | m |
| $`s_d`$ | Soil thickness sd0 = 1 m | m |
| $`c`$ | Bucket capacity gw_capacity = 0.2 m | m |
| $`P`$ | Precipitation intensity 36 mm/h | m/s |
| $`D`$ | Degree-day factor snow_ddf (default 4 mm/°C/day) | mm/°C/day |
| $`T`$, $`T_{\mathrm{melt}}`$ | Air temperature temp0 = −5 °C, melt threshold snow_t_melt (default 0 °C) | °C |
| $`\Delta t`$, $`n`$ | Time step 0.5 s, number of steps | s, — |
| $`\delta`$ | Amount added by the set of a different value, 0.01 m | m |
| S_surf, S_grnd, S_total | Storage columns of Log.txt | m |

## Pass criteria

Run.sh runs the following in order and stops with FAIL as soon as one fails. There is no comparison with a reference
(Compare_ref.sh).

1. `../Scripts/Check_mode.sh serial` (the build must be serial) and `make -s -C ../../bmi`.
2. `python3 ../../bmi/python/test_vars.py --set` satisfies all of A–F below.
3. The static driver `../../bmi/test_encflow_bmi param_full.txt` ends with exit code 0 ("Static driver" below).
4. `cmp -s Log_full_noset.txt result_full/Log.txt`: the Log.txt of the static-driver run is byte-identical to that of the Python
   run without a set (the first run of E).
5. If bmi-tester is installed, `../../bmi/python/check_bmi.sh param_full.txt` passes. If not, it is skipped and does not count.

**A (none).** 12 outputs, 4 inputs. $`h_g`$ and swe are in neither the output nor the input list, `has` is false, and get and a
set of an array of zeros raise BmiError. The roughness rn is in the input list, and get equals rn0 = 0.03 exactly in every cell.
A set of rn − 1 (negative) raises BmiError, a same-value set is accepted, and after running to 60 s rn = 0.03 (exactly) in every
cell.

**B (full; with `--set`, $`h_g`$ and swe count as inputs).** 14 outputs (base + $`h_g`$, swe), 6 inputs (base + $`h_g`$, swe).
At t = 0, $`\max\lvert \mathrm{swe} - \mathrm{swe}_0\rvert \le 10^{-15}`$ m and $`h_g = 0`$ (exactly) in every cell. At 30 s ($`n`$ = 60)

```math
\max\lvert h_g - nK\Delta t\rvert \le 10^{-9}\,nK\Delta t,\qquad
\max\lvert \mathrm{swe} - (\mathrm{swe}_0 + nP\Delta t)\rvert \le 10^{-9}\,\mathrm{swe}_0
```

(the right-hand sides are 8.3e-14 m and 1e-10 m). The fields got at the same 30 s and the distribution files numbered 0001 (row 1
is north, so they are flipped to the BMI order with row 0 south; the array shapes must also agree) satisfy

```math
\max\lvert \mathrm{Hg0001} - h_g\rvert \le 6\times10^{-5},\qquad
\max\lvert \mathrm{Sw0001} - 1000\,\mathrm{swe}\rvert \le 6\times10^{-5},\qquad
\max\lvert \mathrm{H0001} - h\rvert \le 6\times10^{-5}
```

(Sw in mm, the others in m). At 60 s, $`h_{\max} \ge h`$ in every cell, and for the period-maximum summary file $`\max\lvert \mathrm{H9999} - h_{\max}\rvert \le 6\times10^{-5}`$ m.

**C (ga).** 15 outputs (base + $`h_g`$, swe, sd), 6 inputs. sd equals 1.0 exactly in every cell. The check at t = 0, the swe
inequality at 30 s, the comparison with the distribution files, and $`h_{\max}`$ and H9999 at 60 s are as in B. $`h_g`$ at 30 s
and the value $`h_g^{\mathrm{GA}}`$ of the recursion after 60 steps satisfy

```math
\max\lvert h_g - h_g^{\mathrm{GA}}\rvert \le 10^{-9}\,h_g^{\mathrm{GA}}
```

(the right-hand side is 1.3e-13 m).

**D (re-initialize).** Opening none → full → none in that order in one process gives output counts [12, 14, 12].

**E (full, same-value set and set of a different value).** The first run goes to 60 s without a set; $`h_g`$, swe and $`h`$ at
60 s are kept, and its Log.txt is copied to Log_full_noset.txt. The second run gets $`h_g`$ and swe at 30 s; a set of −1 in
every cell raises BmiError for both, and a set of the got values themselves is accepted. At 60 s,
$`h_g \ge h_g(30\ \mathrm{s})`$ and $`\mathrm{swe} \ge \mathrm{swe}(30\ \mathrm{s})`$ in every cell, and Log.txt agrees with the first run
in all lines. The third run sets the $`h_g`$ and swe got at 30 s plus $`\delta`$ = 0.01 m in every cell, and at 60 s (ref is the
first run at 60 s)

```math
\max\left\lvert h_g - (h_g^{\mathrm{ref}} + \delta)\right\rvert \le 10^{-9}\,\delta,\qquad
\max\left\lvert \mathrm{swe} - (\mathrm{swe}^{\mathrm{ref}} + \delta)\right\rvert \le 10^{-9}\,\delta
```

and $`h`$ equals $`h^{\mathrm{ref}}`$ exactly in every cell. The tolerance of 1e-11 m is well above the rounding from the order of
summation and well below the increment of one step ($`K\Delta t`$ = 1.39e-6 m for $`h_g`$, $`P\Delta t`$ = 5e-6 m for swe).

**F (ga, set of a different value and same-value set).** The first run goes to 60 s without a set; $`h_g`$ and $`h`$ at 60 s are
kept, and its Log.txt is copied to Log_ga_noset.txt. The second run gets $`h_g`$ and $`h`$ at 30 s, sets $`h_g`$ plus
$`\delta`$ = 0.01 m in every cell (accepted), advances one step (Δt) and gets $`h_g'`$ and $`h'`$. With $`\Delta^{\mathrm{GA}}`$ the
infiltration of one step of the recursion (computed from $`h_g + \delta`$ and $`h`$),

```math
\max\left\lvert h_g' - (h_g + \delta) - \Delta^{\mathrm{GA}}\right\rvert \le 10^{-9}\,\Delta^{\mathrm{GA}},\qquad
\max\left\lvert (h - h') - \Delta^{\mathrm{GA}}\right\rvert \le 10^{-9}\,\Delta^{\mathrm{GA}}
```

(the right-hand sides are 1.4e-15 m). The tolerance is well above the rounding of the sums (about 1e-18 m) and well below the
difference of 2.1e-7 m from the infiltration computed with the $`h_g`$ before the set. The run then continues to 60 s (ref is
the first run at 60 s), and

```math
\max\left\lvert (h + h_g) - (h^{\mathrm{ref}} + h_g^{\mathrm{ref}} + \delta)\right\rvert \le 10^{-9}\,\delta
```

In the third run, $`h_g`$ is in the input list at 30 s, a set of −1 for $`h_g`$ in every cell raises BmiError, a set of the got
$`h_g`$ and swe themselves is accepted, and Log.txt agrees with the first run in all lines.

**Static driver (test_bmi.f90, Fortran).** initialize, the units and grid queries of each output variable, and the time
information succeed; the size of grid 0 is the product of its shape, and the nbytes of h is 8 × size. Eight misuses (2 queries
of a nonexistent grid, get and set of an unknown name, get with a wrong size and sets of h and pre with a wrong size, and
update_until into the past) and an update after the end time return BMI_FAILURE. Finally
$`\max\lvert u_x\rvert \le (1 + 10^{-12})\max V`$ ($`V`$ is the flow speed). Run.sh does not pass the second argument `set`, so
this run makes no set.

## Results

![Results: storage in Log.txt and analytical values, relative deviation from the analytical values, difference between output files and analytical values](figs/result.webp)

**Figure 2** (a) Change from t = 0 of the storage in Log.txt of full (○) and ga (×), with the analytical values of full
(dashed) and the recursion of ga (dotted). The snow is S_total − S_surf − S_grnd, and its analytical value is the same in full
and ga. (b) Relative deviation of the Log.txt lines from the analytical values (for $`h_g`$ of ga, the recursion). $`h_g`$ is
divided by the analytical value itself and swe by $`\mathrm{swe}_0`$, the same normalization as the checks (grey: tolerance 1e-9; the
checks use the values got at 30 s, not Log.txt). Zero deviations are drawn at the bottom. (c) Maximum difference of the
distribution files at 30 s and of the period maximum H9999 (4 decimals) from the analytical values (for $`h_g`$ and $`h`$ of ga,
the recursion). The checks compare the files with the values got; those values are not saved, so the figure uses the analytical
values and the recursion instead, relying on the values got at 30 s agreeing with them to a relative 1e-9 (checks B and C).

| Item | This run | Criterion |
|---|---|---|
| A (none): numbers of outputs and inputs | 12, 4 | 12, 4 |
| B (full): numbers of outputs and inputs | 14, 6 | 14, 6 |
| C (ga): numbers of outputs and inputs, sd | 15, 6, sd = 1.0 | 15, 6, sd = 1.0 |
| D (re-initialize): numbers of outputs | 12 → 14 → 12 | [12, 14, 12] |
| $`h_g`$ at 30 s (full; S_grnd of the Log − analytical) | −3.3e-15 m (relative 4.0e-11) | relative 1e-9 with get |
| $`h_g`$ at 30 s (ga; S_grnd of the Log − recursion) | −1.5e-15 m (relative 1.2e-11) | relative 1e-9 with get |
| swe at 30 s (value from the Log − analytical) | 0 (full and ga) | 1e-10 m with get |
| Hg0001 − analytical | full 1.7e-5 m (0.0001 vs 8.33e-5), ga 2.9e-5 m (0.0001 vs 1.294e-4) | 6e-5 against get |
| Sw0001 − analytical | 0 (100.3000 mm) | 6e-5 against get |
| H0001 − analytical | full 1.7e-5 m (0.0499 vs 0.049917), ga 2.9e-5 m (0.0499 vs 0.049871) | 6e-5 against get |
| H9999 − period maximum $`h_0`$ | 0 (0.0500 m) | 6e-5 against $`h_{\max}`$ |
| E (Log.txt before and after the same-value set) | All 8 lines agree | All lines agree |
| E (set of a different value: $`h_g`$, swe at 60 s − (ref + 0.01 m), $`h`$ − ref) | At most 2.4e-17 m; 0 for $`h`$ | 1e-11 m or less; 0 for $`h`$ |
| F (infiltration in the step after the set of a different value − recursion) | At most 2.4e-18 m (infiltration 1.3916e-6 m; 1.6036e-6 m with the $`h_g`$ before the set) | 1.4e-15 m or less |
| F ($`h + h_g`$ at 60 s − (ref + 0.01 m)) | At most 6.9e-18 m | 1e-11 m or less |
| F (Log.txt before and after the same-value set) | All 8 lines agree | All lines agree |
| Static driver | 14 outputs, 6 inputs, 21 × 21, all checks passed | Exit code 0 |
| Log.txt of the static driver vs the Python run | Identical (cmp) | Byte-identical |
| bmi-tester | Not installed, skipped | Passes if installed |

- $`h_g`$ of ga at 60 s is 2.2243e-4 m, 33 % more than the 1.6667e-4 m of full; the difference is due to the suction term
  (including the 2.14e-5 m of the first step). The screen output of ga shows gw_ksv_mmh = 10 mm/h (default) and
  gw_psif = 1e-4 m.
- The deviation of $`h_g`$ in Log.txt is at most 4.4e-15 m from the analytical value in full (20 s; relative 8.0e-11) and at
  most 3.7e-15 m from the recursion in ga (40 s; relative 2.3e-11), and that of swe is 1.4e-17 m or less in both. This is below
  the rounding of the 14 decimals of the Log, 5e-15 m, so the Log cannot say more. test_vars.py does not print the deviation of
  the values got, which the checks use (they satisfy the 1e-9 of the checks).
- S_total goes 0.15 → 0.1506 m in both full and ga, and the increase of 0.6 mm agrees with the precipitation of 60 s,
  36 mm/h × 60 s, to the 14 digits of the Log. The decrease of S_surf and the increase of S_grnd are both 0.1667 mm in full and
  both 0.2224 mm in ga.
- In the screen output of the none run, S goes 0.05 → 0.0506 m: the rain enters the surface water directly. result_none/Log.txt
  holds only the line of t = 0, because the last initialize of D overwrites it.
- Every cell holds the same value, so the comparison with the distribution files would pass even if the row order of the files
  (row 1 = north) were swapped. What it checks is the values and shapes of the files.
- The distribution files have 4 decimals, so the 0.0001 in Hg0001 is the rounded value of $`h_g`$ at 30 s (8.33e-5 m in full,
  1.29e-4 m in ga). The comparison with the files cannot resolve deviations finer than 5e-5 m (4 to 6 tenths of $`h_g`$ at that
  time). The value of $`h_g`$ itself is checked by the inequalities against the analytical value and the recursion.
- $`h`$ keeps decreasing, so the period maximum stays at the initial 0.05 m and $`h_{\max} \ge h`$ holds trivially. The comparison
  with H9999 checks that the period-maximum summary file is written.
- The same-value set of E catches errors such as a set acting as an addition or with a wrong unit, but it would also pass if the
  set were ignored. The set of a different value catches a set that is ignored, acts as an addition, takes effect one step late,
  or is applied again at every step (each makes the difference at 60 s at least the increment of one step,
  $`K\Delta t`$ = 1.39e-6 m).
- The set of a different value in F catches a set that is not accepted, a replaced $`h_g`$ that the infiltration capacity does
  not use (an old $`F`$ kept), a set that takes effect one step late, or one applied again at every step. With the old $`F`$ the
  infiltration of the next step is off by 2.1e-7 m; a late set makes that infiltration look like 0; a set applied at every step
  makes $`h + h_g`$ at 60 s differ from $`\delta`$.
- bmi-tester was not installed in this environment, so the conformance test was skipped.

## Limitations

- Of the feature-dependent variables, only $`h_g`$, swe and sd are checked. Suspended sediment, solute concentration, ice
  thickness and lava thickness (the table in bmi/README.en.md) are not.
- Of the configurations that accept a set of $`h_g`$, the bucket and Green-Ampt are checked. The configuration without a vertical
  model (lateral only) and the halo exchange after a set combined with lateral flow are not checked. The set of a different value
  adds the same amount in every cell, so it does not catch a swapped row order (north–south) of the set either.
- $`\psi_f`$ = 1e-4 m in ga is chosen to make the suction term of the same order as $`K_{sv}`$ over 60 s, far smaller than the
  values for soil textures (0.05–0.32 m; [recommended values of the groundwater chapter](../../../docs/en/users_guide/gwflow.md#recommended-values-by-pattern)).
  The comparison with the recursion checks that the implementation computes the formula with $`F = h_g`$; it is not compared
  with the continuous Green-Ampt solution (the time course of infiltration). The infiltration of the first step,
  $`\psi_f\Delta\theta + K_{sv}\Delta t`$, is set by the regularization $`F_{\mathrm{eff}}`$ and depends on the time step.
- Snowmelt and rain–snow mixing are not exercised (at −5 °C all precipitation is snow and melt is 0). The models themselves are
  verified by the groundwater and snow cases in the [list of verification cases](../../README.en.md).
- Serial only (the shared library that Python loads is a serial build). MPI is checked by hand with the procedure in
  "How to run" below.
- Variables of nested grids are checked in [test/bmi_nest](../../bmi_nest/en/README.md), dam quantities in
  [test/bmi_dam](../../bmi_dam/en/README.md).

## How to run

```
./Run.sh            # serial only: builds bmi/, test_vars.py, static driver, bmi-tester if installed; about 1 minute or less
python3 Fig.py      # draw Figures 1 and 2 into figs/ (English: python3 Fig.py en, into en/figs/)
```

There is no Makefile in the case directory (Run.sh calls `make -s -C ../../bmi`). To run bmi-tester, install it with
`pip install bmi-tester bmipy 'pytest<8' 'gimli.units==0.3.*'`. There is no comparison with a reference; pass or fail is decided
by the checks of test_vars.py, the exit code of the static driver and the `cmp` in Run.sh. The test is not run in the per-push CI
(ci.yml); the nightly CI (the bmi job of nightly.yml) installs bmi-tester and runs `./Run.sh`.

There is no Run_MPI.sh. MPI is checked by hand: after `cd bmi && make clean && make MODE=mpi`, run
`mpirun -np N ../../bmi/test_encflow_bmi_mpi param_full.txt` in this directory and see that result_full/Log.txt agrees with the
serial Log. For the set of $`h_g`$ with Green-Ampt, run `mpirun -np N ../../bmi/test_encflow_bmi_mpi param_ga.txt set` (at 30 s it
sets $`h_g`$, swe and the other input variables to the same values) and see that result_ga/Log.txt agrees with the Log of the serial run
without set (Log_ga_noset.txt).

| File | Contents |
|---|---|
| `Run.sh` | Builds, tests and compares in one go |
| `param_none.txt`, `param_full.txt`, `param_ga.txt` | The three configurations |
| `Fig.py` | Figures 1 and 2 |
| `Log_full_noset.txt` | Log.txt of the first run of E (full without a set); used by the `cmp` in Run.sh |
| `Log_ga_noset.txt` | Log.txt of the first run of F (ga without a set); compared with the Log.txt of the third run of F |
| `result_none/` | Results of none. Log.txt, the output at t = 0 and the summary files (9998, 9999) are overwritten by the last run of D (closed without stepping) |
| `result_full/` | Results of the static-driver run (they overwrite the results of the Python runs) |
| `result_ga/` | Results of the third run of F (same-value set; its Log.txt equals that of the run without a set; the soil thickness Sd is also written) |
| `Screen_driver.log` | Screen output of the static driver (variable lists, grid information, checks) |
| `../../bmi/python/test_vars.py` | The body of the checks (A–F) |
| `../../bmi/test_bmi.f90` | Static driver `test_encflow_bmi` |
| `../../bmi/python/check_bmi.sh` | Runs bmi-tester |

## Related documents

- "Exposed variables", "When external inputs take effect" and "Feature-dependent variables" in [bmi/README.en.md](../../../bmi/README.en.md)
- [Groundwater](../../../docs/en/users_guide/gwflow.md) and the [groundwater models](../../../docs/en/users_guide/gwflow_models.md) (§2 bucket, §3 Green-Ampt)
- "Snowpack and snowmelt" in [Rainfall and meteorology](../../../docs/en/users_guide/forcing.md) and the [rainfall and meteorology models](../../../docs/en/users_guide/forcing_models.md) (§4 degree-day method)
- developer.md §76 (dynamic variable lists and get and set of feature-dependent state), §77 (set of the roughness coefficient)
- [test/bmi_nest](../../bmi_nest/en/README.md) (variables and grids of a nested system), [test/bmi_dam](../../bmi_dam/en/README.md) (dam quantities and external operation)

## References

[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24.
[^hock03]: Hock, R. (2003): Temperature index melt modelling in mountain areas. *J. Hydrol.*, 282, 104–115.
