# rip_current — Rip currents in a channel cut through a longshore bar and in the embayment of a wavy shoreline

English mirror of [examples/rip_current/README.md](../README.md).

A rip current is a strong, narrow flow through which water piled up against the shore in the surf zone gathers
alongshore and returns offshore. This example computes two types of rip current whose position is fixed by the shape of
the coast, driving the shallow-water flow with the wave forcing of the coastal wave field (`fn_wavefield`).

- **Channel in a longshore bar** (case `bar`): a rip in a gap (channel) of a longshore bar; a channel rip in the
  classification of Castelle et al. (2016)[^cas16].
- **Embayment of a wavy shoreline** (case `cusp`): a rip in the embayment of a coast whose shoreline goes in and out with a
  spacing of a few hundred metres (mega-cusps). Thornton et al. (2007)[^tho07] observed rips in the embayments of mega-cusps
  spaced about 200 m apart, and dune erosion concentrated there.

The wave–current coupling is compared between one-way (the waves drive the flow only) and two-way (the flow also changes
the waves; `f_wf_current = 1`). The bathymetry is an idealized one chosen for this example, not a particular coast. The
example that compares rips of the same mechanism with basin measurements is [rip_current_lab](../../rip_current_lab/en/README.md).

**Summary of the results**

- **Channel in a bar**: water carried onshore over the bar flows along the trough behind the bar toward the channel
  (feeder current; up to 0.37 m/s) and leaves offshore through the channel. The peak rip velocity is 0.49 m/s with
  two-way coupling (the speed of the mass transport of water; 0.64 m/s as the Eulerian mean velocity that a current meter
  measures) and 0.89 m/s with one-way coupling.
- **Two-way coupling weakens the rip by 45 % and shortens its offshore reach after one hour to two thirds.** Waves
  travelling against the rip grow to 1.58 m offshore of the channel (the offshore waves are 1 m) and break at the
  entrance of the channel. The force of the breaking waves is directed onshore and pushes the rip back. That the
  wave–current interaction weakens rips was also shown by Yu & Slinn (2003)[^yu03]. Which coupling is closer to reality
  cannot be decided in this example (comparison with a basin experiment: rip_current_lab).
- **Wavy shoreline**: the waves refract onto the shallow water in front of the horns (where the shoreline juts out),
  break earlier there, and raise the water level near the shoreline more than in the embayment. Water goes onshore over
  the horns, flows along the shoreline toward the embayment (up to 0.60–0.64 m/s) and leaves offshore from the middle
  of the embayment. The peak rip velocity is 0.40 m/s with two-way coupling and 0.70 m/s with one-way coupling; the rip
  is weaker than in the channel of the bar and stands closer to the shore (70–90 m offshore). Two-way coupling weakens
  the rip by about as much (42 %) as in the channel of the bar, and the flow along the shore becomes faster than the
  rip.
- **Steadiness and grid**: the peak rip velocity becomes steady in about 20 minutes. The head of the rip is still
  moving offshore after one hour (about 50 m per 10 minutes with one-way coupling, about 15 m with two-way coupling), so
  the offshore reach depends on how long the computation runs. Refining the grid from 5 m to 2.5 m makes the peak rip
  velocity 9 % faster (0.54 m/s) and the offshore reach after one hour 15 % longer. The values on the 5 m grid are not
  converged with respect to the grid.
- **North and south sides**: the lines of symmetry between neighbouring rips are represented by walls for the flow and
  reflecting sides for the waves. Solving a domain three times wider alongshore (three channels) gives the same central
  rip as the 300 m domain (velocity differences of 0.8 % rms and 1.3 cm/s at most in the one-way case `bar_1w_wide`;
  0.4 % and 0.6 cm/s in a trial with two-way coupling).
- **What is not represented**: as the waves are phase-averaged, the pulsation of rips by wave groups and the instability
  of rips (meandering of the jet, eddy shedding) are not represented. The flow is depth-averaged.

**Contents**

