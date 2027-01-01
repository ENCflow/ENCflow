# delta — formation of a river-mouth delta, and how the sand/mud ratio, vegetation and waves change its shape

> English mirror of examples/delta/README.md. The Japanese file is the master copy.

[日本語](../README.md)

When a river carrying sediment flows into the still water of a sea or lake, sand settles in front
of the mouth to form a mouth bar, the flow splits around both sides of the bar, and another bar
forms at the end of each new channel. A river-mouth delta grows by repeating this. The shape of a
delta is set by the amount and grain size of the sediment the river carries, by the variation of
the discharge and by vegetation, and by how waves and tides redistribute that sediment. This
example starts from the simplest configuration, a river flowing into a calm sea without waves,
adds the mechanisms one at a time in the order sand/mud ratio, floods and vegetation, oblique
waves, the coastal wave field that resolves the waves, and tides, and compares how the shape of the
delta changes. Use it as a guide to choosing which ENCflow mechanisms the delta you want to
reproduce needs. The values are schematic, chosen to make the phenomena visible, and do not
reproduce any particular delta.

**Contents**

- [What happens in real deltas](#what-happens-in-real-deltas)
- [Mechanisms needed for the reproduction](#mechanisms-needed-for-the-reproduction)
- [Geometry and settings](#geometry-and-settings)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from real phenomena)](#what-this-model-cannot-represent-differences-from-real-phenomena)
- [Notes](#notes)
- [Entry points for sensitivity experiments](#entry-points-for-sensitivity-experiments)

## What happens in real deltas

- **Mouth bar and bifurcation**: on entering the sea, the river flow spreads sideways as a jet and
  slows down abruptly. The sand it carries drops just in front of the mouth and forms a mouth
  bar; once the bar has grown close to the water surface, the flow splits around both sides of
  it. The same happens at the end of each new channel, and repeated bifurcation builds a network
  of distributaries (Wright 1977; Edmonds & Slingerland 2007).
- **Lobes and avulsion**: as deposition at the end of the distributaries builds a protruding part
  (a lobe), the channel becomes longer and gentler, and eventually the flow switches to a shorter,
  steeper path and builds a new lobe elsewhere. The Mississippi River delta has grown by switching
  its lobes about every thousand years (Coleman et al. 1998).
- **Mud goes offshore, sand stays near the mouth**: fine mud settles slowly, so it is carried far
  from the mouth and spreads as a thin, wide layer offshore of the delta front (the prodelta).
- **Three forces that shape a delta**: depending on which of river sediment supply, waves and tides
  is strongest, deltas are classed as river-dominated (such as the bird's-foot of the Mississippi),
  wave-dominated (such as the cuspate arc of the São Francisco River in Brazil) and tide-dominated
  (such as the Ganges–Brahmaputra) (Galloway 1975). Real deltas lie somewhere between these three.
- **The ratio of sand to mud**: a delta of a muddy river tends to become a bird's-foot, with a few
  long distributaries reaching offshore between banks stiffened by mud; a delta of a sandy river
  tends to become a semicircular fan with many short distributaries (Orton & Reading 1993;
  Edmonds & Slingerland 2010).
- **Floods and vegetation**: sediment is carried mainly during floods, and at low flow the bars
  emerge from the water. When vegetation takes root on the emerged bars, they become harder to erode
  in the next flood and the distributaries stay in place. The cohesion of mud and vegetation both
  act to stiffen the banks (Lauzon & Murray 2018).
- **Waves**: oblique waves carry sand along the shore in the surf zone (longshore transport). The
  longshore transport smooths out the protrusion of the mouth, making the front a smooth arc, and
  extends a spit to the downdrift side. Depending on the ratio of the river's sand supply to the
  amount the waves can carry away on both sides of the mouth, a delta changes from a bird's-foot to
  an arcuate or cuspate shape (Nienhuis et al. 2015). A delta strongly exposed to oblique waves becomes
  asymmetric across the mouth: the updrift side is sandy, and more of the river's mud settles on the
  downdrift side (Bhattacharya & Giosan 2003). Waves also stir the mud and keep it from settling.
- **Tides**: at a mouth where the flow reverses with the rise and fall of the tide, bars elongated
  along the flow line up and the mouth widens seaward like a funnel (Dalrymple & Choi 2007).
  Distributaries subject to tides are reported to migrate more slowly and to be less easily flooded by
  the river (Hoitink et al. 2017).

How deltas form is explained from the beginning in the primer
[Sediment on coasts and at river mouths](../../../docs/en/users_guide/coastal_sediment.md#delta).

## Mechanisms needed for the reproduction

![Schematic of the mechanisms](figs/mechanism.webp)

Schematic (scales exaggerated; plan views have north up). (a)(b) What happens at a river mouth
without waves. (c)–(f) The shape of the delta as changed by the sand/mud ratio, vegetation and
waves. (g) The influence of tides (stages 6 and 7). The names in parentheses are the corresponding
cases. The panels show the shapes known from real deltas; how far they appear in the runs of this
example is described in the results of each stage.

**The delta to reproduce, and the mechanisms to add**: starting from a river mouth without waves
(stage 1), the mechanisms are added one at a time. Every stage from 2 on builds on the mechanisms
of stage 1 and adds its own (stage 5 replaces the longshore transport of stage 4 with the coastal
wave field, and stage 7 makes the river of stage 6 smaller).

| Stage | Phenomenon or delta to reproduce | Mechanisms to add | Main settings | Cases |
|---|---|---|---|---|
| 1 | Mouth bar, bifurcation, lobes, avulsion (the basis of a river-dominated delta) | Shallow-water flow, bedload of sand and suspended load of mud, correction of the transport direction by the bed slope, angle-of-repose avalanching. The sea is ordinary cells | `f_fluvial`, `fluv_bcfeed = 1`; `f_suspend`, `inflow_cs`, `f_bedfines`; `fluv_slope = 1`; `f_repose = 1`; `f_htype = 2`, `f_bc_e = 2` | base |
| 2 | A sand-rich and a mud-rich delta (width and depth of the channels, shape of the shoreline) | The same mechanisms as stage 1, changing the amount of mud (the inflow concentration) | `inflow_cs` | sand, mud |
| 3 | Distributaries under alternating floods and low flow, held by banks hardened by vegetation | Time series of the discharge, fixation by vegetation (weakened when submerged), bank erosion | `inflow_val`; `f_fixation` (`fix_tdec`, `fix_ctau_bank`); `f_berode` | varq, fix |
| 4 | A wave-influenced delta (a front smoothed by the waves, different shapes on the two sides of the mouth) | Longshore transport by oblique waves (an estimate without resolving the waves). The sand supply is given as a fixed amount | `fn_wave` (`wave_lsm`, `wave_vmax`); `inflow_qb`, `fluv_bcfeed = 0` | baseqb, wave |
| 5 | Stage 4 plus wave refraction, the shadow of the delta, wave-driven flow, stirring of mud, and sand pushed up by the swash | The coastal wave field, stirring and transport by waves, swash-zone transport (in place of the longshore transport of stage 4) | `fn_wavefield` (`wf_flow = 2`, `f_wf_current = 1`); `f_wfsed`; `f_wfswash`; background viscosity `p_diffusion_nu` | wfsed |
| 6 | A tide-influenced delta (flats flooded and exposed by the tide, flow at the mouth changing with the tide) | A time series of the tide level on the offshore side (a strip of sea mask). morfac lowered below that of the cases without tide (in this example the landform change in one tidal cycle cannot be called small); the sides crossing the coast treated as if the coast continued outside | `fn_sw`, `fn_tide` (`titype = 2`), `morfac`, `f_bc_n`, `f_bc_s = 3` | notide, tide |
| 7 | Towards the tide-dominated side: a delta where the tidal exchange exceeds the river discharge (flats on top of the delta and ebb channels; the shapes made by tidal currents moving sand back and forth do not appear at the scale of this example) | The same mechanisms as stage 6, with a smaller river discharge and sediment supply (making the tidal exchange relatively larger) | `inflow_val`, `inflow_qb` (river discharge and sediment), `morfac` | smallq, tidedom |

**Phenomena and mechanisms**:

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| The river flows into the sea, and the jet spreads and slows down | Shallow-water flow (momentum-conservative form; resolves the spreading and deceleration of the jet and the backwater at the mouth). The sea is ordinary cells with an initial water level, and the offshore side is a long-wave radiation boundary that holds the sea level | `f_htype = 2`, `e0`; `f_bc_e = 2` |
| The river carries sand, which settles in front of the mouth, forms a mouth bar and splits the flow | Bedload transport formula (Ashida–Michiue) and the bed continuity equation. From upstream comes as much sand as the flow can carry (capacity feed, which fixes the bed at the inlet) | `f_fluvial = 1`, `f_qbform = 1`, `fluv_bcfeed = 1` |
| Sand spreads to the flanks of the bars and the lobes become rounded | Correction of the transport direction by the bed slope, and avalanching of slopes steeper than the angle of repose | `fluv_slope = 1`, `f_repose = 1` |
| Mud is carried offshore and settles as a thin layer; the settled mud is resuspended | Advection and settling of suspended sediment (the effective settling velocity of mud is given directly). With the ledger of fines in the bed, only settled mud is resuspended | `f_suspend = 1`, `inflow_cs`, `susp_wf`, `f_bedfines = 1` |
| Floods and low flows alternate | Time series of the discharge of a segment inflow | `inflow_val` |
| Vegetation takes root on bars exposed at low flow and makes them harder to erode; it weakens when submerged for long | Degree of fixation: grows while out of the water and raises the erosion threshold and the roughness; decays when submerged. Its effect on banks is given by a separate coefficient | `f_fixation = 1`; `fix_tfix`, `fix_ctau`, `fix_cn`, `fix_tdec`, `fix_ctau_bank` |
| The flow erodes banks and makes them retreat | Bank erosion (a neighbouring cell higher than the water surface is collapsed by the shear on the bank toe) | `f_berode = 1` |
| Oblique waves carry sand along the shore in the surf zone | Longshore transport computed from the offshore waves (CERC formula) is moved as bedload in the surf zone. The shoreline orientation is taken from the depth gradient. Fast-flowing channel cells are excluded from the waves | `fn_wave`, `wave_lsm`, `wave_vmax` |
| Waves refract and break, the delta casts a shadow, and a longshore current develops. Waves stir sand and mud, and the swash pushes sand up | The coastal wave field (resolves the direction and height of the waves; the river-mouth current stops the waves), wave-driven flow, stirring and transport by waves and currents, swash-zone transport | `fn_wavefield`, `wf_flow = 2`, `f_wf_current = 1`, `f_wfsed = 1`, `f_wfswash = 1` |
| The tide rises and falls, flats are flooded and exposed, and the flow reverses | A time series of the tide level is given on a strip of sea mask a few columns wide along the offshore side; the sea inside it and the river mouth are solved by the shallow-water flow. The landform acceleration can be used only while the landform change in one tidal cycle is small ("Tides and landform acceleration" under "Notes") | `fn_sw`, `fn_tide`, `morfac` |
| Landform change is much slower than the flow | The amount of landform change is multiplied by morfac to shorten the time | `morfac` |

Secondary flow (the flow that deepens the outer bank of a meander, `f_secflow`) is not used. The
overall shape of a delta is set by the bifurcation at the mouth bar, and adding the secondary-flow
term to the flow at the edges of the jet and around the bars tends to pick up streamline
curvature that does not exist in reality. The settings of each mechanism are in the user's guide:
[bedload](../../../docs/en/users_guide/geomorph.md#bedload-f_fluvial) (capacity feed, slope
correction, fixation, bank erosion), [suspended
sediment](../../../docs/en/users_guide/geomorph.md#suspended-sediment-f_suspend) (ledger of fines),
[wave-driven longshore transport](../../../docs/en/users_guide/geomorph.md#wave-driven-longshore-transport-fn_wave),
[coastal wave field](../../../docs/en/users_guide/wavefield.md),
[tide level](../../../docs/en/users_guide/tide.md) and
[boundary conditions](../../../docs/en/users_guide/boundary.md) (long-wave radiation, lateral Neumann).

## Geometry and settings

![Set-up](figs/setup.webp)

Left: initial terrain and boundaries of base (north up). Middle: section along the channel centre.
Right: size of the domain of each case (origin at the river mouth).

- **Channel and land**: from the west side, a dug channel 30 m wide (6 cells; bed at −1 m, gradient
  1/1000) runs east for 150 m (base, baseqb, wave, wfsed) or 200 m (sand, mud, varq, fix) and
  connects to the flat basin floor through a 50 m slope from the mouth. Both banks are dry land at
  +1.5 m that cannot be eroded (soil depth 0). The channel bed is an erodible bed with 3 m of soil
  (in baseqb, wave and wfsed, which give the sand as a fixed amount, the channel is also a
  non-erodible conduit, and the sand starts to move once it leaves the mouth).
- **Sea**: the basin is 2 m deep (base, baseqb, wave, wfsed) or 1.5 m deep (sand, mud, varq, fix).
  The sea is represented not by a sea mask but by ordinary cells with an initial water level of
  0 m. The east side holds the sea level at 0 m with long-wave radiation; the north, south and west
  sides are walls (in stages 6 and 7 the north and south sides are lateral Neumann).
- **River**: 30 m³/s flows in through the 6 channel cells on the west side (varq and fix alternate
  floods of 30 m³/s and low flows of 6 m³/s, 20 min each). Sand (grain size 0.5 mm) comes from the
  capacity feed (the bed at the inlet is fixed and as much sand as the flow can carry enters from
  upstream); mud enters with the volume concentration `inflow_cs` and settles at 1 mm/s.
- **Tide (stages 6 and 7)**: the easternmost 3 columns (15 m) are a strip of sea mask, given the M2
  tide (period 12.42 hours) with a range of 2 m (amplitude 1 m). The run starts from the initial
  level 0 m (mean tide) on a rising tide. The tidal range is as large as the basin depth: the basin is
  1 m deep at low tide and 3 m at high tide. The north and south sides are lateral Neumann, as if the
  same coast continued outside.
- **Time**: the landform change is multiplied by morfac (100 or 200), so 15–20 hours of hydraulic
  computation show 1500–4000 hours of landform change (smallq, with the river at 1/10, uses
  morfac 1000 for 14900 hours of landform time; the tidal cases lower morfac and solve 5 tidal
  cycles = 62.1 hours of hydraulic time; for the limits of this lowering see "Tides and landform
  acceleration" under "Notes"). All times below are landform times.
- The grid spacing is 5 m, and make_init.py creates the inputs (`make`).

| Stage | Case | Parameter file | Domain, basin depth | River discharge, mud concentration | Mechanisms added | Landform time | Run time (4 threads) |
|---|---|---|---|---|---|---|---|
| 1 | base | param.txt | 1000 × 1200 m, 2 m | 30 m³/s, mud 0.0005 | — | 1500 h (morfac 100) | 1 h |
| 2 | sand | param_sand.txt | 1200 × 1600 m, 1.5 m | 30 m³/s, mud 0.00015 | less mud | 4000 h (morfac 200) | 1.5 h |
| 2 | mud | param_mud.txt | 1600 × 2600 m, 1.5 m | 30 m³/s, mud 0.001 | more mud | 4000 h | 3.5 h |
| 3 | varq | param_varq.txt | 1200 × 1600 m, 1.5 m | floods of 30 / low flows of 6 m³/s, 20 min each; mud 0.0005 | variation of the discharge | 4000 h | 1.5 h |
| 3 | fix | param_fix.txt | same | same | variation of the discharge + fixation by vegetation (c_τ 3, T_fix 100 h, roughness increment ratio 2, submerged decay T_dec 50 h, bank coefficient 0.5) + bank erosion | 4000 h | 1.5 h |
| 4 | baseqb | param_baseqb.txt | same as base | same as base; sand as a fixed feed of 0.00715 m³/s (about 1.25 times the sand of base) | reference without waves (sand given as a fixed amount) | 1500 h | 55 min |
| 4 | wave | param_wave.txt | same | same | longshore transport by offshore waves (significant wave height 0.6 m, period 6 s, from the east-southeast at an incidence angle of 30°) | 1500 h | 1 h |
| 5 | wfsed | param_wfsed.txt | same | same | the same waves as wave (directional spreading 20°) through the coastal wave field, stirring and transport by waves, and swash-zone transport | 1500 h | 2 h |
| 6 | notide | param_notide.txt | same as base (north and south sides lateral Neumann) | same as baseqb | reference without tide | 1490 h (morfac 100) | 1 h |
| 6 | tide | param_tide.txt | same (easternmost 3 columns = tidal strip) | same | M2 tide (range 2 m) | 1490 h (morfac 24, 5 tidal cycles) | 4 h |
| 7 | smallq | param_smallq.txt | same as notide | 3 m³/s (1/10), mud 0.0005, sand as a fixed feed of 0.000715 m³/s (1/10) | reference without tide (river reduced to 1/10) | 14900 h (morfac 1000) | 1 h |
| 7 | tidedom | param_tidedom.txt | same as tide | same as smallq | M2 tide (range 2 m) | 14900 h (morfac 240, 5 tidal cycles) | 4 h |

c_τ is the ratio by which the erosion threshold increases at full fixation (the roughness
increment ratio has the same form), T_fix is the time over which fixation progresses, and T_dec is
the time over which fixation weakens while submerged.

## How to run

```bash
cd examples/delta
make                                # links to the executables and the inputs (z_*.txt, sd_*.txt; for the tide, sw_tide.txt, tide_m2.txt)
./encflow param.txt                 # base (the others: ./encflow param_sand.txt etc.)
make ens                            # inputs and parameter files of the 6 realizations (run them with ./encflow param_ens_w1.txt etc.)
make morfac                         # settings of stage 7 with morfac lowered to 120 and 60 (run with ./encflow param_tidedom_mf120.txt etc.)
python3 plot_results.py base        # figures of one case: evolution of the deposit, final landform, time series (for the tidal cases also the flow in the last cycle, the water level and the discharge)
python3 plot_results.py tidecmp     # stages 6 and 7: comparison with no tide, figures and totals (after the four runs)
python3 plot_results.py morfac      # stage 7: figure and values of the comparison of morfac (after the 2 runs set up by make morfac)
python3 plot_compare.py             # stages 2-4 and the realizations: figures that set cases side by side, with the totals (only the cases with results)
python3 plot_compare.py table       # totals of the final landform of all cases (emerged land, maximum radius, shoreline radius, number of distributaries)
python3 plot_results.py mechanism   # schematic of the mechanisms (uses no results; setup draws the set-up figure)
```

Plotting needs Python 3 with NumPy, matplotlib and Pillow. The figures shown in the Japanese README go to figs/; the
other figures of plot_results.py go to the case directory as `fig_<case>_…`. With `en` among the arguments the figures have
English labels (those shown in this README go to en/figs/).

## Results

Emerged land is the area of cells seaward of the mouth with depth below 0.05 m; the shoreline
radius is the mean and standard deviation of the distance from the mouth to the shoreline (depth
0.05 m) (standard deviation / mean = rugosity); the maximum radius R is the distance from the mouth
to the farthest land; and the number of distributaries is the number of channels crossing arcs of
radius 0.5 R and 0.8 R centred on the mouth. The main channels are those that carry at least 5 % of the flow
(velocity × depth) across the arc 100 m from the mouth. All figures have north up; the colour is the change in
ground elevation (deposit thickness) and the black line is the shoreline.

The shape of the delta differs between realizations (see "The shape differs between realizations" under
"Notes"). Even a small change of the settings or the grid changes the positions of the lobes and the
number of distributaries. Among 6 realizations with small perturbations of the ground elevation (1200 h),
the deposit differs by only 0.2 %, the emerged land by 4 % and the maximum radius by 5 % (maximum minus
minimum, divided by the mean). The share of the flow that heads north at the mouth varies widely, from 42 to
75 %. Read the differences between the cases against this spread.

### Stage 1: a river mouth without waves — mouth bar, bifurcation, lobes (base)

![Evolution of base](figs/base_evolution.webp)

- **Mouth bar and bifurcation**: at 150 h of landform time a mouth bar 1–1.9 m thick forms in front of
  the mouth. At 300 h the flow splits equally around both sides of the bar (a little less than 40 % each
  to the northeast and to the southeast, across an arc 100 m from the mouth; the rest passes over the
  bar), and the edges of the bar start to become land.
- **Two distributaries**: at 600–1050 h one distributary about 50 m wide extends to the northeast and one
  to the southeast. The bar between them grows almost to the water surface (depth about 0.2 m), and 10 % of
  the water or less passes over it (across the arc 100 m from the mouth).
- **Switching of the channels**: as the two distributaries extend and their paths grow longer, the flow
  moves to the shorter path across the bar between them. The upstream end of the bar is eroded from
  900 h (it is 0.4 m lower by 1350 h), and at 1350 h the two merge into one channel about 140 m wide. At
  1500 h 90 % of the water runs straight out from the mouth and starts to build a new lobe ahead of it.
  By 1500 h the land has advanced 200 m from the mouth.
- **North–south symmetry**: the set-up is symmetric between north and south, so the landform also grows
  almost symmetrically until 900 h (the ground elevations at the same distance to the north and to the
  south differ by 0.03 m or less). In runs with small irregularities in the initial ground elevation, the flow
  divides equally between north and south until 300 h and then leans to one side or the other, differently in
  each realization (see "The shape differs between realizations" in the notes).
- **Separation of sand and mud**: at 1500 h there are 14.3×10³ m² of emerged land and 192×10³ m³ of
  deposit (97 % of the supply). The sediment that entered is 31×10³ m³ of sand and 87×10³ m³ of mud
  (solid volumes; the capacity feed enters with the composition of the bed at the inlet, so it includes
  the mud mixed in that bed). The sand forms the body of the delta (almost all of it within 200 m of the
  mouth), and the mud settles thinly over the prodelta outside it (mean thickness 0.6 m at 200–300 m from
  the mouth, 0.3 m at 300–400 m and a little less than 0.1 m at 400–600 m; lower right of the figure
  below).

![Final landform of base](figs/base_final.webp)

base at 1500 h. Upper left: ground elevation; upper right: depth; lower left: velocity; lower
right: mud fraction of the deposit.

### Stage 2: the ratio of sand to mud — the distributaries and the shoreline (sand, mud)

![Sand/mud ratio](figs/sandmud.webp)

Deposit thickness at 4000 h. Left: sand, with more sand; right: mud, with more mud.

| | sand (more sand) | mud (more mud) |
|---|---|---|
| Mud inflow concentration (sand fraction of the sediment that entered) | 0.00015 (53 %) | 0.001 (8 %) |
| Deposit (fraction of the supply) | 244×10³ m³ (98 %) | 815×10³ m³ (97 %) |
| Emerged land | 45×10³ m² | 265×10³ m² |
| Maximum radius | 352 m | 699 m |
| Shoreline radius, mean ± standard deviation (rugosity) | 252 ± 48 m (0.19) | 519 ± 83 m (0.16) |
| Rugosity, mean of the 10 outputs taken every 400 h | 0.21 | 0.22 |
| Edge ratio of the shoal (mean of the same 10 outputs) | 1.36 | 1.45 |
| Main channels (share of the flow, width × depth) | 1 (93 % in 142 m × 0.46 m) | 1 (98 % in 65 m × 0.83 m) |
| Distributaries (0.5 R / 0.8 R) | 19 / 10 | 3 / 5 |

(The edge ratio of the shoal is the length of the edge of the area shallower than 0.5 m, divided by the arc
of a half circle with the same area as the edge encloses: 1 for a half circle, larger the more ragged the edge.
The edge is the line through the farthest shoal cell in every 3° of direction seen from the mouth.)

- **With much sand, two wide and shallow channels run through to the front**: the flow leaving the mouth
  divides at the bars toward the north-east and south-east. At first some of it stays in the middle; it
  gradually gathers in the two channels (about 80 % of the flow from 2800 h on), which extend forward
  almost symmetrically about the mouth axis. The channels are wide and shallow (from 2800 h on, 60–90 m
  wide and 0.4–0.5 m deep on the 200 m arc around the mouth), a triangular piece of land remains between
  them, and the whole becomes a fan with corners. The table shows one main channel because the two have
  not yet separated at 100 m from the mouth. Of the 19 distributaries at 0.5 R in the table, 17 are narrow
  channels, 1–2 cells wide, that remain on the land (about 10 % of the flow together).
- **With much mud, two narrower and deeper channels grow long, and one of them survives**: until 2400 h the
  flow divides into two channels to the north-east and south-east, which lengthen almost symmetrically
  about the mouth axis. They are narrower and deeper than with much sand (40–50 m wide and 0.5–0.7 m deep
  on the same 200 m arc at 1600–2400 h), and by 2400 h both bend toward the coast near their ends. From
  2800 h the flow gathers in the southern one (70 % at 2800 h, 90 % at 3600 h), which breaks out eastward
  at its bend at 3200 h; at 4000 h nearly all of the flow passes through this single channel (58 m wide,
  0.85 m deep) heading east-south-east. Abandoned channels remain as grooves, and finger-like
  protrusions, built by the lengthening ends of the channels, line the edge of the lobes.
- **Compared at the same volume of deposit, it is the channels that differ**: 3.4 times more sediment enters
  in the run with more mud. When both deposits have reached about 245×10³ m³ (4000 h in sand, 1200 h in
  mud), the emerged land (45 and 44×10³ m²), the maximum radius (352 and 330 m) and the rugosity of the
  shoreline (0.19 and 0.18) are nearly the same. The channels differ: on the 200 m arc around the mouth the
  flow passes through two channels 70–80 m wide and 0.4–0.5 m deep with much sand, and through five
  channels 20–26 m wide and 0.6–0.7 m deep with much mud.
- **The difference in the raggedness of the shoreline depends on the measure and on the time of
  comparison**: the rugosity of the land does not differ even in the mean of the 10 outputs (0.21 and
  0.22). The edge of the shoal under water is more ragged with much mud. The edge ratio of the shoal is
  larger with much mud in every output from 800 h on (means 1.32 and 1.48). So is the number of cells
  along the edge of the bed above −0.3 m divided by the radius (in cells) of a half circle of the same area
  (the idea of Liang et al. 2015; 2.8 for a smooth half circle), with means of 4.3 and 5.7 from 1200 h on.
  At the same volume of deposit (the previous item), however, the edge ratios are 1.31 and 1.42 and the
  values from the edge cells 4.6 and 4.7, only slightly apart. The edge with much mud becomes ragged mainly
  after the delta has grown large and is lined by finger-like protrusions.
- **Comparison with other studies**: that the shoreline is more ragged the more mud or cohesive sediment
  there is has been reported from computations with the reduced-complexity model DeltaRCM (Liang et al.
  2015) and with Delft3D (Edmonds & Slingerland 2010, Caldwell & Edmonds 2014). The result here points the
  same way for the edge under water, but the shoreline of the land shows no difference. That the switching
  of the flow builds lobes in different directions agrees with the results of DeltaRCM. In laboratory
  experiments with cohesive sediment (Hoyal & Sheets 2009), too, the delta grows by repeated extension of
  distributaries and switching of the flow. The shape that appears in those computations when there is much
  mud, a few long distributaries reaching offshore (a bird's-foot), does not appear here just by adding mud
  ("Properties of mud" under "What this model cannot represent"). This is a comparison of one pair of runs,
  and the values change from realization to realization ("The shape differs between realizations" in the
  notes).

![Time series of the sand/mud cases](figs/sandmud_timeseries.svg)

From the left: emerged land, maximum radius, number of distributaries (0.5 R), rugosity (standard
deviation ÷ mean of the shoreline radius) and edge ratio of the shoal over time.

### Stage 3: floods and vegetation — distributaries changed by fixation (varq, fix)

![Fixation](figs/fixation.webp)

Deposit thickness at 4000 h (during a flood). Left: discharge variation only (varq); middle: reference
(strong fixation that does not weaken when submerged); right: fixation + submerged decay + bank
coefficient (fix).

| | Emerged land (10³ m²) | Maximum radius (m) | Shoreline radius mean / standard deviation (m) | Main distributaries (width and share of the flow on the arc 100 m from the mouth) | Number of distributaries (0.5 R / 0.8 R) |
|---|---|---|---|---|---|
| varq (discharge variation, no fixation) | 59 | 383 | 258 / 49 | 2 (88 % in 79 m, 5 % in 11 m) | 14 / 3 |
| Reference: strong fixation that does not weaken when submerged (c_τ 10, T_fix 20 h, no submerged decay) | 76 | 382 | 295 / 51 | 4 (45 % in 44 m, 23 % in 5 m, 11 % in 12 m, 5 % in 7 m) | 7 / 19 |
| fix (fixation + submerged decay + bank coefficient + bank erosion) | 68 | 478 | 285 / 81 | 2 (69 % in 66 m, 29 % in 36 m) | 14 / 9 |

(The share of the flow is the share in the sum of speed × depth along the arc. The numbers include narrow
channels one or two cells wide.)

- **Without fixation (varq)**: by 800 h the bar in front of the mouth has grown above the water, and the flow
  divides to the north-east and south-east. Until 2000 h the two channels lengthen almost symmetrically about
  the mouth axis (on the arc 100 m from the mouth each carries about 45 % of the flow in a width of 60–80 m),
  and the areas between and beside them become land. Between 2000 and 2400 h the land between the two is
  breached in front of the mouth and the flow breaks out to the east; from 2800 h on it gathers in a single
  channel heading east-north-east (80–90 % of the flow in a width of 65–80 m). The two abandoned channels
  remain as grooves. The land grows to about the water level of the floods: in the flood at 4000 h only about
  10 % of the land seen at low flow is under water.
- **Fixation + submerged decay + bank coefficient (fix)**: as in varq, the flow divides into two channels, to
  the north-east and to the south-east. The land between them is fixed and is hardly lowered (60–100 m from the
  mouth by 0.02 m on average from 1600 to 2400 h, against 0.24 m in varq), and the two channels keep lengthening,
  almost symmetrically, until 3200 h. They are narrower and deeper than in varq: at 2000 h, on the arc 100 m from
  the mouth, 40 m wide and 0.53 m deep (58 m and 0.40 m in varq). Between 2800 and 3600 h a narrow channel cuts
  through the land between them and breaks out to the east; at 3600 h 60 % of the flow takes it. At 4000 h 70 % of
  the flow gathers in this main channel, 66 m wide, and the other 30 % still runs through the old south-eastern
  distributary (both on the arc 100 m from the mouth).
- **Fixation changes the shape of the channels and the time at which the flow switches**: the amount of
  deposit hardly changes (282 in varq and 279×10³ m³ in fix), and the emerged land is somewhat larger
  in fix (59 and 68×10³ m²). With fixation the channels are narrower and deeper, and the land between
  them is breached, and the flow moves to the east, about 1200 h later. The share of the land whose bed
  drops by more than 0.1 m by the next output (400 h later) is 12–21 % in varq and 6–11 % in fix in the
  four comparisons from 800 to 2400 h (after that it is 6 % or less in both). The shape of the shoreline
  differs little: in the mean of the 10 outputs taken every 400 h, the rugosity (standard deviation /
  mean) is 0.24 in fix and 0.21 in varq, and the number of distributaries (0.5 R) is 7 and 6. The maximum
  radius is larger in fix: 321 and 291 m at 2800 h, 478 and 383 m at 4000 h. The difference is large at
  4000 h because a new lobe has begun to grow where the flow leaves the breached land. This is a
  comparison of one pair of runs, so the differences also contain the differences between realizations
  ("The shape differs between realizations" in the notes).
- **Strong fixation that does not weaken when submerged (reference)**: until 1600 h the delta grows as in
  varq and fix, with the flow divided to the north-east and south-east. The two channels then branch into
  narrow channels between the hardened land, but to the end about half of the flow goes to each side, and
  it does not switch. At 4000 h, on the arc 200 m from the mouth, four channels 16–26 m wide share 80 %
  of the flow, the largest of them taking one third. The hardened land is hardly lowered (the share of the
  land whose bed drops by more than 0.1 m by the next output is 2–7 % in the four comparisons from 800 to
  2400 h and about 1 % after that). What forms is not a bird's-foot, with a few long distributaries
  reaching offshore, but a fan cut by many narrow channels. The land, 76×10³ m², is the largest of the
  three runs and fills 33 % of the half disc with the maximum radius (25 % in varq, 19 % in fix). The
  amount of deposit (278×10³ m³) is nearly the same as in the other two. Some channels are a single
  cell (5 m) wide: one of them, 1.6 m deep, carries 20 % of the flow in the south-east, 100 m from the
  mouth, and others run along the coast. The grid does not resolve channels one to a few cells wide, so
  expect the width and number of the narrow channels to change with the grid spacing. Real vegetation
  weakens when it stays under water for long, so fix gives the decay under water, `fix_tdec`, a value of
  about the duration of a flood.
- **Comparison with other studies**: in computations with the simplified model DeltaRCM, vegetation makes
  the shoreline more ragged and the channels deeper, narrower and less mobile (Lauzon & Murray 2018). In
  this example, too, the channels are narrower and deeper, and the flow switches later. During the flood
  at 4000 h, when the flow has mostly gathered in one channel in both, the area it passes through (60–300 m
  from the mouth) is 16 % smaller in fix than in varq (21.9 and 26.1×10³ m²), and the depth (mean
  weighted by the discharge) is 1.2 times as large (0.68 and 0.57 m); at 2800 h, when the flow of fix is
  still in two channels, the area is larger in fix. The raggedness of the shoreline hardly differs between
  fix and varq. With the strong fixation (reference) the channels differ even more from varq (17.6×10³ m²
  and 0.72 m), and the flow does not switch, but the shoreline is not more ragged either (mean rugosity
  of the 10 outputs 0.23).
- **Bank erosion**: the bank erosion law moved 0.1×10³ m³ of sediment from the banks by 4000 h (bulk volume;
  0.04 % of the deposit), so its contribution to the amounts is small. Whether it helped the land between the
  two channels to be breached has not been checked.

![Final landform of fix](figs/fix_final.webp)

fix at 4000 h (the panels are arranged as in the final landform of base).

### Stage 4: oblique waves — a front parallel to the wave crests and a spit growing downdrift (baseqb, wave)

![Without and with waves](figs/wave_cmp.webp)

Deposit thickness at 1500 h. Left: without waves (baseqb); middle: reference (wave with
`wave_lsm = 0`: the depth from which the shoreline orientation is taken is smoothed with the
default cell-radius kernel (radius 2 cells), so the orientation is set at the grid scale;
"cell-radius kernel" in the figure title); right: with waves (wave, `wave_lsm = 10 m`). Black line:
depth 0.05 m (edge of the land); blue arrow: direction in which the waves travel. The sea is drawn as
far as x = 700 m.

wave adds offshore waves (significant wave height 0.6 m, period 6 s, coming from the
east-southeast at an incidence angle of 30° to the shoreline) to baseqb, the reference without
waves. The river sand supply is the same (38.6×10³ m³ solid). The ratio R (Nienhuis et al. 2015) of
this sand supply (0.012 m³/s in bulk) to the largest amount these waves can carry away on both sides
of the mouth (0.067 m³/s on each side and 0.13 m³/s on both by the CERC formula) is about 0.1; it is
below 1, so the waves dominate. The shoreline orientation is taken after smoothing over a length
`wave_lsm = 10 m` (twice the grid spacing).

| Landform 1500 h | baseqb (no waves) | wave (with waves) | Reference: wave with `wave_lsm = 0` |
|---|---|---|---|
| Deposit (bulk) | 193×10³ m³ | 195×10³ m³ | 195×10³ m³ |
| Emerged land (of which mostly mud) | 18.3×10³ m² (8.2×10³ m²) | 22.0×10³ m² (13.0×10³ m²) | 28.3×10³ m² (15.3×10³ m²) |
| Area shallower than 0.5 m (including land) | 50.7×10³ m² | 49.7×10³ m² | 47.8×10³ m² |
| Offshore advance (from the original shoreline to the farthest land) | 228 m | 358 m | 318 m |
| Share of the sand (south of the mouth / in front / north) | 33 / 33 / 34 % | 31 / 46 / 23 % | 16 / 46 / 37 % |
| Area with more than 0.3 m of sand (alongshore × offshore) | 275 × 190 m | 400 × 270 m | 470 × 250 m |
| Main distributaries (width and share of the flow on the arc 100 m from the mouth) | 68 m (46 %), 68 m (45 %) | 86 m (85 %) | 56 m (91 %) |

("Mostly mud" is the land cells where more than half of the deposit is mud. "In front" is within 50 m
north and south of the channel axis. In the cases with waves the land extends far along the shore, so
the maximum radius and the shoreline radius do not represent the size of the delta and are left out of
this table. The offshore advance of wave is measured to the ridge of mud at the tip of the spit;
land that is mostly sand reaches 240 m.)

- **Without waves (baseqb)**: the flow, split at the bar in front of the mouth, stays split into two distributaries,
  one to the north and one to the south, up to 1500 h; they carry 46 % and 45 % of the flow. The front
  protrudes seaward at the ends of the two distributaries and is set back in front of the bar between them.
  Whether the flow gathers in one main channel, and which way it turns, differs between realizations (in
  base of stage 1 it gathered in one at 1350 h; "The shape differs between realizations" in the notes).
- **The front with waves (wave)**: the longshore transport spreads the sand that protrudes in front of the
  mouth to both sides, north and south, and the front of the sand platform (where the sand is thicker than
  0.3 m) lines up in almost one straight line from the south to the north of the mouth. Its normal points 26–28°
  south of east from 300 h to 1200 h, almost the direction from which the waves come (30°): the front is
  parallel to the dashed line of the evolution figure, with a deviation from a straight line of 6–15 m. The
  CERC transport becomes zero when the front is parallel to the wave crests, so the front settles at an angle
  to the crests that is just enough to carry the sand arriving from the mouth to both sides. The line bows
  slightly seaward: its normal is 33–42° in the half south of the axis of the mouth and 15–24° in the
  northern half. After 1200 h the front bulges seaward where the main channel reaches it ("The main channel,
  and the effect of the waves alone" below), so at 1500 h the normal has come back to 23° and the deviation
  from the straight line has grown to 21 m.
- **The spit north (downdrift) of the mouth with waves (wave)**: the sediment that moves north along the front
  settles beyond its northern end and builds a narrow spit that grows straight to the north-east, in line with
  the front. Its tip lies 172 m north of the axis of the mouth and 208 m seaward of the original shoreline at
  600 h, 242 m north and 258 m seaward at 900 h, and 418 m north and 358 m seaward at 1500 h. The part above
  the water is about 2 cells (10 m) wide. Where the shoreline turns around the tip, the angle to the waves
  exceeds about 42°, at which the transport is largest; beyond that point less can be carried on, so the
  sediment settles at the tip (high-angle waves; "Incidence angle of the waves" in the notes). Only the part
  near the root, however, contains sand (more than 0.3 m of sand reaches 138 m north of the axis at 900 h and
  222 m at 1500 h); beyond it the spit is a ridge of mud alone. This is because the formula of the longshore
  transport moves mud in the same way as sand; do not conclude that a spit of mud alone would grow on a real
  coast ("How the mud moves" below). The width of the spit, and whether it emerges from the water, change with
  the grid spacing ("Details of the spit" in the notes). Without ENCflow's own term that smooths small
  irregularities (`wave_bslp`), no spit forms at all in a run up to 600 h ("Shape of the front and
  `wave_bslp`" in the notes).
- **The mud shoal offshore**: much of the river mud settles on the sea bed in front of the sand
  platform. From about 600 h its top is shallower than the breaking depth (about 1.1 m), so the
  longshore transport also acts on this offshore shoal and lines the mud up in ridges 1–2 cells wide,
  parallel to the wave crests (the evolution figure below). By 1500 h the area off the sand platform that
  is shallower than the breaking depth has spread to 48×10³ m² (including land). The CERC formula gives
  the amount of sand carried by the whole surf zone along a shore, and nothing supports its use on a mud
  shoal away from the shore, so these ridges are an apparent pattern ("Shoals offshore and the CERC
  formula" in the notes).
- **The main channel, and the effect of the waves alone**: from 300 h to 450 h there is one main channel,
  which points 14–30° south of east and carries 83–92 % of the flow. From 600 h to 900 h the flow splits
  into 2–4 channels and also runs north-east and north; from 1050 h it gathers in one again (79–86 % of the flow),
  which points almost straight ahead (3–15° south of east). From 1200 h the sand it carries pushes out
  seaward across the front: just south of the axis of the mouth, the front lies about 30 m seaward of the
  straight line at 1200 h and about 50 m at 1500 h. The effect of the waves alone was checked by running 17 h
  with and without waves from the landforms at 300, 600 and 900 h of a run with the settings of wave. The sand
  that the waves carry away from the front of the mouth (within 50 m north and south of the axis) amounts to
  15–17 % of the sand brought by the river at 300 h and 900 h, and 36 % at 600 h. Of this sand 75–89 % goes
  north and the rest south.
- **How the land grows**: the land is larger than in baseqb (22.0 against 18.3×10³ m² at 1500 h, 15.4
  against 11.3×10³ m² at 1200 h). The gain is muddy land: at 1500 h land that is mostly sand falls from
  10.1 to 9.0×10³ m², and land that is mostly mud rises from 8.2 to 13.0×10³ m². The longshore transport
  moves sediment whatever the depth and stops at dry cells, so shallows fill up to the water surface and
  become narrow strips of land. Each case is a single run, so the differences also contain those between
  realizations.
- **How the mud moves**: this longshore transport moves the sediment with the composition of the bed, so mud
  deposited in shallow water also moves and becomes land. Almost all of the land that is mostly mud (12.4 of
  13.0×10³ m² at 1500 h) lies off the sand platform: at the tip and in the lee of the spit, on the ridges
  offshore and beside the main channel. Real waves stir the mud and keep it from settling, so this large gain
  of muddy land is a limitation of a formula that moves mud in the same way as sand (stage 5 computes the
  stirring of mud by the waves).
- **Effect of the domain sides**: the walls at the northern and southern sides are 600 m from the axis of the
  mouth. At 1500 h the land extends 418 m north and 288 m south, and neither the spit nor the ridges offshore
  reach the walls. Only the mud that settles thinly along the original coast and is carried north by the
  longshore transport reaches a wall (from about 1050 h; 0.5×10³ m³ within 100 m of the northern wall at
  1500 h).
- **Compared with real deltas**: of the features of deltas under strong oblique waves (panel (f) of the
  schematic), the smoothed front and the downdrift spit with mud in its lee do appear (from 900 h mud makes up
  50–60 % of the shallow deposit north of the mouth). The sandy plain on the updrift side (Bhattacharya &
  Giosan 2003) is not clear (the area of the sand platform at 1500 h does not differ much between the south
  and the north of the mouth, 23 and 20×10³ m²), because the original coast and sea bed of this example
  have no sediment, so no sand arrives along the shore from the updrift side.
- **Smoothing of the shoreline orientation, `wave_lsm`**: the direction of the longshore transport is
  set by the shoreline orientation taken from the depth gradient. If it is taken at the grid scale
  (reference column), the shoreline instability due to high-angle waves grows at the grid scale, and many
  narrow ridges, 1–2 cells wide, line up offshore. South of the mouth and farther offshore they run nearly parallel
  to the wave crests; north of it, nearer the shore, they follow the grid (almost due north). The outer part of
  these northern ridges is mud alone, and the longest extends 530 m north of the mouth axis by 900 h and then
  hardly grows, short of the wall at the northern side (600 m; 555 m at 1500 h). The small patch of land at the
  northern wall is mud that moved along the original shore and piled up before the wall. Take the shoreline
  orientation after smoothing over a physical length `wave_lsm` (twice the grid spacing to 1/4 of the surf-zone
  width). Setting `wave_lsm` does not, however, remove the ridges on the mud shoal offshore ("The mud shoal
  offshore" above).
- The small puddles left within the deposit form because the longshore transport does not move the sand
  of dry cells; angle-of-repose avalanching (`f_repose`) smooths them out. The checkerboard of single
  cells seen in the shallows south of the mouth and on the spit is an apparent pattern set by the grid
  spacing (the term of `wave_bslp` does not act on irregularities that alternate from cell to cell).

![Evolution with waves](figs/wave_evolution.webp)

Deposit thickness of wave through time. Blue arrow: direction in which the waves travel; dashed line:
direction of the wave crests.

### Stage 5: resolving the waves — refraction, shadow, longshore current, swash (wfsed)

![Evolution with the coastal wave field](figs/wfsed_evolution.webp)

wfsed gives the same river, feed and waves as wave, not through the CERC-type longshore transport
(`fn_wave`) but through the coastal wave field (`fn_wavefield`), which resolves the waves, and
stirring and transport by waves. The offshore waves (significant wave height 0.6 m, period 6 s,
direction of travel 150°, directional spreading 20°) enter from the east side, and the wave field
computes refraction, breaking and the shadow of the delta itself. The river-mouth jet stops the
waves through the change of waves by currents (`f_wf_current = 1`; the counterpart of `wave_vmax`
in wave). The wave-driven flow (radiation stress with the roller, GLM, wave–current friction;
`wf_flow = 2`) drives a flow along the shore, and sand and mud are stirred by the orbital
velocity of the waves and carried by the Eulerian mean velocity and the onshore velocity due to
wave skewness and asymmetry (`f_wfsed = 1`). At the shoreline, the swash-zone transport
(`f_wfswash = 1`, equilibrium foreshore slope `wfswash_tanbe = 0.1`) pushes the sand of the
shallows up to the height the swash reaches. On the north and south sides the waves are lateral
Neumann (the same coast continues outside) and the flow meets walls (as in wave).

| Landform 1500 h | wfsed | Reference: without swash-zone transport (`f_wfswash = 0`) | No waves (baseqb) |
|---|---|---|---|
| Deposit (bulk) | 133.5×10³ m³ (sand 64×10³ m³ = 100 % of the supply, mud 69×10³ m³ = 51 %) | 133.5×10³ m³ (sand 64×10³ m³ = 100 % of the supply, mud 69×10³ m³ = 51 %) | 193×10³ m³ (sand 64×10³ m³ = 100 % of the supply, mud 129×10³ m³ = 96 %) |
| Emerged land (of which mostly mud) | 6.3×10³ m² (0.5×10³ m²) | 4.3×10³ m² (0.3×10³ m²) | 18.3×10³ m² (8.2×10³ m²) |
| Mean ground elevation of the land (above still water) | 0.25 m | 0.06 m | 0.03 m |
| Area shallower than 0.5 m (including land) | 25.5×10³ m² | 31.2×10³ m² | 50.7×10³ m² |
| Offshore advance (from the original coastline to the farthest land offshore) | 142 m | 132 m | 228 m |
| Sand platform (at least 0.5 m thick; alongshore × offshore) | 275 × 200 m | 280 × 200 m | 270 × 190 m |
| Share of the sand (south / in front / north of the mouth) | 25 / 46 / 29 % | 26 / 46 / 28 % | 33 / 33 / 34 % |

(The deposit, emerged land and advance are the totals of `python3 plot_results.py wfsed`; the rest was
computed from the final ground elevation Z, mud thickness Sf and depth H. The mostly-mud land and "in
front" are taken as in the table of stage 4. The reference column is a run with `f_wfswash` set to 0 in
param_wfsed.txt.)

- **How the sand spreads**: at first the sand settles towards the north (downdrift) of the mouth. At 450 h
  the centroid of the sand is on the channel axis in baseqb without waves, 16 m to the south (updrift)
  in wave with the CERC formula, and 17 m to the north in wfsed. When the waves are resolved, 60–70 %
  of the flow leaving the mouth heads north of the axis until 300 h and carries the sand north. From 600 h,
  60–70 % of the flow (55 % at 1500 h) heads south of the axis and sand also settles on the south
  side, and by 1500 h the centroid is back within 5 m of the axis. The result is a sand platform in
  front of the mouth, about as large as in baseqb without waves. Unlike in wave, neither a straight
  front parallel to the wave crests nor a spit growing from it forms.
- **The wave-driven flow**: the waves come from the east-south-east, so at first, while the platform is
  still small (landform 100 h), the flow runs north along the coast both north and south of the mouth
  (about 0.1 m/s just off the shoreline). As the platform grows, the flow parts at the platform. At 1500 h
  it runs north along the shore on the north side (about 0.1–0.2 m/s) and turns offshore at the north
  wall. On the south side it runs south (about 0.1–0.4 m/s), meets a weak flow coming along the shore
  from the south about 350 m from the mouth, and turns offshore there.
- **How land forms**: land appears at 450 h of landform time and keeps growing until 1500 h. Until 900 h
  most of it is the crest of the bar at about the still water level (median height 0.06 m at 900 h).
  After that the swash-zone transport piles sand up to the height the swash reaches, and at 1500 h the
  land is a rise averaging 0.25 m and reaching 0.6–0.9 m above the still water level. At first 90 % of
  the land is on the north side of the mouth; it spreads to the south side too, and at 1500 h 70 % is on
  the north side. The swash zone is about one cell wide, so the edges of the land are ragged at the
  scale of one cell and shallow pools (up to 4 cells, just over half of them one cell) remain inside the
  land. By the end, the swash-zone transport has moved 1.6×10³ m³ (solid) of sand onto the dry
  foreshore and 0.2×10³ m³ off it.
- **Without the swash-zone transport (reference column)**: the sand stays in the shallows; the emerged
  land is 4.3×10³ m², 70 % of that with the swash-zone transport, the land averages 0.06 m in elevation
  (bar crests at about the still water level; below 0.2 m everywhere), and the shallows remain
  correspondingly wider. Up to 1200 h the swash-zone transport does not increase the emerged land
  (3.6×10³ m² at 1200 h, against 3.5×10³ m² without it); the difference opens after that. The amount of
  emerged land depends on the coefficients of the swash-zone transport and on the equilibrium foreshore
  slope `wfswash_tanbe` (a quantity given from the grain size), so read the shape of the shoreline
  together with wave (CERC) ("Swash-zone transport" in the [user's
  guide](../../../docs/en/users_guide/wavefield.md#swash-zone-transport-f_wfswash)).
- **A third of the land of the run without waves**: the emerged land is 34 % of that of baseqb (at 1200 h,
  too, it is 3.6 against 11.3×10³ m², and this difference is larger than the spread of 9.8–10.2×10³ m²
  among the 6 realizations of the base configuration). Over 60 % of the difference is land that is mostly
  mud: the waves stir the mud in shallow water and keep it from settling, so the shallows beside the
  platform do not fill with mud. In wave (CERC), on the contrary, mud is carried along the shore in the
  same way as sand and fills the shallows, so the emerged land is 22.0×10³ m², 60 % of which is
  mostly mud (stage 4).
- **Mud**: 51 % of the mud supply is deposited (96 % in baseqb). At the end, 42 % is suspended in the
  water, and 7 % has left through the open east side. Of the deposited mud, 60 % lies near the shore
  north and south of the platform (within 150 m of the original coastline; 42 % on the north side, 16 %
  on the south side) and most of the rest 150–350 m from it; almost none settles farther offshore (x >
  500 m; 1 % of the deposited mud). The mud does not settle while the waves stir it, so the share that
  stays suspended depends on the time solved (15 h of hydraulics) and on the size of the basin.

![Final landform with the coastal wave field](figs/wfsed_final.webp)

wfsed at 1500 h (the panels are arranged as in the final landform of base).

### Stage 6: tides — a river mouth with rise and fall (notide, tide)

![Without and with tide](figs/tide_cmp.webp)

Landform 1490 h (tide at the rising mean tide). Left pair: deposit thickness and shoreline. Right pair:
classes of bed elevation (at or below the low-tide level −1 m, intertidal height −1 to +1 m, at or above
the high-tide level +1 m). In each pair, left: without tide (notide); right: with tide (tide).

tide adds an M2 tide with a range of 2 m to the same river (30 m³/s) and sediment as notide, the
reference without tide. notide is baseqb with the north and south sides lateral Neumann as in tide;
the two differ only in the tide and in the landform acceleration (morfac 100 in notide, 24 in tide).

| Landform 1490 h | notide (without tide) | tide (with tide) |
|---|---|---|
| Deposit (bulk) | 192×10³ m³ (sand 64×10³ m³ = all of the sand fed, mud 128×10³ m³ = 96 % of the supply) | 196×10³ m³ (sand 64×10³ m³ = all of the sand fed, mud 132×10³ m³ = 98 % of the supply) |
| Sediment carried out by bedload through the north and south sides (solid) | 0 | 0 |
| Extent of the sand body (sand 0.3 m or thicker): along the coast × offshore | 270 m × 192 m | 510 m × 238 m |
| Emerged land (depth below 0.05 m at mean tide) | 17.8×10³ m² | 5.5×10³ m² (mostly the island of the mouth bar; top at +0.68 m) |
| Flats (dry at low tide, flooded at high tide) | — | 64.9×10³ m² |
| Discharge at the mouth (last cycle) | 30 m³/s | 29.4–30.6 m³/s (never reversed) |
| Tidal discharge in and out of the flats πP/T (P = water volume over the flats at high tide) | — | 7.7 m³/s (26 % of the river) |

(Totals of `python3 plot_results.py tidecmp` and the ledger at the end of the run (sediment that left
through the north and south sides). The split into sand and mud is from the final bed elevation Z and
the mud thickness Sf. πP/T is the amplitude of the discharge in and out of the flats approximated by a
sine, a measure for this example.)

- **The outlet of the river changes between high and low tide**: at high tide the river water passes
  over the submerged bar and spreads offshore. As the tide falls, the bar in front of the mouth (top at
  +0.68 m) emerges as an island and the river flow splits on both sides of it. The two channels run
  along the coast for about 100 m, one to the north and one to the south, then turn offshore through the
  deposit and reach the sea (at most 1.9 m/s at the low tide of the last cycle). The water is shared
  almost equally (60 m from the mouth, the north channel takes 50–61 % at the low tides of the second
  to fifth cycles); the places where the channels turn offshore and their courses beyond that change
  from cycle to cycle.
- **The deposit spreads along the coast**: the flow running along the coast at every low tide carries
  sand, so the sand body extends 510 m along the coast, more than in notide without tide (270 m). In
  the first cycle the channels run directly in front of the coast and spread the sand to the north and
  south; from the second cycle on it also spreads offshore. At mean tide 5.5×10³ m² are land,
  30 % of notide. Instead, 65×10³ m² of flats appear at low tide.
- **Still river-dominated**: the channel is narrow and its banks are higher than high tide, so little
  water is stored by the tide upstream of the mouth, and the discharge at the mouth stays at 29.4–30.6
  m³/s without reversing. The tidal discharge in and out of the flats is also 26 % of the river. Even
  on the rising tide, only 2–13 % of the cells of the channels that carry the river water at low tide
  flow landward (faster than 0.05 m/s; third to fifth tidal cycles), and the tidal current in the basin
  is about 0.05 m/s (0.07 m/s at most in the last cycle), short of the speed at which sand starts to
  move (about 0.25–0.3 m/s for depths of 1–2 m, from the critical dimensionless shear stress 0.05).
  tide is a tide-influenced, river-dominated delta: the tide changes the shape through the rise and fall
  of the water level (by moving the outlet of the river and changing the strength of the backwater) more
  than through tidal currents.
- **The channel at low tide**: even when the sea falls to −1 m at low tide, the water level of the
  channel just inside the mouth stays at −0.58 m (set by the water level of the flow paths beyond the
  mouth), and the flow there speeds up to 1.8 m/s (0.5 m/s at high tide). Computations with Delft3D
  also show that at low tide the water surface of the river is drawn down towards the mouth and the flow
  accelerates there (Leonardi et al. 2013). The sand that settles in the river channel under the backwater
  of high tide (0.6 m thick on average over the channel) is washed out by the fast flow from the ebb to
  low tide.
- **The channels along the coast**: the channels run directly in front of the coast probably because the
  coast of this example is a vertical step that cannot be eroded (land at +1.5 m, bed −1.2 m in front of
  it). Real tidal coasts are gently sloping flats, and the river reaches the sea through channels cut
  into the flats (no comparison with a gently sloping coast has been made).

![Flow in the last cycle](figs/tide_phases.webp)

Flow in the last tidal cycle of tide (landform 1192–1490 h). From the left: flood (mean tide),
high tide, ebb (mean tide), low tide. Colour is the speed, arrows the direction of the flow, and tan
the dry areas.

![Water level and discharge at the mouth](figs/tide_series.svg)

Top: water level in the channel just inside the mouth, 100 m off the mouth and in the middle of the
basin, with the imposed tide (the line 100 m off the mouth is horizontal at the bed elevation while
that point is dry). Bottom: discharge through the mouth.

### Stage 7: a smaller river — flats and ebb channels (smallq, tidedom)

![Without and with tide (river 1/10)](figs/tidedom_cmp.webp)

Landform 14900 h (tidedom at the rising mean tide). The panels are arranged as in the figure of
stage 6 (in each pair, left: without tide, smallq; right: with tide, tidedom).

tidedom is tide with the river discharge and sediment reduced to 1/10 (3 m³/s; the mud concentration
is the same, so the amount of mud is also 1/10); the tide, basin and landform are the same as in tide.
Because the sediment is 1/10, morfac is raised tenfold to 240, and 5 tidal cycles cover 14900 h of
landform time (the sediment entering in one tidal cycle is the same as in tide). smallq is the
reference with the same river and no tide (morfac 1000).

| Landform 14900 h | smallq (without tide) | tidedom (with tide) |
|---|---|---|
| Deposit (bulk) | 192×10³ m³ (sand 64×10³ m³ = all of the sand fed, mud 128×10³ m³ = 95 % of the supply) | 197×10³ m³ (sand 64×10³ m³ = all of the sand fed, mud 133×10³ m³ = 99 % of the supply) |
| Extent of the sand body (sand 0.3 m or thicker): along the coast × offshore | 290 m × 228 m | 675 m (the northern 225 m of it is a strip 5–10 m wide along the coast) × 292 m |
| Emerged land (depth below 0.05 m at mean tide) | 62.3×10³ m² | 38.4×10³ m² |
| Land even at high tide (bed elevation +1 m or higher) | — | 3.1×10³ m² (within about 100 m of the mouth; +1.00 to 1.04 m) |
| Flats (dry at low tide, flooded at high tide) | — | 71.8×10³ m² |
| Discharge at the mouth (last cycle) | 3 m³/s | 2.9–3.1 m³/s (never reversed) |
| Tidal discharge in and out of the flats πP/T | — | 6.9 m³/s (2.3 times the river) |

(Totals computed as in the table of stage 6)

- **The tidal exchange grows from 0.7 to 2.3 times the river**: the tidal discharge in and out of the
  flats on top of the delta (πP/T, the same measure as in stage 6) grows as the flats widen: in the five
  tidal cycles it is 0.73, 1.2, 1.6, 2.1 and 2.3 times the river (3 m³/s) (0.26 times in the last cycle of
  tide).
- **The top of the delta becomes flats**: whereas in smallq land at the height of the sea surface
  (62.3×10³ m²; median bed elevation of the area with 0.3 m or more of deposit +0.01 m) spreads in a
  semicircle around the mouth, the top of the delta in tidedom becomes flats at intertidal height
  (71.8×10³ m²; the same median −0.45 m), and only 3.1×10³ m² around the mouth is land even at
  high tide (at about the water level of high tide). The deposit on the flats averages 0.57 m of sand
  and 1.22 m of mud.
- **Channels at ebb and low tide**: at ebb and low tide the river water and the water draining from the
  flats gather in channels one to four cells wide (at the low tide of the last cycle the median speed
  in the channels is 0.55 m/s, at most 0.97 m/s). The route of the channels changes from one tidal cycle
  to the next: at low tide the river water flows to the southeast in the first cycle, to the northeast in
  the second, south along the coast and then to the southeast in the third, and to the south and southeast
  in the fourth (a little over 10 % of it north along the coast). In the last cycle the channel leaves the
  mouth to the east-southeast and splits about 100 m further on: about 70 % of the water goes north and
  about 30 % east. The channels run straight along the grid lines and bend at right angles because of the
  grid ("Resolving the distributaries" under "Notes").
- **The flood hardly moves sand**: on the rising tide (at mean tide) the sea spreads slowly over the
  flats from offshore; the speed over the flats is 0.12 m/s or less in 90 % of the cells and exceeds
  0.25 m/s in less than 3 % of them (in all five cycles; 2–7 % on the falling tide at the same mean
  level). Sand is moved by the river and the ebb, so the shapes made by sand moving back and forth with
  the flood and the ebb (bars elongated along the tidal currents, a funnel-shaped mouth) do not appear.
  tidedom is a delta whose top has become flats and ebb channels, but the shapes of a tide-dominated
  delta cannot be made at this scale.
- **Why the tidal current is weak**: by continuity, the speed of the tidal current at a point is
  roughly proportional to the length L of the water body landward of that point that the tide fills
  (u ≈ L × rate of rise of the tide ÷ depth). In this example the tide rises at most at
  1.4×10⁻⁴ m/s and the depth is about 2 m, so even at the offshore end of the basin (L = 835 m) the
  current is 0.06 m/s; reaching 0.3 m/s, at which sand starts to move, needs L of about 4 km (about the
  tidal excursion; a measure for this example). The front of the delta lies just off the coast, so the
  water body landward of it is even smaller and almost no tidal current arises. In real tide-dominated
  deltas the tide travels far up the distributaries, and mouths widening seaward and wide intertidal
  areas produce a large tidal exchange (Dalrymple & Choi 2007).
- **Lowering morfac: the amounts agree to about 20 %, the course of the channels changes**: runs with morfac
  lowered to 120 (6 tidal cycles) and 60 (12 tidal cycles) up to the same landform time of 8942 h (3 tidal
  cycles of tidedom) are compared in the figure and table below (`make morfac` creates the settings). In all
  three runs all of the sand fed and at least 99 % of the mud stay in the domain. The difference between the
  largest and the smallest value, divided by the mean, is below 1 % for the volume of the deposit, 5 % for the
  tidal exchange and 14 % for the area of the land. The flats become wider the lower morfac is: with morfac 60
  they are 1.2 times those with 240 (the order is the same at landform 2981 h and 5962 h). Read the area of the
  flats in tidedom with an error of this size. The top of the delta turns into flats, the flow on the rising
  tide is weak (at mean level, 0.09 m/s or less on 90 % of the submerged flats) and the channels run fast at low
  tide in all of them, and none shows the shapes of a tide-dominated delta. The course of the channels and the
  side to which the sand spreads along the coast, on the other hand, differ from run to run, and lowering morfac
  does not bring them closer to a definite shape. Do not use the position and shape of the channels as estimates
  for a real delta.

![Comparison of morfac](figs/tidedom_morfac.webp)

Deposit thickness at landform 8942 h (rising tide at mean level). From the left: morfac 240 (tidedom),
120 and 60. Black line = shoreline.

| Landform 8942 h | morfac 240 (tidedom) | morfac 120 | morfac 60 |
|---|---|---|---|
| Deposit (bulk) | 118×10³ m³ | 118×10³ m³ | 119×10³ m³ |
| Sand / mud kept in the domain (fraction of the supply) | 100 % / 99.1 % | 100 % / 99.5 % | 100 % / 99.8 % |
| Emerged land (depth below 0.05 m at mean tide) | 17.3×10³ m² | 19.8×10³ m² | 18.2×10³ m² |
| Flats | 42.5×10³ m² | 46.8×10³ m² | 50.6×10³ m² |
| Tidal discharge in and out of the flats πP/T | 4.8 m³/s (1.6 times the river) | 4.6 m³/s (1.5 times) | 4.6 m³/s (1.5 times) |
| Speed in the channels at low tide (median / maximum) | 0.48 / 1.54 m/s | 0.51 / 1.06 m/s | 0.60 / 1.23 m/s |
| Extent of the sand body (sand 0.3 m or thicker) from the mouth: north / south / offshore | 200 / 185 / 222 m | 100 / 445 / 242 m | 260 / 150 / 252 m |

(Computed as in the table of stage 6. `python3 plot_results.py morfac` draws the figure and prints the
values)

![Flow in the last cycle](figs/tidedom_phases.webp)

Flow in the last tidal cycle of tidedom (landform 11923–14904 h). The panels are arranged as in the
figure of stage 6. On the rising tide and at high tide the river water splits in front of the mouth and
flows north and south along the coast. At ebb it moves to a channel running east-southeast from the
mouth, which splits to the northeast and the east further on. At low tide the channels extend further
offshore, bend at right angles and enter the sea at several places along the edge of the flats.

![Water level and discharge at the mouth](figs/tidedom_series.svg)

Arranged as in the figure of stage 6. Except while the river water fills the channel at the start
(4 h of hydraulic time), the discharge at the mouth stays at 2.9–3.2 m³/s and never reverses.

## What this model cannot represent (differences from real phenomena)

- **Shapes of a tide-dominated delta**: stages 6 and 7 impose the rise and fall of the tide through
  the tide level of the offshore strip and represent the outlet of the river changing between high
  and low tide, the flats and the ebb channels, but the shapes of a tide-dominated delta (bars
  elongated along the tidal currents, a funnel-shaped mouth widening seaward) do not form. They are
  made by tidal currents that move sand on both the flood and the ebb, and for the tidal current to
  become fast, a body of water about as long as the tidal excursion (several km) is needed landward
  of that point (stage 7). The domain of this example is 1 km and its channel is narrow; neither the
  tide travelling up the river nor the tidal wave travelling along the coast is represented. Whether
  a domain of several km produces the shapes of a tide-dominated delta has not been checked.
- **Density difference between fresh water and sea water**: the flow is a single depth-averaged
  layer; the buoyancy effect by which fresh water leaving the mouth spreads over the heavier sea
  water and is carried offshore (Wright 1977) is not resolved.
- **Properties of mud**: mud is represented by an effective settling velocity (`susp_wf`) and the
  threshold and rate of resuspension (`susp_tausc`, `susp_esa`). These values are calibration
  parameters. Flocculation, consolidation and the strength that the cohesion of mud gives to banks are
  not represented directly. Computations with Delft3D report that much cohesive sediment leads to a
  bird's-foot, with a few long distributaries reaching offshore (Edmonds & Slingerland 2010), but in this
  example it appears neither in the mud case of stage 2 nor in the reference run of stage 3, where the land
  is hardly eroded once it has hardened. The reason has not been examined, and no run has been made that
  gives banks the strength of cohesive mud.
- **Grain sizes**: the sediment of this example consists of only two kinds, sand of one grain size
  (bedload) and one kind of mud (suspended load). A range of sand grain sizes can be given with the
  mixed-size bed (`f_bedmix`), but it cannot be combined with mud (the ledger of fines `f_bedfines`),
  so the delta then consists of sand only ("Entry points for sensitivity experiments").
- **Vegetation**: a phenomenological treatment by a single quantity, the degree of fixation (the time
  to grow, the time to weaken when submerged, and how much the erosion threshold and the roughness
  rise). The species, height and density of the vegetation are not represented, and the resistance
  to the flow is lumped into a roughness increment (`fix_cn`). The coefficients c_τ, T_fix and T_dec
  have no standard values in the literature and need calibration.
- **Waves**: wave (CERC type) does not resolve the waves and only gives the longshore transport in
  the shoreline band from the offshore waves. There is no stirring by waves, no cross-shore
  transport and no wave-driven flow. The longshore transport moves the sediment with the
  composition of the bed, so mud deposited in the surf zone is carried along the shore in the same
  way as sand (stage 4). wfsed resolves wave refraction, breaking and shadow, and the wave-driven
  flow, stirring and transport, but it does not treat diffraction or reflection, and it does not
  resolve the swash itself either: the swash-zone transport is given by empirical formulas.
- **Compressed time**: because the landform change is multiplied by morfac, one cycle of flood and
  low flow (44 min of hydraulic time) corresponds to 147 h of landform time. It does not correspond
  to the frequency or duration of real floods.
- **Sea-level change and subsidence of the ground**: not given (see the entry points for
  sensitivity experiments).
- **Scale**: a small schematic with a 30 m wide channel and depths of 1–2 m, not the scale of the
  delta of a real large river.

## Notes

- **Represent the sea by ordinary cells**: if the sea is a sea mask (`fn_sw`), sea cells pass no
  bedload and discard suspended sediment out of the system, so the delta cannot advance into the
  sea. Represent the area where the delta grows by ordinary cells with an initial water level, and
  hold the sea level with long-wave radiation on the offshore side (`f_bc_e = 2`; the reference
  level is derived automatically from `e0`).
- **The mouth bar and `f_dry_head_cap`**: only wfsed, the case with the nearshore wave field, sets the cap on the water
  that climbs onto higher ground to `f_dry_head_cap = 2` (the other cases use the default of 4). The bedload of the wave
  field (`f_wfsed`) cannot use the default distribution, in which the sand follows the discharge of the water (`fluv_route = 1`);
  it computes and distributes the sand from the velocities and depths of the cells on both sides (`fluv_route = 0`).
  When this distribution is combined with the default cap, less water climbs onto a submerged bank but the sand is not
  reduced, so that sand alone keeps arriving on the bank. In a trial of this combination with base on the 5 m grid, a
  channel between banks one cell wide extended straight offshore, and neither a mouth bar nor a bifurcation formed. In
  runs with half the grid spacing and time step (2.5 m; up to 100 h of landform time), a mouth bar forms with each of
  the three combinations tried, so this channel is taken as an artefact of the coarse grid (user's guide,
  [limits of the cap on the edge depth](../../../docs/en/users_guide/dry_head_cap.md#4-limits-of-3)). With the default
  distribution and the default cap, a mouth bar forms on the 5 m grid as well. Compared with the 2.5 m run, however, the
  sand in front of the mouth spreads sideways more easily (the area thicker than 0.5 m measures 70 × 85 m, along the
  shore × offshore, against 60 × 85 m at 2.5 m), and the deposit thickness differs by 0.11 m (rms over 300 m offshore
  × 200 m along the shore in front of the mouth; the rms of the thickness itself is 0.29 m).
- **The shape differs between realizations**: no random numbers are used and the computation is deterministic,
  but the distribution of the flow between the two distributaries on either side of the mouth bar is an
  unstable balance, so differences as small as round-off grow exponentially. In base the largest difference
  between the bed elevation and its north–south mirror image grows from 0.6 mm at 450 h to 9 mm at 750 h,
  3 cm at 900 h and 0.3 m at 1050 h, and levels off at about 0.7 m from 1200 h. With the default build (`OPT = strict`)
  the results do not depend on the number of threads, but in a build with optimizations that change
  floating-point values (`OPT = fast`) the side on which the lobe grows can change. Among 6 realizations with
  perturbations of the ground elevation (figure below; 1200 h) the deposit ranges over 152.7–153.0×10³ m³,
  the emerged land over 9.8–10.2×10³ m², the maximum radius over 209–220 m and the number of
  distributaries (0.5 R) over 7–11, and 42–75 % of the flow heads north across the arc 100 m from the mouth.
  The rugosity is 0.18–0.22 at 1200 h and 0.19–0.23 in the mean over the 7 outputs from 300 to 1200 h. The
  differences in rugosity between the cases of stages 2 and 3 (0.21 and 0.22, 0.21 and 0.24 in the mean over
  10 outputs) are smaller than this spread, so they do not show a difference between the cases. When
  discussing the average shape, compare statistics over several realizations.
- **Resolving the distributaries**: resolve the distributaries with a grid spacing of at most 1/5 of
  their width. When the banks are stiff and the channel width drops to the grid spacing, the channels
  appear in 8 directions. In the trial runs from which this example grew (their set-up differs in
  details; [record of the trials](../../../docs/delta_plan.md), in Japanese, §2.2 and §2.7), rotating
  the channel axis by 20° did not change the bifurcation angle, and the channels did not align with the
  grid diagonals. When the grid spacing was reduced from 5 m to 2.5 m, the width of the channels (median
  weighted by the discharge) stayed nearly the same, 10 m and 11 m, and the width of the main channel
  with velocities above 0.5 m/s changed from 10 m to 16 m. The channels of the small river of stage 7
  are only one to four cells wide and do not meet this condition; that they run straight along the grid
  lines and bend at right angles comes from the grid.
- **Lateral mixing of the mud**: the error of the computation that moves a substance over the grid mixes the mud with
  the neighbouring columns. This example uses the default setting, which suppresses this error (`f_scalar_flux` in
  `&list_enc`; user's guide,
  [effects of numerical diffusion](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-impact)). The natural
  lateral mixing of a river (`susp_disp_t` in `&list_geomorph`) is not given, so the mud probably spreads sideways at
  the edges of the jet more slowly than in reality (no run was made to compare this).
- **Size of the domain**: leave room in the domain so that a delta growing asymmetrically does not reach
  the walls. mud, which grows largest by 4000 h, extends 1400 m seaward of the mouth and ±1300 m
  sideways. In stage 4, wave has ±600 m to the sides, so that the spit, which grows 418 m north by 1500 h, does not
  hit the wall at the northern side.
- **How to give the sand when waves act**: combining the capacity feed (fixing the bed at the inlet
  and letting in as much sand as the flow can carry) with waves makes the sand transport at the
  inlet increase as the waves carry the sand at the mouth away along the shore, so the river sand
  supply ends up being decided by the waves. In cases with waves, give the sand as a fixed feed
  (`inflow_qb`, `fluv_bcfeed = 0`) and make the channel within the land a non-erodible conduit (soil
  depth 0). If the channel is left erodible with a fixed feed, the flow can carry more than the
  feed, so the inlet is dug down below the soil layer even without waves. baseqb is the reference
  that removes only the waves from this way of giving the sand.
- **River-mouth rule `wave_vmax`**: when the flow depth in the channel exceeds the breaking depth
  (about 1.1 m in this example), the channel is judged to be water reached by the waves, the
  longshore transport acts on shallow bars inside the channel, and the bed can diverge. Set
  `wave_vmax` between the velocity in the channel and that at the delta front (0.5 m/s in this
  example, against 0.9 m/s in the channel and 0.1 m/s or less at the front; at the outlets of the main
  channels the front also exceeds 0.5 m/s, and no longshore transport acts there) to exclude
  fast-flowing cells from the waves (verified in test/wave_river).
- **Incidence angle of the waves**: avoid `wave_dir` within ±22.5° of head-on to the channel (the reach
  of the waves is propagated from upwind in 8 directions, so head-on waves enter the channel along it).
  For waves more oblique than about 45°, the protrusions of the shoreline grow instead of being
  smoothed, and a spit keeps extending from the mouth along the wave crests (the high-angle wave
  instability, the mechanism by which real spits and capes form; Ashton et al. 2001). This example uses
  30° to the original shoreline, which smooths the protrusions. As the delta grows, however, the angle
  to the waves exceeds 45° beyond the northern end of its front, and a spit grows from there (stage 4).
- **Details of the spit**: the part of the spit of stage 4 that is above the water is only about 2 cells
  wide, no wider than the length `wave_lsm` over which the shoreline orientation is smoothed. The
  direction in which it grows does not depend on its orientation relative to the grid (in trial
  calculations in which a body of sand in still water and the waves were turned by 0–75° relative to the
  grid, the direction of the tip relative to the body of sand stayed within a range of 10°). The details
  do change with the grid spacing (with a grid of 2.5 m the spit grows in the same way, but it points
  13° farther offshore and hardly any of it emerges from the water). Neither the bending of the waves
  around the tip nor the sand washed over the spit by the waves is represented, so no tip curving
  towards the land and no breaks along the way appear. Whether a spit forms at all also depends on a
  term of ENCflow's own ("Shape of the front and `wave_bslp`" below), so do not conclude that a spit
  always forms under these conditions.
- **Shoals offshore and the CERC formula**: `fn_wave` treats all water shallower than the breaking depth
  (about 1.1 m in this example) as surf zone, including shoals away from the shore. The CERC formula
  gives the amount of sand carried by the whole surf zone along a shore, and nothing supports its use on
  an offshore shoal. The ridges on the mud that has settled offshore in stage 4 come from this use. In a
  deeper basin the mud deposit is less likely to reach the breaking depth (not checked).
- **Shape of the front and `wave_bslp`**: the longshore transport of wave in stage 4 contains a local
  slope term that smooths irregularities smaller than `wave_lsm` (10 m) (`wave_bslp`, default 5). The
  term is ENCflow's own, and the coefficient 5 does not come from measurements or the literature
  ("Wave-driven longshore transport" in the
  [user's guide](../../../docs/en/users_guide/sediment.md#wave-driven-longshore-transport-fn_wave)).
  Without the term, the result at 600 h changes as follows.

  | Landform time 600 h | `wave_bslp = 5` (default) | `wave_bslp = 0` (no term) |
  |---|---|---|
  | Deposit (bulk) | 75×10³ m³ | 75×10³ m³ |
  | Normal of the front of the sand platform (from east towards south) and deviation from a straight line | 27°, 13 m | 15°, 31 m |
  | Emerged land (of which south of the axis of the mouth) | 4.4×10³ m² (1.2×10³ m²) | 8.8×10³ m² (4.8×10³ m²) |
  | Northernmost land (north of the axis of the mouth / seaward of the original shoreline) | 172 m / 208 m | 78 m / 162 m |
  | Shape north of the mouth | a spit growing straight to the north-east | no spit; one body of land, built up above the water, at the north-eastern corner of the front |

  Without the term, the amount of the deposit hardly changes, and the direction of the southern half of
  the front differs little (normal 34° south of east; 42° with the default 5). What changes is the shape
  north of the mouth and the area of the land: at the north-eastern corner the sand builds up above the
  water, no spit grows, and the land is twice as large. The likely reason is that the term pushes sand towards
  deeper water and so lowers protrusions. Read whether a spit forms, and how large the land is, as
  depending on a term of ENCflow's own (the run without the term was not continued beyond 600 h). Each
  column is a single run, so the differences also contain those between realizations.
- **Background viscosity of wfsed**: combining the change of the waves by the flow with the wave-driven
  flow makes stripes at the scale of the grid grow in the quiet water offshore, so a small background
  viscosity (`f_diffusion_term = 2`, `p_diffusion_nu = 0.05` m²/s) suppresses them ("Grid-scale stripes
  offshore and background viscosity" in the
  [user's guide](../../../docs/en/users_guide/wavefield.md#grid-scale-stripes-offshore-and-background-viscosity-with-wf_flow)).
  With this viscosity and the interval of 60 s described below, no stripes appear up to 1500 h.
- **Interval at which the waves of wfsed are solved again**: `dt_wave` is 60 s, the guideline of the user's guide for
  waves and flow that act on each other both ways
  ([interval at which the waves are solved again](../../../docs/en/users_guide/wavefield.md#interval-at-which-the-waves-are-solved-again-and-numerical-swaying-with-wf_flow)).
  The force of the waves stays the same until they are solved again, so with a long interval the flow swings back and
  forth each time. In a check with `dt_wave = 600` run to landform 1500 h, the volume of the deposit and the final area
  of the land agreed within 3 %, but the unevenness of the sand platform at the scale of the grid was 1.1–1.6 times as
  large (at the same time), and from about 900 h weak stripes at the scale of the grid (up to 0.04 m/s in velocity)
  appeared in the quiet water offshore. The height of the land on the way differs as well (a mean of 0.23 m at 900 h,
  against 0.10 m with 60 s). When the same state at 900 h was continued for only 150 h with 20 s, 60 s and 600 s,
  however, the area of the land was 2.7, 2.9 and 2.6×10³ m² and its mean height 0.16 m in all three, not in the order
  of the interval. The differences of the land on the way seem to come from small differences that changed the
  arrangement of the channels and grew.
- **Tides and landform acceleration**: morfac shortens time by using the fact that landform change is
  much slower than the flow, and with a periodic forcing such as the tide it can be used only while the
  landform change in one tidal cycle is small (Roelvink 2006). As a compromise with the computing time,
  the tidal cases of this example keep morfac at 24 (240 in tidedom, whose sediment is 1/10) and solve 5
  tidal cycles. A fifth of the sand of the final delta enters in one tidal cycle, so the landform change
  in one cycle cannot be called small. In the check of tidedom with morfac 120 and 60 (stage 7), the
  volume of the deposit, the area of the land and the flats and the tidal exchange agreed within 20 %
  (the flats are wider the lower morfac is), but the course of the channels and the side to which the
  sand spreads differed from run to run. The amounts can be read as a guide, but do not read the
  position of the channels. The references without tide have a steady flow, so they see the same
  landform time with the cheaper morfac 100 (1000 in smallq).
- **How the tidal cases are compared**: the output is every quarter of a tidal cycle (rising mean tide,
  high tide, falling mean tide, low tide). The extent of land changes with the tide level, so the
  deposit, emerged land and so on are compared at the frames of the rising mean tide.
- **The tidal strip**: the tide is given on a strip of sea mask in the easternmost 3 columns. Suspended
  sediment that reaches the strip leaves the system, and bedload stops at its edge. The strip is 540 m
  away even from the tip of the sand body of tidedom, which reaches furthest offshore. The apparent
  water-column thickness of the strip `hsea0` matches the basin depth (2 m; tide_m2.txt made by
  make_init.py).
- **How the tide level is given**: the tide level is updated every step (`dt_tiupdate = 0.005` min =
  0.3 s, not more than the time step), and the tide table `tival` is given every 4.5 min (tide_m2.txt
  made by make_init.py). The natural period of this basin is 10–18 min (835 m long, 1–3 m deep); with
  the default stepwise update every minute and a tide table every 15.5 min, the basin oscillates (a
  seiche), and a back-and-forth flow twice the tidal current (0.06 m/s) remains in front of the strip
  (the [tide level](../../../docs/en/users_guide/tide.md#parameters-and-the-basis-of-their-defaults)
  chapter of the user's guide).
- **Sides crossing the coast**: in the tidal cases the river water at low tide can turn along the coast, and the
  deposit spreads along the coast, so the north and south sides are lateral Neumann (`f_bc_n`, `f_bc_s = 3`; the
  same coast continues outside). The reference cases (notide and smallq) use the same sides. These sides let the
  river water and the sediment that reach them leave as they are, so they are placed 600 m from the mouth. In none
  of the runs of stages 6 and 7 does sand leave through them. In trials with the sides 300 m from the mouth (other
  settings, such as the routing of the bed load, also differ), a low-tide channel reached a side and 2–38 % of the
  sand supply left.
- **Corners between the tidal strip and the north and south sides**: in tide, a strong flow that does not exist in
  reality grows at these corners during the flood of the second cycle (up to 1.5 m/s; up to 190 m³/s of water
  crosses the two sides together). It comes from a defect of the computation that makes the velocity along the shore
  uneven from row to row in the column next to the sea cells that give the tide level. The tidal runs of stages 6 and
  7 were computed with the version before this defect was corrected ("Changes that altered results" of the
  [ENC grid](../../../docs/en/users_guide/encgrid.md#12-changes-that-altered-results-for-comparing-with-earlier-versions)).
  The corners are about 1 km from the mouth, and no sediment reaches them. When the second cycle was computed again
  with a test program without this defect, the edges of the sand lobes moved by a few cells and the bed elevation
  changed by more than 0.1 m in places (1.0 m at most), but the volume of the deposit, the extent of the sand body,
  the area of the flats, the tidal exchange and the velocity in the low-tide channels differed by 3 % or less.

![Differences between realizations](figs/ensemble.webp)

The same configuration as base at 1200 h. Top row and the left two of the bottom row:
6 realizations with perturbations of the ground elevation (w1–w5 with white ±2 cm perturbations,
c1 with a perturbation of correlation length 50 m). Right two of the bottom row: the mean deposit
thickness of the 5 realizations (black line = probability 0.5 of becoming land) and the standard
deviation between realizations.

## Entry points for sensitivity experiments

- Ratio of sand to mud → `inflow_cs` (the counterpart of f_sand in DeltaRCM).
- Settling and resuspension of mud → `susp_wf`, `susp_tausc`, `susp_esa`.
- Range of sand grain sizes → the mixed-size bed `f_bedmix` ([mixed grain sizes](../../../docs/en/users_guide/geomorph.md#mixed-grain-sizes-f_bedmix)).
  Dividing the sand into size classes lets you study the sorting in which coarse sand settles near the
  river mouth and fine sand offshore (output `Dm`), and how the grading of the incoming sand acts on the
  shape of the delta (in the numerical experiments of Caldwell & Edmonds 2014, the spread and skewness
  of the grain-size distribution have little effect, and a larger grain size on the coarse side, D84,
  gives semicircular deltas with more distributaries). It cannot be combined with mud (the ledger of
  fines `f_bedfines`), so the delta consists of sand only.
  - Example settings (from param.txt): remove the mud settings (`f_bedfines`, `fines_la`,
    `fines_frac0`, `susp_d50`, `susp_wf`, `susp_tausc`, `susp_esa`), set `f_esform = 2` (Itakura–Kishi)
    and the mud inflow `inflow_cs` to 0, and add `f_bedmix = 1`, `bmix_d = 0.0001, 0.0005, 0.001`,
    `bmix_frac0 = 0.2, 0.5, 0.3` and `bmix_la = 0.05`. The finest size class (0.1 mm) becomes the
    suspended sediment (settling velocity from the Rubey formula) and also moves as bedload.
  - Exchange-layer thickness `bmix_la`: with the default (twice the D90 of the initial exchange layer =
    1.6 mm), the per-class supply limiter fires often under the landform acceleration of this example
    (morfac 100). The capacity feed enters with the outflow after the limiter, so the sand that comes in
    is reduced as well: in a trial run of 50 h of landform time, the net deposition is about 15 % of
    that with 5 cm, and stripes along the flow that go up and down from cell to cell form on the channel
    bed (mean step to the next cell 0.4 m, against less than 0.02 m with 5 cm). With 5 cm the limiter
    fires 1/37 as often.
  - In the fixed-feed configurations (param_baseqb.txt, param_wave.txt) the composition of the feed
    `inflow_qbfrac(1:3,1)` (e.g. `= 0.2, 0.5, 0.3`) is required. The wave-field configuration
    (param_wfsed.txt; `f_wfsed`, `f_wfswash`) cannot be combined with it.
  - It has been checked that the runs go through and that the per-class balances and the balance of the
    suspended sediment close, but how the sorting and the shape of the delta respond has not been
    evaluated.
- Change of the distributaries by fixation → `fix_tfix`, `fix_ctau`, `fix_tdec` (about the duration of a
  flood), `fix_ctau_bank`, the period of floods and low flows (`inflow_val`).
- Secondary flow → `f_secflow = 1`, `sec_nstar = 7` (the values of examples/meander).
- River-to-wave ratio R → the fixed feed `inflow_qb` and the offshore waves `wave_h0`, `wave_t`.
  Incidence angle → `wave_dir`. Smoothing length of the shoreline orientation → `wave_lsm` (twice
  the grid spacing to 1/4 of the surf-zone width).
- The coastal wave field case → offshore waves `wf_hm0`, `wf_trep`, `wf_dir`, `wf_spread`; the
  coefficients of the onshore velocity `wfsed_facsk`, `wfsed_facas`; the equilibrium foreshore slope
  of the swash-zone transport `wfswash_tanbe` (steeper for coarser sand) and its coefficients
  `wfswash_kc`, `wfswash_kl`; the background viscosity `p_diffusion_nu` (&list_enc); horizontal
  mixing by wave breaking `wf_break_visc` (&list_enc); stirring by breaking turbulence
  `f_wfsed_turb` ([coastal wave field](../../../docs/en/users_guide/wavefield.md)). The north and
  south sides can also be lateral Neumann for the flow (`f_bc_n`, `f_bc_s` = 3; param_wfsed.txt keeps
  walls for comparison with wave).
- Sea-level change and subsidence of the ground → place a strip of sea mask along the offshore side
  and give the sea level as a time series with `fn_tide`, and the subsidence of the ground with
  `fn_bedmotion`.
- Tides → the tidal range and period are `ATIDE` and `TM2` in make_init.py (remake tide_m2.txt). The
  strength of the tide relative to the river is changed by the river discharge and sediment
  (`inflow_val`, `inflow_qb`; stage 7). Change `morfac` along with them so that the landform change in
  one tidal cycle stays small (as a compromise with the computing time, the morfac of this example does
  not meet this condition; "Tides and landform acceleration" under "Notes").

## References

- Ashton, A., Murray, A. B. and Arnoult, O. (2001): Formation of coastline features by large-scale
  instabilities induced by high-angle waves. *Nature*, 414, 296–300.
- Bhattacharya, J. P. and Giosan, L. (2003): Wave-influenced deltas: geomorphological implications for
  facies reconstruction. *Sedimentology*, 50, 187–210.
- Caldwell, R. L. and Edmonds, D. A. (2014): The effects of sediment properties on deltaic processes and
  morphologies: A numerical modeling study. *J. Geophys. Res. Earth Surf.*, 119, 961–982.
- Coleman, J. M., Roberts, H. H. and Stone, G. W. (1998): Mississippi River delta: an overview.
  *J. Coastal Res.*, 14(3), 698–716.
- Dalrymple, R. W. and Choi, K. (2007): Morphologic and facies trends through the fluvial–marine
  transition in tide-dominated depositional systems: A schematic framework for environmental and
  sequence-stratigraphic interpretation. *Earth-Sci. Rev.*, 81, 135–174.
- Edmonds, D. A. and Slingerland, R. L. (2007): Mechanics of river mouth bar formation: Implications for
  the morphodynamics of delta distributary networks. *J. Geophys. Res.*, 112, F02034.
- Edmonds, D. A. and Slingerland, R. L. (2010): Significant effect of sediment cohesion on delta
  morphology. *Nature Geosci.*, 3, 105–109.
- Galloway, W. E. (1975): Process framework for describing the morphologic and stratigraphic evolution
  of deltaic depositional systems. In Broussard, M. L. (ed.), *Deltas: Models for Exploration*, Houston
  Geological Society, 87–98.
- Hoitink, A. J. F., Wang, Z. B., Vermeulen, B., Huismans, Y. and Kästner, K. (2017): Tidal controls on
  river delta morphology. *Nature Geosci.*, 10, 637–645.
- Hoyal, D. C. J. D. and Sheets, B. A. (2009): Morphodynamic evolution of experimental cohesive deltas.
  *J. Geophys. Res.*, 114, F02009.
- Lauzon, R. and Murray, A. B. (2018): Comparing the cohesive effects of mud and vegetation on delta
  evolution. *Geophys. Res. Lett.*, 45, 10437–10445.
- Leonardi, N., Canestrelli, A., Sun, T. and Fagherazzi, S. (2013): Effect of tides on mouth bar
  morphology and hydrodynamics. *J. Geophys. Res. Oceans*, 118, 4169–4183.
- Liang, M., Voller, V. R. and Paola, C. (2015): A reduced-complexity model for river delta formation –
  Part 1: Modeling deltas with channel dynamics. *Earth Surf. Dynam.*, 3, 67–86.
- Nienhuis, J. H., Ashton, A. D. and Giosan, L. (2015): What makes a delta wave-dominated? *Geology*,
  43(6), 511–514.
- Orton, G. J. and Reading, H. G. (1993): Variability of deltaic processes in terms of sediment supply,
  with particular emphasis on grain size. *Sedimentology*, 40, 475–512.
- Roelvink, J. A. (2006): Coastal morphodynamic evolution techniques. *Coastal Eng.*, 53, 277–287.
- Wright, L. D. (1977): Sediment transport and deposition at river mouths: a synthesis. *Geol. Soc. Am.
  Bull.*, 88, 857–868.
