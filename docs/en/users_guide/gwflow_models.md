# Groundwater models (supplement to the groundwater chapter)

> English mirror of docs/users_guide/gwflow_models.md. The Japanese file is the master copy.

[Back to the groundwater chapter](gwflow.md) | [Back to the user's guide index](../users_guide.md)

This page gives the equations, the basis of the default values and the
models referred to for each model of the [groundwater chapter](gwflow.md):
bucket, Green-Ampt, lateral flow, weathered bedrock layer, conduit
continuum layer, well pumping, frozen ground, streambed exchange and thin cutoff walls. The implementation is in
`src/m_gwflow*.f90` (one module per model); the design history is in
docs/handoff_gwflow_tani.md, docs/gwconduit_plan.md and developer.md §16,
§46, §64, §192 and §235.

**Contents**

1. [Common framework](#1-common-framework)
2. [Bucket model (f_gwvertical = 1)](#2-bucket-model-f_gwvertical--1)
3. [Green-Ampt (f_gwvertical = 2)](#3-green-ampt-f_gwvertical--2)
4. [Lateral flow (f_gwlateral = 1)](#4-lateral-flow-f_gwlateral--1)
5. [Weathered bedrock layer (f_gwlayer2 = 1)](#5-weathered-bedrock-layer-f_gwlayer2--1)
6. [Conduit continuum layer (f_gwconduit = 1)](#6-conduit-continuum-layer-f_gwconduit--1)
7. [Well pumping (f_gwpump = 1)](#7-well-pumping-f_gwpump--1)
8. [Infiltration suppression by frozen ground (f_gwfrost = 1)](#8-infiltration-suppression-by-frozen-ground-f_gwfrost--1)
9. [Streambed exchange (f_gwbed = 1, 2)](#9-streambed-exchange-f_gwbed--1-2)
10. [Thin cutoff wall (f_gwwall = 1)](#10-thin-cutoff-wall-f_gwwall--1)
11. [Parameters and the basis of their defaults](#11-parameters-and-the-basis-of-their-defaults)
12. [Verification cases](#12-verification-cases)
13. [Changes that altered results (for comparing with earlier versions)](#13-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. Common framework

**State variables.** The storages $`h_g`$ (soil layer), $`h_{g2}`$
(weathered bedrock layer) and $`h_{gc}`$ (conduit layer) are all **column
depths**, the water volume divided by the cell area. The saturated
thickness of the soil layer is $`h_g/s_y`$ and its capacity $`s_d\,s_y`$
($`s_d`$ = soil depth `sd`, $`s_y`$ = specific yield `sy0`, both owned
by the [geographic information](geoinfo.md)); the excess over the capacity
exfiltrates to the surface water $`h`$.

**Update interval.** With `dt_gwflow` the models are evaluated every
$`n = \mathrm{NINT}(\texttt{dt\_gwflow}/\Delta t)`$ steps with the effective
time step $`\Delta t_s = n\Delta t`$ (the rates are consistent with the
thinning; a value below $`\Delta t/2`$, for which $`n`$ would be 0, stops the run, and 0 or less means every
step). The order of execution is frost → vertical → lateral of layer 1
→ layer 2 → conduit layer → pumping (figure 1), and this order is the coupling
specification. The stability conditions of the explicit schemes (§4, §6) depend on $`\Delta t_s`$, so the more
the updates are thinned, the more easily the limits are exceeded.

![Order of the groundwater computation and the water passed between storages](../../figs/gwflow_models_order_en.svg)

**Figure 1:** Order of the groundwater computation and the water passed between storages (schematic). (a) Place within one step: groundwater is computed after the surface flow (including structures and pumping stations) and dam_gw, the forcing of the groundwater head to the lake level, and before the sharp-interface two-layer salt model, water quality and evapotranspiration. (b) Stages of one groundwater update (every $`\Delta t_s`$): they run in the order ①–⑥, and the stages of unused models are skipped. Rows are storages and arrows show the direction of the water each stage moves (not its amount).

**Position.** It is a shallow-groundwater model for runoff analysis. The
design lets Tani's mechanism[^tani97] emerge from "a generic vertical
model plus a generic lateral model": the distribution of the soil
depth $`s_d(x)`$ sets the vertical arrival time $`T_v = s_d\,n_e/K_s`$,
and places with a thin soil saturate first and govern the timing of the
runoff response. A uniform thickness gives lateral-flow control
(TOPMODEL-like), a sharply thinning one gives vertical-infiltration control
(Tani type; [test/gwtani](../../../test/gwtani/en/README.md) checks this with a
scenario on a steep slope).

## 2. Bucket model (f_gwvertical = 1)

```math
\Delta h_g = \min\!\left(K\,\Delta t_s,\ h,\ c - h_g\right)
```

The simplest model: a constant capacity $`K`$ (`gw_infil_mmh`) moves surface
water into a storage of capacity $`c`$ (`gw_capacity`). The default
$`K`$ = 10 mm/h is the saturated conductivity of sandy loam
([recommended values of the chapter](gwflow.md#recommended-values-by-pattern)) and $`c`$ = 0.2 m equals a 1 m soil times a specific yield of 0.2, the
default capacity of the Green-Ampt model (switching models does not change
the storage). Because the capacity is given directly by `gw_capacity`, the
bucket cannot be combined with the lateral flow or the second layer, which
use the soil depth.

## 3. Green-Ampt (f_gwvertical = 2)

Piston infiltration after Green & Ampt[^green11]; the suction of the
capillary pressure head $`\psi_f`$ at the wetting front and the moisture
deficit $`\Delta\theta`$ raise the infiltration capacity.

```math
f_v = K_{sv}\left(1 + \frac{\psi_f\,\Delta\theta}{F_{\text{eff}}}\right),
\qquad
F_{\text{eff}} = \max(F,\ K_{sv}\Delta t_s),
\qquad
\Delta h_g = \min\!\left(f_v\Delta t_s,\ h,\ s_d\Delta\theta - h_g\right)
```

$`\Delta\theta = s_y`$, and the cumulative infiltration $`F`$ is identified
with the **current storage** $`h_g`$ (a Green-Ampt variant whose capacity
recovers when the lateral flow drains the layer; a design choice that
needs no private state, so a restart closes with $`h_g`$ alone). The
divergence at $`F \to 0`$ is regularised by $`F_{\text{eff}}`$. Because of this regularisation, a dry cell whose
storage is less than $`K_{sv}\Delta t_s`$ takes in, in one update, up to $`\psi_f\Delta\theta`$ of water on top of
$`K_{sv}\Delta t_s`$ (when there is enough ponded water; 22 mm for a sandy loam with $`\psi_f`$ = 0.11 m and
$`\Delta\theta`$ = 0.2; independent of $`\Delta t_s`$). `gw_psif` = 0
(default) degenerates to the constant capacity $`K_{sv}`$. $`K_{sv}`$ and
$`\psi_f`$ can be given as maps by land use; cells with $`K_{sv} = 0`$ are
impervious (pavement). In channel cells with a channel width and in cells with a
building porosity (fn_gv), the surface water covers only part of the cell, and
1 m of infiltrated surface depth raises the subsurface storage (per cell area)
by less than 1 m. The third bound $`s_d\Delta\theta - h_g`$ is therefore
converted to a surface depth before the comparison, so that the subsurface
storage fills exactly to its capacity
([overall configuration in the chapter](gwflow.md#overall-configuration-list_gwflow);
the bound of the bucket model is the same).

![Green-Ampt infiltration capacity and the head of the conduit layer](../../figs/gwflow_models_en.svg)

**Figure 2:** (a) Green-Ampt infiltration capacity $`f_v`$ against the cumulative infiltration $`F`$ (= the storage $`h_g`$), with $`K_s`$ and $`\psi_f`$ by soil texture and $`\Delta\theta`$ = 0.2. The suction makes it large while $`F`$ is small, and it approaches $`K_{sv}`$ as $`F`$ grows. (b) Head of the conduit layer against its storage, the piecewise line of §6 (default $`c`$, $`s_y`$ and $`s_{slot}`$). Beyond a full conduit it rises 50 times more steeply.

**Basis of the defaults.** $`K_{sv}`$ = 10 mm/h rounds the sandy-loam value
(10.9 mm/h) of the Green-Ampt parameters by soil texture of Rawls et
al.[^rawls83]; it is smaller than the infiltration capacity of Japanese
forest soils (often above 100 mm/h; our own guide), on the side that does not
over-estimate the infiltration loss of floods. The $`K_s`$, $`\psi_f`$ and
effective porosity by texture are in the
[recommended values of the chapter](gwflow.md#recommended-values-by-pattern).
The default soil depth of 1 m is the thin soil of forested slopes
(0.5–1 m)[^tani97] and the customary value of distributed models.

## 4. Lateral flow (f_gwlateral = 1)

Darcy flow of the saturated zone, solved with eight-neighbour differences
of the total head $`H`$ (conservative form of the nonlinear Boussinesq
equation[^boussinesq04]).

```math
h_{gw} = \frac{h_g}{s_y},
\qquad
H = (z - s_d) + h_{gw}\ [+\,h\ \text{(saturated cells only)}],
\qquad
q_k = K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k
```

$`h_e`$ is the saturated thickness at the interface, the two-cell mean
capped by the thickness of the upstream (higher-head) cell. The
state-dependent diffusivity $`K_{sh}h_{gw}`$ has the same functional form as
the lateral flow of RRI[^sayama12], and the saturated thickness cannot
exceed the soil depth $`s_d`$ by the structure of the split model. The
ponded water $`h`$ of an unsaturated cell drives the vertical infiltration,
not the lateral flow, so it is added to the head only in saturated cells.
Because of this switch, where a full cell and a slightly short cell sit side
by side under ponded water, their heads differ by about the depth $`h`$ of
the ponded water. When a full cell loses water to the lateral flow faster
than the infiltration capacity $`f_v`$ (§3), the full cell drops below full,
its neighbour fills and seeps, and neighbouring cells become full in turn
every step in a numerical oscillation (a rough guide is
$`K_{sh}\,s_d\,h/\Delta x^2 > f_v`$; our own estimate from the flow through
one edge). Runs that combine the lateral flow with Green-Ampt (§3) therefore
refill a cell that was full with ponded water at the start of the step and
falls below its capacity through the lateral flow: the shortfall is taken
from the ponded water in the same step (all of the ponded water if it is not
enough). The refilled water counts as infiltration and carries water-quality
mass as infiltration does. This is our own treatment, which regards the
ponded water above a full soil layer as connected to the groundwater and
does not limit it by the infiltration capacity (the Green-Ampt capacity is
the speed at which a wetting front advances into dry soil, not the speed at
which a shortfall of a full soil layer is filled). Cells whose vertical flow
is limited by another value (channel cells with streambed exchange §9, cells
whose infiltration is reduced by frozen ground §8, cells with
$`K_{sv}`$ = 0) and channel cells with a σ cross section are not refilled, so
the oscillation can remain there. Where it oscillates, the same water goes
back and forth between the ponded water and the soil layer, and the
cumulative infiltration and seepage come out large (the total water and
mass are conserved). A cell that is not refilled but is surrounded by
refilled cells goes back and forth especially strongly, because its
neighbours stay full and the head difference $`h`$ acts on it every step
(in a trial run with a one-cell-wide strip of $`K_{sv}`$ = 0 under ponded
water, the cumulative seepage over 30 min is 30 times that of the run
without the strip; developer.md §198).
The passage widths $`L_k`$ and distances $`\Delta s_k`$ are the same
eight-direction shares as the ENC core ([ENC grid](encgrid.md) §2;
`gw_diagratio`), which lets converging flow along diagonal valleys be
represented.

**Boundaries.** There is no exchange with the outside of the domain (outside the mask) or with the sea cells of
the sea mask (fn_sw) (a no-flux boundary; the storage of sea cells is not updated). The
exchange driven by the head difference between the aquifer and the sea is
the job of f_salt_gw=1 of the [sharp-interface two-layer salt model](salt.md);
lateral flow alone produces no groundwater discharge to the sea. Cells with a given water level
([boundary conditions](boundary.md)) get no special treatment, but their surface level is held, so while
saturated they act as a boundary with a fixed $`H = z + h`$. Groundwater they receive seeps to the surface and
leaves the system (because the surface level is held), and what they give to their neighbours is made up by the
vertical infiltration of the next update (the refill is limited by the infiltration capacity). Forcing the
groundwater head to the lake level, dam_gw
([structures](structure.md#forcing-the-groundwater-head-to-the-lake-level-dam_gw)), is a separate path that sets
the storage of the lake cells to the value given by the lake level.

**Stability.** Being explicit, two limits are checked and printed at initialisation. Both are evaluated once, on
the initial topography (they are not checked again when landform change alters the slopes). The first is the
diffusion condition: the structural bound $`h_{gw} \le s_d`$ gives

```math
\Delta t_s \le \frac{s_y\,\Delta x\,\Delta y}{2\,K_{sh}\,\max(s_d)\sum_k L_k/\Delta s_k}
```

and the run stops when it is exceeded. The second is the advection condition due to the slope of the head
bottom $`z_b = z - s_d`$. The part of the edge flux due to the difference of the bottoms,
$`K_{sh}\,h_e\,S_k\,L_k`$ ($`S_k = (z_{b,c} - z_{b,n})/\Delta s_k`$), flows out in proportion to the upstream
saturated thickness, so the condition that the edges going downhill do not together empty the storage of a cell
in one update is

```math
\Delta t_s \le \frac{s_y\,\Delta x\,\Delta y}{K_{sh}\,\max_{cell}\sum_k L_k\,\max(0,\,S_k)}
```

(the passage widths are those after the transfer of blocked diagonal shares). Exceeding this one does not stop the
run; a warning is printed.

![The two stability conditions of the lateral flow](../../figs/gwflow_models_dtlimit_en.svg)

**Figure 3:** The two stability conditions of the lateral flow (a schematic and a graph drawn from the formulas). (a) The head difference of an edge flux splits into a part from the difference of the saturated thickness (diffusive) and a part from the slope of the head bottom (advective). The slope part moves water downhill even at equal thickness. (b) Upper limit of $`\Delta t_s`$ with the defaults ($`K_{sh}`$ = 1e-4 m/s, $`s_y`$ = 0.2, $`s_d`$ = 1 m, `gw_diagratio` = 1/3, square cells) against a uniform slope $`S`$ along a grid axis. The diffusive limit does not depend on the slope, and the advective limit is inversely proportional to $`S`$. The two cross at $`S = 2\,s_d(4 - 2d)/\Delta x`$; on steeper slopes the advective limit is the smaller one (from gentler slopes on coarser grids).

**Excess-outflow reduction.** The edge flux is capped at the amount that leaves the regularisation thickness
`gw_eps` in the upstream cell. The cap is per edge; the sum of the edges leaving a cell is not limited. Beyond the
advection condition, the flow of cells on steep slopes is held back, and a cell that drains through several edges
can get a negative $`h_g`$. A negative $`h_g`$ is not counted in S_grnd, so S_total appears to increase by that
amount (developer.md §192.5, in Japanese; shown by configuration 5 of
[test/gwlateral](../../../test/gwlateral/en/README.md)).

**Conductance along walls.** In the interior the eight-direction shares
add up to isotropic diffusion (diffusivity $`K_{sh}h_{gw}/s_y`$) whatever
the value of `gw_diagratio` ([test/gwlateral](../../../test/gwlateral/en/README.md)
checks this with the spreading of a Gaussian mound). A cell next to the
domain edge, an outside cell or a sea cell has no outward diagonal links,
so on its own its conductance along the wall is $`1 - d/2`$ times the interior value
(0.83 times with the default $`d`$ = `gw_diagratio` = 1/3), and a strip
one cell wide with walls on both sides gets $`1 - d`$ times (0.67 times).
The shallow water solver moves the blocked diagonal shares to the axis
directions (`f_opening_dynamic`). The lateral flow makes the same transfer
by default (`f_gw_opening = 1`; 0 = no transfer): the passage width of the
blocked diagonals crossing the same interface is added to the axis edge (at
each end cell of the edge, count how many of the two diagonals crossing the
interface are blocked, and add the mean number of diagonals). The rule is the same as for the shallow water flow
(figure 2 (a) of [passage widths of the edges](passage_width.md#41-rule); the numbers in the figure are for the
shallow-water default $`p_d`$ = 0.586, and with the lateral-flow default $`d`$ = 1/3 one transferred diagonal
adds $`\Delta/6`$). The
conductance along walls then equals the interior value, and in a strip one
cell wide the axis edges get the full cell width. Only outside and sea
cells block (a dry cell does not cause a transfer), and the lateral flow in
layer 2 (also without lateral flow in the soil layer) and the flux of the
subsurface saltwater zone of the sharp-interface two-layer model use the
same widths. Without the transfer, in a valley aquifer cut to one or two
cells wide by an outside mask along the ridges, the groundwater flow down
the valley comes out smaller (developer.md §16.6; differences from earlier
versions in §13).

**Basis of the default.** $`K_{sh}`$ = 360 mm/h (1e-4 m/s) is about 30 times the $`K_s`$ of a sandy-loam
matrix (10.9 mm/h[^rawls83]). The effective lateral conductivity of hillslopes including macropore and pipe flow
can be one to two orders larger than the matrix (a review of flow in macropores[^beven82]; on forested hillslopes,
water movement in the soil much faster than expected from the conductivity of the matrix has been
measured[^mosley79]). The value itself is our own guide chosen from this range, and it is a quantity to calibrate
against the recession of baseflow in dry periods (§11).

**Use for aquifers.** In an aquifer of sand or gravel, $`K_{sh}`$ is the hydraulic conductivity of the aquifer, $`s_y`$ its
specific yield, and $`s_d`$ the thickness from the ground surface to the bottom of the aquifer. Unlike the effective value of
the soil on hillslopes, a value measured by a pumping test, for example, can be given as it is. In three tests in aquifers of
sand and gravel in the United States, $`K_{sh}`$ is 1700 to 9800 mm/h (5 to 27 times the default) and $`s_y`$ 0.2 to 0.3
([examples/pumping_test](../../../examples/pumping_test/en/README.md)).

## 5. Weathered bedrock layer (f_gwlayer2 = 1)

A second layer of thickness $`d_2`$ and specific yield $`s_{y2}`$ under the
soil provides the slowly receding baseflow and the long residence time.

```math
\Delta h_{g2} = \min\!\left(K_{v2}\Delta t_s,\ h_g,\ d_2 s_{y2} - h_{g2}\right),
\qquad
H_2 = (z - s_d - d_2) + \frac{h_{g2}}{s_{y2}}
```

The infiltration from layer 1 to 2 has the constant capacity $`K_{v2}`$
(`gw2_infil_mmh`); the lateral flow in layer 2 calls the kernel of §4 with
the layer-2 coefficients (`gw2_ksh_mmh`; 0 means capacity only), without
the coupling to the ponded water (the eight-direction partitioning and the
transfer of blocked diagonal shares are shared with §4 and, even without
lateral flow in the soil layer, follow the geometry items of
`&list_gwflow_lateral`, or the defaults when it is absent). Infiltration from layer 1 and the exchange with the
conduit layer are limited to the free capacity, so layer 2 exceeds its capacity only through lateral inflow; that
excess returns to layer 1 and, if layer 1 then overflows too, exfiltrates to the surface, in a chain within one
step. There is no exchange with the outside of the domain or with sea cells. By default (`gw2_ksh_mmh` = 0), layer 2
only receives infiltration; water leaves it only by well pumping (`gwp_layer` = 2; §7) and by the exchange with
the conduit layer (`gwc_leak_layer` = 2; §6). With lateral flow, the two stability conditions of §4 are checked
with the layer-2 coefficients ($`K_{sh}`$ = `gw2_ksh_mmh`, $`s_y`$ = $`s_{y2}`$, thickness of the diffusion
condition = $`d_2`$). A restart from a saved state overwrites $`h_{g2}`$ with the saved value (`gw2_sat0` is not
used, and the consistency with the capacity is not checked when `gw2_depth` or `gw2_sy` are changed).

**Basis of the defaults.** Observations of the weathered zone of granitic
headwaters[^kosugi06][^katsura08]: a few metres thick, an effective
porosity of a few percent, a saturated conductivity of 1e-8 to 1e-6 m/s.
The defaults $`d_2`$ = 3 m, $`s_{y2}`$ = 0.05 and $`K_{v2}`$ = 1 mm/h
(2.8e-7 m/s) are at the upper end of that range (the side that produces
baseflow). The initial saturation `gw2_sat0` is a calibration parameter
that sets the baseflow in event runs; long runs use spin-up → save →
restart as the initial state.

## 6. Conduit continuum layer (f_gwconduit = 1)

A sub-grid pipe network (sewers, fractured bedrock) is represented as an
**equivalent confined aquifer** with a cell-wise capacity $`c`$ (`gwc_cap`)
and eight-direction conductances. In the classification of karst and
bedrock hydraulics[^yoshimoto19] it merges the EPM (equivalent porous
medium) and the pipe-flow description (MODFLOW-CFP[^shoemaker08]), and the
pressurised flow after the pipe is full is the continuum version of the
Preissmann slot[^cunge64].

**Head (piecewise).**

```math
H = z_b + \frac{h_{gc}}{s_y}\ (h_{gc} \le c),
\qquad
H = z_b + \frac{c}{s_y} + \frac{h_{gc} - c}{s_{slot}}\ (h_{gc} > c)
```

$`z_b`$ is the invert elevation (`gwc_depth` or `fn_gwc_bot`), $`s_y`$ =
`gwc_sy` the storage coefficient when free (= capacity / pipe height) and
$`s_{slot}`$ = `gwc_slot_sy` the pseudo-slot storage coefficient when
surcharged; the smaller it is, the stiffer the pressure response.

**Lateral flux.**

```math
q_k = C_k\,f_e\,\sqrt{\frac{\lvert H_c - H_n\rvert}{\Delta s_k}}\ \mathrm{sign}(H_c - H_n)
\quad(\texttt{f\_gwc\_fluxlaw} = 2),
\qquad
C_k = \min(c_{nd,c},\,c_{nd,n})\,L_k
```

$`f_e`$ is the mean filling ratio $`\min(h_{gc}/c, 1)`$ capped by the upstream
value and $`c_{nd}`$ the conductance density (`gwc_cnd_m2s`: discharge per
unit width of a full pipe at unit hydraulic gradient). The square-root law
is the form of turbulent pipe flow (Manning / Darcy–Weisbach); it is the
continuum version of Mode 2 of MODFLOW-CFP, which switches from Darcy to
Darcy–Weisbach above a head-difference threshold. $`|\Delta H| <`$ `gwc_eps_h`
is linearised (figure 4 (a)). The linear law (`f_gwc_fluxlaw` = 1) is a Darcy-type option
for comparison.

**Surface exchange and outfalls.** The density $`N`$ (`gwc_inlet`, per m²)
of inlets, manholes or sinkholes is multiplied by the single-opening
formulas:

```math
q_{in} = N\,c_w\,h^{3/2}\ (\text{free}),
\qquad
q_{in} = N\,c_o\sqrt{2g\,\Delta H}\ (\text{full}),
\qquad
q_{out} = N\,c_o\sqrt{2g\,\Delta H}\ (\text{surcharged and } H > z + h)
```

Inflow and surcharge outflow are both limited to the amount that
equalises the heads, which prevents oscillation of the exchange term.
$`c_w`$ (`gwc_cw`, default 2.66 m^1.5/s) is the overflow coefficient $`(2/3)\,C_d\sqrt{2g}`$ ≈ 1.77 m^0.5/s
($`C_d`$ = 0.6) times an inlet perimeter ≈ 1.5 m, and $`c_o`$ (`gwc_co`, default 0.15 m²) is a discharge
coefficient 0.6 times an opening of 0.25 m² (the discharge coefficient is a standard value and the inlet size our
own guide; both are **empirical**).

![Flux law and surface exchange of the conduit layer](../../figs/gwflow_models_conduit_law_en.svg)

**Figure 4:** Flux law and surface exchange of the conduit layer (graphs drawn from the formulas). (a) Edge flux against the head difference ($`\Delta s_k`$ = 10 m, `gwc_eps_h` = 0.01 m). The two laws agree at unit gradient, and the gentler the gradient $`S`$, the more the square-root law carries ($`1/\sqrt{S}`$ times the linear law; in the linearised range, below a head difference of $`\varepsilon_h`$, the factor stays at $`\sqrt{\Delta s_k/\varepsilon_h}`$). (b) Surface exchange per inlet (default $`c_w`$ and $`c_o`$). The weir formula for inflow while not full and the orifice formula for inflow when full and for eruption are equal at about 0.25 m.

Outfalls (`fn_gwc_outfall`) are open pipe ends with the orifice formula $`q = c_a\sqrt{2g\,\Delta H}`$
($`c_a`$ = the map value $`C_d A`$) and discharge only while the conduit head is above the receiving head (flap
against backflow). An outfall is placed on a land cell with conduits (placing it on a sea cell or on a cell
without conduits stops the run), and its receiver is decided by its neighbours. If one of the eight neighbours is
a sea cell, the receiving head is the lowest water level (tide) of the neighbouring sea cells and the discharge
leaves the system. Otherwise the receiving head is the surface water level $`z + h`$ of the cell itself and the
discharge goes onto the surface (a land open outfall = the mouth of an adit or culvert). A land outfall opens only
while the conduit head exceeds $`z + h`$, so a conduit below the ground does not flow until it is
pressurized. For an outfall that opens to the surface, set the invert of its cell at the ground elevation with
`fn_gwc_bot` ([figure 3](gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit) (b)② of the chapter).
In both cases the
discharge of one update is capped at the amount that brings the conduit head down to the receiving head (on land,
an amount that allows for the rise of the surface level by the discharge).
The exchange with another layer goes from the higher to the lower head with the constant capacity
`gwc_leak_mmh`; its default 10 mm/h is the vertical conductivity of the soil around the pipe (= the Green-Ampt
default). The exchanged amount is capped by the storage of the giving side and the free capacity of the receiving
side, but there is no cap at the amount that equalises the heads (with a large capacity × $`\Delta t_s`$, one
exchange can swap which head is higher).

**Stability and sub-cycling.** The largest sensitivity of the lateral flux to the head difference is that of the
linearised branch, $`C_k\sqrt{1/(\Delta s_k\,\varepsilon_h)}`$, for the square-root law and $`C_k/\Delta s_k`$
for the linear law, and the sensitivity of the head to the storage is at most $`\max(1/s_y,\,1/s_{slot})`$, so

```math
\Delta t_s \le \frac{\Delta x\,\Delta y}{2\,\max_{cell}\left[\max\!\left(\dfrac{1}{s_y},\,\dfrac{1}{s_{slot}}\right)\sum_k C_k\,\phi_k\right]},
\qquad
\phi_k = \sqrt{\frac{1}{\Delta s_k\,\varepsilon_h}}\ (\sqrt{}\ \text{law}),
\quad
\phi_k = \frac{1}{\Delta s_k}\ (\text{linear law})
```

is evaluated at initialisation ($`s_y`$ and $`s_{slot}`$ are the values of each cell, $`C_k`$ the values of the
edges of the cell). Beyond it, only the lateral transfer is sub-cycled automatically
($`N = \lceil \Delta t_s/\Delta t_{\lim}\rceil`$; exceeding `gwc_nsubmax` stops the run), and the surface
exchange, the interlayer exchange and the outfalls run once per $`\Delta t_s`$. The bound is governed by the
pseudo-slot $`s_{slot}`$ (the speed of the pressure wave when surcharged).

**Conversion from pipe data.** Capacity, conductance and storage
coefficient are converted in pre-processing (never inside the run). For a
circular pipe (diameter $`D`$, roughness $`n`$):

```math
C = \frac{1}{n}A R^{2/3},\quad A = \frac{\pi D^2}{4},\quad R = \frac{D}{4};
\qquad
c_{nd} = C \times \frac{\text{pipes}}{\text{grid spacing}},
\quad
c = \frac{A \times \text{pipe length in the cell}}{\Delta x\,\Delta y},
\quad
s_y = \frac{c}{D}
```

The defaults $`c`$ = 0.01 m and $`z_b = z - 3`$ m are about those of an urban branch network (one pipe of
D = 0.4 m per 10 m cell gives $`c`$ ≈ 0.0126 m; cover 2–2.5 m; the conversion script of
[examples/sewer_hybrid](../../../examples/sewer_hybrid/en/README.md)). $`s_y`$ = 0.05 corresponds to a pipe
height $`c/s_y`$ = 0.2 m, larger than the value of a pipe of D = 0.4 m (0.031), so give $`s_y = c/D`$ when the
pipe data are known. $`s_{slot} = s_y/50`$ is a numerical setting: the smaller it is, the stiffer the pressure
response after the pipe is full and the more sub-cycles the lateral transfer needs (our own guide).

**Conveyance of a network spread over an area.** The conversion $`c_{nd} = C \times`$ pipes / grid spacing above is
for a network spread over an area. With the linear law, the axial and diagonal edges together carry $`c_{nd}\,\Delta`$
per cell width at unit gradient (whatever the direction of the gradient). With the square-root law, the gradient of
the diagonal edges acts inside the square root, so the areal discharge for a uniform gradient $`G`$ is 1.08 times
(along a diagonal) to 1.13 times (17° from a grid axis) the nominal $`c_{nd}\sqrt{G}`$ (with the default
`gwc_diagratio`; 1.11 times along a grid axis; our own computation).

**A pipe laid as a one-cell-wide line.** For a pipe laid as a one-cell-wide line, such as a
trunk, the flow along the line passes only through the axial edge (passing width
$`(1-d)\Delta`$; $`0.414\Delta`$ with the default `gwc_diagratio`), and the diagonal edges take
the smaller conductance density of the two cells (the min rule). To make the line carry the
full-pipe conveyance $`C`$ itself, give the cells of the line the conductance density
$`c_{nd} = C/((1-d)\Delta)`$ (given as $`C/\Delta`$, the line has 0.41 times its capacity;
confirmed with a steady full-pipe flow). An example of the conversion is gen_data.py of
[examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md). The trunk of
[examples/sewer_hybrid](../../../examples/sewer_hybrid/en/README.md) is given as $`C/\Delta`$, so the trunk in the
model carries 0.41 times its nominal capacity (developer.md §125, in Japanese).

![A pipe laid as a one-cell-wide line](../../figs/gwflow_models_linepipe_en.svg)

**Figure 5:** A pipe laid as a one-cell-wide line (schematic). (a) A line along a grid axis: the flow along the line passes only through the axial edges (passing width $`(1-d)\Delta`$). (b) A diagonal line: it passes only through the diagonal edges (passing width $`d\Delta/\sqrt{2}`$). With the default `gwc_diagratio` both are $`0.414\Delta`$. Edges leaving the line take the smaller conductance density (the min rule), and the conduit layer has no transfer of blocked diagonal shares. (c) Flow the line carries (full, steady): $`C`$ with $`c_{nd} = C/(0.414\Delta)`$, and $`0.414\,C`$ with $`C/\Delta`$.

## 7. Well pumping (f_gwpump = 1)

**Water level around a pumped well (in general).** When a well keeps pumping at a constant rate $`Q`$, the shape of the
water level near the well becomes nearly fixed and changes with the logarithm of the distance from the well. In an
unconfined aquifer with horizontal flow, the water level $`h`$ measured from the bottom of the aquifer is related at two
distances $`r_1`$ and $`r_2`$ as follows (formula of Thiem)[^wenzel42]. $`K`$ is the hydraulic conductivity.

```math
h(r_2)^2 - h(r_1)^2 = \frac{Q}{\pi K}\,\ln\frac{r_2}{r_1}
```

How the drawdown spreads outwards with time is described by the solution of Theis[^theis35]. Real wells depart from these
formulas for the following three reasons.

- **Water that drains late**: the sand above the lowered water table does not lose all its water at once. A calculation in
  which the share given by the specific yield drains at once gives too small a drawdown. In a test in an aquifer of sand and
  gravel, the difference from the measured drawdown stands out from 1 to 1000 minutes after the start of pumping[^moench01].
- **Wells that reach only part of the aquifer**: when a well does not reach the bottom of the aquifer, water converges on it
  from above and below as well, and the drawdown near it becomes larger. The effect is said to reach up to 2 times the
  thickness of the aquifer when the conductivity is the same horizontally and vertically, and up to 8 times when the
  horizontal one is 16 times as large[^jacob63].
- **Well loss**: the head lost where the water passes the disturbed soil around the well and the screen in its
  wall[^konikow09]. The water level inside the well is lower than just outside it by that amount.

**Water level of a well in a gridded calculation (in general).** In a calculation that places a well in one cell of a grid,
the water level of that cell is not the level inside the well. It corresponds to the level in a well of a radius $`r_o`$ set
by the grid spacing. For a square grid that exchanges water with the four neighbouring cells, $`r_o`$ is about 0.2 times the
grid spacing[^konikow09]. Since $`r_o`$ is usually much larger than the radius $`r_w`$ of the real well, the level in the real
pumped well is lower than that of the cell.

**Pumping in ENCflow.** The demand $`Q_n(t)`$ of well $`n`$ is shared equally among its $`N_n`$ cells
and capped by the storage of each cell (no redistribution: a dry well is
supply-limited).

```math
\Delta h_g = -\min\!\left(\frac{Q_n\,\Delta t_s}{N_n\,\Delta x\,\Delta y},\ h_g\right)
```

The equal sharing, the cap and the absence of redistribution are our own simplification, not a formula from the
literature: they keep the computation local to each cell (the shortfall of a dry cell is not taken over by other
cells) and stable for any time step. The drawdown around a well at scales smaller than a cell and the well loss are
not represented; pumping lowers the cell-average groundwater level.

The demand $`Q_n(t)`$ is a constant or a time series (linear interpolation between points, the end values outside
the range). Wells with `gwp_layer` = 2 draw from the storage $`h_{g2}`$ of the weathered bedrock layer with the
same formula. With the [fresh/salt two-layer model](salt.md) fresh water is pumped first
(shallow-screen approximation) and the shortfall comes from the salt
layer. With water quality, wells drawing from layer 1 carry the same fraction of the substances as of the water
(at the concentration of the groundwater of the cell; capped at `wq_csat` when it is given;
[water-quality supplement](wq_models.md) §4).

**Water level of the well cell in ENCflow.** The lateral flow (§4) exchanges water with the eight neighbouring cells. For
square cells, the passage width ÷ distance is $`1 - d`$ along the grid axes and $`d/2`$ along the diagonals
($`d`$ = `gw_diagratio`). If the levels of the neighbouring cells lie on the formula of Thiem and the total flow into the
well cell equals $`Q`$, the radius $`r_o`$ to which the level of the well cell corresponds is given by the following formula
(our own derivation).

```math
\ln\frac{\Delta x}{r_o} = \frac{2\pi - d\ln 2}{4 - 2d}
```

With $`d`$ = 0 (only the four along the axes), $`r_o`$ = 0.21 $`\Delta x`$, which agrees with the value of the literature
above. With the default $`d`$ = 1/3, $`r_o`$ = 0.163 $`\Delta x`$. The values found from calculated results were 0.163 to
0.165 $`\Delta x`$ for cells of 5 to 40 m, and 0.173 $`\Delta x`$ for 80 m
([examples/pumping_test](../../../examples/pumping_test/en/README.md#grid-spacing)).

With this radius, the level $`h_w`$ in the real well (radius $`r_w`$) follows from the level $`h_c`$ of the well cell. Both
are measured from the bottom of the aquifer.

```math
h_w^2 = h_c^2 - \frac{Q}{\pi K_{sh}}\,\ln\frac{r_o}{r_w}
```

When the right-hand side is negative, the real well cannot pump that rate even if the well cell does not run dry in the
calculation. The formula holds for a well placed in a single cell that reaches the bottom of the aquifer and has no well loss,
once the shape of the water level around it is nearly fixed.

**How to use it.** For pumping from an aquifer, give $`K_{sh}`$, $`s_y`$ and $`s_d`$ the values of the aquifer (§4). To look at
the first hours to days of pumping, use a smaller $`s_y`$, because of the water that drains late
([choosing K and Sy](../../../examples/pumping_test/en/README.md#choosing-k-and-sy)). Check with the level in the real well,
found by the formula above, whether it can pump the planned amount. The level of the well cell changes with $`\Delta x`$, so do
not read it as the level in the well. To look at the changes up to about a day after the start of pumping, make $`\Delta x`$ a
quarter of the distance of interest or smaller (in the [grid study](../../../examples/pumping_test/en/README.md#grid-spacing) of
the example, the drawdown at 80 m with $`\Delta x`$ = 20 m is within 7 % of the theory from 3 hours on).

**Limits.** The water that drains late, the vertical flow around a well that reaches only part of the aquifer, and the well
loss are not represented. Compared with three pumping tests in unconfined aquifers of sand and gravel
([examples/pumping_test](../../../examples/pumping_test/en/README.md)), the drawdown at the end of pumping (after 2 to 18 days) is
0.82 to 1.08 times the measured one at half the thickness of the saturated zone or more from the well ($`K_{sh}`$ and $`s_y`$ from the
same tests; without the 2 farthest wells, where the drawdown is less than 5 cm). At first the drawdown is
too small (0.08 to 0.80 times on average from 3 to 6 hours, 0.68 to 0.94 times from 1 to 2 days), and after the pump is stopped
the level recovers more slowly than measured. The balance of the
amount pumped is checked by [test/pump](../../../test/pump/en/README.md) (total storage within 13 digits of the analytical value,
demand = abstraction).

## 8. Infiltration suppression by frozen ground (f_gwfrost = 1)

A freezing index $`FI`$ (°C·day) is accumulated per cell from the air
temperature $`T_a`$ and multiplies the vertical infiltration capacity by
a reduction factor.

```math
\frac{dFI}{dt} = \begin{cases}(T_f - T_a)\,e^{-w/w_0} & (T_a < T_f)\\ -c_t\,(T_a - T_f)\,e^{-w/w_0} & (T_a \ge T_f)\end{cases},
\quad FI \ge 0,
\qquad
f_{ac} = \max\!\left(f_{\min},\ 1 - \frac{FI}{FI_{full}}\right)
```

$`T_f`$ = `fro_tf`, $`c_t`$ = `fro_ct` (thaw efficiency), $`w`$ is the snow
water equivalent with $`w_0`$ = `fro_swe0` the e-folding of the snow
insulation (0: none; a positive value needs the snow computation `fn_snow`, and the run stops without it) and
`fro_fimax` the cap (a positive value must be at least $`FI_{full}`$; a smaller one stops the run). The reduction
factor reaches its lower bound $`f_{\min}`$ at $`FI = FI_{full}(1 - f_{\min})`$. A restart from a saved state
recomputes the reduction factor from the saved $`FI`$. It is the simplest degree-day
model: ground temperature, frost depth and unfrozen water are not solved.
The freezing index (the accumulated degree-days below freezing) is an index used in frozen-ground
engineering[^andersland04], but subtracting the thaw degree-days multiplied by the thaw efficiency $`c_t`$, the
linear reduction $`1 - FI/FI_{full}`$ of the infiltration capacity and the form $`e^{-w/w_0}`$ of the snow
insulation are our own simplification, not forms fitted to observations (the reduction is linear so that the
freezing index $`FI_{full}`$ at which infiltration stops is explicit and the behaviour is easy to read).
**Basis of the default $`FI_{full}`$ = 20 °C·day**: the Stefan
equation[^andersland04] gives a frost depth ≈ $`0.06\sqrt{FI}`$ m for a soil
with a water content of about 0.3, i.e. about 0.27 m at $`FI`$ = 20. Freezing of a soil with a high water content
greatly reduces infiltration[^zhao99], so we take infiltration to nearly stop when the top 20–30 cm are frozen
(the mapping from frost depth to the reduction of infiltration is our own guide). Verification: [test/frost](../../../test/frost/en/README.md)
(all 14 digits of the analytical value of the linear reduction).

## 9. Streambed exchange (f_gwbed = 1, 2)

The standard representation of river-aquifer exchange is Darcy flow through
a streambed conductance set by the conductivity $`K_b`$ and thickness $`M`$
of the bed layer. The RIV package of MODFLOW[^harbaugh05] uses
$`Q = C\,(h_{riv} - h_{aq})`$ with $`C = K_b W L / M`$, and caps it at
$`Q = C\,(h_{riv} - z_{bot})`$ once the aquifer head drops below the bed
bottom. Since every quantity in ENCflow is a column quantity, quantities per unit area are given on the channel-mask
cells, in one of two forms.

**Limit form (f_gwbed = 1).** An exchange
limit per unit area $`k_{bed}`$ (m/s) is given on the channel-mask cells in
place of $`C`$, in the same form as the interlayer exchange of the conduit
layer (§6): the direction follows the head difference and the discharge is
capped (**an original simplification**: a Darcy form proportional to
$`\Delta h / M`$ is not adopted in this form, because it needs the extra input $`M`$ and
a guard against $`M \to 0`$; the Darcy form is the leakance form below).

```math
\text{vertical (channel cells)}:\quad f_v = \min\!\left(k_{bed}\,\Delta t_s,\ h,\ c - h_g\right),
\qquad
\text{lateral (channel / non-channel edges)}:\quad |q_k| \le k_{bed}\, L_k\, h_e
```

The vertical part replaces the infiltration capacity $`K`$ / $`K_{sv}`$ of
§2 and §3 by $`k_{bed}`$ on channel cells (the frozen-ground factor also applies; with Green-Ampt the suction term
remains and the cap is $`k_{bed}(1 + \psi_f\Delta\theta/F_{\text{eff}})\,\Delta t_s`$; to drop the suction on
channel cells, give a map `fn_gw_psif` with $`\psi_f`$ = 0 on them); the lateral part limits the edge
discharge $`q_k`$ of §4 in both directions by the product of the
channel-side $`k_{bed}`$ and the interface area (passage width $`L_k`$ x
interface saturated thickness $`h_e`$). While the groundwater head is below
the capacity the exchange is one-way vertical infiltration (the RIV cap, a
river perched above the aquifer); when the surrounding groundwater is high,
lateral inflow saturates the channel cell and exfiltrates to the surface
(gaining river) at a rate throttled by $`k_{bed}`$. Edges between channel
cells are aquifer continuity and are not capped. Only fluxes are reduced,
so the stability condition of §4 is unchanged.

On the losing side, water flowing from a channel cell into the banks is taken from the groundwater of the channel cell
(the continuity equation of §4), and the refill from the surface water at the next step's vertical infiltration is
capped at the infiltration capacity ($`k_{bed}`$; with Green-Ampt, plus the suction part) x the plan area of the
cell. This acts in series with the lateral cap through the face of the bank,
so the volume entering the banks depends on the grid and is asymmetric between entering and returning (for a
one-cell-wide channel the ratio of the refill cap to the lateral cap is about $`\Delta x / (2.3\,h_e)`$, with banks on
both sides, a square grid and the default allocation). With f_gwbed = 0 the refill is capped in the same way at
$`K_{sv}`$ x the plan area of the cell.

**Leakance form (f_gwbed = 2).** As a column version of the RIV conductance, the hydraulic conductivity of the bed
layer $`K_b`$ (gwbed_k_mmh) and the leakance $`\lambda = K_b/M`$ (1/s; input in 1/day) are given (following policy 12,
the $`\lambda`$ used in the computation is given directly; $`M = K_b/\lambda`$ is used only for the connection
criterion).

```math
\text{lateral (channel / non-channel edges)}:\quad
q_k = \frac{\lambda\, d_\perp}{\lambda\, d_\perp + K_{sh}}\;K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k
```

The resistance of the edge is the aquifer $`\Delta s_k/K_{sh}`$ and the bank layer $`1/\lambda`$ in series.
$`d_\perp`$ is the grid spacing normal to the interface: $`\Delta s_k`$ for axial links and $`\Delta s_k/\sqrt{2}`$
for diagonal links. With the 8-direction allocation, the passage widths of the links crossing an interface add up to
more than the length of the interface (1.14 times on a square grid with $`d`$ = 1/3), so allocating the resistance of
the bank layer by the $`\Delta s_k`$ of each link would make the conductance 14 % too large in the limit where the
resistance dominates. Allocating it by $`d_\perp`$ applies the same factor to every link crossing the interface on a
square grid, and the conductance between the centre of the channel cell and the centre of the first bank cell becomes
$`K_{sh}\,b/(\Delta + a)`$, $`a = K_{sh}/\lambda`$ (**an original allocation**). $`a`$ has the same meaning as the
streambank leakance of Hall & Moench (1972)[^hall72] (the resistance of the bank expressed as a length of aquifer).
For rectangular cells ($`\Delta x \ne \Delta y`$), $`d_\perp`$ of the diagonal links is an approximation. The fluxes
$`q_s`$ and $`q_b`$ of the salt zone of the [fresh and salt water layers](salt.md) are multiplied by the same factor
(keeping the ratio of total and salt).

```math
\text{vertical (channel cells)}:\quad
f_v =
\begin{cases}
\min\left(h,\ c - h_g\right) & (d \le M:\ \text{connected river})\\[2pt]
\min\left((K_b + \lambda h)\,\Delta t_s,\ h,\ c - h_g\right) & (d > M:\ \text{disconnected river})
\end{cases}
\qquad d = \frac{c - h_g}{s_y}
```

$`d`$ is the depth of the water table of the channel cell below the bed. The equation of the disconnected river is the
column version of the RIV cap $`Q = C(h_{riv} - z_{bot})`$ ($`\lambda(h + M) = K_b + \lambda h`$). For a connected
river (**an original simplification**), instead of the RIV form $`\lambda(h_{riv} - h_{aq})`$, the surface water and
the groundwater of the channel cell are treated as the same node and the refill is not limited by the infiltration
capacity. Only the lateral factor carries the bed resistance, the double limit of the losing side of the limit form
disappears, and the same resistance applies to entering and returning. When $`d`$ crosses $`M`$ the infiltration rate
changes discontinuously from $`\lambda(h + M)`$ to filling at once, and up to $`M\,s_y`$ of water moves in one step at
the moment of connection. Channel cells do not use the Green-Ampt suction term. The frozen-ground factor multiplies the
rate (a connected river stops only when it is 0). In a wide channel, the resistance applies only to the edges at the
margin of the channel (edges between channel cells are not throttled), and the exchange through the whole bed inside
the channel is not represented. In a wide channel, only the limit form, which throttles the vertical infiltration of
every channel cell, can throttle the water entering the ground through the whole bed (choosing by the width of the
channel: the [groundwater](gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed) chapter).

**Typical values.** Pooled riverbed permeabilities[^calver01] scatter over
1e-7 to 1e-3 m/s (0.36 to 3600 mm/h) and are often one to three orders of
magnitude below the surrounding aquifer because of fine-sediment clogging
(colmation)[^brunke99], recovering after scouring floods. Gravel beds of
alluvial-fan rivers exceed the soil; concrete channels are 0. $`k_{bed}`$ and $`\lambda`$
have no default (0 means impervious; given). With a bed-layer thickness $`M`$ of 0.1 to 1 m (our own guide), the
leakance $`\lambda`$ scatters over 0.01 to 900 1/day. A variable $`k_{bed}`$ coupled
with the fines ledger (f_bedfines in [Sediment and morphology](geomorph.md))
is a future extension.

**Verification.** [test/gwbed](../../../test/gwbed/en/README.md): for the limit form, the linear growth of the
throttled gaining flow, the $`k_{bed} = 0`$ cut-off and the replacement of the vertical infiltration capacity; for the
leakance form, the geometric decay of the head difference under the lateral factor, the exact solution of the explicit
scheme for a disconnected river, and the refill on connection. [test/gwbank](../../../test/gwbank/en/README.md): bank
storage during a flood compared with the solution of Cooper & Rorabaugh (1963)[^cooper63] with no bed resistance and
with the solution of Hall & Moench for the leakance form (within 0.2 % and 0.6 % of the maximum storage).

## 10. Thin cutoff wall (f_gwwall = 1)

**Representing a thin wall (in general).** A cutoff wall, such as the body of a subsurface dam, a row of sheet piles or a
diaphragm wall, is often less than 1 m thick ($`t_w`$), so on a grid of cells several metres to hundreds of metres wide it
cannot be a cell of its own. If the water stored inside the wall is neglected and the flow inside it is taken as normal to
the wall, the wall is only a resistance to the flow. The discharge per unit area of the wall $`q_w`$ is proportional to the
difference between the heads $`H_1`$ and $`H_2`$ on its two sides.

```math
q_w = \lambda\,(H_1 - H_2),
\qquad
\lambda = \frac{K_w}{t_w}
```

$`K_w`$ is the hydraulic conductivity of the wall, and the factor $`\lambda`$ (leakance) is this conductivity divided by the
thickness. The resistance is simply added in series to that of the aquifer, so the wall can be put on the face between two
cells. The Horizontal-Flow Barrier package of MODFLOW[^hsieh93] works in the same way and calls $`\lambda`$ the hydraulic
characteristic. $`a = K/\lambda`$ is the resistance of the wall expressed as a length of an aquifer of conductivity $`K`$.
For example, a wall with $`K_w`$ = 1e-8 m/s and $`t_w`$ = 0.55 m, the values used in a model of a subsurface dam in
Okinawa[^yoshimoto13], resists the flow like 55 km of an aquifer with $`K`$ = 1e-3 m/s.

**Tides across the wall (in general).** When the groundwater level on the seaward side rises and falls with the tide, water
passing through the wall makes the level on the landward side rise and fall a little too. If the aquifer on the landward side
continues beyond the reach of the tide, the ratio of the amplitude just landward of the wall to that just seaward of it is
given by the following formula (our own, derived from the periodic solution of the linearised diffusion equation).

```math
\frac{\hat h_{in}}{\hat h_{sea}} = \frac{1}{1 + \dfrac{1 + i}{\lambda}\sqrt{\dfrac{\omega\,s_y K}{2\,b}}}
```

$`\hat h`$ is the complex amplitude of the water level; the modulus of the ratio is the ratio of the amplitudes and its
argument the lag (Figure 6(a)). $`\omega`$ is the angular frequency, $`s_y`$ the specific yield and $`b`$ the saturated
thickness. This is a solution of depth-averaged equations, which consider horizontal flow only. Four rules for reading
observations follow from it.

- **The ratio alone does not give the leakance of the wall.** The ratio depends on both $`\lambda`$ and $`K s_y/b`$ of the
  aquifer. If the conductivity of the aquifer is ten times larger, the $`\lambda`$ found from the same ratio is about 3 times
  larger (for a small ratio $`\lambda`$ is proportional to $`\sqrt{K s_y/b}`$).
- **Find the properties of the aquifer first, from the sea level and a well in front of the wall.** The decrease of the amplitude
  from the sea to that well gives the diffusivity of the aquifer $`D = K b/s_y`$
  ([fresh/salt two-layer models](salt_models.md#2-tidal-response-of-coastal-aquifers) §2; include the reflection by the wall). With
  $`r_w`$ the ratio of the amplitudes across the wall, the formula above becomes $`\lambda \approx r_w\,(s_y/b)\,\sqrt{\omega D}`$ for
  a small ratio (7 % too small when the ratio is one tenth). The only uncertainty left is then that of $`s_y/b`$.
- **Take the ratio of the wall relative to the groundwater level just seaward of the wall, not to the tide offshore.** The wall
  reflects the tide, so the amplitude in front of it is 1 to 2 times that without the wall (closer to 2 the farther the wall is
  from the coast). In one study the conductivity of a wall found without considering the reflection was one to two orders of
  magnitude smaller than with it[^shirahata24]. A value without the reflection is an "apparent" one, used to notice a change of the
  wall by comparing it with the usual value[^shirahata25].
- **The lag never exceeds 1/8 of the period** (1.55 hours for the M2 constituent). This holds for a wall that leaks equally
  everywhere; the smaller the ratio, the closer the lag is to 1/8 of the period. If the observed lag is much shorter, there are two
  possible reasons: the leak is concentrated at one place, or the aquifer lets little water through vertically. The lag alone
  cannot tell them apart.

**Vertical flow (in general).** Depth-averaged equations represent tides well enough in an isotropic aquifer when
$`s_y\,\omega\,b/K`$ is smaller than about 0.2[^nielsen97]. In a thick aquifer, or one that lets little water through vertically, the
water at depth cannot fully exchange with the water table and responds quickly, like a confined aquifer. The mean level over the
depth therefore moves earlier than in depth-averaged equations. In a trial calculation (linear periodic solution on a section 40 m
thick, with a specific yield of 0.09 and a horizontal conductivity of 1.2e-3 m/s), the lag on the landward side of a wall that leaks
equally everywhere (mean level over the depth on both sides of the wall) is 1.4 hours when the vertical conductivity equals the
horizontal one, 1.0 hours when it is 1/4 of it and 0.6 hours when it is 1/8. The lag of the water table, in contrast, grows to 1.7 to
2.5 hours. How a lag should be read depends on the depth at which the well measures the level.

**Flow over the crest (in general).** When the water level is higher than the crest of the wall, the water converges on the
narrow opening above the crest, passes over it and spreads again. The head lost in this way can be expressed as an extra length
of the aquifer at the wall. For a thin impervious wall in an aquifer of thickness $`T`$ that leaves only the upper share $`s`$
open, the extra length $`\ell`$ is as follows (two-dimensional flow with the base and the water table taken as parallel; our own
derivation by conformal mapping, which agrees with a numerical solution within 0.1 %).

```math
\ell = \frac{4T}{\pi}\,\ln\frac{1}{\sin(\pi s/2)}
```

$`\ell`$ is 0.44 $`T`$ when half of the section is open and 2.4 $`T`$ when only a tenth is (black line in Figure 6(b)). In an aquifer
40 m thick that is about 100 m, very little compared with the 55 km of the wall in the example above. Once the water starts
to pass over the crest, the resistance of the wall drops to this size.

![Theory of thin cutoff walls and the effect of the grid](../../figs/gwflow_models_wall_en.svg)

**Figure 6:** Theory of thin cutoff walls (graphs drawn from the formulas, not computed results). (a) Ratio of the tidal amplitudes across the wall (top) and lag relative to the period (bottom). The dots are an example aquifer combined with three conductivities $`K_w`$ of the wall. (b) Extra length of the flow over the crest. The black line is the theory; the coloured lines are the treatment that splits the flow above and below the crest cell by cell (formula below). (c) Leakage of a wall oblique to the grid axes, relative to a wall of the real length.

**The thin cutoff wall in ENCflow.** The wall stands on the faces between cells with different numbers in the number map
`fn_gwwall_zone`. The leakance and the crest elevation of the cell with the larger number are used, and the lateral flow (§4)
of every link that crosses the face (diagonal links too) is multiplied by a factor $`F`$.

```math
F = r + (1 - r)\,\frac{\lambda\,d_\perp}{\lambda\,d_\perp + K_{sh}},
\qquad
r = \max\left(0,\ \frac{\eta_u - z_c}{\eta_u - z_b}\right)
```

$`\eta_u`$ is the top of the saturated zone in the cell with the higher head, $`z_c`$ the crest elevation and $`z_b`$ the higher of
the two aquifer bases. $`r`$ is the share of the saturated zone on the upstream side that lies above the crest; this share flows as
if there were no wall. The share $`1 - r`$ below the crest flows through the aquifer and the wall in series. $`d_\perp`$ is the grid
spacing normal to the wall, allocated as in the leakance form of §9. For a wall along a grid axis on a square grid, the
conductance between the centres of the two cells beside the wall is $`K_{sh}\,b/(\Delta + a)`$ below the crest, the same as the
resistances in series described above.

- **The flows above and below the crest are split by their shares of the section and added.** This is the same idea as a reservoir
  model of a subsurface dam[^yoshimoto13], which splits the overflow and the leakage of the wall by the cross-sectional area. The
  exchange of water between the two parts is not considered. Applying it to the faces of cells, in series with the aquifer, is our
  own.
- **Faces whose crest is at or below $`z_b`$ have no wall.** Gaps in the wall and its ends are represented in this way. If no crest
  is given, $`r`$ = 0 and the water never passes over the wall.
- **The flow along the wall is the same as without the wall.** Cells beside the wall lose the share of the diagonal links that cross
  the wall; the lost share is transferred to the axis edges along the wall (`f_gw_opening` = 1; the same rule as the transfer of
  blocked diagonal shares in §4).
- **The resistance of a streambed is added in series.** Where the leakance form of the streambed exchange (§9) acts on the same face,
  the aquifer, the streambed and the wall are three resistances in series.
- **Salt water and the sea are included.** In the [fresh/salt two-layer model](salt.md) the flow of the salt water is multiplied by a
  factor of the same form, with the share of the salt layer above the crest. A wall on the boundary with sea cells acts on both the
  fresh and the salt water of the sea-side boundary.
- **A wall can be built later.** It consists only of static coefficients made at start-up and is not in the save files, so a run can
  be restarted from a saved state with, without or with a different wall. It only reduces the flow, so the stability conditions of
  §4 do not change.

**Oblique walls.** A wall oblique to the grid axes becomes a staircase of cell faces, whose total length is larger than that of the
wall. With an angle $`\theta`$ (45° or less) to the axis, the water passing through is $`c`$ times that of a wall of the real length
(our own derivation, by counting the links that cross the wall; Figure 6(c)).

```math
c(\theta) = \cos\theta + (1 - d)\sin\theta
```

$`d`$ is `gw_diagratio`. With the default 1/3, $`c`$ is 1.10 at 10°, 1.17 at 20°, at most 1.20 at 34° and 1.18 at 45°. On a grid without
diagonal links ($`d`$ = 0) it is the length of the staircase itself (1.41 at 45°). To match the leakage, divide the leakance by $`c`$.

**How to use it.** The leakance of the wall is given in 1/day.

- **From design values**: $`\lambda = K_w \times 86400 / t_w`$. For $`K_w`$ = 1e-8 m/s and $`t_w`$ = 0.55 m it is 1.6e-3 1/day.
- **From observed tides**: this takes two steps. First, in a calculation driven by the sea level, choose the conductivity of the aquifer
  so that the amplitude in the well in front of the wall agrees. Then use the formula above to find the leakance from the ratio of the
  amplitudes just on either side of the wall. A ratio smaller than about 0.3 to 0.4 % can be lost in the noise of the observation (as in the
  observations of the example [subsurface_dam](../../../examples/subsurface_dam/en/README.md)).
- **A wall that leaks at one place** (a hole, a joint, a borehole): give the leakance $`\lambda = C/(\Delta\,b)`$ to one cell beside the
  leak, on the side with the larger number. $`C`$ is the conductance of the leak (discharge ÷ difference of the levels on the two sides,
  m²/s). Since the water converges on one point in the aquifer, head is lost there too. The difference between the level of the leaking
  cell and the level at a distance $`R`$ from it is as follows for a discharge $`Q`$ (our own derivation for flow that spreads on one
  side of the wall; it agrees with a numerical solution within 1 % for $`R`$ of 2.5Δ or more).

  $`\Delta H = \dfrac{Q}{\pi K_{sh} b}\,\ln\dfrac{R}{0.40\,\Delta}`$

- **Do not estimate the amount of leakage with a $`C`$ found from tides**: if the flow in a pipe or a crack is turbulent and the discharge is
  proportional to the square root of the level difference, $`C`$ for small oscillations is half of discharge ÷ level difference (our own
  derivation, by differentiating that relation). With the ratio of a well away from the leak, $`C`$ comes out smaller still. In the example
  [subsurface_dam](../../../examples/subsurface_dam/en/README.md), the discharge found in this way was 5 to 22 % of the published one.
- **Choosing between this and raising the base**: raising the aquifer base of the cells along the wall
  ([fresh/salt two-layer chapter](salt.md#cutoff-walls-and-steps-in-the-aquifer-base-f_salt_sill)) represents only a wall that lets no
  water through, and the wall is one cell thick. For a wall that leaks, or one thinner than a cell, use the thin cutoff wall of this
  section.

**Limits.**

- **The resistance of the flow over the crest depends on the grid spacing.** If the wall leaks little, the computed loss is equivalent to an
  extra length $`\Delta(1/r - 1)`$. It equals the theoretical $`\ell`$ when $`\Delta`$ is 0.15 to 0.45 times the thickness of the aquifer;
  larger cells overestimate the loss and smaller cells underestimate it (Figure 6(b)). The overflow itself is usually set by the gradient in
  the aquifer, so the difference appears mainly in the water level on the landward side of the wall.
- **When the water stands far above the crest, the flow along the wall is somewhat too large.** The width transferred to the edges along the
  wall is a constant based on the value below the crest. The conductance along the wall in the cells beside it is up to $`d/2`$ (17 % with the
  default) too large.
- **Vertical flow is not represented.** In an aquifer that lets little water through vertically, the lag of the tide is overestimated (see
  the general part above). In the example [subsurface_dam](../../../examples/subsurface_dam/en/README.md), the amplitudes from the sea to the
  wall agree, but the lags are about 2 hours longer than observed.
- **The wall stores no water and has no thickness.** Represent a barrier about as thick as a cell by the conductivity or the base of the cells.
- **It acts on the soil layer only.** The flows of the weathered bedrock layer (§5) and the conduit continuum layer (§6) pass through the wall.
- **The discharge through the wall is not written out.** Find it from the water balance, or from the levels on the two sides and $`\lambda`$.
- $`d_\perp`$ of the diagonal links of rectangular cells ($`\Delta x \ne \Delta y`$) is an approximation.

**Verification.** [test/gwwall](../../../test/gwwall/en/README.md): the tidal response across a semipervious and an impervious wall (amplitude on
the landward side within 0.52 % and lag within 0.019 hours of the solution), steady flow through the wall, flow parallel to the wall, the leakage
of a wall at 45°, storage and overflow, and the blocking of a salt wedge, compared with theory.
[examples/subsurface_dam](../../../examples/subsurface_dam/en/README.md): the tide that travels from the sea to the landward side of the cutoff wall of
a subsurface dam in Okinawa, compared with observations (the amplitudes agree, the lags do not).

## 11. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| gw_infil_mmh / gw_capacity | 10 mm/h / 0.2 m | bucket capacity rate and storage (§2) | **literature value** sandy-loam $`K_s`$[^rawls83] / **derived** 1 m soil × $`s_y`$ 0.2 |
| gw_ksv_mmh | 10 mm/h | vertical saturated conductivity $`K_{sv}`$ (§3) | **literature value** sandy loam 10.9 mm/h[^rawls83]; below forest soils |
| gw_psif | 0 m | capillary pressure head $`\psi_f`$ at the wetting front | **compatibility** 0 = constant capacity; texture values in the recommended table[^rawls83] |
| sd0 / sy0 (geographic information) | 1 m / 0.2 | soil depth / specific yield | **literature value** thin soil of forested slopes[^tani97]; $`s_y`$ = effective porosity − initial water content |
| gw_sat0 | 0 | initial saturation of the soil layer | **calibration** 0 = empty; long runs use spin-up → save → restart |
| dt_gwflow | 0 s | update interval of the groundwater (§1) | **numerical** 0 = every step; the stability conditions (§4, §6) depend on $`\Delta t_s`$ |
| gw_ksh_mmh | 360 mm/h | lateral saturated conductivity $`K_{sh}`$ (§4) | **calibration** about 30 times a sandy-loam matrix; a starting point chosen from the range of one to two orders above the matrix through macropores and pipe flow[^beven82][^mosley79] |
| gw_eps | 1e-3 m | regularisation thickness of the dry test and the excess-outflow reduction (§4) | **numerical** like dd of the shallow water solver |
| gw_diagratio | 1/3 | eight-direction share | **method** isotropic leading error term ([Choosing the diagonal ratio d](diagratio.md), developer.md §98, in Japanese; differences from versions with another default in §13) |
| gwc_diagratio | 2/(2+√2) | eight-direction share | **derived** same as the ENC core ([ENC grid](encgrid.md) §2); the capacity of a conduit one cell wide does not depend on its direction |
| f_gw_opening | 1 | transfer of blocked diagonal shares (§4) | **method** 1 = the same rule as the opening correction of the ENC core (share ratio `gw_diagratio`; an original numerical correction) makes the conductance along walls equal to the interior value; 0 = no transfer (differences from versions with another default in §13) |
| gw2_depth / gw2_sy / gw2_infil_mmh | 3 m / 0.05 / 1 mm/h | thickness, specific yield and infiltration capacity of the bedrock layer (§5) | **literature value** upper end of the granitic weathered-zone observations[^kosugi06][^katsura08] |
| gw2_ksh_mmh / gw2_sat0 | 0 / 0 | lateral $`K`$ / initial saturation of layer 2 | **given** 0 = capacity only / **calibration** spin-up for long runs |
| f_gwc_fluxlaw | 2 | flux law of the conduit layer (§6) | **method** 2: square-root law of turbulent pipe flow (continuum of CFP Mode 2[^shoemaker08]) |
| gwc_cap / gwc_depth / gwc_sy | 0.01 m / 3 m / 0.05 | capacity, invert depth, storage coefficient (§6) | **empirical** about an urban branch network: the capacity is of the order of the branch cells of examples/sewer_hybrid (one pipe of D = 0.4 m per 10 m cell gives $`c`$ ≈ 0.0126 m), the invert depth 3 m = 2–2.5 m of cover + the pipe height, $`s_y`$ = capacity / pipe height (0.01/0.2 = 0.05) |
| gwc_slot_sy | $`s_y`$/50 | storage coefficient of the pseudo-slot | **numerical** smaller = stiffer pressure response (more sub-cycles). 1/50 is the ratio of [test/conduit](../../../test/conduit/en/README.md) (the response of the confined head is stiff enough without too many sub-cycles) |
| gwc_cnd_m2s | 0 | conductance density | **given** converted from pipe data; 0 = no lateral flow |
| gwc_inlet / gwc_cw / gwc_co | 0 / 2.66 / 0.15 | inlet density, weir and orifice coefficients | **given** / **empirical** overflow coefficient (2/3)·0.6·√(2g) ≈ 1.77 m^0.5/s × inlet perimeter 1.5 m / discharge coefficient 0.6 × opening 0.25 m² |
| gwc_leak_layer / gwc_leak_mmh | 0 / 10 mm/h | partner layer and capacity of the leakage | **derived** same as the $`K_{sv}`$ of the surrounding soil |
| gwc_sat0 | 0 | initial filling ratio of the conduit layer | **calibration** 0 = empty |
| gwc_eps / gwc_eps_h / gwc_nsubmax | 1e-3 m / 1e-2 m / 100 | regularisation of the dry test / linearisation width of the square-root law / sub-cycle limit | **numerical** |
| gwp_cell / gwp_q0 / gwp_val / gwp_layer | - / - / - / 1 | abstraction cells, rate, time series and layer of a well (§7) | **given** |
| fro_fifull | 20 °C·day | freezing index at which the straight line of the reduction factor reaches 0 (§8) | **derived** the value giving a frost depth of 0.27 m by the Stefan equation[^andersland04] (the mapping to the reduction of infiltration is our own guide) |
| fro_fmin | 0 | lower bound of the reduction factor | **empirical** simplest placeholder |
| fro_tf / fro_ct | 0 °C / 1 | freezing threshold temperature, thaw efficiency | **customary value** the freezing point of water / **empirical** thawing counted at the same rate as freezing (our own) |
| fro_swe0 / fro_fimax / fro_fi0 | 0 / 0 / 0 | snow insulation, cap, initial value | **given** 0 = none; calibration entry for snowmelt events |
| gwbed_k_mmh / fn_gwbed_k | - | streambed exchange limit $`k_{bed}`$ (§9) | **given** 0 = impervious. Pooled riverbed K[^calver01] spans 0.36-3600 mm/h. No default |
| gwbed_leak_1d / fn_gwbed_leak | - | leakance $`\lambda = K_b/M`$ (1/day; §9) | **given** 0 = impervious. With $`M`$ = 0.1–1 m, 0.01–900 1/day (our own guide). No default |
| fn_gwwall_zone | - | number map that sets the position of a thin cutoff wall (§10) | **given** a wall stands on the faces between cells with different numbers |
| gwwall_leak_1d / fn_gwwall_leak | - | leakance of the wall $`\lambda = K_w/t_w`$ (1/day; §10) | **given** 0 = impervious. 1.6e-3 1/day for $`K_w`$ = 1e-8 m/s and $`t_w`$ = 0.55 m[^yoshimoto13]. No default |
| gwwall_crest / fn_gwwall_crest | 9999 m | elevation of the crest of the wall (§10) | **given** the default is higher than any groundwater level = the groundwater never passes over the wall |

**Where to look when revising the defaults**

- Conductivity, capillary head and effective porosity start from the
  **soil texture** (the recommended table of the chapter is a selection of 7 of the 11 texture
  classes of Rawls et al.[^rawls83]). Read the texture from soil maps and
  allow for $`K`$ an order of magnitude larger in forest soils because of
  macropores[^beven82].
- For the soil depth use landslide surveys (portable penetrometer) or
  borehole logs when available; otherwise 0.5–1.5 m on forested
  slopes[^tani97] is a guide.
- The lateral $`K_{sh}`$ is in practice calibrated on the recession curve of
  baseflow in dry periods (faster recession → larger value). For aquifers of sand or gravel, use the value of a pumping
  test (§4, §7).
- Outside granitic mountains[^kosugi06][^katsura08] the bedrock-layer
  parameters vary strongly with geology; back-calculate capacity and
  infiltration rate from the annual baseflow (precipitation − direct
  runoff − evapotranspiration).
- The capacity, conductance density and storage coefficient of the conduit layer are converted from the pipe data
  in pre-processing (§6). Do not leave $`s_y`$ at the default 0.05; give $`c/D`$.

## 12. Verification cases

| Case | Content | Point |
|---|---|---|
| [test/gwdefault](../../../test/gwdefault/en/README.md) | equivalence of the defaults | minimal and explicit inputs give byte-identical logs and private files |
| [test/gwlateral](../../../test/gwlateral/en/README.md) | diffusion and stability conditions of the lateral flow | spreading of a mound and decay rates of strip reliefs within 0.05 % of the discrete prediction; limits of diffusion and slope printed at start-up, and the warning |
| [test/gwmound](../../../test/gwmound/en/README.md) | groundwater mound beneath a recharge area | within 0.15 % of the maximum rise against the solution of Hantush |
| [test/gwtani](../../../test/gwtani/en/README.md) | coupling of vertical and lateral flow on a steep slope with thin soil | time of saturation matches the vertical arrival time, steady water table the kinematic discrete solution (also a layer-2-only configuration and a restart) |
| [test/gwtide](../../../test/gwtide/en/README.md) | tidal response of a coastal aquifer | slopes of amplitude decay and phase lag within 0.02 % of the analytical solution; reflection at a cutoff wall, rise of the mean water table |
| [test/conduit](../../../test/conduit/en/README.md) | analytical equilibrium and full coupling of the conduit layer | equilibrium level and storage to all printed digits; point and transpose symmetry of the distribution from a local inflow (Run_lat.sh, run by hand) |
| [test/coastal_drain](../../../test/coastal_drain/en/README.md) | negative invert, outfalls to the sea, pumping station | the run of a polder below the tide level matches the reference; conduit storage matches the analytical equilibrium in the four printed digits |
| [test/gwseep](../../../test/gwseep/en/README.md) | water-quality ledger of infiltration → lateral flow → exfiltration | to_gw − seep = mass_gw closes |
| [test/pump](../../../test/pump/en/README.md) | mass balance of pumping | 13 digits of the analytical value |
| [test/frost](../../../test/frost/en/README.md) | infiltration suppression by frost | all 14 digits of the analytical value |
| [test/gwbed](../../../test/gwbed/en/README.md) | throttling, cut-off and replacement by the streambed exchange limit, and the leakance form | the per-step loss of the floodplain cells matches S_grnd to all 14 digits; gaining increments match the analytical rate. Leakance form: ratio of the head difference within a relative 2e-10, vertical recurrence within 4e-13 |
| [test/gwbank](../../../test/gwbank/en/README.md) | bank storage during a flood | within 0.2 % and 0.6 % of the maximum storage and 0.7 mm and 2.3 mm of the water table, against the solutions with no bed resistance and with a semipervious bank |
| [test/gwwall](../../../test/gwwall/en/README.md) | tidal response across a thin cutoff wall, steady flow, overflow and salt wedge | amplitude on the landward side within 0.52 % and lag within 0.019 hours of the solution; leakage factor of a wall at 45° 1.179 (expected 1.179) |
| [test/gvsed](../../../test/gvsed/en/README.md) | hand-over in cells with a building porosity | the total water is conserved in the exchange between surface and subsurface |
| [test/gwsect](../../../test/gwsect/en/README.md), [test/gwwidth](../../../test/gwwidth/en/README.md) | hand-over in cells with a cross-section shape or a subgrid channel width | volume is conserved in the exchange between surface, subsurface and conduit layer, and matches the total rain within a relative 2e-8 |
| [test/lake](../../../test/lake/en/README.md) | seepage between lakes joined by forcing the groundwater head to the lake level (dam_gw) | seepage 0.9450 m³/s (solution 0.94500 m³/s) and groundwater head within 6.6×10⁻⁷ m of the steady Dupuit solution; change of the total water of a closed system 9.8×10⁻¹⁵ m (as a mean depth) |
| [examples/sewer_hybrid](../../../examples/sewer_hybrid/en/README.md) | trunk + branch network conversion | cell-wise sy map |
| [examples/pumping_test](../../../examples/pumping_test/en/README.md) | lateral flow + well pumping | compared with the records of drawdown and recovery of three pumping tests in the United States; also 0.97 to 1.02 times the solution of Theis |
| [examples/subsurface_dam](../../../examples/subsurface_dam/en/README.md) | observed tides across thin cutoff walls | amplitudes and lags from the shore to the wall of a subsurface dam in Okinawa, and ratio of the amplitudes and lag across its ordinary wall and across the wall pierced by a perforated pipe, compared with observations |
| [examples/qanat](../../../examples/qanat/en/README.md) | conduit layer + layer 2 + well pumping | collection, conveyance and outlet of a gallery; reduction of its flow by a pumping well |
| [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md) | conduit layer (branch network + trunk + pump well) + sea outfall + Green-Ampt + pumping station | flooding of a coastal town whose outfall is closed by the tide; closure of the water budget; sensitivity to the time step, the pseudo-slot and the grid |

## 13. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes in the groundwater chapter are listed (newest first). "Settings that reproduce
earlier results" state the defaults before that date explicitly; changes with an empty cell cannot be undone by
settings. The change to the water-quality mass carried by well pumping is in the table of §11 of the
[water-quality supplement](wq_models.md), the changes to the fresh/salt two-layer model in the table of §13 of the
[fresh/salt two-layer supplement](salt_models.md), and the change to forcing the groundwater head to the lake level
dam_gw in the table of §8 of the [hydraulics supplement](hydraulics.md). The development record (developer.md) is in
Japanese.

| Date | What changed | Effect on the results | Settings that reproduce earlier results | Development record |
|---|---|---|---|---|
| 2026-12-21 | In runs that combine Green-Ampt with the lateral flow, a cell that was full under ponded water and falls below its capacity through the lateral flow is refilled from the ponded water in the same step (§4). In channel cells with a channel width and in cells with a building porosity, the remaining capacity in the infiltration bound is converted to a surface depth before the comparison (§3) | Runs in which full and not-full cells under ponded water swapped every step. The infiltration and seepage that went back and forth disappear (cumulative infiltration at 90 min of test/gwseep 4133.7 → 862.6 g). Where ponded water stands on a full soil layer, the subsurface storage at output times is at its capacity (before, it was short by one step of lateral flow). In channel cells with a channel width the soil layer fills exactly to its capacity. Cells with $`K_{sv}`$ = 0 under ponded water that are surrounded by refilled cells go back and forth more (§4). Among the examples, the salt water in the aquifer of estuary_barrage after 20 days (on the terrain of the time; without the barrage −6 %, with the barrage −18 %, clogged bed +21 % and +70 %) and the seawater that soaks into the ground during the slow drainage of coastal_salinity_recovery (−25 %) change much | | §198 |
| 2026-12-20 | On a restart from a state saved with frozen ground (`f_gwfrost`), the reduction factor of frozen ground is recomputed right after the restart from the restored freezing index (§8) | Only the Ff output at the restart time. Before, a value computed from `fro_fi0` was written (infiltration and the ledger do not change) | | §192.4 |
| 2026-12-20 | On a restart from a saved state without `fn_gwflow`, the run stops if save files of layer 2, the conduit layer or frozen ground exist, warns if storage of layer 1 remains, and evapotranspiration does not draw from that storage (the same for a restart with all models disabled) | Runs restarted without groundwater from a state saved with groundwater. Before, the storage in the save files was silently dropped, and evapotranspiration drew from layer-1 storage that the ledger did not count | | §192.2 |
| 2026-12-20 | Four inputs that were silently ignored now stop at start-up: an outfall placed on a sea cell, a negative `gwc_inlet` without a map, exchange with layer 1 without a soil-layer system (`gwc_leak_layer = 1`), and snow insulation without the snow computation (`fro_swe0 > 0` without `fn_snow`) (§6, §8) | Settings with these inputs stop. Before, an outfall on a sea cell did not discharge, a negative inlet density meant no surface exchange, the interlayer exchange went to a layer 1 that was not a soil-layer system, and snow insulation did not act, and the run went on to the end | Remove or correct the input concerned (put an outfall on a land cell next to the sea) | §192.1 |
| 2026-11-29 | In cells with a building porosity (`fn_gv`), the exchange between the surface and the subsurface is converted so that the volumes match (the subsurface storage per cell area, the surface water as the column of the voids between the houses; [overall configuration in the chapter](gwflow.md#overall-configuration-list_gwflow)) | Runs that combine a building porosity with the groundwater model. Before, the total water was not conserved when groundwater flowed laterally through house cells | | §148.7 |
| 2026-11-05 | The default diagonal share `gw_diagratio` of the soil lateral flow goes from 2/(2+√2) to 1/3 (§4). The conduit layer builds its passage widths from its own `gwc_diagratio` (§6) | The grid-direction bias of the lateral flow disappears (on a groundwater mound with σ = 2Δ, the difference between the axis-side and diagonal cells at the same distance goes from +1.42 % to +0.01 % at r² = 50). The upper limit of the streambed exchange (the sum of the passage widths) goes down by 8 % (maximum channel depth of test/gwbed −3.1 %), and the upper limit of the stable time step of the explicit scheme by 15 %. The conduit layer changes only in runs that combine it with the lateral flow and set `gw_diagratio` to a value other than 2/(2+√2) (before, it used the passage widths of `gw_diagratio`). Settings in which `salt_diagratio` differs from `gw_diagratio` stop (before, the value read later was silently ignored) | `gw_diagratio = 0.5857864` (with the fresh/salt two-layer model, `salt_diagratio` with the same value). For the conduit layer, `gwc_diagratio` with the same value as `gw_diagratio` | §98 |
| 2026-10-30 | The passage width of diagonals blocked by outside or sea cells is transferred to the axis edges (default 1 of `f_gw_opening`; §4) | Valley aquifers cut to one or two cells wide by an outside mask along the ridges, and groundwater flow along the edges of the domain. Before, the conductance along walls was smaller than in the interior (with the diagonal share that was the default then, 0.71 times in cells touching a wall and 0.41 times in a strip one cell wide) | `f_gw_opening = 0` | §16.6 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^tani97]: Tani, M. (1997): Runoff generation processes estimated from hydrological observations on a steep forested hillslope with a thin soil layer. *J. Hydrol.*, 200, 84–109.
[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24.
[^rawls83]: Rawls, W. J., Brakensiek, D. L. and Miller, N. (1983): Green-Ampt infiltration parameters from soils data. *J. Hydraul. Eng. ASCE*, 109, 62–70.
[^boussinesq04]: Boussinesq, J. (1904): Recherches théoriques sur l'écoulement des nappes d'eau infiltrées dans le sol et sur le débit des sources. *J. Math. Pures Appl.*, 10, 5–78.
[^sayama12]: Sayama, T., Ozawa, G., Kawakami, T., Nabesaka, S. and Fukami, K. (2012): Rainfall–runoff–inundation analysis of the 2010 Pakistan flood in the Kabul River basin. *Hydrol. Sci. J.*, 57, 298–312. (the RRI model)
[^beven82]: Beven, K. and Germann, P. (1982): Macropores and water flow in soils. *Water Resour. Res.*, 18, 1311–1325.
[^mosley79]: Mosley, M. P. (1979): Streamflow generation in a forested watershed, New Zealand. *Water Resour. Res.*, 15, 795–806.
[^kosugi06]: Kosugi, K., Katsura, S., Katsuyama, M. and Mizuyama, T. (2006): Water flow processes in weathered granitic bedrock and their effects on runoff generation in a small headwater catchment. *Water Resour. Res.*, 42, W02414.
[^katsura08]: Katsura, S., Kosugi, K., Mizutani, T., Okunaka, S. and Mizuyama, T. (2008): Effects of bedrock groundwater on spatial and temporal variations in soil mantle groundwater in a steep granitic headwater catchment. *Water Resour. Res.*, 44, W09430.
[^yoshimoto19]: Yoshimoto et al. (2019): *Bull. NARO, Rural Engineering*, 3, 13–27 (in Japanese). (classification of karst aquifer models)
[^shoemaker08]: Shoemaker, W. B., Kuniansky, E. L., Birk, S., Bauer, S. and Swain, E. D. (2008): Documentation of a Conduit Flow Process (CFP) for MODFLOW-2005. *USGS Techniques and Methods*, 6-A24.
[^cunge64]: Cunge, J. A. and Wegner, M. (1964): Intégration numérique des équations d'écoulement de Barré de Saint-Venant par un schéma implicite de différences finies. *La Houille Blanche*, 1, 33–39. (Preissmann slot)
[^andersland04]: Andersland, O. B. and Ladanyi, B. (2004): *Frozen Ground Engineering*, 2nd ed. Wiley. (Stefan equation)
[^zhao99]: Zhao, L. and Gray, D. M. (1999): Estimating snowmelt infiltration into frozen soils. *Hydrol. Process.*, 13, 1827–1842.
[^wenzel42]: Wenzel, L. K. (1942): Methods for determining permeability of water-bearing materials, with special reference to discharging-well methods. *USGS Water-Supply Paper*, 887. https://pubs.usgs.gov/wsp/0887/report.pdf
[^theis35]: Theis, C. V. (1935): The relation between the lowering of the piezometric surface and the rate and duration of discharge of a well using ground-water storage. *Trans. Am. Geophys. Union*, 16, 519–524. (Its text has not been read; the formula is taken from Wenzel (1942))
[^moench01]: Moench, A. F., Garabedian, S. P. and LeBlanc, D. R. (2001): Estimation of hydraulic parameters from an unconfined aquifer test conducted in a glacial outwash deposit, Cape Cod, Massachusetts. *USGS Professional Paper*, 1629. https://doi.org/10.3133/pp1629
[^jacob63]: Jacob, C. E. (1963): Correction of drawdowns caused by a pumped well tapping less than the full thickness of an aquifer. In: *USGS Water-Supply Paper*, 1536-I, 272–282. https://pubs.usgs.gov/wsp/1536i/report.pdf (the distances are on page 274; the factor of 2 is quoted from Muskat (1937))
[^konikow09]: Konikow, L. F., Hornberger, G. Z., Halford, K. J. and Hanson, R. T. (2009): Revised multi-node well (MNW2) package for MODFLOW ground-water flow model. *USGS Techniques and Methods*, 6-A30. https://pubs.usgs.gov/tm/tm6a30/ ($`r_o`$ is on page 5, quoted from Peaceman (1983))
[^harbaugh05]: Harbaugh, A. W. (2005): MODFLOW-2005, the U.S. Geological Survey modular ground-water model — the Ground-Water Flow Process. *USGS Techniques and Methods*, 6-A16. (RIV package)
[^calver01]: Calver, A. (2001): Riverbed permeabilities: information from pooled data. *Ground Water*, 39, 546–553.
[^brunke99]: Brunke, M. (1999): Colmation and depth filtration within streambeds: retention of particles in hyporheic interstices. *Int. Rev. Hydrobiol.*, 84, 99–117.
[^cooper63]: Cooper, H. H., Jr. and Rorabaugh, M. I. (1963): Ground-water movements and bank storage due to flood stages in surface streams. *USGS Water-Supply Paper*, 1536-J, 343–366. (abstract and introduction checked)
[^hall72]: Hall, F. R. and Moench, A. F. (1972): Application of the convolution equation to stream-aquifer relationships. *Water Resour. Res.*, 8, 487–493. (bibliography and abstract checked only)
[^hsieh93]: Hsieh, P. A. and Freckleton, J. R. (1993): Documentation of a computer program to simulate horizontal-flow barriers using the U.S. Geological Survey's modular three-dimensional finite-difference ground-water flow model. *USGS Open-File Report*, 92-477. https://pubs.usgs.gov/of/1992/0477/report.pdf
[^yoshimoto13]: Yoshimoto, S. (2013): Dynamics of groundwater nitrates in limestone aquifer of the southern Okinawa Island. *Bulletin of the National Institute for Rural Engineering* (Japan), 52, 59–110. https://doi.org/10.24514/00002251 (values of the cutoff wall of the Komesu subsurface dam, and Eq. (23), which splits the section at the crest and adds the two flows)
[^shirahata24]: Shirahata, K., Fukumoto, Y. and Yoshimoto, S. (2024): An attempt to develop of a method for estimating the hydraulic conductivity of subsurface barrier wall considering the reflection of groundwater tidal response (in Japanese). *Abstracts of the 2024 (73rd) Annual Meeting of the Japanese Society of Irrigation, Drainage and Rural Engineering*, [8-38]. https://soil.en.a.u-tokyo.ac.jp/jsidre/search/PDFs/24/[8-38].pdf
[^shirahata25]: Shirahata, K., Yoshimoto, S. and Fukumoto, Y. (2025): Method for the function monitoring of coastal underground irrigation dams. *4th World Irrigation Forum*, Kuala Lumpur, 7–13 September 2025, ST-1.1, W.1.1.01.
[^nielsen97]: Nielsen, P., Aseervatham, R., Fenton, J. D. and Perrochet, P. (1997): Groundwater waves in aquifers of intermediate depths. *Advances in Water Resources*, 20, 37–43. https://doi.org/10.1016/S0309-1708(96)00015-2