- [How rip currents form](#how-rip-currents-form)
- [Set-up of the computation](#set-up-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Related documents](#related-documents)

## How rip currents form

Breaking waves hand the momentum they carry over to the water and raise the mean water level near the shoreline (wave
setup). Where breaking differs along the shore, the rise of the water level differs too, and a flow along the shore runs
from where the level is high to where it is low.

- **Channel in a bar**: over the shallow bar the waves break strongly and raise the water level in the trough behind the
  bar. In the deep channel the waves pass without breaking, and the water level rises less. The water in the trough
  flows toward the channel, where the level is lower (feeder currents), converges in the channel and leaves offshore.
- **Wavy shoreline**: the water in front of the horns, where the shoreline juts out, is shallow; the waves refract onto
  the horns, gather there and break strongly. Water flows from the horns toward the embayment, converges in the middle
  of the embayment and leaves offshore.

Over a rip, the waves travel against the current, so their wavelength shortens, their height grows, and they turn at the
edges of the current. The heightened waves break in the channel, and their force pushes the rip back toward the shore (a
negative feedback). Two-way coupling is the computation that includes this effect.

## Set-up of the computation

![Set-up](figs/setup.webp)

(a)(b) Plan view of the still-water depth. The dashed line is the rip axis y = 150 m. (c)(d) Cross-shore sections.

- **Domain and grid**: 800 m offshore, 40 m onto land (80 m for case `cusp`) and 300 m alongshore. Grid spacing 5 m,
  time step 0.25 s (0.125 s for the case with the 2.5 m grid). x_s is the distance measured offshore from the mean
  shoreline.
- **Beach**: uniform slope 1/50.
- **Bar and channel** (case `bar`): a Gaussian bar whose crest is 120 m offshore of the shoreline (height 1.4 m, width
  parameter 20 m; depth 1.0 m at the crest). A channel is cut by lowering the height of the bar to 0 in a Gaussian
  shape around y = 150 m (width parameter 20 m; depth 2.4 m at the centre of the channel).
- **Wavy shoreline** (case `cusp`): on a uniformly sloping beach without a bar, the shoreline and the shallow depth
  contours are shifted cross-shore by 25 cos(2πy/300) m (the shift fades offshore as exp(−(x_s/200)²)). y = 0 and 300 m
  are horns (the shoreline is 25 m further offshore), and y = 150 m is the embayment (25 m further landward).
- **Waves**: random waves (significant wave height 1 m, representative period 8 s, normal incidence, directional spread
  20°). The quasi-steady wave field is solved every 60 s. Breaking uses the default formula of Baldock et al. (1998),
  with the roller.
- **Flow**: wave forcing, GLM Stokes transport and wave–current bottom friction (`wf_flow = 2`). The forcing is ramped up
  over 300 s. Horizontal mixing by wave breaking `wf_break_visc = 1` (the same strength as the XBeach default) and a
  background viscosity of 0.05 m²/s (`f_diffusion_term = 2`) are included. The background viscosity is the user's guide's
  recommendation for stopping the grid-scale stripes that grow offshore with two-way coupling
  ([Grid-scale stripes offshore and background viscosity](../../../docs/en/users_guide/wavefield.md#grid-scale-stripes-offshore-and-background-viscosity-with-wf_flow)).
  Manning's roughness is 0.02.
- **Boundaries**: long-wave radiation on the offshore side. The north and south sides represent the lines of symmetry
  between neighbouring rips (the 300 m between them is the rip spacing); they are walls for the flow and reflecting sides
  for the wave field (`wf_bc_side = 3`; the waves crossing the side return in the mirrored direction). The offshore side
  of the wave field is incident. A wall of the flow stops the flow that crosses the line of symmetry obliquely, so it is
  not the same as the line of symmetry. The effect is checked with the case `bar_1w_wide`, which looks at the central
  rip of a domain three times wider alongshore (three channels).

The ratio of the rip spacing to the surf-zone width is about 2, within the range of observations (1.5–8) that Haller et al.
(2002)[^hal02] cite.

Six cases are computed. `param.txt` (case `bar`) is the annotated template, and `make_init.py` writes the
`param_<case>.txt` of the other cases by replacing lines.

| Case | Bathymetry | Wave–current coupling | Grid | Duration |
|---|---|---|---|---|
| `bar` | channel in a bar | two-way (`f_wf_current = 1`) | 5 m | 1 hour |
| `bar_1w` | channel in a bar | one-way (`f_wf_current = 0`) | 5 m | 1 hour |
| `bar_dx25` | channel in a bar | two-way | 2.5 m | 1 hour |
| `cusp` | wavy shoreline | two-way | 5 m | 1 hour |
| `cusp_1w` | wavy shoreline | one-way | 5 m | 1 hour |
| `bar_1w_wide` | channel in a bar (900 m alongshore, three channels) | one-way | 5 m | 1 hour |

## How to run

```bash
cd examples/rip_current
make                     # links, and the bathymetry and settings of all cases (make_init.py)
make run                 # computes the 6 cases in turn (about 2 hours with one thread; bar_dx25 takes most of it)
python3 plot_results.py  # figures in figs/ and the table (argument en draws the English version into en/figs/; setup.webp can be drawn before computing)
```

For a single case, `./encflow param.txt` (case `bar`; about 10 minutes with one thread).

## Results

With `wf_flow = 2`, the output velocities u and v are Lagrangian mean velocities (the speed of the mass transport of
water). The Eulerian mean velocity that a current meter measures is u − Wsx (Wsx is the speed of the Stokes transport).
Over a rip the Stokes transport is directed onshore, so the offshore Eulerian mean velocity is the larger one. The figures
and tables show the values after one hour.

### Channel in a bar

![Flow and wave height, channel in a bar](figs/flow_bar.webp)

Top: speed and direction of the mean flow (Lagrangian). Bottom: significant wave height. Left: two-way coupling; right:
one-way coupling. The grey lines are still-water depth contours, the black line is the shoreline.

![Sections, channel in a bar](figs/profiles_bar.svg)

(a) Cross-shore velocity on the rip axis (y = 150 m) and over the bar (y = 0, 300 m). (b) Significant wave height.
(c) Mean water level. (d) Alongshore flow behind the bar (feeder currents).

| Case | Peak rip velocity (m/s) | The same, Eulerian mean (m/s) | Offshore reach after one hour (m) | Peak feeder current (m/s) | Peak wave height offshore of the channel (m) |
|---|---|---|---|---|---|
| `bar` (two-way) | 0.49 | 0.64 | 373 | 0.37 | 1.58 |
| `bar_1w` (one-way) | 0.89 | 0.96 | 558 | 0.39 | 1.20 |
| `bar_dx25` (two-way, 2.5 m grid) | 0.54 | 0.69 | 429 | 0.40 | 1.62 |
| `bar_1w_wide` (one-way, centre of a domain three times wider alongshore) | 0.89 | 0.96 | 558 | 0.39 | 1.20 |

The peak rip velocity is the maximum of the offshore velocity averaged over the two rows of the rip axis; in every case
it occurs just offshore of the bar crest (x_s = 126–128 m). The offshore reach is the farthest position where the
offshore velocity on the axis is at least 0.1 m/s (the head of the rip; it is still moving offshore after one hour).

- Over the bar the waves break and their height falls from 1.2 m to 0.7 m, and the mean water level in the trough rises
  by 5–6 cm. On the channel axis breaking is weaker, and the water level just shoreward of the bar crest (x_s = 108 m)
  is 3 cm lower than over the bar. This difference drives the feeder currents. The difference is nearly the same for
  both couplings (3.0 cm two-way, 2.7 cm one-way).
- The feeder currents are fastest at x_s = 108 m and converge on y = 150 m from both sides of the channel. Their speed
  is also nearly the same for both couplings (0.37 and 0.39 m/s).
- The difference lies in the waves in the channel. With two-way coupling, waves against the rip grow to 1.58 m offshore
  of the channel and break at its entrance. The force of the breaking waves is directed onshore (520 N/m integrated over
  x_s = 80–200 m on the channel axis) and pushes the rip back. With one-way coupling, the waves in the channel travel to
  the shoreline breaking more weakly than over the bar (1.18 m at x_s = 128 m falls to 0.86 m at 78 m), and the force
  over the same stretch is directed offshore (290 N/m).
- After one hour, the one-way rip keeps at least 0.1 m/s up to 560 m offshore, and its head is still moving offshore at
  about 50 m per 10 minutes. With two-way coupling, the rip spreads and weakens offshore of the channel, and the advance
  of its head (370 m) slows to about 15 m per 10 minutes.
- With two-way coupling, the heightened waves that passed through the channel break near the shoreline and make an
  onshore flow on the shoreward part of the channel axis (up to 90 m from the shoreline, up to 0.17 m/s). With one-way
  coupling the flow is offshore there too. Haller et al. (2002)[^hal02] observed in their basin a secondary circulation
  caused by waves that passed through the channel and broke near the shoreline.

### Wavy shoreline

![Flow and wave height, wavy shoreline](figs/flow_cusp.webp)

Top: speed and direction of the mean flow (Lagrangian). Bottom: significant wave height. Left: two-way coupling; right:
one-way coupling.

![Sections, wavy shoreline](figs/profiles_cusp.svg)

(a) Cross-shore velocity on the embayment axis (y = 150 m) and over the horns (y = 0, 300 m). (b) Significant wave
height. (c) Mean water level. (d) Alongshore flow near the shoreline (x_s = 27.5 m).

| Case | Peak rip velocity (m/s) | The same, Eulerian mean (m/s) | Offshore reach after one hour (m) | Peak flow along the shore (m/s) | Peak onshore flow over the horns (m/s) |
|---|---|---|---|---|---|
| `cusp` (two-way) | 0.40 | 0.55 | 318 | 0.64 | 0.34 |
| `cusp_1w` (one-way) | 0.70 | 0.79 | 503 | 0.60 | 0.31 |

- The offshore waves refract onto the shallow water in front of the horns (with one-way coupling the wave height at
  x_s = 152 m is 1.25 m over the horns and 1.15 m on the embayment axis). The waves in front of the horns break earlier
  and raise the water level near the shoreline more than in the embayment (the mean water level at x_s = 42 m is
  11.3 cm over the horns and 3.3 cm on the embayment axis).
- This difference in water level drives a flow along the shoreline toward the embayment. The flow is fastest at
  x_s = 27.5 m, peaking midway between the horn and the embayment (around y = 70–80 m and 220–230 m). Water is supplied
  by an onshore flow over the horns (peaking around x_s = 80 m), converges in the middle of the embayment and leaves
  offshore.
- The rip is weaker than in the channel of the bar and is fastest close to the shore (x_s = 68 m with two-way coupling,
  93 m with one-way; the shoreline of the embayment is at x_s = −25 m).
- With two-way coupling, waves against the rip grow to 1.38 m offshore of the embayment (1.17 m with one-way coupling),
  and the wave force integrated over x_s = 40–200 m on the embayment axis is 520 N/m onshore (60 N/m with one-way).
  The rip weakens by 42 %, and the flow along the shore near the shoreline becomes the faster one.

### Time evolution and grid

![Time evolution of the peak rip velocity and the position of the head](figs/history.svg)

(a) Peak offshore velocity on the rip axis. (b) Position of the head of the rip (the farthest position where the
offshore velocity on the axis is at least 0.1 m/s). From the output every 10 minutes.

- After the forcing is ramped up over 300 s, the peak rip velocity becomes steady in 20 minutes. From 20 minutes to one
  hour it changes by at most 1.1 %. The peak flow along the shore weakens by 6 % with two-way coupling on the wavy
  shoreline (it is still slowly weakening after one hour) and changes by at most 4 % in the other cases.
- The head of the rip is still moving offshore after one hour. With one-way coupling it keeps a speed of 50–60 m per
  10 minutes; with two-way coupling it slows to about 15 m in the last 10 minutes. Where the head stops cannot be told
  from this computation (the heads of real rips are dispersed by pulsation due to wave groups and by longshore
  currents).
- On the 2.5 m grid (`bar_dx25`) too, the peak rip velocity becomes steady in 20 minutes (0.54 m/s). After one hour
  the head of the rip moves at about 25 m per 10 minutes and reaches offshore a little faster than on the 5 m grid
  (about 15 m).

## What this model cannot represent and the limits of accuracy

- **Pulsation and instability of rips**: the wave field is phase-averaged and does not represent wave groups (wave
  height variations over tens of seconds to minutes), so the pulsation of rips by wave groups and the long-period
  water-level oscillations do not appear. The meandering of the jet and eddy shedding (instability of rips; Haller &
  Dalrymple 2001[^hd01]) do not grow either with this grid and a background viscosity of 0.05 m²/s, and the flow does
  not fluctuate (it becomes steady except for the head of the rip moving offshore). The speed of real rips varies
  greatly with time.
- **The choice of coupling makes a difference of nearly a factor of two**: between one-way and two-way coupling, the
  peak rip velocity is 0.89 and 0.49 m/s in the channel of the bar and 0.70 and 0.40 m/s on the wavy shoreline, and the
  offshore reach after one hour in the channel of the bar is 560 and 370 m. Two-way coupling represents the heightening
  of waves over a rip with phase-averaged waves without diffraction. The wave height offshore of the channel (1.58 m)
  includes the effect of waves turning and gathering at the edges of the current, and may be higher than in reality
  because diffraction does not smooth the gathering. With two-way coupling in the basin example
  [rip_current_lab](../../rip_current_lab/en/README.md), the waves offshore of the channel are higher than measured
  (0.9–1.8 times the measurements at the measuring points offshore on the transect through the centre of the channel),
  and the maximum wave height offshore of the channel is 8.2 cm in test C (the measured maximum is 6.8 cm).
- **North and south sides**: the north and south sides are the lines of symmetry between neighbouring rips, represented
  by reflecting sides for the wave field and walls for the flow. The energy of the directionally spread waves that the
  north and south sides return is 50–52 % of the energy entering through the offshore side (reflected_W / in_W in the
  ledger `wavefield.csv`), and no waves leave through the sides (out_W is below 10⁻⁷ of in_W). A wall of the flow is not
  the same as a line of symmetry: when a domain halved by symmetry couples waves and flow two-way, the velocities can
  differ from those of the whole domain by 10–20 % (test [test/wfreflect](../../../test/wfreflect/en/README.md)). In this
  example, the central rip of `bar_1w_wide`, which solves a domain three times wider alongshore with one-way coupling,
  is the same as in the 300 m domain (velocity differences of 0.8 % rms and 1.3 cm/s at most, the largest over the bar
  in the row next to the wall). A trial computation of the same comparison with two-way coupling (not included in
  the cases of this example) also gives velocity differences of only 0.4 % rms and 0.6 cm/s at most.
- **Depth-averaged flow**: the vertical structure of a rip (the difference between the surface and the bottom layer) and
  the undertow near the bottom over the bar are not represented. The surface flow that carries swimmers and floating
  objects differs from the depth-averaged flow.
- **Strength of mixing and viscosity**: the coefficient M of horizontal mixing by wave breaking (`wf_break_visc`) and
  the background viscosity are calibration quantities that change the width and peak of the rip. This example uses the
  default from the literature and the guide's recommendation without calibration.
- **Fixed bed**: the morphological change in which rips scour channels and the channels pin the rips is not computed
  (sediment is computed by `f_wfsed`;
  [Coastal wave field](../../../docs/en/users_guide/wavefield.md#action-on-sediment-f_wfsed)).
- **The spacing is given**: the north and south sides fix the rip spacing (300 m). How the spacing is
  selected is not addressed. Tidal variation (rips often strengthen at low tide) is not included either.

## References

[^cas16]: Castelle, B., T. Scott, R. W. Brander and R. J. McCarroll (2016): Rip current types, circulation and hazard. *Earth-Science Reviews*, 163, 1–21. doi:10.1016/j.earscirev.2016.09.008 (classification of rip current types)
[^tho07]: Thornton, E. B., J. MacMahan and A. H. Sallenger Jr. (2007): Rip currents, mega-cusps, and eroding dunes. *Marine Geology*, 240, 151–167. doi:10.1016/j.margeo.2007.02.018 (observations of rips in mega-cusp embayments and dune erosion)
[^yu03]: Yu, J. and D. N. Slinn (2003): Effects of wave-current interaction on rip currents. *Journal of Geophysical Research*, 108(C3), 3088. doi:10.1029/2001JC001105 (the wave–current interaction weakens rips and shortens their offshore extent)
[^hal02]: Haller, M. C., R. A. Dalrymple and I. A. Svendsen (2002): Experimental study of nearshore dynamics on a barred beach with rip channels. *Journal of Geophysical Research*, 107(C6), 3061. doi:10.1029/2001JC000955 (the observed range 1.5–8 of the ratio of rip spacing to surf-zone width is from Huntley & Short 1992, cited there; the secondary circulation near the shoreline)
[^hd01]: Haller, M. C. and R. A. Dalrymple (2001): Rip current instabilities. *Journal of Fluid Mechanics*, 433, 161–192.

## Related documents

- Primer [Waves and currents on the coast](../../../docs/en/users_guide/coastal_waves.md) (how broken waves raise the water
  level and drive currents)
- [Coastal wave field](../../../docs/en/users_guide/wavefield.md) (wave forcing `wf_flow`, change of waves by currents
  `f_wf_current`, background viscosity)
- [Explanation of the coastal wave field](../../../docs/en/users_guide/wavefield_models.md) (sources of the formulas and
  defaults)
- Example [rip_current_lab](../../rip_current_lab/en/README.md) (comparison with a basin experiment on a barred beach
  with rip channels)
- Tests [test/wfcurrent](../../../test/wfcurrent/en/README.md) (setup, longshore current, return flow) and
  [test/wfdoppler](../../../test/wfdoppler/en/README.md) (change of waves by currents)
