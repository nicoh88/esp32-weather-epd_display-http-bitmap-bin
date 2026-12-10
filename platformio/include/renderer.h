/* Renderer declarations for esp32-weather-epd.
 * Copyright (C) 2022-2024  Luke Marzen
 * Modified 2024-2026 by nicoh88: GxEPD2_4G (4-gray) for the Good Display
 * GDEY075T7, only status bar and error screens are drawn on the ESP32.
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 */

#ifndef __RENDERER_H__
#define __RENDERER_H__

#include <Arduino.h>
#include <GxEPD2_4G_4G.h>

// Good Display GDEY075T7, 7.5in, 800x480, 4 gray levels (GxEPD2_4G fork)
#define DISP_WIDTH  800
#define DISP_HEIGHT 480
#define GxEPD2_DISPLAY_CLASS GxEPD2_4G_4G
#define GxEPD2_DRIVER_CLASS  GxEPD2_750_T7Y

// Paged drawing: limit the frame buffer to 64 KiB (2 bits per pixel).
#define DISP_MAX_BUFFER_SIZE 65536ul
#define DISP_PAGE_HEIGHT                                                       \
  (GxEPD2_DRIVER_CLASS::HEIGHT                                                 \
       <= DISP_MAX_BUFFER_SIZE / (GxEPD2_DRIVER_CLASS::WIDTH / 4)              \
     ? GxEPD2_DRIVER_CLASS::HEIGHT                                             \
     : DISP_MAX_BUFFER_SIZE / (GxEPD2_DRIVER_CLASS::WIDTH / 4))

// Size of the downloaded bitmap: raw 2 bits per pixel, no header.
#define BITMAP_SIZE (DISP_WIDTH * DISP_HEIGHT / 4)

extern GxEPD2_DISPLAY_CLASS<GxEPD2_DRIVER_CLASS, DISP_PAGE_HEIGHT> display;

typedef enum alignment
{
  LEFT,
  RIGHT,
  CENTER
} alignment_t;

uint16_t getStringWidth(const String &text);
void drawString(int16_t x, int16_t y, const String &text, alignment_t alignment,
                uint16_t color=GxEPD_BLACK);
void drawMultiLnString(int16_t x, int16_t y, const String &text,
                       alignment_t alignment, uint16_t max_width,
                       uint16_t max_lines, int16_t line_spacing,
                       uint16_t color=GxEPD_BLACK);
void initDisplay();
void powerOffDisplay();
void drawStatusBar(const String &statusStr, int rssi, uint32_t batVoltage);
void drawError(const uint8_t *bitmap_196x196,
               const String &errMsgLn1, const String &errMsgLn2="");

#endif
