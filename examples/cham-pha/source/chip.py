"""The chip that every piece of this brand is cut from, and the eight pieces it breaks into. Millimetres, x right, y up, seen from the front."""
from shapely.geometry import Polygon

OUT = [(-101, -34), (-90, 79), (58, 113), (104, 50), (90, -114), (-54, -97)]
CUT = [[(96.1, -42.0), (90, -114), (12.6, -104.9)], [(27.9, 23.8), (101.5, 20.8), (96.1, -42.0), (84.6, -50.7)],
       [(48.6, -3.3), (84.6, -50.7), (12.6, -104.9), (-2.8, -103.0)], [(-13.6, 25.6), (27.9, 23.8), (48.6, -3.3), (16.1, -66.3)],
       [(5.6, -33.8), (16.1, -66.3), (-2.8, -103.0), (-54, -97), (-62.8, -85.2)], [(-101, -34), (-99.3, -16.8), (-9.2, -44.9), (-62.8, -85.2)],
       [(-47.4, 27.0), (-13.6, 25.6), (5.6, -33.8), (-9.2, -44.9), (-44.6, -33.9)], [(-99.3, -16.8), (-94.9, 29.0), (-47.4, 27.0), (-44.6, -33.9)]]
CELLS = [Polygon(p) for p in CUT]


def rounded(g, r):
    return g.buffer(-r, join_style=2).buffer(r, quad_segs=4)


def beyond(q, d, t):
    """half plane further than t from the tip q along d"""
    m, n, far = (q[0] + d[0] * t, q[1] + d[1] * t), (-d[1], d[0]), 500
    return Polygon([(m[0] - n[0] * far, m[1] - n[1] * far), (m[0] + n[0] * far, m[1] + n[1] * far),
                    (m[0] + n[0] * far + d[0] * far, m[1] + n[1] * far + d[1] * far), (m[0] - n[0] * far + d[0] * far, m[1] - n[1] * far + d[1] * far)])


def ring(g):
    return [[round(x, 3), round(y, 3)] for x, y in g.exterior.coords[:-1]]
