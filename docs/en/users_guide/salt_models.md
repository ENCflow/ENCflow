# Fresh and salt water models (supplement to the fresh and salt water chapter)

> English mirror of docs/users_guide/salt_models.md. The Japanese file is the master copy.

[Back to the fresh and salt water chapter](salt.md) | [Back to the user's guide index](../users_guide.md)

This page explains how the [fresh and salt water chapter](salt.md) (fn_salt) approximates the relation between
seawater and fresh water. It first covers what does not depend on the method of computation, the sharp interface and
the Ghyben–Herzberg relation (§1) and the tidal response of coastal aquifers (§2), then the devices used to represent
them on ENCflow's plane 2D, single-layer grid (§3–§10; the theory of salt wedges in river mouths is at the beginning of
§4), the usage that follows from them (§11) and the limits (§12). The
settings and how to read the outputs are on the chapter page. The implementation is in `src/m_saltwater.f90` (the
subsurface lateral flow is shared with `src/m_gwflow_lateral.f90`); the history of the design and of its verification
is in developer.md §47, §146, §149, §151, §154, §196 and §266 (in Japanese).

**Key points**

- Taking fresh water and seawater as two layers that do not mix (the sharp-interface approximation), the interface
  under fresh water at rest lies at a depth of about 40 times the fresh-water head above sea level (the
  Ghyben–Herzberg relation; a density difference of 2.5 %). In plane 2D, the flow is described by the thicknesses of
  fresh and salt water and two heads (the fresh-water head, and the salt-water head that includes the tilt of the
  interface).
- Tidal variations travel inland through the aquifer with an amplitude that decays exponentially with distance and a
  phase that lags in proportion to distance (the solution of Jacob and Ferris). The decay and the lag are set by the
  same coefficient, so the diffusivity of the aquifer can be back-calculated from the amplitude ratio and the time lag
  at an observation well (the tidal method).
- In a river mouth with a weak tide, salt water dives under the fresh water and stops where it balances the river flow (a
  salt wedge). The thickness of the fresh water left at the mouth depends on the discharge alone; the length of the wedge
  depends on the discharge and the friction at the interface.
- ENCflow keeps the surface water depth and the subsurface storage as fresh + salt totals and tracks the thickness of
  the salt water at their bottom. The subsurface total flow is the lateral flow of the groundwater chapter itself, with
  only the buoyancy term of the salt water added. The surface salt layer moves by being carried by the flow and by
  creeping along the bottom, and the latter is capped at the limit of a two-layer flow. The surface–subsurface exchange
  and the transfer by structures split fresh and salt water by rules (own simplification).
- Rules of thumb: resolve the radius of a freshwater lens with 10 cells or more, and spin up until the salt-water
  volume settles. Show salinization right below a river bed as a range with 1 and 2 of `f_salt_exch`, and calibrate a
  salt wedge in an estuary with `salt_ni` and `salt_alpha` on observations. The effective coast for the tide is the
  centre of the sea cell.
- Limits: the interface is always sharp, and vertical flow, mixing of the layers and salinity are not represented. A
  freshwater lens has an error of a few percent roughly proportional to the grid spacing, and a salt wedge comes out about
  1.5 cells too long. A cutoff wall is represented by a step in the base without leakage, or by the resistance of a thin wall.

**Contents**

