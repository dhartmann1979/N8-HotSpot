/*
 *   Copyright (C) 2026 N8-DMR-Modem contributors
 *
 *   This program is free software; you can redistribute it and/or modify
 *   it under the terms of the GNU General Public License as published by
 *   the Free Software Foundation; either version 3 of the License, or
 *   (at your option) any later version.
 *
 *   This program is distributed in the hope that it will be useful,
 *   but WITHOUT ANY WARRANTY; without even the implied warranty of
 *   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *   GNU General Public License for more details.
 *
 *   You should have received a copy of the GNU General Public License
 *   along with this program. If not, see <https://www.gnu.org/licenses/>.
 */

// Pure helper functions without hardware dependencies, so that they can be
// unit tested on the build host (firmware/tests/host_test.cpp).

#if !defined(N8MATH_H)
#define  N8MATH_H

#include <stdint.h>

// N8: branch-free SWAR popcount (one multiply on Cortex-M3) instead of four
// or eight table look-ups, used for the sync correlation on every received bit
static inline uint8_t popCount32(uint32_t v)
{
  v = v - ((v >> 1) & 0x55555555U);
  v = (v & 0x33333333U) + ((v >> 2) & 0x33333333U);
  return (uint8_t)((((v + (v >> 4)) & 0x0F0F0F0FU) * 0x01010101U) >> 24);
}

// true if the 48 bit sync word in pattern is within maxErrs bit errors of
// sync; the low 32 bits are checked first and reject almost every position
static inline bool syncMatch48(uint64_t pattern, uint64_t sync, uint8_t maxErrs)
{
  uint64_t x = pattern ^ sync;
  uint8_t lo = popCount32((uint32_t)x);
  if (lo > maxErrs)
    return false;
  return (uint8_t)(lo + popCount32((uint32_t)(x >> 32) & 0xFFFFU)) <= maxErrs;
}


// N8: exact integer computation of the fractional-N divider (N + F/32768).
// The original code divided by a double and stored the result in a float,
// which loses up to ~13 Hz at 70 cm and pulls in the soft-float library.
static inline void calcDivider(uint32_t freq, uint32_t pfd, uint8_t &n, uint16_t &f)
{
  uint32_t nn = freq / pfd;
  uint32_t r  = freq - nn * pfd;   // r < pfd < 2^23
  uint32_t ff = 0U;

  // 15 bit fraction by shift-and-subtract division (exact, no 64 bit maths)
  for (uint8_t i = 0U; i < 15U; i++) {
    r  <<= 1;
    ff <<= 1;
    if (r >= pfd) {
      r -= pfd;
      ff |= 1U;
    }
  }

  // round to nearest
  if ((r << 1) >= pfd)
    ff++;

  if (ff >= 32768U) {   // rounding carried over into N
    ff -= 32768U;
    nn++;
  }

  n = (uint8_t)nn;
  f = (uint16_t)ff;
}


#endif
