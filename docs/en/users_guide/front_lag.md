# The lag of a flood front advancing over dry ground

> English mirror of docs/users_guide/front_lag.md. The Japanese file is the master copy.

[The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md) | [Shallow water chapter](swflow.md) | [User's guide index](../users_guide.md)

When water spreads over dry ground, its front (the boundary between wet and dry ground) is one of the hard places for
numerical computations of the shallow water equations: depending on the method, the front lags behind theory or
spreads too far ahead. This page first explains what does not depend on the method: the theory of the front, how
computed fronts deviate, and in which flows the deviation shows in the results and in which it does not (§1 to §3).
It then explains the front in ENCflow computations (§4) and, last, how to use ENCflow (§5). In ENCflow computations,
the lag of the front shows in flows at laboratory scale and hardly at all in flows at field scale, where friction
acts. The definition of the setting for the velocity on front edges, `f_front_velocity`, is in
[ENC grid and time integration](encgrid.md) §5.3, and the verification with a dam break on a dry bed is
[test/dryfront](../../../test/dryfront/en/README.md). The design and the numerical experiments (for developers) are
recorded in docs/developer.md §191.5 and §194.

**Key points**

- On a dry, frictionless bed, the front advances at $`2\sqrt{g h_0}`$ by inertia alone. Computed fronts tend to lag
  behind theory at this tip carried by inertia, and equations that drop the advection term (local inertia, the
  diffusion wave) lag far behind.
- Where friction acts, the speed of the tip comes to be set by friction and the slope of the water surface, and the
  lag of the front hardly shows in the results. The measure is the ratio $`\Phi`$ of the distance the front travels
  to the "friction length" $`h_0^{4/3}/(g n^2)`$. Laboratory flumes have $`\Phi`$ of about 0.01 to 0.1; in floods
  from levee breaches and in tsunami inundation in the field, $`\Phi`$ is below 0.1 only very close to where the
  water comes out.
- In flows for which the diffusion wave is said to be good enough (flows in which friction wins over inertia), the
  lag of the front hardly shows in the results either, for the same reason.
- In ENCflow's default computation, the front of a dam break on a dry, frictionless bed advances only about two
  thirds as far as in theory, because momentum is hard to carry to the front (part of the work of the advection term
  is missing there). With $`\Phi`$ below 0.1 the lag exceeds 5 %; above 0.25 it is 2 % or less (estimates).
- In the field-scale examples, the spread of the flood and its arrival times hardly change with `f_front_velocity`.
  At laboratory scale, setting `f_front_velocity = 1` and making the time step smaller reduces the lag (3 % at a
  Courant number of 0.14). On a bed with friction, the advection setting `f_advection_diagonal = 1` also removes most
  of the lag in most cases. Use one or the other of the two, not both.

**Contents**

1. [The front of flow spreading over a dry bed -- theory](#1-the-front-of-flow-spreading-over-a-dry-bed----theory)
2. [How computed fronts deviate](#2-how-computed-fronts-deviate)
3. [Flows in which the deviation shows and flows in which it does not](#3-flows-in-which-the-deviation-shows-and-flows-in-which-it-does-not)
4. [The front in ENCflow computations](#4-the-front-in-encflow-computations)
5. [Using ENCflow](#5-using-encflow)
6. [Limits](#6-limits)
- [Related pages](#related-pages)

## 1. The front of flow spreading over a dry bed -- theory

When still water of depth $`h_0`$ is released at once onto a dry, horizontal, frictionless bed (a dam break on a
dry bed), the theoretical solution (Ritter's solution[^ritter1892]) has the water spreading while thinning toward
the tip, and the tip advances at $`2\sqrt{g h_0}`$. The released water is accelerated by the depth gradient
(pressure), and the water at the tip keeps that speed as it advances. The speed of the tip is set by inertia alone,
and the carrying of momentum with the flow (the work of the advection term) is essential to it.

Friction on the bed takes this momentum away little by little. As a measure of how much is taken, we use the
following "friction length" ($`n`$ is Manning's roughness coefficient).

```math
L_f = \frac{h_0^{4/3}}{g n^2}
```

It is the distance over which a flow of depth $`h_0`$, by friction alone, reduces its velocity to 1/e (a little
under 40 %). While the ratio to the distance $`X`$ the front has travelled from the dam,

```math
\Phi = \frac{X}{L_f} = \frac{g n^2 X}{h_0^{4/3}}
```

is small ($`X \ll L_f`$), the tip advances by inertia. As $`\Phi`$ grows, the speed of the tip comes to be set by
friction and the slope of the water surface; the tip becomes blunt and advances much more slowly than
$`2\sqrt{g h_0}`$[^dressler52][^whitham55]. $`\Phi`$ is a measure set up on this page to express the balance of
inertia against friction at the front (our own); it is not a quantity from the literature.

## 2. How computed fronts deviate

At the front the depth approaches 0, and the velocity (discharge divided by depth) becomes ill-defined. Many methods
have a depth threshold below which a cell is treated as dry, and they decide how the momentum of the flow is handed on
when a dry cell becomes wet. The front is where methods tend to differ, and the deviation takes one of two forms.

- Lagging: momentum is not handed on fully to newly wetted cells, and the tip cannot reach the speed at which inertia
  would carry it. Equations that drop the advection term (local inertia, the diffusion wave) do not represent
  momentum being carried with the flow at all, so they lag far behind.
- Spreading too far ahead: water behind the front is spread thinly ahead by numerical diffusion. This stands out in
  flows where friction acts (§3).

Computing a dam break on a dry, frictionless bed with $`h_0`$ = 0.2 m, a 1 cm grid and a time step of 0.002 s
(Courant number 0.56) gives the following fronts (the position of a depth of 1 mm) after 1 second (estimates). The
difference is relative to the distance the theoretical front has travelled from the dam.

| Computation | Front after 1 s | Difference from theory |
|---|---|---|
| Theory (Ritter's solution) | 2.50 m | — |
| A common finite volume method (HLL[^toro01], second order) | 2.44 m | −2.7 % |
| A common finite volume method (HLL, first order) | 2.30 m | −8 % |
| ENCflow (`f_advection_diagonal = 1`) | 2.03 m | −19 % |
| ENCflow (`f_front_velocity = 1`) | 2.00 m | −20 % |
| ENCflow (default; both 0) | 1.66 m | −34 % |
| ENCflow (without the advection term: `f_govequation = 1`, local inertia) | 1.05 m | −58 % |

Every computation deviates in the lagging form, to different degrees. With a common finite volume method (HLL), the
lag decreases as the grid is refined (at first order, from −12 % to −3 % as the grid goes from 2 cm to 0.25 cm at
the same Courant number), and the depth behind the front stays close to theory. ENCflow's lag keeps the same fraction
as the grid is refined, and a step remains behind the front (§4). Whether the same happens in other methods that put
velocities on edges (staggered grids) has not been checked.

## 3. Flows in which the deviation shows and flows in which it does not

We computed dam breaks on a dry bed with friction at field scale ($`h_0`$ = 3 m, grid 10 m, time step 0.5 s, after
240 s) and at laboratory scale ($`h_0`$ = 0.2 m, grid 1 cm, time step 0.002 s, after 1 s) and compared the fronts
(estimates). The channel is one-dimensional, the bed horizontal and the roughness uniform. HLL and ENCflow were
computed on the same grid with the same time step. The reference is a common finite volume method (HLL, second
order) on a grid ten times finer (Ritter's solution only for the frictionless laboratory row), and the difference is
relative to the distance $`X`$ the reference front has travelled from the dam.

| Scale | $`n`$ | $`X`$ | $`\Phi`$ | HLL (second order) | HLL (first order) | ENCflow (default) | ENCflow (`f_front_velocity = 1`) | ENCflow (`f_advection_diagonal = 1`) |
|---|---|---|---|---|---|---|---|---|
| Laboratory | 0 | 2.50 m | 0 | −2.7 % | −8 % | −34 % | −20 % | −19 % |
| Field | 0 | 2,500 m | 0 | −6 % | −11 % | −32 % | −21 % | −26 % |
| Field | 0.002 | 1,740 m | 0.016 | 0.0 % | −0.6 % | −15 % | −5 % | −9 % |
| Laboratory | 0.01 | 1.87 m | 0.016 | −0.6 % | −1.1 % | −17 % | −3 % | −3 % |
| Field | 0.005 | 1,380 m | 0.08 | +0.6 % | +1.3 % | −7 % | −2 % | −0.9 % |
| Laboratory | 0.03 | 1.40 m | 0.11 | −0.2 % | +0.5 % | −5 % | −0.2 % | −0.2 % |
| Field | 0.01 | 1,080 m | 0.25 | +1.2 % | +2 % | −1.5 % | +0.3 % | +1.2 % |
| Field | 0.03 | 650 m | 1.3 | +1.8 % | +5 % | +0.2 % | +0.2 % | +0.2 % |
| Field | 0.05 | 500 m | 2.8 | +1.9 % | +8 % | −0.1 % | +1.9 % | +1.9 % |

- For the same $`\Phi`$, the deviation is about the same at different scales (the two rows with 0.016). What sets the
  deviation is not the scale but how strongly friction acts. Even at field scale, without friction the front lags as
  much as in the laboratory.
- The lagging deviation fades as $`\Phi`$ grows, because friction comes to set the speed of the tip and the momentum
  carried from upstream stops mattering.
- The spreading deviation stands out more the larger $`\Phi`$ is (with HLL on the same grid, +2 to +8 % at first
  order and +1 to +2 % at second order). This is thought to be because the tip of a flow where friction acts becomes
  steep, and numerical diffusion spreads thin water ahead of it.

In real flows, $`\Phi`$ is roughly as follows. For $`h_0`$, use the depth of the water where it comes out (the dam,
the breach, the shoreline).

| Flow | $`h_0`$ | $`n`$ | $`L_f`$ | Distance the front travels | $`\Phi`$ |
|---|---|---|---|---|---|
| Laboratory flume | 0.1 to 0.2 m | 0.01 | 50 to 120 m | a few m | 0.01 to 0.1 |
| Flood from a levee breach | 2 to 4 m | 0.03 to 0.06 | 70 to 700 m | a few hundred m to a few km | 0.4 to several tens |
| Tsunami inundation on land | 2 to 10 m | 0.025 to 0.03 | 0.3 to 3.5 km | a few hundred m to a few km | 0.1 to over ten |
| Failure of a large dam | 30 m | 0.035 | 8 km | a few km to a few tens of km | below 0.1 only in the first 0.8 km |

At field scale, $`\Phi`$ is below 0.1 only very close to where the water comes out (a few tens of metres from a
breach; a few hundred metres to 1 km for deep tsunamis and large dams), and only during the first seconds to tens of
seconds until the water gets there. Houses and trees slow the flow just as friction does, so they are thought to make
$`\Phi`$ larger (not checked).

### Relation to the flows for which the diffusion wave is said to be good enough

It is said that in large-scale flood computations, the results hardly change if the advection term is dropped, or
even with the diffusion wave equations
([The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md#7-which-equations-are-used-for-which-phenomena)).
The reason is the same as why the lag of the front hardly shows in the results. In shallow flow over rough ground,
friction brings the velocity back within a short distance to "the value set by the local slope of the water surface
and the roughness", so momentum carried from upstream is soon lost. That is why dropping the term that carries
momentum (the advection term) does not change the results, and for the same reason the difficulty of carrying
momentum to the front does not show in the results.

Conversely, in flows that need the advection term, the lag of the front shows. As in the table of §2, dropping the
advection term (local inertia) in the dam break on a dry, frictionless bed lets the front advance only about 40 % as
far as in theory.

The measures of whether the diffusion wave or local inertia can be used (the measure of Ponce et al., or a Froude
number below 0.5) are measured differently from $`\Phi`$, but both weigh inertia against friction. In flows where
the diffusion wave suffices, differences in the treatment of the front hardly show in the results; in flows where it
does not (very close to where the water comes out, at laboratory scale, on smooth beds with little friction), the
treatment of the front needs care.

## 4. The front in ENCflow computations

On ENCflow's 8-neighbour grid, the edges fall into a set along the grid axes and a set along the diagonals, and each
carries a velocity ([ENC grid and time integration](encgrid.md)). A diagonal edge receives about half of the momentum
carried by the advection term through the side faces of its control volume. At the front, one side of those faces is
dry, so that part does not arrive, and a diagonal edge reaching out to the front accelerates only about half as much
as an axis edge. The diagonal edges carry about 60 % of the width of the flow, so too little water reaches the front.
This is the lagging deviation of §2.

Most of the lag of the default computation (`f_front_velocity = 0`) comes from this shortfall on the diagonal edges.
The front also lags in flow diagonal to the grid and in water spreading in a circle; water spreading in a circle lags
more along the grid axes, and the flooded area becomes square. Refining the grid and the time step in the same
proportion does not change the fraction of the lag.

A second deviation comes from putting velocities on edges and making the cell velocity from the edges (a staggered
arrangement). The velocity of a newly wetted cell is about half the velocity of the edge flowing into it, because its
downstream edge is still dry, and the next front edge starts from that value. The velocity at the front therefore
levels off, and a step about 1.5 cm thick forms behind the front (the computation of §2). Where in theory the depth
thins to zero toward the tip, the computed front advances as a step (Figure 1 (c)). This step also forms in a
4-neighbour computation, which uses no diagonal edges.

![Depth profiles and front positions of the dam break on a dry bed](../../../test/dryfront/en/figs/result.svg)

**Figure 1** The verification with a dam break on a dry bed (Figure 2 of
[test/dryfront](../../../test/dryfront/en/README.md)). (a)(b) Depth profiles along channels aligned with the grid
axis and diagonal to it (after 1 s), (c) depth near the front (log scale), (d) velocity, (e) front position over
time, (f) front radius by direction for water spreading in a circle.

`f_front_velocity = 1` makes up for the shortfall on the diagonal edges by starting the velocity on front edges from
the velocity of the wet cell (the definition and conditions are in [ENC grid and time integration](encgrid.md)
§5.3). It also reduces the difference in lag between directions. The lag that remains is the step-shaped deviation
above. The more steps it takes to cross one cell (the smaller the Courant number), the more of it pressure
acceleration recovers in between, so a smaller time step reduces it. In the computation of §2, it is −20 % at a
Courant number of 0.56, −11 % at 0.28 and −3 % at 0.14. With the default 0, a smaller time step does not change the
lag (−34 %).

The advection setting `f_advection_diagonal = 1` reduces the shortfall on the diagonal edges itself. It counts the
momentum entering through the side faces with the water that the links crossing the face actually carry
([advection schemes](advection.md#81-values-chosen-for-a-purpose) §8.1), and uses no special rule for the front. On a
bed with friction it removes most of the lag in most rows of the table of §3, and the result is close to that of
`f_front_velocity = 1` (at field scale with $`n`$ = 0.002 the lag only falls from −15 % to −9 %). The lag that remains
on a frictionless bed is the step-shaped deviation above. Unlike with `f_front_velocity = 1`, a smaller time step does
not reduce it (−21 % even with a quarter of the time step of the computation of §2).

The variation with direction of the front of water spreading in a circle (configuration of
[test/dryfront](../../../test/dryfront/en/README.md)) is 19.9 % with the default, 4.5 % with `f_front_velocity = 1` and
1.1 % with `f_advection_diagonal = 1`. With both at 1 it grows to 8.9 %. `f_front_velocity = 1` is a rule that makes up
for the shortfall on the diagonal edges, so without the shortfall it presumably acts too strongly in the diagonal
directions (not checked).

In flows where friction acts, as in the table of §3, the lag of the default computation exceeds 5 % with $`\Phi`$
below 0.1, and above 0.25 it is 2 % or less, about the same as one grid cell (10 m out of 500 to 1,080 m). With
$`\Phi`$ of 0.25 or more, the ENCflow front is as close to the reference as the HLL computations on the same grid
(both orders of which spread too far ahead), or closer. The reference, however, is itself an HLL computation on a
fine grid.

## 5. Using ENCflow

### Whether a computation needs to mind the lag of the front

Estimate $`\Phi`$ for your computation from the depth $`h_0`$ where the water comes out (the dam, the breach, the
shoreline), the roughness $`n`$ of the ground and the distance $`X`$ to where you want to see the front arrive (§1
and §3). Where $`\Phi`$ is below 0.1 (laboratory flumes, smooth beds with little friction, very close to where the
water comes out), the front of the default computation lags by 5 % or more. Where $`\Phi`$ is above 0.25, the lag is
about one grid cell.

### Differences in field-scale examples

We computed examples with `f_front_velocity = 0` (default) and `= 1` and compared the spread of the flood and its
arrival times.

| Example | Flow | Grid | Compared | `= 0` → `= 1` |
|---|---|---|---|---|
| [levee_breach](../../../examples/levee_breach/en/README.md) | Flood from a levee that failed by overtopping (8 hours) | 10 m | Arrival times of the flood, number of flooded cells and depths (every 10 minutes), water into the landside, flooded area | Arrival times the same in 99.9 % of the cells (10 minutes apart in the rest); numbers of cells differ by 3 or less, depths by 3 mm or less; the volume of water and the area the same |
| [tsunami_town](../../../examples/tsunami_town/en/README.md) | Tsunami flooding a town over a seawall (1 hour) | 10 m | Arrival times of the flood (6 places 300 to 1,000 m from the sea at the west edge, every 30 s), maximum flood depth, share of houses destroyed | Arrival times the same; maximum flood depths differ by 4 cm or less; houses destroyed the same at 87.1 % |
| [tsunami_coast](../../../examples/tsunami_coast/en/README.md) | Tsunami flooding a subsided plain at the head of a bay (1 hour) | 500 m | Start of flooding, maximum flood depth, flooded area | 27.98 → 27.90 min, 2.656 → 2.658 m, the same 288 km² |
| [landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) | A watery debris flow runs down a dry slope into a lake and raises waves (pattern B, 2 minutes) | 5 m | Highest and lowest water levels at 6 places on the slope and in the lake | The highest level just off the shoreline changes from 1.73 to 1.78 m; the other differences are 2 cm or less |
| [chichibu_flood](../../../examples/chichibu_flood/en/README.md) | Flood in a mountain basin (6 hours) | 200 m and 100 m | Discharge at 4 transects | Peaks differ by 0.02 % or less; up to 1.2 % in the recession |
| [teton_dam](../../../examples/teton_dam/en/README.md) | Flood from a dam failure running 115 km over a plain and down a river (37 hours) | 200 m | Arrival times (10 places), maximum levels (179 marks), flooded area, peak discharges | Arrival times are the same (records every 1–4 min). Maximum levels differ by at most 3 mm, 462.2 → 461.7 km², peak discharges by at most 0.05 % |
| [breach_forest](../../../examples/breach_forest/en/README.md) (laboratory) | Flume experiment on a breach flood and a flood-defence forest (1.75 s) | 1 cm | Front position, flooded area | 2.27 → 2.69 m (experiment 2.88 m), 3.44 → 4.03 m² (experiment 4.60 m²) |
| [dambreak_bend](../../../examples/dambreak_bend/en/README.md) (laboratory) | Experiment of a dam-break flow in a channel with a right-angle bend (16 s) | 2.06 cm | Arrival times of the front at 6 points on the axis of the channel (1.85 to 6.49 m from the gate) | lag behind the experiment of 0.23 to 0.31 s → within 0.11 s (arrivals in the experiment at 0.68 to 3.59 s) |
| [tsunami_debris](../../../examples/tsunami_debris/en/README.md) (laboratory) | Wave-basin experiment of a tsunami bore, broken on a slope, advancing over a dry flat section (40 s) | 10 cm | Arrival times of the front at 5 places on the flat section (over 8 m) | From 0.03 s early to 0.30 s late against the experiment → 0.13 to 0.30 s early (arrivals in the experiment at 33.1 to 36.5 s) |

In the field-scale examples, the speed of the tip is set by friction and the resistance of buildings, so the results
are nearly the same whatever `f_front_velocity` is.

The last three rows are at laboratory scale. In the two dam-break flows, the lag of the front becomes a difference in
the results as it is, and 1 is closer to the experiments. In tsunami_debris, where a broken bore advances over a dry
flat section, the front falls behind little by little with 0 and is too fast with 1, and it cannot be said which is
closer. In this example, the different depth and velocity at the front also strongly affect the computed motion of
boxes carried by the water ([Table 8 of the example](../../../examples/tsunami_debris/en/README.md#why-the-boxes-lag)).

### Settings that reduce the lag

- Set `f_front_velocity = 1` in `&list_enc` (the default is 0). It works with the dynamic wave
  (`f_govequation = 0`) and the advection schemes `f_advection_scheme` = 2 and 3, and cannot be combined with
  `f_dry_head_cap = 2`.
- With `f_front_velocity = 1`, a smaller time step reduces the lag (§4; 3 % at a Courant number of 0.14). With the
  default 0, a smaller time step does not change it.
- Use it for laboratory-scale computations (reproducing hydraulic experiments) and when looking at arrival times very
  close to where the water comes out. For floods from levee breaches, tsunami inundation and basin floods at field
  scale, the results hardly change from the default.
- The front can also become too fast (tsunami_debris in the table above). Where there are no measurements and the
  arrival of the front or the motion of things pushed by it matters, compute with both 0 and 1 and take the
  difference as a measure of the uncertainty.
- The advection setting `f_advection_diagonal = 1` ([advection schemes](advection.md#81-values-chosen-for-a-purpose)
  §8.1) also reduces the lag. Do not use it together with `f_front_velocity = 1`; choose one of them (with both at 1, a
  note is printed at start-up).
  - `f_front_velocity = 1` replaces only the velocity on front edges. The smaller the time step, the smaller the lag, so
    it suits laboratory-scale computations in which the time step can be made small.
  - `f_advection_diagonal = 1` gives the smallest variation with direction for water spreading in a circle, and also
    greatly reduces the lag of bores oblique to the grid axes, so it suits dam-break computations in which the water
    spreads in many directions. It changes almost every result, not only the front, and lengthens the computing time.
- Compute floods over dry ground and run-up with the default dynamic wave (`f_govequation = 0`), whose front is closer
  to theory than that of the equations that drop the advection term.
- With the default `f_front_velocity = 0`, neither 4 neighbours without the diagonal edges (`p_diagratio = 0`) nor a
  lower threshold depth `dd` removes the lag (the computation of §2; estimates). With 4 neighbours the
  front is at 2.23 m with a time step of 0.002 s and at 2.06 m with 0.0005 s. Lowering `dd` to 1e-5 m moves the
  front (the position of a depth of 1e-5 m) to 1.86 m, but the theoretical position at the same depth also moves, to
  2.77 m, so the ratio to the theory stays at two thirds.

### Why the default is 0

`f_front_velocity = 1` is ENCflow's own empirical rule. The conditions under which it replaces the velocity at a
front edge ([ENC grid and time integration](encgrid.md) §5.3) were chosen so that the verification cases and the
examples show no problems. They are not derived from the theory of flow spreading over a dry bed (§1), and how the
rule behaves on terrain and with settings that have not been checked is not known. Also, at field scale the results
hardly change (the table of examples above). So the default is 0. The rule may be replaced by a more fundamental fix
that sets the flow at a front edge from the theory, and the results of `f_front_velocity = 1` will then change.

## 6. Limits

- The values of the measure $`\Phi`$ (0.1 and 0.25) come from estimates with dam breaks in a one-dimensional channel
  with a horizontal bed and uniform roughness. They have not been checked for flow down slopes, floods with continuing
  inflow from a river, or places with buildings and trees (only that the examples of §5 show no difference).
- The reference on a bed with friction is a numerical solution of a common finite volume method on a fine grid, not
  a theoretical solution or measurements.
- The only common finite volume method checked is a one-dimensional computation with the HLL flux.
- Only one example compares the arrival times of a flood front with field records: the flood from a dam failure
  ([teton_dam](../../../examples/teton_dam/en/README.md)). The arrival times depend strongly on how the outflow from the dam changes with
  time, so the lag of the front could not be checked on its own.
- Even with `f_front_velocity = 1`, the lag of a front spreading sideways to the direction of flow remains.
- Only one example compares a bore broken on a slope and advancing over a dry surface with an experiment
  ([tsunami_debris](../../../examples/tsunami_debris/en/README.md)).
- The front with `f_advection_diagonal = 1` has been checked only in the one-dimensional channels of §2 and §3 and in
  the configurations of [test/dryfront](../../../test/dryfront/en/README.md). It has not been compared in the examples
  of §5.

## Related pages

- [ENC grid and time integration](encgrid.md) §5.3 (definition and conditions of `f_front_velocity`)
- [Advection schemes](advection.md#81-values-chosen-for-a-purpose) §8.1 (the formula of `f_advection_diagonal` and what
  gets worse with it)
- [The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md) (the advection term
  and choosing approximate equations)
- [The cap on the edge depth toward higher ground](dry_head_cap.md) (why `f_dry_head_cap = 2` cannot be combined)
- [test/dryfront](../../../test/dryfront/en/README.md) (verification with a dam break on a dry bed)
- [examples/breach_forest](../../../examples/breach_forest/en/README.md) (a laboratory-scale flood example)
- [examples/dambreak_bend](../../../examples/dambreak_bend/en/README.md) (an example of a dam-break flow in a laboratory
  channel)
- [examples/tsunami_debris](../../../examples/tsunami_debris/en/README.md) (an example of a wave-basin experiment with a
  tsunami bore advancing over a dry surface and boxes carried by it)
- docs/developer.md §191.5 and §194 (how the front lag arises, the design of `f_front_velocity`, the estimates on this
  page)

## References

[^ritter1892]: Ritter, A. (1892): Die Fortpflanzung der Wasserwellen. *Zeitschrift des Vereines Deutscher Ingenieure*, 36(33), 947–954. (The theoretical solution of the dam break on a dry bed. The text has not been checked.)
[^dressler52]: Dressler, R. F. (1952): Hydraulic resistance effect upon the dam-break functions. *Journal of Research of the National Bureau of Standards*, 49(3), 217–225. (Dam break on a bed with friction; the tip becomes blunt and lags. The original has not been checked.)
[^whitham55]: Whitham, G. B. (1955): The effects of hydraulic resistance in the dam-break problem. *Proceedings of the Royal Society of London, Series A*, 227(1170), 399–407. (Shape and speed of the tip on a bed with friction. The original has not been checked.)
[^toro01]: Toro, E. F. (2001): *Shock-Capturing Methods for Free-Surface Shallow Flows*. Wiley, Chichester. (The HLL flux and the wave speeds at the boundary with a dry bed. The text has not been checked; the widely used form of the formulas was used.)
