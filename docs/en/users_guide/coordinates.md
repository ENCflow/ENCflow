# Coordinate System Management

> English mirror of docs/users_guide/coordinates.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

**Contents**

- [The big picture](#the-big-picture)
- [Input data and coordinate systems](#input-data-and-coordinate-systems)
- [What the EPSG code does](#what-the-epsg-code-does)
- [Output data and coordinate systems](#output-data-and-coordinate-systems)
- [Specifying measurement locations](#specifying-measurement-locations)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

## The big picture

The coordinate system ENCflow computes in is a **planar orthogonal
coordinate system in meters** (the scale of a projected coordinate
system). On top of it sits the uniformly spaced computational grid.
Depth h, ground elevation z and other cell quantities are at cell centres,
and cells carry **numbers (i, j) starting from 1**. Some velocity and flux
quantities are handled on edges or cell faces (see [shallow-water flow](swflow.md)).
Coordinate transformation
and reprojection are not done on the model side (they are the job of
the GIS side).

When you specify locations or place results in a GIS, there are two
kinds of coordinate systems:

- **Absolute coordinates** — when the input data are georeferenced.
  The actual coordinates on the earth, in a projected coordinate
  system (m) or in geographic latitude/longitude (degrees).
- **Local coordinates** — when there is no georeferencing.
  Coordinates in meters with the domain's southwest corner at (0, 0);
  x is positive eastward and y is positive northward.

In both cases, **the computation runs on a planar grid in meters**.
Georeferencing can supply grid geometry. Once that geometry and the physical
conditions are fixed, the absolute origin and CRS label do not change the
governing calculations. The three main roles of georeferencing are:

1. Obtaining the grid geometry (nx, ny, dx, dy and the origin
   coordinates) from input files
2. Interpreting measurement locations (probes and flux transects)
   specified in absolute coordinates
3. Attaching georeferencing to outputs (so they open at the correct
   location in a GIS as-is)

You can compute without telling the model any georeferencing (which
is sufficient for idealized experiments).

**The vertical (elevation) datum is not handled by the model.** Only the
horizontal coordinates are read from the georeferencing; the vertical
datum in a GeoTIFF or bil header is neither read nor checked. The ground
elevation z is the elevation exactly as input, and the tide
([Tide](tide.md)), the initial water level e0
([Initial conditions](initial.md)), the reference levels of stage cells and
radiation boundaries ([Boundary conditions](boundary.md)) and levee crests
given as absolute elevations ([Channel](channel.md),
[Geographic information](geoinfo.md)) are all given on the same datum as z.
Any difference between the datum of the land DEM (e.g. T.P.) and that of
chart depths (e.g. the lowest water level, D.L.) must be reconciled on the
terrain data side in preprocessing.

### Cell numbering convention — 1-based

Cell numbers (i, j) used to specify locations of measurement points,
structures, boundaries, and so on are **1-based everywhere**
(following the Fortran array-index culture). i is 1 at the westernmost
column and increases eastward, 1..nx; j is 1 at the northernmost row
and increases southward, 1..ny (the same direction as the raster row
order, north to south; see [the input/output chapter](io.md)).

If the row and column indices obtained from a GIS tool are **0-based**,
specify **i = column + 1; j = row + 1** in ENCflow. Check the tool's index
convention and the row/column order; do not add 1 to indices already based on 1.
An off-by-one-cell
mistake is hard to notice with specifications that only take effect
on exactly that cell, such as channel cells or levee cells.

![Cell numbering and coordinate interpretation](../../figs/coordinates_cells_en.svg)

**(a) Cell indices and cell centres.** i increases west to east and j north
to south. The blue point is a cell centre, where depth h, ground elevation z
and other cell quantities are located. **(b) Specifying a location by coordinates.**
The example is a grid with nx = 7 and ny = 5, without georeferencing.
x is positive eastward and y northward; (0, 0) is the southwest outer corner.
The point P = (3.4 dx, 1.6 dy) resolves to cell (4, 4). It need not coincide
with that cell's centre at (3.5 dx, 1.5 dy). Both panels highlight the same cell.
When georeferencing is available, use the input raster's absolute coordinates
instead of the local coordinates illustrated here.

## Input data and coordinate systems

Georeferencing is **obtained from the elevation file (fn_z)**. For
bil, a `.hdr` in the same place (an ESRI header; the hdr files that
GDAL / QGIS / ArcGIS create when writing bil can be used as they are)
is read automatically; for GeoTIFF, the georeferencing tags are read.
The handling by input kind is:

| Input data | Coordinate system | Grid spacing dx, dy |
|---|---|---|
| txt / bil without hdr / GeoTIFF without georeferencing tags | Local coordinates | Must be given in the namelist (dx, dy or lx, ly) |
| bil+hdr / GeoTIFF in a **projected coordinate system** | Absolute coordinates (m) | Not needed (filled in from the data) |
| bil+hdr / GeoTIFF in **geographic lat/lon** | Absolute coordinates (degrees) | Explicit specification in meters is mandatory |

- Values that can be filled in from the hdr / GeoTIFF (nx, ny, dx,
  dy) no longer need to be written in the namelist. **If both are
  specified and contradict each other, the run stops** (neither is
  silently preferred).
- Whether a grid is geographic or projected is determined
  definitively from the CRS tag for GeoTIFF; for hdr (which carries
  no CRS information) it is inferred from the grid spacing and the value
  range of the origin.

### Using a geographic (lat/lon) grid (data in degrees)

Geographic (lat/lon) grids such as the Japanese National Land
Numerical Information can also be input as they are, but the model
**does not convert grid spacing from degrees to meters**. The
computational grid is defined by the namelist dx, dy (m), and the
lat/lon information is used for interpreting location specifications
and for attaching georeferencing to outputs:

- **Explicit specification of `dx, dy` (in meters) is mandatory**
  (unspecified stops the run).
- The specified values are checked against approximate values derived
  from the degree spacing (a standard series approximation of the arc
  length per degree of latitude and longitude on WGS84, used only for
  this check and the display; its source has not been identified); a
  specification that differs greatly stops
  the run, while a customary approximation (e.g. specifying 100 m for
  a grid whose true size is 100.2 m) is accepted and both values are
  displayed.
- If no CRS is specified, WGS84 (EPSG:4326) is assumed (with a
  message; an explicit `epsg` takes precedence).

## What the EPSG code does

`epsg` in `&list_geoinfo` is a **label (metadata)** naming the grid's
CRS. **It is used neither in the computation nor in interpreting
coordinates.** It is used in exactly three places:

1. **Embedding the CRS (GeoKey) in GeoTIFF outputs** — this is its
   main purpose. The hdr format has no CRS field at all, so it never
   appears in bil outputs.
2. **Consistency check against the CRS of GeoTIFF inputs** — when a
   GeoTIFF carries a CRS, the file's value is adopted if the namelist
   is unspecified (0); if both are given, they are checked for
   agreement (a mismatch stops the run).
3. **Overriding the WGS84 assumption for geographic grids** — as
   described above.

```
&list_geoinfo
  epsg = 6677               ! e.g. JGD2011 Japan Plane Rectangular CS zone IX
  ...
```

In a computation without georeferencing (e.g. text input), specifying
`epsg` alone does nothing, since the location is unknown. It is also
not used to decide whether a grid is geographic or projected (that
decision comes from the file-side information as in the previous
section).

Examples of coordinate systems verified to work: EPSG:2451 (JGD2000
Plane Rectangular zone IX), 6677 (JGD2011 Plane Rectangular zone IX),
6668 (JGD2011 geographic (lat/lon)), 4326 (WGS84 geographic
(lat/lon)).

## Output data and coordinate systems

For the choice of output formats itself (f_output_mode), see
[the input/output chapter](io.md). Their relation to coordinate
systems is:

- **Without georeferencing** — txt and header-less bil are available.
  Requesting GeoTIFF output (bit 4 of `f_output_mode`) stops the run
  at initialization (to avoid creating GeoTIFFs without location
  information).
- **With georeferencing** — txt (no coordinate system information is
  attached), bil (a GDAL-compatible `.hdr` is written alongside), and
  GeoTIFF (the location is embedded, and the CRS too if `epsg` is
  given). They have been verified to display at the correct location
  as-is in QGIS / ArcGIS.

## Specifying measurement locations

Locations of measurements (probes and flux transects;
[the measurement chapter](record.md)) can be specified in two ways.

- **Cell numbers (i, j)** — always available (1-based; see above).
- **Real coordinates** — **x is positive eastward and y is positive
  northward** (the same convention as projected coordinate systems),
  and the interpretation switches automatically with the presence of
  georeferencing:
  - **When georeferencing is available** — interpreted as **absolute
    coordinates**: meters for a projected grid, degrees (longitude,
    latitude) for a geographic grid. When reading coordinates in a GIS,
    check that the coordinate system and units match the input raster
    (local coordinates and automatic conversion from a different CRS
    are not supported).
  - **When georeferencing is not available** — interpreted as **local
    coordinates (m) with the domain's southwest corner at (0, 0)**.

### How coordinates resolve to cell indices

For local input coordinates, let `ly = ny × dy` be the north-south domain
length. Convert to distances east and south from the northwest outer corner,
`xi = x`, `yi = ly - y`, then determine the cell indices as follows
(`floor` rounds down toward negative infinity):

```text
i = floor(xi / dx) + 1
j = floor(yi / dy) + 1
```

For P in the figure, `i = floor(3.4) + 1 = 4` and
`j = floor(5 - 1.6) + 1 = 4`. A cell centre has local coordinates
`((i - 0.5) × dx, (ny - j + 0.5) × dy)`.

For absolute coordinates, use the input raster's northwest outer corner
`(xul, yul)` and cell dimensions `csx, csy` (meters for a projected grid,
degrees for a geographic grid). Convert to
`xi = (x - xul) / csx × dx`, `yi = (yul - y) / csy × dy` and apply the same
index formulas. This maps positions to cells; it does not reproject between
CRSs. Computational `dx, dy` are in meters in both cases.

Which interpretation was used, and the resolved cell number, are
displayed at initialization like
`probe 1: absolute coordinates -> cell (150,150)`; always check this
(a mix-up almost always stops with an out-of-range error). A
coordinate that lands exactly on a cell boundary can resolve to
either side depending on rounding, so use coordinates that point to
the interior of a cell.

## Tests and examples

- [test/gtif](../../../test/gtif/en/README.md): unit test of reading GeoTIFFs in projected and geographic coordinates, reading their georeference (origin, grid spacing, EPSG, nodata) and re-reading written files.
- [examples/tsunami_fault](../../../examples/tsunami_fault/en/README.md): fault locations specified in longitude/latitude or projected coordinates, with bil/GeoTIFF georeferencing examples.

## What it cannot do, and the limits of accuracy

- **The equations are solved on a plane grid**: the computation uses a plane grid with uniform dx and
  dy, without terms for the curvature of the Earth or the Coriolis force
  ([shallow-water equations explained](shallow_water.md#3-names-and-meaning-of-the-terms)). Grid distances
  in a projected coordinate system are taken as ground distances as they are, without the scale factor
  of the projection (about 0.9996 to 1.001 in UTM, for example).
- **A latitude-longitude grid does not represent the change of the east–west width with latitude**: dx
  and dy are the constant values of the namelist, and every cell of the domain is computed with the same
  size. The real east–west width is proportional to the cosine of the latitude, so over 1 degree from
  south to north the widths at the northern and southern edges differ by about 1.2 % near 35°, 1.8 %
  near 45° and 3.1 % near 60°. To look at areas, distances or discharges more finely than this, or for a
  domain that spans a wide range of latitude, reproject the data to a projected coordinate system in a
  GIS before giving it to the model.
- **No coordinate transformation**: reprojection, automatic conversion of coordinates in another CRS and
  conversion between vertical datums are done outside the model (in preprocessing or a GIS). When
  measurement locations are given in real coordinates, write them in the CRS of the input data.
- **What has been verified**: reading and writing georeference is checked by
  [test/gtif](../../../test/gtif/en/README.md), and the coordinates in the headers of probes and transects
  by [test/recordxy](../../../test/recordxy/en/README.md) (including a latitude-longitude grid). No test or
  example measures how the difference in east–west width above affects results on a latitude-longitude
  grid.