1. [Basic equations: the sharp interface and the Ghyben–Herzberg relation](#1-basic-equations-the-sharp-interface-and-the-ghybenherzberg-relation)
2. [Tidal response of coastal aquifers](#2-tidal-response-of-coastal-aquifers)
3. [Inside a cell: the totals and the salt layers within them](#3-inside-a-cell-the-totals-and-the-salt-layers-within-them)
4. [Surface salt layer: carried by the flow and creeping along the bottom](#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom)
5. [Subsurface salt zone: the total flow and the buoyancy term](#5-subsurface-salt-zone-the-total-flow-and-the-buoyancy-term)
6. [Subsurface sea boundary](#6-subsurface-sea-boundary)
7. [Exchange between the surface and the subsurface (f_salt_exch)](#7-exchange-between-the-surface-and-the-subsurface-f_salt_exch)
8. [The weight of the salt layer of ponded water](#8-the-weight-of-the-salt-layer-of-ponded-water)
9. [Transfer by structures (f_salt_struct)](#9-transfer-by-structures-f_salt_struct)
10. [Keeping the salt-water volume, and the part that disappears](#10-keeping-the-salt-water-volume-and-the-part-that-disappears)
11. [Using ENCflow](#11-using-encflow)
12. [Accuracy and limits](#12-accuracy-and-limits)
13. [Changes that altered results (for comparing with earlier versions)](#13-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. Basic equations: the sharp interface and the Ghyben–Herzberg relation

![The Ghyben–Herzberg relation and the freshwater lens of an island](../../figs/salt_gh_en.svg)

**Sharp-interface approximation.** Fresh water and seawater are taken not to mix but to meet at a sharp
interface[^bear79]. Real aquifers have a transition zone of finite width (a few metres to tens of metres) created by
dispersion; the approximation takes the middle of that zone as the interface.

**The Ghyben–Herzberg relation.** When fresh water at rest floats on salt water, the weights of the fresh-water column
and the salt-water column balance at the depth $`z`$ of the interface (below sea level). With $`h_f`$ the fresh-water
head above sea level,

```math
\rho_f\,(h_f + z) = \rho_s\,z
\quad\Rightarrow\quad
z = \frac{h_f}{\varepsilon},
\qquad
\varepsilon = \frac{\rho_s - \rho_f}{\rho_f}
```

For seawater (1025 kg/m³) and fresh water (1000 kg/m³), $`\varepsilon = 0.025`$, and the interface lies at a depth of
about 40 times the fresh-water head. If the water table of an island is 1 m above sea level, the fresh water reaches
40 m below sea level.

**Driving heads.** Fresh water flows down differences of the fresh-water head $`\Phi_f = \eta`$, and salt water down
differences of the following $`\Phi_s`$ ($`\zeta`$ is the elevation of the interface).

```math
\Phi_s = \eta + \varepsilon\,\zeta
```

$`\Phi_s`$ is the pressure of the salt water at the interface converted to a fresh-water head and weighted by
density. The pressure at the interface is the weight of the fresh-water column, $`\rho_f g(\eta - \zeta)`$, so the
salt-water head is $`h_s = \zeta + (\rho_f/\rho_s)(\eta - \zeta)`$, and multiplying it by $`1 + \varepsilon`$ gives
$`\Phi_s`$. If the interface is at the Ghyben–Herzberg position, $`\Phi_s`$ is everywhere the same as in the sea,
$`(1+\varepsilon)\,\eta_{sea}`$, and the salt water does not move. Even with a horizontal water level, a tilted
interface creates differences in $`\Phi_s`$, and the salt water moves in the direction that flattens the interface
(the motion seen when the partition of a pool is removed: the salt water dives along the bottom and the two waters
separate into an upper and a lower layer).

**Plane 2D (Dupuit approximation).** Vertical flow is neglected, and each point holds only the thicknesses $`b_f`$ and
$`b_s`$ of the fresh and salt water. The discharge is the hydraulic conductivity × the thickness × the gradient of
the head.

```math
q_f = -K\,b_f\,\nabla\Phi_f, \qquad q_s = -K\,b_s\,\nabla\Phi_s
```

These are the same equations as the two zones of the SWI2 package of MODFLOW[^bakker13], an approximation for flows
over distances much larger than the thickness of the aquifer. For the steady freshwater lens of an island these
equations have an exact solution (the discharge potential of Strack[^strack76]).

## 2. Tidal response of coastal aquifers

![Tidal response of a coastal aquifer](../../figs/salt_tide_en.svg)

**The linear solution.** Take an aquifer of uniform thickness that meets the sea at a vertical coast, with the sea
level varying as $`A\sin\omega t`$. If the fluctuation of the water table $`\eta`$ is small compared with the saturated
thickness $`b`$, the groundwater equation can be linearised into a diffusion equation ($`T`$ is the transmissivity =
hydraulic conductivity × saturated thickness, and $`S`$ the storage coefficient; the specific yield in an unconfined
aquifer).

```math
S\,\frac{\partial\eta}{\partial t} = T\,\frac{\partial^2\eta}{\partial x^2},
\qquad
D = \frac{T}{S}
```

For an aquifer extending infinitely inland from the coast, the periodic solution, with $`x`$ the distance from the
coast, has the following form[^jacob50][^ferris51].

```math
\eta(x,t) = A\,e^{-kx}\sin(\omega t - kx),
\qquad
k = \sqrt{\frac{\omega}{2D}}
```

The amplitude decays inland as $`e^{-kx}`$, and the phase lags by $`kx`$. The distance over which the amplitude halves
is $`\ln 2/k \approx 0.69/k`$, and the time lag is $`kx/\omega`$.

**The tidal method.** The logarithm of the amplitude ratio and the phase lag are both proportional to distance, and
both have the slope $`k`$. Measuring the amplitude ratio $`A_x/A`$ and the time lag $`t_{lag}`$ at an observation well
at a distance $`x`$ from the coast, with $`t_0`$ the tidal period, the diffusivity can be back-calculated from[^ferris51]

```math
D = \frac{\omega\,x^2}{2\,\ln^2(A/A_x)} = \frac{t_0\,x^2}{4\pi\,t_{lag}^2}
```

If the values from the two expressions disagree, that is a clue that the assumptions of the linear solution (a uniform
aquifer, horizontal flow, a vertical coast, a small amplitude) do not hold.

**Estimate.** For an aquifer with a hydraulic conductivity of 1×10⁻² m/s, a saturated thickness of 20 m and a specific
yield of 0.2 ($`D`$ = 1 m²/s) under the M2 tide (period 12.42 hours), $`1/k`$ = 119 m. The amplitude halves every 83 m,
and the tide arrives 1.98 hours later every 119 m.

**When the assumptions break down.**

- If there is a boundary inland that passes no water (a cutoff wall or a rise of the base), the reflected wave is
  superposed. The amplitude at a closed boundary at a distance $`L`$ from the coast is
  $`A/\lvert\cosh((1+i)kL)\rvert`$, which for $`kL \gg 1`$ is twice the solution for the semi-infinite aquifer
  ($`2Ae^{-kL}`$).
- If the amplitude is large compared with the saturated thickness, the aquifer is thicker at high tide and passes
  water more easily, so the mean water level inland rises above the mean sea level[^philip73].
- If the coast slopes, as on a sandy beach, the shoreline moves with the tide, a seepage face forms on the beach at ebb
  tide, and the water table stays above the sea level. The response differs from the solution for a vertical
  coast[^nielsen90].
- If the aquifer is thick or lets little water through vertically, vertical flow matters and the lag becomes smaller than
  in the solution above. Depth-averaged equations represent tides well enough in an isotropic aquifer when
  $`S_y\,\omega\,b/K`$ ($`b`$ is the saturated thickness) is smaller than about 0.2[^nielsen97]. According to the equation for the
  wave number with vertical flow in the same paper, when this value is 1 the lag per unit distance is 0.81 times that of
  the solution above, and the decay of the amplitude 1.13 times. When it is 3.4, they are 0.33 and 1.09 times. If the vertical
  conductivity is smaller than the horizontal one, use the vertical one as $`K`$ here (stretching the vertical coordinate turns the
  equation into that of an isotropic aquifer). The amplitude changes less than the lag, so when the two values disagree for this
  reason, the diffusivity found from the amplitude ratio is the more reliable one. In the example
  [subsurface_dam](../../../examples/subsurface_dam/en/README.md), compared with observations at a subsurface dam in Okinawa, the lags of
  a calculation fitted to the amplitudes are about 2 hours too long. Vertical flow is one possible reason.

## 3. Inside a cell: the totals and the salt layers within them

![Inside a cell](../../figs/salt_column_en.svg)

The ENCflow grid is plane 2D, and each cell holds the depth of the surface water $`h`$ and the subsurface storage of
the soil layer $`h_g`$. The fresh and salt water layers keep these unchanged as the **totals of fresh and salt
water**, and track the thickness of the salt water at the bottom as a **part** of them.

| Quantity | Meaning | Output |
|---|---|---|
| $`h`$, $`h_g`$ | the totals. The shallow-water and groundwater computations move them with the same equations as in a run without salt water (underground, the buoyancy term $`q_b`$ and the weight of the salt layer of ponded water are added; [§5](#5-subsurface-salt-zone-the-total-flow-and-the-buoyancy-term), [§8](#8-the-weight-of-the-salt-layer-of-ponded-water)) | H, Hg |
| $`h_{ss}`$ | thickness of the salt layer at the bottom of the surface water ($`\le h`$) | Hss |
| $`h_{gs}`$ | the salt zone at the bottom of the subsurface storage (column-equivalent depth; $`\le h_g`$) | Hgs |

With the soil depth $`s_d`$ and the specific yield $`s_y`$, the elevations of the subsurface interface and of the
water table are

```math
\zeta = z - s_d + \frac{h_{gs}}{s_y},
\qquad
\eta = z - s_d + \frac{h_g}{s_y}\ \ (+\,h\ \text{if the soil is full})
```

In a cell whose soil is full, the level of the ponded water is itself the groundwater head (river channels and
flooded areas).

**Why this representation.** It lets the shallow-water and groundwater computations be used as they are, and reduces
the salt water to tracking "how many metres at the bottom of the total are salt". Runs without the fresh and salt
water layers do not change by a single bit, and the extra cost when they are enabled stays small. In exchange, it
assumes that fresh and salt water do not mix within the total (continuous concentrations and brackish water are not
represented; [§12](#12-accuracy-and-limits)). To follow the salinity itself, use the [water quality](wq.md) chapter.

## 4. Surface salt layer: carried by the flow and creeping along the bottom

### A salt wedge in balance with the river flow

![Salt wedge in a river mouth](../../figs/salt_wedge_en.svg)

In a river mouth with a weak tide, seawater dives under the fresh water of the river and stops where it balances the
river flow (a salt wedge). Take a river with a uniform depth $`H`$ and a flat bed, in which fresh water flows to the sea
with the discharge $`q`$ per unit width over salt water at rest. The fresh water is $`h_1`$ thick and the salt water
$`h_2`$ ($`h_1 + h_2 = H`$), and $`g' = \varepsilon g`$ (0.245 m/s² for seawater and fresh water).

**Thickness of the fresh water left at the mouth.** In a two-layer flow, the limit at which waves on the interface can no
longer travel upstream is set by the composite Froude number $`G`$[^armi86] ($`u_1`$ and $`u_2`$ are the velocities of the
fresh and the salt water).

```math
G^2 = \frac{u_1^2}{g'h_1} + \frac{u_2^2}{g'h_2} = 1
```

The flow passes this limit at the mouth, where the river opens to the sea[^geyer11]. With the salt water at rest
($`u_2 = 0`$, $`u_1 = q/h_1`$), the thickness of the fresh water left at the mouth depends on the discharge alone.

```math
h_{1c} = \left(\frac{q^2}{g'}\right)^{1/3}
```

The thickness of the fresh water offshore has no influence upstream of the mouth. When $`h_{1c}`$ exceeds the depth
($`q > H\sqrt{g'H}`$), the salt water cannot enter the river.

**Length of the wedge.** Inside the wedge, the slope of the interface, which pushes the salt water upstream, balances the
friction at the interface and the slope of the water surface. With the friction at the interface given by a friction
coefficient $`C_i`$, the length $`L`$ in a channel of width $`b`$ and depth $`H`$ carrying the discharge $`Q`$ can be
estimated from the following equation[^schijf53].

```math
L = \frac{H}{20\,C_i}\left(F_i^{-2} - 10 + 15\,F_i^{2/3} - 6\,F_i^{4/3}\right),\qquad F_i = \frac{Q}{b\,H\sqrt{g'H}}
```

$`C_i`$ is of the order of 10⁻⁴–10⁻³ ((1–5)×10⁻⁴ in an analysis of a strongly stratified estuary[^geyer11]). The length
varies strongly with the discharge. In a river 4 m deep and 120 m wide with $`C_i`$ = 10⁻³ it is 3.4 km at 100 m³/s and
0.44 km at 200 m³/s (an estimate). Where the bed rises above the sea level, the wedge stops before that point.

**Speed at which salt water dives under fresh water.** When a gate between salt water and fresh water is removed, the salt
water advances along the bed and the fresh water along the surface, in opposite directions. Each layer is about half the
depth thick, and in an ideal flow that loses no energy the front moves at $`0.5\sqrt{g'H}`$ (0.49 m/s in 4 m of
water)[^benjamin68]. Experiments give values a few percent lower[^shin04].

All of this assumes that fresh and salt water do not mix. In river mouths with a strong tide the interface breaks up, the
layers mix, and the wedge does not keep its shape.

### The surface salt layer in ENCflow

![The three rules of the surface salt layer](../../figs/salt_surface_en.svg)

The momentum equations of the shallow-water flow are not changed. The salt layer $`h_{ss}`$ moves in the following
two ways.

- **Carried by the flow (advection)**: the salt water through an edge = the discharge × the face concentration ×
  $`\alpha`$. The face concentration is the upwind concentration $`h_{ss}/h`$ corrected with the concentrations of the
  upwind and downwind cells (the default link-wise MUSCL;
  [advection §7](advection.md#7-advection-scheme-of-the-scalar-transport-f_scalar_scheme)). $`\alpha`$ is `salt_alpha`
  (default 1 = proportional to the concentration); values of 0.5–1 represent the bottom layer being carried less by the
  flow (a value set by calibration). $`\alpha`$ also applies to water entering from sea cells, so with
  $`\alpha < 1`$ only the fraction $`\alpha`$ of the seawater running up becomes salt water. Water leaving a cell that
  is entirely salt is also salt only in the fraction $`\alpha`$, so the remaining salt layer exceeds the depth and the
  excess disappears in the consistency clamp
  ([§10](#10-keeping-the-salt-water-volume-and-the-part-that-disappears)).
- **Creeping along the bottom (bottom gravity current)**: a tilted interface makes the salt water creep toward the lower
  side, and the same amount of fresh water returns the other way. The depth does not change. The driving head is
  $`\Phi_s = (z + h) + \varepsilon\,(z + h_{ss})`$.

**Equation of the flow along the bottom.** By default (`f_salt_current = 1`), each edge remembers the discharge $`q_x`$ per
unit width in the direction in which the salt water moves, and advances it with the following equation ($`h_1`$ and
$`h_2`$ are the thicknesses of fresh and salt water at the edge, $`H = h_1 + h_2`$, $`r`$ the distance along the edge and
$`n_i`$ the roughness of the interface, `salt_ni`).

```math
\frac{\partial q_x}{\partial t} = -\,g\,h_2\,\frac{h_1}{H}\,\frac{\partial \Phi_s}{\partial r}
\;-\; g\,\frac{h_1}{H}\,\frac{n_i^2\,|q_x|\,q_x}{h_2^{7/3}}
```

The first term on the right is the driving force and the second the friction at the interface, of the Manning type.
$`h_1/H`$ expresses that the fresh layer is accelerated the other way as well. It applies the local inertial
approximation of the shallow-water flow[^bates10] to the exchange flow of two layers; the combination is our own
(developer.md §266, in Japanese).

**Cap on the discharge.** The velocities of the layers follow from the depth-averaged velocity $`U`$ and $`q_x`$ as
$`u_1 = U - q_x/h_1`$ and $`u_2 = U + q_x/h_2`$. A $`q_x`$ beyond $`G^2 \le 1`$ is held at the limit. This cap sets the
thickness of the fresh water left at the mouth, so the thickness of the fresh water offshore does not have to be given.
Internal bores and breaking are not solved.

**Damping of waves on the interface.** When salt water suddenly starts to move in still water, waves that go up and down
from cell to cell remain on the interface behind the advancing front (the local inertial approximation is known to become
unstable easily where the friction is low[^almeida12]). To damp them, a term proportional to the rate at which the salt
layer thickens is added to the $`\Phi_s`$ of the driving force ($`\Delta r`$ is the distance to the centre of the
neighbouring cell).

```math
0.1\,\frac{\Delta r}{c}\,\varepsilon\,\frac{\partial h_{ss}}{\partial t},\qquad c = \tfrac{1}{2}\sqrt{g'H}
```

It becomes 0 once the thickness of the salt water stops changing, so the length and the shape of an arrested wedge are not
affected. The coefficient 0.1 was chosen by trial runs and cannot be changed in the settings (our own;
developer.md §266, in Japanese).

**Difference from the theory.** From the condition that the salt water stands still ($`U h_2 + q_x = 0`$), the shape of the
wedge in a river with a flat bed follows from the equation below ($`n`$ is the roughness of the bed; `salt_alpha` = 1). The
length of the wedge is the distance obtained by integrating from $`h_2 = H - h_{1c}`$ at the mouth to 0.

```math
\varepsilon\,\frac{dh_2}{dx} = \left(\frac{q}{H}\right)^2\left[\frac{n_i^2}{h_2^{4/3}} + \frac{n^2}{H^{4/3}}\right]
```

Expressed as $`C_i`$, the friction at the interface is $`C_i = g\,n_i^2/h_2^{1/3}`$, and `salt_ni` = 0.01 corresponds to
6×10⁻⁴ for 4 m of salt water. In the computations, the thickness of the fresh water at the mouth agrees with $`h_{1c}`$
within 1 %, and the tip of the wedge lies about 1.5 cells upstream of this equation. The front of salt water released
from a gate moves at $`0.40\sqrt{g'H}`$, 80 % of the ideal flow ([test/saltwedge](../../../test/saltwedge/en/README.md)).

**Boundary with the sea.** The same flow acts on the edges with sea cells (the sea mask). A sea cell is taken as water that
is entirely salt down to the ground of the neighbouring land cell, because the depth of the water column of a sea cell
(`hsea0` of the tide) is an apparent value, not the depth of the sea bed.

**Sill.** Only the salt water above the sill — the higher of the two ground elevations, or the crest of a levee or
seawall virtual wall if there is one — crosses an edge by the gravity current. Even with salt water and fresh water on
the two sides of a wall, the salt water does not cross while the interface is below the crest. The lowering of the
crest over time by a breach is not followed by the gravity current (the salt water carried by the water through the
breach passes by advection).

**Passage width.** The flow is divided over the edges in eight directions, and the passage width of an edge blocked by a
bank, or by a sill higher than the salt surface, is returned to the neighbouring edges. The widths between the two banks
add up to the width of the river for a river along the grid axes and for one at 45 degrees. For other directions they are
a little smaller: at 15–35 degrees, 0.84–0.85 of the width for a river one cell wide, 0.94–0.96 for three cells and
0.98–0.99 for ten.

**Caps on the receiving and sending sides.** A receiving cell takes salt water only up to its free capacity (depth − salt
layer), and a sending cell gives no more salt water than it holds. Both are counted on the total over all directions at
once, so the salt layer stays between 0 and the depth even when water that is entirely salt flows (storm-surge and tsunami
inundation). In cells with a building porosity (fn_gv) and with a subgrid channel width (fn_width), the passage ratio of
the edges and the width cap are counted in the same way as for the water.

**Channels with a cross-section shape.** In cells with a cross-section shape σ ([channel models](channel_models.md) §3) the
thickness of the salt layer (the output `Hss` and the initial value `salt_hss0`) is the volume of the salt water divided by
the plan area of the channel (the rectangular-equivalent thickness). The salt water fills the section from its lowest,
narrow part, so the interface lies higher than this thickness. The bottom current uses the height of the interface for the
head and the sill, and the cross-sectional area of the layers for the discharge and its cap (the area at an edge is the
mean of the two cells, as in the shallow-water flow). In trial runs of a river one cell wide with a triangular section, in
flows not strong enough to push the salt water out, the height of the salt water at the mouth agrees with the theory within
2 %, and the length of the wedge approaches the theory as the grid is refined.

**The form without inertia (`f_salt_current = 0`).** A single equation of the diffusion type with the discharge
$`q_x = (1/n_i)\,h_{se}^{5/3}\sqrt{|\Delta\Phi_s|/\Delta r}`$ ($`h_{se}`$ is the thickness of the salt water above the
sill; linearised where $`|\Delta\Phi_s|`$ is smaller than `salt_eps_h`, with the time step split into up to
`salt_nsubmax` parts). It does not act toward sea cells and has no cap on the discharge, so it cannot represent a salt
wedge in a river mouth (without a tide, no salt water enters the river). Use it to reproduce earlier results. Its limit on
the sending side is per edge, so when one cell sends to several edges at once the salt layer can become slightly negative
([handoff 00aq](../../handoff/00aq.md)).

**Limits.** Internal bores and breaking, and the mixing at the boundary of the layers (generation of brackish water) are
not represented. The length of a salt wedge depends on `salt_ni` and `salt_alpha`, so applying the model to a real river
needs calibration against observations.

## 5. Subsurface salt zone: the total flow and the buoyancy term

![The subsurface salt zone](../../figs/salt_gwflow_en.svg)

Summing the equations of the two zones gives

```math
q_f + q_s = -K\,b\,\nabla\eta \;-\; K\,b_s\,\varepsilon\,\nabla\zeta
```

($`b = b_f + b_s`$). The first term on the right is exactly the lateral flow of the [groundwater](gwflow.md) chapter
(moving the total by differences of the fresh-water head $`\eta`$; f_gwlateral=1). The fresh and salt water layers
only move $`h_{gs}`$ with the flux $`q_s`$ of the salt zone and add the second term (the buoyancy term $`q_b`$) to the
total $`h_g`$. The implicit flux of fresh water (total − salt) agrees with $`q_f`$ of the two-zone equations. For this
reason f_salt_gw=1 requires f_gwlateral=1 and shares its hydraulic conductivity and specific yield.

**Evaluated on the same state.** The head of the salt zone is evaluated on the state just before the lateral flow of
layer 1 (a copy). If the head of the same cell differed between the total and the salt zone, the salt water could not
keep up with the total flow at a seepage face (the boundary between full cells with surface water and cells that are
not full, where the head switches by the ponded depth), and salt water would disappear. When the groundwater update
interval dt_gwflow is longer than dt, the salt water is also processed at the same interval with the same effective
time step.

**Water leaving a cell has the composition of the upwind cell.** When the total and the salt water flow in the same
direction, the thickness of salt water through an edge is the passing thickness of the total × the salt fraction of
the upwind cell. Only salt water leaves a cell that is entirely salt, so fresh water that is not there never leaves.
In the opposite case (where salt water enters against the flow of fresh water, as at an intrusion front), the mean of
the salt thicknesses of the two sides is capped by the upwind side. This rule of leaning toward the upwind composition
slightly overestimates the passing thickness of fresh water and is the source of the first-order error that makes the
gradient of the discharge potential of a freshwater lens gentler (the curvature at the centre smaller)
([§12](#12-accuracy-and-limits)).

**The same cap and passage widths as the total.** The cap of the limit form (f_gwbed = 1) of the
[river-bed exchange capacity](gwflow.md) (f_gwbed) also applies, in the same form (capacity × passage width × passing
salt thickness), to the flux of the salt zone at the boundary between river and non-channel cells. In the leakance form
(f_gwbed = 2), the flux of the salt zone is multiplied by the same series-resistance factor λd⊥/(λd⊥ + K) as the total
(keeping the ratio of total and salt on the same edge; [groundwater models](gwflow_models.md) §9). The reallocation of
diagonal passage widths blocked at the edge of the domain (f_gw_opening) also uses the same table as the total.

**Thin cutoff wall (f_gwwall).** At an edge where a wall stands between two cells, the flux of the salt zone is multiplied by a
factor of the same form as for the total, $`F = r + (1 - r)f`$ ($`f`$ is the factor for the resistances of the aquifer and the wall
in series; [groundwater models](gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1) §10). For the total, $`r`$ is the fraction of the
groundwater above the crest on the side with the higher head; for the salt zone it is the fraction of the salt water above the
crest on the side with the higher Φs. If the interface is lower than the crest, only the leakage of the wall lets salt water
through, and the fresh water above the crest flows as if there were no wall. This is our own simplification (developer.md §235, in
Japanese).

**Steps in the aquifer base (f_salt_sill).** When the aquifer bases of neighbouring cells differ by a step (as when the
cutoff wall of a subsurface dam is represented by raising the base of the wall cells to the crest), the face of the
step passes no water, so of the water in the lower cell, the part below the higher base cannot pass the edge. With
`f_salt_sill = 1`, at an edge where the base on the upwind side of the salt water is lower than the other base,

- the salt water that passes is limited to the salt water above the higher base on the upwind side (thickness = salt
  thickness − step);
- at an edge where the total flows the same way, the passing thickness of the total is multiplied by the salt fraction
  of the water above the higher base (the "composition of the water leaving a cell" above becomes the composition of
  the water above the higher base);
- the dryness test and the limiting of overshoot also use the thickness of salt water above the higher base.

The formula of the total flow (the lateral flow of [groundwater](gwflow.md)) is not changed (the buoyancy term $`q_b`$
added to the total is computed from the salt thickness reduced by the step, so the difference in the distribution of
salt water acts on the total through the buoyancy term). Capping the passing
thickness of the total at the height of the step would make both edges of a wall one cell wide thin, and the resistance
to flow over the wall would be twice the estimate by the harmonic mean over half cells. The default (0) formula has a
thick edge into the wall and a thin edge out of it, so the combined resistance is of the same size as that estimate.
With the default 0, the salt water does not see the step either, as for the total, so as long as Φs in the cell next to
the wall is higher than in the wall cell, salt water below the crest also crosses the wall in proportion to the
composition. It stops when Φs on the two sides become equal (in [test/gwsill](../../../test/gwsill/en/README.md) the
salt surface next to the wall falls to 0.93 m below the crest and stops; with 1 it stops at the crest). This is our
own simplification (developer.md §154, in Japanese).

## 6. Subsurface sea boundary

![The subsurface sea boundary](../../figs/salt_seabc_en.svg)

The cells of the sea mask ([Tide and sea surface](tide.md)) are a prescribed head with water level = tide level and
entirely salt. The salt-water head of the sea is $`\Phi_s = (1+\varepsilon)\,\eta_{sea}`$
($`\zeta_{sea} = \eta_{sea}`$), and between the sea and the land cells next to it

- **salt water** is exchanged in both directions according to the difference of $`\Phi_s`$ (tidal variations enter
  the boundary head directly);
- **fresh water** only flows out to the sea, when the landward head is higher than the tide level (there is no fresh
  water in the sea).

**Passing thickness.** The mean of the layer thicknesses of the two sides, capped by the upwind side. For fresh water
it is the mean of the landward fresh thickness and 0 on the sea side, that is, half the landward thickness. In the
Dupuit–Ghyben–Herzberg solution of an island freshwater lens the fresh thickness falls to 0 at the coast, so using the
landward fresh thickness itself would double the conductance of the boundary and make the lens too thin.

**Preventing overshoot.** The exchange in one step is capped by the amount that equalises the heads of the two sides,
by the capacity of the receiving side and by the stock of the sending side.

**Ponded coastal cells.** Land cells whose soil is full (from seepage, for example) are evaluated with the same copied
head as the lateral flow of the salt zone in [§5](#5-subsurface-salt-zone-the-total-flow-and-the-buoyancy-term), and
if the ponded water has a salt layer, its weight is added as well ([§8](#8-the-weight-of-the-salt-layer-of-ponded-water)).
If the head of the same cell differed between the lateral flow and the sea boundary, a circulation would form in which
salt water that entered from the sea goes round inland and leaves from another coast, and the inland interface would
come out higher than the Ghyben–Herzberg relation.

**How the tide propagates.** Tidal variations enter the aquifer only through the head of the sea boundary, and
within the aquifer they travel by the total lateral flow and the buoyancy term
([§5](#5-subsurface-salt-zone-the-total-flow-and-the-buoyancy-term)). In an aquifer saline throughout, the top of the
salt water coincides with the water table, so the total flow becomes $`K(1+\varepsilon)\,b\,\nabla\eta`$ and the
diffusivity of [§2](#2-tidal-response-of-coastal-aquifers) is $`D = K(1+\varepsilon)\,b/S_y`$ (2.5 % larger than the
value for fresh water alone; salt water flows a little more for the same head difference). The amplitude decay and the
phase lag agree within 1 % with the solution of §2 for this $`D`$, and the effective coast is the centre of the sea
cell, half a cell offshore of the outer edge of the land ([test/gwtide](../../../test/gwtide/en/README.md)). When the
top of a coastal cell holds fresh water, the amplitude near the coast is about 3 % smaller than the solution (example
[tidal_aquifer](../../../examples/tidal_aquifer/en/README.md); [handoff 00ay](../../handoff/00ay.md)).

**Limits.**

- Sea cells are always entirely salt and have no upper layer of river water spreading offshore. The different weight of
  the salt water makes the groundwater head differ from that under the computed sea just outside a river mouth (which
  carries river water on top), but little salt water passes under the boundary (1,000 m³ or less in 20 days in the example
  [estuary_barrage](../../../examples/estuary_barrage/en/README.md)).
- In the land cells next to the sea, even in the steady state, salt water comes in from the sea and goes out again
  within the same step (about 1.5 % of the outflow of fresh water to the sea on a circular island). In cells that are
  not ponded, this is because the sea boundary and the lateral flow of the salt zone evaluate the head of the same cell
  at different moments. The net is zero, but `in_sea_gw_m3` and `out_sea_gw_m3` of the ledger keep growing in the
  steady state, and the salt-water volume takes longer to settle.
- In a land cell at a corner where the edge of the computational domain (outside the domain mask) meets the sea, the
  conductance of the exchange with the sea is 5/6 (the exchange with the sea does not move the share of a diagonal
  blocked outside the domain to the axial edges). This does not happen on an island surrounded by sea on all sides.

## 7. Exchange between the surface and the subsurface (f_salt_exch)

![Exchange between the surface and the subsurface](../../figs/salt_exch_en.svg)

For the water exchanged between the surface (river channels, ponded water) and the soil layer — vertical infiltration
([Green-Ampt](gwflow.md) and bucket, including the replacement by the river-bed exchange capacity) and the seepage of
the part exceeding the capacity — the groundwater computation sets the total amount. The fresh and salt water layers
split it into fresh and salt water (own simplification). When both the surface and the subsurface salt layers are
used, the default is f_salt_exch = 1.

| f_salt_exch | Infiltration | Seepage | Role |
|---|---|---|---|
| 1 (default) | the bottom salt water first | the upper fresh water of the aquifer first (salt water only for what the fresh water cannot supply) | consistent with the sharp interface. Salinization right below the river bed is on the high side |
| 2 | the bottom salt water first | mixed in the salt fraction before seepage, $`h_{gs}/h_g`$ | lower-bound sensitivity case |
| 0 | counted as fresh water | counted as fresh water | for comparison with the salinization via the river switched off |

Salt water that enters the ground is moved at once to the bottom of the aquifer (immediate replacement). With 1 the
exchange becomes one-directional — "salt water enters from the river bed at high tide, and the upper fresh water of
the aquifer leaves at low tide" — and the aquifer right below a bed carrying the wedge can become entirely salt within
days to tens of days. In reality, part of the infiltrated salt water mixes and returns before it sinks, so 1 is on the
high side. 2 is the limit of that (mixing and returning), and computing both 1 and 2 shows the size of the
salinization via the river as a range. With 0, salt water in excess of the total disappears
([§10](#10-keeping-the-salt-water-volume-and-the-part-that-disappears)).

Evapotranspiration, percolation into layer 2 (f_gwlayer2) and exchange with the conduit layer are outside this split
and are treated as fresh water.

## 8. The weight of the salt layer of ponded water

![The weight of the salt layer of ponded water](../../figs/salt_load_en.svg)

In a cell whose soil is full and ponded, the pressure at the bottom of the ponded water pushes on the groundwater. If
there is a salt layer $`h_{ss}`$ at the bottom of the ponded water, that pressure is

```math
\rho_f g\,(h - h_{ss}) + \rho_s g\,h_{ss} = \rho_f g\,(h + \varepsilon\,h_{ss})
```

and, converted to a fresh-water head, it is higher by $`\varepsilon\,h_{ss}`$ than when all the ponded water is
counted as fresh. When both the surface and the subsurface salt layers are used, this amount is added to the
groundwater head of the cell (with the salt-layer thickness capped at the depth). The value is computed at the same
time as the copy taken just before the lateral flow of layer 1, and the lateral flow of the total, the subsurface salt
zone and the sea boundary all use the same value.

- If the ground is entirely salt, $`\Phi_s = \eta + \varepsilon\,(z + h_{ss})`$, which has the same form as the
  driving head of the bottom gravity current at the surface. The $`(1+\varepsilon)\,\eta_{sea}`$ of the sea cells is
  the case $`h_{ss} = h`$.
- Under a river bed carrying a salt wedge, a 3 m salt layer of seawater raises the head by 0.075 m. It acts on the
  groundwater flow from under the river bed toward the banks.
- It is not added to vertical infiltration. The infiltration capacity of [Green-Ampt](gwflow.md),
  $`K_{sv}(1 + \psi_f n_e / F)`$, does not contain the ponded depth itself, so there is nothing to add the weight of
  the salt layer to. Channel cells under the leakance form of the river-bed exchange capacity (f_gwbed = 2) infiltrate
  with a formula that contains the ponded depth, $`K_b + \lambda h`$, when the river and the groundwater are
  disconnected, but it is not added there either (our own simplification). The weight of a seawater salt layer is at
  most 2.5 % of the ponded depth, and it nearly cancels
  against the lower hydraulic conductivity due to the viscosity of seawater, which is about 7.5 % higher than that of
  fresh water (20 °C, salinity 35 g/kg; Sharqawy et al.[^sharqawy10]).
- It is not added in runs without the subsurface salt zone (f_salt_gw = 0), a setting that treats the ground as fresh
  water.

## 9. Transfer by structures (f_salt_struct)

![Transfer by structures](../../figs/salt_struct_en.svg)

This chooses how much of the water carried by the pumps, culverts and diversions of [structures](structure.md) and by
the sinks of internal sources in [boundary conditions](boundary.md) is treated as salt water (own simplification).

- **0 (default)**: not carried. The water taken is treated as fresh, and the salt water stays on the intake side. The
  part by which the depth falls below the salt layer disappears (`lost_surf_m3` of the ledger).
- **1 (bottom first)**: the intake is taken to be at the bed of the channel, and of the depth taken, the part up to the
  thickness of the salt layer is carried as salt water. Used for runs that drain seawater through pumping stations and
  sluices. It is the counterpart of subsurface wells taking the upper fresh water of the aquifer first, and is
  consistent with the sharp interface that puts the salt water at the bottom.
- **2 (mixing ratio)**: of the water taken, only the salt fraction of the intake cell, $`h_{ss}/h`$, is salt water (a
  sensitivity case for water mixed as it is taken).

The salt water carried is added to the salt layer of the outlet cells with the same distribution as the water. The
part of structures without an outlet and of sinks leaves the system (`out_struct_m3` of the ledger). Pumps drawing
from retention ponds (rscap) and from the conduit continuum layer carry no salt water, and salt water that enters the
capture band of a dam or lake goes to `lost_surf_m3`.

## 10. Keeping the salt-water volume, and the part that disappears

The salt-water volume is conserved by each of advection, the flow along the bottom, the subsurface lateral flow, the sea
boundary, the exchange split and the transfer by structures (within relative 1e-13 in the closed-domain checks,
schematic experiments C1 and C4 of [test/salt](../../../test/salt/en/README.md); the relative 1.3e-5 and 2.4e-7 lost in
C2 and C3 are the consistency clamp described below and match `lost_surf_m3` of the ledger to the digits of the CSV).
Still, the salt water is part of the total, so when
the total falls below the salt layer, the salt water has to be reduced (the **consistency clamp**; $`h_{ss} \le h`$,
$`h_{gs} \le h_g`$). It happens in the following cases, and the volume removed is counted in `lost_surf_m3` and
`lost_gw_m3` of the ledger salt.csv (the columns of the ledger and the balance equations are in
[the ledger of the chapter](salt.md#ledger-saltcsv)).

- When the total falls below the salt water in the processes taken to remove fresh water only: evapotranspiration,
  withdrawals and absorption by ponds and dams, percolation into layer 2, exchange with the conduit layer, and
  infiltration and seepage counted as fresh water (f_salt_exch = 0, or a run with only one of the layers).
- When surface advection moves more salt water than water: water leaving a cell entirely of salt water with
  $`\alpha < 1`$ ([§4](#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom)), and the MUSCL face
  concentration of thin water (which can exceed the mean of the supplying cell).
- When the lateral flow of the subsurface salt zone delivers salt water beyond the subsurface storage of the receiving
  cell (the flux is capped only per edge on the sending side, with no cap on the receiving side;
  [handoff 00aq](../../handoff/00aq.md)).

With evaporation the salt actually stays and concentrates, but this model holds only the volume of salt water, so it
appears as the volume by which the salt layer shrank. To follow the salinity and the precipitation of salt, use
[water quality](wq.md).

## 11. Using ENCflow

Rules of thumb for setting up a run, derived from §1–§10 (the numbers are those of the checks and examples, and they
change with the target).

**Grid spacing.** The error in the gradient of the discharge potential of a freshwater lens is roughly proportional to
the grid spacing (2.75 % with the radius of a circular island resolved by 11 cells and 5.76 % with 5.5 cells;
[§12](#12-accuracy-and-limits)). To keep the error to a few percent, resolve the radius of the island or the lens with
10 cells or more. The resistance to flow over the crest of a cutoff wall changes with the grid spacing, whether the wall is
represented by a step in the base or by a thin wall.

**Length of the spin-up.** In the land cells next to the sea, salt water comes in from the sea and goes out again even
in the steady state ([§6](#6-subsurface-sea-boundary)), so the salt-water volume takes about ten times as long to settle
as the lens takes to form (in the check on a circular island, the volume, having nearly taken shape in 50 hours, still
slowly decreases by 4.4 %, and its change over the last 50 hours up to 600 hours is 4×10⁻⁷ of the volume;
[test/freshlens](../../../test/freshlens/en/README.md)). Run until `vol_gw_m3` of the ledger settles, and start the runs
to be compared from that saved state. A run with a moving coastline (land becoming sea with a sea-level rise) cannot be
restarted from a saved state with a changed sea mask, so run it from the beginning for each sea level
([§12](#12-accuracy-and-limits)).

**Range of the salinization via the river.** For the surface–subsurface exchange
([§7](#7-exchange-between-the-surface-and-the-subsurface-f_salt_exch)), the default 1 is on the high side and 2 on the
low side. For runs in which salinization right below the river bed matters, run both 1 and 2 and show the result as a
range (example [estuary_barrage](../../../examples/estuary_barrage/en/README.md)).

**Salt wedges in river mouths.** The length of a wedge varies strongly with the discharge of the river, so first estimate it
with the formula of [§4](#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom) and then choose the
extent of the computation and the grid.

- **Extent of the computation**: include the river farther upstream than the estimated length. If it is included up to
  where the bed rises above the sea level, the wedge stops before that point. When salt water has reached the cells at the
  upstream end where the discharge is given, the length of the wedge is set by the extent of the computation.
- **Position of the sea mask**: whether the mask starts at the mouth or the sea outside the mouth is computed and the mask
  lies beyond it, the length of the wedge hardly changes (2.5 % with the mask 480 m offshore in
  [test/saltwedge](../../../test/saltwedge/en/README.md)), because the thickness of the fresh water left at the mouth is
  set by the limit of the flow there. With the mask offshore, the fresh water in the cell at the mouth comes out about 6 %
  thinner.
- **Grid spacing**: the tip comes out about 1.5 cells too far upstream, so to represent the length of a wedge within 10 %,
  resolve it with 15 cells or more. One cell across the river is possible, but in a river oblique to the grid three or more
  are a good guide (passage width; §4).
- **Calibration**: when the position of the tip has been observed, match it with `salt_ni`. Compared with 14 observations
  at five river mouths and channels, `salt_ni` = 0.009 deviates by a factor of 1.6, and the value that fits single rivers
  was 0.005–0.015 (a trial with flat beds and no tide; developer.md §266, in Japanese). How much the length changes with
  `salt_ni` can be tried first in a small channel such as [test/saltwedge](../../../test/saltwedge/en/README.md).
- **Tide**: the tip of a wedge moves by kilometres with the tide. Compare the positions at high and at low water
  separately.

**Passing the tide into groundwater.** The tide enters the aquifer only through the subsurface sea boundary, so the
subsurface salt zone (f_salt_gw = 1) is needed. When comparing with the values of the tidal method
([§2](#2-tidal-response-of-coastal-aquifers)), measure the distance to an observation well from the centre of the sea
cell (the effective coast), and read the diffusivity as $`K(1+\varepsilon)\,b/S_y`$ if the aquifer is saline
throughout ([§6](#6-subsurface-sea-boundary)).

**Reading the ledger.** The salt-water volume is not a conserved quantity. When `lost_surf_m3` or `lost_gw_m3` grows,
salt water is disappearing through processes that remove fresh water only (evapotranspiration, withdrawals and the
like) or through the advection of thin water
([§10](#10-keeping-the-salt-water-volume-and-the-part-that-disappears)). Read the columns that no check has confirmed
(`in_edge_m3`, `out_edge_m3`, `out_stage_m3`, `out_sea_gw_m3`) with that in mind ([§12](#12-accuracy-and-limits)).

## 12. Accuracy and limits

![Real phenomena and how the model differs](../../figs/salt_limits_en.svg)

| Limit | What happens | How to read the results |
|---|---|---|
| sharp interface, immediate replacement | the transition zone (dispersion) and the fingering of heavy salt water are not represented | compare the interface with the middle of the transition zone. The volume of usable fresh water of low salinity comes out larger than in models that solve the mixing (about 6 times in analytic solutions of the same type; Tajima et al. 2022, cited by the example [freshlens_island](../../../examples/freshlens_island/en/README.md)). Salinization right below the river bed is on the high side ([§7](#7-exchange-between-the-surface-and-the-subsurface-f_salt_exch)) |
| no vertical flow (Dupuit approximation) | the rise of the salt-water surface under a well (upconing) appears only as a change of thickness | coarse near wells and over distances comparable to the aquifer thickness. In a thick aquifer the lag of the tide can be overestimated ([§2](#2-tidal-response-of-coastal-aquifers)) |
| no mixing of the layers | brackish water at estuaries, mixed layers and entrainment are not represented. In estuaries with a strong tide (partially or well mixed), the shape of a wedge itself does not apply | match the length of the wedge by calibrating `salt_ni` and `salt_alpha` |
| tip of a salt wedge | the thin tip spreads over the width of the cells and lies about 1.5 cells upstream of the theory. In a river at 45 degrees to the grid and 3 cells wide, a flow strong enough to push the salt water out (a depth-averaged velocity of 1.05 times $`\sqrt{g'H}`$) still leaves 0.47 m of salt water (a tenth of the depth) in the cell at the mouth (at most 0.02 m from 1.15 times on; none in a river along the grid, or at 45 degrees and one cell wide) | a wedge only a few cells long is coarse. Resolve a wedge with 15 cells or more ([§11](#11-using-encflow)) |
| error from the grid | the gradient of the discharge potential of a freshwater lens has an error roughly proportional to the grid spacing. With the radius of a circular island resolved by 11 cells, the gradient is 2.75 % gentler than the exact solution (the curvature at the centre is smaller), and 5.76 % with 5.5 cells. It does not arise where the fresh water reaches the base of the aquifer | the effective position of the staircase coastline lies slightly offshore of the nearest sea-cell centre (on the circular island, 1.023 with the radius to the centre of the outermost land cell taken as 1; the nearest sea-cell centre is at 1.004). The water table at the centre is therefore 1.1 % higher than the exact solution instead (2.6 % on the elliptical island). Allow for errors of a few percent in either direction ([test/freshlens](../../../test/freshlens/en/README.md)) |
| sea cells are entirely salt | no upper layer of river water spreading offshore. A bay whose sea water is diluted as a whole (brackish) is not represented | the thickness of the fresh water left at the mouth follows from the discharge, so the length of a salt wedge is hardly affected ([§4](#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom)). To look at the salt offshore, include the sea outside the mouth in the computation |
| a cutoff wall is a cell with a raised base, or a thin wall | with a raised base, the leakage of the wall cannot be given and the thickness of the wall becomes the grid spacing. A wall that leaks is represented with the thin cutoff wall (f_gwwall) | with both, the resistance to flow over the crest depends on the grid spacing ([fresh/salt two-layer model](salt.md#cutoff-walls-and-steps-in-the-aquifer-base-f_salt_sill), [groundwater models](gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1) §10) |
| viscosity, concentration | the viscosity of seawater (about 1.075 times that of fresh water) and the concentration of salt by evaporation are not represented | follow the concentration with [water quality](wq.md) |
| wells take fresh water first | wells pump fresh water first and have no screen depth | the time at which salt water starts to enter the well water does not come out ([handoff 00aq](../../handoff/00aq.md)) |
| one rule for transfer by structures | `f_salt_struct` is common to all structures, and there is no type that draws from the top first (overflow weirs, skimmers) | for runs in which the intake height differs between structures, show a range with the two ends of the rule (1 and 2) |
| tidal response | only an unconfined single-layer aquifer, with a vertical-cliff coast. The rise of the mean level due to a beach slope and the seepage face at low tide are not represented (when the assumptions of [§2](#2-tidal-response-of-coastal-aquifers) break down) | cannot be compared with the tidal response of confined aquifers or beach coasts ([test/gwtide](../../../test/gwtide/en/README.md)) |
| forms without a check | no check compares the salt wedge of a coastal aquifer with an analytic solution (Glover's solution). A salt wedge in a river mouth with a tide has not been compared with observed time series either. The ledger columns `in_edge_m3`, `out_edge_m3`, `out_stage_m3` and `out_sea_gw_m3` stay 0 in every configuration of the ledger check (test/saltledger), since no configuration passes those paths | read these ledger columns as values that no check has confirmed ([handoff 00c](../../handoff/00c.md), [00bf](../../handoff/00bf.md)) |

In addition, in cells with a cross-section shape σ ([channel models](channel_models.md) §3) the weight of the ponded salt
layer ([§8](#8-the-weight-of-the-salt-layer-of-ponded-water)) takes the rectangular-equivalent thickness of the salt layer for its height and so comes
out smaller than it should; the bottom current and the consistency clamp of the form without inertia
(`f_salt_current = 0`) do the same ([handoff 00aq](../../handoff/00aq.md)). If the sea mask is changed when restarting from a saved
state (turning land submerged by a sea-level rise into sea), the newly created sea cells do not get the water column
of the tide, so run a calculation with a moving coastline from the beginning for each sea level
([handoff 00au](../../handoff/00au.md)).

## 13. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. Use this as a guide when comparing
with results run earlier (newest first). "Settings that reproduce earlier results" state the defaults before that date
explicitly; changes with an empty cell cannot be undone by settings. The development record (developer.md) is in
Japanese.

| Date | What changed | Effect on the results | Settings that reproduce earlier results | Development record |
|---|---|---|---|---|
| 2026-12-30 | the flow of the surface salt layer along the bottom was given inertia and a cap at the limit of a two-layer flow (`f_salt_current = 1`), and also acts toward sea cells. The default of the interface roughness `salt_ni` changed from 0.025 to 0.01 (§4) | runs using the surface salt layer. A salt wedge in a river mouth now reaches the length set by the discharge and the friction at the interface (before, no salt water at all entered a river without a tide, and with a tide the wedge was much too short). Salt water advancing in still water is slower (0.40 times $`\sqrt{g'H}`$ instead of 0.7–0.8 times). Runs in which seawater floods over the whole depth hardly change | `f_salt_current = 0` and `salt_ni = 0.025` | §266 |
| 2026-12-21 | initial salt values for a layer that is not computed (`salt_hss0` and `fn_salt_hss0` with `f_salt_surf = 0`, `salt_hgs0` and `fn_salt_hgs0` with `f_salt_gw = 0`) stop the run at start-up | such runs stop. Before, underground the subsurface storage was increased by the salt water that is not computed, and at the surface that thickness stayed as an immobile salt layer in the output Hss and in `vol_surf_m3` of the ledger. Runs that give no such initial values are unchanged | | §196.1 |
| 2026-12-21 | giving `fn_salt` on the legacy STG grid (`f_gridsystem = 1`) stops the run at start-up | such runs stop. Before, a run with the surface salt layer ended abnormally in the first step without saying why, and a run with the subsurface salt zone only ran without any check | | §7.6 |
| 2026-12-01 | the weight of the salt layer of ponded water is added to the groundwater head (§8) | runs using both the surface and the subsurface salt layers. In the estuary barrage example, the inflow under the sea boundary became about 1/3, and the landward values changed by a few percent at most | | §151 |
| 2026-11-30 | the head at the sea boundary of a coastal cell whose soil is full and ponded is evaluated on the same copy as the lateral flow of the salt zone (§6) | runs with a coast with seepage. Before, salt water kept entering such cells through the sea boundary and circulated inland, and the inland interface came out 0.11–0.13 m higher than the Ghyben–Herzberg relation (the low island of the example freshlens_island). In the example estuary_barrage (on the terrain of the time), the salt water entering through the sea boundary in 20 days fell from 5.19 million m³ to 1/27 of that | | §149.6 |
| 2026-11-30 | the passing thickness of fresh water flowing out to the sea at the sea boundary changed from the landward fresh thickness to the mean of the two sides (half the landward thickness) (§6) | the outflow of fresh water from aquifers next to the sea. Before, the conductance at the coast was too large, the water table of freshwater lenses was too low (at the centre of the circular island 3.6 % below the exact solution; now 1.1 % above), and the coastal salt wedge reached too far inland (the wedge before the tsunami in the example coastal_salinity_recovery was 5.3 thousand m³; now 2.0 thousand m³) | | §149.2 |
| 2026-11-30 | fixed the initial subsurface salt water (`salt_hgs0`, `fn_salt_hgs0`) being added twice on a restart | runs restarted from a saved state | | §149.1 |
| 2026-11-30 | the surface gravity current was aligned with the building porosity and the subgrid channel width | the volume of surface salt water in cells with fn_gv and fn_width | | §148.8, §148.9 |
| 2026-11-29 | the surface–subsurface transfer is converted so that the volumes match also in cells with a building porosity | infiltration and seepage in cells with fn_gv | | §148.7 |
| 2026-11-28 | the cap on the receiving side of the surface gravity current is counted on the total entering from several directions (§4) | runs in which salt water flows in from the sea and floods land. Before, salt water entering one cell from several directions in excess of its free capacity was removed by the consistency clamp (20 % and 28 % of the inflow in the ledger check) | | §146.5 |
| 2026-11-05 | the default of `salt_diagratio` changed from 2/(2+√2) to 1/3 (the same as `gw_diagratio`) | the diagonal partitioning of the salt zone and of the lateral flow of the soil layer; the bias by grid orientation disappears (the row of the same date in §13 of the [groundwater supplement](gwflow_models.md)) | `gw_diagratio = 0.5857864` and `salt_diagratio = 0.5857864` (the two must be the same value) | §98 |
| 2026-10-30 | the reallocation of diagonal passage widths blocked at the edge of the domain (`f_gw_opening = 1`) became the default | the conductance of aquifers along walls (the salt zone uses the same table) | `f_gw_opening = 0` | §16.6 |
| 2026-10-29 | the salt zone is evaluated on the same state and with the same composition as the total; the cap of the river-bed exchange capacity; the sill of the gravity current | salt water was disappearing at seepage faces (16 % in 2 hours in a schematic experiment); salt water crossed levees | | §47.6–§47.8 |
| 2026-10-29 | when both the surface and the subsurface salt layers are used, the default of `f_salt_exch` became 1 (infiltration takes the salt layer first, seepage the fresh water first; §7) | runs using both layers: salt water of river beds and the land surface enters the ground. Before, all infiltration and seepage was counted as fresh water (salt water by which the depth fell below the salt layer through infiltration disappeared in the consistency clamp) | `f_salt_exch = 0` | §47.5 |
| 2026-10-22 | the tide is set before the surface salt water at initialization (the initial salt layer of sea cells is the depth of the tide) | the first step of runs combining a sea with surface salt water (`f_salt_surf = 1`). Before, the salt layer of sea cells kept the depth of the initial condition, and the water entering from the sea in the first step had too small a fraction of salt water (in test/tide with salt water added, the sea cells of the initial output Hss0000 were 0.5; now 1.0, the same as the depth of the tide) | | §47.4 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^bear79]: Bear, J. (1979): *Hydraulics of Groundwater*. McGraw-Hill, New York. (sharp-interface approximation and the Ghyben–Herzberg relation)
[^bakker13]: Bakker, M., Schaars, F., Hughes, J. D., Langevin, C. D. and Dausman, A. M. (2013): Documentation of the Seawater Intrusion (SWI2) Package for MODFLOW. *U.S. Geological Survey Techniques and Methods*, 6-A46. (a practical implementation of the two-zone sharp-interface method)
[^strack76]: Strack, O. D. L. (1976): A single-potential solution for regional interface problems in coastal aquifers. *Water Resources Research*, 12(6), 1165–1174. (a steady solution that describes the fresh and salt zones with one discharge potential)
[^jacob50]: Jacob, C. E. (1950): Flow of ground water. Chapter 5 in Rouse, H. (ed.), *Engineering Hydraulics*. John Wiley and Sons, New York. (the text has not been checked; cited after Ferris 1951; the tidal solution is on p. 365)
[^ferris51]: Ferris, J. G. (1951): Cyclic fluctuations of water level as a basis for determining aquifer transmissibility. A paper for the General Assembly of the International Union of Geodesy and Geophysics in Brussels, August 1951 (in the proceedings of the International Association of Scientific Hydrology). Checked against the version that the U.S. Geological Survey distributed in advance in April 1952 (16 p., https://pubs.usgs.gov/publication/70133368) (the tidal solution and the tidal method)
[^philip73]: Philip, J. R. (1973): Periodic nonlinear diffusion: an integral relation and its physical consequences. *Australian Journal of Physics*, 26(4), 513–520. (only the abstract has been checked; the text has not been checked)
[^nielsen90]: Nielsen, P. (1990): Tidal dynamics of the water table in beaches. *Water Resources Research*, 26(9), 2127–2134. (only the bibliographic data have been checked; the text has not been checked)
[^nielsen97]: Nielsen, P., Aseervatham, R., Fenton, J. D. and Perrochet, P. (1997): Groundwater waves in aquifers of intermediate depths. *Advances in Water Resources*, 20, 37–43. https://doi.org/10.1016/S0309-1708(96)00015-2
[^armi86]: Armi, L. and Farmer, D. M. (1986): Maximal two-layer exchange through a contraction with barotropic net flow. *Journal of Fluid Mechanics*, 164, 27–51. https://doi.org/10.1017/S0022112086002458 (only the abstract has been checked)
[^geyer11]: Geyer, W. R. and Ralston, D. K. (2011): The dynamics of strongly stratified estuaries. In *Treatise on Estuarine and Coastal Science*, 37–51. Academic Press. https://doi.org/10.1016/B978-0-12-374711-2.00206-0 (the critical condition at the mouth and the friction coefficient of the interface)
[^benjamin68]: Benjamin, T. B. (1968): Gravity currents and related phenomena. *Journal of Fluid Mechanics*, 31(2), 209–248. https://doi.org/10.1017/S0022112068000133 (the text has not been checked; the speed of the front is taken from the description in [^shin04])
[^shin04]: Shin, J. O., Dalziel, S. B. and Linden, P. F. (2004): Gravity currents produced by lock exchange. *Journal of Fluid Mechanics*, 521, 1–34. https://doi.org/10.1017/S002211200400165X (only the abstract has been checked)
[^bates10]: Bates, P. D., Horritt, M. S. and Fewtrell, T. J. (2010): A simple inertial formulation of the shallow water equations for efficient two-dimensional flood inundation modelling. *Journal of Hydrology*, 387(1–2), 33–45. https://doi.org/10.1016/j.jhydrol.2010.03.027
[^almeida12]: de Almeida, G. A. M., Bates, P., Freer, J. E. and Souvignet, M. (2012): Improving the stability of a simple formulation of the shallow water equations for 2-D flood modeling. *Water Resources Research*, 48(5), W05528. https://doi.org/10.1029/2011WR011570 (instability of the local inertial scheme where the friction is low, and modifications against it; the term used here has a different form. Only the abstract was checked)
[^schijf53]: Schijf, J. B. and Schönfeld, J. C. (1953): Theoretical considerations on the motion of salt and fresh water. *Proceedings of the 5th IAHR Congress*, 321–333. (the text has not been checked; the equation is taken from Salt wedge estuaries in the Coastal Wiki, https://www.coastalwiki.org/wiki/Salt_wedge_estuaries, and agrees with a numerical integration of the underlying differential equation)
[^sharqawy10]: Sharqawy, M. H., Lienhard V, J. H. and Zubair, S. M. (2010): Thermophysical properties of seawater: a review of existing correlations and data. *Desalination and Water Treatment*, 16, 354–380. (viscosity of seawater)
