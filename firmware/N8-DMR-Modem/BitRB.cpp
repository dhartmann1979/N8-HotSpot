/*
TX fifo control - Copyright (C) KI6ZUM 2015
Copyright (C) 2015,2016 by Jonathan Naylor G4KLX
Copyright (C) 2016,2017,2018 by Andy Uribe CA6JAU
Copyright (C) 2026 N8-DMR-Modem contributors (modified, see firmware/README.md)

This library is free software; you can redistribute it and/or
modify it under the terms of the GNU Library General Public
License as published by the Free Software Foundation; either
version 2 of the License, or (at your option) any later version.

This library is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
Library General Public License for more details.

You should have received a copy of the GNU Library General Public
License along with this library; if not, write to the
Free Software Foundation, Inc., 51 Franklin St, Fifth Floor,
Boston, MA  02110-1301, USA.
*/

#include "BitRB.h"

// N8-DMR-Modem: single-producer/single-consumer ring buffer without a shared
// "full" flag. The producer (interrupt or main loop) only writes m_head, the
// consumer only writes m_tail, one slot always stays free. The original code
// let both sides write m_full, which could leave the flag set after a get()
// raced with put() in the interrupt and then dropped a received bit (bit slip,
// lost DMR sync) although there was space.

const uint8_t BIT_MASK_TABLE[] = {0x80U, 0x40U, 0x20U, 0x10U, 0x08U, 0x04U, 0x02U, 0x01U};

#define WRITE_BIT1(p,i,b) p[(i)>>3] = (b) ? (p[(i)>>3] | BIT_MASK_TABLE[(i)&7]) : (p[(i)>>3] & ~BIT_MASK_TABLE[(i)&7])
#define READ_BIT1(p,i)    ((p[(i)>>3] & BIT_MASK_TABLE[(i)&7]) >> (7 - ((i)&7)))

CBitRB::CBitRB(uint16_t length) :
m_length(length),
m_bits(NULL),
m_control(NULL),
m_head(0U),
m_tail(0U),
m_overflow(false),
m_overflows(0U)
{
  m_bits    = new uint8_t[length / 8U];
  m_control = new uint8_t[length / 8U];
}

uint16_t CBitRB::getSpace() const
{
  uint16_t head = m_head;
  uint16_t tail = m_tail;

  if (tail > head)
    return tail - head - 1U;
  else
    return m_length - (head - tail) - 1U;
}

uint16_t CBitRB::getData() const
{
  uint16_t head = m_head;
  uint16_t tail = m_tail;

  if (head >= tail)
    return head - tail;
  else
    return m_length - tail + head;
}

bool CBitRB::put(uint8_t bit, uint8_t control)
{
  uint16_t head = m_head;
  uint16_t next = head + 1U;
  if (next >= m_length)
    next = 0U;

  if (next == m_tail) {
    m_overflow = true;
    m_overflows++;
    return false;
  }

  WRITE_BIT1(m_bits, head, bit);
  WRITE_BIT1(m_control, head, control);

  m_head = next;      // publish only after the data is written

  return true;
}

bool CBitRB::get(uint8_t& bit, uint8_t& control)
{
  uint16_t tail = m_tail;

  if (tail == m_head)
    return false;

  bit     = READ_BIT1(m_bits, tail);
  control = READ_BIT1(m_control, tail);

  tail++;
  if (tail >= m_length)
    tail = 0U;

  m_tail = tail;

  return true;
}

bool CBitRB::hasOverflowed()
{
  bool overflow = m_overflow;

  m_overflow = false;

  return overflow;
}

uint16_t CBitRB::getOverflows() const
{
  return m_overflows;
}
