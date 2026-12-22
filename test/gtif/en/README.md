# test/gtif — Reading and writing GeoTIFF: reading files of different types, compressions, layouts and coordinate systems, and writing and reading back

> English mirror of test/gtif/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A unit test of the GeoTIFF read and write routines (src/m_geotiff; input `f_input_mode = 4`, the 4 of the output
`f_output_mode`). No encflow computation is run. It reads GDAL assets that differ in pixel type, compression,
predictor, strip or tile and byte order, and real output written by QGIS and ArcGIS Pro, and compares them with
the expected values bit for bit. It also checks that an unreadable format returns an error, the metadata
(position, coordinate system, nodata), and the round trip of values and georeference when writing and reading
back. How to choose formats is in the [Input and Output Formats](../../../docs/en/users_guide/io.md) chapter, and
the handling of georeference in [Coordinate System Management](../../../docs/en/users_guide/coordinates.md).

All 49 items of `Run.sh` pass (35 reads, 2 errors, 6 metadata, 6 writes). The expected values are what a
reference implementation (tifffile) reads, and the arrays returned by the ENCflow reader equal them bit for bit
in every pixel. Reading the 6 written files back with the small reader in `Fig.py` also gives the pixels and
georeference tags as written (a check not in Run.sh).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: strips and tiles of the read assets, pixel types and compressions of the files read, what is compared with what](figs/setup.webp)

**Figure 1** Setup. (a)(b) The image of the read assets in data_gtif/ (a 60 × 48 cutout of the test/chichibu
100 m elevation) and how it is split into strips and tiles. Strips hold 34 rows for f32 (17 rows for f64; one
strip of 48 rows for i16 and u8); tiles are 32 × 32, and the edge tiles are padded beyond the image. (c) Pixel
types and compressions (with a predictor counted separately) of the 33 files read. Numbers are the counts of GDAL
assets and of data_user/ real output files. (d) What is compared with what (numbers: items judged).

| Item | Value |
|---|---|
| Under test | `gtif_read` (reads the whole grid into a real or integer array), `gtif_inquire` (reads only the metadata) and `gtif_write` (writes the whole grid) of src/m_geotiff. `test_gtif_reader.f90` calls them; `Run.sh` builds and runs it. encflow is not used |
| Read assets (GDAL) | 17 files in data_gtif/ (60 × 48). Values: rows 101–148, columns 241–300 of `Chichibu_100m_filled2.txt` in test/chichibu |
| Position of the assets | Convenience values for testing that do not correspond to a real place. Projected: EPSG:6677, 100 m cells, lower left (−20000, −80000) m; geographic: EPSG:6668, 4″ cells, lower left (138.625°, 35.90°) |
| Read assets (real output) | 17 files in data_user/. Elevation on a grid of about 1000 m written by QGIS and ArcGIS Pro (56 × 37 in EPSG:2451, 56 × 30 in EPSG:4326) |
| Expected values | 7 files per type in expected/ and 6 files in expected_user/ (text, one line per grid row) |
| Writing | Four kinds (projected, geographic, integer, no georeference) and write-backs of 2 data_user/ files (`wrk_*.tif`) |

The file names in data_gtif/ are `<type>_<compression>[_pred<N>]_<layout>[_be|_geo|_bigtiff].tif`, with
representative combinations of the following axes. All variants of one type hold the same pixel values
(`make_testdata.sh` checks this when it creates them).

| Axis | Values |
|---|---|
| Pixel type | f32, f64, u8, i16, u16, i32, u32 |
| Compression | none, LZW, Deflate, PackBits |
| Predictor | 1 (none), 2 (horizontal differencing), 3 (floating point) |
| Layout | strip, tile (32 × 32; 60 × 48 leaves edge tiles) |
| Byte order | II (little), MM (big; `_be`) |
| Format | classic TIFF, BigTIFF (`_bigtiff`) |
| Coordinate system | EPSG:6677 (projected), EPSG:6668 (geographic; `_geo`) |
| nodata | Only `f32_none_strip_geo.tif` has GDAL_NODATA = −9999 |

