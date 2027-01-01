# Tide Level and Sea Surface (&list_tide)

> English mirror of docs/users_guide/tide.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

Gives a time series of tide level (sea surface elevation) to sea
cells, to compute coastal flooding by storm surge or rising tide, and
drainage toward low tide. Enable it with `fn_tide`. How tides, storm
surges and tsunamis work, and when to use a sea that is only given a
level or a sea that is solved, is explained in the primer
[Waves and currents on the coast](coastal_waves.md#encflow).

**Contents**

- [How the tide level is given (titype)](#how-the-tide-level-is-given-titype)
- [hsea0 - apparent water column thickness of sea cells](#hsea0---apparent-water-column-thickness-of-sea-cells)
- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Usage patterns](#usage-patterns)
- [Recommended values by pattern](#recommended-values-by-pattern)
- [Output and monitoring](#output-and-monitoring)
- [Constraints and notes](#constraints-and-notes)
- [Parameters and the basis of their defaults](#parameters-and-the-basis-of-their-defaults)
- [Tests and examples](#tests-and-examples)
- [Changes that altered results (for comparing with earlier versions)](#changes-that-altered-results-for-comparing-with-earlier-versions)

**Prerequisite**: the sea area must be specified by the sea mask
`fn_sw` of the geographic information
([the geographic information chapter](geoinfo.md)). The tide level is
prescribed on the sea cells. Their depth and cell velocities are not
updated as in ordinary land cells; the sea acts as a prescribed-level
boundary. However, **the flux between sea and land is calculated by the
usual ENC edge calculation**. This flux changes the land-side depth;
flooding and drainage are computed together with the land-side flow.

```
&list_tide
  titype = 2                     ! uniform time series
  hsea0 = 1.0                    ! apparent water column thickness of sea cells (m)
  tival(1:2,1) = 0,    0.0       ! (time (min), tide level (m))
  tival(1:2,2) = 180,  0.8
  tival(1:2,3) = 360,  0.0
  tival(1:2,4) = 540, -0.8
/
```

How to read the results (fields, ledgers, measurement columns, restart) is summarized in [Output and monitoring](#output-and-monitoring) on this page.

## How the tide level is given (titype)

| titype | How it is given | Parameters used |
|---|---|---|
| 1 | Uniform fixed value | ti0 |
| 2 | Uniform time series (linear interpolation) | tival |
| 3 | One distribution x multiplier time series | fn_timap, tival (multiplier) |
| 4 | List of distribution files (linear interpolation between adjacent frames) | fn_timaplist, dt_timaplist |

| Parameter | Default | Meaning |
|---|---|---|
| titype | 1 | Tide type (table above). When unspecified, 1 (uniform fixed level ti0) is adopted and printed with "(default)" |
| ti0 | 0 | titype=1: uniform fixed tide level (m; same elevation datum as z). Default 0 = mean sea level |
| tival | - | titype=2, 3: time series `(time (min), tide level (m) or multiplier)`. At most 9999 points (in ascending time; leave the rest unset) |
| fn_timap | "" | titype=3: tide level distribution file (m) |
| fn_timaplist / dt_timaplist(_c) | "" / 60 | titype=4: list of distribution files and their time interval (min). Frame i is at time (i-1) x interval; outside the range the end values persist. `dt_timaplist_c` takes a string with a unit such as `"1h"` or `"30m"`, and **a number without a unit is in minutes** (the same unit as the number dt_timaplist; the same as `_c` of [precipitation](forcing.md#precipitation-list_precip)). If both are written, `_c` takes precedence. The adopted value is shown, for example `tide: dt_timaplist = 60.00000 min` |
| dt_tiupdate | 1 | Tide level update interval (min) |
| hsea0 | 1.0 | Apparent water column thickness of sea cells (m) (see below) |

## hsea0 - apparent water column thickness of sea cells

At each tide update, active sea-mask cells are assigned `z = η − hsea0`
and `h = hsea0`, so that their surface `z + h` equals the prescribed tide
level η. The constant column thickness `hsea0` belongs to this boundary
representation; it does not specify the physical sea depth or seabed.
As the tide changes, the computational z changes while h stays constant.
Use the same elevation datum for η and the land-side ground elevation.

In flooding where the sea is the supplying side (storm surge, rising
tide), this water column of the sea cells provides the dry test, the
depth at cell interfaces, and the friction. **Several tens of times
the threshold depth dd or more** is recommended (too small a value
makes the sea-to-land flooding discharge too small; a value at or
below dd is an error). Typically start around 1 m, and if the
sensitivity of the flooding discharge to hsea0 is a concern, vary the
value and check.

![Tide time series and sea-cell section](../../figs/tide_section_en.svg)

(a) shows the tival input example above, with linear interpolation and
end values held outside the supplied range. (b) illustrates flooding at
the high tide level of time A. Sea cells have η = +0.8 m and h = hsea0;
the flux across sea–land edges brings water onto land. The land-side
surface is determined by the shallow-water calculation, rather than
being set everywhere to the sea level. The water region ends where its
surface meets the ground. (c) illustrates drainage and retained water at
the low tide level of time B (η = −0.8 m). Water with a route to the sea
can drain when the hydraulic conditions allow it, while a topographic
rise can retain water in a low-lying hollow.

The terrain, land-side water surfaces and flow arrows in (b)(c) are
schematic; they are not numerical results obtained from the time series
in (a).

## Just try it (minimal input)

The minimal input is the sea mask fn_sw and **an empty &list_tide in
fn_tide** (= fixed tide level 0 m and hsea0 1 m: the simplest use of the
sea as a "drain at level 0"; see [Parameters and the basis of their defaults](#parameters-and-the-basis-of-their-defaults) below).

```
&list_tide
/
```

A sea mask (fn_sw) without fn_tide is also valid. Sea cells then have
z = 0 (their elevation is forced to 0 regardless of the terrain file) and
h stays fixed at the value given by the [initial conditions](initial.md),
because sea cells are never updated. With f_htype=0 the sea surface is h0,
with f_htype=2 it is e0, and that surface acts as the prescribed level.
The difference from an empty &list_tide is that the latter explicitly
gives a tide of 0 m and the water column hsea0.

## Usage patterns

- **Flooding by storm surge / rising tide**: raise the tide level with
  a titype=2 time series. Combined with seawalls
  ([the geographic information chapter](geoinfo.md)), protection
  before overtopping and breach is represented.
- **Drainage toward low tide**: lower the tide level and calculate
  drainage according to the available routes and hydraulic conditions.
  Low-lying areas separated by higher ground or embankments may not
  drain simply because the tide is lowered.
- **Steady operation at a warning tide level**: a fixed value with
  titype=1.
- **Tsunami (incidence from the boundary)**: not the tide feature -
  the basic setup is the long-wave radiation edge boundary (type 2)
  combined with water-level-prescribed cells and an initial water
  level ([the boundary conditions chapter](boundary.md)). A "solved
  sea" that propagates waves inside the domain does not use the sea
  mask fn_sw; give ordinary cells (sw = 0) the bathymetry and an
  initial water level. Use fn_seaside for the seaside test of seawalls
  ([the geographic information chapter](geoinfo.md)).

## Recommended values by pattern

Tide levels are given data, but guides by type:

| Type | titype | Guide for the tide level | Used together with |
|---|---|---|---|
| Astronomical tide (tidal reach) | 2 | Semidiurnal sine of 12.42 h. Amplitude 0.5-1 m on the Pacific coast of Japan, 1.5-3 m in the Seto Inland Sea and Ariake Sea | Segment inflow (river), fresh/salt two-layer |
| Storm surge | 2 | Superpose a typhoon surge of 1-3 m as a 3-6 h hump on the astronomical tide | Seawalls fn_seawall, building clusters fn_gv |
| Drainage toward low tide | 2 or 1 | Lower to / fix at a low tide level (about -1 m) | Drainage pumps, sluice gates |
| Steady warning tide level | 1 | ti0 = design high tide level | Seawalls |
| Tsunami | - | Not the tide feature but boundary incidence ([boundary conditions](boundary.md)) | fn_seaside |

Start hsea0 at several tens of the threshold depth dd (typically 1 m).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`)

| File | How | Contents |
|---|---|---|
| H0001... / E0001... | f_out_h (default on) / f_out_e | on sea cells the depth H = hsea0 and the level E = the given tide; read inundation and drainage on land from these |
| H9999 and the other 9999 series | each statistics flag | period maxima exclude sea cells; the sea area is 0 ([Input and output formats](io.md)) |
| X0000 | always | domain mask (2 = sea); check that the sea mask is as intended |

**Ledgers and log**

- The storage column S and the h_max column of Log.txt exclude sea cells
  (differences from earlier versions in
  [the table at the end](#changes-that-altered-results-for-comparing-with-earlier-versions)). Water entering the land from the sea appears as an increase of
  S, water drained to the sea as a decrease.

**Measurements** (probe and transect columns)

- A [transect](record.md) across the coastline gives the inundation and
  drainage discharge Q (m³/s; sign by the transect direction). Place
  both end points on land cells and do not include sea cells; otherwise
  hsea0 contaminates Hmax and B. Probe columns `h` and `z + h` on land
  show how the water follows the tide.

**Restart**

- The tide update phase is tied to the absolute step number, so after a
  restart it updates at the same times as an uninterrupted run (restart
  round trips are bit-identical).

**How to read and check**

- The z of sea cells changes with the tide, so the sea part of `Z0001...`
  is not topography (land topography does not change).
- Check the sensitivity of the inundation flux to hsea0 by comparing
  transect Q for different hsea0 under the same tide
  ([Parameters and the basis of their defaults](#parameters-and-the-basis-of-their-defaults) above).

## Constraints and notes

- ENC grid system only (not available in the legacy STG).
- Sea-mask cells do not solve the flow, and **none of the
  landform-change (sediment) processes act on sea cells**. To handle
  tsunami / storm-surge resuspension and deposition of bottom mud or
  sand, represent the water body as ordinary cells + an initial water
  level (see the suspended-sediment section of
  [Sediment and landform change](geomorph.md)).
- Likewise, sea cells take part in none of the rainfall,
  evapotranspiration, infiltration, groundwater (lateral flow does not
  exchange with sea cells), snow, water-quality, driftwood or
  building-debris calculations. The sea is a reservoir of infinite
  capacity: water and matter leaving to the sea disappear outside the
  system, and water entering from the sea does not reduce the volume of
  the sea cells (which is why the storage column S and the maximum
  statistics of the log exclude sea cells). The exceptions are the
  [sharp-interface two-layer salt model](salt.md) (sea cells supply the
  prescribed saltwater head) and the sea outfalls of the
  [conduit layer](gwflow.md) (discharge outside the system).
- **In the column next to sea cells, the velocity along the shore can
  become uneven from row to row**: in a trial on a small basin (2 m deep,
  5 m grid) whose tide level moved up and down by 1 m, the velocity along
  the shore was biased by 0.05-0.08 m/s, with the same sign over blocks of
  several rows (the correct value is almost 0). At a corner with a lateral
  Neumann (type 3) edge, a strong flow can grow during the flood
  (up to 1.5 m/s in the tide case of the example
  [delta](../../../examples/delta/en/README.md)). This is a defect: the
  adaptive Runge-Kutta step, which recomputes the edges whose flux changes
  abruptly, lets the level of the sea cells move with the flux in its
  intermediate stages
  ([ENC grid](encgrid.md#61-explicit-euler-and-the-adaptive-runge-kutta-scheme)
  §6.1; [handoff 00el](../../handoff/00el.md)). With `f_adaptive_runge = 0`
  in `&list_enc` the bias falls to 0.01 m/s or less, but when the flow
  changes abruptly (a bore, for example), compare the result with a run
  with a smaller time step. Do not read the velocities just inside the sea
  cells, and keep the area of interest away from them.
- It cannot be combined with the forced drop at the river mouth
  f_rivermouth_drop ([Shallow-water flow](swflow.md)); permanently
  supercritical flow that ignores backwater at high tide contradicts
  the prescribed level, so the run is stopped with an error. The run is
  also stopped with an error when the domain contains no sea cell at all
  (inside the domain mask and sw > 0).
- Sea cells cannot hold the cells of [boundary conditions](boundary.md)
  (stage cells, internal sources, inflow segments), the cells of
  [structures](structure.md) (intakes, outfalls, transfer destinations,
  releases, lake surfaces), or the nesting band of a child and the
  parent cells replaced by feedback in [nesting](nest.md); each of these
  is stopped at initialisation with an error.
- For restart, see "Restart" under [Output and monitoring](#output-and-monitoring)
  and [Suspend and Restart](restart.md).

## Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| titype | 1 (when unspecified) | how the tide is given | **method** the simplest default: an empty &list_tide makes the sea a "drain at level 0"; 2–4 for real events |
| ti0 | 0 m | uniform fixed level | **given** 0 = mean sea level of the elevation datum |
| tival / fn_timap / fn_timaplist | — | time series / distributions | **given** tide tables, tide-gauge records, storm-surge hindcasts |
| dt_tiupdate | 1 min | update interval of the tide | **numerical** fine enough for tidal changes (periods of hours); shorter than the time step is meaningless (at or below the time step it is updated every step). Update every step in small water bodies with short natural periods (see below) |
| dt_timaplist | 60 min | frame interval of the distribution list | **given** match the output interval of the surge model |
| hsea0 | 1 m | apparent water column of sea cells | **empirical** tens of times the threshold depth dd (default 1 mm) or more, so that the sea-to-land flux becomes insensitive to hsea0; not the real sea depth |

**Where to look when revising the defaults**

- Build astronomical tides from official tide tables or a nearby tide
  gauge, and storm surges from typhoon-scenario hindcasts (coastal
  inundation studies of the local authority). Always match the datum of
  the tide level and of the topography. Where a station publishes the
  amplitude and lag of its tidal constituents (harmonic constants), the
  series can be made as the sum of the constituents (see `make_init.py`
  of the example [delaware_tide](../../../examples/delaware_tide/en/README.md)).
- Check the sensitivity to hsea0 by comparing the inundation flux across
  a transect for hsea0 = 0.5, 1 and 2 m under the same tide.
- Water bodies with short natural periods: the tide level changes in steps
  every dt_tiupdate, and between the points of tival it follows a broken
  line (linear interpolation). In a small basin or bay facing the strip of
  sea mask (natural period ≈ 4L/√(gh), with L the distance from the strip
  to the far shore and h the depth), steps or break points that are coarse
  compared with the natural period excite a natural oscillation (seiche),
  and a back-and-forth flow as large as the tidal current can remain. Set
  dt_tiupdate at or below the time step so that the tide is updated every
  step, and make the interval of tival shorter than the natural period. In
  the tidal cases of [examples/delta](../../../examples/delta/en/README.md)
  (L = 835 m, h = 1–3 m, natural period 10–18 min), updates every minute
  and tival every 15.5 min kept the basin oscillating (the water level in
  the middle of the basin fluctuated with a standard deviation of 7–8 mm,
  and a back-and-forth flow of up to 0.13 m/s remained in front of the
  strip, against a tidal current of 0.06 m/s); updating every step with
  tival every 4.5 min reduced the fluctuation to about 1 mm.

## Tests and examples

- Working example: [test/tide](../../../test/tide/en/README.md) (drainage -> rising-tide
  flooding; it also checks that the same tide given by titype = 2, 3 and 4 agrees, and that a map whose values vary in
  space, times the factor, is placed on the sea cells in the right orientation). Worked examples of the format:
  [examples/List_samples/list_tide.txt](../../../examples/List_samples/en/list_tide.txt).
- The tide travelling up a river (amplification, lag, and the shorter-period parts that grow in shallow water) compared with field stations: [examples/delaware_tide](../../../examples/delaware_tide/en/README.md).
- Coupling tide with a conduit outfall and pumping station: [test/coastal_drain](../../../test/coastal_drain/en/README.md).
- The tide passed into the groundwater of an aquifer (requires the sea boundary of the fresh/salt two-layer model): [test/gwtide](../../../test/gwtide/en/README.md) (comparison with the solution of Jacob and Ferris), [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) (the tidal method and the tidal response across the cutoff wall of a subsurface dam).
  The tide across a cutoff wall that leaks is computed by giving the sea level or observed groundwater levels to stage cells in
  [examples/subsurface_dam](../../../examples/subsurface_dam/en/README.md).
- A town that floods because the outfall is closed and stormwater cannot leave, although the surge does not overtop the seawall: [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md).
- Storm-surge timber transport and deposition setup: [examples/timberyard](../../../examples/timberyard/en/README.md).

## Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes to the tide and the sea are listed (newest first). The change that stops using
sea cells as the donor of the advection term is in the table of §9 of the [advection term](advection.md). The
development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Development record |
|---|---|---|---|
| 2026-10-29 | A number without a unit in `dt_timaplist_c` is read in minutes (before, in seconds; the table of [how the tide level is given](#how-the-tide-level-is-given-titype)) | Runs with `titype` = 4 that give a number without a unit in `dt_timaplist_c`. The frame interval becomes 60 times longer (`dt_timaplist_c = '1'` was 1 second before and is 1 minute now). Strings with a unit and the numeric `dt_timaplist` do not change | §88.5 |
| 2026-10-22 | Sea cells are excluded from the storage total S and the h_max column of Log.txt and from the per-cell maximum statistics | The S and h_max columns of Log.txt and the period statistics (H9999 and others) of runs with a sea mask. Before, S included the constant water column of the sea cells (`hsea0`; in test/tide the initial S was 0.55, and 0.5 without the sea cells). The flow computation is unchanged | §23.1 |

The § numbers of the development record are sections of docs/developer.md.

## References

The ways of giving the tide (a fixed value, a time series, distributions) only interpolate the given
data and place it on the sea cells; no publication was drawn on. Representing the sea cells by an
apparent water column `hsea0` whose surface follows the tide is a simplification original to
ENCflow (developer.md §23). The sources of the hydraulic laws at the edges (free outflow, radiation)
are in [Hydraulics of structures and boundaries](hydraulics.md#references).
