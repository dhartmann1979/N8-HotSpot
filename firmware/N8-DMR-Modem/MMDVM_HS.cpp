/*
 *   Copyright (C) 2015,2016,2020 by Jonathan Naylor G4KLX
 *   Copyright (C) 2016 by Mathis Schmieder DB9MAT
 *   Copyright (C) 2016 by Colin Durbridge G4EML
 *   Copyright (C) 2016,2017,2018,2019 by Andy Uribe CA6JAU
 *   Copyright (C) 2019 by Florian Wolters DF2ET
 *   Copyright (C) 2026 N8-DMR-Modem contributors (DMR only, hardware watchdog)
 *
 *   This program is free software; you can redistribute it and/or modify
 *   it under the terms of the GNU General Public License as published by
 *   the Free Software Foundation; either version 2 of the License, or
 *   (at your option) any later version.
 *
 *   This program is distributed in the hope that it will be useful,
 *   but WITHOUT ANY WARRANTY; without even the implied warranty of
 *   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *   GNU General Public License for more details.
 *
 *   You should have received a copy of the GNU General Public License
 *   along with this program; if not, write to the Free Software
 *   Foundation, Inc., 675 Mass Ave, Cambridge, MA 02139, USA.
 */

#include "Config.h"

#if defined(STM32F10X_MD)

#include "Globals.h"

// Global variables
MMDVM_STATE m_modemState = STATE_IDLE;
MMDVM_STATE m_calState = STATE_IDLE;
MMDVM_STATE m_modemState_prev = STATE_IDLE;

bool m_cwid_state = false;

uint8_t m_resetCause = 0U;

uint8_t m_cwIdTXLevel = 30;

uint32_t m_modeTimerCnt;

bool m_dmrEnable    = true;

bool m_duplex = false;

bool m_tx  = false;
bool m_dcd = false;

uint8_t    m_control;

#if defined(DUPLEX)
CDMRIdleRX dmrIdleRX;
CDMRRX     dmrRX;
CDMRTX     dmrTX;
#endif

CDMRDMORX  dmrDMORX;
CDMRDMOTX  dmrDMOTX;

CCalDMR    calDMR;

#if defined(SEND_RSSI_DATA)
CCalRSSI   calRSSI;
#endif

CCWIdTX    cwIdTX;

CSerialPort serial;
CIO io;

#if defined(STM32_I2C_HOST)
CI2CHost i2c;
#endif

// N8: remember why we started, then clear the flags
static void readResetCause()
{
  uint32_t csr = RCC->CSR;

  if (csr & RCC_CSR_IWDGRSTF)
    m_resetCause = 2U;
  else if (csr & RCC_CSR_WWDGRSTF)
    m_resetCause = 5U;
  else if (csr & RCC_CSR_SFTRSTF)
    m_resetCause = 3U;
  else if (csr & RCC_CSR_LPWRRSTF)
    m_resetCause = 4U;
  else if (csr & RCC_CSR_PORRSTF)
    m_resetCause = 0U;
  else if (csr & RCC_CSR_PINRSTF)
    m_resetCause = 1U;

  RCC->CSR |= RCC_CSR_RMVF;
}

#if defined(N8_IWDG)
// N8: independent watchdog. The LSI runs at roughly 40 kHz (30..60 kHz),
// prescaler 32 and reload 2500 give about two seconds (1.3..2.7 s). A hang
// anywhere (e.g. waiting for a dead ADF7021 clock) resets the MCU instead
// of leaving a hotspot that neither receives nor answers the host.
static void startWatchdog()
{
  IWDG->KR  = 0x5555U;   // unlock PR and RLR
  IWDG->PR  = 0x03U;     // /32
  IWDG->RLR = 2500U;
  IWDG->KR  = 0xAAAAU;   // reload
  IWDG->KR  = 0xCCCCU;   // start
}

static inline void feedWatchdog()
{
  IWDG->KR = 0xAAAAU;
}
#else
static void startWatchdog() {}
static inline void feedWatchdog() {}
#endif

void setup()
{
  readResetCause();
  serial.start();
  startWatchdog();
}

void loop()
{
  feedWatchdog();

  io.process();

  serial.process();

  // The following is for transmitting
  if (m_dmrEnable && m_modemState == STATE_DMR && m_calState == STATE_IDLE) {
#if defined(DUPLEX)
    if (m_duplex)
      dmrTX.process();
    else
      dmrDMOTX.process();
#else
    dmrDMOTX.process();
#endif
  }

  if (m_calState == STATE_DMRCAL || m_calState == STATE_DMRDMO1K || m_calState == STATE_INTCAL)
    calDMR.process();

#if defined(SEND_RSSI_DATA)
  if (m_calState == STATE_RSSICAL)
    calRSSI.process();
#endif

  if (m_modemState == STATE_IDLE)
    cwIdTX.process();
}

int main()
{
  setup();

  for (;;)
    loop();
}

#endif
