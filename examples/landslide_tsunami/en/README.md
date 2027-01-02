# landslide_tsunami — landslides and debris flows plunging into water and the tsunamis they generate (idealized case set)

> English mirror of examples/landslide_tsunami/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Four patterns that estimate the phenomenon of a failed mass plunging into a
lake (reservoir, bay) and generating surface waves, using a combination of the
**moving bed layer f_bedslide** (developer.md §61, docs/landslide_tsunami_plan.md)
and the debris-flow model (f_debris), plus variants that superimpose the
**one-layer non-hydrostatic correction** (developer.md §69) on the two
bed-layer-only patterns (A and C). The settings are organized by the types
likely to be used in practice, so that the results can be compared side by
side on the same terrain with the same collapse volume. No code changes
(settings only).

**Contents**

- [Common geometry](#common-geometry)
- [Size of the lake](#size-of-the-lake)
- [The four patterns](#the-four-patterns)
- [Non-hydrostatic versions (A and C)](#non-hydrostatic-versions-a-and-c)
- [How to run](#how-to-run)
- [Results: the four hydrostatic patterns (gfortran, dt = 0.05 s)](#results-the-four-hydrostatic-patterns-gfortran-dt--005-s)
- [Results: comparison with the non-hydrostatic versions](#results-comparison-with-the-non-hydrostatic-versions)
- [Properties to be aware of (reasons for the settings)](#properties-to-be-aware-of-reasons-for-the-settings)
- [Entry points for sensitivity experiments](#entry-points-for-sensitivity-experiments)
- [Related](#related)

## Common geometry

700 m × 400 m, dx = dy = 5 m. For x < 200 m a slope of gradient 0.4
(shoreline at x = 200 m, still-water surface e0 = 0); the same gradient
continues down underwater, and for x ≥ 300 m a flat lake bottom (z = −40 m).
The west edge is the mountain side (wall); the east, north and south edges
are long-wave radiation boundaries. The water body is of the "solved sea"
type (no sea mask; represented by the initial water level f_htype=2. The sea
of a sea mask is not solved and so cannot be a tsunami source). The collapse
is a planar slide of volume 19,110 m³ (slip-surface gradient 0.25,
daylighting at the ground surface at the lower end; make_init.py), placed in
the central 60 m of the north–south width.

![Common geometry](figs/setup.png)

Top: plan (north up; the vertical axis is the distance from the north edge). Contours every 10 m, the thick
blue line is the shoreline, hatching marks the release blocks (orange = the land block of A and B, green = the
underwater block of C) and ▲ the probes 1–6. The dashed blue frame is the area that the non-hydrostatic runs solve
non-hydrostatically (next section). Bottom: profile along the centre row (197.5 m from the north edge)
at true scale. The release depth is about 10 m in the uppermost cells. Drawn from the input files z.txt,
slide.txt and submarine.txt; not a computed result.

## Size of the lake

Even in the non-hydrostatic runs (A_nh0, A_nh, C_nh0 and C_nh below), the
strip next to an open edge (long-wave radiation boundary) is computed
hydrostatically, because the flow imposed at the edge and the non-hydrostatic
correction would interfere and blow up at the boundary. This strip is called
the **margin** ([how to choose the size](../../../docs/en/users_guide/nonhydrostatic.md#choosing-the-size-of-the-water-body)).
Its width is automatic (`nh_bc_margin = 0`): twice the largest initial depth
of 40 m = 16 cells. Including the edge cells, 85 m from the east, north and
south edges stay hydrostatic.

Waves inside the margin do not separate by wavelength, so they do not lose
height in that way. The lake is therefore large enough for the release block
and the probes to lie clear of the margins, with 85 m of water left on both
sides of the block. The area solved non-hydrostatically is x = 200–615 m and
85–315 m from the north edge (the dashed blue frame in the figure above),
48 % of the wet cells. The screen output right after the start shows it:

```text
  forced-boundary cells kept hydrostatic (stage / open faces + margin 16 cells)
  wet cells outside this margin, where the correction applies: 48 % (3818 of 8000 cells with h >= nh_hmin)
```

Whether this is large enough was checked against runs in a lake of
800 m × 800 m. The table gives the difference in the highest level of the
first 40 s at four points in the lake (probes 3–6; non-hydrostatic +
acceleration term).

| Lake | Cells solved non-hydrostatically | A debris avalanche | C submarine landslide |
|---|---|---|---|
| 700 m × 400 m (this example) | 48 % | within 1.1 % | within 7.1 % |
| 600 m × 200 m | 12 % (only the central 30 m) | 28–50 % higher | 11–33 % higher |

In a lake 200 m wide the margins cover most of the water, so the waves do
not become low enough even with the correction switched on: they come out
between the hydrostatic run and the run in a large lake (the highest levels
of the hydrostatic runs agree within 4 % in all sizes).

Even at 700 m × 400 m, the waves on the far-shore side (x = 548 m) after 40 s
differ from the 800 m × 800 m run by about as much as the waves themselves.
The effects of the open edges and of the margins are mixed in, so do not read
waves that arrive late.

## The four patterns

| Case | Parameter file | On land | Underwater | Use |
|---|---|---|---|---|
| A | param_rockslide.txt | Bed layer hb (fn_bsinit) | Bed layer hb | Plunge of a dry large-scale collapse (debris avalanche, sector collapse). Inertia-free, driving head including buoyancy, a single model from land to water |
| B | param_debrisflow.txt | Debris-flow model (mixture hs; with inertia) | Handover to the bed layer hb in the ponded zone (bs_hplunge) | Plunge of a water-rich debris flow. The momentum exchange of the plunge is carried by the mixture (shallow-water equations), and after deceleration it is handed over to the bed layer |
| B0 | param_mixture_only.txt | Mixture | Stays a mixture (no handover) | Control for B. Shows the limit of a one-layer model (it does not run underwater) |
| C | param_submarine.txt | — | The mass on the underwater slope is mobilized as a bed layer | Submarine landslide (tsunami with a leading trough) |

![How the four patterns work](figs/mechanism.png)

Schematic of how the four patterns work (the water-surface displacement is exaggerated about five times; not
computed results). A runs as an inertia-free bed layer hb from land into the water; the bed z moves up and down
as the bed layer moves, and so does the water surface (a moving-bottom tsunami source). B flows down the land as
a mixture hs with inertia, passes the entry momentum to the water column, and is handed over to the bed layer
after slowing down in the ponded zone. B0 enters the water as a mixture, loses its driving once the water surface
is flat and piles up at the shoreline. In C the bed drops in the scar of the underwater block, so a trough leads.

The handover settings of B are the following four. The reasons are in
"Properties to be aware of" below.

```
bs_hplunge  = 2.0   ! hand over in cells with a ponded depth of 2 m or more
f_bsplunge  = 1     ! judge the ponded depth at still water (initial surface − current bed)
f_bsvplunge = 1     ! hand over after the mixture has slowed to the terminal velocity of the bed layer or below
bs_tstop    = 15.0  ! fix to the terrain only cells whose slow motion has lasted 15 s
```

## Non-hydrostatic versions (A and C)

| Case | Parameter files | Correction | What to look at |
|---|---|---|---|
| A_nh0 / C_nh0 | param_rockslide_nh0.txt / param_submarine_nh0.txt | f_nonhydrostatic=1, f_nh_slope=1 (bottom-slope terms) | The dispersion of the propagation only |
| A_nh / C_nh | param_rockslide_nh.txt / param_submarine_nh.txt | The above + f_nh_bottom=1 (moving-bottom acceleration term) | Dispersion + attenuation of the short waves from the bottom displacement to the surface (one-layer approximation of the Kajiura filter) |

The non-hydrostatic correction cannot be superimposed on B and B0 (debris-flow
model f_debris) (init stops; the free surface of the mixture, E + Hs, is
incompatible with the premise of the projection).

## How to run

```
cd examples/landslide_tsunami
make                                   # link to ../../bin/encflow and inputs (z.txt, slide.txt, submarine.txt)
./encflow param_rockslide.txt          # hydrostatic: 16–25 s each (120 s of simulation; gfortran, 4 threads)
./encflow param_debrisflow.txt
./encflow param_mixture_only.txt
./encflow param_submarine.txt
./encflow param_rockslide_nh0.txt      # non-hydrostatic: 24–28 s each (37–83 iterations for the pressure per step on average)
./encflow param_rockslide_nh.txt
./encflow param_submarine_nh0.txt
./encflow param_submarine_nh.txt
python3 plot_results.py en             # en/figs/*.png (without en: figs/*.png with Japanese labels, and the tables)
python3 plot_schematic.py en          # explanatory figures en/figs/setup, mechanism, properties, nh_theory.png (no results needed; without en: Japanese labels in figs/)
```

The outputs are result_A / result_B / result_B0 / result_C and result_A_nh0 /
result_A_nh / result_C_nh0 / result_C_nh: Hb (bed-layer thickness), Vb
(bed-layer velocity), Hs (sediment column of the mixture), Z (terrain),
E (water level = z+h; the free surface of mixture cells is E + Hs) and the
time series in probes/.

## Results: the four hydrostatic patterns (gfortran, dt = 0.05 s)

![Profiles](figs/profiles.png)

Left: evolution of the ground and the free surface z+h+hs along the centre
row (197.5 m from the north edge). The dashed line is the terrain at
t = 120 s. Right: enlargement of the lake surface.

![Probes](figs/probes.png)

Water-surface time series at three points in the lake (slope foot x = 298,
lake center 398, far-shore side 548 m). The propagation speed is
√(g·40) ≈ 20 m/s.

![Terrain change](figs/deposit.png)

Terrain change at t = 120 s. In A, B and C the deposition gathers at the edge
of the flat lake bottom (x ≈ 300 m); in B0 (mixture only) it piles up within
50 m of the shoreline.

| Case | Deposition in the shoreline zone (x 200–275 m) | Lake bottom (275–350 m) | Runout | Leading wave x=298 m | x=548 m |
|---|---|---|---|---|---|
| A debris avalanche | 216 m³ | 18,818 m³ | 332 m | +1.41 m (13 s) | +0.76 m (25 s) |
| B debris flow → handover | 1,305 m³ | 16,343 m³ | 332 m | +1.02 m (22 s) | +0.48 m (34 s) |
| B0 mixture only | 8,734 m³ | 0 m³ | 232 m | +0.65 m (23 s) | +0.33 m (35 s) |
| C submarine landslide | 1 m³ | 17,502 m³ | 348 m | +1.57 m (2 s) / −1.20 m | +0.71 m (15 s) / −0.40 m |

Interpretation:

- **A and B have almost the same underwater runout** (332 m for both). A moves at the
  terminal velocity from right after release, so it reaches the shoreline
  early (8 s); B flows down the land as a mixture with inertia and hands
  over after plunging (15 s). B leaves 1,305 m³ in the shoreline zone before
  the handover, and its leading wave is +1.02 m against +1.41 m for A.
  Most of the shoreline-zone volume is mixture that stopped in the two cells
  next to the shoreline, and it is sensitive to where the handover boundary
  falls (changing numerical options such as those of the advection term moves
  it within 850–1,400 m³; the leading wave changes by less than 10 %). At
  120 s, 5,600 m³ of the bed layer of B has not yet met the stopping
  criterion (680 m³ in A).
- **B0 does not run underwater.** The mixture loses its driving once the
  water surface becomes flat, so a wave from the increase in column height
  right after plunging (+0.65 m) appears but the sediment stays at the
  shoreline (the "free surface" of 3.0 m at x = 212 m is not water but a
  piled-up sediment column). To use the terrain results (position and
  thickness of the deposit), use B or A.
- **In C the trough leads.** The bottom drops at the scar (x 220–290 m) and
  the surface drops with it, rising on the deposition side. At x = 298 m,
  +1.6 m from the uplift of the deposition front right after release,
  followed by −1.2 m from the scar.
- The "plunge speeds" in the Log of B are the volume-weighted means of the
  mixture velocity at handover (2.8 m/s) and the terminal velocity of the bed
  layer (7.4 m/s). The mixture has mixed with the water column and
  decelerated before reaching the plunge cells, so in this case the handover
  loses no momentum (see the item on the bias below).

## Results: comparison with the non-hydrostatic versions

![Non-hydrostatic](figs/nonhydro.png)

Top: lake surface along the centre row (dashed = hydrostatic, solid =
non-hydrostatic + acceleration term; the grey band at the right end is the
margin, which stays hydrostatic in the non-hydrostatic runs too). Middle and
bottom: water-surface time series at the slope foot (x = 298 m) and the lake
center (x = 398 m) (grey = hydrostatic, orange = non-hydrostatic without the
acceleration term, blue/green = non-hydrostatic + acceleration term).

| Case | x=212 m | x=298 m | x=398 m | x=548 m | Underwater bed layer: stopped / moving (m³) |
|---|---|---|---|---|---|
| A hydrostatic | +1.55@8s / -1.06 | +1.41@13s / -0.35 | +1.01@18s / -0.20 | +0.76@25s / -0.20 | 18,430 / 680 |
| A non-hydrostatic (no acceleration term) | +1.60@8s / -1.00 | +1.71@15s / -1.69 | +0.54@21s / -0.67 | +0.33@43s / -0.44 | 17,846 / 1,264 |
| A non-hydrostatic + acceleration term | +1.52@8s / -0.97 | +0.83@15s / -0.69 | +0.43@20s / -0.46 | +0.25@29s / -0.34 | 14,190 / 4,920 |
| C hydrostatic | +1.44@14s / -2.76 | +1.57@2s / -1.20 | +1.15@7s / -0.57 | +0.71@15s / -0.40 | 19,097 / 13 |
| C non-hydrostatic (no acceleration term) | +1.44@17s / -2.88 | +2.11@3s / -2.26 | +0.56@20s / -0.70 | +0.36@30s / -0.35 | 19,069 / 41 |
| C non-hydrostatic + acceleration term | +1.51@16s / -2.13 | +0.92@13s / -1.05 | +0.41@29s / -0.53 | +0.28@29s / -0.29 | 18,574 / 536 |

Each entry is maximum@time / minimum (m). The bed-layer column gives the
stopped and moving volumes at 120 s.

![Behaviour of the one-layer non-hydrostatic model](figs/nh_theory.png)

The linear analysis behind the reading below (flat bed, small amplitude; the expressions of
docs/nonhydrostatic_plan.md §16.1). Left: wave speed against wavenumber. In the hydrostatic model every wave
travels at √(gH), while in the one-layer NH model shorter waves are slower, and at the ratio of slide length to
water depth of this example (kH ≈ 1–3, shaded) the waves split and decay. Middle: the fraction of the bottom
displacement passed to the surface. It is 1 for the hydrostatic model and for NH without the acceleration term
(short displacements are passed unchanged), and close to the exact 1/cosh(kH) (Kajiura) with the acceleration
term. Right: period against wavelength at 40 m depth. The period of short waves in the one-layer NH model stops
falling at π√(H/g) = 6.3 s, where the group velocity becomes 0 (the 6 s period of the self-excited oscillation
below).

- **Dispersion lowers the far-field waves to 30–50 % of the hydrostatic height
  and delays them.** The highest level goes from 1.01 to 0.43–0.54 m in A and
  from 1.15 to 0.41–0.56 m in C at the lake center (x = 398), and from 0.76 to
  0.25–0.33 m in A and from 0.71 to 0.28–0.36 m in C on the far-shore side
  (548); the smaller values are with the acceleration term. The ratio of the
  slide length (70 m) to the water depth (40 m) is small (kH ≈ 1–3), in the
  range where the waves split and decay under the dispersion relation of the
  one-layer NH, ω² = gHk²/(1 + k²H²/4). The hydrostatic version (no
  dispersion) puts the far-field wave height at 2–3 times this.
- **The highest crest is not always the leading one.** In the hydrostatic runs
  the leading crest is the highest at the slope foot, at the lake center and on
  the far-shore side. In the non-hydrostatic runs the wave splits into a train,
  and on the far-shore side in C the crests around 30 s and 40 s (0.3–0.4 m)
  are much higher than the leading one (0.1 m at 15–17 s).
- **The acceleration term acts strongly in the near field (directly above the
  deposition zone).** The highest level at the slope foot (x = 298) is
  1.71 / 2.11 m without the acceleration term (higher than the 1.41 / 1.57 m of
  the hydrostatic runs: the bottom displacement of the 1–2 cells at the front of
  the slide is mapped to the surface without attenuation) and 0.83 / 0.92 m with
  it (the Kajiura filter removes the short waves). The term also lowers the
  highest far-field levels by 20–30 %.
- **[Limitation] Self-excited oscillation with the bed layer.** With the
  acceleration term an oscillation of period 6 s remains at the slope foot; its
  half amplitude after 60 s is 0.19 m in A and 0.35 m in C (developer.md
  §69.10). The dispersion relation of the one-layer NH saturates for short waves
  at ω → √(4g/H) (T = 6.3 s) and the group velocity becomes 0, so the short
  waves excited by the front of the slide stay where they were generated and
  shake the driving head Φ = z + r·h of the bed layer, and part of the bed
  layer (4,900 m³ in A and 540 m³ in C at 120 s) never meets the stopping
  criterion and keeps moving. Without the acceleration term the half amplitude
  is 0.07 m (A) and 0.21 m (C). **This oscillation is superimposed on the water
  level directly above the deposition zone and on the stopped volume**, so for
  the near-field wave height use only the leading wave with the acceleration
  term (the first 20 s) and do not read the subsequent oscillation. The proper
  remedy is a multi-layer NH or inertia in the bed layer, both outside the
  current policy (docs/nonhydrostatic_plan.md §16.6).
- Guide for use: for the far-field wave height (the lake center and beyond) and
  for the near-field leading wave directly above the deposition zone, use the
  non-hydrostatic version with the acceleration term (in the test of a raised
  bottom, [test/nhbottom](../../../test/nhbottom/en/README.md), the leading wave
  height is +4.8 % from the exact solution with the term and +16.7 % without
  it); for the terrain of stopping and deposition, hydrostatic or without the
  acceleration term. The run time is 1.1–1.5 times that of
  hydrostatic ([Cost](../../../docs/en/users_guide/nonhydrostatic.md#cost)).

## Properties to be aware of (reasons for the settings)

![Properties to be aware of](figs/properties.png)

(a) Shape of the failure surface, (b) temporary drying of the shoreline zone at entry and bs_tstop, (c) deciding
the handover (f_bsplunge, f_bsvplunge), (d) direction of the bias of the inertia-free bed layer. Each is a
schematic for the item below; the curves of (b) and (d) are illustrative (not computed results).

- **Give the failure surface as a plane that daylights at the ground
  surface.** A box of constant depth becomes a pit with a wall on the
  downstream side; an inertia-free flow driven by the surface slope cannot
  climb the step and the mass stays in the pit (the same for the mixture).
- **The shoreline zone dewaters temporarily on plunging.** The plunge pushes
  the water offshore and for ten-odd seconds the depth in the shoreline zone
  drops to about 0.1 m. If the bed layer stalls during this time and is
  fixed immediately, an artificial lobe remains at the shoreline, so
  bs_tstop (longer than the dewatering; here 15 s) requires a duration
  before fixing.
- **The handover is judged with the still-water depth** (f_bsplunge=1). If
  judged with the current depth, a mixture arriving during the dewatering is
  not handed over and stays at the shoreline.
- **Hand over after deceleration** (f_bsvplunge=1). While fast, it passes
  its momentum to the water column as a mixture with inertia, and it is
  handed over once it has slowed to the terminal velocity of the bed layer or
  below. In a high-speed plunge (Mayuyama 1792 type, 30–50 m/s)
  "mixture ≫ bed layer" at handover can occur, so check the plunge speeds in
  the Log.
- **The direction of the bias flips with the case** (landslide_tsunami_plan.md
  §4.4). An underwater release (C) reaches the terminal velocity at once, so
  the near-field wave is on the high side; a fast plunge from land is on the
  low side because the handover, or a bed layer continuing from land (A),
  drops on the spot to the underwater terminal velocity. For a fast plunge
  the route of B (on land = mixture) is recommended.
- **The near-field waveform is an estimate.** The hydrostatic version has no
  dispersion (shallow-water equations) and no water drag or added mass.
  Reservoirs, narrow bays and shallow coasts — scales where the long-wave
  approximation holds — are the right place. At scales that need dispersion
  (slide length within a few times the depth) use the non-hydrostatic
  versions (bearing in mind the limitations in "Comparison with the
  non-hydrostatic versions" above).

## Entry points for sensitivity experiments

- bs_mu / bs_xi (friction and turbulence coefficients of the bed layer):
  runout distance and speed → wave-generation efficiency. Named separately
  from db_mu / db_xi on the mixture side (the calibration values differ with
  and without inertia).
- bs_rho: buoyancy ratio r = ρw/ρs. Sets the underwater driving (1−r)∇z and
  the reduction of the friction at the same time.
- Size of the lake: change NX, NY and the y values of BLOCKS in make_init.py
  together with lx, ly, nx, ny and the row numbers of the probes in
  param_*.txt. When making it smaller, watch the share printed at the start
  ([Size of the lake](#size-of-the-lake)).
- Collapse volume and collapse depth (BLOCKS in make_init.py): the wave
  height is roughly proportional to the volume.
- Gradient of the underwater slope (terrain in make_init.py): with a gentler
  slope the bed layer stops before reaching the lake bottom and deposits
  nearer the shoreline (the correct way to represent a shoreline lobe is
  through the terrain).
- dt: set by √(gH) in deep water. At 40 m, dt=0.05 s and dx=5 m give
  CFL≈0.2.
- f_gravity_correction (the steep-slope correction; this example uses the
  default 2): the flow of the collapsed material needs the correction, the
  waves in deep water over the steep lake shore do not. The experimental 3
  returns the gravity to g where the water surface is level, so one
  computation can handle both (the lake waves come close to those without
  correction; [steep slopes](../../../docs/en/users_guide/steep_slope.md)).

## Related

- Design and verification: docs/landslide_tsunami_plan.md, docs/developer.md §61 (in Japanese)
- Non-hydrostatic correction: docs/nonhydrostatic_plan.md (§16 moving bottom; in Japanese), developer.md §69 (§69.10 moving-bottom acceleration term and coupling with the bed layer; in Japanese), users_guide/swflow.md
- Self-check tests: test/bedslide (analytical velocity, 45° rotated slope, plunge, handover), test/nhbottom (moving-bottom acceleration term; theoretical comparison of a prescribed uplift and coupling with a submarine landslide)
- Users guide: docs/users_guide/geomorph.md "Moving bed layer / landslide tsunami"
