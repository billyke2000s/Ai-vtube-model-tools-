#include "bake.cpp"
extern "C" void eyeliner(int w, int h, unsigned char *buf) {
  for (int j = 0; j < h; j++)
    for (int i = 0; i < w; i++) {
      float x = (i + .5f) * 1024 / w, y = (j + .5f) * 1024 / h;
      if (x < 83 || x > 195 || y < 202 || y > 330)
        continue;
      float edge = 313.f + .368f * (x - 150.f) - .00096f * (x - 150.f) * (x - 150.f);
      float k = step(89, 118, x) * step(189, 163, x) * step(219, 242, y) * step(edge + 10, edge - 2, y);
      V eye = mix({17, 8, 18}, {27, 12, 21}, step(275, 312, y) * .54f + step(147, 100, x) * .35f);
      auto orig = buf + 3 * (w * j + i);
      for (int u = 0; u < 3; u++)
        orig[u] = clamp(orig[u] * (1 - k) + eye[u] * k + .5f, 0.f, 255.f);
    }
}
// Soft ambient shading under the mandible and across the collarbones.
V throat(V p, V n, V old, float body, float alpha) {
  float x = fabsf(p.x + 5.f), y = p.y, z = p.z;
  if (p.x > 6 && p.x < 54 && y > 1446 && y < 1502 && z < -13 && z > -72) {
    float angle = step(6, 22, p.x) * step(54, 41, p.x) * step(1446, 1456, y) * step(1502, 1480, y);
    float k = angle * step(-72, -51, z) * step(-13, -27, z) * step(122, 180, old.x) *
              step(10, 30, old.x - old.y);
    V q = V{238.f, 180.f, 167.f} * (.98f + .04f * n.z - .033f * n.x - .094f * step(1452, 1494, y));
    old = mix(old, q, k * .93f);
  }
  if (body < .48f || y <= 1316 || y >= 1460 || x >= 92 || z < -113)
    return old;
  float patch = step(.48, .975, body) * step(1316, 1340, y) * step(1460, 1441, y) * step(92, 65, x) *
                step(-112, -85, z);
  float under = step(1410, 1438, y) * step(2, 43, z);
  patch *= 1.f - under;
  float closure = step(1429, 1447, y) * step(11, -38, z);
  float ridge = y - (1343 + 9.4f * step(7, 68, x));
  float valley = gauss(x / 10) * gauss((y - 1345) / 7.f);
  float clavicle = (.029f * gauss((ridge + 1) / 4) - .053f * gauss((ridge - 5) / 5.0f) -
                    .021f * gauss((ridge + 6) / 5.f)) *
                       step(3, 22, x) * step(76, 51, x) -
                   .067f * valley;
  float tendon = x - 9.8f - .305f * (y - 1350);
  float muscle = (.020f * gauss(tendon / 5.5f) - .033f * gauss((tendon - 9) / 5.5f) -
                  .026f * gauss((tendon + 7) / 6.6f)) *
                 step(1340, 1366, y) * step(1435, 1398, y);
  float occ = step(1340, 1431, y) * (.116f + .043f * gauss((y - 1432) / 24)) + .032f * closure;
  occ += .038f * step(38, 69, x) * step(1343, 1382, y);
  float val = .945f + .055f * n.z + .030f * n.y - .02f * n.x;
  val += (clavicle + muscle) * step(-44, 12, z);
  val *= 1.f - occ;
  V skin = V{253, 194, 182} * val - V{0, 8, 6} * step(1361, 1432, y);
  float line = fabsf(p.x + 1.f) - (76 - .49f * (y - 1340) - .098f * max(-z, 0.f));
  line += step(-17, -84, z) * step(1382, 1340, y) * 34;
  line -= step(1360, 1405, y) * 13;
  float jacket = step(-1.15, 1.12, line);
  jacket *= 1.f - step(1386, 1404, y) * step(67, 54, x);
  jacket = max(jacket, step(58, 64, x) * step(76, 29, old.x) * step(1416, 1404, y));
  V fabric = mix(V{26, 25, 28}, old, step(45, 25, old.x) * .80f);
  V color = mix(skin * (1 - .075f * gauss((line + 1.f) / 3.2f) * step(1396, 1370, y)), fabric, jacket);
  return mix(old, color, patch);
}
extern "C" void neckshade(int w, int h, int count, Face *fs, float *uv, Sv *vs, unsigned char *out) {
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
        V color = throat(a.p * l + b.p * u + c.p * v, unit(a.n * l + b.n * u + c.n * v), old,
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
