#include "bake.cpp"
extern "C" void palette16(int w, int h, int rows, unsigned char *pixels) {
  V colors[][5] = {{{135, 74, 72}, {186, 109, 103}, {216, 139, 129}, {233, 163, 148}, {255, 201, 182}},
                   {{22, 19, 32}, {64, 61, 82}, {140, 143, 162}, {207, 218, 236}, {255, 255, 255}},
                   {{6, 4, 14}, {19, 15, 29}, {37, 32, 49}, {78, 75, 96}, {162, 170, 190}},
                   {{15, 5, 32}, {56, 19, 85}, {114, 40, 166}, {185, 95, 235}, {243, 196, 255}},
                   {{20, 6, 36}, {54, 15, 92}, {117, 45, 186}, {197, 119, 248}, {248, 224, 255}},
                   {{11, 6, 22}, {31, 14, 43}, {66, 28, 83}, {98, 53, 119}, {149, 94, 169}},
                   {{6, 5, 9}, {14, 13, 21}, {29, 27, 39}, {48, 46, 59}, {94, 87, 99}},
                   {{42, 16, 65}, {87, 51, 151}, {143, 103, 228}, {219, 174, 255}, {255, 250, 255}}};
  for (int j = 0; j < h; j++)
    for (int i = 0; i < w; i++) {
      int r = j * rows / h;
      float y = (i + .5f) / w * 4;
      int k = std::min(3, int(y));
      auto v = mix(colors[r][k], colors[r][k + 1], y - k);
      for (int a = 0; a < 3; a++)
        pixels[(w * j + i) * 3 + a] = clamp(v[a] + .5f, 0.f, 255.f);
    }
}
V skin16(V p, V n, V old, float b, float ao) {
  float s = p.x, y = p.y, d = p.z;
  if (s > -30 && s < 2 && y > -24 && y < 33 && d > -25 && d < 17) {
    float q = step(-28, -19, s) * step(1, -6, s) * step(-22, -8, y) * step(31, 11, y) *
              step(-25, -15, d) * step(17, 8, d) * step(121, 178, old.x);
    float blush = step(-22, -8, s);
    V tint = mix({221, 153, 145}, {210, 143, 135}, blush) + V{5, 4, 3} * step(-5, 17, y) -
             V{7, 2, 1} * step(-6, -14, y);
    old = mix(old, tint, q);
  }
  if (s < -20 || s > 44 || y < -24 || y > 72 || d < -38 || d > 31)
    return old;
  float lift =
      step(-18, -4, y) * step(67, 56, y) * step(-33, -16, d) * step(27, 16, d) * step(44, 38, s);
  float x0 = -1.f - 7 * step(30, 46, y) + 2.5 * step(9, -3, y);
  float k = lift * step(x0 - 2, x0 + 2, s);
  k = max(k, lift * step(37, 42, y) * step(-17, -9, s));
  float silk = 13.f + 3.2f * cosf(.45f * s + .11f * y) + .65f * sinf(s * 2.46f + y * .17f) +
               .9f * cosf(4.1f * s + 1.4f * cosf(y * .192f));
  V hair{silk, silk - .2f, silk + 2.0f};
  k *= step(7.f, 29.f, old.x);
  // Fade away remnant skin on the backing behind the ear.
  return mix(old, hair, k);
}
extern "C" void background16(int w, int h, int count, Face *fs, float *uv, Sv *vs, unsigned char *out) {
  vector<int> done(w * h);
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
        V color = skin16(a.p * l + b.p * u + c.p * v, unit(a.n * l + b.n * u + c.n * v), old,
                         a.m * l + b.m * u + c.m * v, a.ao * l + b.ao * u + c.ao * v);
        for (int j = 0; j < 3; j++)
          out[(y * w + x) * 3 + j] = clamp(color[j] + .5f, 0.f, 255.f);
        done[y * w + x] = 1;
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
