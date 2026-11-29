// Host-side unit tests of the N8-DMR-Modem helpers (g++ on the build PC).
// Compares the new integer/SWAR code with the original MMDVM_HS algorithms.
//   g++ -O2 -std=c++11 -I../N8-DMR-Modem host_test.cpp -o host_test && ./host_test
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include "N8Math.h"

static const uint8_t BITS_TABLE[] = {
#   define B2(n) n,     n+1,     n+1,     n+2
#   define B4(n) B2(n), B2(n+1), B2(n+1), B2(n+2)
#   define B6(n) B4(n), B4(n+1), B4(n+1), B4(n+2)
    B6(0), B6(1), B6(1), B6(2)
};
static uint8_t countBits64(uint64_t bits) {      // original algorithm
  uint8_t n = 0U;
  for (int i = 0; i < 8; i++) n += BITS_TABLE[(bits >> (8 * i)) & 0xFF];
  return n;
}
static uint64_t rnd64() { return ((uint64_t)rand() << 42) ^ ((uint64_t)rand() << 21) ^ (uint64_t)rand(); }

int main() {
  int fails = 0;
  const uint64_t MASK = 0x0000FFFFFFFFFFFFULL;
  const uint64_t SYNCS[] = {0x0000D5D7F77FD757ULL, 0x00007F7D5DD57DFDULL, 0x0000DFF57D75DF5DULL, 0x0000755FD7DF75F7ULL};
  srand(42);
  // 1) sync correlation: identical decisions for random patterns and patterns near the sync words
  for (long i = 0; i < 2000000; i++) {
    uint64_t sync = SYNCS[i & 3];
    uint64_t p = (i & 1) ? rnd64() : (sync ^ (1ULL << (rand() % 48)) ^ ((i & 2) ? (1ULL << (rand() % 48)) : 0) ^ (rnd64() & ~MASK));
    if ((i % 7) == 0) p = sync ^ (rnd64() & ~MASK) ^ (1ULL << (rand() % 48)) ^ (1ULL << (rand() % 48)) ^ (1ULL << (rand() % 48)) ^ (1ULL << (rand() % 48));
    for (uint8_t maxErr = 0; maxErr <= 4; maxErr++) {
      bool a = countBits64((p & MASK) ^ sync) <= maxErr;
      bool b = syncMatch48(p, sync, maxErr);
      if (a != b) { if (fails < 10) printf("sync mismatch p=%016llx\n", (unsigned long long)p); fails++; }
    }
  }
  for (int i = 0; i < 1000000; i++) {
    uint32_t v = (uint32_t)rnd64();
    if (popCount32(v) != (uint8_t)__builtin_popcount(v)) fails++;
  }
  // 2) PLL divider: new integer result vs. exact rational, and vs. the original float code
  // bands as selected in CIO::ifConf(): VHF/UHF1 use PFD/2, UHF2 uses PFD
  struct Band { uint32_t lo, hi; bool half; };
  const Band BANDS[] = {{144000000U, 148000000U, true}, {219000000U, 225000000U, true},
                        {420000000U, 470000000U, true}, {842000000U, 940000000U, false}};
  const uint32_t TCXO_PFD[] = {3686400U, 6144000U};
  double worstNew = 0, worstOld = 0;
  for (uint32_t base : TCXO_PFD) for (const Band& band : BANDS) {
    uint32_t pfd = band.half ? base / 2U : base;
    double bandNew = 0, bandOld = 0;
    for (uint32_t f = band.lo; f < band.hi; f += 97U) {
      uint8_t n; uint16_t fr; calcDivider(f, pfd, n, fr);
      double got = (double)pfd * ((double)n + fr / 32768.0);
      double errNew = fabs(got - f);
      if (errNew > pfd / 65536.0 + 1e-6) { if (fails < 20) printf("divider error %u Hz pfd %u: %.2f\n", f, pfd, errNew); fails++; }
      // original: double division stored in a float, floor() and +0.5
      float divider = f / (double)pfd;
      uint8_t on = (uint8_t)floor(divider);
      divider = (divider - on) * 32768;
      uint16_t of = (uint16_t)floor(divider + 0.5);
      double gotOld = (double)pfd * ((double)on + of / 32768.0);
      if (errNew > worstNew) worstNew = errNew;
      if (fabs(gotOld - f) > worstOld) worstOld = fabs(gotOld - f);
      if (errNew > bandNew) bandNew = errNew;
      if (fabs(gotOld - f) > bandOld) bandOld = fabs(gotOld - f);
    }
    printf("TCXO PFD %7u Hz, %3u-%3u MHz: worst error original %6.1f Hz, N8 %6.1f Hz (step %.2f Hz)\n",
           base, band.lo / 1000000U, band.hi / 1000000U, bandOld, bandNew, pfd / 32768.0);
  }
  printf("PLL worst error: original float code %.1f Hz, N8 integer code %.1f Hz\n", worstOld, worstNew);
  if (worstNew > worstOld) fails++;
  printf(fails ? "FAILED (%d)\n" : "all host tests passed\n", fails);
  return fails ? 1 : 0;
}
