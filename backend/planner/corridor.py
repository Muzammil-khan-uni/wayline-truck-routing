"""Clip a bounded forecast grid to a local 12 km route buffer."""

from math import ceil, cos, radians, sqrt
from shapely import affinity
from shapely.geometry import LineString, box, mapping
from shapely.ops import unary_union

MAX_CELLS = 48
BUFFER_KM = 12


def build_cells(candidates):
    if not candidates:
        return []
    lines = [LineString(r.points) for r in candidates]
    bounds = unary_union(lines).bounds
    xscale = 111.195 * cos(radians((bounds[1] + bounds[3]) / 2))
    yscale = 111.195
    local = [
        affinity.scale(line, xscale, yscale, origin=(0, 0)).simplify(0.25)
        for line in lines
    ]
    shape = unary_union([line.buffer(BUFFER_KM, quad_segs=5) for line in local])
    left, bottom, right, top = shape.bounds
    w, h = right - left, top - bottom
    size = max(6, sqrt(w * h / MAX_CELLS))
    while ceil(w / size) * ceil(h / size) > MAX_CELLS:
        size *= 1.04
    cells = []
    for row in range(ceil(h / size)):
        for col in range(ceil(w / size)):
            x, y = left + col * size, bottom + row * size
            clipped = shape.intersection(box(x, y, x + size, y + size))
            if clipped.area < 1e-7:
                continue
            wgs = affinity.scale(clipped, 1 / xscale, 1 / yscale, origin=(0, 0))
            pt = wgs.centroid
            if not wgs.covers(pt):
                pt = wgs.representative_point()
            cells.append(dict(geometry=mapping(wgs), position=[pt.x, pt.y]))
    return cells
