/* finds a list of texts (ayahs) in order inside a long string of heard letters; anything may be heard between two of them.
   score: +2 for a right letter, -1 for a wrong, extra or missing one; sb/eb: extra for starting / ending at a letter next to a pause */
#include <stdlib.h>
#include <string.h>
typedef struct {int j, st, prev;} up;
int chain(const int *h, int T, const int *r, const int *off, int N, const float *sb, const float *eb, int jmin, int *outs, int *oute, float *score){
  int L = off[N]; float *M = malloc((L + 1) * sizeof(float)), *G = malloc((N + 1) * sizeof(float)); int *S = malloc((L + 1) * sizeof(int));
  up **U = calloc(N + 1, sizeof(up *)); int *nu = calloc(N + 1, sizeof(int)), *cu = calloc(N + 1, sizeof(int));
  for (int i = 0; i <= L; i++) { M[i] = -1e9f; S[i] = -1; }
  for (int a = 0; a <= N; a++) G[a] = -1e9f;
  for (int j = 0; j < T; j++) {
    if (j == jmin) G[0] = 0;
    int c = h[j]; float gprev = G[0];
    for (int a = 0; a < N; a++) {
      int i0 = off[a], i1 = off[a + 1]; if (i1 == i0) { continue; }
      float diag = gprev + sb[j]; int ds = j;               /* the ayah starts with this letter */
      float left = G[a]; int ls = j + 1;
      for (int i = i0; i < i1; i++) {
        float oldM = M[i]; int oldS = S[i];
        float v = diag + (c == r[i] ? 2.f : -1.f); int s = ds;
        if (oldM - 1.f > v) { v = oldM - 1.f; s = oldS; }
        if (left - 1.f > v) { v = left - 1.f; s = ls; }
        diag = oldM; ds = oldS; M[i] = v; S[i] = s; left = v; ls = s;
      }
      gprev = G[a + 1];
      float e = M[i1 - 1] + eb[j];
      if (e > G[a + 1]) { G[a + 1] = e;
        if (nu[a + 1] == cu[a + 1]) { cu[a + 1] = cu[a + 1] ? cu[a + 1] * 2 : 64; U[a + 1] = realloc(U[a + 1], cu[a + 1] * sizeof(up)); }
        up *u = &U[a + 1][nu[a + 1]++]; u->j = j; u->st = S[i1 - 1]; }
    }
  }
  *score = G[N]; int lim = T;                               /* back: the last improvement of G[a] before the next ayah starts */
  for (int a = N; a > 0; a--) {
    int k = nu[a] - 1; while (k >= 0 && U[a][k].j >= lim) k--;
    if (k < 0) return a;
    oute[a - 1] = U[a][k].j; outs[a - 1] = U[a][k].st; lim = U[a][k].st;
  }
  return 0;
}
