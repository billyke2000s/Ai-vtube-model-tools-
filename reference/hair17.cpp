#include "bake.cpp"
// Local coordinates of this haircut in display millimetres. Check transverse
// slices on BOTH sides of the valley before moving these boundaries.
float lock17(V p) {
  float x = -p.x, y = p.y, z = p.z;
  float floor = 51.8f + .422f * clamp(y - 1440.f, 0.f, 32.f) + .19f * clamp(y - 1472.f, 0.f, 31.f);
  // Distance between the cheek and the innermost lock shrinks at the temple.
  floor += max(0.f, 43.f - z) * .36f;
  floor = min(floor, 67.4f + .15f * clamp(y - 1472.f, 0.f, 31.f));
  floor += .095f * clamp(y - 1484.f, 0.f, 44.f) + 1.2f * step(1504, 1526, y);
  float t = step(floor - .50f, floor + .85f, x);
  t *= step(1420, 1434, y) * step(1531, 1523, y) * step(5, 20, z) * step(62, 55, z) * step(91, 83, x);
  // The lower cheek gap also exposes the inside of the far hair shell.
  float back = step(88, 94, x) * step(124, 111, x) * step(-96, -79, z) * step(-44, -54, z) *
               step(1403, 1431, y) * step(1498, 1480, y);
  return max(t, back);
}
V restore17(V p, V n, V old) {
  float mask = lock17(p);
  // Preserve original dark fibres. Ease in a dark, cool glint along the local tangent.
  float spill = step(23, 59, old.x) * step(-7, 8, old.x - old.z);
  if (p.z < 0)
    spill = step(25, 56, old.x) * step(-3, 3, old.x - old.z);
  float u = p.x + .235f * (p.y - 1471.f) + .021f * p.z + .49f * sinf(p.y * .13f);
  float streak = 1.4f * sinf(2.4f * u) + 1.9f * sinf(.92f * u + .2f) + .67f * sinf(5.7f * u);
  float shine = powf(sat(dot(n, V{.75f, .13f, .62f})), 5);
  float h = 13.3f + streak + 6.5f * shine + 1.55f * sinf(p.y * .09f);
  return mix(old, V{h, h - .2f, h + 3.f}, mask * spill);
}
extern "C" void repair17(int w, int h, int count, Face *fs, float *uv, Sv *vs, unsigned char *out) {
  vector<int> done(w * h), changed(w * h);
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
        unsigned char *pix = out + (y * w + x) * 3;
        V old = {(float)pix[0], (float)pix[1], (float)pix[2]};
        V color = restore17(a.p * l + b.p * u + c.p * v, unit(a.n * l + b.n * u + c.n * v), old);
        if (norm2(color - old) > .25f)
          changed[y * w + x] = 1;
        for (int j = 0; j < 3; j++)
          out[(y * w + x) * 3 + j] = clamp(color[j] + .5f, 0.f, 255.f);
        done[y * w + x] = 1;
      }
  }
  // A mobile UV triangle may cover no pixel centre. Seed its bilinear
  // footprint in the gutter before dilation, never another island's interior.
  for (int i = 0; i < count; i++) {
    Face g = fs[i];
    Sv a = vs[g.a], b = vs[g.b], c = vs[g.c];
    V mid = (a.p + b.p + c.p) * (1.f / 3.f);
    if (lock17(mid) < .97f)
      continue;
    float *A = uv + g.a * 2, *B = uv + g.b * 2, *C = uv + g.c * 2;
    float area = fabsf((A[0] - B[0]) * (A[1] - C[1]) - (A[1] - B[1]) * (A[0] - C[0])) * w * h;
    if (area >= 9.f)
      continue;
    for (float *uv0 : {A, B, C}) {
      int x0 = floor(uv0[0] * w - .5f), y0 = floor(uv0[1] * h - .5f);
      for (int y = y0; y <= y0 + 1; y++)
        for (int x = x0; x <= x0 + 1; x++) {
          if (x < 0 || x >= w || y < 0 || y >= h || done[y * w + x])
            continue;
          auto pix = out + (y * w + x) * 3;
          V old = {(float)pix[0], (float)pix[1], (float)pix[2]};
          V color = restore17(mid, unit(a.n + b.n + c.n), old);
          if (norm2(color - old) < 1.f)
            continue;
          for (int j = 0; j < 3; j++)
            pix[j] = clamp(color[j] + .5f, 0.f, 255.f);
          changed[y * w + x] = done[y * w + x] = 1;
        }
    }
  }
  // Copy only the texel border of each chart in the modified region
  for (int z = 1; z <= 6; z++)
    for (int y = 0; y < h; y++)
      for (int x = 0; x < w; x++) {
        int i = y * w + x;
        if (done[i])
          continue;
        V p = {};
        int n = 0;
        bool touched = false;
        for (int j : {i - w, i + w, x > 0 ? i - 1 : i, x < w - 1 ? i + 1 : i})
          if (j >= 0 && j < w * h && done[j] && done[j] <= z) {
            n++;
            touched |= changed[j];
            for (int k = 0; k < 3; k++)
              p[k] += out[j * 3 + k];
          }
        if (n) {
          if (touched)
            for (int k = 0; k < 3; k++)
              out[i * 3 + k] = p[k] / n;
          changed[i] = touched;
          done[i] = z + 1;
        }
      }
}