The integer expected values are the elevation / 8 rounded for u8 (37–138), the elevation rounded for i16, i32 and
u32 (299–1103), and that plus 40000 for u16 (40299–41103; taking unsigned 16 bits for signed would make them
negative).

data_user/ holds real output received from a user, renamed to match the content. The original is
`data_user/src/1000m.bil` (+ hdr; geographic), which equals the d4326_f32 tifs bit for bit in every pixel
(`src/D4326.txt` is written rounded to 3 decimals and does not match). d2451 is its projection onto the JGD2000
plane rectangular coordinate system IX (EPSG:2451); the user often uses this system, so the write round trip
mainly uses it too.

| File | Original name | Content |
|---|---|---|
| d2451_f32_arc_none, arc_lzw | `D2451_f32_Arcなし`, `ArcLZW` | f32 tiles (128 × 128), uncompressed and LZW. The GeoKeys list both geographic 4612 and projected 2451 (ArcGIS specific) |
| d2451_f32_qgis_std | `D2451_f32_QGIS標準` | f32 uncompressed strip |
| d2451_f32_qgis_deflate | `D4326_f32_QGIS高圧縮` | The content is the 2451 grid. Deflate + predictor 2 |
| d2451_i16_qgis_std | `D2451_i16_QGIS標準` | i16. nodata is a real-number string (−3.4e38) |
| d2451_i8_qgis_std, qgis_deflate | `D2451_i8_QGIS標準`, `高圧縮` | i8 (the high-compression one is Deflate + predictor 2) |
| d4326_f32_arc_none, arc_lzw | `D4326_f32_Arcなし`, `ArcLZW` | f32 tiles (EPSG:4326) |
| d4326_f32_qgis_std | `D4326_f32_QGIS標準` | f32 uncompressed strip |
| d4326_i16_arc_none, arc_lzw | `D4326_i16_Arcなし`, `ArcLZW` | i16 tiles |
| d4326_i16_qgis_std, qgis_deflate | `D4326_i16_QGIS標準`, `高圧縮` | i16 strips (the high-compression one is Deflate + predictor 2) |
| d4326_i8_qgis_std, qgis_deflate, arc_lzw | `D4326_i8_QGIS標準`, `高圧縮`, `ArcLZW` | i8 (high compression: Deflate + predictor 2; ArcLZW: LZW tiles) |

## Theory

**Pixel arrangement.** TIFF stores an image in strips (a few rows each) or tiles (rectangles)[^tiff6]. Strips
hold $`R`$ rows each, tiles are $`T_w \times T_h`$, and the edge tiles are padded beyond the image. The reader
decodes

```math
n_{\mathrm{strip}} = \left\lceil \frac{N_y}{R} \right\rceil, \qquad
n_{\mathrm{tile}} = \left\lceil \frac{N_x}{T_w} \right\rceil \left\lceil \frac{N_y}{T_h} \right\rceil
```

blocks, puts them in place and drops the padding. For the f32 assets, $`R = 34`$ gives 2 strips, and there are
4 tiles (1,216 padding pixels).

**Compression and predictors.** A block is uncompressed or compressed with LZW, PackBits[^tiff6] or
Deflate[^rfc1951]; after decoding, the predictor is undone. Predictor 2 (horizontal differencing) stores the
difference $`d`$ from the left pixel in the row as a $`b`$-bit integer, so it is undone by

```math
v_i = \left(v_{i-1} + d_i\right) \bmod 2^{b}
```

QGIS high compression uses predictor 2 on f32 too, differencing the 32-bit words as integers. Predictor 3
(floating point)[^tiffnote3] rearranges the bytes of a row by significance and then takes byte differences; the differences
are undone first and then the rearrangement.

**Georeference.** The position is held in GeoTIFF tags[^geotiff11]. ModelTiepoint gives the upper-left corner
$`(X_0, Y_0)`$, ModelPixelScale the cell size $`(s_x, s_y)`$, and the GeoKeys the coordinate system (the EPSG code
of ProjectedCSType for projected, GeographicType for geographic). When a pixel represents an area (PixelIsArea),
the centre of cell $`(i, j)`$ is at ($`i`$ counted from the west, $`j`$ from the north)

