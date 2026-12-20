#include <cmath>
#include <algorithm>
#include <cstdint>
using namespace std;
// rasterise projected vertices in pixel space, positive depth towards viewer
extern "C" void draw(int w, int h, float *out, float *v, int *f, int nt, unsigned char *tex, int tw,
                     int th, float cutoff, int cull, int id) {
  for (int i = 0; i < nt; i++, f += 3) {
    float *a = v + f[0] * 8, *b = v + f[1] * 8, *c = v + f[2] * 8;
    float bx = b[0] - a[0], by = b[1] - a[1], cx = c[0] - a[0], cy = c[1] - a[1], d = bx * cy - by * cx;
    if (abs(d) < 1e-8f || (cull && d > 0))
      continue;
    int x0 = max(0, (int)ceil(min({a[0], b[0], c[0]}))),
        x1 = min(w - 1, (int)floor(max({a[0], b[0], c[0]})));
    int y0 = max(0, (int)ceil(min({a[1], b[1], c[1]}))),
        y1 = min(h - 1, (int)floor(max({a[1], b[1], c[1]})));
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        float u = ((x - a[0]) * cy - (y - a[1]) * cx) / d, r = ((y - a[1]) * bx - (x - a[0]) * by) / d,
              l = 1 - u - r;
        if (min({u, r, l}) < -.00001f)
          continue;
        auto p = [&](int j) { return a[j] * l + b[j] * u + c[j] * r; };
        float z = p(2), *o = out + (y * w + x) * 10;
        if (z < o[0])
          continue;
        float s = p(6) * tw - .5f, t = p(7) * th - .5f;
        int sx = floor(s), ty = floor(t);
        s -= sx;
        t -= ty;
        int x2 = (sx % tw + tw) % tw, y2 = (ty % th + th) % th, x3 = (x2 + 1) % tw, y3 = (y2 + 1) % th;
        auto col = [&](int k) {
          return ((1 - s) * tex[(y2 * tw + x2) * 4 + k] + s * tex[(y2 * tw + x3) * 4 + k]) * (1 - t) +
                 ((1 - s) * tex[(y3 * tw + x2) * 4 + k] + s * tex[(y3 * tw + x3) * 4 + k]) * t;
        };
        if (cutoff > 0 && col(3) < cutoff)
          continue;
        o[0] = z;
        for (int j = 0; j < 3; j++) {
          o[1 + j] = col(j);
          o[4 + j] = p(3 + j) * (d < 0 ? 1 : -1);
        }
        o[7] = id;
        o[8] = i;
        o[9] = d;
      }
  }
}
extern "C" void studio(int w, int h, int ss, float *out, unsigned char *pix) {
  for (int y = 0; y < h; y++)
    for (int x = 0; x < w; x++) {
      float dx = (x - .47f * w) / w, dy = (y - .38f * h) / h;
      float glow = expf(-3.f * (dx * dx + dy * dy));
      float bg[3] = {25 + 69 * glow, 23 + 62 * glow, 35 + 78 * glow};
      float rgb[3] = {};
      for (int b = 0; b < ss; b++)
        for (int a = 0; a < ss; a++) {
          float *p = out + 10 * ((ss * y + b) * w * ss + ss * x + a);
          if (p[7] < 0) {
            for (int k = 0; k < 3; k++)
              rgb[k] += bg[k];
            continue;
          }
          float nx = p[4], ny = p[5], nz = p[6];
          float l = clamp(.5f * nx + .61f * ny + .64f * nz, -1.f, 1.f);
          float edge = clamp(.8f * nx + .3f * ny - .35f * nz, 0.f, 1.f),
                refl = clamp(-.85f * nx + .4f * ny - .4f * nz, 0.f, 1.f);
          float key = .83f + .18f * max(0.f, l) + .043f * ny + .037f * nz;
          if (p[7] == 5 || p[7] == 6)
            key = .985f;
          float rim = powf(edge, 4) * .97f + powf(refl, 5) * .85f;
          rgb[0] += key * p[1] + rim * 34;
          rgb[1] += key * p[2] + rim * 31;
          rgb[2] += key * p[3] + rim * 48;
        }
      for (int k = 0; k < 3; k++)
        pix[(y * w + x) * 3 + k] = clamp(rgb[k] / (ss * ss) + .5f, 0.f, 255.f);
    }
}
