/* Core loops of align_photos.py: the model's skyline from a point, and how well a photo's sky mask agrees with it.
   Built on the fly by align_photos.py:  clang -O3 -ffast-math -shared -fPIC -o <work dir>/skyline.so skyline.c */
#include <math.h>
#include <string.h>
#define PI 3.14159265358979323846

/* E: n x 5 (ax, ay, bx, by, top); out: nP x nA tangents of the elevation of the highest roof line at azimuth az0 + k * da (clockwise from north) */
void skyline(const float *E, int n, const double *cx, const double *cy, int nP, double ez, double az0, double da, int nA, float *out) {
  memset(out, 0, sizeof(float) * (size_t)nP * nA);
  int full = nA * da > 2 * PI - da * 0.5;
  for (int p = 0; p < nP; p++) {
    float *o = out + (size_t)p * nA; double X = cx[p], Y = cy[p];
    for (int i = 0; i < n; i++) {
      const float *e = E + 5 * i; double h = e[4] - ez; if (h <= 0) continue;
      double ax = e[0] - X, ay = e[1] - Y, bx = e[2] - X, by = e[3] - Y, ex = bx - ax, ey = by - ay, c = ax * ey - ay * ex;
      if (c > 0) { /* seen from inside the footprint: a counter-clockwise ring shows its outside when c < 0 */ }
      double a0 = atan2(ax, ay), a1 = atan2(bx, by), d = a1 - a0; if (d > PI) d -= 2 * PI; if (d < -PI) d += 2 * PI; if (d < 0) { a0 += d; d = -d; }
      double k0 = (a0 - az0) / da; double per = 2 * PI / da; k0 -= per * floor(k0 / per); int s = (int)ceil(k0), m = (int)floor(k0 + d / da);
      for (int k = s; k <= m; k++) {
        int q = k; if (full) q %= nA; else { q = k % (int)(per + 0.5); if (q >= nA) continue; }
        double az = az0 + q * da, dx = sin(az), dy = cos(az), den = dx * ey - dy * ex; if (fabs(den) < 1e-9) continue;
        double t = c / den; if (t < 1.5) continue; float v = (float)(h / t); if (v > o[q]) o[q] = v;
      }
    }
  }
}

/* type 0 perspective, 1 fisheye, 2 spherical; direction (world) -> pixel */
static int proj(int type, const double *R, const double *cp, int w, int h, double vx, double vy, double vz, double *px, double *py) {
  double x = R[0] * vx + R[1] * vy + R[2] * vz, y = R[3] * vx + R[4] * vy + R[5] * vz, z = R[6] * vx + R[7] * vy + R[8] * vz; int s = w > h ? w : h;
  if (type == 2) { *px = (atan2(x, z) / (2 * PI) + 0.5) * w; *py = (0.5 - atan2(-y, hypot(x, z)) / PI) * h; }
  else {
    if (z < 0.12) return 0; double f = cp[0], k1 = cp[1], k2 = cp[2], xn, yn;
    if (type == 1) { double r = hypot(x, y), th = atan2(r, z); if (th > 1.2) return 0; double t2 = th * th, sc = r > 1e-9 ? th * (1 + k1 * t2 + k2 * t2 * t2) / r * f : 0; xn = x * sc; yn = y * sc; }
    else { double a = x / z, b = y / z, r2 = a * a + b * b; if (r2 > 1.6 || 1 + 3 * k1 * r2 + 5 * k2 * r2 * r2 < 0.15) return 0; double dd = f * (1 + k1 * r2 + k2 * r2 * r2); xn = a * dd; yn = b * dd; }
    *px = w * 0.5 + xn * s; *py = h * 0.5 + yn * s;
  }
  return *px >= 1 && *px < w - 1 && *py >= 1 && *py < h - 1;
}

/* sky: label map of segments.py (4 sky, 1 house, 5 sign on a house; anything else stands in front and has no say). el: tangents (nA).
   Returns the score, *votes = azimuths with an opinion: above the roof line sky counts for and house against, below it the other way round. */
double score(int type, const double *R, const double *cp, const unsigned char *sky, int w, int h, const float *el, double az0, double da, int nA, int *votes) {
  static const double UP[5] = {0.8, 2.0, 4.0, 7.0, 11.0}; double S = 0, W = 0; int n = 0;
  for (int k = 0; k < nA; k++) {
    double az = az0 + k * da, sa = sin(az), ca = cos(az), e0 = atan(el[k]), wt = e0 > 0.0436 ? 1.0 : 0.35, up = 0, dn = 0; int cu = 0, cd = 0;
    for (int j = 0; j < 5; j++) for (int sg = 1; sg >= -1; sg -= 2) {
      double e = e0 + sg * UP[j] * PI / 180, px, py; if (sg < 0 && e < 0.01) continue; if (e > 1.53) continue;
      double ce = cos(e); if (!proj(type, R, cp, w, h, ce * sa, ce * ca, sin(e), &px, &py)) continue;
      int v = sky[(int)py * w + (int)px], S4 = v == 4, HS = v == 1 || v == 5; if (!S4 && !HS) continue;
      if (sg > 0) { cu++; up += S4 ? 1.0 : -0.5; } else { cd++; dn += S4 ? -1.6 : 0.35; }
    }
    if (cu + cd < 2) continue;
    double v = (cu ? up / cu : 0) + (cd ? dn / cd : 0); S += wt * v; W += wt; n++;
  }
  *votes = n; return n < 6 ? -1 : S / W;
}

/* many poses at once: for every position i (row of L) and heading j, R0 turned clockwise by hs[j] degrees */
void sweep(int type, const double *R0, const double *cp, const unsigned char *sky, int w, int h, const float *L, int nP, const double *hs, int nH, double az0, double da, int nA, double *out, int *votes) {
  for (int j = 0; j < nH; j++) {
    double t = hs[j] * PI / 180, c = cos(t), s = sin(t), R[9];
    for (int r = 0; r < 3; r++) { double a = R0[3 * r], b = R0[3 * r + 1]; R[3 * r] = a * c + b * s; R[3 * r + 1] = -a * s + b * c; R[3 * r + 2] = R0[3 * r + 2]; }
    for (int i = 0; i < nP; i++) out[i * nH + j] = score(type, R, cp, sky, w, h, L + (size_t)i * nA, az0, da, nA, votes + i * nH + j);
  }
}
