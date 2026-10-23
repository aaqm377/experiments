# Inkscape SVG comparison

Tested in Inkscape 1.3.2 on the user's Mac. All documents are disposable copies under /tmp; no experiment artifacts or exporter settings were changed.

## Files and measured rendering

Five interleaved runs per case. Values are median wall times for a fresh Inkscape process loading the SVG and exporting a PNG (1200 pixels wide for one figure; 2400 for a 4×4 layout). These include startup, parsing, drawing, and PNG encoding. They are not GUI drag-frame times.

| Single figure | SVG bytes | XML elements | Load + render |
|---|---:|---:|---:|
| Editable-text vector | 56,189 | 556 | 137 ms |
| Same vector, padded with inert metadata | 107,660 | 557 | 135 ms |
| Vector with redundant group cleanup | 50,574 | 374 | 132 ms |
| Raster data, editable text + group cleanup | 107,658 | 132 | 172 ms |

| 16-figure layout | SVG bytes | XML elements | Load + render |
|---|---:|---:|---:|
| Editable-text vector | 919,922 | 8,897 | 473 ms |
| Same vector, padded with inert metadata | 1,721,310 | 8,898 | 458 ms |
| Vector with redundant group cleanup | 819,898 | 5,985 | 417 ms |
| Raster data, editable text + group cleanup | 1,721,308 | 2,113 | 953 ms |

## Native GUI exercise

Opened vector and raster versions, then their matching 16-panel layouts. Selected figures, moved them using Inkscape's keyboard nudges, and zoomed each layout. Verified the resulting position fields, selected figure counts, and canvas appearance with screenshots. No prolonged visible stall occurred for either version at this scale.

Mouse drag automation deselected the object instead of producing a verified drag; those attempts were excluded. Action/AX round trips were dominated by automation overhead, so they cannot establish a frame-rate advantage. The UI exercise does not prove either format has smoother continuous mouse dragging.

## Why fewer elements was not faster here

Each raster figure contains two images sized 4325×1130 and 4176×1090 pixels: about 36 MiB of RGBA pixel payload per figure, versus compact vector instructions. Actual Inkscape memory can differ with caching/sharing. Raster decoding/resampling adds work even though the SVG has fewer selectable objects. The unchanged-vector padding control shows that increasing byte size alone had negligible effect in these runs.

For this bar-chart example, editable text plus group cleanup is the better default. Rasterization should be considered for genuinely dense datasets rather than applied to every plot. This benchmark did not change the exporter policy.