```math
X_i = X_0 + \left(i - \tfrac{1}{2}\right) s_x, \qquad Y_j = Y_0 - \left(j - \tfrac{1}{2}\right) s_y
```

**Expected values and bit identity.** The expected values are what the reference implementation (tifffile)
reads, written as text with one line per grid row (for data_gtif/ by `make_testdata.sh`). Real values are
printed with `%.17g`. Extending f32 to double precision is exact, and the `%.17g` decimal returns exactly to the
original double, so in the default double-precision build (`PREC=double`) the value read from the text and the
value the reader extends from f32 agree to the bit. Integers are exact as reals too. The comparison asks whether
the interpretation equals that of the reference implementation, so no tolerance is set.

| Symbol | Meaning | Unit |
|---|---|---|
| $`N_x`$, $`N_y`$ | Number of image columns and rows | pixels |
| $`R`$ | Rows per strip (RowsPerStrip) | rows |
| $`T_w`$, $`T_h`$ | Tile width and height | pixels |
| $`v_i`$, $`d_i`$ | The $`i`$-th value in a row and its difference from the left pixel | — |
| $`b`$ | Bits per pixel | bits |
| $`X_0`$, $`Y_0`$ | Upper-left corner (ModelTiepoint) | m or ° |
| $`s_x`$, $`s_y`$ | Cell size (ModelPixelScale) | m or ° |

## Pass criteria

`test_gtif_reader` judges 49 items, prints a PASS line for each, and ends with `---- 49 / 49 PASS` and
`=== GeoTIFF reader test PASS ===`. If any item fails it ends with `stop 1`, which becomes the exit code of
`Run.sh`. No comparison with a reference is made.

**1. Values read are bit-identical to the expected values** (35 items: 18 items on 16 files of data_gtif/, 17
items on 17 files of data_user/). `gtif_read` returns with stat = 0, and the array read, $`a`$, and the expected
values $`e`$ (the text read as default reals) satisfy the following in every pixel. Items read into an integer
array are compared after converting the integers to reals. The two files i32 and u8 are also compared through
the path that reads an integer-typed file into a real array.

```math
a_{i,j} = e_{i,j} \qquad \left(1 \le i \le N_x,\ 1 \le j \le N_y\right)
```

**2. Unreadable files return an error** (2 items). For a BigTIFF (`f32_deflate_bigtiff.tif`) and for reading a
float file into an integer array (`f32_none_strip.tif`), the stat of `gtif_read` is nonzero.

**3. Metadata equal the values at creation** (6 items). `gtif_inquire` returns with stat = 0, and these values
match.

| File | Values checked |
|---|---|
| `data_gtif/f32_none_strip_geo.tif` | georeferenced, geographic, EPSG 6668, real, nodata = −9999; east–west cell size 1/900°; upper left (138.625°, 35.90° + 48/900°) (cell size and corner within 1e-9) |
| `data_gtif/f32_none_strip.tif` | georeferenced, projected, EPSG 6677, no nodata; cell size 100 m; upper left (−20000, −75200) m |
| `data_gtif/f32_deflate_strip.tif` | 60 × 48, georeferenced (reads only the metadata, without decoding pixels) |
| `data_user/d2451_f32_arc_none.tif` | georeferenced, projected, EPSG 2451 (not the geographic 4612 listed beside it); cell size 1000 m |
| `data_user/d4326_f32_qgis_std.tif` | georeferenced, geographic, EPSG 4326 |
| `data_user/d2451_i16_qgis_std.tif` | has nodata (a real number in exponent notation, below −1e38) |

**4. Writing and reading back returns the values and georeference** (6 items). The file is written with
`gtif_write` and read back with `gtif_read`; the values are equal in every pixel and the following georeference
is as written.

