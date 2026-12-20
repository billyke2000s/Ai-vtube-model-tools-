#include <cmath>
#include <algorithm>
#include <vector>
#include <cstdint>
using namespace std;
struct V {
  float x, y, z;
  float &operator[](int i) { return (&x)[i]; }
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float f) const { return {x * f, y * f, z * f}; }
  V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
};
float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
float norm2(V a) { return dot(a, a); }
V unit(V a) { return a * (1.f / sqrtf(max(1.e-12f, norm2(a)))); }
V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
float sat(float x) { return clamp(x, 0.f, 1.f); }
float smooth(float x) {
  x = sat(x);
  return x * x * (3 - 2 * x);
}
float gauss(float x) { return expf(-x * x); }
float step(float a, float b, float x) { return smooth((x - a) / (b - a)); }
V mix(V a, V b, float t) { return a + (b - a) * t; }
struct Attr {
  V p, n, T;
  float w, s, t;
};
struct Face {
  int a, b, c;
};
struct N {
  V lo, hi;
  int l, r, start, end;
};
vector<N> ns;
vector<int> id;
vector<V> ct;
Attr *t;
Face *f;
unsigned char *diff, *bump;
int build(int a, int b) {
  int i = ns.size();
  ns.push_back({});
  N n = {};
  n.lo = {1e8, 1e8, 1e8};
  n.hi = n.lo * -1;
  for (int j = a; j < b; j++) {
    Face g = f[id[j]];
    for (int k : {g.a, g.b, g.c})
      for (int u = 0; u < 3; u++) {
        n.lo[u] = min(n.lo[u], t[k].p[u]);
        n.hi[u] = max(n.hi[u], t[k].p[u]);
      }
  }
  if (b - a <= 6) {
    n.start = a;
    n.end = b;
  } else {
    V d = n.hi - n.lo;
    int u = d.x > d.y ? 0 : 1;
    u = d.z > d[u] ? 2 : u;
    int m = (a + b) / 2;
    nth_element(id.begin() + a, id.begin() + m, id.begin() + b,
                [u](int j, int k) { return ct[j][u] < ct[k][u]; });
    n.l = build(a, m);
    n.r = build(m, b);
  }
  ns[i] = n;
  return i;
}
float db(int i, V p) {
  N &n = ns[i];
  float v = 0;
  for (int k = 0; k < 3; k++) {
    float d = max(max(p[k] - n.hi[k], n.lo[k] - p[k]), 0.f);
    v += d * d;
  }
  return v;
}
V bary(V a, V b, V c, V p) {
  V u = b - a, v = c - a, w = p - a;
  float ua = dot(u, w), va = dot(v, w);
  if (ua <= 0 && va <= 0)
    return {1, 0, 0};
  V q = p - b;
  float ub = dot(u, q), vb = dot(v, q);
  if (ub >= 0 && vb <= ub)
    return {0, 1, 0};
  float h = ua * vb - ub * va;
  if (h <= 0 && ua >= 0 && ub <= 0) {
    float m = ua / max(1e-12f, ua - ub);
    return {1 - m, m, 0};
  }
  V r = p - c;
  float uc = dot(u, r), vc = dot(v, r);
  if (vc >= 0 && uc <= vc)
    return {0, 0, 1};
  float j = uc * va - ua * vc;
  if (j <= 0 && va >= 0 && vc <= 0) {
    float m = va / max(1e-12f, va - vc);
    return {1 - m, 0, m};
  }
  float k = ub * vc - uc * vb;
  if (k <= 0 && (vb - ub) >= 0 && (uc - vc) >= 0) {
    float m = (vb - ub) / max(1e-12f, vb - ub + uc - vc);
    return {0, 1 - m, m};
  }
  return V{k, j, h} * (1.f / max(k + j + h, 1.e-12f));
}
struct Best {
  float ds = 1e16;
  V w;
  int i = -1;
};
void query(int i, V p, Best &res) {
  N &n = ns[i];
  if (n.l) {
    float a = db(n.l, p), b = db(n.r, p);
    int j = n.l, k = n.r;
    if (a > b) {
      swap(a, b);
      swap(j, k);
    }
    if (a < res.ds)
      query(j, p, res);
    if (b < res.ds)
      query(k, p, res);
    return;
  }
  for (int j = n.start; j < n.end; j++) {
    Face g = f[id[j]];
    V a = t[g.a].p, b = t[g.b].p, c = t[g.c].p, w = bary(a, b, c, p);
    float d = norm2(a * w.x + b * w.y + c * w.z - p);
    if (d < res.ds)
      res = {d, w, id[j]};
  }
}
extern "C" void init(Attr *a, Face *faces, int count, unsigned char *col, unsigned char *normal) {
  t = a;
  f = faces;
  diff = col;
  bump = normal;
  ns.clear();
  id.resize(count);
  ct.resize(count);
  for (int i = 0; i < count; i++) {
    id[i] = i;
    ct[i] = (t[f[i].a].p + t[f[i].b].p + t[f[i].c].p) * .333333f;
  }
  build(0, count);
}
V sample(unsigned char *img, float u, float v) {
  u = u * 2048 - .5;
  v = v * 2048 - .5;
  int i = floorf(u), j = floorf(v);
  u -= i;
  v -= j;
  auto pix = [&](int i, int j) {
    auto p = img + 4 * ((i & 2047) + 2048 * (j & 2047));
    return V{(float)p[0], (float)p[1], (float)p[2]};
  };
  return mix(mix(pix(i, j), pix(i + 1, j), u), mix(pix(i, j + 1), pix(i + 1, j + 1), u), v);
}
unsigned char *facepaint;
int fw, fh;
extern "C" void paint(unsigned char *a, int w, int h) {
  facepaint = a;
  fw = w;
  fh = h;
}
V shade(V p, V n, float isHair, int mode, float ao) {
  float x = p.x, y = p.y, z = p.z, ax = fabsf(x + 6);
  V c, bn = n;
  if (mode == 2)
    c = {254, 191, 179};
  else {
    Best res;
    query(0, p, res);
    auto a = f[res.i];
    auto q = t[a.a], r = t[a.b], s = t[a.c];
    V w = res.w;
    float u = q.s * w.x + r.s * w.y + s.s * w.z, v = q.t * w.x + r.t * w.y + s.t * w.z;
    c = sample(diff, u, v);
    V b = sample(bump, u, v) * (1 / 127.5f) - V{1, 1, 1};
    V N = unit(q.n * w.x + r.n * w.y + s.n * w.z), T = unit(q.T * w.x + r.T * w.y + s.T * w.z);
    bn = unit(T * b.x + cross(N, T) * (q.w * b.y) + N * b.z);
  }
  bool hair =
      isHair > .5f ||
      (y > 1440 && ((z < -101) || (y > 1490 && z < -60 && ax < 81 && c.x < 90) ||
                    (y > 1467 && ax > 101 && c.x < 88) || (z < 72 && y > 1550 && c.x < 65 && ax > 49) ||
                    (x < -75 && y > 1470 && c.x < 80) || (y > 1603 && c.x < 80)));
  if (x > 65 && x < 102 && y > 1506 && y < 1572 && z < -8 && z > -58 && c.x > 85)
    hair = false;
  if (x < -77 && y > 1508 && y < 1562 && z > 46)
    hair = true;
  if (x < -71 && z > 42 && y > 1450 && y < 1520)
    hair = true;
  if (x < -61 && z > 45 && y > 1450 && y < 1472)
    hair = true;
  if (x < -70 && y > 1525 && y < 1614 && z > 51)
    hair = true;
  if (y > 1502 && y < 1516 && x > 84 && z < -38 && z > -60)
    hair = true;
  if (x > 61 && x < 88 && y > 1450 && y < 1506 && z < -23 && c.x < 176)
    hair = true;
  if (hair) {
    float lobe = max(0.f, .85f * bn.y + .3f * bn.z - .36f * bn.x);
    float stripe = gauss((bn.y - .55f) * 6) + .52f * gauss((bn.y + .08f) * 11);
    float a =
        powf(sat(lobe), 10) * 48 + stripe * (8 + 24 * sat(bn.z + .3f)) + .5f * max(0.f, 15.f * bn.y);
    float strand =
        0.5f + 0.5f * cosf(.82f * p.x + 1.45f * p.z + .26f * p.y + 4 * sin(.07f * p.y + .07f * p.x));
    float arc = gauss((p.y - 1580 + 25 * bn.x * bn.x - 12 * sin(p.x * .026f)) / 20);
    float g = 7 + min(8.f, c.x * .43f) + 1.3f * a + arc * (4 + 9 * strand) * sat(.75f * bn.y + .5f) +
              1.6 * strand;
    return V{.95f * g, .955f * g, g * 1.02f + 1.5f} * (.65f + .35f * ao);
  }
  if (x < 155 && x > -159 && z > 80 && y > 1226 && y < 1272 && fabsf(x) < 15 && c.x < 84 && y > 1250)
    c = {208, 141, 132};
  if (y > 1321 && y < 1456 && ax < 158 && mode != 2) {
    float collar = 76 - .52f * (y - 1340) - step(-17, -92, z) * 60;
    collar += step(1394, 1416, y) * 7;
    float k = 1 - step(collar - 1.3f, collar + 1.3f, fabsf(x + 1));
    k = max(k, step(1412, 1429, y) * step(54, 36, ax));
    V plain = mix({27, 26, 29}, {253, 194, 182}, k);
    float amount = step(1321, 1346, y) * step(1440, 1429, y) * step(180, 138, ax);
    c = mix(c, plain, amount);
  }
  // subdued occlusion and modelling, preserving the original face paint
  float lit = .94f + .05f * n.y + .054f * n.z - .029f * n.x;
  if (y > 1430) {
    if (z > 0 && y < 1510 && x > -68 && c.x < 115 && y < 1453)
      c = {221, 161, 151};
    lit = .951f + .047f * n.y + .037f * n.z - .014f * n.x;
    if (z > -28)
      lit -= .078f * sat(-n.y) * step(1510, 1465, y);
  }
  if (mode == 2)
    lit = .954 + .025 * n.y + .034 * n.z;
  if (c.x < 48 && y < 1400)
    lit += .25f * sat(dot(bn, V{-.38f, .66f, .65f}));
  c = c * (lit * (.72f + .28f * ao));
  if (y > 1430 && y < 1570 && z > 16 && x > -88 && x < 71 && mode == 1) {
    float weight = step(1430, 1440, y) * step(1570, 1556, y) * step(16, 37, z) * step(-81, -73, x) *
                   step(66, 53, x);
    int px = (x + 89) * fw / 160, py = (1570 - y) * fh / 140;
    auto u = facepaint + 3 * (py * fw + px);
    V fc = {(float)u[0], (float)u[1], (float)u[2]};
    c = mix(c, fc, weight);
  }
  if (y > 1431 && y < 1489 && x < -40 && x > -74 && z > 5 && z < 59 && isHair < .1) {
    float v = step(1489, 1460, y) * step(1431, 1440, y) * step(-40, -49, x) * step(-74, -65, x);
    c = mix(c, {219, 154, 143}, v * .47f);
    if (c.x < 187)
      c = mix(c, {215, 151, 142}, step(-74, -67, x) * step(-40, -44, x));
  }
  if (y > 1434 && y < 1476 && x < -38 && x > -72 && z > 6 && z < 45 && isHair < .5) {
    c = mix(c, {218, 154, 144},
            step(-38, -46, x) * step(-72, -65, x) * step(1476, 1458, y) * step(1434, 1443, y));
  }
  if (x < -60 && x > -71 && y > 1451 && y < 1512 && z > 40 && c.x < 153)
    c = {203, 137, 124};
  if (y > 1493 && y < 1515 && z < -33 && x > 80 && x < 92 && y < 1508 + (x - 80) * .55)
    c = {18, 16, 22};
  if (mode == 0 && y > 950 && y < 1150 && ax > 205 && c.x < 130)
    c = {220, 164, 150};
  if (mode == 0 && y > 1275 && y < 1408 && ax > 142 && c.x > 80)
    c = {29, 28, 29};
  if (y > 1424 && y < 1458 && ax < 49 && z < -12 && z > -79)
    c = mix(c, {232, 175, 163}, .78f * step(1424, 1434, y) * step(1458, 1446, y));
  if (y > 1508 && y < 1554 && x < -70 && x > -78 && z > 37 && z < 51 && c.z > 115 && c.z > .83 * c.x)
    c = {31, 15, 26};
  if (x > 60 && x < 100 && y > 1510 && y < 1572 && z < -15 && z > -55 && c.x > 98)
    c = c * (.82f + .19f * sat(n.x * .55f + n.z * .69f) + .09f * sat(n.y));

  if (x > 65 && x < 90 && y > 1505 && y < 1520 && z < -24 && z > -47 && c.x < 158)
    c = mix(c, {211, 139, 128}, step(1505, 1510, y) * step(1520, 1517, y));
  return c;
}
struct Sv {
  V p, n;
  float m, ao;
};
extern "C" void bake(int count, Sv *pts, unsigned char *out, int mode) {
#pragma omp parallel for schedule(dynamic, 128) num_threads(7)
  for (int i = 0; i < count; i++) {
    Sv &p = pts[i];
    V c = shade(p.p, unit(p.n), p.m, mode, p.ao);
    for (int j = 0; j < 3; j++)
      out[i * 3 + j] = clamp(c[j] + .5f, 0.f, 255.f);
  }
}
extern "C" void raster(int w, int h, int count, Face *fs, float *uv, Sv *vs, unsigned char *out,
                       int mode) {
  vector<int> done(w * h);
#pragma omp parallel for schedule(dynamic, 12) num_threads(7)
  for (int i = 0; i < count; i++) {
    Face g = fs[i];
    float *A = uv + g.a * 2, *B = uv + g.b * 2, *C = uv + g.c * 2;
    float ax = A[0] * w - .5f, ay = A[1] * h - .5f, bx = B[0] * w - .5f, by = B[1] * h - .5f,
          cx = C[0] * w - .5f, cy = C[1] * h - .5f;
    int x0 = max(0, (int)ceil(min({ax, bx, cx}))), x1 = min(w - 1, (int)floor(max({ax, bx, cx})));
    int y0 = max(0, (int)ceil(min({ay, by, cy}))), y1 = min(h - 1, (int)floor(max({ay, by, cy})));
    bx -= ax;
    by -= ay;
    cx -= ax;
    cy -= ay;
    float det = bx * cy - by * cx;
    if (fabsf(det) < 1e-8)
      continue;
    Sv a = vs[g.a], b = vs[g.b], c = vs[g.c];
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        float u = ((x - ax) * cy - (y - ay) * cx) / det, v = ((y - ay) * bx - (x - ax) * by) / det,
              l = 1 - u - v;
        if (min({u, v, l}) < -.00001f)
          continue;
        V color = shade(a.p * l + b.p * u + c.p * v, unit(a.n * l + b.n * u + c.n * v),
                        a.m * l + b.m * u + c.m * v, mode, a.ao * l + b.ao * u + c.ao * v);
        for (int j = 0; j < 3; j++)
          out[(y * w + x) * 3 + j] = clamp(color[j] + .5f, 0.f, 255.f);
        done[y * w + x] = 1;
      }
  }
  for (int z = 1; z <= 10; z++)
    for (int y = 0; y < h; y++)
      for (int x = 0; x < w; x++) {
        int i = y * w + x;
        if (done[i])
          continue;
        V p = {};
        int n = 0;
        for (int j : {i - w, i + w, x > 0 ? i - 1 : i, x < w - 1 ? i + 1 : i})
          if (j >= 0 && j < w * h && done[j] && done[j] <= z) {
            n++;
            for (int k = 0; k < 3; k++)
              p[k] += out[j * 3 + k];
          }
        if (n) {
          for (int k = 0; k < 3; k++)
            out[i * 3 + k] = p[k] / n;
          done[i] = z + 1;
        }
      }
}
float spot(float x, float y, float a, float b, float r, float edge) {
  return 1 - step(r - edge, r + edge, hypotf(x - a, y - b));
}
extern "C" void eyes(int w, unsigned char *out) {
  for (int iy = 0; iy < w; iy++)
    for (int ix = 0; ix < w; ix++) {
      float x = 76 * ((ix + .5f) / w - .5f), y = 76 * (.5f - (iy + .5f) / w) - 1.5f;
      float r = hypotf(x, y), a = atan2f(y, x);
      float f = (1 - sat((y + 2) / 12)) * .8f;
      V c = mix({238, 230, 240}, {255, 251, 251}, .85f * gauss((y + 4) / 11));
      float sheen = .5 + .14 * sin(62 * a) + .1 * cos(37 * a + sin(24 * a)) + .07 * sin(101 * a);
      V iris = mix({58, 16, 80}, {220, 111, 233}, sat(.47f - .073f * y + sheen * .23f));
      iris = iris + V{64, 65, 55} * (gauss((r - 7) / 1.39) * sat(-y * .16f) * sheen * 1.9f);
      iris = mix(iris, {30, 9, 39}, step(7.65, 9.35, r));
      iris = mix(iris, {18, 8, 29}, spot(x, y, 0, 1, 5.0, .68));
      iris = iris + V{54, 35, 80} * (.23 * gauss((y - 2.8f) / 1.8f));
      iris = mix(iris, {255, 248, 255}, spot(x, y, 3.7, 3, 2.46, .38));
      iris = mix(iris, {255, 245, 255}, spot(x, y, 5.7, 1.62, 1.05, .2));
      iris = mix(iris, {255, 214, 255}, .94 * spot(x, y, -4.36, -4.76, 1.14, .24));
      iris = mix(iris, {255, 231, 255}, .76 * spot(x, y, -2.65, -5.71, .5, .2));
      c = mix(c, iris, 1 - step(9.65, 10.37, r));
      for (int j = 0; j < 3; j++)
        out[(iy * w + ix) * 3 + j] = clamp(c[j], 0.f, 255.f);
    }
}
extern "C" void portrait(int w, int h, float *src, float *curve, unsigned char *out) {
  for (int j = 0; j < h; j++)
    for (int i = 0; i < w; i++) {
      int k = j * w + i;
      float x = (i + .5f) / w * 160 - 89, y = 1570 - (j + .5f) / h * 140;
      V c = {src[k * 10 + 1], src[k * 10 + 2], src[k * 10 + 3]};
      V n = {src[k * 10 + 4], src[k * 10 + 5], src[k * 10 + 6]};
      float lit =
          .951f + .047f * n.y + .037f * n.z - .014f * n.x - .078f * sat(-n.y) * step(1510, 1465, y);
      if (y > 1511) {
        bool left = x < -20;
        float u = left ? (-41 - x) / 29.6f : x / 39.3f;
        float up = curve[2 * i], low = curve[2 * i + 1];
        float dy = y > up ? y - up : (y < low ? low - y : 0);
        float dx = max({0.f, -u, u - 1}) * (left ? 29.6 : 39.3);
        float d = hypotf(dx, dy);
        float outer = step(.2, .95, u);
        float eyemax = mix(V{1.7, 0, 0}, V{5.4, 0, 0}, outer).x;
        float upper = step((up + low) * .5 - 1, (up + low) * .5 + 1, y);
        float line = 1.45 + (eyemax - 1.45) * upper + .48 * gauss((u - .43) / .27);
        float width = (1.3 + outer * 1.9) * upper + 1.27;
        V shadow = mix({17, 8, 18}, {83, 38, 40}, step(line, line + width, d));
        float blend = 1 - step(line + .1, line + width, d);
        if (left && x < -69 && x > -78 && y > 1525 && y < 1547 && c.z > c.x * .84)
          c = shadow;
        c = mix(c, shadow, blend);
        if (left && x < -70 && x > -78 && y > 1525 && y < 1548)
          c = mix(c, V{23, 12, 21}, step(1525, 1532, y) * step(1548, 1543, y));
      }
      if (y < 1478 && x > -46 && x < 5) {
        float u = (x + 21) / 22.6f, a = fabsf(u), center = 1461.65f + .93f * a * a + .18f * u;
        float up = 1462.4 + 3.56 * gauss(a / .6) + 2.53 * gauss((a - .32) / .21);
        float low = 1462.55 - 10.1 * max(0.f, 1 - a * a);
        float d = max({(a - 1) * 20, y - up, low - y});
        V lip = mix({31, 6, 11}, {69, 18, 29}, .81 * gauss((y - center + 4) / 3.6));
        lip = lip + V{28, 19, 22} * (gauss((y - center + 5) / .9) * gauss((u + .14) / .36) *
                                     (.65 + .3 * sin(4 * x)));
        c = mix(c, lip, 1 - step(-.6, 1.2, d));
      }
      if (x < -68 && x > -77 && y > 1522 && y < 1551 && c.z > 125 && c.z > c.x * .84)
        c = {28, 12, 19};
      if (x > -40 && x < -4 && y > 1480 && y < 1508 && c.x < 132)
        c = {157, 85, 78};
      c = c * lit;
      for (int a = 0; a < 3; a++)
        out[k * 3 + a] = clamp(c[a] + .5f, 0.f, 255.f);
    }
}
