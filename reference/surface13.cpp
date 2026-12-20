#include "bake.cpp"
// Enamel colour space. Separate contact, crown and inner-arch occlusion masks.
extern "C" void enamel(int w, int h, unsigned char *data) {
  for (int j = 0; j < h; j++)
    for (int i = 0; i < w; i++) {
      int row = 2 * j / h, column = 8 * i / w;
      float a = clamp((float)((i + .5) * 8. / w - column - .5) / .42f, -1.f, 1.f);
      float v = clamp((float)((j + .5) * 2. / h - row - .08) / .84f, 0.f, 1.f);
      float left = column < 4 ? -1 : 1;
      int r = column < 4 ? 3 - column : column - 4;
      float u = a * left;
      float progress = (u + 1) * .5 + r;
      float recess = step(.55, 4.39, progress);
      float contact = step(.61, 1.01, fabs(a));
      float scatter = gauss((v - .116) / .091);
      float shade = (1 - .106f * contact - .032f * a * a) *
                    (.99f - .37f * recess - .47f * step(2.85, 4.18, progress)) *
                    (.88f + .084f * scatter - .51f * step(.19, 1, v));
      float tip = step(.105, .01, v);
      V cream = mix({250, 239, 225}, {225, 190, 171}, .6 * step(.16, .55, v) + .32 * recess);
      cream = mix(cream, {232, 228, 224}, tip * .79);
      float gleam = gauss((a + .26) / .32) * gauss((v - .192) / .13);
      V c = cream * (shade * (row ? .77f : 1.f)) + V{12, 11, 14} * gleam;
      c = mix(c, {55, 17, 24}, step(.64, 1, v) * .68f);
      if (r == 3)
        c = mix(c, {36, 9, 16}, step(.21, 1, u));
      for (int k = 0; k < 3; k++)
        data[(j * w + i) * 3 + k] = clamp(c[k] + .5f, 0.f, 255.f);
    }
}
// Smooth, metric-space neckline spline. Offset is measured across the binding.
template <int N> float curve(float y, const float (&p)[N], float start, float stride) {
  float u = clamp((y - start) / stride, 0.f, N - 1.0001f);
  int j = floorf(u);
  u -= j;
  float a = p[max(0, j - 1)], b = p[j], c = p[j + 1], d = p[min(j + 2, N - 1)];
  return b + .5f * u * ((c - a) + u * ((2 * a - 5 * b + 4 * c - d) + u * (3 * (b - c) + d - a)));
}
float innerline(float y) {
  static const float r[] = {26.f,  38.f,  52.0f, 62.7f, 70.4f, 76.3f, 81.0f, 84.9f,
                            87.6f, 89.4f, 90.3f, 90.7f, 90.5f, 90.1f, 89.7f, 89.1f,
                            88.1f, 86.9f, 85.2f, 83.0f, 80.8f, 78.3f};
  return curve(y, r, 1240, 5);
}
float outerline(float y) {
  static const float r[] = {158.f,  154.f,  150.f,  146.5f, 143.6f, 140.1f, 136.8f, 133.3f,
                            129.8f, 126.4f, 122.8f, 119.f,  115.4f, 111.8f, 108.4f, 105.3f,
                            102.3f, 99.3f,  96.1f,  92.7f,  89.3f,  85.8f};
  return curve(y, r, 1240, 5);
}
V sew(V p, V n, V old, float rx, float ry) {
  float x = fabsf(p.x + 4.1f), y = p.y, z = p.z;

  // Work in the arm's bind frame for a clean continuous sleeve hem.
  float radial = fabsf(rx);
  if (radial > 137 && radial < 296 && ry > 1175 && y > 1125 && y < 1370 && z < 40) {
    float border = 226.5f + 9.5f * step(1260, 1350, ry) - 9.0f * step(1300, 1246, ry) +
                   6 * step(-16, -78, z) + (rx < 0 ? -4.f : 0.f);
    float delta = radial - border;
    float alpha = step(138, 171, radial) * step(39, 14, z) * step(1150, 1195, y) * step(1335, 1287, y) *
                  step(65, 37, delta);
    V base = V{244, 185, 174} * (.962f + .04f * n.y + .021f * n.z - .067f * step(192, 145, x));
    float natural = step(153, 216, old.x) * step(19, 42, old.x - old.y) * step(.8f, 11, delta);
    V arm = mix(base, old, .97f * natural) * (1 - .145f * gauss(delta / 3.5f));
    V cloth = mix(V{25, 24, 26}, old, step(39, 30, old.x) * step(-30, -54, delta));
    cloth =
        cloth + V{1, 1, 1} * (7.f * gauss((delta + 3.8f) / 1.55f) -
                              5.f * gauss((delta + 1.76f) / .87f) - 4.f * gauss((delta + 6.f) / .9f));
    old = mix(old, mix(cloth, arm, step(-.62, .88, delta)), alpha);
  }
  if (y < 1174 || y > 1350 || x < 25 || x > 185 || z < -66)
    return old;
  // smooth out isolated pale flecks on the small jacket under the sleeve
  float edge = step(114, 130, x) * step(-65, -28, z) * step(52, 37, z) * step(1179, 1191, y) *
               step(1238, 1221, y) * step(171, 151, radial);
  old = mix(old, {26, 25, 27}, edge);
  if (y < 1220 || x < 32 || z < 38)
    return old;
  float f = innerline(y);
  float sl = (innerline(y + .4f) - innerline(y - .4f)) * 1.25f;
  float d = (x - f) / sqrtf(1 + sl * sl);
  float e = outerline(y) - x;
  // Anchor the curve around the side wall, where x alone becomes ambiguous.
  static const float oz[] = {41, 48, 56, 70, 82, 87, 90, 91, 89, 84, 76, 64, 56};
  float sideZ = curve(y, oz, 1240, 8);
  float w = step(120, 91, z) * step(92, 111, x);
  e = e * (1 - w) + w * (z - sideZ) * .7f;
  float B = step(1224, 1243, y) * step(1344, 1332, y) * step(38, 58, x) * step(48, 61, z);
  B *= step(-12, -5, d) * step(-33, -15, e);
  B *= step(167, 148, x);
  if (B <= 0)
    return old;
  float dy =
      y - 1251.4f + step(94, 151, x) * 3.35f - step(124, 75, z) * 1.5f + .6f * sin((x - 45) * .043f);
  float phase = dy / 31.1f + .000172f * max(0.f, dy) * max(0.f, dy);
  float t = fabsf(phase - roundf(phase));
  float white = step(.198f, .25f, t);
  float light = .934f + .06f * n.z + .026f * n.y - .013f * n.x - .09f * step(129, 70, z);
  float weave = 1.0f + .0034f * sinf(x * 2.51f + y * .45f + z * .4f) * sinf(y * 2.13f + z * 1.32f);
  V shade = mix({38, 37, 38}, {248, 245, 238}, white) * (light * weave);
  // Self-shadow along a narrow satin binding
  float peak = 2.1f * gauss((d - 1.4f) / 1.1f) + 1.1f * gauss((d + 1.2f) / .49f);
  float seam = step(5.2f, 3.9f, d);
  V hem = V{22, 21, 23} + V{13, 12, 12} * peak;
  shade = shade * (1 - .22f * gauss((d - 4.35f) / 1.45f) - .14f * gauss((e - 2.4f) / 1.13f));
  V baseSkin = V{254, 193, 178} * (.95f + .047f * n.z + .037f * n.y - .03f * n.x);
  float keep = step(198, 238, old.x) * step(15, 40, old.x - old.y);
  V chest = mix(baseSkin, old, .9f * keep);
  chest = chest * (1 - .115f * gauss((d + 2.2f) / 2.1f));
  shade = mix(shade, hem, seam);
  shade = mix(shade, chest, step(-1.55f, -3.15f, d));
  V satin = V{24, 23, 25} + V{17, 16, 16} * gauss((e - .25f) / .835f);
  shade = mix(shade, satin, step(2.5, 1.38, e));
  V side = mix(baseSkin * .91f, old, .19f * keep);
  side = side * (1 - .105f * gauss((e + 1.2f) / 2.6f) - .17f * step(82, 55, z));
  shade = mix(shade, side, step(-.96f, -2.36f, e) * step(1250, 1262, y));
  float collar = step(1323, 1333, y) * step(-3, -.5, d);
  shade = mix(shade, V{26, 24, 26}, collar);
  shade = mix(shade, V{25, 24, 26}, step(65, 56, z) * step(1, -4, e));
  return mix(old, shade, B);
}
extern "C" void tailor(int w, int h, int count, Face *fs, float *uv, Sv *vs, unsigned char *out) {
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
        V color = sew(a.p * l + b.p * u + c.p * v, unit(a.n * l + b.n * u + c.n * v), old,
                      a.m * l + b.m * u + c.m * v, a.ao * l + b.ao * u + c.ao * v);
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