| File written | Values written | Georeference written | Georeference compared after reading back |
|---|---|---|---|
| `wrk_f32_prj.tif` | expected/f32.txt | projected EPSG:2451, upper left (−12345, 67890) m, 100 m | georeferenced, projected, EPSG, real, corner, cell size, no nodata |
| `wrk_f32_geo.tif` | expected/f32.txt | geographic EPSG:6668, upper left (138.625°, 36.1661°), 1/900° | georeferenced, geographic, EPSG, corner, east–west cell size |
| `wrk_i32_prj.tif` | expected/i32.txt (integers) | projected EPSG:2451, upper left (0, 4800) m, 100 m | integer type, EPSG |
| `wrk_f32_nogeo.tif` | expected/f32.txt | none | not georeferenced, EPSG 0 |
| `wrk_d2451_real.tif` | values read from `data_user/d2451_f32_arc_none.tif` | georeference of the source file | georeferenced, corner, cell size, EPSG, geographic or not |
| `wrk_d4326_real.tif` | values read from `data_user/d4326_f32_qgis_std.tif` | georeference of the source file | the same |

**Checks not in Run.sh (`Fig.py`).** `Fig.py` reads the 6 written files back with a small Python reader (it reads
only uncompressed classic TIFF) and prints whether the pixels equal the values written (the expected/ values,
and the pixels of the data_user/ source files read with the same reader) and whether the georeference tags
(ModelTiepoint, ModelPixelScale, EPSG of the GeoKeys) equal those of the source files. It also counts the items
from the calls in `test_gtif_reader.f90`. None of these enter the pass or fail of `Run.sh`.

## Results

![Results: the 6 written files read back in Python and drawn in the coordinates of their georeference](figs/result.webp)

**Figure 2** Results (a check not in Run.sh). The 6 written files read with the reader of `Fig.py` and drawn in
the coordinates of their georeference tags. (a)(b) `wrk_d2451_real.tif` (EPSG:2451; km) and `wrk_d4326_real.tif`
(EPSG:4326; longitude and latitude), which are the 2 data_user/ files read and written back. (c)–(f) The
expected/ values written with four kinds of georeference. The same image lands on the coordinates of the
georeference written (pixel numbers when there is none).

| Item | Count | Result |
|---|---:|---|
| 1. Reads (data_gtif/) | 18 | all pass (bit-identical) |
| 1. Reads (data_user/) | 17 | all pass (bit-identical) |
| 2. Errors | 2 | all pass (`BigTIFF is not supported: …`, `float GeoTIFF cannot be read as integer input: …`) |
| 3. Metadata | 6 | all pass |
| 4. Write round trips | 6 | all pass |
| Total | 49 | `---- 49 / 49 PASS` |

| File written (read by Fig.py) | Type, pixels | Upper left $`(X_0, Y_0)`$ | Cell size | EPSG | Pixels differing from the values written |
|---|---|---|---|---|---:|
| `wrk_f32_prj.tif` | f32, 60 × 48 | (−12345, 67890) m | 100 m | 2451 | 0 / 2,880 |
| `wrk_f32_geo.tif` | f32, 60 × 48 | (138.625°, 36.1661°) | 1/900° | 6668 | 0 / 2,880 |
| `wrk_i32_prj.tif` | i32, 60 × 48 | (0, 4800) m | 100 m | 2451 | 0 / 2,880 |
| `wrk_f32_nogeo.tif` | f32, 60 × 48 | none | none | none | 0 / 2,880 |
| `wrk_d2451_real.tif` | f32, 56 × 37 | (−109168.2199, 19168.1127) m (same as the source) | 1000 m (same as the source) | 2451 (same as the source) | 0 / 2,072 |
| `wrk_d4326_real.tif` | f32, 56 × 30 | (138.625°, 36.166666667°) (same as the source) | 0.0111111° (40″; same as the source) | 4326 (same as the source) | 0 / 1,680 |

- The GeoKeys of the written files are only three: the model type, the raster type (PixelIsArea) and the EPSG
  code. Keys such as the datum that the ArcGIS source file carries are not written back (position, cell size and
  EPSG are the same).
- The positions of `wrk_f32_prj`, `wrk_f32_geo` and `wrk_i32_prj` are convenience values for testing (upper left
  −12345 m and so on), so a GIS shows them at places that do not exist (`wrk_f32_nogeo` appears in pixel
  coordinates). For a visual check in a GIS, use `wrk_d2451_real.tif` and `wrk_d4326_real.tif`, which carry the
  same georeference as the source tifs. That gdalinfo shows these two equal to the source tifs in position,
  extent and pixels was checked during development (a check not in Run.sh).

## Limitations

- BigTIFF cannot be read (only the error return is checked). Support is planned as a stage to be done when needed
  (Phase 4 in docs/geotiff_plan.md §8).
- Writing covers only classic TIFF, little endian, uncompressed, one strip, Float32 and Int32; no nodata tag is
  written.
- Only the first image (the first IFD) is read; following images (overviews and the like) are not.
- Paths not checked because no asset has them: the half-cell conversion for files whose pixels represent points
  (PixelIsPoint), sparse tiles (tile offset 0), the error for UInt32 values above 2^31, and the message when
  stopping on an unsupported compression such as JPEG.
- Window reads and writes (`gtif_read_window`, `gtif_write_window`, used by the model through m_fileio) are not
  called in this test. No computational case in test/ uses GeoTIFF for input or output. That model GeoTIFF input
  gives bit-identical output to bil + hdr input in every output file, and that the pixels of output tifs equal the
  bil output, was checked during development on the Chichibu data (docs/geotiff_plan.md §8; a computation not in
  Run.sh).
- The expected values follow how the reference implementation (tifffile) reads the files. The test checks the
  same interpretation as GDAL and tifffile; files written by other software or versions are not checked, except
  the QGIS and ArcGIS Pro output in data_user/.
- The results are from the default double-precision build (`PREC=double`). For the single-precision build there
  is a record of passing at the stage of 47 items, including the 4 round trips (docs/geotiff_plan.md §8; a
  computation not in Run.sh).

## How to run

```
./Run.sh            # builds with make and runs test_gtif_reader (about 1 s once built)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English: python3 Fig.py en into en/figs/)
```

`test_gtif_reader` judges pass or fail, which becomes the exit code of `Run.sh` (no comparison with a reference).
The build follows `../../make.inc` (compiler, `PREC`) and links `libencflow.a` of src (building src first if it is
missing).
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh`.
The assets and expected values are in the repository, so `make_testdata.sh` is used only to add combinations (it needs
gdal_translate and python3 + tifffile, and recreates data_gtif/ and expected/).

| File | Content |
|---|---|
| `test_gtif_reader.f90` | The test itself (49 items) |
| `Makefile`, `Run.sh` | Build and run |
| `make_testdata.sh` | Recreates data_gtif/ and expected/ |
| `data_gtif/`, `expected/` | 17 GDAL assets and 7 expected-value files per type |
| `data_user/`, `expected_user/` | 17 QGIS and ArcGIS Pro output files (the original in `src/`) and 6 expected-value files |
| `wrk_*.tif` | Output of the write round trips (disposable; not in the repository) |
| `Fig.py` | Figures 1 and 2, and the checks not in Run.sh |

## Related documents

- [Input and Output Formats](../../../docs/en/users_guide/io.md) — `f_input_mode`, `f_output_mode`, the GeoTIFF coverage and compression afterwards
- [Coordinate System Management](../../../docs/en/users_guide/coordinates.md) — EPSG and georeference
- [Geographic information](../../../docs/en/users_guide/geoinfo.md) — reading rasters and the grid dimensions
- [docs/geotiff_plan.md](../../../docs/geotiff_plan.md) — record of the design, decisions and verification of GeoTIFF reading and writing and of coordinate management (§8–§10; Japanese only)
- [test/river_flowline](../../river_flowline/en/README.md) — check of the preprocessing that reads and writes GeoTIFF

## References

[^tiff6]: Adobe Developers Association (1992): TIFF Revision 6.0, Final — June 3, 1992. Adobe Systems Incorporated. (first issued by Aldus Corporation)
[^rfc1951]: Deutsch, L. P. (1996): DEFLATE Compressed Data Format Specification version 1.3. RFC 1951. doi:10.17487/RFC1951.
[^tiffnote3]: Adobe Systems Incorporated (2005): Adobe Photoshop TIFF Technical Note 3, April 8, 2005. (floating-point pixels and predictor 3)
[^geotiff11]: Devys, E., Habermann, T., Heazel, C., Lott, R. and Rouault, E. (eds.) (2019): OGC GeoTIFF Standard, version 1.1. OGC 19-008r4. Open Geospatial Consortium. (GeoTIFF tags and GeoKeys)
