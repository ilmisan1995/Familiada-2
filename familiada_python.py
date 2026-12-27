#!/usr/bin/env python3
"""
Familiada LED — Versi Python Pygame (Lengkap dengan Editor & Open/Save)
========================================================================
Papan kuis survei klasik bergaya dot-matrix LED (35x1 top bar + 29x10 matriks utama)
lengkap dengan mode Opening, Gameplay (animasi baris 1-10 berurutan), Fast Money,
Editor Jawaban & Skor interaktif, serta fitur Open File & Save File (.json).

Cara menjalankan:
  pip install pygame
  python familiada_pygame.py

Pintasan Keyboard:
  [Tab]       Ganti layar: Opening -> Gameplay -> Fast Money
  [F2]        Buka / tutup Editor Tim, Jawaban & Skor
  [F3]        Buka / tutup Pengaturan Sound Effect & Font (familiada.ttf)
  [Ctrl+O]    Open File (muat file .json soal, jawaban & skor)
  [Ctrl+S]    Save File (simpan soal, jawaban, skor & sesi ke .json)
  [1]-[8]     Buka / tutup jawaban baris 1-8 (Gameplay saat tidak di editor)
  [X]         Tambah tanda salah X untuk tim aktif (Gameplay)
  [Space]     Ganti giliran tim kiri <-> kanan (Gameplay)
  [A]         Buka semua jawaban (Gameplay)
  [F5]        Putar ulang animasi baris 1-10 secara berurutan
  [L] / [R]   Berikan poin ronde (bank) ke Tim Kiri / Tim Kanan
  [N]         Soal berikutnya
  [C]         Bersihkan tanda X
  [T]         Mulai / jeda timer Fast Money
  [F11]       Layar penuh (Fullscreen)
  [M]         Bisukan / aktifkan suara
  [Ketik + Enter] Kirim tebakan jawaban langsung (Gameplay & Fast Money)
"""

from __future__ import annotations

import array
import copy
import json
import math
import os
import random
import re
import sys
import time
import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame

# ---------------------------------------------------------------------------
# Konfigurasi Bawaan (Diekspor dari Familiada LED)
# ---------------------------------------------------------------------------
DEFAULT_LEFT_TEAM = "A"
DEFAULT_RIGHT_TEAM = "B"

THEME_TITLE = "FAMILY 100"
THEME_SUBTITLE = ""
THEME_LED_HEX = "#eeee36"
THEME_OFF_HEX = "#262621"
THEME_BG_HEX = "#000000"
THEME_ANIMATION = "shimmer"
THEME_GLOW = False
THEME_LANGUAGE = "id"
THEME_VERSION = "v5"

BOARD_VERSIONS = [
    ("v1", "Versi 1", "Klasik"),
    ("v2", "Versi 2", "Oval Perak"),
    ("v3", "Versi 3", "Merah-Biru"),
    ("v4", "Versi 4", "Retro Blok"),
    ("v5", "Versi 5", "Biru Klasik"),
]


def normalize_version(ver: str) -> str:
    if ver in ("v2", "v3", "v4", "v5"):
        return ver
    return "v1"

BOARD_LANGUAGES = [
    ("id", "Indonesia", "FAMILY 100", "JUMLAH", "SKOR", "poin"),
    ("en-US", "Inggris Amerika", "FAMILY FEUD", "TOTAL", "SCORE", "pts"),
    ("en-GB", "Inggris British", "FAMILY FORTUNES", "TOTAL", "SCORE", "pts"),
    ("de", "Jerman", "FAMILIENDUELL", "SUMME", "PUNKTE", "Pkt"),
    ("pl", "Polandia", "FAMILIADA", "SUMA", "WYNIK", "pkt"),
    ("ban", "Bali", "FAMILY 100", "SAMIANÉ", "NILAI", "nilai"),
    ("btk", "Batak", "FAMILY 100", "LONSAM", "NILAI", "poin"),
    ("jv", "Jawa", "FAMILY 100", "TOTALNE", "BIJI", "biji"),
    ("su", "Sunda", "FAMILY 100", "JUMLAHNA", "PEUNTEUN", "peunteun"),
    ("min", "Padang", "FAMILY 100", "JUMLAHNYO", "NILAI", "poin"),
]


def normalize_language(lang: str) -> str:
    if lang == "en":
        return "en-US"
    for code, _label, _title, _word, _score_w, _pts_w in BOARD_LANGUAGES:
        if code == lang:
            return code
    return "id"


def get_total_label(lang: str) -> str:
    norm = normalize_language(lang)
    for code, _label, _title, word, _score_w, _pts_w in BOARD_LANGUAGES:
        if code == norm:
            return word
    return "JUMLAH"


def get_default_title(lang: str) -> str:
    norm = normalize_language(lang)
    for code, _label, title, _word, _score_w, _pts_w in BOARD_LANGUAGES:
        if code == norm:
            return title
    return "FAMILY 100"


def get_score_label(lang: str) -> str:
    norm = normalize_language(lang)
    for code, _label, _title, _word, score_w, _pts_w in BOARD_LANGUAGES:
        if code == norm:
            return score_w
    return "SKOR"


def get_points_label(lang: str) -> str:
    norm = normalize_language(lang)
    for code, _label, _title, _word, _score_w, pts_w in BOARD_LANGUAGES:
        if code == norm:
            return pts_w
    return "poin"

TOP_TOTAL_COLS = 35
BOARD_COLS = 29
BOARD_ROWS = 10
BOARD_OFFSET_X = (TOP_TOTAL_COLS - BOARD_COLS) // 2  # 3
MODULE_COLS = 5
MODULE_ROWS = 7

# ---------------------------------------------------------------------------
# Font Dot-Matrix 5x7 & Logo Raksasa FAMILIADA + Tanda X
# ---------------------------------------------------------------------------
FONT_5X7: Dict[str, List[str]] = {
  "0": [
    ".###.",
    "#...#",
    "#..##",
    "#.#.#",
    "##..#",
    "#...#",
    ".###."
  ],
  "1": [
    "..#..",
    ".##..",
    "..#..",
    "..#..",
    "..#..",
    "..#..",
    ".###."
  ],
  "2": [
    ".###.",
    "#...#",
    "....#",
    "..##.",
    ".#...",
    "#....",
    "#####"
  ],
  "3": [
    "####.",
    "....#",
    "....#",
    ".###.",
    "....#",
    "....#",
    "####."
  ],
  "4": [
    "...#.",
    "..##.",
    ".#.#.",
    "#..#.",
    "#####",
    "...#.",
    "...#."
  ],
  "5": [
    "#####",
    "#....",
    "####.",
    "....#",
    "....#",
    "#...#",
    ".###."
  ],
  "6": [
    ".###.",
    "#....",
    "####.",
    "#...#",
    "#...#",
    "#...#",
    ".###."
  ],
  "7": [
    "#####",
    "....#",
    "...#.",
    "..#..",
    ".#...",
    ".#...",
    ".#..."
  ],
  "8": [
    ".###.",
    "#...#",
    "#...#",
    ".###.",
    "#...#",
    "#...#",
    ".###."
  ],
  "9": [
    ".###.",
    "#...#",
    "#...#",
    ".####",
    "....#",
    "...#.",
    ".##.."
  ],
  " ": [
    ".....",
    ".....",
    ".....",
    ".....",
    ".....",
    ".....",
    "....."
  ],
  "A": [
    ".###.",
    "#...#",
    "#...#",
    "#####",
    "#...#",
    "#...#",
    "#...#"
  ],
  "B": [
    "####.",
    "#...#",
    "#...#",
    "####.",
    "#...#",
    "#...#",
    "####."
  ],
  "C": [
    ".###.",
    "#...#",
    "#....",
    "#....",
    "#....",
    "#...#",
    ".###."
  ],
  "D": [
    "####.",
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    "####."
  ],
  "E": [
    "#####",
    "#....",
    "#....",
    "####.",
    "#....",
    "#....",
    "#####"
  ],
  "F": [
    "#####",
    "#....",
    "#....",
    "####.",
    "#....",
    "#....",
    "#...."
  ],
  "G": [
    ".###.",
    "#...#",
    "#....",
    "#.###",
    "#...#",
    "#...#",
    ".###."
  ],
  "H": [
    "#...#",
    "#...#",
    "#...#",
    "#####",
    "#...#",
    "#...#",
    "#...#"
  ],
  "I": [
    ".###.",
    "..#..",
    "..#..",
    "..#..",
    "..#..",
    "..#..",
    ".###."
  ],
  "J": [
    "..###",
    "...#.",
    "...#.",
    "...#.",
    "#..#.",
    "#..#.",
    ".##.."
  ],
  "K": [
    "#...#",
    "#..#.",
    "#.#..",
    "##...",
    "#.#..",
    "#..#.",
    "#...#"
  ],
  "L": [
    "#....",
    "#....",
    "#....",
    "#....",
    "#....",
    "#....",
    "#####"
  ],
  "M": [
    "#...#",
    "##.##",
    "#.#.#",
    "#.#.#",
    "#...#",
    "#...#",
    "#...#"
  ],
  "N": [
    "#...#",
    "##..#",
    "#.#.#",
    "#..##",
    "#...#",
    "#...#",
    "#...#"
  ],
  "O": [
    ".###.",
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    ".###."
  ],
  "P": [
    "####.",
    "#...#",
    "#...#",
    "####.",
    "#....",
    "#....",
    "#...."
  ],
  "Q": [
    ".###.",
    "#...#",
    "#...#",
    "#...#",
    "#.#.#",
    "#..#.",
    ".##.#"
  ],
  "R": [
    "####.",
    "#...#",
    "#...#",
    "####.",
    "#.#..",
    "#..#.",
    "#...#"
  ],
  "S": [
    ".####",
    "#....",
    "#....",
    ".###.",
    "....#",
    "....#",
    "####."
  ],
  "T": [
    "#####",
    "..#..",
    "..#..",
    "..#..",
    "..#..",
    "..#..",
    "..#.."
  ],
  "U": [
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    ".###."
  ],
  "V": [
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    ".#.#.",
    "..#.."
  ],
  "W": [
    "#...#",
    "#...#",
    "#...#",
    "#.#.#",
    "#.#.#",
    "##.##",
    "#...#"
  ],
  "X": [
    "#...#",
    "#...#",
    ".#.#.",
    "..#..",
    ".#.#.",
    "#...#",
    "#...#"
  ],
  "Y": [
    "#...#",
    "#...#",
    ".#.#.",
    "..#..",
    "..#..",
    "..#..",
    "..#.."
  ],
  "Z": [
    "#####",
    "....#",
    "...#.",
    "..#..",
    ".#...",
    "#....",
    "#####"
  ],
  "Ś": [
    "..#..",
    ".####",
    "#....",
    ".###.",
    "....#",
    "....#",
    "####."
  ],
  "Ć": [
    "..#..",
    ".###.",
    "#...#",
    "#....",
    "#....",
    "#...#",
    ".###."
  ],
  "Ń": [
    "..#..",
    "#...#",
    "##..#",
    "#.#.#",
    "#..##",
    "#...#",
    "#...#"
  ],
  "Ó": [
    "..#..",
    ".###.",
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    ".###."
  ],
  "Ł": [
    "#....",
    "#....",
    "#..#.",
    "#.#..",
    "##...",
    "#....",
    "#####"
  ],
  "Ż": [
    "..#..",
    "#####",
    "...#.",
    "..#..",
    ".#...",
    "#....",
    "#####"
  ],
  "Ź": [
    "..#..",
    "#####",
    "...#.",
    "..#..",
    ".#...",
    "#....",
    "#####"
  ],
  "Ą": [
    ".###.",
    "#...#",
    "#####",
    "#...#",
    "#...#",
    "#...#",
    "...#."
  ],
  "Ę": [
    "#####",
    "#....",
    "####.",
    "#....",
    "#####",
    "...#.",
    "..#.."
  ],
  "Ä": [
    ".#.#.",
    ".....",
    ".###.",
    "#...#",
    "#####",
    "#...#",
    "#...#"
  ],
  "Ö": [
    ".#.#.",
    ".....",
    ".###.",
    "#...#",
    "#...#",
    "#...#",
    ".###."
  ],
  "Ü": [
    ".#.#.",
    ".....",
    "#...#",
    "#...#",
    "#...#",
    "#...#",
    ".###."
  ],
  "É": [
    "...#.",
    "..#..",
    "#####",
    "#....",
    "####.",
    "#....",
    "#####"
  ],
  "È": [
    ".#...",
    "..#..",
    "#####",
    "#....",
    "####.",
    "#....",
    "#####"
  ],
  "Ê": [
    "..#..",
    ".#.#.",
    "#####",
    "#....",
    "####.",
    "#....",
    "#####"
  ],
  "-": [
    ".....",
    ".....",
    ".....",
    ".###.",
    ".....",
    ".....",
    "....."
  ],
  "_": [
    ".....",
    ".....",
    ".....",
    ".....",
    ".....",
    ".....",
    "#####"
  ],
  "=": [
    ".....",
    ".....",
    "#####",
    ".....",
    "#####",
    ".....",
    "....."
  ],
  "░": [
    "#.#.#",
    ".#.#.",
    "#.#.#",
    ".#.#.",
    "#.#.#",
    ".#.#.",
    "#.#.#"
  ],
  "▓": [
    "#####",
    "#####",
    "#####",
    "#####",
    "#####",
    "#####",
    "#####"
  ],
  "·": [
    ".....",
    ".....",
    ".....",
    "..#..",
    ".....",
    ".....",
    "....."
  ],
  ".": [
    ".....",
    ".....",
    ".....",
    ".....",
    ".....",
    "..#..",
    "..#.."
  ],
  ",": [
    ".....",
    ".....",
    ".....",
    ".....",
    "..#..",
    "..#..",
    ".#..."
  ],
  ":": [
    ".....",
    "..#..",
    "..#..",
    ".....",
    "..#..",
    "..#..",
    "....."
  ],
  "!": [
    "..#..",
    "..#..",
    "..#..",
    "..#..",
    "..#..",
    ".....",
    "..#.."
  ],
  "?": [
    ".###.",
    "#...#",
    "....#",
    "..##.",
    "..#..",
    ".....",
    "..#.."
  ],
  "/": [
    "....#",
    "....#",
    "...#.",
    "..#..",
    ".#...",
    "#....",
    "#...."
  ],
  "'": [
    "..#..",
    "..#..",
    ".#...",
    ".....",
    ".....",
    ".....",
    "....."
  ],
  "\"": [
    ".#.#.",
    ".#.#.",
    ".....",
    ".....",
    ".....",
    ".....",
    "....."
  ],
  "&": [
    ".##..",
    "#..#.",
    ".##..",
    ".###.",
    "#..#.",
    "#..#.",
    ".##.#"
  ],
  "(": [
    "...#.",
    "..#..",
    ".#...",
    ".#...",
    ".#...",
    "..#..",
    "...#."
  ],
  ")": [
    ".#...",
    "..#..",
    "...#.",
    "...#.",
    "...#.",
    "..#..",
    ".#..."
  ],
  "%": [
    "##..#",
    "##.#.",
    "...#.",
    "..#..",
    ".#...",
    ".#.##",
    "#..##"
  ],
  "+": [
    ".....",
    "..#..",
    "..#..",
    "#####",
    "..#..",
    "..#..",
    "....."
  ],
  "×": [
    ".....",
    "#...#",
    ".#.#.",
    "..#..",
    ".#.#.",
    "#...#",
    "....."
  ]
}

QUESTIONS_DATA = [
  {
    "id": "q1",
    "category": "Kehidupan Sehari-hari",
    "question": "Sebutkan hal yang biasa dilakukan orang saat bangun tidur di pagi hari!",
    "answers": [
      {
        "text": "CEK HP",
        "points": 28,
        "aliases": [
          "hp",
          "handphone",
          "ponsel",
          "notifikasi",
          "wa",
          "whatsapp",
          "scroll"
        ]
      },
      {
        "text": "MINUM AIR",
        "points": 19,
        "aliases": [
          "minum",
          "air putih",
          "kopi",
          "teh"
        ]
      },
      {
        "text": "KE KAMAR MANDI",
        "points": 15,
        "aliases": [
          "mandi",
          "wc",
          "toilet",
          "pipis",
          "buang air",
          "cuci muka",
          "sikat gigi"
        ]
      },
      {
        "text": "BERDOA",
        "points": 11,
        "aliases": [
          "doa",
          "ibadah",
          "sholat",
          "solat",
          "syukur"
        ]
      },
      {
        "text": "MEREGANGKAN",
        "points": 9,
        "aliases": [
          "menguap",
          "ngulet",
          "olahraga",
          "stretching",
          "senam"
        ]
      },
      {
        "text": "RAPIN KASUR",
        "points": 7,
        "aliases": [
          "kasur",
          "tempat tidur",
          "selimut",
          "bantal",
          "beres"
        ]
      },
      {
        "text": "MATIKAN ALARM",
        "points": 6,
        "aliases": [
          "alarm",
          "snooze",
          "jam weker"
        ]
      },
      {
        "text": "LIHAT JAM",
        "points": 5,
        "aliases": [
          "jam",
          "cek waktu",
          "cek jam"
        ]
      }
    ]
  },
  {
    "id": "q2",
    "category": "Kuliner Nusantara",
    "question": "Makanan apa yang paling sering dimakan saat tanggal tua atau akhir bulan?",
    "answers": [
      {
        "text": "MIE INSTAN",
        "points": 32,
        "aliases": [
          "indomie",
          "mie",
          "mi instan",
          "mie goreng",
          "mie kuah",
          "sarimi"
        ]
      },
      {
        "text": "TELUR CEPLOK",
        "points": 18,
        "aliases": [
          "telur",
          "telor",
          "telur dadar",
          "telor ceplok",
          "dadar"
        ]
      },
      {
        "text": "TEMPE TAHU",
        "points": 14,
        "aliases": [
          "tempe",
          "tahu",
          "tahu tempe",
          "oreng tempe"
        ]
      },
      {
        "text": "NASI KECAP",
        "points": 10,
        "aliases": [
          "nasi",
          "kecap",
          "nasi garam",
          "kerupuk"
        ]
      },
      {
        "text": "SARDEN",
        "points": 8,
        "aliases": [
          "ikan kaleng",
          "kornet",
          "abon"
        ]
      },
      {
        "text": "WARTEG",
        "points": 7,
        "aliases": [
          "nasi bungkus",
          "nasi kucing",
          "angkringan"
        ]
      },
      {
        "text": "ROTI TAWAR",
        "points": 6,
        "aliases": [
          "roti",
          "biskuit",
          "sereal"
        ]
      },
      {
        "text": "GORENGAN",
        "points": 5,
        "aliases": [
          "bakwan",
          "pisang goreng",
          "mendoan",
          "cireng"
        ]
      }
    ]
  },
  {
    "id": "q3",
    "category": "Kantor & Kampus",
    "question": "Alasan paling klasik orang terlambat datang ke sekolah atau kantor?",
    "answers": [
      {
        "text": "MACET",
        "points": 30,
        "aliases": [
          "jalan macet",
          "lalu lintas",
          "kendaraan"
        ]
      },
      {
        "text": "BANGUN KESIANGAN",
        "points": 22,
        "aliases": [
          "kesiangan",
          "telat bangun",
          "alarm",
          "ketiduran"
        ]
      },
      {
        "text": "BAN BOCOR",
        "points": 12,
        "aliases": [
          "bocor",
          "ban kempes",
          "motor rusak",
          "mogok",
          "kendaraan rusak"
        ]
      },
      {
        "text": "HUJAN DERAS",
        "points": 10,
        "aliases": [
          "hujan",
          "banjir",
          "cuaca"
        ]
      },
      {
        "text": "SAKIT",
        "points": 8,
        "aliases": [
          "kurang enak badan",
          "pusing",
          "demam",
          "masuk angin"
        ]
      },
      {
        "text": "ANTRE TRANSPORT",
        "points": 7,
        "aliases": [
          "ojol",
          "angkot",
          "kereta",
          "bus",
          "transjakarta"
        ]
      },
      {
        "text": "LUPA KUNCI",
        "points": 6,
        "aliases": [
          "kunci",
          "dompet",
          "hp ketinggalan",
          "balik lagi"
        ]
      },
      {
        "text": "URUSAN KELUARGA",
        "points": 5,
        "aliases": [
          "antar anak",
          "keluarga",
          "orang tua",
          "mendadak"
        ]
      }
    ]
  },
  {
    "id": "q4",
    "category": "Rumah Tangga",
    "question": "Benda apa yang paling sering hilang entah ke mana di dalam rumah?",
    "answers": [
      {
        "text": "REMOTE TV",
        "points": 26,
        "aliases": [
          "remote",
          "remot",
          "remot tv"
        ]
      },
      {
        "text": "KUNCI",
        "points": 20,
        "aliases": [
          "kunci rumah",
          "kunci motor",
          "kunci mobil"
        ]
      },
      {
        "text": "KAOS KAKI",
        "points": 14,
        "aliases": [
          "kaus kaki",
          "sebelah kaos kaki"
        ]
      },
      {
        "text": "CHARGER HP",
        "points": 12,
        "aliases": [
          "charger",
          "casan",
          "kabel",
          "kabel data",
          "pengecas"
        ]
      },
      {
        "text": "PULPEN",
        "points": 9,
        "aliases": [
          "pena",
          "bolpoin",
          "spidol",
          "pensil"
        ]
      },
      {
        "text": "GUNTING",
        "points": 8,
        "aliases": [
          "sisir",
          "korek",
          "gunting kuku"
        ]
      },
      {
        "text": "KACAMATA",
        "points": 6,
        "aliases": [
          "kacamata baca",
          "lensa"
        ]
      },
      {
        "text": "TUPPERWARE",
        "points": 5,
        "aliases": [
          "wadah",
          "kotak makan",
          "tutup botol",
          "sendok"
        ]
      }
    ]
  },
  {
    "id": "q5",
    "category": "Hiburan & Wisata",
    "question": "Apa yang paling dicari orang Indonesia saat berkunjung ke mal?",
    "answers": [
      {
        "text": "MAKAN",
        "points": 28,
        "aliases": [
          "kuliner",
          "makanan",
          "restoran",
          "food court",
          "jajan",
          "ngopi"
        ]
      },
      {
        "text": "BELANJA",
        "points": 21,
        "aliases": [
          "baju",
          "sepatu",
          "shopping",
          "diskon",
          "promo"
        ]
      },
      {
        "text": "NONTON BIOSKOP",
        "points": 15,
        "aliases": [
          "bioskop",
          "film",
          "nonton",
          "xxi",
          "cinema"
        ]
      },
      {
        "text": "NGADEM AC",
        "points": 10,
        "aliases": [
          "adem",
          "ac",
          "dingin",
          "nongkrong",
          "jalan jalan"
        ]
      },
      {
        "text": "MAIN GAME",
        "points": 8,
        "aliases": [
          "timezone",
          "arcade",
          "anak",
          "mainan"
        ]
      },
      {
        "text": "TOILET BERSIH",
        "points": 7,
        "aliases": [
          "toilet",
          "wc",
          "kamar mandi"
        ]
      },
      {
        "text": "MINUM KOPI",
        "points": 6,
        "aliases": [
          "kopi",
          "kafe",
          "boba",
          "es krim",
          "starbucks"
        ]
      },
      {
        "text": "FOTO ESTETIK",
        "points": 5,
        "aliases": [
          "foto",
          "selfie",
          "konten",
          "cuci mata"
        ]
      }
    ]
  },
  {
    "id": "q6",
    "category": "Kebiasaan Unik",
    "question": "Hal apa yang bikin seseorang langsung panik saat keluar rumah?",
    "answers": [
      {
        "text": "HP TINGGAL",
        "points": 30,
        "aliases": [
          "hp",
          "handphone",
          "ponsel",
          "lupa hp"
        ]
      },
      {
        "text": "DOMPET TINGGAL",
        "points": 22,
        "aliases": [
          "dompet",
          "uang",
          "ktp",
          "atm"
        ]
      },
      {
        "text": "KOMPOR NYALA",
        "points": 12,
        "aliases": [
          "kompor",
          "gas",
          "listrik",
          "setrika"
        ]
      },
      {
        "text": "KUNCI TINGGAL",
        "points": 10,
        "aliases": [
          "kunci",
          "pintu belum dikunci",
          "pintu terbuka"
        ]
      },
      {
        "text": "STNK SIM",
        "points": 8,
        "aliases": [
          "stnk",
          "sim",
          "tilang",
          "helm"
        ]
      },
      {
        "text": "PAYUNG",
        "points": 7,
        "aliases": [
          "jas hujan",
          "hujan"
        ]
      },
      {
        "text": "BENSIN HABIS",
        "points": 6,
        "aliases": [
          "bensin",
          "bbm",
          "aki",
          "mogok"
        ]
      },
      {
        "text": "JEMURAN HUJAN",
        "points": 5,
        "aliases": [
          "jemuran",
          "baju jemuran",
          "pakaian"
        ]
      }
    ]
  },
  {
    "id": "q7",
    "category": "Kuliner Malam",
    "question": "Makanan kaki lima apa yang paling enak dimakan malam hari?",
    "answers": [
      {
        "text": "NASI GORENG",
        "points": 26,
        "aliases": [
          "nasgor"
        ]
      },
      {
        "text": "MARTABAK",
        "points": 19,
        "aliases": [
          "terang bulan",
          "martabak manis",
          "martabak telur"
        ]
      },
      {
        "text": "SATE AYAM",
        "points": 15,
        "aliases": [
          "sate",
          "sate madura",
          "sate kambing"
        ]
      },
      {
        "text": "MIE TEK-TEK",
        "points": 11,
        "aliases": [
          "mie jawa",
          "mie godog",
          "mie goreng tek tek",
          "bakmi"
        ]
      },
      {
        "text": "BAKSO",
        "points": 9,
        "aliases": [
          "mie ayam",
          "cuanki",
          "soto"
        ]
      },
      {
        "text": "ROTI BAKAR",
        "points": 8,
        "aliases": [
          "jagung bakar",
          "pisang bakar",
          "seblak"
        ]
      },
      {
        "text": "PECEL LELE",
        "points": 7,
        "aliases": [
          "ayam goreng",
          "lamongan",
          "lalapan"
        ]
      },
      {
        "text": "BUBUR KACANG",
        "points": 5,
        "aliases": [
          "ketan susu",
          "angringan",
          "wedang ronde",
          "nasi uduk"
        ]
      }
    ]
  },
  {
    "id": "q8",
    "category": "Teknologi",
    "question": "Aplikasi apa yang pertama kali dibuka saat koneksi internet baru nyala?",
    "answers": [
      {
        "text": "WHATSAPP",
        "points": 30,
        "aliases": [
          "wa",
          "chat",
          "pesan"
        ]
      },
      {
        "text": "INSTAGRAM",
        "points": 19,
        "aliases": [
          "ig",
          "insta"
        ]
      },
      {
        "text": "TIKTOK",
        "points": 15,
        "aliases": [
          "tt",
          "video pendek"
        ]
      },
      {
        "text": "YOUTUBE",
        "points": 10,
        "aliases": [
          "yt",
          "video"
        ]
      },
      {
        "text": "GAME ONLINE",
        "points": 8,
        "aliases": [
          "game",
          "ml",
          "mobile legends",
          "ff",
          "pubg"
        ]
      },
      {
        "text": "MARKETPLACE",
        "points": 7,
        "aliases": [
          "shopee",
          "tokopedia",
          "belanja online",
          "olshop"
        ]
      },
      {
        "text": "X TWITTER",
        "points": 6,
        "aliases": [
          "twitter",
          "x",
          "threads"
        ]
      },
      {
        "text": "EMAIL KERJA",
        "points": 5,
        "aliases": [
          "email",
          "gmail",
          "slack",
          "telegram"
        ]
      }
    ]
  },
  {
    "id": "q9",
    "category": "Gaya Hidup",
    "question": "Hadiah apa yang paling sering diberikan saat teman ulang tahun?",
    "answers": [
      {
        "text": "KUE ULTAH",
        "points": 24,
        "aliases": [
          "kue",
          "roti",
          "cake",
          "brownies"
        ]
      },
      {
        "text": "BAJU KAOS",
        "points": 18,
        "aliases": [
          "baju",
          "kaos",
          "kemeja",
          "jaket",
          "hoodie"
        ]
      },
      {
        "text": "PARFUM",
        "points": 15,
        "aliases": [
          "minyak wangi",
          "cologne"
        ]
      },
      {
        "text": "JAM TANGAN",
        "points": 12,
        "aliases": [
          "jam",
          "smartwatch"
        ]
      },
      {
        "text": "SEPATU TAS",
        "points": 10,
        "aliases": [
          "sepatu",
          "tas",
          "dompet",
          "sandal"
        ]
      },
      {
        "text": "VOUCHER UANG",
        "points": 9,
        "aliases": [
          "uang",
          "transfer",
          "amplop",
          "saldo",
          "voucher"
        ]
      },
      {
        "text": "BUNGA COKLAT",
        "points": 7,
        "aliases": [
          "bunga",
          "coklat",
          "cokelat",
          "buket"
        ]
      },
      {
        "text": "MUG TUMBLER",
        "points": 5,
        "aliases": [
          "gelas",
          "tumbler",
          "botol minum",
          "skincare"
        ]
      }
    ]
  },
  {
    "id": "q10",
    "category": "Olahraga & Sehat",
    "question": "Alasan orang gagal konsisten diet padahal sudah niat dari Senin?",
    "answers": [
      {
        "text": "GODAAN MAKAN",
        "points": 28,
        "aliases": [
          "makanan enak",
          "lapar",
          "laper",
          "gorengan",
          "ngemil",
          "godaan"
        ]
      },
      {
        "text": "DIAJAK TEMAN",
        "points": 20,
        "aliases": [
          "teman",
          "nongkrong",
          "traktiran",
          "makan bareng",
          "bukber"
        ]
      },
      {
        "text": "MALAS",
        "points": 14,
        "aliases": [
          "mager",
          "malas olahraga",
          "capek"
        ]
      },
      {
        "text": "STRES KERJA",
        "points": 10,
        "aliases": [
          "stres",
          "banyak pikiran",
          "bosen",
          "galau"
        ]
      },
      {
        "text": "MAHAL",
        "points": 9,
        "aliases": [
          "biaya",
          "makanan sehat mahal",
          "hemat"
        ]
      },
      {
        "text": "LUPA NIAT",
        "points": 7,
        "aliases": [
          "lupa",
          "tidak sabar",
          "besok aja"
        ]
      },
      {
        "text": "DISKON PROMO",
        "points": 7,
        "aliases": [
          "promo",
          "diskon",
          "gofood",
          "grabfood",
          "shopeefood"
        ]
      },
      {
        "text": "CHEAT DAY",
        "points": 5,
        "aliases": [
          "libur",
          "akhir pekan",
          "weekend",
          "keluarga"
        ]
      }
    ]
  },
  {
    "id": "q11",
    "category": "Wisata Indonesia",
    "question": "Oleh-oleh khas daerah yang paling sering dibawa pulang saat liburan?",
    "answers": [
      {
        "text": "KUE KHAS",
        "points": 25,
        "aliases": [
          "bakpia",
          "bika ambon",
          "bolu",
          "lapis",
          "pempek",
          "makanan"
        ]
      },
      {
        "text": "KAOS DAERAH",
        "points": 20,
        "aliases": [
          "baju",
          "kaos",
          "batik",
          "jogger",
          "dagadu"
        ]
      },
      {
        "text": "GANTUNGAN",
        "points": 15,
        "aliases": [
          "gantungan kunci",
          "magnet",
          "suvenir",
          "souvenir"
        ]
      },
      {
        "text": "KERIPIK",
        "points": 11,
        "aliases": [
          "kripik",
          "snack",
          "jajanan",
          "dodol",
          "pia"
        ]
      },
      {
        "text": "KOPI LOKAL",
        "points": 9,
        "aliases": [
          "kopi",
          "teh",
          "minuman"
        ]
      },
      {
        "text": "BUAH TANGAN",
        "points": 8,
        "aliases": [
          "buah",
          "apel",
          "salak",
          "durian",
          "mangga"
        ]
      },
      {
        "text": "SAMBAL KHAS",
        "points": 7,
        "aliases": [
          "sambal",
          "abon",
          "bumbu",
          "petis",
          "terasi"
        ]
      },
      {
        "text": "KAIN TENUN",
        "points": 5,
        "aliases": [
          "kain",
          "songket",
          "selendang",
          "tas rotan",
          "ukiran"
        ]
      }
    ]
  },
  {
    "id": "q12",
    "category": "Kondangan",
    "question": "Hal yang paling dicari tamu saat datang ke acara pernikahan?",
    "answers": [
      {
        "text": "MAKANAN",
        "points": 36,
        "aliases": [
          "makan",
          "prasmanan",
          "kambing guling",
          "zuppa soup",
          "bakso",
          "es krim"
        ]
      },
      {
        "text": "FOTO BARENG",
        "points": 17,
        "aliases": [
          "foto",
          "photobooth",
          "selfie",
          "ngobrol"
        ]
      },
      {
        "text": "SOUVENIR",
        "points": 12,
        "aliases": [
          "suvenir",
          "hadiah",
          "bingkisan"
        ]
      },
      {
        "text": "KETEMU TEMAN",
        "points": 10,
        "aliases": [
          "teman",
          "reuni",
          "silaturahmi",
          "sodara"
        ]
      },
      {
        "text": "PENGANTIN",
        "points": 8,
        "aliases": [
          "salaman",
          "ucapan selamat",
          "pelaminan"
        ]
      },
      {
        "text": "JODOH",
        "points": 7,
        "aliases": [
          "gebetan",
          "pacar",
          "kenalan"
        ]
      },
      {
        "text": "ES KRIM",
        "points": 6,
        "aliases": [
          "dessert",
          "pudding",
          "buah",
          "minuman"
        ]
      },
      {
        "text": "HIBURAN MUSIK",
        "points": 4,
        "aliases": [
          "musik",
          "band",
          "lagu",
          "nyanyi",
          "dangdut",
          "ac dingin"
        ]
      }
    ]
  },
  {
    "id": "q13",
    "category": "Klasik Studio",
    "question": "Sebutkan alasan utama orang suka begadang sampai tengah malam!",
    "answers": [
      {
        "text": "MAIN HP",
        "points": 25,
        "aliases": [
          "scroll",
          "sosmed",
          "tiktok",
          "instagram",
          "hp"
        ]
      },
      {
        "text": "MAIN GAME",
        "points": 19,
        "aliases": [
          "game",
          "mabar",
          "push rank",
          "ps"
        ]
      },
      {
        "text": "KERJA LEMBUR",
        "points": 15,
        "aliases": [
          "kerja",
          "tugas",
          "deadline",
          "skripsi",
          "belajar"
        ]
      },
      {
        "text": "NONTON FILM",
        "points": 12,
        "aliases": [
          "film",
          "drakor",
          "netflix",
          "bola",
          "series",
          "youtube"
        ]
      },
      {
        "text": "INSOMNIA",
        "points": 10,
        "aliases": [
          "susah tidur",
          "overthinking",
          "mikir",
          "minum kopi"
        ]
      },
      {
        "text": "NONGKRONG",
        "points": 8,
        "aliases": [
          "ngopi",
          "ngobrol",
          "teman",
          "makan"
        ]
      },
      {
        "text": "SUASANA SEPI",
        "points": 6,
        "aliases": [
          "tenang",
          "nyaman",
          "me time",
          "sunyi"
        ]
      },
      {
        "text": "TIDUR SIANG",
        "points": 5,
        "aliases": [
          "kebanyakan tidur siang",
          "kopi",
          "energi"
        ]
      }
    ]
  },
  {
    "id": "q14",
    "category": "Belanja & Uang",
    "question": "Apa yang langsung dibeli begitu gajian baru masuk ke rekening?",
    "answers": [
      {
        "text": "BAYAR TAGIHAN",
        "points": 28,
        "aliases": [
          "tagihan",
          "hutang",
          "utang",
          "cicilan",
          "listrik",
          "kos",
          "wifi"
        ]
      },
      {
        "text": "MAKAN ENAK",
        "points": 20,
        "aliases": [
          "makan",
          "self reward",
          "jajan",
          "traktir",
          "restoran"
        ]
      },
      {
        "text": "BELANJA BULAN",
        "points": 15,
        "aliases": [
          "sembako",
          "kebutuhan",
          "groceries",
          "supermarket",
          "beras"
        ]
      },
      {
        "text": "TABUNGAN",
        "points": 11,
        "aliases": [
          "nabung",
          "investasi",
          "emas",
          "transfer orang tua"
        ]
      },
      {
        "text": "BELI BAJU",
        "points": 8,
        "aliases": [
          "checkout",
          "shopee",
          "sepatu",
          "skincare",
          "baju"
        ]
      },
      {
        "text": "ISI BENSIN",
        "points": 7,
        "aliases": [
          "bensin",
          "bbm",
          "kuota",
          "pulsa"
        ]
      },
      {
        "text": "KIRIM ORTU",
        "points": 6,
        "aliases": [
          "orang tua",
          "keluarga",
          "sedekah",
          "zakat",
          "adik"
        ]
      },
      {
        "text": "NONTON HIBURAN",
        "points": 5,
        "aliases": [
          "liburan",
          "bioskop",
          "konser",
          "langganan",
          "netflix"
        ]
      }
    ]
  }
]

FAST_MONEY_SETS = [
  {
    "id": "fm1",
    "title": "Set 1 — Klasik Nusantara",
    "questions": [
      {
        "id": "fm1_1",
        "question": "Sebutkan minuman panas favorit saat hujan turun!",
        "answers": [
          {
            "text": "KOPI",
            "points": 34,
            "aliases": [
              "kopi hitam",
              "kopi susu",
              "tubruk"
            ]
          },
          {
            "text": "TEH HANGAT",
            "points": 28,
            "aliases": [
              "teh",
              "teh manis",
              "teh tawar"
            ]
          },
          {
            "text": "WEDANG JAHE",
            "points": 16,
            "aliases": [
              "jahe",
              "bandrek",
              "bajigur",
              "sekoteng"
            ]
          },
          {
            "text": "COKLAT",
            "points": 12,
            "aliases": [
              "coklat panas",
              "cokelat",
              "milo",
              "susu coklat"
            ]
          },
          {
            "text": "SUSU HANGAT",
            "points": 10,
            "aliases": [
              "susu",
              "stmc",
              "jahe susu"
            ]
          }
        ]
      },
      {
        "id": "fm1_2",
        "question": "Sebutkan nama kota di Indonesia yang terkenal wisata kulinernya!",
        "answers": [
          {
            "text": "BANDUNG",
            "points": 30,
            "aliases": [
              "bdg"
            ]
          },
          {
            "text": "YOGYAKARTA",
            "points": 28,
            "aliases": [
              "jogja",
              "yogya",
              "djogja"
            ]
          },
          {
            "text": "SEMARANG",
            "points": 14,
            "aliases": []
          },
          {
            "text": "SOLO",
            "points": 12,
            "aliases": [
              "surakarta"
            ]
          },
          {
            "text": "SURABAYA",
            "points": 10,
            "aliases": [
              "sby"
            ]
          },
          {
            "text": "PADANG",
            "points": 6,
            "aliases": [
              "makassar",
              "medan",
              "palembang"
            ]
          }
        ]
      },
      {
        "id": "fm1_3",
        "question": "Berapa jam ideal waktu tidur orang dewasa setiap malam?",
        "answers": [
          {
            "text": "8 JAM",
            "points": 42,
            "aliases": [
              "8",
              "delapan",
              "delapan jam"
            ]
          },
          {
            "text": "7 JAM",
            "points": 28,
            "aliases": [
              "7",
              "tujuh",
              "tujuh jam"
            ]
          },
          {
            "text": "6 JAM",
            "points": 18,
            "aliases": [
              "6",
              "enam",
              "enam jam"
            ]
          },
          {
            "text": "9 JAM",
            "points": 8,
            "aliases": [
              "9",
              "sembilan"
            ]
          },
          {
            "text": "5 JAM",
            "points": 4,
            "aliases": [
              "5",
              "lima"
            ]
          }
        ]
      },
      {
        "id": "fm1_4",
        "question": "Sebutkan buah yang kulitnya berwarna kuning saat matang!",
        "answers": [
          {
            "text": "PISANG",
            "points": 48,
            "aliases": []
          },
          {
            "text": "MANGGA",
            "points": 20,
            "aliases": []
          },
          {
            "text": "NANAS",
            "points": 14,
            "aliases": []
          },
          {
            "text": "LEMON",
            "points": 10,
            "aliases": [
              "jeruk",
              "belimbing"
            ]
          },
          {
            "text": "PEPAYA",
            "points": 8,
            "aliases": [
              "melon",
              "durian"
            ]
          }
        ]
      },
      {
        "id": "fm1_5",
        "question": "Sebutkan warna yang paling sering dipakai untuk mobil di jalanan!",
        "answers": [
          {
            "text": "HITAM",
            "points": 36,
            "aliases": [
              "black"
            ]
          },
          {
            "text": "PUTIH",
            "points": 32,
            "aliases": [
              "white"
            ]
          },
          {
            "text": "SILVER",
            "points": 16,
            "aliases": [
              "perak",
              "abu",
              "abu abu"
            ]
          },
          {
            "text": "MERAH",
            "points": 10,
            "aliases": [
              "red"
            ]
          },
          {
            "text": "BIRU",
            "points": 6,
            "aliases": [
              "blue"
            ]
          }
        ]
      }
    ]
  },
  {
    "id": "fm2",
    "title": "Set 2 — Harian & Santai",
    "questions": [
      {
        "id": "fm2_1",
        "question": "Sebutkan lauk pendamping yang hampir selalu ada bersama nasi goreng!",
        "answers": [
          {
            "text": "TELUR",
            "points": 40,
            "aliases": [
              "telor",
              "ceplok",
              "dadar"
            ]
          },
          {
            "text": "KERUPUK",
            "points": 26,
            "aliases": [
              "krupuk",
              "emping"
            ]
          },
          {
            "text": "AYAM SUWIR",
            "points": 16,
            "aliases": [
              "ayam",
              "sosis",
              "bakso"
            ]
          },
          {
            "text": "TIMUN",
            "points": 10,
            "aliases": [
              "acar",
              "tomat"
            ]
          },
          {
            "text": "BAWANG GOR",
            "points": 8,
            "aliases": [
              "bawang goreng",
              "sambal"
            ]
          }
        ]
      },
      {
        "id": "fm2_2",
        "question": "Sebutkan hewan yang sering dipelihara di rumah!",
        "answers": [
          {
            "text": "KUCING",
            "points": 46,
            "aliases": [
              "cat"
            ]
          },
          {
            "text": "ANJING",
            "points": 24,
            "aliases": [
              "dog"
            ]
          },
          {
            "text": "IKAN",
            "points": 14,
            "aliases": [
              "cupang",
              "koi",
              "akuarium"
            ]
          },
          {
            "text": "BURUNG",
            "points": 10,
            "aliases": [
              "lovebird",
              "kenari"
            ]
          },
          {
            "text": "HAMSTER",
            "points": 6,
            "aliases": [
              "kelinci",
              "kura kura"
            ]
          }
        ]
      },
      {
        "id": "fm2_3",
        "question": "Sebutkan bagian tubuh yang paling sering pegal setelah kerja!",
        "answers": [
          {
            "text": "PUNGGUNG",
            "points": 34,
            "aliases": [
              "pinggang",
              "belakang"
            ]
          },
          {
            "text": "LEHER",
            "points": 26,
            "aliases": [
              "tengkuk"
            ]
          },
          {
            "text": "BAHU",
            "points": 18,
            "aliases": [
              "pundak"
            ]
          },
          {
            "text": "KAKI",
            "points": 14,
            "aliases": [
              "betis",
              "telapak"
            ]
          },
          {
            "text": "MATA",
            "points": 8,
            "aliases": [
              "kepala",
              "tangan"
            ]
          }
        ]
      },
      {
        "id": "fm2_4",
        "question": "Sebutkan benda yang wajib dibawa saat pergi ke pantai!",
        "answers": [
          {
            "text": "KACAMATA",
            "points": 32,
            "aliases": [
              "kacamata hitam",
              "sunglasses"
            ]
          },
          {
            "text": "SUNSCREEN",
            "points": 26,
            "aliases": [
              "sunblock",
              "tabir surya"
            ]
          },
          {
            "text": "SANDAL",
            "points": 18,
            "aliases": [
              "sendal",
              "jepit"
            ]
          },
          {
            "text": "TOPI",
            "points": 14,
            "aliases": [
              "baju ganti",
              "handuk"
            ]
          },
          {
            "text": "KAMERA HP",
            "points": 10,
            "aliases": [
              "hp",
              "kamera",
              "tikar"
            ]
          }
        ]
      },
      {
        "id": "fm2_5",
        "question": "Sebutkan nama hari yang paling ditunggu pekerja kantoran!",
        "answers": [
          {
            "text": "SABTU",
            "points": 38,
            "aliases": [
              "weekend"
            ]
          },
          {
            "text": "JUMAT",
            "points": 32,
            "aliases": [
              "tgif"
            ]
          },
          {
            "text": "MINGGU",
            "points": 22,
            "aliases": [
              "ahad"
            ]
          },
          {
            "text": "SENIN",
            "points": 5,
            "aliases": []
          },
          {
            "text": "KAMIS",
            "points": 3,
            "aliases": []
          }
        ]
      }
    ]
  }
]

QUESTIONS_BY_LANG: Dict[str, List[dict]] = {
  "id": [
    {
      "id": "q1",
      "category": "Kehidupan Sehari-hari",
      "question": "Sebutkan hal yang biasa dilakukan orang saat bangun tidur di pagi hari!",
      "answers": [
        {
          "text": "CEK HP",
          "points": 28,
          "aliases": [
            "hp",
            "handphone",
            "ponsel",
            "notifikasi",
            "wa",
            "whatsapp",
            "scroll"
          ]
        },
        {
          "text": "MINUM AIR",
          "points": 19,
          "aliases": [
            "minum",
            "air putih",
            "kopi",
            "teh"
          ]
        },
        {
          "text": "KE KAMAR MANDI",
          "points": 15,
          "aliases": [
            "mandi",
            "wc",
            "toilet",
            "pipis",
            "buang air",
            "cuci muka",
            "sikat gigi"
          ]
        },
        {
          "text": "BERDOA",
          "points": 11,
          "aliases": [
            "doa",
            "ibadah",
            "sholat",
            "solat",
            "syukur"
          ]
        },
        {
          "text": "MEREGANGKAN",
          "points": 9,
          "aliases": [
            "menguap",
            "ngulet",
            "olahraga",
            "stretching",
            "senam"
          ]
        },
        {
          "text": "RAPIN KASUR",
          "points": 7,
          "aliases": [
            "kasur",
            "tempat tidur",
            "selimut",
            "bantal",
            "beres"
          ]
        },
        {
          "text": "MATIKAN ALARM",
          "points": 6,
          "aliases": [
            "alarm",
            "snooze",
            "jam weker"
          ]
        },
        {
          "text": "LIHAT JAM",
          "points": 5,
          "aliases": [
            "jam",
            "cek waktu",
            "cek jam"
          ]
        }
      ]
    },
    {
      "id": "q2",
      "category": "Kuliner Nusantara",
      "question": "Makanan apa yang paling sering dimakan saat tanggal tua atau akhir bulan?",
      "answers": [
        {
          "text": "MIE INSTAN",
          "points": 32,
          "aliases": [
            "indomie",
            "mie",
            "mi instan",
            "mie goreng",
            "mie kuah",
            "sarimi"
          ]
        },
        {
          "text": "TELUR CEPLOK",
          "points": 18,
          "aliases": [
            "telur",
            "telor",
            "telur dadar",
            "telor ceplok",
            "dadar"
          ]
        },
        {
          "text": "TEMPE TAHU",
          "points": 14,
          "aliases": [
            "tempe",
            "tahu",
            "tahu tempe",
            "oreng tempe"
          ]
        },
        {
          "text": "NASI KECAP",
          "points": 10,
          "aliases": [
            "nasi",
            "kecap",
            "nasi garam",
            "kerupuk"
          ]
        },
        {
          "text": "SARDEN",
          "points": 8,
          "aliases": [
            "ikan kaleng",
            "kornet",
            "abon"
          ]
        },
        {
          "text": "WARTEG",
          "points": 7,
          "aliases": [
            "nasi bungkus",
            "nasi kucing",
            "angkringan"
          ]
        },
        {
          "text": "ROTI TAWAR",
          "points": 6,
          "aliases": [
            "roti",
            "biskuit",
            "sereal"
          ]
        },
        {
          "text": "GORENGAN",
          "points": 5,
          "aliases": [
            "bakwan",
            "pisang goreng",
            "mendoan",
            "cireng"
          ]
        }
      ]
    },
    {
      "id": "q3",
      "category": "Kantor & Kampus",
      "question": "Alasan paling klasik orang terlambat datang ke sekolah atau kantor?",
      "answers": [
        {
          "text": "MACET",
          "points": 30,
          "aliases": [
            "jalan macet",
            "lalu lintas",
            "kendaraan"
          ]
        },
        {
          "text": "BANGUN KESIANGAN",
          "points": 22,
          "aliases": [
            "kesiangan",
            "telat bangun",
            "alarm",
            "ketiduran"
          ]
        },
        {
          "text": "BAN BOCOR",
          "points": 12,
          "aliases": [
            "bocor",
            "ban kempes",
            "motor rusak",
            "mogok",
            "kendaraan rusak"
          ]
        },
        {
          "text": "HUJAN DERAS",
          "points": 10,
          "aliases": [
            "hujan",
            "banjir",
            "cuaca"
          ]
        },
        {
          "text": "SAKIT",
          "points": 8,
          "aliases": [
            "kurang enak badan",
            "pusing",
            "demam",
            "masuk angin"
          ]
        },
        {
          "text": "ANTRE TRANSPORT",
          "points": 7,
          "aliases": [
            "ojol",
            "angkot",
            "kereta",
            "bus",
            "transjakarta"
          ]
        },
        {
          "text": "LUPA KUNCI",
          "points": 6,
          "aliases": [
            "kunci",
            "dompet",
            "hp ketinggalan",
            "balik lagi"
          ]
        },
        {
          "text": "URUSAN KELUARGA",
          "points": 5,
          "aliases": [
            "antar anak",
            "keluarga",
            "orang tua",
            "mendadak"
          ]
        }
      ]
    },
    {
      "id": "q4",
      "category": "Rumah Tangga",
      "question": "Benda apa yang paling sering hilang entah ke mana di dalam rumah?",
      "answers": [
        {
          "text": "REMOTE TV",
          "points": 26,
          "aliases": [
            "remote",
            "remot",
            "remot tv"
          ]
        },
        {
          "text": "KUNCI",
          "points": 20,
          "aliases": [
            "kunci rumah",
            "kunci motor",
            "kunci mobil"
          ]
        },
        {
          "text": "KAOS KAKI",
          "points": 14,
          "aliases": [
            "kaus kaki",
            "sebelah kaos kaki"
          ]
        },
        {
          "text": "CHARGER HP",
          "points": 12,
          "aliases": [
            "charger",
            "casan",
            "kabel",
            "kabel data",
            "pengecas"
          ]
        },
        {
          "text": "PULPEN",
          "points": 9,
          "aliases": [
            "pena",
            "bolpoin",
            "spidol",
            "pensil"
          ]
        },
        {
          "text": "GUNTING",
          "points": 8,
          "aliases": [
            "sisir",
            "korek",
            "gunting kuku"
          ]
        },
        {
          "text": "KACAMATA",
          "points": 6,
          "aliases": [
            "kacamata baca",
            "lensa"
          ]
        },
        {
          "text": "TUPPERWARE",
          "points": 5,
          "aliases": [
            "wadah",
            "kotak makan",
            "tutup botol",
            "sendok"
          ]
        }
      ]
    },
    {
      "id": "q5",
      "category": "Hiburan & Wisata",
      "question": "Apa yang paling dicari orang Indonesia saat berkunjung ke mal?",
      "answers": [
        {
          "text": "MAKAN",
          "points": 28,
          "aliases": [
            "kuliner",
            "makanan",
            "restoran",
            "food court",
            "jajan",
            "ngopi"
          ]
        },
        {
          "text": "BELANJA",
          "points": 21,
          "aliases": [
            "baju",
            "sepatu",
            "shopping",
            "diskon",
            "promo"
          ]
        },
        {
          "text": "NONTON BIOSKOP",
          "points": 15,
          "aliases": [
            "bioskop",
            "film",
            "nonton",
            "xxi",
            "cinema"
          ]
        },
        {
          "text": "NGADEM AC",
          "points": 10,
          "aliases": [
            "adem",
            "ac",
            "dingin",
            "nongkrong",
            "jalan jalan"
          ]
        },
        {
          "text": "MAIN GAME",
          "points": 8,
          "aliases": [
            "timezone",
            "arcade",
            "anak",
            "mainan"
          ]
        },
        {
          "text": "TOILET BERSIH",
          "points": 7,
          "aliases": [
            "toilet",
            "wc",
            "kamar mandi"
          ]
        },
        {
          "text": "MINUM KOPI",
          "points": 6,
          "aliases": [
            "kopi",
            "kafe",
            "boba",
            "es krim",
            "starbucks"
          ]
        },
        {
          "text": "FOTO ESTETIK",
          "points": 5,
          "aliases": [
            "foto",
            "selfie",
            "konten",
            "cuci mata"
          ]
        }
      ]
    },
    {
      "id": "q6",
      "category": "Kebiasaan Unik",
      "question": "Hal apa yang bikin seseorang langsung panik saat keluar rumah?",
      "answers": [
        {
          "text": "HP TINGGAL",
          "points": 30,
          "aliases": [
            "hp",
            "handphone",
            "ponsel",
            "lupa hp"
          ]
        },
        {
          "text": "DOMPET TINGGAL",
          "points": 22,
          "aliases": [
            "dompet",
            "uang",
            "ktp",
            "atm"
          ]
        },
        {
          "text": "KOMPOR NYALA",
          "points": 12,
          "aliases": [
            "kompor",
            "gas",
            "listrik",
            "setrika"
          ]
        },
        {
          "text": "KUNCI TINGGAL",
          "points": 10,
          "aliases": [
            "kunci",
            "pintu belum dikunci",
            "pintu terbuka"
          ]
        },
        {
          "text": "STNK SIM",
          "points": 8,
          "aliases": [
            "stnk",
            "sim",
            "tilang",
            "helm"
          ]
        },
        {
          "text": "PAYUNG",
          "points": 7,
          "aliases": [
            "jas hujan",
            "hujan"
          ]
        },
        {
          "text": "BENSIN HABIS",
          "points": 6,
          "aliases": [
            "bensin",
            "bbm",
            "aki",
            "mogok"
          ]
        },
        {
          "text": "JEMURAN HUJAN",
          "points": 5,
          "aliases": [
            "jemuran",
            "baju jemuran",
            "pakaian"
          ]
        }
      ]
    },
    {
      "id": "q7",
      "category": "Kuliner Malam",
      "question": "Makanan kaki lima apa yang paling enak dimakan malam hari?",
      "answers": [
        {
          "text": "NASI GORENG",
          "points": 26,
          "aliases": [
            "nasgor"
          ]
        },
        {
          "text": "MARTABAK",
          "points": 19,
          "aliases": [
            "terang bulan",
            "martabak manis",
            "martabak telur"
          ]
        },
        {
          "text": "SATE AYAM",
          "points": 15,
          "aliases": [
            "sate",
            "sate madura",
            "sate kambing"
          ]
        },
        {
          "text": "MIE TEK-TEK",
          "points": 11,
          "aliases": [
            "mie jawa",
            "mie godog",
            "mie goreng tek tek",
            "bakmi"
          ]
        },
        {
          "text": "BAKSO",
          "points": 9,
          "aliases": [
            "mie ayam",
            "cuanki",
            "soto"
          ]
        },
        {
          "text": "ROTI BAKAR",
          "points": 8,
          "aliases": [
            "jagung bakar",
            "pisang bakar",
            "seblak"
          ]
        },
        {
          "text": "PECEL LELE",
          "points": 7,
          "aliases": [
            "ayam goreng",
            "lamongan",
            "lalapan"
          ]
        },
        {
          "text": "BUBUR KACANG",
          "points": 5,
          "aliases": [
            "ketan susu",
            "angringan",
            "wedang ronde",
            "nasi uduk"
          ]
        }
      ]
    },
    {
      "id": "q8",
      "category": "Teknologi",
      "question": "Aplikasi apa yang pertama kali dibuka saat koneksi internet baru nyala?",
      "answers": [
        {
          "text": "WHATSAPP",
          "points": 30,
          "aliases": [
            "wa",
            "chat",
            "pesan"
          ]
        },
        {
          "text": "INSTAGRAM",
          "points": 19,
          "aliases": [
            "ig",
            "insta"
          ]
        },
        {
          "text": "TIKTOK",
          "points": 15,
          "aliases": [
            "tt",
            "video pendek"
          ]
        },
        {
          "text": "YOUTUBE",
          "points": 10,
          "aliases": [
            "yt",
            "video"
          ]
        },
        {
          "text": "GAME ONLINE",
          "points": 8,
          "aliases": [
            "game",
            "ml",
            "mobile legends",
            "ff",
            "pubg"
          ]
        },
        {
          "text": "MARKETPLACE",
          "points": 7,
          "aliases": [
            "shopee",
            "tokopedia",
            "belanja online",
            "olshop"
          ]
        },
        {
          "text": "X TWITTER",
          "points": 6,
          "aliases": [
            "twitter",
            "x",
            "threads"
          ]
        },
        {
          "text": "EMAIL KERJA",
          "points": 5,
          "aliases": [
            "email",
            "gmail",
            "slack",
            "telegram"
          ]
        }
      ]
    },
    {
      "id": "q9",
      "category": "Gaya Hidup",
      "question": "Hadiah apa yang paling sering diberikan saat teman ulang tahun?",
      "answers": [
        {
          "text": "KUE ULTAH",
          "points": 24,
          "aliases": [
            "kue",
            "roti",
            "cake",
            "brownies"
          ]
        },
        {
          "text": "BAJU KAOS",
          "points": 18,
          "aliases": [
            "baju",
            "kaos",
            "kemeja",
            "jaket",
            "hoodie"
          ]
        },
        {
          "text": "PARFUM",
          "points": 15,
          "aliases": [
            "minyak wangi",
            "cologne"
          ]
        },
        {
          "text": "JAM TANGAN",
          "points": 12,
          "aliases": [
            "jam",
            "smartwatch"
          ]
        },
        {
          "text": "SEPATU TAS",
          "points": 10,
          "aliases": [
            "sepatu",
            "tas",
            "dompet",
            "sandal"
          ]
        },
        {
          "text": "VOUCHER UANG",
          "points": 9,
          "aliases": [
            "uang",
            "transfer",
            "amplop",
            "saldo",
            "voucher"
          ]
        },
        {
          "text": "BUNGA COKLAT",
          "points": 7,
          "aliases": [
            "bunga",
            "coklat",
            "cokelat",
            "buket"
          ]
        },
        {
          "text": "MUG TUMBLER",
          "points": 5,
          "aliases": [
            "gelas",
            "tumbler",
            "botol minum",
            "skincare"
          ]
        }
      ]
    },
    {
      "id": "q10",
      "category": "Olahraga & Sehat",
      "question": "Alasan orang gagal konsisten diet padahal sudah niat dari Senin?",
      "answers": [
        {
          "text": "GODAAN MAKAN",
          "points": 28,
          "aliases": [
            "makanan enak",
            "lapar",
            "laper",
            "gorengan",
            "ngemil",
            "godaan"
          ]
        },
        {
          "text": "DIAJAK TEMAN",
          "points": 20,
          "aliases": [
            "teman",
            "nongkrong",
            "traktiran",
            "makan bareng",
            "bukber"
          ]
        },
        {
          "text": "MALAS",
          "points": 14,
          "aliases": [
            "mager",
            "malas olahraga",
            "capek"
          ]
        },
        {
          "text": "STRES KERJA",
          "points": 10,
          "aliases": [
            "stres",
            "banyak pikiran",
            "bosen",
            "galau"
          ]
        },
        {
          "text": "MAHAL",
          "points": 9,
          "aliases": [
            "biaya",
            "makanan sehat mahal",
            "hemat"
          ]
        },
        {
          "text": "LUPA NIAT",
          "points": 7,
          "aliases": [
            "lupa",
            "tidak sabar",
            "besok aja"
          ]
        },
        {
          "text": "DISKON PROMO",
          "points": 7,
          "aliases": [
            "promo",
            "diskon",
            "gofood",
            "grabfood",
            "shopeefood"
          ]
        },
        {
          "text": "CHEAT DAY",
          "points": 5,
          "aliases": [
            "libur",
            "akhir pekan",
            "weekend",
            "keluarga"
          ]
        }
      ]
    },
    {
      "id": "q11",
      "category": "Wisata Indonesia",
      "question": "Oleh-oleh khas daerah yang paling sering dibawa pulang saat liburan?",
      "answers": [
        {
          "text": "KUE KHAS",
          "points": 25,
          "aliases": [
            "bakpia",
            "bika ambon",
            "bolu",
            "lapis",
            "pempek",
            "makanan"
          ]
        },
        {
          "text": "KAOS DAERAH",
          "points": 20,
          "aliases": [
            "baju",
            "kaos",
            "batik",
            "jogger",
            "dagadu"
          ]
        },
        {
          "text": "GANTUNGAN",
          "points": 15,
          "aliases": [
            "gantungan kunci",
            "magnet",
            "suvenir",
            "souvenir"
          ]
        },
        {
          "text": "KERIPIK",
          "points": 11,
          "aliases": [
            "kripik",
            "snack",
            "jajanan",
            "dodol",
            "pia"
          ]
        },
        {
          "text": "KOPI LOKAL",
          "points": 9,
          "aliases": [
            "kopi",
            "teh",
            "minuman"
          ]
        },
        {
          "text": "BUAH TANGAN",
          "points": 8,
          "aliases": [
            "buah",
            "apel",
            "salak",
            "durian",
            "mangga"
          ]
        },
        {
          "text": "SAMBAL KHAS",
          "points": 7,
          "aliases": [
            "sambal",
            "abon",
            "bumbu",
            "petis",
            "terasi"
          ]
        },
        {
          "text": "KAIN TENUN",
          "points": 5,
          "aliases": [
            "kain",
            "songket",
            "selendang",
            "tas rotan",
            "ukiran"
          ]
        }
      ]
    },
    {
      "id": "q12",
      "category": "Kondangan",
      "question": "Hal yang paling dicari tamu saat datang ke acara pernikahan?",
      "answers": [
        {
          "text": "MAKANAN",
          "points": 36,
          "aliases": [
            "makan",
            "prasmanan",
            "kambing guling",
            "zuppa soup",
            "bakso",
            "es krim"
          ]
        },
        {
          "text": "FOTO BARENG",
          "points": 17,
          "aliases": [
            "foto",
            "photobooth",
            "selfie",
            "ngobrol"
          ]
        },
        {
          "text": "SOUVENIR",
          "points": 12,
          "aliases": [
            "suvenir",
            "hadiah",
            "bingkisan"
          ]
        },
        {
          "text": "KETEMU TEMAN",
          "points": 10,
          "aliases": [
            "teman",
            "reuni",
            "silaturahmi",
            "sodara"
          ]
        },
        {
          "text": "PENGANTIN",
          "points": 8,
          "aliases": [
            "salaman",
            "ucapan selamat",
            "pelaminan"
          ]
        },
        {
          "text": "JODOH",
          "points": 7,
          "aliases": [
            "gebetan",
            "pacar",
            "kenalan"
          ]
        },
        {
          "text": "ES KRIM",
          "points": 6,
          "aliases": [
            "dessert",
            "pudding",
            "buah",
            "minuman"
          ]
        },
        {
          "text": "HIBURAN MUSIK",
          "points": 4,
          "aliases": [
            "musik",
            "band",
            "lagu",
            "nyanyi",
            "dangdut",
            "ac dingin"
          ]
        }
      ]
    },
    {
      "id": "q13",
      "category": "Klasik Studio",
      "question": "Sebutkan alasan utama orang suka begadang sampai tengah malam!",
      "answers": [
        {
          "text": "MAIN HP",
          "points": 25,
          "aliases": [
            "scroll",
            "sosmed",
            "tiktok",
            "instagram",
            "hp"
          ]
        },
        {
          "text": "MAIN GAME",
          "points": 19,
          "aliases": [
            "game",
            "mabar",
            "push rank",
            "ps"
          ]
        },
        {
          "text": "KERJA LEMBUR",
          "points": 15,
          "aliases": [
            "kerja",
            "tugas",
            "deadline",
            "skripsi",
            "belajar"
          ]
        },
        {
          "text": "NONTON FILM",
          "points": 12,
          "aliases": [
            "film",
            "drakor",
            "netflix",
            "bola",
            "series",
            "youtube"
          ]
        },
        {
          "text": "INSOMNIA",
          "points": 10,
          "aliases": [
            "susah tidur",
            "overthinking",
            "mikir",
            "minum kopi"
          ]
        },
        {
          "text": "NONGKRONG",
          "points": 8,
          "aliases": [
            "ngopi",
            "ngobrol",
            "teman",
            "makan"
          ]
        },
        {
          "text": "SUASANA SEPI",
          "points": 6,
          "aliases": [
            "tenang",
            "nyaman",
            "me time",
            "sunyi"
          ]
        },
        {
          "text": "TIDUR SIANG",
          "points": 5,
          "aliases": [
            "kebanyakan tidur siang",
            "kopi",
            "energi"
          ]
        }
      ]
    },
    {
      "id": "q14",
      "category": "Belanja & Uang",
      "question": "Apa yang langsung dibeli begitu gajian baru masuk ke rekening?",
      "answers": [
        {
          "text": "BAYAR TAGIHAN",
          "points": 28,
          "aliases": [
            "tagihan",
            "hutang",
            "utang",
            "cicilan",
            "listrik",
            "kos",
            "wifi"
          ]
        },
        {
          "text": "MAKAN ENAK",
          "points": 20,
          "aliases": [
            "makan",
            "self reward",
            "jajan",
            "traktir",
            "restoran"
          ]
        },
        {
          "text": "BELANJA BULAN",
          "points": 15,
          "aliases": [
            "sembako",
            "kebutuhan",
            "groceries",
            "supermarket",
            "beras"
          ]
        },
        {
          "text": "TABUNGAN",
          "points": 11,
          "aliases": [
            "nabung",
            "investasi",
            "emas",
            "transfer orang tua"
          ]
        },
        {
          "text": "BELI BAJU",
          "points": 8,
          "aliases": [
            "checkout",
            "shopee",
            "sepatu",
            "skincare",
            "baju"
          ]
        },
        {
          "text": "ISI BENSIN",
          "points": 7,
          "aliases": [
            "bensin",
            "bbm",
            "kuota",
            "pulsa"
          ]
        },
        {
          "text": "KIRIM ORTU",
          "points": 6,
          "aliases": [
            "orang tua",
            "keluarga",
            "sedekah",
            "zakat",
            "adik"
          ]
        },
        {
          "text": "NONTON HIBURAN",
          "points": 5,
          "aliases": [
            "liburan",
            "bioskop",
            "konser",
            "langganan",
            "netflix"
          ]
        }
      ]
    }
  ],
  "en-US": [
    {
      "id": "en_us_q1",
      "category": "Morning Routine",
      "question": "Name something people do first thing when they wake up in the morning.",
      "answers": [
        {
          "text": "CHECK PHONE",
          "points": 28,
          "aliases": [
            "phone",
            "cell",
            "cell phone",
            "text",
            "scroll"
          ]
        },
        {
          "text": "USE BATHROOM",
          "points": 20,
          "aliases": [
            "bathroom",
            "toilet",
            "pee",
            "brush teeth",
            "wash face"
          ]
        },
        {
          "text": "DRINK COFFEE",
          "points": 16,
          "aliases": [
            "coffee",
            "water",
            "tea",
            "drink"
          ]
        },
        {
          "text": "TURN OFF ALARM",
          "points": 11,
          "aliases": [
            "alarm",
            "snooze",
            "clock"
          ]
        },
        {
          "text": "STRETCH",
          "points": 8,
          "aliases": [
            "yawn",
            "workout",
            "exercise"
          ]
        },
        {
          "text": "MAKE BED",
          "points": 7,
          "aliases": [
            "bed",
            "blanket",
            "pillows"
          ]
        },
        {
          "text": "CHECK TIME",
          "points": 5,
          "aliases": [
            "time",
            "watch",
            "clock"
          ]
        },
        {
          "text": "EAT BREAKFAST",
          "points": 5,
          "aliases": [
            "breakfast",
            "eat",
            "cereal"
          ]
        }
      ]
    },
    {
      "id": "en_us_q2",
      "category": "Fast Food",
      "question": "Name a food Americans love to eat with ketchup.",
      "answers": [
        {
          "text": "FRENCH FRIES",
          "points": 36,
          "aliases": [
            "fries",
            "chips",
            "potato fries"
          ]
        },
        {
          "text": "HAMBURGER",
          "points": 22,
          "aliases": [
            "burger",
            "cheeseburger",
            "burgers"
          ]
        },
        {
          "text": "HOT DOG",
          "points": 14,
          "aliases": [
            "hotdog",
            "frank",
            "sausage"
          ]
        },
        {
          "text": "CHICKEN NUGGET",
          "points": 9,
          "aliases": [
            "nuggets",
            "chicken",
            "tenders"
          ]
        },
        {
          "text": "SCRAMBLED EGGS",
          "points": 7,
          "aliases": [
            "eggs",
            "egg",
            "omelet"
          ]
        },
        {
          "text": "HASH BROWNS",
          "points": 5,
          "aliases": [
            "potatoes",
            "tots",
            "tater tots"
          ]
        },
        {
          "text": "MEATLOAF",
          "points": 4,
          "aliases": [
            "meat",
            "steak"
          ]
        },
        {
          "text": "ONION RINGS",
          "points": 3,
          "aliases": [
            "onion",
            "rings"
          ]
        }
      ]
    },
    {
      "id": "en_us_q3",
      "category": "Work & Traffic",
      "question": "Name the most common excuse for being late to work.",
      "answers": [
        {
          "text": "TRAFFIC",
          "points": 32,
          "aliases": [
            "traffic jam",
            "cars",
            "highway"
          ]
        },
        {
          "text": "OVERSLEPT",
          "points": 22,
          "aliases": [
            "sleep",
            "alarm",
            "slept in",
            "late wake"
          ]
        },
        {
          "text": "FLAT TIRE",
          "points": 12,
          "aliases": [
            "car trouble",
            "car",
            "tire",
            "broke down"
          ]
        },
        {
          "text": "BAD WEATHER",
          "points": 10,
          "aliases": [
            "rain",
            "snow",
            "storm",
            "weather"
          ]
        },
        {
          "text": "FEELING SICK",
          "points": 8,
          "aliases": [
            "sick",
            "doctor",
            "ill",
            "headache"
          ]
        },
        {
          "text": "KIDS SCHOOL",
          "points": 7,
          "aliases": [
            "kids",
            "family",
            "drop off",
            "school"
          ]
        },
        {
          "text": "LOST KEYS",
          "points": 5,
          "aliases": [
            "keys",
            "wallet",
            "forgot"
          ]
        },
        {
          "text": "MISSED BUS",
          "points": 4,
          "aliases": [
            "bus",
            "train",
            "subway",
            "transit"
          ]
        }
      ]
    },
    {
      "id": "en_us_q4",
      "category": "Around The House",
      "question": "Name something you are always losing around the house.",
      "answers": [
        {
          "text": "TV REMOTE",
          "points": 28,
          "aliases": [
            "remote",
            "clicker",
            "control"
          ]
        },
        {
          "text": "HOUSE KEYS",
          "points": 22,
          "aliases": [
            "keys",
            "car keys",
            "key"
          ]
        },
        {
          "text": "CELL PHONE",
          "points": 14,
          "aliases": [
            "phone",
            "mobile",
            "smartphone"
          ]
        },
        {
          "text": "SOCKS",
          "points": 11,
          "aliases": [
            "sock",
            "one sock"
          ]
        },
        {
          "text": "CHARGER",
          "points": 9,
          "aliases": [
            "cord",
            "cable",
            "phone charger"
          ]
        },
        {
          "text": "GLASSES",
          "points": 7,
          "aliases": [
            "reading glasses",
            "sunglasses",
            "specs"
          ]
        },
        {
          "text": "PEN",
          "points": 5,
          "aliases": [
            "pencil",
            "marker"
          ]
        },
        {
          "text": "SCISSORS",
          "points": 4,
          "aliases": [
            "tape",
            "clippers"
          ]
        }
      ]
    },
    {
      "id": "en_us_q5",
      "category": "Weekend Fun",
      "question": "Name a place where people spend way too much money on weekends.",
      "answers": [
        {
          "text": "SHOPPING MALL",
          "points": 26,
          "aliases": [
            "mall",
            "store",
            "shopping",
            "clothes"
          ]
        },
        {
          "text": "RESTAURANT",
          "points": 22,
          "aliases": [
            "dinner",
            "dining",
            "bar",
            "food"
          ]
        },
        {
          "text": "GROCERY STORE",
          "points": 15,
          "aliases": [
            "grocery",
            "supermarket",
            "walmart",
            "costco",
            "target"
          ]
        },
        {
          "text": "MOVIE THEATER",
          "points": 11,
          "aliases": [
            "movies",
            "cinema",
            "theater"
          ]
        },
        {
          "text": "CASINO",
          "points": 9,
          "aliases": [
            "gambling",
            "vegas"
          ]
        },
        {
          "text": "THEME PARK",
          "points": 7,
          "aliases": [
            "disney",
            "amusement",
            "park"
          ]
        },
        {
          "text": "COFFEE SHOP",
          "points": 5,
          "aliases": [
            "coffee",
            "starbucks",
            "cafe"
          ]
        },
        {
          "text": "GAS STATION",
          "points": 5,
          "aliases": [
            "gas",
            "fuel",
            "snacks"
          ]
        }
      ]
    },
    {
      "id": "en_us_q6",
      "category": "Payday",
      "question": "Name the first thing you buy or pay as soon as you get paid.",
      "answers": [
        {
          "text": "RENT MORTGAGE",
          "points": 32,
          "aliases": [
            "rent",
            "mortgage",
            "house",
            "bills"
          ]
        },
        {
          "text": "GROCERIES",
          "points": 20,
          "aliases": [
            "food",
            "shopping",
            "supermarket"
          ]
        },
        {
          "text": "UTILITY BILLS",
          "points": 14,
          "aliases": [
            "bills",
            "electric",
            "wifi",
            "phone bill"
          ]
        },
        {
          "text": "NICE DINNER",
          "points": 11,
          "aliases": [
            "dinner",
            "food",
            "takeout",
            "treat"
          ]
        },
        {
          "text": "GAS",
          "points": 8,
          "aliases": [
            "fuel",
            "car"
          ]
        },
        {
          "text": "SAVINGS",
          "points": 6,
          "aliases": [
            "save",
            "bank",
            "invest"
          ]
        },
        {
          "text": "NEW CLOTHES",
          "points": 5,
          "aliases": [
            "clothes",
            "shoes",
            "amazon"
          ]
        },
        {
          "text": "COFFEE",
          "points": 4,
          "aliases": [
            "starbucks",
            "drink"
          ]
        }
      ]
    }
  ],
  "en-GB": [
    {
      "id": "en_gb_q1",
      "category": "Morning Brew",
      "question": "Name something Brits do immediately after getting out of bed.",
      "answers": [
        {
          "text": "PUT KETTLE ON",
          "points": 30,
          "aliases": [
            "kettle",
            "tea",
            "cuppa",
            "brew",
            "coffee"
          ]
        },
        {
          "text": "CHECK MOBILE",
          "points": 20,
          "aliases": [
            "mobile",
            "phone",
            "texts"
          ]
        },
        {
          "text": "USE LOO",
          "points": 16,
          "aliases": [
            "loo",
            "toilet",
            "bathroom",
            "wash"
          ]
        },
        {
          "text": "BRUSH TEETH",
          "points": 10,
          "aliases": [
            "teeth",
            "shower"
          ]
        },
        {
          "text": "TURN ALARM OFF",
          "points": 8,
          "aliases": [
            "alarm",
            "snooze"
          ]
        },
        {
          "text": "OPEN CURTAINS",
          "points": 6,
          "aliases": [
            "curtains",
            "blinds",
            "window",
            "weather"
          ]
        },
        {
          "text": "STRETCH",
          "points": 5,
          "aliases": [
            "yawn",
            "exercise"
          ]
        },
        {
          "text": "FEED THE PET",
          "points": 5,
          "aliases": [
            "pet",
            "cat",
            "dog"
          ]
        }
      ]
    },
    {
      "id": "en_gb_q2",
      "category": "British Classic",
      "question": "Name a classic food people order at a British chippy or pub.",
      "answers": [
        {
          "text": "FISH AND CHIPS",
          "points": 38,
          "aliases": [
            "fish",
            "chips",
            "cod",
            "haddock"
          ]
        },
        {
          "text": "SUNDAY ROAST",
          "points": 18,
          "aliases": [
            "roast",
            "yorkshire",
            "beef"
          ]
        },
        {
          "text": "PIE AND MASH",
          "points": 13,
          "aliases": [
            "pie",
            "steak pie",
            "mash"
          ]
        },
        {
          "text": "SAUSAGE CHIPS",
          "points": 10,
          "aliases": [
            "sausage",
            "bangers",
            "bangers and mash"
          ]
        },
        {
          "text": "CURRY",
          "points": 8,
          "aliases": [
            "tikka",
            "chicken tikka",
            "curry sauce"
          ]
        },
        {
          "text": "BURGER",
          "points": 5,
          "aliases": [
            "cheeseburger",
            "beef burger"
          ]
        },
        {
          "text": "SCAMPI",
          "points": 4,
          "aliases": [
            "prawns",
            "calamari"
          ]
        },
        {
          "text": "MUSHY PEAS",
          "points": 4,
          "aliases": [
            "peas",
            "gravy"
          ]
        }
      ]
    },
    {
      "id": "en_gb_q3",
      "category": "Daily Commute",
      "question": "Name a classic excuse for arriving late to the office in the UK.",
      "answers": [
        {
          "text": "TRAIN DELAYED",
          "points": 30,
          "aliases": [
            "train",
            "tube",
            "rail",
            "signal",
            "leaves"
          ]
        },
        {
          "text": "TRAFFIC JAM",
          "points": 22,
          "aliases": [
            "traffic",
            "motorway",
            "m25",
            "roadworks"
          ]
        },
        {
          "text": "BUS WAS LATE",
          "points": 14,
          "aliases": [
            "bus",
            "missed bus"
          ]
        },
        {
          "text": "OVERSLEPT",
          "points": 11,
          "aliases": [
            "alarm",
            "slept in",
            "tired"
          ]
        },
        {
          "text": "POURING RAIN",
          "points": 8,
          "aliases": [
            "rain",
            "weather",
            "flood"
          ]
        },
        {
          "text": "FEELING UNWELL",
          "points": 6,
          "aliases": [
            "ill",
            "sick",
            "cold",
            "flu"
          ]
        },
        {
          "text": "LOST KEYS",
          "points": 5,
          "aliases": [
            "keys",
            "wallet",
            "oyster"
          ]
        },
        {
          "text": "FLAT TYRE",
          "points": 4,
          "aliases": [
            "tyre",
            "puncture",
            "car"
          ]
        }
      ]
    },
    {
      "id": "en_gb_q4",
      "category": "Household Items",
      "question": "Name something that always goes missing in a British home.",
      "answers": [
        {
          "text": "TV REMOTE",
          "points": 26,
          "aliases": [
            "remote",
            "telly remote",
            "clicker"
          ]
        },
        {
          "text": "KEYS",
          "points": 22,
          "aliases": [
            "house keys",
            "car keys",
            "front door key"
          ]
        },
        {
          "text": "UMBRELLA",
          "points": 14,
          "aliases": [
            "brolly",
            "raincoat"
          ]
        },
        {
          "text": "ODD SOCKS",
          "points": 12,
          "aliases": [
            "socks",
            "sock"
          ]
        },
        {
          "text": "PHONE CHARGER",
          "points": 9,
          "aliases": [
            "charger",
            "lead",
            "cable"
          ]
        },
        {
          "text": "GLASSES",
          "points": 7,
          "aliases": [
            "specs",
            "spectacles"
          ]
        },
        {
          "text": "TEASPOON",
          "points": 5,
          "aliases": [
            "spoon",
            "mug",
            "biro"
          ]
        },
        {
          "text": "BIRO PEN",
          "points": 5,
          "aliases": [
            "pen",
            "scissors"
          ]
        }
      ]
    },
    {
      "id": "en_gb_q5",
      "category": "High Street",
      "question": "Name something you pop into the shops to buy and forget to get.",
      "answers": [
        {
          "text": "MILK",
          "points": 30,
          "aliases": [
            "pint",
            "dairy",
            "semi skimmed"
          ]
        },
        {
          "text": "BREAD",
          "points": 22,
          "aliases": [
            "loaf",
            "toast",
            "rolls"
          ]
        },
        {
          "text": "EGGS",
          "points": 14,
          "aliases": [
            "egg"
          ]
        },
        {
          "text": "TEA BAGS",
          "points": 10,
          "aliases": [
            "tea",
            "pg tips",
            "yorkshire tea"
          ]
        },
        {
          "text": "BISCUITS",
          "points": 8,
          "aliases": [
            "digestives",
            "hobnobs",
            "cookies"
          ]
        },
        {
          "text": "BUTTER",
          "points": 6,
          "aliases": [
            "margarine",
            "spread"
          ]
        },
        {
          "text": "TOILET ROLL",
          "points": 5,
          "aliases": [
            "loo roll",
            "paper",
            "tissue"
          ]
        },
        {
          "text": "SUGAR",
          "points": 5,
          "aliases": [
            "coffee",
            "salt"
          ]
        }
      ]
    },
    {
      "id": "en_gb_q6",
      "category": "Holidays",
      "question": "Name something Brits always complain about on holiday.",
      "answers": [
        {
          "text": "THE WEATHER",
          "points": 32,
          "aliases": [
            "rain",
            "heat",
            "too hot",
            "cold"
          ]
        },
        {
          "text": "FLIGHT DELAYS",
          "points": 22,
          "aliases": [
            "flight",
            "airport",
            "queue",
            "delayed"
          ]
        },
        {
          "text": "SUN LOUNGERS",
          "points": 14,
          "aliases": [
            "towels",
            "lounger",
            "pool"
          ]
        },
        {
          "text": "FOOD QUALITY",
          "points": 10,
          "aliases": [
            "food",
            "tea",
            "breakfast"
          ]
        },
        {
          "text": "PRICES",
          "points": 8,
          "aliases": [
            "cost",
            "expensive",
            "money"
          ]
        },
        {
          "text": "NOISY GUESTS",
          "points": 6,
          "aliases": [
            "noise",
            "loud",
            "kids"
          ]
        },
        {
          "text": "MOZZIES BUGS",
          "points": 4,
          "aliases": [
            "mosquito",
            "bugs",
            "insects"
          ]
        },
        {
          "text": "NO GOOD TEA",
          "points": 4,
          "aliases": [
            "tea",
            "kettle",
            "milk"
          ]
        }
      ]
    }
  ],
  "de": [
    {
      "id": "de_q1",
      "category": "Morgenroutine",
      "question": "Nennen Sie etwas, das Menschen sofort nach dem Aufwachen tun!",
      "answers": [
        {
          "text": "HANDY CHECKEN",
          "points": 28,
          "aliases": [
            "handy",
            "smartphone",
            "nachrichten",
            "whatsapp"
          ]
        },
        {
          "text": "KAFFEE TRINKEN",
          "points": 22,
          "aliases": [
            "kaffee",
            "tee",
            "wasser",
            "trinken"
          ]
        },
        {
          "text": "INS BAD GEHEN",
          "points": 16,
          "aliases": [
            "bad",
            "toilette",
            "duschen",
            "zähne putzen"
          ]
        },
        {
          "text": "WECKER AUS",
          "points": 11,
          "aliases": [
            "wecker",
            "schlummern",
            "alarm"
          ]
        },
        {
          "text": "STRECKEN",
          "points": 8,
          "aliases": [
            "gähnen",
            "sport",
            "dehnen"
          ]
        },
        {
          "text": "BETT MACHEN",
          "points": 6,
          "aliases": [
            "bett",
            "decke",
            "kissen"
          ]
        },
        {
          "text": "UHR SCHAUEN",
          "points": 5,
          "aliases": [
            "uhr",
            "zeit"
          ]
        },
        {
          "text": "FRÜHSTÜCKEN",
          "points": 4,
          "aliases": [
            "frühstück",
            "brötchen",
            "essen"
          ]
        }
      ]
    },
    {
      "id": "de_q2",
      "category": "Deutsches Essen",
      "question": "Welches schnelle Essen kaufen Deutsche am liebsten unterwegs?",
      "answers": [
        {
          "text": "DÖNER KEBAB",
          "points": 34,
          "aliases": [
            "döner",
            "kebab",
            "dürüm"
          ]
        },
        {
          "text": "CURRYWURST",
          "points": 22,
          "aliases": [
            "wurst",
            "bratwurst",
            "pommes"
          ]
        },
        {
          "text": "BRÖTCHEN",
          "points": 14,
          "aliases": [
            "bäcker",
            "belegtes brötchen",
            "brezel"
          ]
        },
        {
          "text": "PIZZA",
          "points": 10,
          "aliases": [
            "pizzastück",
            "italiener"
          ]
        },
        {
          "text": "BURGER",
          "points": 7,
          "aliases": [
            "cheeseburger",
            "mcdonalds"
          ]
        },
        {
          "text": "BREZEL",
          "points": 5,
          "aliases": [
            "laugenbrezel",
            "gebäck"
          ]
        },
        {
          "text": "POMMES",
          "points": 4,
          "aliases": [
            "fritten",
            "kartoffeln"
          ]
        },
        {
          "text": "LEBERKÄSE",
          "points": 4,
          "aliases": [
            "semmel",
            "fleischkäse"
          ]
        }
      ]
    },
    {
      "id": "de_q3",
      "category": "Arbeit & Verkehr",
      "question": "Was ist die häufigste Ausrede, wenn jemand zu spät zur Arbeit kommt?",
      "answers": [
        {
          "text": "STAU",
          "points": 32,
          "aliases": [
            "verkehr",
            "autobahn",
            "auto"
          ]
        },
        {
          "text": "VERSCHLAFEN",
          "points": 22,
          "aliases": [
            "wecker",
            "schlaf",
            "müde"
          ]
        },
        {
          "text": "BAHN VERSPÄTET",
          "points": 16,
          "aliases": [
            "bahn",
            "zug",
            "db",
            "bus",
            "u-bahn",
            "s-bahn"
          ]
        },
        {
          "text": "SCHLECHT WETTER",
          "points": 9,
          "aliases": [
            "regen",
            "schnee",
            "wetter",
            "eis"
          ]
        },
        {
          "text": "KRANK",
          "points": 7,
          "aliases": [
            "arzt",
            "erkältung",
            "fieber"
          ]
        },
        {
          "text": "SCHLÜSSEL WEG",
          "points": 6,
          "aliases": [
            "schlüssel",
            "portemonnaie"
          ]
        },
        {
          "text": "KINDER SCHULE",
          "points": 4,
          "aliases": [
            "kinder",
            "kita",
            "familie"
          ]
        },
        {
          "text": "AUTOPANNE",
          "points": 4,
          "aliases": [
            "panne",
            "reifen",
            "tank leer"
          ]
        }
      ]
    },
    {
      "id": "de_q4",
      "category": "Haushalt",
      "question": "Welcher Gegenstand verschwindet im Haushalt ständig spurlos?",
      "answers": [
        {
          "text": "FERNBEDIENUNG",
          "points": 28,
          "aliases": [
            "tv",
            "fernseher",
            "drücker"
          ]
        },
        {
          "text": "SCHLÜSSEL",
          "points": 24,
          "aliases": [
            "autoschlüssel",
            "haustürschlüssel"
          ]
        },
        {
          "text": "SOCKEN",
          "points": 14,
          "aliases": [
            "socke",
            "strümpfe"
          ]
        },
        {
          "text": "LADEKABEL",
          "points": 11,
          "aliases": [
            "kabel",
            "ladegerät",
            "handyladekabel"
          ]
        },
        {
          "text": "KUGELSCHREIBER",
          "points": 8,
          "aliases": [
            "stift",
            "kuli",
            "bleistift"
          ]
        },
        {
          "text": "BRILLE",
          "points": 6,
          "aliases": [
            "lesebrille",
            "sonnenbrille"
          ]
        },
        {
          "text": "SCHERE",
          "points": 5,
          "aliases": [
            "messer",
            "klebeband"
          ]
        },
        {
          "text": "FEUERZEUG",
          "points": 4,
          "aliases": [
            "kamm",
            "lippenstift"
          ]
        }
      ]
    },
    {
      "id": "de_q5",
      "category": "Wochenende",
      "question": "Was machen Deutsche am liebsten an einem sonnigen Sonntag?",
      "answers": [
        {
          "text": "SPAZIEREN",
          "points": 28,
          "aliases": [
            "spaziergang",
            "wandern",
            "park",
            "natur"
          ]
        },
        {
          "text": "KAFFEE KUCHEN",
          "points": 20,
          "aliases": [
            "kuchen",
            "kaffee",
            "cafe",
            "bäcker"
          ]
        },
        {
          "text": "GRILLEN",
          "points": 15,
          "aliases": [
            "grill",
            "bbq",
            "garten"
          ]
        },
        {
          "text": "AUSSCHLAFEN",
          "points": 12,
          "aliases": [
            "schlafen",
            "bett",
            "faulenzen"
          ]
        },
        {
          "text": "FAMILIE TREFFEN",
          "points": 9,
          "aliases": [
            "familie",
            "oma",
            "freunde"
          ]
        },
        {
          "text": "RADFAHREN",
          "points": 7,
          "aliases": [
            "fahrrad",
            "rad",
            "sport"
          ]
        },
        {
          "text": "EIS ESSEN",
          "points": 5,
          "aliases": [
            "eis",
            "eisdiele"
          ]
        },
        {
          "text": "TATORT SCHAUEN",
          "points": 4,
          "aliases": [
            "fernsehen",
            "tv",
            "film"
          ]
        }
      ]
    },
    {
      "id": "de_q6",
      "category": "Urlaub",
      "question": "Was nehmen Deutsche am häufigsten mit in den Sommerurlaub?",
      "answers": [
        {
          "text": "SONNENCREME",
          "points": 26,
          "aliases": [
            "sonnenschutz",
            "creme"
          ]
        },
        {
          "text": "SONNENBRILLE",
          "points": 20,
          "aliases": [
            "brille"
          ]
        },
        {
          "text": "BADETUCH",
          "points": 15,
          "aliases": [
            "handtuch",
            "tuch",
            "decke"
          ]
        },
        {
          "text": "BADEHOSE",
          "points": 12,
          "aliases": [
            "bikini",
            "badeanzug",
            "schwimmzeug"
          ]
        },
        {
          "text": "REISEPASS",
          "points": 10,
          "aliases": [
            "ausweis",
            "pass",
            "papiere"
          ]
        },
        {
          "text": "BUCH",
          "points": 7,
          "aliases": [
            "bücher",
            "zeitschrift"
          ]
        },
        {
          "text": "KAMERA HANDY",
          "points": 6,
          "aliases": [
            "kamera",
            "handy",
            "foto"
          ]
        },
        {
          "text": "FLIP FLOPS",
          "points": 4,
          "aliases": [
            "sandalen",
            "schuhe",
            "schlappen"
          ]
        }
      ]
    }
  ],
  "pl": [
    {
      "id": "pl_q1",
      "category": "Poranek",
      "question": "Co ludzie robią jako pierwszą rzecz zaraz po przebudzeniu?",
      "answers": [
        {
          "text": "TELEFON",
          "points": 28,
          "aliases": [
            "sprawdzam telefon",
            "komórka",
            "smartfon"
          ]
        },
        {
          "text": "KAWA",
          "points": 22,
          "aliases": [
            "piję kawę",
            "herbata",
            "woda",
            "picie"
          ]
        },
        {
          "text": "ŁAZIENKA",
          "points": 16,
          "aliases": [
            "toaleta",
            "wc",
            "mycie",
            "zęby"
          ]
        },
        {
          "text": "BUDZIK",
          "points": 11,
          "aliases": [
            "wyłączam budzik",
            "drzemka",
            "alarm"
          ]
        },
        {
          "text": "PRZECIĄGANIE",
          "points": 8,
          "aliases": [
            "ziewanie",
            "ćwiczenia",
            "gimnastyka"
          ]
        },
        {
          "text": "ŚCIELE ŁÓŻKO",
          "points": 6,
          "aliases": [
            "łóżko",
            "pościel",
            "kołdra"
          ]
        },
        {
          "text": "ZEGAREK",
          "points": 5,
          "aliases": [
            "godzina",
            "czas"
          ]
        },
        {
          "text": "ŚNIADANIE",
          "points": 4,
          "aliases": [
            "jedzenie",
            "kanapka"
          ]
        }
      ]
    },
    {
      "id": "pl_q2",
      "category": "Kuchnia Polska",
      "question": "Jakie jest najpopularniejsze tradycyjne polskie danie?",
      "answers": [
        {
          "text": "PIEROGI",
          "points": 32,
          "aliases": [
            "ruskie",
            "pierogi ruskie"
          ]
        },
        {
          "text": "SCHABOWY",
          "points": 22,
          "aliases": [
            "kotlet",
            "kotlet schabowy",
            "ziemniaki"
          ]
        },
        {
          "text": "BIGOS",
          "points": 14,
          "aliases": [
            "kapusta"
          ]
        },
        {
          "text": "ROSÓŁ",
          "points": 11,
          "aliases": [
            "zupa",
            "pomidorowa"
          ]
        },
        {
          "text": "ŻUREK",
          "points": 8,
          "aliases": [
            "żur",
            "barszcz"
          ]
        },
        {
          "text": "GOŁĄBKI",
          "points": 6,
          "aliases": [
            "kapusta z mięsem"
          ]
        },
        {
          "text": "PLACKI ZIEMN",
          "points": 4,
          "aliases": [
            "placki",
            "ziemniaczane"
          ]
        },
        {
          "text": "KROKIETY",
          "points": 3,
          "aliases": [
            "barszcz z krokietem",
            "naleśniki"
          ]
        }
      ]
    },
    {
      "id": "pl_q3",
      "category": "Praca i Szkoła",
      "question": "Podaj najczęstszą wymówkę spóźnienia do pracy lub szkoły.",
      "answers": [
        {
          "text": "KORKI",
          "points": 32,
          "aliases": [
            "korek",
            "ruch",
            "droga",
            "miasto"
          ]
        },
        {
          "text": "ZASPAŁEM",
          "points": 22,
          "aliases": [
            "budzik",
            "sen",
            "spać",
            "zaspałam"
          ]
        },
        {
          "text": "AUTOBUS SPÓŹN",
          "points": 14,
          "aliases": [
            "autobus",
            "tramwaj",
            "pociąg",
            "mpk",
            "pkp"
          ]
        },
        {
          "text": "ZŁA POGODA",
          "points": 10,
          "aliases": [
            "deszcz",
            "śnieg",
            "mróz",
            "pogoda"
          ]
        },
        {
          "text": "CHOROBA",
          "points": 7,
          "aliases": [
            "lekarz",
            "katar",
            "gorączka"
          ]
        },
        {
          "text": "KLUCZE",
          "points": 6,
          "aliases": [
            "zgubiłem klucze",
            "portfel",
            "dokumenty"
          ]
        },
        {
          "text": "AWARIA AUTA",
          "points": 5,
          "aliases": [
            "auto",
            "samochód",
            "opona",
            "guma"
          ]
        },
        {
          "text": "DZIECI",
          "points": 4,
          "aliases": [
            "szkoła",
            "przedszkole",
            "rodzina"
          ]
        }
      ]
    },
    {
      "id": "pl_q4",
      "category": "W Domu",
      "question": "Jaka rzecz najczęściej ginie w domu bez śladu?",
      "answers": [
        {
          "text": "PILOT DO TV",
          "points": 28,
          "aliases": [
            "pilot",
            "telewizor"
          ]
        },
        {
          "text": "KLUCZE",
          "points": 22,
          "aliases": [
            "klucz",
            "kluczyki"
          ]
        },
        {
          "text": "SKARPETKI",
          "points": 14,
          "aliases": [
            "skarpetka",
            "skarpety"
          ]
        },
        {
          "text": "ŁADOWARKA",
          "points": 12,
          "aliases": [
            "kabel",
            "przewód"
          ]
        },
        {
          "text": "DŁUGOPIS",
          "points": 9,
          "aliases": [
            "pióro",
            "ołówek"
          ]
        },
        {
          "text": "OKULARY",
          "points": 6,
          "aliases": [
            "okulary do czytania"
          ]
        },
        {
          "text": "NOŻYCZKI",
          "points": 5,
          "aliases": [
            "taśma",
            "grzebień"
          ]
        },
        {
          "text": "ZAPALNICZKA",
          "points": 4,
          "aliases": [
            "telefon"
          ]
        }
      ]
    },
    {
      "id": "pl_q5",
      "category": "Zakupy",
      "question": "Co Polacy kupują w sklepie mimo że przyszli tylko po chleb?",
      "answers": [
        {
          "text": "SŁODYCZE",
          "points": 28,
          "aliases": [
            "czekolada",
            "batonik",
            "ciastka",
            "wafel"
          ]
        },
        {
          "text": "MLEKO",
          "points": 19,
          "aliases": [
            "nabiał",
            "jogurt",
            "ser"
          ]
        },
        {
          "text": "MASŁO",
          "points": 14,
          "aliases": [
            "margaryna",
            "smarowidło"
          ]
        },
        {
          "text": "NAPÓJ SOK",
          "points": 11,
          "aliases": [
            "cola",
            "woda",
            "sok",
            "napój"
          ]
        },
        {
          "text": "OWOCE",
          "points": 9,
          "aliases": [
            "banan",
            "jabłko",
            "warzywa"
          ]
        },
        {
          "text": "CHIPSY",
          "points": 8,
          "aliases": [
            "przekąski",
            "paluszki",
            "orzeszki"
          ]
        },
        {
          "text": "KAWA HERBATA",
          "points": 6,
          "aliases": [
            "kawa",
            "herbata"
          ]
        },
        {
          "text": "WĘDLINA",
          "points": 5,
          "aliases": [
            "szynka",
            "kiełbasa",
            "jajka"
          ]
        }
      ]
    },
    {
      "id": "pl_q6",
      "category": "Weekend",
      "question": "Co ludzie najchętniej robią w wolny słoneczny weekend?",
      "answers": [
        {
          "text": "SPACER",
          "points": 26,
          "aliases": [
            "park",
            "las",
            "wycieczka"
          ]
        },
        {
          "text": "GRILL",
          "points": 22,
          "aliases": [
            "ognisko",
            "działka",
            "ogród"
          ]
        },
        {
          "text": "SPANIE",
          "points": 15,
          "aliases": [
            "odpoczynek",
            "leżenie",
            "drzemka"
          ]
        },
        {
          "text": "RODZINA",
          "points": 12,
          "aliases": [
            "znajomi",
            "goście",
            "spotkanie"
          ]
        },
        {
          "text": "ROWER",
          "points": 9,
          "aliases": [
            "sport",
            "bieganie"
          ]
        },
        {
          "text": "KINO FILM",
          "points": 6,
          "aliases": [
            "film",
            "netflix",
            "serial",
            "kino"
          ]
        },
        {
          "text": "ZAKUPY",
          "points": 5,
          "aliases": [
            "galeria",
            "sklep"
          ]
        },
        {
          "text": "PLAŻA JEZIORO",
          "points": 5,
          "aliases": [
            "jezioro",
            "morze",
            "woda",
            "basen"
          ]
        }
      ]
    }
  ],
  "ban": [
    {
      "id": "ban_q1",
      "category": "Rahina Semengan",
      "question": "Indayang sambatang napi sané lumrah kalaksanayang anaké rikala wau bangun semengan!",
      "answers": [
        {
          "text": "NYINGAKIN HP",
          "points": 28,
          "aliases": [
            "hp",
            "ponsel",
            "wa",
            "cek hp"
          ]
        },
        {
          "text": "NGINUM YÉH",
          "points": 20,
          "aliases": [
            "minum",
            "yeh",
            "kopi",
            "teh",
            "air"
          ]
        },
        {
          "text": "KA KAMAR MANDI",
          "points": 16,
          "aliases": [
            "manjus",
            "mandi",
            "wc",
            "masugi",
            "cuci muka"
          ]
        },
        {
          "text": "MASEMBAHYANG",
          "points": 11,
          "aliases": [
            "sembahyang",
            "ngaturang canang",
            "canang",
            "berdoa"
          ]
        },
        {
          "text": "NGURATANG AWAK",
          "points": 8,
          "aliases": [
            "olahraga",
            "ngulet",
            "peregangan"
          ]
        },
        {
          "text": "NGENAHANG PASAN",
          "points": 7,
          "aliases": [
            "kasur",
            "tempat tidur",
            "merapikan kasur"
          ]
        },
        {
          "text": "MADEMANG ALARM",
          "points": 5,
          "aliases": [
            "alarm",
            "weker"
          ]
        },
        {
          "text": "NYINGAKIN JAM",
          "points": 5,
          "aliases": [
            "jam",
            "waktu"
          ]
        }
      ]
    },
    {
      "id": "ban_q2",
      "category": "Ajeng-ajengan Bali",
      "question": "Ajeng-ajengan khas Bali napi sané paling demenin kramané?",
      "answers": [
        {
          "text": "BABI GULING",
          "points": 32,
          "aliases": [
            "babi",
            "beguling"
          ]
        },
        {
          "text": "AYAM BETUTU",
          "points": 22,
          "aliases": [
            "betutu",
            "ayam"
          ]
        },
        {
          "text": "NASI JINGGO",
          "points": 14,
          "aliases": [
            "jinggo",
            "nasi bungkus"
          ]
        },
        {
          "text": "SATE LILIT",
          "points": 10,
          "aliases": [
            "sate",
            "lilit"
          ]
        },
        {
          "text": "LAWAR",
          "points": 8,
          "aliases": [
            "lawar bali",
            "jukut"
          ]
        },
        {
          "text": "NASI CAMPUR",
          "points": 6,
          "aliases": [
            "campur bali",
            "nasi bali"
          ]
        },
        {
          "text": "TIPAT CANTOK",
          "points": 4,
          "aliases": [
            "tipat",
            "ketupat"
          ]
        },
        {
          "text": "RUJAK BULELENG",
          "points": 4,
          "aliases": [
            "rujak",
            "rujak kuah pindang"
          ]
        }
      ]
    },
    {
      "id": "ban_q3",
      "category": "Karya & Margi",
      "question": "Alasan napi sané paling sering anggén anaké telat teka ka kantor utawi sekolah?",
      "answers": [
        {
          "text": "MACET RING MARGI",
          "points": 32,
          "aliases": [
            "macet",
            "margi",
            "jalan macet"
          ]
        },
        {
          "text": "KASINAN BANGUN",
          "points": 22,
          "aliases": [
            "kesiangan",
            "lupa bangun",
            "ketiduran"
          ]
        },
        {
          "text": "BAN BOCOR",
          "points": 14,
          "aliases": [
            "bocor",
            "motor rusak",
            "mogok"
          ]
        },
        {
          "text": "SABEH AGENG",
          "points": 10,
          "aliases": [
            "hujan",
            "sabeh",
            "ujan"
          ]
        },
        {
          "text": "SUNGKAN",
          "points": 8,
          "aliases": [
            "sakit",
            "gelem",
            "demam"
          ]
        },
        {
          "text": "LALI KUNCI",
          "points": 6,
          "aliases": [
            "kunci",
            "dompet"
          ]
        },
        {
          "text": "WÉNTEN UPACARA",
          "points": 4,
          "aliases": [
            "odalan",
            "upacara",
            "ngaben",
            "acara"
          ]
        },
        {
          "text": "NGANTRE BENSIN",
          "points": 4,
          "aliases": [
            "bensin",
            "spbu",
            "bbm"
          ]
        }
      ]
    },
    {
      "id": "ban_q4",
      "category": "Ring Umah",
      "question": "Barang napi sané paling sering ilang tur sukeh alih ring jeroan umah?",
      "answers": [
        {
          "text": "REMOTE TV",
          "points": 28,
          "aliases": [
            "remote",
            "remot"
          ]
        },
        {
          "text": "KUNCI MOTOR",
          "points": 22,
          "aliases": [
            "kunci",
            "kunci umah"
          ]
        },
        {
          "text": "CHARGER HP",
          "points": 14,
          "aliases": [
            "charger",
            "casan",
            "kabel"
          ]
        },
        {
          "text": "KAOS KAKI",
          "points": 11,
          "aliases": [
            "kaus kaki"
          ]
        },
        {
          "text": "PULPEN",
          "points": 9,
          "aliases": [
            "pena",
            "pensil"
          ]
        },
        {
          "text": "KACAMATA",
          "points": 7,
          "aliases": [
            "kacamata"
          ]
        },
        {
          "text": "GUNTING",
          "points": 5,
          "aliases": [
            "pisau",
            "tiuk"
          ]
        },
        {
          "text": "SISIR",
          "points": 4,
          "aliases": [
            "korek",
            "sandal"
          ]
        }
      ]
    },
    {
      "id": "ban_q5",
      "category": "Malali",
      "question": "Genah wisata napi ring Bali sané paling ramé katuju rikala liburan?",
      "answers": [
        {
          "text": "PANTAI KUTA",
          "points": 32,
          "aliases": [
            "kuta",
            "pasih kuta"
          ]
        },
        {
          "text": "UBUD",
          "points": 20,
          "aliases": [
            "gianyar",
            "monkey forest"
          ]
        },
        {
          "text": "TANAH LOT",
          "points": 14,
          "aliases": [
            "tabanan"
          ]
        },
        {
          "text": "ULUWATU",
          "points": 10,
          "aliases": [
            "kecak"
          ]
        },
        {
          "text": "BEDUGUL",
          "points": 9,
          "aliases": [
            "danau beratan"
          ]
        },
        {
          "text": "KINTAMANI",
          "points": 6,
          "aliases": [
            "batur",
            "gunung batur"
          ]
        },
        {
          "text": "SANUR",
          "points": 5,
          "aliases": [
            "pasih sanur"
          ]
        },
        {
          "text": "CANGGU",
          "points": 4,
          "aliases": [
            "seminyak"
          ]
        }
      ]
    },
    {
      "id": "ban_q6",
      "category": "Pajeng & Gaji",
      "question": "Napi sané langsung katumbas anaké sasampuné gaji wau ngranjing?",
      "answers": [
        {
          "text": "NAUR TAGIHAN",
          "points": 28,
          "aliases": [
            "tagihan",
            "cicilan",
            "listrik",
            "hutang"
          ]
        },
        {
          "text": "NAJENG JAEN",
          "points": 20,
          "aliases": [
            "makan enak",
            "makan",
            "kuliner"
          ]
        },
        {
          "text": "MABLANJA",
          "points": 15,
          "aliases": [
            "belanja",
            "pasar",
            "sembako"
          ]
        },
        {
          "text": "NABUNG",
          "points": 11,
          "aliases": [
            "tabungan",
            "simpan"
          ]
        },
        {
          "text": "NUMBAS BAJU",
          "points": 9,
          "aliases": [
            "baju",
            "pakaian",
            "sepatu"
          ]
        },
        {
          "text": "NGEBENSIN",
          "points": 7,
          "aliases": [
            "bensin",
            "bbm"
          ]
        },
        {
          "text": "NGIRIM RERAMA",
          "points": 6,
          "aliases": [
            "orang tua",
            "keluarga"
          ]
        },
        {
          "text": "MALALI",
          "points": 4,
          "aliases": [
            "liburan",
            "jalan jalan"
          ]
        }
      ]
    }
  ],
  "btk": [
    {
      "id": "btk_q1",
      "category": "Manogot",
      "question": "Sada hama na jumolo diula halak dung baru dungo manogot!",
      "answers": [
        {
          "text": "MANGIDA HP",
          "points": 28,
          "aliases": [
            "hp",
            "ponsel",
            "cek hp",
            "wa"
          ]
        },
        {
          "text": "MINUM AEK",
          "points": 20,
          "aliases": [
            "minum",
            "aek",
            "kopi",
            "teh",
            "air"
          ]
        },
        {
          "text": "TU KAMAR MANDI",
          "points": 16,
          "aliases": [
            "mandi",
            "wc",
            "maridi",
            "cuci muka"
          ]
        },
        {
          "text": "MARTANGIANG",
          "points": 12,
          "aliases": [
            "berdoa",
            "tangiang",
            "doa"
          ]
        },
        {
          "text": "MAROLAHRAGA",
          "points": 8,
          "aliases": [
            "olahraga",
            "senam",
            "peregangan"
          ]
        },
        {
          "text": "PATURE PODOMAN",
          "points": 6,
          "aliases": [
            "kasur",
            "podoman",
            "rapin kasur"
          ]
        },
        {
          "text": "PINTIK ALARM",
          "points": 5,
          "aliases": [
            "alarm",
            "weker"
          ]
        },
        {
          "text": "MANGIDA JAM",
          "points": 5,
          "aliases": [
            "jam",
            "waktu"
          ]
        }
      ]
    },
    {
      "id": "btk_q2",
      "category": "Sipanganon Batak",
      "question": "Sipanganon khas Batak aha do na paling tabo didai?",
      "answers": [
        {
          "text": "SAKSANG",
          "points": 28,
          "aliases": [
            "b2",
            "babi",
            "saksang babi"
          ]
        },
        {
          "text": "PANGGANG",
          "points": 22,
          "aliases": [
            "babi panggang",
            "bpk"
          ]
        },
        {
          "text": "ARSIK IKAN MAS",
          "points": 16,
          "aliases": [
            "arsik",
            "ikan mas",
            "dekke"
          ]
        },
        {
          "text": "NANIURA",
          "points": 12,
          "aliases": [
            "ikan",
            "nani ura"
          ]
        },
        {
          "text": "DAUN UBI TUMBUK",
          "points": 9,
          "aliases": [
            "daun ubi",
            "singkong"
          ]
        },
        {
          "text": "MIE GOMAK",
          "points": 6,
          "aliases": [
            "gomak",
            "spaghetti batak"
          ]
        },
        {
          "text": "DALI NI HORBO",
          "points": 4,
          "aliases": [
            "dali",
            "keju batak"
          ]
        },
        {
          "text": "OMBUS OMBUS",
          "points": 3,
          "aliases": [
            "lapet",
            "kue batak"
          ]
        }
      ]
    },
    {
      "id": "btk_q3",
      "category": "Karejo & Dalan",
      "question": "Aha alasan ni halak molo tarlambat ro tu kantor manang sikkola?",
      "answers": [
        {
          "text": "MACET DI DALAN",
          "points": 32,
          "aliases": [
            "macet",
            "dalan",
            "jalan macet"
          ]
        },
        {
          "text": "TARLALAP MODOM",
          "points": 22,
          "aliases": [
            "kesiangan",
            "modom",
            "ketiduran"
          ]
        },
        {
          "text": "BAN BOCOR",
          "points": 14,
          "aliases": [
            "bocor",
            "mogok",
            "motor rusak"
          ]
        },
        {
          "text": "UDAN BOBAS",
          "points": 10,
          "aliases": [
            "hujan",
            "udan"
          ]
        },
        {
          "text": "MARSASAHIT",
          "points": 8,
          "aliases": [
            "sakit",
            "hansit",
            "demam"
          ]
        },
        {
          "text": "LUPA KUNCI",
          "points": 6,
          "aliases": [
            "kunci",
            "dompet"
          ]
        },
        {
          "text": "PESTA ADAT",
          "points": 4,
          "aliases": [
            "adat",
            "horja",
            "acara keluarga"
          ]
        },
        {
          "text": "MANGANTRE BENSIN",
          "points": 4,
          "aliases": [
            "bensin",
            "spbu"
          ]
        }
      ]
    },
    {
      "id": "btk_q4",
      "category": "Di Bagas",
      "question": "Barang aha do na paling jotjot mago di bagasan jabu?",
      "answers": [
        {
          "text": "REMOTE TV",
          "points": 28,
          "aliases": [
            "remote",
            "remot"
          ]
        },
        {
          "text": "KUNCI JABU",
          "points": 22,
          "aliases": [
            "kunci",
            "kunci motor"
          ]
        },
        {
          "text": "CHARGER HP",
          "points": 14,
          "aliases": [
            "charger",
            "casan",
            "kabel"
          ]
        },
        {
          "text": "KAOS KAKI",
          "points": 11,
          "aliases": [
            "kaus kaki"
          ]
        },
        {
          "text": "PULPEN",
          "points": 9,
          "aliases": [
            "pena",
            "pensil"
          ]
        },
        {
          "text": "KACAMATA",
          "points": 7,
          "aliases": [
            "kacamata"
          ]
        },
        {
          "text": "GUNTING",
          "points": 5,
          "aliases": [
            "pisau"
          ]
        },
        {
          "text": "MANCIS",
          "points": 4,
          "aliases": [
            "korek",
            "sisir"
          ]
        }
      ]
    },
    {
      "id": "btk_q5",
      "category": "Parjalanan",
      "question": "Inganan wisata aha di Sumatra Utara na paling rame roan halak?",
      "answers": [
        {
          "text": "TAO TOBA",
          "points": 36,
          "aliases": [
            "danau toba",
            "toba"
          ]
        },
        {
          "text": "SAMOSIR",
          "points": 20,
          "aliases": [
            "pulau samosir",
            "tomok",
            "tuk tuk"
          ]
        },
        {
          "text": "BERASTAGI",
          "points": 14,
          "aliases": [
            "karo"
          ]
        },
        {
          "text": "PARAPAT",
          "points": 10,
          "aliases": [
            "simalungun"
          ]
        },
        {
          "text": "SIPISO PISO",
          "points": 7,
          "aliases": [
            "air terjun"
          ]
        },
        {
          "text": "BALIGE",
          "points": 5,
          "aliases": [
            "tarutung"
          ]
        },
        {
          "text": "BUKIT LAWANG",
          "points": 4,
          "aliases": [
            "orangutan"
          ]
        },
        {
          "text": "KOTA MEDAN",
          "points": 4,
          "aliases": [
            "medan",
            "sun plaza"
          ]
        }
      ]
    },
    {
      "id": "btk_q6",
      "category": "Hepe & Balanjo",
      "question": "Aha na jumolo dituhor halak dung ro hepe gaji?",
      "answers": [
        {
          "text": "GARAR TAGIHAN",
          "points": 30,
          "aliases": [
            "tagihan",
            "utang",
            "cicilan",
            "listrik"
          ]
        },
        {
          "text": "MANGAN TABO",
          "points": 20,
          "aliases": [
            "makan enak",
            "makan",
            "lapo"
          ]
        },
        {
          "text": "BALANJO JABU",
          "points": 14,
          "aliases": [
            "belanja",
            "sembako",
            "pasar"
          ]
        },
        {
          "text": "SIMPAN HEPE",
          "points": 11,
          "aliases": [
            "tabungan",
            "nabung"
          ]
        },
        {
          "text": "MANUHOR BAJU",
          "points": 8,
          "aliases": [
            "baju",
            "sepatu",
            "pahean"
          ]
        },
        {
          "text": "ISI BENSIN",
          "points": 7,
          "aliases": [
            "bensin",
            "bbm"
          ]
        },
        {
          "text": "KIRIM NATUA TUA",
          "points": 6,
          "aliases": [
            "orang tua",
            "natua tua",
            "keluarga"
          ]
        },
        {
          "text": "MARDALAN DALAN",
          "points": 4,
          "aliases": [
            "liburan",
            "jalan"
          ]
        }
      ]
    }
  ],
  "jv": [
    {
      "id": "jv_q1",
      "category": "Esuk-esuk",
      "question": "Sebutna apa sing biasa dilakoni wong pas tangi turu esuk!",
      "answers": [
        {
          "text": "NDELOK HP",
          "points": 28,
          "aliases": [
            "hp",
            "cek hp",
            "wa",
            "ponsel"
          ]
        },
        {
          "text": "NGOMBE BANYU",
          "points": 20,
          "aliases": [
            "ngombe",
            "minum",
            "banyu",
            "kopi",
            "teh"
          ]
        },
        {
          "text": "MENYANG KAMAR",
          "points": 16,
          "aliases": [
            "adus",
            "mandi",
            "wc",
            "raup",
            "toilet"
          ]
        },
        {
          "text": "NDONGO",
          "points": 11,
          "aliases": [
            "doa",
            "sholat",
            "berdoa",
            "sembahyang"
          ]
        },
        {
          "text": "MULET",
          "points": 8,
          "aliases": [
            "ngulet",
            "olahraga",
            "angop"
          ]
        },
        {
          "text": "NATA KASUR",
          "points": 7,
          "aliases": [
            "kasur",
            "bantal",
            "kemul",
            "beres"
          ]
        },
        {
          "text": "MATENI ALARM",
          "points": 5,
          "aliases": [
            "alarm",
            "weker"
          ]
        },
        {
          "text": "NDELOK JAM",
          "points": 5,
          "aliases": [
            "jam",
            "wektu"
          ]
        }
      ]
    },
    {
      "id": "jv_q2",
      "category": "Panganan Jawa",
      "question": "Panganan khas Jawa apa sing paling disenengi wong?",
      "answers": [
        {
          "text": "GUDEG",
          "points": 26,
          "aliases": [
            "gudeg jogja"
          ]
        },
        {
          "text": "RAWON",
          "points": 20,
          "aliases": [
            "rawon setan",
            "surabaya"
          ]
        },
        {
          "text": "SOTO AYAM",
          "points": 16,
          "aliases": [
            "soto",
            "soto lamongan",
            "soto kudus"
          ]
        },
        {
          "text": "PECEL",
          "points": 12,
          "aliases": [
            "sego pecel",
            "pecel madiun"
          ]
        },
        {
          "text": "BAKSO",
          "points": 10,
          "aliases": [
            "bakso malang"
          ]
        },
        {
          "text": "SEGO LIWET",
          "points": 7,
          "aliases": [
            "liwet",
            "solo"
          ]
        },
        {
          "text": "MENDOAN",
          "points": 5,
          "aliases": [
            "tempe",
            "tempe mendoan",
            "gorengan"
          ]
        },
        {
          "text": "LUMPIA",
          "points": 4,
          "aliases": [
            "semarang",
            "getuk"
          ]
        }
      ]
    },
    {
      "id": "jv_q3",
      "category": "Kerja & Dalan",
      "question": "Alasan paling klasik wong telat teka menyang kantor utawa sekolah?",
      "answers": [
        {
          "text": "MACET",
          "points": 32,
          "aliases": [
            "dalan macet",
            "lalu lintas"
          ]
        },
        {
          "text": "KAWANAN TANGI",
          "points": 22,
          "aliases": [
            "kesiangan",
            "keturon",
            "telat tangi"
          ]
        },
        {
          "text": "BAN BOCOR",
          "points": 14,
          "aliases": [
            "bocor",
            "mogok",
            "motor rusak"
          ]
        },
        {
          "text": "UDAN DERES",
          "points": 10,
          "aliases": [
            "udan",
            "hujan",
            "banjir"
          ]
        },
        {
          "text": "LARA",
          "points": 8,
          "aliases": [
            "sakit",
            "masuk angin",
            "mumet"
          ]
        },
        {
          "text": "LALI KUNCI",
          "points": 6,
          "aliases": [
            "kunci",
            "dompet"
          ]
        },
        {
          "text": "ANA REWANG",
          "points": 4,
          "aliases": [
            "keluarga",
            "kondangan",
            "hajatan"
          ]
        },
        {
          "text": "ANTRI BENSIN",
          "points": 4,
          "aliases": [
            "bensin",
            "pertamina"
          ]
        }
      ]
    },
    {
      "id": "jv_q4",
      "category": "Ning Omah",
      "question": "Barang apa sing paling kerep ilang ning njero omah?",
      "answers": [
        {
          "text": "REMOTE TV",
          "points": 28,
          "aliases": [
            "remote",
            "remot"
          ]
        },
        {
          "text": "KUNCI",
          "points": 22,
          "aliases": [
            "kunci omah",
            "kunci motor"
          ]
        },
        {
          "text": "CHARGER HP",
          "points": 14,
          "aliases": [
            "charger",
            "casan",
            "kabel"
          ]
        },
        {
          "text": "KAOS KAKI",
          "points": 11,
          "aliases": [
            "kaus kaki"
          ]
        },
        {
          "text": "PULPEN",
          "points": 9,
          "aliases": [
            "pena",
            "bolpen"
          ]
        },
        {
          "text": "KACAMATA",
          "points": 7,
          "aliases": [
            "kacamata"
          ]
        },
        {
          "text": "GUNTING",
          "points": 5,
          "aliases": [
            "lading",
            "pisau"
          ]
        },
        {
          "text": "TUPPERWARE",
          "points": 4,
          "aliases": [
            "wadah",
            "korek",
            "jungkat"
          ]
        }
      ]
    },
    {
      "id": "jv_q5",
      "category": "Tanggal Tuwa",
      "question": "Panganan apa sing paling kerep dipangan pas tanggal tuwa?",
      "answers": [
        {
          "text": "MIE INSTAN",
          "points": 34,
          "aliases": [
            "mie",
            "indomie",
            "mi instan"
          ]
        },
        {
          "text": "ENDOG CEPLOK",
          "points": 20,
          "aliases": [
            "endog",
            "telur",
            "telor",
            "dadar"
          ]
        },
        {
          "text": "TEMPE TAHU",
          "points": 14,
          "aliases": [
            "tempe",
            "tahu"
          ]
        },
        {
          "text": "SEGO KECAP",
          "points": 10,
          "aliases": [
            "sego",
            "nasi kecap",
            "uyah"
          ]
        },
        {
          "text": "ANGKRINGAN",
          "points": 8,
          "aliases": [
            "sego kucing",
            "warteg"
          ]
        },
        {
          "text": "SARDEN",
          "points": 6,
          "aliases": [
            "ikan kaleng"
          ]
        },
        {
          "text": "ROTI TAWAR",
          "points": 4,
          "aliases": [
            "roti"
          ]
        },
        {
          "text": "GORENGAN",
          "points": 4,
          "aliases": [
            "bakwan",
            "pisang goreng"
          ]
        }
      ]
    },
    {
      "id": "jv_q6",
      "category": "Dhuwit Gajian",
      "question": "Apa sing langsung dituku pas dhuwit gaji wis mlebu?",
      "answers": [
        {
          "text": "MBAYAR TAGIHAN",
          "points": 30,
          "aliases": [
            "tagihan",
            "utang",
            "cicilan",
            "listrik"
          ]
        },
        {
          "text": "MANGAN ENAK",
          "points": 20,
          "aliases": [
            "makan enak",
            "jajan",
            "kuliner"
          ]
        },
        {
          "text": "BLANJA BULANAN",
          "points": 14,
          "aliases": [
            "belanja",
            "sembako",
            "pasar"
          ]
        },
        {
          "text": "CELENGAN",
          "points": 11,
          "aliases": [
            "nabung",
            "tabungan"
          ]
        },
        {
          "text": "TUKU KLAMBI",
          "points": 8,
          "aliases": [
            "klambi",
            "baju",
            "sepatu"
          ]
        },
        {
          "text": "ISI BENSIN",
          "points": 7,
          "aliases": [
            "bensin",
            "bbm"
          ]
        },
        {
          "text": "KIRIM WONG TUWA",
          "points": 6,
          "aliases": [
            "orang tua",
            "simbah",
            "keluarga"
          ]
        },
        {
          "text": "DOLAN",
          "points": 4,
          "aliases": [
            "liburan",
            "piknik"
          ]
        }
      ]
    }
  ],
  "su": [
    {
      "id": "su_q1",
      "category": "Isuk-isuk",
      "question": "Sebutkeun naon nu sok dipigawé jalma pas hudang saré isuk-isuk!",
      "answers": [
        {
          "text": "NINGALI HP",
          "points": 28,
          "aliases": [
            "hp",
            "cek hp",
            "wa",
            "ponsel"
          ]
        },
        {
          "text": "NGINUM CAI",
          "points": 20,
          "aliases": [
            "nginum",
            "minum",
            "cai",
            "kopi",
            "teh"
          ]
        },
        {
          "text": "KA KAMAR MANDI",
          "points": 16,
          "aliases": [
            "mandi",
            "wc",
            "sibeungeut",
            "toilet"
          ]
        },
        {
          "text": "NGADOA",
          "points": 11,
          "aliases": [
            "doa",
            "sholat",
            "berdoa"
          ]
        },
        {
          "text": "NGULIAT",
          "points": 8,
          "aliases": [
            "olahraga",
            "ngulet",
            "ngahuleng"
          ]
        },
        {
          "text": "MERESAN KASUR",
          "points": 7,
          "aliases": [
            "kasur",
            "bantal",
            "simbut"
          ]
        },
        {
          "text": "MAREUMAN ALARM",
          "points": 5,
          "aliases": [
            "alarm",
            "weker"
          ]
        },
        {
          "text": "NINGALI JAM",
          "points": 5,
          "aliases": [
            "jam",
            "waktu"
          ]
        }
      ]
    },
    {
      "id": "su_q2",
      "category": "Kadaharan Sunda",
      "question": "Kadaharan has Sunda naon anu pangdipikaresepna?",
      "answers": [
        {
          "text": "SEBLAK",
          "points": 26,
          "aliases": [
            "seblak bandung"
          ]
        },
        {
          "text": "BATAGOR",
          "points": 20,
          "aliases": [
            "siomay",
            "baso tahu"
          ]
        },
        {
          "text": "NASI LIWET",
          "points": 16,
          "aliases": [
            "sangu liwet",
            "liwet"
          ]
        },
        {
          "text": "KAREDOK",
          "points": 12,
          "aliases": [
            "lotek",
            "lalab"
          ]
        },
        {
          "text": "SURABI",
          "points": 9,
          "aliases": [
            "serabi",
            "peuyeum"
          ]
        },
        {
          "text": "SOTO BANDUNG",
          "points": 7,
          "aliases": [
            "soto"
          ]
        },
        {
          "text": "CIRENG",
          "points": 6,
          "aliases": [
            "cimol",
            "cilok",
            "bala bala"
          ]
        },
        {
          "text": "MIE KOCOK",
          "points": 4,
          "aliases": [
            "empal gentong",
            "tahu gejrot"
          ]
        }
      ]
    },
    {
      "id": "su_q3",
      "category": "Gawé & Jalan",
      "question": "Alesan naon anu pangseringna dipaké lamun telat ka kantor atanapi sakola?",
      "answers": [
        {
          "text": "MACET",
          "points": 32,
          "aliases": [
            "jalan macet",
            "lalu lintas"
          ]
        },
        {
          "text": "KABEURANGAN",
          "points": 22,
          "aliases": [
            "kesiangan",
            "telat hudang",
            "kerek"
          ]
        },
        {
          "text": "BAN BOCOR",
          "points": 14,
          "aliases": [
            "bocor",
            "mogok",
            "motor ruksak"
          ]
        },
        {
          "text": "HUJAN GEDE",
          "points": 10,
          "aliases": [
            "hujan",
            "banjir"
          ]
        },
        {
          "text": "GEURING",
          "points": 8,
          "aliases": [
            "sakit",
            "rieut",
            "muriang"
          ]
        },
        {
          "text": "POHO KONCI",
          "points": 6,
          "aliases": [
            "konci",
            "kunci",
            "dompet"
          ]
        },
        {
          "text": "AYA KAPERLUAN",
          "points": 4,
          "aliases": [
            "kulawarga",
            "keluarga",
            "kondangan"
          ]
        },
        {
          "text": "ANTRI BENSIN",
          "points": 4,
          "aliases": [
            "bensin",
            "bbm"
          ]
        }
      ]
    },
    {
      "id": "su_q4",
      "category": "Di Imah",
      "question": "Barang naon anu pangseringna leungit di jero imah?",
      "answers": [
        {
          "text": "REMOTE TV",
          "points": 28,
          "aliases": [
            "remote",
            "remot"
          ]
        },
        {
          "text": "KONCI IMAH",
          "points": 22,
          "aliases": [
            "kunci",
            "konci",
            "konci motor"
          ]
        },
        {
          "text": "CHARGER HP",
          "points": 14,
          "aliases": [
            "charger",
            "casan",
            "kabel"
          ]
        },
        {
          "text": "KAOS KAKI",
          "points": 11,
          "aliases": [
            "kaus kaki"
          ]
        },
        {
          "text": "PULPEN",
          "points": 9,
          "aliases": [
            "pena",
            "patlot"
          ]
        },
        {
          "text": "KACAMATA",
          "points": 7,
          "aliases": [
            "tasma"
          ]
        },
        {
          "text": "GUNTING",
          "points": 5,
          "aliases": [
            "peso"
          ]
        },
        {
          "text": "SISIR",
          "points": 4,
          "aliases": [
            "pameteng",
            "korek",
            "sendok"
          ]
        }
      ]
    },
    {
      "id": "su_q5",
      "category": "Tanggal Kolot",
      "question": "Kadaharan naon anu sok didahar pas tanggal kolot?",
      "answers": [
        {
          "text": "MIE INSTAN",
          "points": 34,
          "aliases": [
            "mie",
            "indomie",
            "mi instan"
          ]
        },
        {
          "text": "ENDOG CEPLOK",
          "points": 20,
          "aliases": [
            "endog",
            "telur",
            "dadar"
          ]
        },
        {
          "text": "TEMPE TAHU",
          "points": 14,
          "aliases": [
            "tempe",
            "tahu"
          ]
        },
        {
          "text": "SANGU KECAP",
          "points": 10,
          "aliases": [
            "nasi kecap",
            "sangu",
            "uyah"
          ]
        },
        {
          "text": "WARTEG",
          "points": 8,
          "aliases": [
            "nasi bungkus"
          ]
        },
        {
          "text": "SARDEN",
          "points": 6,
          "aliases": [
            "lauk kaleng"
          ]
        },
        {
          "text": "ROTI TAWAR",
          "points": 4,
          "aliases": [
            "roti"
          ]
        },
        {
          "text": "GORENGAN",
          "points": 4,
          "aliases": [
            "bala bala",
            "gehu",
            "comro"
          ]
        }
      ]
    },
    {
      "id": "su_q6",
      "category": "Gajian",
      "question": "Naon anu langsung dibeuli pas duit gaji kakara asup?",
      "answers": [
        {
          "text": "MAYAR TAGIHAN",
          "points": 30,
          "aliases": [
            "tagihan",
            "hutang",
            "cicilan",
            "listrik"
          ]
        },
        {
          "text": "TUANG ENAK",
          "points": 20,
          "aliases": [
            "makan enak",
            "dahar",
            "jajan"
          ]
        },
        {
          "text": "BALANJA BULANAN",
          "points": 14,
          "aliases": [
            "belanja",
            "sembako",
            "pasar"
          ]
        },
        {
          "text": "NABUNG",
          "points": 11,
          "aliases": [
            "tabungan",
            "celengan"
          ]
        },
        {
          "text": "MEULI BAJU",
          "points": 8,
          "aliases": [
            "baju",
            "sapatu",
            "acuk"
          ]
        },
        {
          "text": "EUSI BENSIN",
          "points": 7,
          "aliases": [
            "bensin",
            "bbm"
          ]
        },
        {
          "text": "KIRIM KOLOT",
          "points": 6,
          "aliases": [
            "orang tua",
            "kolot",
            "indung"
          ]
        },
        {
          "text": "ULIN ULIN",
          "points": 4,
          "aliases": [
            "liburan",
            "piknik",
            "jalan jalan"
          ]
        }
      ]
    }
  ],
  "min": [
    {
      "id": "min_q1",
      "category": "Pagi Hari",
      "question": "Sabuikan apo nan biaso dikarajoan urang katiko baru jago pagi!",
      "answers": [
        {
          "text": "CALIAK HP",
          "points": 28,
          "aliases": [
            "hp",
            "cek hp",
            "wa",
            "ponsel"
          ]
        },
        {
          "text": "MINUM AIA",
          "points": 20,
          "aliases": [
            "minum",
            "aia",
            "kopi",
            "teh",
            "air"
          ]
        },
        {
          "text": "KA KAMAR MANDI",
          "points": 16,
          "aliases": [
            "mandi",
            "wc",
            "cuci muka",
            "toilet"
          ]
        },
        {
          "text": "BADOA",
          "points": 11,
          "aliases": [
            "doa",
            "sumbayang",
            "sholat"
          ]
        },
        {
          "text": "MANUNGGUANG",
          "points": 8,
          "aliases": [
            "ngulet",
            "olahraga",
            "peregangan"
          ]
        },
        {
          "text": "MARAPIAN KASUA",
          "points": 7,
          "aliases": [
            "kasua",
            "kasur",
            "bantal"
          ]
        },
        {
          "text": "MATIAN ALARM",
          "points": 5,
          "aliases": [
            "alarm",
            "weker"
          ]
        },
        {
          "text": "CALIAK JAM",
          "points": 5,
          "aliases": [
            "jam",
            "waktu"
          ]
        }
      ]
    },
    {
      "id": "min_q2",
      "category": "Makanan Minang",
      "question": "Lauk khas Padang apo nan paliang lamak jo dicari urang?",
      "answers": [
        {
          "text": "RENDANG",
          "points": 34,
          "aliases": [
            "randang"
          ]
        },
        {
          "text": "AYAM POP",
          "points": 18,
          "aliases": [
            "ayam"
          ]
        },
        {
          "text": "DENDENG BALADO",
          "points": 14,
          "aliases": [
            "dendeng",
            "balado"
          ]
        },
        {
          "text": "SATE PADANG",
          "points": 10,
          "aliases": [
            "sate"
          ]
        },
        {
          "text": "GULAI TUNJANG",
          "points": 8,
          "aliases": [
            "tunjang",
            "kikil",
            "gulai"
          ]
        },
        {
          "text": "AYAM GULAI",
          "points": 6,
          "aliases": [
            "gulai ayam"
          ]
        },
        {
          "text": "TELUR DADAR",
          "points": 5,
          "aliases": [
            "talua",
            "talua dadar"
          ]
        },
        {
          "text": "SAMBAL IJO",
          "points": 5,
          "aliases": [
            "sambalado",
            "cabe ijo"
          ]
        }
      ]
    },
    {
      "id": "min_q3",
      "category": "Karajo & Jalan",
      "question": "Alasan apo nan paliang klasik urang talambek tibo ka kantua atau sikola?",
      "answers": [
        {
          "text": "MACET DI JALAN",
          "points": 32,
          "aliases": [
            "macet",
            "lalu lintas"
          ]
        },
        {
          "text": "KASIANGAN JAGO",
          "points": 22,
          "aliases": [
            "kesiangan",
            "jago",
            "talambek"
          ]
        },
        {
          "text": "BAN BOCOR",
          "points": 14,
          "aliases": [
            "bocor",
            "mogok",
            "oto rusak"
          ]
        },
        {
          "text": "HUJAN LABEK",
          "points": 10,
          "aliases": [
            "hujan",
            "ujan"
          ]
        },
        {
          "text": "SAKIK",
          "points": 8,
          "aliases": [
            "sakit",
            "damam",
            "pusing"
          ]
        },
        {
          "text": "LUPO KUNCI",
          "points": 6,
          "aliases": [
            "kunci",
            "dompet"
          ]
        },
        {
          "text": "ADO BARALEK",
          "points": 4,
          "aliases": [
            "baralek",
            "kondangan",
            "keluarga"
          ]
        },
        {
          "text": "ANTRI BENSIN",
          "points": 4,
          "aliases": [
            "bensin",
            "bbm"
          ]
        }
      ]
    },
    {
      "id": "min_q4",
      "category": "Di Rumah",
      "question": "Banda apo nan paliang acok hilang di dalam rumah?",
      "answers": [
        {
          "text": "REMOTE TV",
          "points": 28,
          "aliases": [
            "remote",
            "remot"
          ]
        },
        {
          "text": "KUNCI RUMAH",
          "points": 22,
          "aliases": [
            "kunci",
            "kunci oto",
            "kunci motor"
          ]
        },
        {
          "text": "CHARGER HP",
          "points": 14,
          "aliases": [
            "charger",
            "casan",
            "kabel"
          ]
        },
        {
          "text": "KAOS KAKI",
          "points": 11,
          "aliases": [
            "kaus kaki"
          ]
        },
        {
          "text": "PULPEN",
          "points": 9,
          "aliases": [
            "pena",
            "pensil"
          ]
        },
        {
          "text": "KACAMATO",
          "points": 7,
          "aliases": [
            "kacamata"
          ]
        },
        {
          "text": "GUNTIANG",
          "points": 5,
          "aliases": [
            "gunting",
            "pisau"
          ]
        },
        {
          "text": "SISEK",
          "points": 4,
          "aliases": [
            "sisir",
            "mancis",
            "korek"
          ]
        }
      ]
    },
    {
      "id": "min_q5",
      "category": "Tanggal Tuo",
      "question": "Makanan apo nan paliang acok dimakan pas tanggal tuo?",
      "answers": [
        {
          "text": "MIE INSTAN",
          "points": 34,
          "aliases": [
            "mie",
            "indomie",
            "mi"
          ]
        },
        {
          "text": "TALUA CEPLOK",
          "points": 20,
          "aliases": [
            "talua",
            "telur",
            "dadar"
          ]
        },
        {
          "text": "TEMPE TAHU",
          "points": 14,
          "aliases": [
            "tempe",
            "tahu"
          ]
        },
        {
          "text": "NASI KECAP",
          "points": 10,
          "aliases": [
            "nasi",
            "kecap",
            "garam"
          ]
        },
        {
          "text": "LAPAU",
          "points": 8,
          "aliases": [
            "warteg",
            "nasi bungkus"
          ]
        },
        {
          "text": "SARDEN",
          "points": 6,
          "aliases": [
            "ikan kaleng"
          ]
        },
        {
          "text": "ROTI TAWAR",
          "points": 4,
          "aliases": [
            "roti"
          ]
        },
        {
          "text": "GORENGAN",
          "points": 4,
          "aliases": [
            "pisang goreng",
            "sala lauak"
          ]
        }
      ]
    },
    {
      "id": "min_q6",
      "category": "Pitih Gaji",
      "question": "Apo nan langsuang dibali pas pitih gaji baru masuak?",
      "answers": [
        {
          "text": "BAYIA TAGIHAN",
          "points": 30,
          "aliases": [
            "tagihan",
            "utang",
            "cicilan",
            "listrik"
          ]
        },
        {
          "text": "MAKAN LAMAK",
          "points": 20,
          "aliases": [
            "makan enak",
            "makan",
            "lamak"
          ]
        },
        {
          "text": "BALANJO BULANAN",
          "points": 14,
          "aliases": [
            "belanja",
            "sembako",
            "pasa"
          ]
        },
        {
          "text": "TABUNGAN",
          "points": 11,
          "aliases": [
            "nabung",
            "simpan pitih"
          ]
        },
        {
          "text": "BALI BAJU",
          "points": 8,
          "aliases": [
            "baju",
            "sapatu",
            "sepatu"
          ]
        },
        {
          "text": "ISI BENSIN",
          "points": 7,
          "aliases": [
            "bensin",
            "bbm"
          ]
        },
        {
          "text": "KIRIM URANG TUO",
          "points": 6,
          "aliases": [
            "orang tua",
            "amak",
            "abak"
          ]
        },
        {
          "text": "RAUN RAUN",
          "points": 4,
          "aliases": [
            "liburan",
            "jalan jalan"
          ]
        }
      ]
    }
  ]
}

FAST_MONEY_BY_LANG: Dict[str, List[dict]] = {
  "id": [
    {
      "id": "fm1",
      "title": "Set 1 — Klasik Nusantara",
      "questions": [
        {
          "id": "fm1_1",
          "question": "Sebutkan minuman panas favorit saat hujan turun!",
          "answers": [
            {
              "text": "KOPI",
              "points": 34,
              "aliases": [
                "kopi hitam",
                "kopi susu",
                "tubruk"
              ]
            },
            {
              "text": "TEH HANGAT",
              "points": 28,
              "aliases": [
                "teh",
                "teh manis",
                "teh tawar"
              ]
            },
            {
              "text": "WEDANG JAHE",
              "points": 16,
              "aliases": [
                "jahe",
                "bandrek",
                "bajigur",
                "sekoteng"
              ]
            },
            {
              "text": "COKLAT",
              "points": 12,
              "aliases": [
                "coklat panas",
                "cokelat",
                "milo",
                "susu coklat"
              ]
            },
            {
              "text": "SUSU HANGAT",
              "points": 10,
              "aliases": [
                "susu",
                "stmc",
                "jahe susu"
              ]
            }
          ]
        },
        {
          "id": "fm1_2",
          "question": "Sebutkan nama kota di Indonesia yang terkenal wisata kulinernya!",
          "answers": [
            {
              "text": "BANDUNG",
              "points": 30,
              "aliases": [
                "bdg"
              ]
            },
            {
              "text": "YOGYAKARTA",
              "points": 28,
              "aliases": [
                "jogja",
                "yogya",
                "djogja"
              ]
            },
            {
              "text": "SEMARANG",
              "points": 14,
              "aliases": []
            },
            {
              "text": "SOLO",
              "points": 12,
              "aliases": [
                "surakarta"
              ]
            },
            {
              "text": "SURABAYA",
              "points": 10,
              "aliases": [
                "sby"
              ]
            },
            {
              "text": "PADANG",
              "points": 6,
              "aliases": [
                "makassar",
                "medan",
                "palembang"
              ]
            }
          ]
        },
        {
          "id": "fm1_3",
          "question": "Berapa jam ideal waktu tidur orang dewasa setiap malam?",
          "answers": [
            {
              "text": "8 JAM",
              "points": 42,
              "aliases": [
                "8",
                "delapan",
                "delapan jam"
              ]
            },
            {
              "text": "7 JAM",
              "points": 28,
              "aliases": [
                "7",
                "tujuh",
                "tujuh jam"
              ]
            },
            {
              "text": "6 JAM",
              "points": 18,
              "aliases": [
                "6",
                "enam",
                "enam jam"
              ]
            },
            {
              "text": "9 JAM",
              "points": 8,
              "aliases": [
                "9",
                "sembilan"
              ]
            },
            {
              "text": "5 JAM",
              "points": 4,
              "aliases": [
                "5",
                "lima"
              ]
            }
          ]
        },
        {
          "id": "fm1_4",
          "question": "Sebutkan buah yang kulitnya berwarna kuning saat matang!",
          "answers": [
            {
              "text": "PISANG",
              "points": 48,
              "aliases": []
            },
            {
              "text": "MANGGA",
              "points": 20,
              "aliases": []
            },
            {
              "text": "NANAS",
              "points": 14,
              "aliases": []
            },
            {
              "text": "LEMON",
              "points": 10,
              "aliases": [
                "jeruk",
                "belimbing"
              ]
            },
            {
              "text": "PEPAYA",
              "points": 8,
              "aliases": [
                "melon",
                "durian"
              ]
            }
          ]
        },
        {
          "id": "fm1_5",
          "question": "Sebutkan warna yang paling sering dipakai untuk mobil di jalanan!",
          "answers": [
            {
              "text": "HITAM",
              "points": 36,
              "aliases": [
                "black"
              ]
            },
            {
              "text": "PUTIH",
              "points": 32,
              "aliases": [
                "white"
              ]
            },
            {
              "text": "SILVER",
              "points": 16,
              "aliases": [
                "perak",
                "abu",
                "abu abu"
              ]
            },
            {
              "text": "MERAH",
              "points": 10,
              "aliases": [
                "red"
              ]
            },
            {
              "text": "BIRU",
              "points": 6,
              "aliases": [
                "blue"
              ]
            }
          ]
        }
      ]
    },
    {
      "id": "fm2",
      "title": "Set 2 — Harian & Santai",
      "questions": [
        {
          "id": "fm2_1",
          "question": "Sebutkan lauk pendamping yang hampir selalu ada bersama nasi goreng!",
          "answers": [
            {
              "text": "TELUR",
              "points": 40,
              "aliases": [
                "telor",
                "ceplok",
                "dadar"
              ]
            },
            {
              "text": "KERUPUK",
              "points": 26,
              "aliases": [
                "krupuk",
                "emping"
              ]
            },
            {
              "text": "AYAM SUWIR",
              "points": 16,
              "aliases": [
                "ayam",
                "sosis",
                "bakso"
              ]
            },
            {
              "text": "TIMUN",
              "points": 10,
              "aliases": [
                "acar",
                "tomat"
              ]
            },
            {
              "text": "BAWANG GOR",
              "points": 8,
              "aliases": [
                "bawang goreng",
                "sambal"
              ]
            }
          ]
        },
        {
          "id": "fm2_2",
          "question": "Sebutkan hewan yang sering dipelihara di rumah!",
          "answers": [
            {
              "text": "KUCING",
              "points": 46,
              "aliases": [
                "cat"
              ]
            },
            {
              "text": "ANJING",
              "points": 24,
              "aliases": [
                "dog"
              ]
            },
            {
              "text": "IKAN",
              "points": 14,
              "aliases": [
                "cupang",
                "koi",
                "akuarium"
              ]
            },
            {
              "text": "BURUNG",
              "points": 10,
              "aliases": [
                "lovebird",
                "kenari"
              ]
            },
            {
              "text": "HAMSTER",
              "points": 6,
              "aliases": [
                "kelinci",
                "kura kura"
              ]
            }
          ]
        },
        {
          "id": "fm2_3",
          "question": "Sebutkan bagian tubuh yang paling sering pegal setelah kerja!",
          "answers": [
            {
              "text": "PUNGGUNG",
              "points": 34,
              "aliases": [
                "pinggang",
                "belakang"
              ]
            },
            {
              "text": "LEHER",
              "points": 26,
              "aliases": [
                "tengkuk"
              ]
            },
            {
              "text": "BAHU",
              "points": 18,
              "aliases": [
                "pundak"
              ]
            },
            {
              "text": "KAKI",
              "points": 14,
              "aliases": [
                "betis",
                "telapak"
              ]
            },
            {
              "text": "MATA",
              "points": 8,
              "aliases": [
                "kepala",
                "tangan"
              ]
            }
          ]
        },
        {
          "id": "fm2_4",
          "question": "Sebutkan benda yang wajib dibawa saat pergi ke pantai!",
          "answers": [
            {
              "text": "KACAMATA",
              "points": 32,
              "aliases": [
                "kacamata hitam",
                "sunglasses"
              ]
            },
            {
              "text": "SUNSCREEN",
              "points": 26,
              "aliases": [
                "sunblock",
                "tabir surya"
              ]
            },
            {
              "text": "SANDAL",
              "points": 18,
              "aliases": [
                "sendal",
                "jepit"
              ]
            },
            {
              "text": "TOPI",
              "points": 14,
              "aliases": [
                "baju ganti",
                "handuk"
              ]
            },
            {
              "text": "KAMERA HP",
              "points": 10,
              "aliases": [
                "hp",
                "kamera",
                "tikar"
              ]
            }
          ]
        },
        {
          "id": "fm2_5",
          "question": "Sebutkan nama hari yang paling ditunggu pekerja kantoran!",
          "answers": [
            {
              "text": "SABTU",
              "points": 38,
              "aliases": [
                "weekend"
              ]
            },
            {
              "text": "JUMAT",
              "points": 32,
              "aliases": [
                "tgif"
              ]
            },
            {
              "text": "MINGGU",
              "points": 22,
              "aliases": [
                "ahad"
              ]
            },
            {
              "text": "SENIN",
              "points": 5,
              "aliases": []
            },
            {
              "text": "KAMIS",
              "points": 3,
              "aliases": []
            }
          ]
        }
      ]
    }
  ],
  "en-US": [
    {
      "id": "fm_en_us_1",
      "title": "Set 1 — American Classic",
      "questions": [
        {
          "id": "fm_en_us_1_1",
          "question": "Name a hot drink people love on a cold winter day.",
          "answers": [
            {
              "text": "HOT COCOA",
              "points": 36,
              "aliases": [
                "chocolate",
                "cocoa",
                "hot chocolate"
              ]
            },
            {
              "text": "COFFEE",
              "points": 34,
              "aliases": [
                "latte",
                "espresso"
              ]
            },
            {
              "text": "TEA",
              "points": 16,
              "aliases": [
                "green tea",
                "chai"
              ]
            },
            {
              "text": "APPLE CIDER",
              "points": 10,
              "aliases": [
                "cider"
              ]
            },
            {
              "text": "SOUP",
              "points": 4,
              "aliases": [
                "broth"
              ]
            }
          ]
        },
        {
          "id": "fm_en_us_1_2",
          "question": "Name a big US city famous for tourism.",
          "answers": [
            {
              "text": "NEW YORK",
              "points": 42,
              "aliases": [
                "nyc",
                "manhattan"
              ]
            },
            {
              "text": "LOS ANGELES",
              "points": 20,
              "aliases": [
                "la",
                "hollywood"
              ]
            },
            {
              "text": "LAS VEGAS",
              "points": 16,
              "aliases": [
                "vegas"
              ]
            },
            {
              "text": "CHICAGO",
              "points": 12,
              "aliases": []
            },
            {
              "text": "MIAMI",
              "points": 10,
              "aliases": [
                "orlando"
              ]
            }
          ]
        },
        {
          "id": "fm_en_us_1_3",
          "question": "How many hours of sleep should adults get every night?",
          "answers": [
            {
              "text": "8 HOURS",
              "points": 48,
              "aliases": [
                "8",
                "eight"
              ]
            },
            {
              "text": "7 HOURS",
              "points": 28,
              "aliases": [
                "7",
                "seven"
              ]
            },
            {
              "text": "6 HOURS",
              "points": 14,
              "aliases": [
                "6",
                "six"
              ]
            },
            {
              "text": "9 HOURS",
              "points": 6,
              "aliases": [
                "9",
                "nine"
              ]
            },
            {
              "text": "5 HOURS",
              "points": 4,
              "aliases": [
                "5",
                "five"
              ]
            }
          ]
        },
        {
          "id": "fm_en_us_1_4",
          "question": "Name a yellow fruit.",
          "answers": [
            {
              "text": "BANANA",
              "points": 54,
              "aliases": []
            },
            {
              "text": "LEMON",
              "points": 22,
              "aliases": []
            },
            {
              "text": "PINEAPPLE",
              "points": 12,
              "aliases": []
            },
            {
              "text": "MANGO",
              "points": 8,
              "aliases": []
            },
            {
              "text": "GRAPEFRUIT",
              "points": 4,
              "aliases": []
            }
          ]
        },
        {
          "id": "fm_en_us_1_5",
          "question": "Name the most popular color for a car.",
          "answers": [
            {
              "text": "BLACK",
              "points": 34,
              "aliases": []
            },
            {
              "text": "WHITE",
              "points": 30,
              "aliases": []
            },
            {
              "text": "SILVER",
              "points": 18,
              "aliases": [
                "gray",
                "grey"
              ]
            },
            {
              "text": "RED",
              "points": 12,
              "aliases": []
            },
            {
              "text": "BLUE",
              "points": 6,
              "aliases": []
            }
          ]
        }
      ]
    }
  ],
  "en-GB": [
    {
      "id": "fm_en_gb_1",
      "title": "Set 1 — British Classic",
      "questions": [
        {
          "id": "fm_en_gb_1_1",
          "question": "Name a favourite hot drink on a rainy British afternoon.",
          "answers": [
            {
              "text": "TEA",
              "points": 48,
              "aliases": [
                "cuppa",
                "builders tea",
                "brew"
              ]
            },
            {
              "text": "COFFEE",
              "points": 28,
              "aliases": [
                "latte"
              ]
            },
            {
              "text": "HOT CHOC",
              "points": 14,
              "aliases": [
                "hot chocolate",
                "cocoa"
              ]
            },
            {
              "text": "BOVRIL",
              "points": 6,
              "aliases": [
                "soup"
              ]
            },
            {
              "text": "LEMONADE",
              "points": 4,
              "aliases": [
                "mulled wine"
              ]
            }
          ]
        },
        {
          "id": "fm_en_gb_1_2",
          "question": "Name a UK city tourists love to visit.",
          "answers": [
            {
              "text": "LONDON",
              "points": 48,
              "aliases": []
            },
            {
              "text": "EDINBURGH",
              "points": 20,
              "aliases": []
            },
            {
              "text": "MANCHESTER",
              "points": 12,
              "aliases": []
            },
            {
              "text": "BATH",
              "points": 10,
              "aliases": [
                "york",
                "oxford"
              ]
            },
            {
              "text": "LIVERPOOL",
              "points": 10,
              "aliases": []
            }
          ]
        },
        {
          "id": "fm_en_gb_1_3",
          "question": "Name a biscuit people dunk in tea.",
          "answers": [
            {
              "text": "DIGESTIVE",
              "points": 40,
              "aliases": [
                "chocolate digestive"
              ]
            },
            {
              "text": "RICH TEA",
              "points": 24,
              "aliases": []
            },
            {
              "text": "HOBNOB",
              "points": 16,
              "aliases": []
            },
            {
              "text": "BOURBON",
              "points": 12,
              "aliases": []
            },
            {
              "text": "CUSTARD CR",
              "points": 8,
              "aliases": [
                "custard cream",
                "shortbread"
              ]
            }
          ]
        },
        {
          "id": "fm_en_gb_1_4",
          "question": "Name a yellow fruit.",
          "answers": [
            {
              "text": "BANANA",
              "points": 52,
              "aliases": []
            },
            {
              "text": "LEMON",
              "points": 24,
              "aliases": []
            },
            {
              "text": "PINEAPPLE",
              "points": 12,
              "aliases": []
            },
            {
              "text": "MANGO",
              "points": 8,
              "aliases": []
            },
            {
              "text": "MELON",
              "points": 4,
              "aliases": []
            }
          ]
        },
        {
          "id": "fm_en_gb_1_5",
          "question": "Name the day of the week everyone waits for.",
          "answers": [
            {
              "text": "FRIDAY",
              "points": 44,
              "aliases": []
            },
            {
              "text": "SATURDAY",
              "points": 36,
              "aliases": []
            },
            {
              "text": "SUNDAY",
              "points": 14,
              "aliases": []
            },
            {
              "text": "THURSDAY",
              "points": 4,
              "aliases": []
            },
            {
              "text": "MONDAY",
              "points": 2,
              "aliases": []
            }
          ]
        }
      ]
    }
  ],
  "de": [
    {
      "id": "fm_de_1",
      "title": "Set 1 — Familienduell Klassik",
      "questions": [
        {
          "id": "fm_de_1_1",
          "question": "Nennen Sie ein beliebtes Heißgetränk an einem kalten Tag!",
          "answers": [
            {
              "text": "KAFFEE",
              "points": 40,
              "aliases": [
                "espresso",
                "cappuccino"
              ]
            },
            {
              "text": "TEE",
              "points": 30,
              "aliases": [
                "kräutertee",
                "schwarztee"
              ]
            },
            {
              "text": "KAKAO",
              "points": 16,
              "aliases": [
                "heiße schokolade"
              ]
            },
            {
              "text": "GLÜHWEIN",
              "points": 10,
              "aliases": [
                "punsch"
              ]
            },
            {
              "text": "MILCH",
              "points": 4,
              "aliases": [
                "heiße milch"
              ]
            }
          ]
        },
        {
          "id": "fm_de_1_2",
          "question": "Nennen Sie eine große deutsche Stadt!",
          "answers": [
            {
              "text": "BERLIN",
              "points": 38,
              "aliases": []
            },
            {
              "text": "HAMBURG",
              "points": 22,
              "aliases": []
            },
            {
              "text": "MÜNCHEN",
              "points": 20,
              "aliases": [
                "muenchen"
              ]
            },
            {
              "text": "KÖLN",
              "points": 12,
              "aliases": [
                "koeln"
              ]
            },
            {
              "text": "FRANKFURT",
              "points": 8,
              "aliases": []
            }
          ]
        },
        {
          "id": "fm_de_1_3",
          "question": "Wie viele Stunden schlafen Erwachsene idealerweise?",
          "answers": [
            {
              "text": "8 STUNDEN",
              "points": 46,
              "aliases": [
                "8",
                "acht"
              ]
            },
            {
              "text": "7 STUNDEN",
              "points": 28,
              "aliases": [
                "7",
                "sieben"
              ]
            },
            {
              "text": "6 STUNDEN",
              "points": 14,
              "aliases": [
                "6",
                "sechs"
              ]
            },
            {
              "text": "9 STUNDEN",
              "points": 8,
              "aliases": [
                "9",
                "neun"
              ]
            },
            {
              "text": "5 STUNDEN",
              "points": 4,
              "aliases": [
                "5",
                "fünf"
              ]
            }
          ]
        },
        {
          "id": "fm_de_1_4",
          "question": "Nennen Sie eine gelbe Frucht!",
          "answers": [
            {
              "text": "BANANE",
              "points": 52,
              "aliases": []
            },
            {
              "text": "ZITRONE",
              "points": 24,
              "aliases": []
            },
            {
              "text": "ANANAS",
              "points": 12,
              "aliases": []
            },
            {
              "text": "MANGO",
              "points": 8,
              "aliases": []
            },
            {
              "text": "MELONE",
              "points": 4,
              "aliases": []
            }
          ]
        },
        {
          "id": "fm_de_1_5",
          "question": "Nennen Sie eine typische Autofarbe in Deutschland!",
          "answers": [
            {
              "text": "SCHWARZ",
              "points": 36,
              "aliases": []
            },
            {
              "text": "SILBER",
              "points": 24,
              "aliases": [
                "grau"
              ]
            },
            {
              "text": "WEISS",
              "points": 22,
              "aliases": [
                "weiß"
              ]
            },
            {
              "text": "ROT",
              "points": 10,
              "aliases": []
            },
            {
              "text": "BLAU",
              "points": 8,
              "aliases": []
            }
          ]
        }
      ]
    }
  ],
  "pl": [
    {
      "id": "fm_pl_1",
      "title": "Set 1 — Klasyk Familiada",
      "questions": [
        {
          "id": "fm_pl_1_1",
          "question": "Podaj gorący napój na chłodny dzień!",
          "answers": [
            {
              "text": "HERBATA",
              "points": 40,
              "aliases": [
                "herbatka"
              ]
            },
            {
              "text": "KAWA",
              "points": 34,
              "aliases": [
                "espresso"
              ]
            },
            {
              "text": "KAKAO",
              "points": 14,
              "aliases": [
                "czekolada"
              ]
            },
            {
              "text": "GRZANIEC",
              "points": 8,
              "aliases": [
                "wino grzane"
              ]
            },
            {
              "text": "MLEKO",
              "points": 4,
              "aliases": [
                "ciepłe mleko"
              ]
            }
          ]
        },
        {
          "id": "fm_pl_1_2",
          "question": "Podaj duże polskie miasto turystyczne!",
          "answers": [
            {
              "text": "WARSZAWA",
              "points": 34,
              "aliases": []
            },
            {
              "text": "KRAKÓW",
              "points": 32,
              "aliases": [
                "krakow"
              ]
            },
            {
              "text": "GDAŃSK",
              "points": 16,
              "aliases": [
                "gdansk"
              ]
            },
            {
              "text": "WROCŁAW",
              "points": 12,
              "aliases": [
                "wroclaw"
              ]
            },
            {
              "text": "POZNAŃ",
              "points": 6,
              "aliases": [
                "poznan"
              ]
            }
          ]
        },
        {
          "id": "fm_pl_1_3",
          "question": "Ile godzin snu potrzebuje dorosły człowiek?",
          "answers": [
            {
              "text": "8 GODZIN",
              "points": 48,
              "aliases": [
                "8",
                "osiem"
              ]
            },
            {
              "text": "7 GODZIN",
              "points": 26,
              "aliases": [
                "7",
                "siedem"
              ]
            },
            {
              "text": "6 GODZIN",
              "points": 14,
              "aliases": [
                "6",
                "sześć"
              ]
            },
            {
              "text": "9 GODZIN",
              "points": 8,
              "aliases": [
                "9",
                "dziewięć"
              ]
            },
            {
              "text": "5 GODZIN",
              "points": 4,
              "aliases": [
                "5",
                "pięć"
              ]
            }
          ]
        },
        {
          "id": "fm_pl_1_4",
          "question": "Podaj żółty owoc!",
          "answers": [
            {
              "text": "BANAN",
              "points": 52,
              "aliases": []
            },
            {
              "text": "CYTRYNA",
              "points": 24,
              "aliases": []
            },
            {
              "text": "ANANAS",
              "points": 12,
              "aliases": []
            },
            {
              "text": "MANGO",
              "points": 8,
              "aliases": []
            },
            {
              "text": "MELON",
              "points": 4,
              "aliases": []
            }
          ]
        },
        {
          "id": "fm_pl_1_5",
          "question": "Podaj najpopularniejszy kolor samochodu!",
          "answers": [
            {
              "text": "CZARNY",
              "points": 34,
              "aliases": []
            },
            {
              "text": "SREBRNY",
              "points": 26,
              "aliases": [
                "szary"
              ]
            },
            {
              "text": "BIAŁY",
              "points": 22,
              "aliases": [
                "bialy"
              ]
            },
            {
              "text": "CZERWONY",
              "points": 10,
              "aliases": []
            },
            {
              "text": "NIEBIESKI",
              "points": 8,
              "aliases": []
            }
          ]
        }
      ]
    }
  ],
  "ban": [
    {
      "id": "fm_ban_1",
      "title": "Set 1 — Basa Bali",
      "questions": [
        {
          "id": "fm_ban_1_1",
          "question": "Inuman anget napi sané jaen rikala sabeh?",
          "answers": [
            {
              "text": "KOPI BALI",
              "points": 38,
              "aliases": [
                "kopi"
              ]
            },
            {
              "text": "TÉH ANGET",
              "points": 28,
              "aliases": [
                "teh",
                "teh hangat"
              ]
            },
            {
              "text": "JAHE ANGET",
              "points": 16,
              "aliases": [
                "jahe",
                "wedang"
              ]
            },
            {
              "text": "COKLAT",
              "points": 10,
              "aliases": [
                "coklat panas"
              ]
            },
            {
              "text": "SUSU ANGET",
              "points": 8,
              "aliases": [
                "susu"
              ]
            }
          ]
        },
        {
          "id": "fm_ban_1_2",
          "question": "Kabupaten utawi kota napi ring Bali sané paling kauningin?",
          "answers": [
            {
              "text": "DENPASAR",
              "points": 36,
              "aliases": []
            },
            {
              "text": "BADUNG",
              "points": 24,
              "aliases": [
                "kuta"
              ]
            },
            {
              "text": "GIANYAR",
              "points": 20,
              "aliases": [
                "ubud"
              ]
            },
            {
              "text": "TABANAN",
              "points": 12,
              "aliases": []
            },
            {
              "text": "BULELENG",
              "points": 8,
              "aliases": [
                "singaraja"
              ]
            }
          ]
        },
        {
          "id": "fm_ban_1_3",
          "question": "Pida jam sirep sané becik nyabran wengi?",
          "answers": [
            {
              "text": "8 JAM",
              "points": 46,
              "aliases": [
                "8",
                "kutus"
              ]
            },
            {
              "text": "7 JAM",
              "points": 28,
              "aliases": [
                "7",
                "pitu"
              ]
            },
            {
              "text": "6 JAM",
              "points": 16,
              "aliases": [
                "6",
                "nem"
              ]
            },
            {
              "text": "9 JAM",
              "points": 6,
              "aliases": [
                "9"
              ]
            },
            {
              "text": "5 JAM",
              "points": 4,
              "aliases": [
                "5"
              ]
            }
          ]
        },
        {
          "id": "fm_ban_1_4",
          "question": "Woh-wohan napi sané warnan kulitnyané kuning?",
          "answers": [
            {
              "text": "BIU",
              "points": 50,
              "aliases": [
                "pisang"
              ]
            },
            {
              "text": "POH",
              "points": 22,
              "aliases": [
                "mangga"
              ]
            },
            {
              "text": "NANAS",
              "points": 14,
              "aliases": []
            },
            {
              "text": "LEMON",
              "points": 8,
              "aliases": [
                "jeruk"
              ]
            },
            {
              "text": "GEDANG",
              "points": 6,
              "aliases": [
                "pepaya"
              ]
            }
          ]
        },
        {
          "id": "fm_ban_1_5",
          "question": "Warna montor utawi mobil napi sané paling sering kapanggih?",
          "answers": [
            {
              "text": "SELEM",
              "points": 38,
              "aliases": [
                "hitam"
              ]
            },
            {
              "text": "PUTIH",
              "points": 30,
              "aliases": [
                "petak"
              ]
            },
            {
              "text": "SILVER",
              "points": 16,
              "aliases": [
                "perak",
                "abu"
              ]
            },
            {
              "text": "BARAK",
              "points": 10,
              "aliases": [
                "merah"
              ]
            },
            {
              "text": "PELUNG",
              "points": 6,
              "aliases": [
                "biru"
              ]
            }
          ]
        }
      ]
    }
  ],
  "btk": [
    {
      "id": "fm_btk_1",
      "title": "Set 1 — Hata Batak",
      "questions": [
        {
          "id": "fm_btk_1_1",
          "question": "Siinumon na las aha do na tabo tingki udan?",
          "answers": [
            {
              "text": "KOPI",
              "points": 36,
              "aliases": [
                "kopi hitam",
                "lapo"
              ]
            },
            {
              "text": "TEH MANIS",
              "points": 28,
              "aliases": [
                "teh",
                "teh hangat"
              ]
            },
            {
              "text": "BANDREK",
              "points": 18,
              "aliases": [
                "jahe",
                "wedang jahe"
              ]
            },
            {
              "text": "COKLAT",
              "points": 10,
              "aliases": [
                "coklat panas"
              ]
            },
            {
              "text": "SUSU LAS",
              "points": 8,
              "aliases": [
                "susu"
              ]
            }
          ]
        },
        {
          "id": "fm_btk_1_2",
          "question": "Goar ni kota aha di Sumatra Utara na umbalga?",
          "answers": [
            {
              "text": "MEDAN",
              "points": 42,
              "aliases": []
            },
            {
              "text": "SIANTAR",
              "points": 22,
              "aliases": [
                "pematang siantar"
              ]
            },
            {
              "text": "BALIGE",
              "points": 14,
              "aliases": []
            },
            {
              "text": "TARUTUNG",
              "points": 12,
              "aliases": []
            },
            {
              "text": "SIBOLGA",
              "points": 10,
              "aliases": [
                "sidempuan"
              ]
            }
          ]
        },
        {
          "id": "fm_btk_1_3",
          "question": "Piga jom do denggan modom saborngin?",
          "answers": [
            {
              "text": "8 JAM",
              "points": 46,
              "aliases": [
                "8",
                "ualu"
              ]
            },
            {
              "text": "7 JAM",
              "points": 28,
              "aliases": [
                "7",
                "pitu"
              ]
            },
            {
              "text": "6 JAM",
              "points": 16,
              "aliases": [
                "6",
                "onom"
              ]
            },
            {
              "text": "9 JAM",
              "points": 6,
              "aliases": [
                "9"
              ]
            },
            {
              "text": "5 JAM",
              "points": 4,
              "aliases": [
                "5"
              ]
            }
          ]
        },
        {
          "id": "fm_btk_1_4",
          "question": "Parbue aha do na gorsing warnana?",
          "answers": [
            {
              "text": "GAOL",
              "points": 50,
              "aliases": [
                "pisang"
              ]
            },
            {
              "text": "MANGGA",
              "points": 22,
              "aliases": []
            },
            {
              "text": "HONAS",
              "points": 14,
              "aliases": [
                "nanas"
              ]
            },
            {
              "text": "LEMON",
              "points": 8,
              "aliases": [
                "jeruk"
              ]
            },
            {
              "text": "BOTEK",
              "points": 6,
              "aliases": [
                "pepaya"
              ]
            }
          ]
        },
        {
          "id": "fm_btk_1_5",
          "question": "Warna motor aha na paling jotjot diida di dalan?",
          "answers": [
            {
              "text": "BIRONG",
              "points": 36,
              "aliases": [
                "hitam"
              ]
            },
            {
              "text": "BONTAR",
              "points": 32,
              "aliases": [
                "putih"
              ]
            },
            {
              "text": "SILVER",
              "points": 16,
              "aliases": [
                "perak",
                "abu"
              ]
            },
            {
              "text": "RARA",
              "points": 10,
              "aliases": [
                "merah"
              ]
            },
            {
              "text": "BALAU",
              "points": 6,
              "aliases": [
                "biru"
              ]
            }
          ]
        }
      ]
    }
  ],
  "jv": [
    {
      "id": "fm_jv_1",
      "title": "Set 1 — Basa Jawa",
      "questions": [
        {
          "id": "fm_jv_1_1",
          "question": "Ombenan anget apa sing enak pas udan?",
          "answers": [
            {
              "text": "KOPI",
              "points": 34,
              "aliases": [
                "kopi tubruk",
                "kopi ireng"
              ]
            },
            {
              "text": "TEH ANGET",
              "points": 28,
              "aliases": [
                "teh",
                "teh manis"
              ]
            },
            {
              "text": "WEDANG JAHE",
              "points": 18,
              "aliases": [
                "jahe",
                "ronde"
              ]
            },
            {
              "text": "COKLAT",
              "points": 12,
              "aliases": [
                "coklat panas"
              ]
            },
            {
              "text": "SUSU ANGET",
              "points": 8,
              "aliases": [
                "susu"
              ]
            }
          ]
        },
        {
          "id": "fm_jv_1_2",
          "question": "Sebutna kutha gedhe ning pulo Jawa!",
          "answers": [
            {
              "text": "SURABAYA",
              "points": 34,
              "aliases": [
                "sby"
              ]
            },
            {
              "text": "YOGYAKARTA",
              "points": 28,
              "aliases": [
                "jogja",
                "yogya"
              ]
            },
            {
              "text": "SEMARANG",
              "points": 16,
              "aliases": []
            },
            {
              "text": "SOLO",
              "points": 12,
              "aliases": [
                "surakarta"
              ]
            },
            {
              "text": "MALANG",
              "points": 10,
              "aliases": [
                "bandung"
              ]
            }
          ]
        },
        {
          "id": "fm_jv_1_3",
          "question": "Pira jam apike wong dewasa turu saben bengi?",
          "answers": [
            {
              "text": "8 JAM",
              "points": 46,
              "aliases": [
                "8",
                "wolu"
              ]
            },
            {
              "text": "7 JAM",
              "points": 28,
              "aliases": [
                "7",
                "pitu"
              ]
            },
            {
              "text": "6 JAM",
              "points": 16,
              "aliases": [
                "6",
                "enem"
              ]
            },
            {
              "text": "9 JAM",
              "points": 6,
              "aliases": [
                "9"
              ]
            },
            {
              "text": "5 JAM",
              "points": 4,
              "aliases": [
                "5"
              ]
            }
          ]
        },
        {
          "id": "fm_jv_1_4",
          "question": "Woh apa sing kulite warna kuning pas mateng?",
          "answers": [
            {
              "text": "GEDHANG",
              "points": 50,
              "aliases": [
                "pisang"
              ]
            },
            {
              "text": "PELEM",
              "points": 22,
              "aliases": [
                "mangga"
              ]
            },
            {
              "text": "NANAS",
              "points": 14,
              "aliases": []
            },
            {
              "text": "LEMON",
              "points": 8,
              "aliases": [
                "jeruk"
              ]
            },
            {
              "text": "KATES",
              "points": 6,
              "aliases": [
                "pepaya"
              ]
            }
          ]
        },
        {
          "id": "fm_jv_1_5",
          "question": "Warna mobil apa sing paling kerep ning dalan?",
          "answers": [
            {
              "text": "IRENG",
              "points": 36,
              "aliases": [
                "hitam"
              ]
            },
            {
              "text": "PUTIH",
              "points": 32,
              "aliases": [
                "pethak"
              ]
            },
            {
              "text": "SILVER",
              "points": 16,
              "aliases": [
                "perak",
                "klawu"
              ]
            },
            {
              "text": "ABANG",
              "points": 10,
              "aliases": [
                "merah"
              ]
            },
            {
              "text": "BIRU",
              "points": 6,
              "aliases": []
            }
          ]
        }
      ]
    }
  ],
  "su": [
    {
      "id": "fm_su_1",
      "title": "Set 1 — Basa Sunda",
      "questions": [
        {
          "id": "fm_su_1_1",
          "question": "Inuman haneut naon nu ngeunah pas hujan?",
          "answers": [
            {
              "text": "KOPI",
              "points": 34,
              "aliases": [
                "kopi hideung"
              ]
            },
            {
              "text": "TEH HANEUT",
              "points": 26,
              "aliases": [
                "teh",
                "teh manis"
              ]
            },
            {
              "text": "BANDREK",
              "points": 20,
              "aliases": [
                "bajigur",
                "jahe"
              ]
            },
            {
              "text": "COKLAT",
              "points": 12,
              "aliases": [
                "coklat panas"
              ]
            },
            {
              "text": "SUSU HANEUT",
              "points": 8,
              "aliases": [
                "susu"
              ]
            }
          ]
        },
        {
          "id": "fm_su_1_2",
          "question": "Sebutkeun kota di Jawa Barat nu loba wisatana!",
          "answers": [
            {
              "text": "BANDUNG",
              "points": 46,
              "aliases": []
            },
            {
              "text": "BOGOR",
              "points": 20,
              "aliases": []
            },
            {
              "text": "GARUT",
              "points": 14,
              "aliases": []
            },
            {
              "text": "TASIKMALAYA",
              "points": 12,
              "aliases": [
                "tasik"
              ]
            },
            {
              "text": "CIREBON",
              "points": 8,
              "aliases": [
                "sukabumi"
              ]
            }
          ]
        },
        {
          "id": "fm_su_1_3",
          "question": "Sabaraha jam alusna jalma sawawa saré unggal peuting?",
          "answers": [
            {
              "text": "8 JAM",
              "points": 46,
              "aliases": [
                "8",
                "dalapan"
              ]
            },
            {
              "text": "7 JAM",
              "points": 28,
              "aliases": [
                "7",
                "tujuh"
              ]
            },
            {
              "text": "6 JAM",
              "points": 16,
              "aliases": [
                "6",
                "genep"
              ]
            },
            {
              "text": "9 JAM",
              "points": 6,
              "aliases": [
                "9"
              ]
            },
            {
              "text": "5 JAM",
              "points": 4,
              "aliases": [
                "5"
              ]
            }
          ]
        },
        {
          "id": "fm_su_1_4",
          "question": "Buah naon anu kulitna koneng pas asak?",
          "answers": [
            {
              "text": "CAU",
              "points": 50,
              "aliases": [
                "pisang"
              ]
            },
            {
              "text": "MANGGA",
              "points": 22,
              "aliases": [
                "buah mangga"
              ]
            },
            {
              "text": "NANAS",
              "points": 14,
              "aliases": []
            },
            {
              "text": "LEMON",
              "points": 8,
              "aliases": [
                "jeruk"
              ]
            },
            {
              "text": "GEDANG",
              "points": 6,
              "aliases": [
                "pepaya"
              ]
            }
          ]
        },
        {
          "id": "fm_su_1_5",
          "question": "Kelir mobil naon anu pangseringna katempo di jalan?",
          "answers": [
            {
              "text": "HIDEUNG",
              "points": 36,
              "aliases": [
                "hitam"
              ]
            },
            {
              "text": "BODAS",
              "points": 32,
              "aliases": [
                "putih"
              ]
            },
            {
              "text": "SILVER",
              "points": 16,
              "aliases": [
                "perak",
                "kulawu"
              ]
            },
            {
              "text": "BEUREUM",
              "points": 10,
              "aliases": [
                "merah"
              ]
            },
            {
              "text": "BIRU",
              "points": 6,
              "aliases": []
            }
          ]
        }
      ]
    }
  ],
  "min": [
    {
      "id": "fm_min_1",
      "title": "Set 1 — Baso Minang",
      "questions": [
        {
          "id": "fm_min_1_1",
          "question": "Minuman angek apo nan lamak pas hari hujan?",
          "answers": [
            {
              "text": "KOPI",
              "points": 32,
              "aliases": [
                "kopi hitam"
              ]
            },
            {
              "text": "TEH TALUA",
              "points": 30,
              "aliases": [
                "teh",
                "teh hangat"
              ]
            },
            {
              "text": "KAWADAUN",
              "points": 18,
              "aliases": [
                "kawa daun",
                "jahe"
              ]
            },
            {
              "text": "COKLAT",
              "points": 12,
              "aliases": [
                "coklat panas"
              ]
            },
            {
              "text": "SUSU ANGEK",
              "points": 8,
              "aliases": [
                "susu"
              ]
            }
          ]
        },
        {
          "id": "fm_min_1_2",
          "question": "Sabuikan kota di Sumatera Barat nan tanamo!",
          "answers": [
            {
              "text": "PADANG",
              "points": 38,
              "aliases": []
            },
            {
              "text": "BUKITTINGGI",
              "points": 30,
              "aliases": [
                "jam gadang"
              ]
            },
            {
              "text": "PAYAKUMBUAH",
              "points": 14,
              "aliases": [
                "payakumbuh"
              ]
            },
            {
              "text": "SOLOK",
              "points": 10,
              "aliases": []
            },
            {
              "text": "PARIAMAN",
              "points": 8,
              "aliases": [
                "padang panjang"
              ]
            }
          ]
        },
        {
          "id": "fm_min_1_3",
          "question": "Bara jam eloknyo urang gadang lalok tiok malam?",
          "answers": [
            {
              "text": "8 JAM",
              "points": 46,
              "aliases": [
                "8",
                "salapan"
              ]
            },
            {
              "text": "7 JAM",
              "points": 28,
              "aliases": [
                "7",
                "tujuah"
              ]
            },
            {
              "text": "6 JAM",
              "points": 16,
              "aliases": [
                "6",
                "anam"
              ]
            },
            {
              "text": "9 JAM",
              "points": 6,
              "aliases": [
                "9"
              ]
            },
            {
              "text": "5 JAM",
              "points": 4,
              "aliases": [
                "5"
              ]
            }
          ]
        },
        {
          "id": "fm_min_1_4",
          "question": "Buah apo nan kuliknyo kuniang katiko masak?",
          "answers": [
            {
              "text": "PISANG",
              "points": 50,
              "aliases": []
            },
            {
              "text": "MANGGA",
              "points": 22,
              "aliases": []
            },
            {
              "text": "NANEH",
              "points": 14,
              "aliases": [
                "nanas"
              ]
            },
            {
              "text": "LEMON",
              "points": 8,
              "aliases": [
                "limau",
                "jeruk"
              ]
            },
            {
              "text": "KALIKI",
              "points": 6,
              "aliases": [
                "pepaya"
              ]
            }
          ]
        },
        {
          "id": "fm_min_1_5",
          "question": "Warna oto apo nan paliang acok tampak di jalan?",
          "answers": [
            {
              "text": "HITAM",
              "points": 36,
              "aliases": [
                "itam"
              ]
            },
            {
              "text": "PUTIAH",
              "points": 32,
              "aliases": [
                "putih"
              ]
            },
            {
              "text": "SILVER",
              "points": 16,
              "aliases": [
                "perak",
                "abu"
              ]
            },
            {
              "text": "SIRAH",
              "points": 10,
              "aliases": [
                "merah"
              ]
            },
            {
              "text": "BIRU",
              "points": 6,
              "aliases": []
            }
          ]
        }
      ]
    }
  ]
}


def hex_to_rgb(hx: str, fallback: Tuple[int, int, int] = (238, 238, 54)) -> Tuple[int, int, int]:
    clean = hx.strip().lstrip("#")
    if len(clean) == 3:
        clean = "".join(c * 2 for c in clean)
    if len(clean) != 6:
        return fallback
    try:
        return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))
    except ValueError:
        return fallback


def mix_with_white(rgb: Tuple[int, int, int], amount: float) -> Tuple[int, int, int]:
    return (
        min(255, int(rgb[0] + (255 - rgb[0]) * amount)),
        min(255, int(rgb[1] + (255 - rgb[1]) * amount)),
        min(255, int(rgb[2] + (255 - rgb[2]) * amount)),
    )


def get_glyph(ch: str) -> List[str]:
    return FONT_5X7.get(ch.upper(), FONT_5X7[" "])


def is_big_x_dot_lit(mx: int, my: int, dx: int, dy: int) -> bool:
    x = mx * MODULE_COLS + dx
    y = my * MODULE_ROWS + dy
    ax = abs(x - 7)
    ay = abs(y - 10)
    if ay <= 2 and ax <= 2 - (ay // 2):
        return ax <= 1
    expected_x = (ay / 10.0) * 7.0
    dist = abs(ax - expected_x)
    thickness = 1.65 + (ay / 10.0) * 1.45
    return dist <= thickness and ax >= 0 and ay >= 1


def is_familiada_logo_dot_lit(mod_col: int, mod_row: int, dx: int, dy: int) -> bool:
    x = mod_col * 6 + dx
    y = mod_row * 8 + dy
    letters = [
        (0, 2, "F"),
        (3, 3, "A"),
        (7, 3, "M"),
        (11, 1, "I"),
        (13, 2, "L"),
        (16, 1, "I"),
        (18, 3, "A"),
        (22, 3, "D"),
        (26, 3, "A"),
    ]
    for start, w, kind in letters:
        if mod_col < start or mod_col >= start + w:
            continue
        lx = x - start * 6
        lw = w * 6 - 1
        lh = 6 * 8 - 1  # 47
        stroke = 5
        h_stroke = 6
        if kind == "F":
            return lx < stroke or y < h_stroke or (16 <= y <= 22 and lx < lw)
        if kind == "A":
            top_cut = max(0, 7 - y) if y < 8 else 0
            if lx < top_cut or lx >= lw - top_cut:
                return False
            return lx < stroke or lx >= lw - stroke or y < h_stroke or (16 <= y <= 22)
        if kind == "M":
            if lx < stroke or lx >= lw - stroke:
                return True
            if mod_col == start + 1 and mod_row == 0:
                dist = abs(dx - 2)
                vy = 6 - dist * 1.4
                return math.floor(vy) <= dy <= math.ceil(vy + 1)
            return False
        if kind == "I":
            return True
        if kind == "L":
            return lx < stroke or y >= lh - 7
        if kind == "D":
            top_cut = max(0, 7 - y) if y < 8 else 0
            bot_cut = max(0, y - (lh - 8)) if y >= lh - 8 else 0
            right_cut = max(top_cut, bot_cut)
            if lx >= lw - right_cut:
                return False
            return lx < stroke or lx >= lw - stroke or y < h_stroke or y >= lh - 7
    return False


SINGLE_LINE_WIDTHS = {
    "A": 12, "D": 12, "E": 10, "F": 10, "I": 4, "L": 9, "M": 14,
    "N": 12, "O": 12, "R": 12, "S": 11, "T": 12, "U": 12, "Y": 12,
    "0": 12, "1": 9,
}

COMPACT_LINE_WIDTHS = {
    "A": 11, "D": 11, "E": 9, "F": 9, "I": 3, "L": 8, "M": 13,
    "N": 11, "O": 11, "R": 11, "S": 10, "T": 10, "U": 11, "Y": 11,
    "0": 11, "1": 7,
}

DOUBLE_LINE_TOP_WIDTHS = {"F": 13, "A": 15, "M": 17, "I": 4, "L": 12, "Y": 15}
DOUBLE_LINE_BOT_WIDTHS = {"F": 12, "O": 14, "R": 14, "T": 13, "U": 14, "N": 14, "E": 12, "S": 13}


def _get_giant_title_lines(raw_title: str) -> List[dict]:
    clean = " ".join((raw_title or "FAMILIADA").upper().split())
    if clean == "FAMILY FORTUNES":
        return [
            {"text": "FAMILY", "start_row": 1, "h_mods": 3, "stroke": 3, "h_stroke": 3, "gap": 4, "word_gap": 8, "widths": DOUBLE_LINE_TOP_WIDTHS, "default_w": 12},
            {"text": "FORTUNES", "start_row": 5, "h_mods": 3, "stroke": 3, "h_stroke": 3, "gap": 3, "word_gap": 6, "widths": DOUBLE_LINE_BOT_WIDTHS, "default_w": 12},
        ]
    if clean == "FAMILIENDUELL":
        return [
            {"text": clean, "start_row": 2, "h_mods": 6, "stroke": 3, "h_stroke": 5, "gap": 2, "word_gap": 5, "widths": COMPACT_LINE_WIDTHS, "default_w": 9},
        ]
    if len(clean) > 13 and " " in clean:
        words = clean.split(" ")
        mid = math.ceil(len(words) / 2)
        return [
            {"text": " ".join(words[:mid]), "start_row": 1, "h_mods": 3, "stroke": 3, "h_stroke": 3, "gap": 3, "word_gap": 6, "widths": DOUBLE_LINE_BOT_WIDTHS, "default_w": 12},
            {"text": " ".join(words[mid:]), "start_row": 5, "h_mods": 3, "stroke": 3, "h_stroke": 3, "gap": 3, "word_gap": 6, "widths": DOUBLE_LINE_BOT_WIDTHS, "default_w": 12},
        ]
    is_compact = len(clean) >= 12
    return [
        {
            "text": clean,
            "start_row": 2,
            "h_mods": 6,
            "stroke": 3 if is_compact else 4,
            "h_stroke": 5 if is_compact else 6,
            "gap": 2 if is_compact else 2,
            "word_gap": 6 if is_compact else 11,
            "widths": COMPACT_LINE_WIDTHS if is_compact else SINGLE_LINE_WIDTHS,
            "default_w": 9 if is_compact else 11,
        }
    ]


def get_giant_title_rows(raw_title: str) -> List[int]:
    clean = " ".join((raw_title or "FAMILIADA").upper().split())
    if clean == "FAMILIADA":
        return [2, 3, 4, 5, 6, 7]
    rows = set()
    for line in _get_giant_title_lines(clean):
        for r in range(line["start_row"], line["start_row"] + line["h_mods"]):
            rows.add(r)
    return sorted(rows)


def _is_block_glyph_dot_lit(ch: str, lx: int, ly: int, lw: int, lh: int, stroke: int, h_stroke: int) -> bool:
    mid_y0 = (lh - h_stroke) // 2
    mid_y1 = mid_y0 + h_stroke - 1
    chamfer = max(2, min(5, int(lh * 0.14)))

    if ch == "F":
        return lx < stroke or ly < h_stroke or (mid_y0 <= ly <= mid_y1 and lx < lw - 1)
    if ch == "E":
        return lx < stroke or ly < h_stroke or ly >= lh - h_stroke or (mid_y0 <= ly <= mid_y1 and lx < lw - 1)
    if ch == "L":
        return lx < stroke or ly >= lh - h_stroke
    if ch == "I":
        return True
    if ch == "T":
        t_left = (lw - stroke) // 2
        return ly < h_stroke or (t_left <= lx < t_left + stroke)
    if ch == "A":
        top_cut = max(0, chamfer - 1 - ly) if ly < chamfer else 0
        if lx < top_cut or lx >= lw - top_cut:
            return False
        return lx < stroke or lx >= lw - stroke or ly < h_stroke or (mid_y0 <= ly <= mid_y1)
    if ch == "D":
        top_cut = max(0, chamfer - 1 - ly) if ly < chamfer else 0
        bot_cut = max(0, ly - (lh - chamfer)) if ly >= lh - chamfer else 0
        right_cut = max(top_cut, bot_cut)
        if lx >= lw - right_cut:
            return False
        return lx < stroke or lx >= lw - stroke or ly < h_stroke or ly >= lh - h_stroke
    if ch in ("O", "0"):
        top_cut = max(0, chamfer - 1 - ly) if ly < chamfer else 0
        bot_cut = max(0, ly - (lh - chamfer)) if ly >= lh - chamfer else 0
        cut = max(top_cut, bot_cut)
        if lx < cut or lx >= lw - cut:
            return False
        return lx < stroke or lx >= lw - stroke or ly < h_stroke or ly >= lh - h_stroke
    if ch == "U":
        bot_cut = max(0, ly - (lh - chamfer)) if ly >= lh - chamfer else 0
        if lx < bot_cut or lx >= lw - bot_cut:
            return False
        return lx < stroke or lx >= lw - stroke or ly >= lh - h_stroke
    if ch == "M":
        if lx < stroke or lx >= lw - stroke:
            return True
        inner_w = lw - 2 * stroke
        if inner_w <= 0:
            return False
        cx = (lw - 1) / 2.0
        dist = abs(lx - cx)
        v_height = max(6, int(lh * 0.24))
        v_bot = v_height - int((dist / max(1.0, inner_w / 2.0)) * (v_height * 0.72))
        thickness = max(2, int(h_stroke * 0.75))
        return max(0, v_bot - thickness) <= ly <= v_bot
    if ch == "N":
        if lx < stroke or lx >= lw - stroke:
            return True
        diag_start = stroke * 0.45
        diag_end = lw - 1 - stroke * 0.45
        expected_x = diag_start + (ly / max(1.0, float(lh - 1))) * (diag_end - diag_start)
        return abs(lx - expected_x) <= max(1.55, stroke * 0.65)
    if ch == "R":
        top_cut = max(0, chamfer - 1 - ly) if ly < chamfer else 0
        if ly < mid_y1 and lx >= lw - top_cut:
            return False
        if lx < stroke or ly < h_stroke:
            return True
        if mid_y0 <= ly <= mid_y1 and lx < lw - 1:
            return True
        if ly < mid_y0 and lx >= lw - stroke:
            return True
        if ly > mid_y1:
            leg_span = max(1.0, float(lh - 1 - mid_y1))
            start_x = max(stroke, int(lw * 0.42))
            end_x = lw - 1 - stroke * 0.45
            expected_x = start_x + ((ly - mid_y1) / leg_span) * (end_x - start_x)
            return abs(lx - expected_x) <= max(1.3, stroke * 0.55)
        return False
    if ch == "S":
        top_cut = max(0, chamfer - 1 - ly) if ly < chamfer else 0
        bot_cut = max(0, ly - (lh - chamfer)) if ly >= lh - chamfer else 0
        if ly < chamfer and (lx < top_cut or lx >= lw - top_cut):
            return False
        if ly >= lh - chamfer and (lx < bot_cut or lx >= lw - bot_cut):
            return False
        if ly < h_stroke or ly >= lh - h_stroke or (mid_y0 <= ly <= mid_y1):
            return True
        if ly < mid_y0 and lx < stroke:
            return True
        if ly > mid_y1 and lx >= lw - stroke:
            return True
        return False
    if ch == "Y":
        if ly >= mid_y0:
            s_left = (lw - stroke) // 2
            return s_left <= lx < s_left + stroke
        cx = (lw - 1) / 2.0
        progress = ly / max(1.0, float(mid_y0))
        arm_offset = ((lw - stroke) / 2.0) * (1.0 - progress)
        half_thick = max(1.2, stroke * 0.52)
        return abs(lx - (cx - arm_offset)) <= half_thick or abs(lx - (cx + arm_offset)) <= half_thick
    if ch == "1":
        stem_left = (lw - stroke) // 2 + (1 if lw >= 7 else 0)
        if stem_left <= lx < stem_left + stroke:
            return True
        if ly >= lh - h_stroke:
            return True
        if lx < stem_left:
            slope_y = (stem_left - lx) * 1.6
            if slope_y <= ly <= slope_y + h_stroke:
                return True
        return False

    glyph = get_glyph(ch)
    gx = min(MODULE_COLS - 1, int((lx / max(1.0, float(lw))) * MODULE_COLS))
    gy = min(MODULE_ROWS - 1, int((ly / max(1.0, float(lh))) * MODULE_ROWS))
    return glyph[gy][gx] == "#"


def is_giant_title_dot_lit(raw_title: str, mod_col: int, board_row: int, dx: int, dy: int) -> bool:
    clean = " ".join((raw_title or "FAMILIADA").upper().split())
    if clean == "FAMILIADA":
        if board_row < 2 or board_row > 7:
            return False
        return is_familiada_logo_dot_lit(mod_col, board_row - 2, dx, dy)

    total_dots_w = BOARD_COLS * MODULE_COLS  # 145
    px = mod_col * MODULE_COLS + dx
    for line in _get_giant_title_lines(clean):
        if not (line["start_row"] <= board_row < line["start_row"] + line["h_mods"]):
            continue
        lh = line["h_mods"] * MODULE_ROWS
        py = (board_row - line["start_row"]) * MODULE_ROWS + dy
        text = line["text"]
        if not text:
            return False
        widths = [line["word_gap"] if ch == " " else line["widths"].get(ch, line["default_w"]) for ch in text]
        raw_total = sum(widths)
        for i in range(len(text) - 1):
            if text[i] != " " and text[i + 1] != " ":
                raw_total += line["gap"]
        scale = (total_dots_w / raw_total) if raw_total > total_dots_w else 1.0
        drawn_w = raw_total * scale
        cursor = (total_dots_w - drawn_w) / 2.0
        for i, ch in enumerate(text):
            cw = widths[i] * scale
            if ch != " " and cursor <= px < cursor + cw:
                lx = min(widths[i] - 1, int((px - cursor) / scale))
                return _is_block_glyph_dot_lit(ch, lx, py, widths[i], lh, line["stroke"], line["h_stroke"])
            cursor += cw
            if i < len(text) - 1 and ch != " " and text[i + 1] != " ":
                cursor += line["gap"] * scale
        return False
    return False


def get_strike_row_elapsed(row: int, x_starts: List[int], elapsed_sec: float, step_sec: float = 0.09) -> float:
    if not x_starts:
        return 0.0
    bottom_row = x_starts[-1] + 2
    delay = max(0, bottom_row - row) * step_sec
    return max(0.0, elapsed_sec - delay)


# ---------------------------------------------------------------------------
# Dialog Open & Save File (.json) dengan Fallback Aman
# ---------------------------------------------------------------------------
def get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    if "__file__" in globals():
        return os.path.dirname(os.path.abspath(__file__))
    return os.getcwd()


def get_bundle_dir() -> str:
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return os.path.abspath(meipass)
    return get_app_dir()


DEFAULT_SAVE_FILENAME = "familiada_save.json"


def pick_open_file_dialog(initial_path: str = "") -> Optional[str]:
    app_dir = get_app_dir()
    fallback_save = os.path.join(app_dir, DEFAULT_SAVE_FILENAME)
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes("-topmost", True)
        except Exception:
            pass
        init_dir = os.path.dirname(initial_path) if initial_path else app_dir
        path = filedialog.askopenfilename(
            title="Buka File Familiada LED (.json)",
            initialdir=init_dir or app_dir,
            filetypes=[("Familiada JSON", "*.json"), ("Semua File", "*.*")],
        )
        root.destroy()
        return path if path else None
    except Exception:
        return fallback_save if os.path.exists(fallback_save) else (DEFAULT_SAVE_FILENAME if os.path.exists(DEFAULT_SAVE_FILENAME) else None)


def pick_save_file_dialog(initial_path: str = "") -> Optional[str]:
    app_dir = get_app_dir()
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes("-topmost", True)
        except Exception:
            pass
        init_dir = os.path.dirname(initial_path) if initial_path else app_dir
        init_file = os.path.basename(initial_path) if initial_path else DEFAULT_SAVE_FILENAME
        path = filedialog.asksaveasfilename(
            title="Simpan File Familiada LED (.json)",
            initialdir=init_dir or app_dir,
            initialfile=init_file,
            defaultextension=".json",
            filetypes=[("Familiada JSON", "*.json"), ("Semua File", "*.*")],
        )
        root.destroy()
        return path if path else None
    except Exception:
        return initial_path or os.path.join(app_dir, DEFAULT_SAVE_FILENAME)


def pick_audio_file_dialog() -> Optional[str]:
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes("-topmost", True)
        except Exception:
            pass
        path = filedialog.askopenfilename(
            title="Pilih File Sound Effect (.wav / .ogg / .mp3)",
            initialdir=os.getcwd(),
            filetypes=[("File Audio", "*.wav *.ogg *.mp3"), ("Semua File", "*.*")],
        )
        root.destroy()
        return path if path else None
    except Exception:
        return None


def pick_font_file_dialog() -> Optional[str]:
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes("-topmost", True)
        except Exception:
            pass
        path = filedialog.askopenfilename(
            title="Pilih File Font TrueType (.ttf / .otf)",
            initialdir=os.getcwd(),
            filetypes=[("File Font", "*.ttf *.otf"), ("Semua File", "*.*")],
        )
        root.destroy()
        return path if path else None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Manajemen Font familiada.ttf & Rasterisasi Dot-Matrix
# ---------------------------------------------------------------------------
def find_familiada_font_path() -> Optional[str]:
    app_dir = get_app_dir()
    bundle_dir = get_bundle_dir()
    candidates = [
        os.path.join(app_dir, "familiada.ttf"),
        os.path.join(bundle_dir, "familiada.ttf"),
        os.path.join(os.getcwd(), "familiada.ttf"),
        os.path.join(app_dir, "assets", "familiada.ttf"),
        os.path.join(bundle_dir, "assets", "familiada.ttf"),
        os.path.join(os.getcwd(), "assets", "familiada.ttf"),
        os.path.join(os.getcwd(), "public", "assets", "familiada.ttf"),
        os.path.join(app_dir, "..", "public", "assets", "familiada.ttf"),
    ]
    for cand in candidates:
        norm = os.path.normpath(cand)
        if os.path.isfile(norm):
            return norm
    return None


class FontManager:
    MODES = ("ttf_dots", "ttf_smooth", "bitmap")

    def __init__(self) -> None:
        self.font_path: Optional[str] = find_familiada_font_path()
        self.ttf_sample_font = None
        self.smooth_fonts: Dict[int, object] = {}
        self.glyph_cache: Dict[str, List[str]] = {}
        self.title_cache: Dict[str, List[List[bool]]] = {}
        self.font_mode = "bitmap"
        if self.font_path:
            if self.load_font(self.font_path):
                self.font_mode = "ttf_dots"

    @property
    def has_ttf(self) -> bool:
        return self.ttf_sample_font is not None

    @property
    def font_name(self) -> str:
        return os.path.basename(self.font_path) if (self.font_path and self.has_ttf) else "Bitmap 5x7"

    @property
    def mode_label(self) -> str:
        if self.font_mode == "ttf_dots":
            return f"{self.font_name} (Dot)"
        if self.font_mode == "ttf_smooth":
            return f"{self.font_name} (Halus)"
        return "Bitmap 5x7"

    def load_font(self, path: str) -> bool:
        if not path or not os.path.isfile(path):
            return False
        try:
            font_mod = getattr(pygame, "font", None)
            if font_mod is None:
                return False
            if hasattr(font_mod, "get_init") and not font_mod.get_init():
                font_mod.init()
            f = font_mod.Font(path, 26)
            self.ttf_sample_font = f
            self.font_path = path
            self.smooth_fonts.clear()
            self.glyph_cache.clear()
            self.title_cache.clear()
            if self.font_mode == "bitmap":
                self.font_mode = "ttf_dots"
            return True
        except Exception:
            return False

    def reset_default_font(self) -> bool:
        found = find_familiada_font_path()
        if found and self.load_font(found):
            self.font_mode = "ttf_dots"
            return True
        self.ttf_sample_font = None
        self.font_path = None
        self.font_mode = "bitmap"
        self.glyph_cache.clear()
        self.title_cache.clear()
        return False

    def set_mode(self, mode: str) -> None:
        if mode in ("ttf_dots", "ttf_smooth") and not self.has_ttf:
            self.font_mode = "bitmap"
            return
        if mode in self.MODES:
            self.font_mode = mode

    def cycle_mode(self) -> None:
        if not self.has_ttf:
            self.font_mode = "bitmap"
            return
        idx = self.MODES.index(self.font_mode) if self.font_mode in self.MODES else 0
        self.font_mode = self.MODES[(idx + 1) % len(self.MODES)]

    def get_smooth_font(self, px_size: int):
        if not self.font_path or not self.has_ttf:
            return None
        sz = max(8, min(140, int(px_size)))
        cached = self.smooth_fonts.get(sz)
        if cached is not None:
            return cached
        try:
            f = pygame.font.Font(self.font_path, sz)
            self.smooth_fonts[sz] = f
            return f
        except Exception:
            return None

    def get_glyph_pattern(self, ch: str) -> List[str]:
        up = ch.upper() if ch else " "
        if self.font_mode == "bitmap" or not self.has_ttf or up in (" ", "░"):
            return get_glyph(up)

        cached = self.glyph_cache.get(up)
        if cached is not None:
            return cached

        try:
            scale = 4
            cw = MODULE_COLS * scale
            ch_px = MODULE_ROWS * scale
            surf = pygame.Surface((cw, ch_px), pygame.SRCALPHA)
            surf.fill((0, 0, 0, 0))
            rendered = self.ttf_sample_font.render(up, True, (255, 255, 255))
            rw, rh = rendered.get_size()
            if rw <= 0 or rh <= 0:
                res = get_glyph(up)
                self.glyph_cache[up] = res
                return res
            if rw > cw - 1:
                rendered = pygame.transform.smoothscale(rendered, (max(1, cw - 1), rh))
                rw, rh = rendered.get_size()
            if rh > ch_px:
                rendered = pygame.transform.smoothscale(rendered, (rw, ch_px))
                rw, rh = rendered.get_size()
            surf.blit(rendered, ((cw - rw) // 2, (ch_px - rh) // 2))

            out: List[str] = []
            lit_count = 0
            for row in range(MODULE_ROWS):
                line_chars: List[str] = []
                for col in range(MODULE_COLS):
                    alpha_sum = 0.0
                    peak = 0.0
                    for sy in range(scale):
                        for sx in range(scale):
                            a = surf.get_at((col * scale + sx, row * scale + sy))[3] / 255.0
                            alpha_sum += a
                            if a > peak:
                                peak = a
                    score = (alpha_sum / (scale * scale)) * 0.72 + peak * 0.28
                    if score >= 0.34:
                        line_chars.append("#")
                        lit_count += 1
                    else:
                        line_chars.append(".")
                out.append("".join(line_chars))
            if lit_count == 0:
                out = get_glyph(up)
            self.glyph_cache[up] = out
            return out
        except Exception:
            return get_glyph(up)

    def get_title_grid(self, text: str, dots_w: int, dots_h: int) -> Optional[List[List[bool]]]:
        if self.font_mode == "bitmap" or not self.has_ttf or not self.font_path:
            return None
        key = f"{self.font_path}|{dots_w}x{dots_h}|{text}"
        if key in self.title_cache:
            return self.title_cache[key]
        try:
            scale = 2
            cw = dots_w * scale
            ch_px = dots_h * scale
            f = pygame.font.Font(self.font_path, max(16, int(ch_px * 0.92)))
            rendered = f.render(text.strip() or "FAMILIADA", True, (255, 255, 255))
            rw, rh = rendered.get_size()
            if rw > cw * 0.96 and rw > 0:
                new_h = max(8, int(rh * ((cw * 0.96) / rw)))
                rendered = pygame.transform.smoothscale(rendered, (int(cw * 0.96), new_h))
                rw, rh = rendered.get_size()
            surf = pygame.Surface((cw, ch_px), pygame.SRCALPHA)
            surf.fill((0, 0, 0, 0))
            surf.blit(rendered, ((cw - rw) // 2, (ch_px - rh) // 2))
            grid: List[List[bool]] = []
            for y in range(dots_h):
                row_bits: List[bool] = []
                for x in range(dots_w):
                    total = 0.0
                    for sy in range(scale):
                        for sx in range(scale):
                            total += surf.get_at((x * scale + sx, y * scale + sy))[3] / 255.0
                    row_bits.append((total / (scale * scale)) >= 0.35)
                grid.append(row_bits)
            self.title_cache[key] = grid
            return grid
        except Exception:
            return None


# ---------------------------------------------------------------------------
# Mesin Sound Effect Lengkap (9 Slot + Preset + File Audio Kustom)
# ---------------------------------------------------------------------------
SFX_SLOTS: List[Tuple[str, str]] = [
    ("introFanfare", "Intro Opening"),
    ("correct", "Jawaban Benar"),
    ("buzzer", "Salah (Buzzer X)"),
    ("duplicate", "Jawaban Duplikat"),
    ("flip", "Transisi / Buka"),
    ("bankAward", "Beri Poin Bank"),
    ("tick", "Detik Timer"),
    ("fastScore", "Skor Fast Money"),
    ("victory", "Menang 200+"),
]

SOUND_PRESETS: List[Tuple[str, str]] = [
    ("klasik_tv", "Klasik TV"),
    ("retro_8bit", "Retro 8-Bit"),
    ("bell_lembut", "Bell Lembut"),
]


class SynthAudio:
    def __init__(self) -> None:
        self.enabled = False
        self.muted = False
        self.sample_rate = 22050
        self.preset = "klasik_tv"
        self.custom_paths: Dict[str, str] = {}
        self.custom_sounds: Dict[str, object] = {}

        self.snd_correct = None
        self.snd_correct_alt = None
        self.snd_buzzer = None
        self.snd_duplicate = None
        self.snd_flip = None
        self.snd_tick = None
        self.snd_tick_urgent = None
        self.snd_fanfare = None
        self.snd_award = None
        self.snd_fast_score = None
        self.snd_victory = None

        try:
            pygame.mixer.init(frequency=self.sample_rate, size=-16, channels=1, buffer=512)
            self.enabled = True
        except Exception:
            self.enabled = False
            return

        self._rebuild_preset_sounds()
        self._autoload_sfx_folder()

    def _autoload_sfx_folder(self) -> None:
        app_dir = get_app_dir()
        bundle_dir = get_bundle_dir()
        for folder in (
            os.path.join(app_dir, "sfx"),
            os.path.join(bundle_dir, "sfx"),
            os.path.join(os.getcwd(), "sfx"),
        ):
            if not os.path.isdir(folder):
                continue
            for key, _ in SFX_SLOTS:
                if key in self.custom_sounds:
                    continue
                for ext in (".wav", ".ogg", ".mp3"):
                    cand = os.path.join(folder, f"{key}{ext}")
                    if os.path.isfile(cand):
                        self.set_custom_sound(key, cand)
                        break

    def set_preset(self, preset: str) -> None:
        if preset in ("klasik_tv", "retro_8bit", "bell_lembut"):
            self.preset = preset
            if self.enabled:
                self._rebuild_preset_sounds()

    def set_custom_sound(self, key: str, path: str) -> bool:
        if not self.enabled or not path or not os.path.isfile(path):
            return False
        try:
            snd = pygame.mixer.Sound(path)
            self.custom_sounds[key] = snd
            self.custom_paths[key] = path
            return True
        except Exception:
            return False

    def clear_custom_sound(self, key: str) -> None:
        self.custom_sounds.pop(key, None)
        self.custom_paths.pop(key, None)

    def _rebuild_preset_sounds(self) -> None:
        wave = "square" if self.preset == "retro_8bit" else ("sine" if self.preset == "bell_lembut" else "triangle")
        self.snd_correct = self._make_bell_pair(659.25, 987.77, wave)
        self.snd_correct_alt = self._make_bell_pair(587.33, 880.0, wave)
        self.snd_buzzer = self._make_buzzer(0.54)
        self.snd_duplicate = self._make_double_honk()
        self.snd_flip = self._make_sweep(760.0, 380.0, 0.055, "square" if self.preset != "bell_lembut" else "sine")
        self.snd_tick = self._make_tone(880.0, 0.045, 0.08, wave_type="sine")
        self.snd_tick_urgent = self._make_tone(1240.0, 0.05, 0.16, wave_type="sine")
        self.snd_fanfare = self._make_sequence(
            [(392.0, 0.0, 0.16), (523.25, 0.13, 0.16), (659.25, 0.26, 0.18), (783.99, 0.40, 0.45), (659.25, 0.56, 0.12), (1046.5, 0.68, 0.68)],
            wave,
        )
        self.snd_award = self._make_chime([523.25, 659.25, 783.99, 1046.5], 0.45, wave)
        self.snd_fast_score = self._make_sweep(560.0, 740.0, 0.26, wave)
        self.snd_victory = self._make_chime([523.25, 659.25, 783.99, 1046.5, 987.77, 1046.5, 1318.51], 0.42, wave)

    def _build_sound(self, samples: List[int]) -> Optional[pygame.mixer.Sound]:
        if not self.enabled:
            return None
        buf = array.array("h", samples)
        return pygame.mixer.Sound(buffer=buf)

    def _sample_wave(self, freq: float, t: float, wave_type: str) -> float:
        phase = (t * freq) % 1.0
        if wave_type == "square":
            return 1.0 if phase < 0.5 else -1.0
        if wave_type == "saw":
            return 2.0 * phase - 1.0
        if wave_type == "triangle":
            return 4.0 * abs(phase - 0.5) - 1.0
        return math.sin(2.0 * math.pi * freq * t)

    def _make_tone(self, freq: float, dur: float, vol: float, wave_type: str = "triangle") -> Optional[pygame.mixer.Sound]:
        n = int(self.sample_rate * dur)
        out: List[int] = []
        for i in range(n):
            t = i / self.sample_rate
            env = max(0.0, 1.0 - (i / max(1, n)))
            val = self._sample_wave(freq, t, wave_type)
            out.append(int(max(-1.0, min(1.0, val * env * vol)) * 32767))
        return self._build_sound(out)

    def _make_sweep(self, f0: float, f1: float, dur: float, wave_type: str = "triangle") -> Optional[pygame.mixer.Sound]:
        n = int(self.sample_rate * dur)
        out: List[int] = []
        phase = 0.0
        for i in range(n):
            frac = i / max(1, n)
            freq = f0 + (f1 - f0) * frac
            phase = (phase + freq / self.sample_rate) % 1.0
            env = min(1.0, i / max(1, int(0.01 * self.sample_rate))) * max(0.0, 1.0 - frac)
            if wave_type == "square":
                val = 1.0 if phase < 0.5 else -1.0
            elif wave_type == "triangle":
                val = 4.0 * abs(phase - 0.5) - 1.0
            else:
                val = math.sin(2.0 * math.pi * phase)
            out.append(int(max(-1.0, min(1.0, val * 0.14 * env)) * 32767))
        return self._build_sound(out)

    def _make_bell_pair(self, f1: float, f2: float, wave_type: str) -> Optional[pygame.mixer.Sound]:
        return self._make_sequence([(f1, 0.0, 0.45), (f2, 0.09, 0.62)], wave_type, harmonic=True)

    def _make_sequence(self, notes: List[Tuple[float, float, float]], wave_type: str, harmonic: bool = False) -> Optional[pygame.mixer.Sound]:
        total_dur = max(t + d for _, t, d in notes) + 0.02
        n = int(self.sample_rate * total_dur)
        buf = [0.0] * n
        for freq, start_t, dur in notes:
            start_i = int(start_t * self.sample_rate)
            len_i = int(dur * self.sample_rate)
            for j in range(len_i):
                if start_i + j >= n:
                    break
                t = j / self.sample_rate
                env = min(1.0, j / max(1, int(0.015 * self.sample_rate))) * math.exp(-3.4 * (j / max(1, len_i)))
                v = self._sample_wave(freq, t, wave_type) * 0.18
                if harmonic:
                    v += math.sin(2.0 * math.pi * (freq * 2.0) * t) * 0.07
                buf[start_i + j] += v * env
        return self._build_sound([int(max(-1.0, min(1.0, v)) * 32767) for v in buf])

    def _make_chime(self, freqs: List[float], step_dur: float, wave_type: str = "triangle") -> Optional[pygame.mixer.Sound]:
        notes = [(f, idx * 0.09, step_dur) for idx, f in enumerate(freqs)]
        return self._make_sequence(notes, wave_type, harmonic=True)

    def _make_double_honk(self) -> Optional[pygame.mixer.Sound]:
        n = int(self.sample_rate * 0.30)
        buf = [0.0] * n
        for offset in (0.0, 0.16):
            si = int(offset * self.sample_rate)
            li = int(0.12 * self.sample_rate)
            for j in range(li):
                if si + j >= n:
                    break
                t = j / self.sample_rate
                env = min(1.0, j / max(1, int(0.01 * self.sample_rate))) * max(0.0, 1.0 - j / max(1, li))
                buf[si + j] += self._sample_wave(195.0, t, "saw") * 0.18 * env
        return self._build_sound([int(max(-1.0, min(1.0, v)) * 32767) for v in buf])

    def _make_buzzer(self, dur: float) -> Optional[pygame.mixer.Sound]:
        n = int(self.sample_rate * dur)
        out: List[int] = []
        vol = 0.09 if self.preset == "bell_lembut" else 0.15
        for i in range(n):
            t = i / self.sample_rate
            env = 1.0 if i < n * 0.78 else max(0.0, (n - i) / max(1, n * 0.22))
            p1 = (t * 118.0) % 1.0
            p2 = (t * 124.0) % 1.0
            v = ((2.0 * p1 - 1.0) + (1.0 if p2 < 0.5 else -1.0)) * vol * env
            out.append(int(max(-1.0, min(1.0, v)) * 32767))
        return self._build_sound(out)

    def play(self, snd: Optional[pygame.mixer.Sound]) -> None:
        if self.enabled and not self.muted and snd is not None:
            snd.play()

    def play_key(self, key: str, rank: int = 1, urgent: bool = False, points: int = 35, ignore_mute: bool = False) -> None:
        if not self.enabled or (self.muted and not ignore_mute):
            return
        if key == "fastScore" and points <= 0:
            self.play_key("buzzer", ignore_mute=ignore_mute)
            return
        custom = self.custom_sounds.get(key)
        if custom is not None:
            custom.play()
            return
        mapping = {
            "introFanfare": self.snd_fanfare,
            "correct": self.snd_correct if rank == 1 else self.snd_correct_alt,
            "buzzer": self.snd_buzzer,
            "duplicate": self.snd_duplicate,
            "flip": self.snd_flip,
            "bankAward": self.snd_award,
            "tick": self.snd_tick_urgent if urgent else self.snd_tick,
            "fastScore": self.snd_fast_score,
            "victory": self.snd_victory,
        }
        snd = mapping.get(key)
        if snd is not None:
            snd.play()

    def preview(self, key: str) -> None:
        self.play_key(key, ignore_mute=True)


# ---------------------------------------------------------------------------
# Logika Survei & Status Permainan
# ---------------------------------------------------------------------------
def normalize_text(text: str) -> str:
    s = unicodedata.normalize("NFD", text.upper())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^A-Z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def match_answer(guess: str, answers: List[dict], exclude: Optional[List[int]] = None) -> int:
    norm = normalize_text(guess)
    if len(norm) < 2:
        return -1
    ex = set(exclude or [])
    for i, ans in enumerate(answers):
        if i in ex:
            continue
        if normalize_text(ans["text"]) == norm:
            return i
        for al in ans.get("aliases", []):
            if normalize_text(al) == norm:
                return i
    for i, ans in enumerate(answers):
        if i in ex:
            continue
        tgt = normalize_text(ans["text"])
        if (len(norm) >= 3 and norm in tgt) or (len(tgt) >= 3 and tgt in norm):
            return i
        for al in ans.get("aliases", []):
            na = normalize_text(al)
            if (len(na) >= 3 and (na in norm or norm in na)) or (len(na) == 2 and na in norm.split()):
                return i
    return -1


def build_round_answers(raw_answers: List[dict]) -> List[dict]:
    sorted_ans = sorted(raw_answers, key=lambda a: a["points"], reverse=True)
    upper = min(8, len(sorted_ans))
    lower = min(3, upper)
    count = random.randint(lower, upper)
    picked = [copy.deepcopy(a) for a in sorted_ans[:count]]
    total_raw = sum(max(1, int(a.get("points", 1))) for a in picked)
    if total_raw <= 0:
        return picked
    for a in picked:
        a["points"] = max(1, round((max(1, int(a.get("points", 1))) / total_raw) * 100))
    diff = 100 - sum(a["points"] for a in picked)
    if picked and diff != 0:
        picked[0]["points"] = max(1, picked[0]["points"] + diff)
    return sorted(picked, key=lambda a: a["points"], reverse=True)


@dataclass
class FmSlot:
    text: str = ""
    points: int = 0
    revealed_text: bool = False
    revealed_score: bool = False


class FamiliadaGame:
    def __init__(self) -> None:
        self.screen_mode = "OPENING"  # OPENING | GAMEPLAY | FAST_MONEY
        self.editor_open = False
        self.sfx_panel_open = False
        self.focused_field = "guess"  # guess | left_name | right_name | left_score | right_score | question | ans_text_<i> | ans_pts_<i>
        self.screen_entered_at = time.perf_counter()

        self.theme = {
            "title": THEME_TITLE,
            "subtitle": THEME_SUBTITLE,
            "led_hex": THEME_LED_HEX,
            "off_hex": THEME_OFF_HEX,
            "bg_hex": THEME_BG_HEX,
            "animation": THEME_ANIMATION,
            "glow": THEME_GLOW,
            "language": THEME_LANGUAGE,
            "version": THEME_VERSION,
        }
        self.language = normalize_language(THEME_LANGUAGE)
        self.version = normalize_version(THEME_VERSION)
        self.theme["language"] = self.language
        self.theme["version"] = self.version

        self.left_name = DEFAULT_LEFT_TEAM
        self.right_name = DEFAULT_RIGHT_TEAM
        self.left_score = 0
        self.right_score = 0
        self.left_strikes = 0
        self.right_strikes = 0
        self.active_team = "left"

        self.questions: List[dict] = copy.deepcopy(QUESTIONS_DATA)
        self.fast_money_sets: List[dict] = copy.deepcopy(FAST_MONEY_SETS)

        self.q_idx = 0
        self.round_num = 1
        self.multiplier = 1
        self.round_answers: List[dict] = []
        self.revealed: List[bool] = []
        self.reveal_times: List[float] = []
        self.bank_awarded = False
        self.strike_flash: Optional[Tuple[str, float]] = None
        self.left_strike_at = 0.0
        self.right_strike_at = 0.0

        self.fm_set_idx = 0
        self.fm_player = 1
        self.fm_row = 0
        self.fm_left = [FmSlot() for _ in range(5)]
        self.fm_right = [FmSlot() for _ in range(5)]
        self.fm_timer = 20.0
        self.fm_running = False
        self.fm_last_tick_sec = 20
        self.fm_celebrated = False

        self.input_text = ""
        self.last_file_path = ""
        self.font_mgr = FontManager()
        self.audio = SynthAudio()
        self.feedback = (
            f"Font: {self.font_mgr.mode_label} · [Tab] Layar · [F2] Editor · [F3] SFX & Font · [Ctrl+O/S] File."
        )
        self.load_question(0, 1)

    def set_screen(self, mode: str) -> None:
        self.screen_mode = mode
        self.screen_entered_at = time.perf_counter()
        self.fm_running = False
        if not self.editor_open:
            self.focused_field = "guess"
        if mode == "OPENING":
            self.audio.play_key("introFanfare")
            self.feedback = "Mode Opening — Tekan [Tab] untuk Gameplay, [F2] Editor, [F3] SFX & Font."
        elif mode == "GAMEPLAY":
            self.audio.play_key("introFanfare")
            self.feedback = f"Ronde {self.round_num} ({self.multiplier}x) — Animasi baris 1-10 aktif."
        else:
            self.audio.play_key("flip")
            self.feedback = "Fast Money — Ketik jawaban atau tekan [T] untuk timer."

    def toggle_editor(self) -> None:
        self.editor_open = not self.editor_open
        if self.editor_open:
            self.sfx_panel_open = False
            if self.screen_mode == "OPENING":
                self.screen_mode = "GAMEPLAY"
                self.screen_entered_at = time.perf_counter()
            self.focused_field = "ans_text_0" if self.round_answers else "left_score"
            self.feedback = "Editor Tim, Jawaban & Skor aktif — klik kolom atau tekan [Tab] pindah kolom."
        else:
            self.focused_field = "guess"
            self.feedback = "Editor ditutup. Kembali ke kontrol permainan."

    def toggle_sfx_panel(self) -> None:
        self.sfx_panel_open = not self.sfx_panel_open
        if self.sfx_panel_open:
            self.editor_open = False
            self.focused_field = "guess"
            self.feedback = "Pengaturan Sound Effect & Font (familiada.ttf) aktif."
        else:
            self.feedback = "Pengaturan SFX & Font ditutup."

    def replay_row_animation(self) -> None:
        self.screen_entered_at = time.perf_counter()
        self.audio.play_key("flip")
        self.feedback = "Memutar ulang animasi baris 1 sampai 10 secara berurutan."

    def load_question(self, idx: int, round_num: int) -> None:
        if not self.questions:
            return
        self.q_idx = idx % len(self.questions)
        self.round_num = max(1, round_num)
        if self.round_num <= 2:
            self.multiplier = 1
        elif self.round_num <= 4:
            self.multiplier = 2
        elif self.round_num <= 6:
            self.multiplier = 3
        else:
            self.multiplier = random.randint(4, 10)
        q = self.questions[self.q_idx]
        self.round_answers = build_round_answers(q["answers"])
        self.revealed = [False] * len(self.round_answers)
        self.reveal_times = [0.0] * len(self.round_answers)
        self.left_strikes = 0
        self.right_strikes = 0
        self.left_strike_at = 0.0
        self.right_strike_at = 0.0
        self.bank_awarded = False
        self.strike_flash = None
        self.screen_entered_at = time.perf_counter()
        tag = "Random " if self.round_num >= 7 else ""
        self.feedback = f"Soal #{self.q_idx + 1} / {len(self.questions)} — Ronde {self.round_num} ({len(self.round_answers)} jawaban, {tag}{self.multiplier}x)."

    @property
    def current_question(self) -> dict:
        return self.questions[self.q_idx]

    @property
    def round_bank(self) -> int:
        if self.bank_awarded:
            return 0
        raw = sum(int(ans.get("points", 0)) for ans, rev in zip(self.round_answers, self.revealed) if rev)
        return raw * self.multiplier

    @property
    def fm_total(self) -> int:
        return sum(s.points for s in self.fm_left if s.revealed_score) + sum(
            s.points for s in self.fm_right if s.revealed_score
        )

    def adjust_team_score(self, side: str, delta: int) -> None:
        if side == "left":
            self.left_score = max(0, min(9999, self.left_score + delta))
            self.feedback = f"Skor {self.left_name}: {self.left_score}"
        else:
            self.right_score = max(0, min(9999, self.right_score + delta))
            self.feedback = f"Skor {self.right_name}: {self.right_score}"

    def set_team_score(self, side: str, score: int) -> None:
        clamped = max(0, min(9999, score))
        if side == "left":
            self.left_score = clamped
        else:
            self.right_score = clamped

    def swap_team_names(self) -> None:
        self.left_name, self.right_name = self.right_name, self.left_name
        self.audio.play_key("flip")
        self.feedback = f"Nama tim ditukar: {self.left_name} vs {self.right_name}."

    def set_language(self, lang: str, update_title: bool = True, update_data: bool = True) -> None:
        norm = normalize_language(lang)
        for code, label, title, word, score_w, pts_w in BOARD_LANGUAGES:
            if code == norm:
                self.language = code
                self.theme["language"] = code
                if update_title:
                    self.theme["title"] = title
                    self.screen_entered_at = time.perf_counter()
                if update_data:
                    lang_qs = QUESTIONS_BY_LANG.get(code)
                    if lang_qs:
                        self.questions = copy.deepcopy(lang_qs)
                        self.load_question(0, 1)
                    lang_fm = FAST_MONEY_BY_LANG.get(code)
                    if lang_fm:
                        self.fast_money_sets = copy.deepcopy(lang_fm)
                        self.fm_set_idx = 0
                        self.fm_left = [FmSlot() for _ in range(5)]
                        self.fm_right = [FmSlot() for _ in range(5)]
                        self.fm_player = 1
                        self.fm_row = 0
                        self.fm_timer = 20.0
                        self.fm_running = False
                        self.fm_celebrated = False
                self.feedback = f"{label}: {title} · {word} / {score_w} ({pts_w})"
                return

    def cycle_language(self) -> None:
        codes = [code for code, _, _, _, _, _ in BOARD_LANGUAGES]
        idx = codes.index(self.language) if self.language in codes else 0
        self.set_language(codes[(idx + 1) % len(codes)], update_title=True, update_data=True)

    def set_version(self, ver: str) -> None:
        norm = normalize_version(ver)
        self.version = norm
        self.theme["version"] = norm
        for vcode, vlabel, vdesc in BOARD_VERSIONS:
            if vcode == norm:
                self.feedback = f"{vlabel}: {vdesc}"
                return

    def cycle_version(self) -> None:
        codes = [code for code, _, _ in BOARD_VERSIONS]
        idx = codes.index(self.version) if self.version in codes else 0
        self.set_version(codes[(idx + 1) % len(codes)])

    def edit_answer_row(self, idx: int, text: Optional[str] = None, points: Optional[int] = None) -> None:
        if idx < 0 or idx >= len(self.round_answers):
            return
        if text is not None:
            clean = text.upper()[:16]
            self.round_answers[idx]["text"] = clean
            if idx < len(self.current_question["answers"]):
                self.current_question["answers"][idx]["text"] = clean
        if points is not None:
            clamped = max(0, min(99, points))
            self.round_answers[idx]["points"] = clamped
            if idx < len(self.current_question["answers"]):
                self.current_question["answers"][idx]["points"] = clamped

    def add_answer_row(self) -> None:
        if len(self.round_answers) >= 8:
            self.feedback = "Maksimal 8 baris jawaban per soal."
            return
        new_item = {"text": f"JAWABAN {len(self.round_answers) + 1}", "points": 5, "aliases": []}
        self.round_answers.append(copy.deepcopy(new_item))
        self.revealed.append(True)
        self.reveal_times.append(time.perf_counter())
        if len(self.current_question["answers"]) < 8:
            self.current_question["answers"].append(copy.deepcopy(new_item))
        self.focused_field = f"ans_text_{len(self.round_answers) - 1}"
        self.feedback = f"Baris #{len(self.round_answers)} ditambahkan."

    def remove_answer_row(self, idx: int) -> None:
        if len(self.round_answers) <= 1:
            self.feedback = "Minimal harus ada 1 baris jawaban."
            return
        if 0 <= idx < len(self.round_answers):
            self.round_answers.pop(idx)
            self.revealed.pop(idx)
            self.reveal_times.pop(idx)
            if idx < len(self.current_question["answers"]) and len(self.current_question["answers"]) > 1:
                self.current_question["answers"].pop(idx)
            self.focused_field = f"ans_text_{min(idx, len(self.round_answers) - 1)}"
            self.feedback = f"Baris #{idx + 1} dihapus."

    def add_new_question(self) -> None:
        new_q = {
            "id": f"custom_{int(time.time())}",
            "category": "Kustom",
            "question": "Pertanyaan survei baru...",
            "answers": [
                {"text": "JAWABAN 1", "points": 40, "aliases": []},
                {"text": "JAWABAN 2", "points": 30, "aliases": []},
                {"text": "JAWABAN 3", "points": 20, "aliases": []},
                {"text": "JAWABAN 4", "points": 10, "aliases": []},
            ],
        }
        self.questions.append(new_q)
        self.q_idx = len(self.questions) - 1
        self.round_answers = copy.deepcopy(new_q["answers"])
        self.revealed = [True] * len(self.round_answers)
        self.reveal_times = [time.perf_counter()] * len(self.round_answers)
        self.focused_field = "question"
        self.feedback = f"Soal baru #{len(self.questions)} dibuat. Edit pertanyaan & jawaban di bawah."

    def toggle_reveal_row(self, idx: int) -> None:
        if idx < 0 or idx >= len(self.round_answers):
            return
        turning_on = not self.revealed[idx]
        self.revealed[idx] = turning_on
        if turning_on:
            self.reveal_times[idx] = time.perf_counter()
            self.audio.play_key("correct", rank=idx + 1)
            ans = self.round_answers[idx]
            self.feedback = f"#{idx + 1}: {ans['text']} (+{ans['points'] * self.multiplier} poin)"
        else:
            self.audio.play_key("flip")

    def reveal_all(self) -> None:
        now = time.perf_counter()
        for i in range(len(self.round_answers)):
            if not self.revealed[i]:
                self.revealed[i] = True
                self.reveal_times[i] = now + i * 0.095
        self.audio.play_key("flip")
        self.feedback = "Semua jawaban dibuka."

    def add_strike(self, side: str) -> None:
        self.audio.play_key("buzzer")
        now_t = time.perf_counter()
        self.strike_flash = (side, now_t)
        if side == "left":
            self.left_strikes = min(3, self.left_strikes + 1)
            self.left_strike_at = now_t
            if self.left_strikes >= 3 and self.right_strikes == 0:
                self.active_team = "right"
                self.feedback = f"3x Salah! Kesempatan rebut poin untuk {self.right_name}."
            else:
                self.feedback = f"Salah! {self.left_name} ({self.left_strikes}/3)."
        else:
            self.right_strikes = min(3, self.right_strikes + 1)
            self.right_strike_at = now_t
            if self.right_strikes >= 3 and self.left_strikes == 0:
                self.active_team = "left"
                self.feedback = f"3x Salah! Kesempatan rebut poin untuk {self.left_name}."
            else:
                self.feedback = f"Salah! {self.right_name} ({self.right_strikes}/3)."

    def award_bank(self, side: str) -> None:
        bank = self.round_bank
        if bank <= 0:
            return
        if side == "left":
            self.left_score = min(9999, self.left_score + bank)
            self.feedback = f"+{bank} poin diberikan ke {self.left_name}!"
        else:
            self.right_score = min(9999, self.right_score + bank)
            self.feedback = f"+{bank} poin diberikan ke {self.right_name}!"
        self.bank_awarded = True
        self.audio.play_key("bankAward")

    def submit_text(self, raw: str) -> None:
        guess = raw.strip()
        if not guess:
            return
        if self.screen_mode == "GAMEPLAY":
            idx = match_answer(guess, self.round_answers)
            if idx == -1:
                self.add_strike(self.active_team)
            elif self.revealed[idx]:
                self.audio.play_key("duplicate")
                self.feedback = f'"{guess}" sudah terbuka di baris #{idx + 1}.'
            else:
                self.toggle_reveal_row(idx)
        elif self.screen_mode == "FAST_MONEY":
            fm_set = self.fast_money_sets[self.fm_set_idx]
            fq = fm_set["questions"][self.fm_row]
            slot = self.fm_left[self.fm_row] if self.fm_player == 1 else self.fm_right[self.fm_row]
            if self.fm_player == 2 and normalize_text(guess) == normalize_text(self.fm_left[self.fm_row].text) and self.fm_left[self.fm_row].text:
                self.audio.play_key("duplicate")
                self.feedback = "Jawaban sama dengan Pemain 1! Ulangi."
                return
            idx = match_answer(guess, fq["answers"])
            pts = fq["answers"][idx]["points"] if idx >= 0 else 0
            label = fq["answers"][idx]["text"] if idx >= 0 else guess.upper()[:11]
            slot.text = label
            slot.points = pts
            slot.revealed_text = True
            slot.revealed_score = True
            if self.fm_total >= 200 and not self.fm_celebrated:
                self.fm_celebrated = True
                self.audio.play_key("victory")
                self.feedback = f"Menang! Total Fast Money {self.fm_total} poin!"
            else:
                self.audio.play_key("fastScore", points=pts)
                self.feedback = f"Pemain {self.fm_player} Soal {self.fm_row + 1}: {label} ({pts} poin)"
            if self.fm_row < 4:
                self.fm_row += 1
            elif self.fm_player == 1:
                self.fm_player = 2
                self.fm_row = 0
                self.fm_running = False
                self.fm_timer = 25.0

    def export_state_dict(self) -> dict:
        return {
            "version": 1,
            "screen_mode": self.screen_mode,
            "language": self.language,
            "theme": copy.deepcopy(self.theme),
            "font_mode": self.font_mgr.font_mode,
            "font_path": self.font_mgr.font_path or "",
            "sound_preset": self.audio.preset,
            "sfx_custom_paths": copy.deepcopy(self.audio.custom_paths),
            "left_name": self.left_name,
            "right_name": self.right_name,
            "left_score": self.left_score,
            "right_score": self.right_score,
            "left_strikes": self.left_strikes,
            "right_strikes": self.right_strikes,
            "active_team": self.active_team,
            "q_idx": self.q_idx,
            "round_num": self.round_num,
            "multiplier": self.multiplier,
            "bank_awarded": self.bank_awarded,
            "questions": copy.deepcopy(self.questions),
            "round_answers": copy.deepcopy(self.round_answers),
            "revealed": list(self.revealed),
            "fast_money_sets": copy.deepcopy(self.fast_money_sets),
            "fm_set_idx": self.fm_set_idx,
            "fm_player": self.fm_player,
            "fm_row": self.fm_row,
            "fm_timer": self.fm_timer,
            "fm_left": [vars(s) for s in self.fm_left],
            "fm_right": [vars(s) for s in self.fm_right],
        }

    def import_state_dict(self, data: dict) -> None:
        if not isinstance(data, dict):
            raise ValueError("Format file JSON tidak valid.")
        if isinstance(data.get("theme"), dict):
            self.theme.update(data["theme"])
            if not self.theme.get("off_hex") or str(self.theme.get("off_hex")).lower() == "#000000":
                self.theme["off_hex"] = "#262621"
        saved_lang = data.get("language") or self.theme.get("language")
        if isinstance(saved_lang, str):
            has_custom_title = isinstance(data.get("theme"), dict) and bool(data["theme"].get("title"))
            has_custom_qs = isinstance(data.get("questions"), list) and len(data["questions"]) > 0
            self.set_language(saved_lang, update_title=not has_custom_title, update_data=not has_custom_qs)
        saved_ver = self.theme.get("version")
        if isinstance(saved_ver, str):
            self.set_version(saved_ver)
        if isinstance(data.get("left_name"), str):
            self.left_name = data["left_name"].upper()[:15]
        if isinstance(data.get("right_name"), str):
            self.right_name = data["right_name"].upper()[:15]
        if isinstance(data.get("left_score"), (int, float)):
            self.left_score = max(0, min(9999, int(data["left_score"])))
        if isinstance(data.get("right_score"), (int, float)):
            self.right_score = max(0, min(9999, int(data["right_score"])))
        if isinstance(data.get("left_strikes"), (int, float)):
            self.left_strikes = max(0, min(3, int(data["left_strikes"])))
        if isinstance(data.get("right_strikes"), (int, float)):
            self.right_strikes = max(0, min(3, int(data["right_strikes"])))
        if data.get("active_team") in ("left", "right"):
            self.active_team = data["active_team"]

        if isinstance(data.get("questions"), list) and len(data["questions"]) > 0:
            self.questions = copy.deepcopy(data["questions"])
        if isinstance(data.get("fast_money_sets"), list) and len(data["fast_money_sets"]) > 0:
            self.fast_money_sets = copy.deepcopy(data["fast_money_sets"])

        self.q_idx = max(0, min(len(self.questions) - 1, int(data.get("q_idx", 0))))
        self.round_num = max(1, int(data.get("round_num", 1)))
        mult = int(data.get("multiplier", 1))
        self.multiplier = mult if mult in range(1, 11) else 1
        self.bank_awarded = bool(data.get("bank_awarded", False))

        if isinstance(data.get("round_answers"), list) and len(data["round_answers"]) > 0:
            self.round_answers = copy.deepcopy(data["round_answers"])[:8]
            rev_raw = data.get("revealed", [])
            self.revealed = [bool(rev_raw[i]) if i < len(rev_raw) else False for i in range(len(self.round_answers))]
            now = time.perf_counter()
            self.reveal_times = [now - 1.0 if r else 0.0 for r in self.revealed]
        else:
            self.load_question(self.q_idx, self.round_num)

        self.fm_set_idx = max(0, min(len(self.fast_money_sets) - 1, int(data.get("fm_set_idx", 0))))
        self.fm_player = 2 if data.get("fm_player") == 2 else 1
        self.fm_row = max(0, min(4, int(data.get("fm_row", 0))))
        self.fm_timer = max(0.0, float(data.get("fm_timer", 20.0)))
        self.fm_running = False

        for target, key in ((self.fm_left, "fm_left"), (self.fm_right, "fm_right")):
            raw_slots = data.get(key)
            if isinstance(raw_slots, list) and len(raw_slots) == 5:
                for i, item in enumerate(raw_slots):
                    if isinstance(item, dict):
                        target[i] = FmSlot(
                            text=str(item.get("text", ""))[:11],
                            points=max(0, min(99, int(item.get("points", 0)))),
                            revealed_text=bool(item.get("revealed_text", False)),
                            revealed_score=bool(item.get("revealed_score", False)),
                        )

        if isinstance(data.get("sound_preset"), str):
            self.audio.set_preset(data["sound_preset"])
        if isinstance(data.get("sfx_custom_paths"), dict):
            for skey, spath in data["sfx_custom_paths"].items():
                if isinstance(spath, str) and os.path.isfile(spath):
                    self.audio.set_custom_sound(skey, spath)
        if isinstance(data.get("font_path"), str) and data["font_path"]:
            self.font_mgr.load_font(data["font_path"])
        if isinstance(data.get("font_mode"), str):
            self.font_mgr.set_mode(data["font_mode"])

        mode = data.get("screen_mode")
        if mode in ("OPENING", "GAMEPLAY", "FAST_MONEY"):
            self.screen_mode = mode
        self.screen_entered_at = time.perf_counter()

    def save_to_file(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.export_state_dict(), f, ensure_ascii=False, indent=2)
        self.last_file_path = path
        self.audio.play_key("bankAward")
        self.feedback = f"Berhasil disimpan ke: {os.path.basename(path)}"

    def load_from_file(self, path: str) -> None:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.import_state_dict(data)
        self.last_file_path = path
        self.audio.play_key("flip")
        self.feedback = f"Berhasil dibuka dari: {os.path.basename(path)}"

    def handle_editor_key(self, event: pygame.event.Event) -> None:
        field = self.focused_field
        if event.key == pygame.K_ESCAPE:
            self.toggle_editor()
            return

        if event.key == getattr(pygame, "K_TAB", 9):
            fields = ["left_name", "left_score", "right_name", "right_score", "question"]
            for i in range(len(self.round_answers)):
                fields.append(f"ans_text_{i}")
                fields.append(f"ans_pts_{i}")
            if field in fields:
                step = -1 if (getattr(event, "mod", 0) & getattr(pygame, "KMOD_SHIFT", 1)) else 1
                self.focused_field = fields[(fields.index(field) + step) % len(fields)]
            else:
                self.focused_field = "left_name"
            return

        if event.key == pygame.K_BACKSPACE:
            if field == "left_name":
                self.left_name = self.left_name[:-1]
            elif field == "right_name":
                self.right_name = self.right_name[:-1]
            elif field == "left_score":
                s = str(self.left_score)[:-1]
                self.left_score = int(s) if s else 0
            elif field == "right_score":
                s = str(self.right_score)[:-1]
                self.right_score = int(s) if s else 0
            elif field == "question":
                self.current_question["question"] = self.current_question["question"][:-1]
            elif field.startswith("ans_text_"):
                idx = int(field.split("_")[-1])
                if 0 <= idx < len(self.round_answers):
                    self.edit_answer_row(idx, text=self.round_answers[idx]["text"][:-1])
            elif field.startswith("ans_pts_"):
                idx = int(field.split("_")[-1])
                if 0 <= idx < len(self.round_answers):
                    s = str(self.round_answers[idx]["points"])[:-1]
                    self.edit_answer_row(idx, points=int(s) if s else 0)
            return

        if event.key == pygame.K_RETURN:
            self.feedback = "Perubahan editor diterapkan ke papan LED."
            self.audio.play(self.audio.snd_flip)
            return

        ch = event.unicode
        if not ch or not ch.isprintable():
            return

        if field == "left_name" and len(self.left_name) < 15:
            self.left_name = (self.left_name + ch.upper())[:15]
        elif field == "right_name" and len(self.right_name) < 15:
            self.right_name = (self.right_name + ch.upper())[:15]
        elif field == "left_score" and ch.isdigit():
            cur = "" if self.left_score == 0 else str(self.left_score)
            self.set_team_score("left", int((cur + ch)[:4]))
        elif field == "right_score" and ch.isdigit():
            cur = "" if self.right_score == 0 else str(self.right_score)
            self.set_team_score("right", int((cur + ch)[:4]))
        elif field == "question" and len(self.current_question["question"]) < 110:
            self.current_question["question"] += ch
        elif field.startswith("ans_text_"):
            idx = int(field.split("_")[-1])
            if 0 <= idx < len(self.round_answers):
                cur = self.round_answers[idx]["text"]
                if len(cur) < 16:
                    self.edit_answer_row(idx, text=cur + ch.upper())
        elif field.startswith("ans_pts_") and ch.isdigit():
            idx = int(field.split("_")[-1])
            if 0 <= idx < len(self.round_answers):
                cur_p = self.round_answers[idx]["points"]
                s = "" if cur_p == 0 else str(cur_p)
                self.edit_answer_row(idx, points=int((s + ch)[:2]))

    def update(self, dt: float) -> None:
        if self.screen_mode == "FAST_MONEY" and self.fm_running:
            self.fm_timer = max(0.0, self.fm_timer - dt)
            sec = math.ceil(self.fm_timer)
            if sec != self.fm_last_tick_sec and sec > 0:
                self.fm_last_tick_sec = sec
                self.audio.play_key("tick", urgent=(sec <= 5))
            if self.fm_timer <= 0:
                self.fm_running = False
                self.audio.play_key("buzzer")
                self.feedback = "Waktu Fast Money habis!"


# ---------------------------------------------------------------------------
# Renderer Papan LED & Kontrol Bawah
# ---------------------------------------------------------------------------
def draw_led_module(
    surface: pygame.Surface,
    x: float,
    y: float,
    mw: float,
    mh: float,
    lit_fn,
    on_rgb: Tuple[int, int, int],
    off_rgb: Tuple[int, int, int],
    hot_rgb: Tuple[int, int, int],
    alpha: float = 1.0,
) -> None:
    step_x = mw / MODULE_COLS
    step_y = mh / MODULE_ROWS
    radius = max(1, int(min(step_x, step_y) * 0.39))
    inner_r = max(1, int(radius * 0.52))

    lit_color = (
        int(off_rgb[0] + (on_rgb[0] - off_rgb[0]) * alpha),
        int(off_rgb[1] + (on_rgb[1] - off_rgb[1]) * alpha),
        int(off_rgb[2] + (on_rgb[2] - off_rgb[2]) * alpha),
    )

    for dy in range(MODULE_ROWS):
        cy = int(y + (dy + 0.5) * step_y)
        for dx in range(MODULE_COLS):
            cx = int(x + (dx + 0.5) * step_x)
            if lit_fn(dx, dy):
                pygame.draw.circle(surface, lit_color, (cx, cy), radius)
                if alpha > 0.65 and inner_r >= 1:
                    pygame.draw.circle(surface, hot_rgb, (cx, cy), inner_r)
            else:
                if off_rgb != (0, 0, 0):
                    pygame.draw.circle(surface, off_rgb, (cx, cy), radius)


def draw_char_module(
    surface: pygame.Surface,
    x: float,
    y: float,
    mw: float,
    mh: float,
    ch: str,
    on_rgb: Tuple[int, int, int],
    off_rgb: Tuple[int, int, int],
    hot_rgb: Tuple[int, int, int],
    alpha: float = 1.0,
    font_mgr: Optional[FontManager] = None,
) -> None:
    # Selalu render karakter font di atas grid titik kuning & titik abu-abu LED
    glyph = font_mgr.get_glyph_pattern(ch) if font_mgr is not None else get_glyph(ch)
    draw_led_module(
        surface,
        x,
        y,
        mw,
        mh,
        lambda dx, dy: glyph[dy][dx] == "#",
        on_rgb,
        off_rgb,
        hot_rgb,
        alpha,
    )


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Familiada LED — Pygame (familiada.ttf, SFX & Editor)")
    screen = pygame.display.set_mode((1280, 820), pygame.RESIZABLE)
    clock = pygame.time.Clock()
    fullscreen = False

    ui_font = pygame.font.SysFont("consolas,monospace", 15)
    ui_font_bold = pygame.font.SysFont("consolas,monospace", 16, bold=True)
    ui_font_small = pygame.font.SysFont("consolas,monospace", 13)

    game = FamiliadaGame()
    running = True
    last_time = time.perf_counter()
    row_rects: List[Tuple[int, pygame.Rect]] = []
    action_rects: List[Tuple[str, pygame.Rect]] = []
    field_rects: List[Tuple[str, pygame.Rect]] = []

    while running:
        now = time.perf_counter()
        dt = now - last_time
        last_time = now
        game.update(dt)

        led_on = hex_to_rgb(game.theme.get("led_hex", "#eeee36"), (238, 238, 54))
        led_off = hex_to_rgb(game.theme.get("off_hex", "#262621"), (38, 38, 33))
        if led_off == (0, 0, 0):
            led_off = (38, 38, 33)
        led_bg = hex_to_rgb(game.theme.get("bg_hex", "#000000"), (0, 0, 0))
        led_hot = mix_with_white(led_on, 0.42)
        led_flash = mix_with_white(led_on, 0.65)

        w, h = screen.get_size()
        board_area_h = max(290, int(h * (0.58 if (game.editor_open or game.sfx_panel_open) else 0.72)))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                handled = False

                # Cek klik field editor
                for fkey, rect in field_rects:
                    if rect.collidepoint(pos):
                        game.focused_field = fkey
                        handled = True
                        break

                if not handled:
                    for key, rect in action_rects:
                        if rect.collidepoint(pos):
                            handled = True
                            if key == "tab_opening":
                                game.editor_open = False
                                game.sfx_panel_open = False
                                game.set_screen("OPENING")
                            elif key == "tab_gameplay":
                                game.editor_open = False
                                game.sfx_panel_open = False
                                game.set_screen("GAMEPLAY")
                            elif key == "tab_fm":
                                game.editor_open = False
                                game.sfx_panel_open = False
                                game.set_screen("FAST_MONEY")
                            elif key == "toggle_editor":
                                game.toggle_editor()
                            elif key == "toggle_sfx":
                                game.toggle_sfx_panel()
                            elif key == "cycle_lang":
                                game.cycle_language()
                            elif key == "cycle_ver":
                                game.cycle_version()
                            elif key.startswith("ver_"):
                                game.set_version(key.replace("ver_", "", 1))
                            elif key.startswith("lang_"):
                                game.set_language(key.replace("lang_", "", 1))
                            elif key == "font_pick":
                                fpath = pick_font_file_dialog()
                                if fpath and game.font_mgr.load_font(fpath):
                                    game.feedback = f"Font diubah ke: {os.path.basename(fpath)}"
                                elif fpath:
                                    game.feedback = "Gagal memuat file font (.ttf/.otf)."
                            elif key == "font_reset":
                                ok = game.font_mgr.reset_default_font()
                                game.feedback = "Font diatur ke familiada.ttf." if ok else "familiada.ttf tidak ditemukan; pakai Bitmap 5x7."
                            elif key.startswith("font_mode_"):
                                game.font_mgr.set_mode(key.replace("font_mode_", "", 1))
                                game.feedback = f"Mode font: {game.font_mgr.mode_label}"
                            elif key.startswith("sfx_preset_"):
                                pr = key.replace("sfx_preset_", "", 1)
                                game.audio.set_preset(pr)
                                game.audio.play_key("correct", ignore_mute=True)
                                game.feedback = f"Preset Sound Effect: {pr}"
                            elif key.startswith("sfx_test_"):
                                game.audio.preview(key.replace("sfx_test_", "", 1))
                            elif key.startswith("sfx_pick_"):
                                skey = key.replace("sfx_pick_", "", 1)
                                apath = pick_audio_file_dialog()
                                if apath and game.audio.set_custom_sound(skey, apath):
                                    game.audio.preview(skey)
                                    game.feedback = f"SFX {skey} diubah ke: {os.path.basename(apath)}"
                                elif apath:
                                    game.feedback = "Gagal memuat audio (coba format WAV/OGG/MP3)."
                            elif key.startswith("sfx_reset_"):
                                skey = key.replace("sfx_reset_", "", 1)
                                game.audio.clear_custom_sound(skey)
                                game.feedback = f"SFX {skey} dikembalikan ke bawaan."
                            elif key == "open_file":
                                path = pick_open_file_dialog(game.last_file_path)
                                if path:
                                    try:
                                        game.load_from_file(path)
                                    except Exception as exc:
                                        game.feedback = f"Gagal buka file: {exc}"
                            elif key == "save_file":
                                path = pick_save_file_dialog(game.last_file_path)
                                if path:
                                    try:
                                        game.save_to_file(path)
                                    except Exception as exc:
                                        game.feedback = f"Gagal simpan file: {exc}"
                            elif key == "replay_rows":
                                game.replay_row_animation()
                            elif key == "strike":
                                game.add_strike(game.active_team)
                            elif key == "switch_team":
                                game.active_team = "right" if game.active_team == "left" else "left"
                            elif key == "award_left":
                                game.award_bank("left")
                            elif key == "award_right":
                                game.award_bank("right")
                            elif key == "reveal_all":
                                game.reveal_all()
                            elif key == "next_q":
                                game.load_question(game.q_idx + 1, game.round_num + 1)
                            elif key == "prev_q":
                                game.load_question(game.q_idx - 1, max(1, game.round_num - 1))
                            elif key == "new_q":
                                game.add_new_question()
                            elif key == "add_row":
                                game.add_answer_row()
                            elif key == "mult_cycle":
                                game.multiplier = 1 if game.multiplier >= 10 else game.multiplier + 1
                            elif key == "clear_strikes":
                                game.left_strikes = 0
                                game.right_strikes = 0
                                game.left_strike_at = 0.0
                                game.right_strike_at = 0.0
                            elif key == "swap_teams":
                                game.swap_team_names()
                            elif key.startswith("del_row_"):
                                game.remove_answer_row(int(key.split("_")[-1]))
                            elif key.startswith("rev_row_"):
                                game.toggle_reveal_row(int(key.split("_")[-1]))
                            elif key == "lscore_m10":
                                game.adjust_team_score("left", -10)
                            elif key == "lscore_p10":
                                game.adjust_team_score("left", 10)
                            elif key == "rscore_m10":
                                game.adjust_team_score("right", -10)
                            elif key == "rscore_p10":
                                game.adjust_team_score("right", 10)
                            elif key == "fm_timer":
                                if game.fm_timer <= 0:
                                    game.fm_timer = 20.0 if game.fm_player == 1 else 25.0
                                game.fm_running = not game.fm_running
                            break

                if not handled and game.screen_mode == "GAMEPLAY":
                    for r_idx, rect in row_rects:
                        if rect.collidepoint(pos):
                            game.toggle_reveal_row(r_idx)
                            break

            elif event.type == pygame.KEYDOWN:
                ctrl_held = bool(event.mod & pygame.KMOD_CTRL)
                if ctrl_held and event.key == pygame.K_o:
                    path = pick_open_file_dialog(game.last_file_path)
                    if path:
                        try:
                            game.load_from_file(path)
                        except Exception as exc:
                            game.feedback = f"Gagal buka file: {exc}"
                    continue
                if ctrl_held and event.key == pygame.K_s:
                    path = pick_save_file_dialog(game.last_file_path)
                    if path:
                        try:
                            game.save_to_file(path)
                        except Exception as exc:
                            game.feedback = f"Gagal simpan file: {exc}"
                    continue
                if event.key == pygame.K_F11:
                    fullscreen = not fullscreen
                    if fullscreen:
                        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    else:
                        screen = pygame.display.set_mode((1280, 820), pygame.RESIZABLE)
                elif event.key == pygame.K_F2:
                    game.toggle_editor()
                elif event.key == pygame.K_F3:
                    game.toggle_sfx_panel()
                elif event.key == pygame.K_F5 and game.screen_mode == "GAMEPLAY":
                    game.replay_row_animation()
                elif game.editor_open:
                    game.handle_editor_key(event)
                elif event.key == pygame.K_TAB:
                    order = ["OPENING", "GAMEPLAY", "FAST_MONEY"]
                    nxt = order[(order.index(game.screen_mode) + 1) % len(order)]
                    game.set_screen(nxt)
                elif event.key == pygame.K_RETURN:
                    game.submit_text(game.input_text)
                    game.input_text = ""
                elif event.key == pygame.K_BACKSPACE:
                    game.input_text = game.input_text[:-1]
                elif not game.input_text:
                    if event.key == pygame.K_m:
                        game.audio.muted = not game.audio.muted
                    elif game.screen_mode == "GAMEPLAY":
                        if pygame.K_1 <= event.key <= pygame.K_8:
                            game.toggle_reveal_row(event.key - pygame.K_1)
                        elif event.key == pygame.K_x:
                            game.add_strike(game.active_team)
                        elif event.key == pygame.K_SPACE:
                            game.active_team = "right" if game.active_team == "left" else "left"
                        elif event.key == pygame.K_a:
                            game.reveal_all()
                        elif event.key == pygame.K_l:
                            game.award_bank("left")
                        elif event.key == pygame.K_r:
                            game.award_bank("right")
                        elif event.key == pygame.K_n:
                            game.load_question(game.q_idx + 1, game.round_num + 1)
                        elif event.key == pygame.K_c:
                            game.left_strikes = 0
                            game.right_strikes = 0
                            game.left_strike_at = 0.0
                            game.right_strike_at = 0.0
                    elif game.screen_mode == "FAST_MONEY" and event.key == pygame.K_t:
                        if game.fm_timer <= 0:
                            game.fm_timer = 20.0 if game.fm_player == 1 else 25.0
                        game.fm_running = not game.fm_running
                if (
                    not game.editor_open
                    and event.unicode
                    and event.unicode.isprintable()
                    and event.key not in (pygame.K_TAB, pygame.K_RETURN)
                ):
                    if not (not game.input_text and event.unicode in (" ",)):
                        if not (
                            not game.input_text
                            and game.screen_mode == "GAMEPLAY"
                            and event.unicode in "12345678"
                        ):
                            game.input_text += event.unicode

        # -------------------------------------------------------------------
        # Gambar Papan LED (3 Versi: v1 Klasik, v2 Oval Perak, v3 Merah-Biru)
        # -------------------------------------------------------------------
        if game.screen_mode == "OPENING":
            l_str, c_str, r_str = "    ", "    ", "    "
        elif game.screen_mode == "FAST_MONEY":
            l_str = f"{max(0, min(9999, math.ceil(game.fm_timer))):>4}"
            c_str = f"{min(9999, game.fm_total):04}"
            r_str = f"{min(9999, max(game.left_score, game.right_score)):>4}"
        else:
            l_str = f"{min(9999, game.left_score):>4}"
            c_str = f"{min(9999, game.round_bank):>4}"
            r_str = f"{min(9999, game.right_score):>4}"

        urgent = game.screen_mode == "FAST_MONEY" and 0 < game.fm_timer <= 5 and int(now * 4.5) % 2 == 0
        l_name = game.left_name[:15]
        r_name = game.right_name[:15]

        def draw_h_grad(surf, rect_t, c_stops):
            rx, ry, rw, rh = rect_t
            if rw <= 0 or rh <= 0:
                return
            strip = pygame.Surface((256, 1))
            for px in range(256):
                t = px / 255.0
                for si in range(len(c_stops) - 1):
                    t0, c0 = c_stops[si]
                    t1, c1 = c_stops[si + 1]
                    if t <= t1:
                        u = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                        col = (
                            int(c0[0] + (c1[0] - c0[0]) * u),
                            int(c0[1] + (c1[1] - c0[1]) * u),
                            int(c0[2] + (c1[2] - c0[2]) * u),
                        )
                        strip.set_at((px, 0), col)
                        break
            surf.blit(pygame.transform.smoothscale(strip, (int(rw), int(rh))), (int(rx), int(ry)))

        def draw_framed_score_box(bx_f, by_f, bw_f, bh_f, s_text, border_col, radius_i, active_side=False, is_urg=False):
            br = pygame.Rect(int(bx_f), int(by_f), int(bw_f), int(bh_f))
            pygame.draw.rect(screen, (7, 7, 7), br, border_radius=radius_i)
            pygame.draw.rect(screen, led_on if active_side else border_col, br, width=2, border_radius=radius_i)
            pbx = bw_f * 0.08
            pby = bh_f * 0.14
            in_w = bw_f - pbx * 2
            in_h = bh_f - pby * 2
            spx = in_w / 4.0
            smw = spx * 0.86
            sx0 = bx_f + pbx + (spx - smw) / 2.0
            sy0 = by_f + pby
            for i in range(4):
                draw_char_module(
                    screen, sx0 + i * spx, sy0, smw, in_h, s_text[i],
                    led_flash if is_urg else led_on, led_off, led_hot, 1.0, game.font_mgr
                )

        if game.version == "v2":
            # Versi 2: Oval Perak (Studio Pink Wall + Metallic Segmented Oval)
            draw_h_grad(screen, (0, 0, w, board_area_h), [(0.0, (243, 78, 124)), (0.5, (232, 61, 110)), (1.0, (220, 51, 99))])
            deck_h = int(board_area_h * 0.055)
            pygame.draw.rect(screen, (235, 224, 219), (0, board_area_h - deck_h, w, deck_h))

            outer_w = w * 0.945
            outer_h = board_area_h * 0.90
            outer_x = (w - outer_w) / 2.0
            outer_y = board_area_h * 0.042
            outer_r = int(outer_h * 0.49)
            ring_t = min(w * 0.095, board_area_h * 0.145)

            outer_rect = pygame.Rect(int(outer_x), int(outer_y), int(outer_w), int(outer_h))
            pygame.draw.rect(screen, (72, 68, 65), outer_rect, border_radius=outer_r)
            pygame.draw.rect(screen, (250, 250, 252), outer_rect, width=max(2, int(board_area_h * 0.006)), border_radius=outer_r)

            inner_x = outer_x + ring_t
            inner_y = outer_y + ring_t * 0.88
            inner_w = outer_w - ring_t * 2
            inner_h = outer_h - ring_t * 1.76
            inner_r = int(inner_h * 0.48)
            inner_rect = pygame.Rect(int(inner_x), int(inner_y), int(inner_w), int(inner_h))
            pygame.draw.rect(screen, (176, 178, 172), inner_rect, border_radius=inner_r)
            pygame.draw.rect(screen, (255, 255, 255), inner_rect, width=max(3, int(board_area_h * 0.009)), border_radius=inner_r)

            max_bw = inner_w * 0.74
            max_bh = inner_h * 0.72
            pitch_y_ratio = 1.24
            cell_px = min(max_bw / BOARD_COLS, max_bh / (BOARD_ROWS * pitch_y_ratio))
            cell_py = cell_px * pitch_y_ratio
            mod_w = cell_px * 0.86
            mod_h = cell_py * 0.86
            mat_w = BOARD_COLS * cell_px
            mat_h = BOARD_ROWS * cell_py
            board_x = (w - mat_w) / 2.0
            board_y = inner_y + (inner_h * 0.90 - mat_h) / 2.0

            bpx = cell_px * 0.52
            bpy = cell_py * 0.38
            pygame.draw.rect(screen, (12, 12, 10), (int(board_x - bpx), int(board_y - bpy), int(mat_w + bpx * 2), int(mat_h + bpy * 2)), border_radius=4)

            sbox_w = min(outer_w * 0.145, ring_t * 1.48)
            sbox_h = sbox_w * 0.44
            top_bx = (w - sbox_w) / 2.0
            top_by = outer_y + ring_t * 0.48 - sbox_h * 0.5
            left_bx = outer_x + ring_t * 0.06
            right_bx = outer_x + outer_w - ring_t * 0.06 - sbox_w
            side_by = outer_y + outer_h / 2.0 - sbox_h / 2.0

            draw_framed_score_box(top_bx, top_by, sbox_w, sbox_h, c_str, (220, 220, 215), 3, False, False)
            draw_framed_score_box(left_bx, side_by, sbox_w, sbox_h, l_str, (220, 220, 215), 3, game.screen_mode == "GAMEPLAY" and game.active_team == "left", urgent)
            draw_framed_score_box(right_bx, side_by, sbox_w, sbox_h, r_str, (220, 220, 215), 3, game.screen_mode == "GAMEPLAY" and game.active_team == "right", False)
            if game.screen_mode != "OPENING":
                lc_s = ui_font_small.render(l_name, True, led_on if (game.screen_mode == "GAMEPLAY" and game.active_team == "left") else (255, 255, 255))
                rc_s = ui_font_small.render(r_name, True, led_on if (game.screen_mode == "GAMEPLAY" and game.active_team == "right") else (255, 255, 255))
                screen.blit(lc_s, (int(left_bx + (sbox_w - lc_s.get_width()) / 2), int(side_by + sbox_h + 5)))
                screen.blit(rc_s, (int(right_bx + (sbox_w - rc_s.get_width()) / 2), int(side_by + sbox_h + 5)))

        elif game.version == "v3":
            # Versi 3: Merah-Biru (Red-to-Blue Gradient Studio Board)
            draw_h_grad(screen, (0, 0, w, board_area_h), [
                (0.0, (217, 56, 50)),
                (0.28, (159, 35, 44)),
                (0.50, (43, 27, 50)),
                (0.72, (29, 76, 143)),
                (1.0, (43, 130, 218)),
            ])
            track_top = int(board_area_h * 0.045)
            track_r = int(min(w * 0.14, board_area_h * 0.24))
            pygame.draw.rect(screen, (6, 6, 8), (int(-track_r * 0.5 + w * 0.015), track_top, int(w + track_r - w * 0.03), int(board_area_h * 0.96)), border_radius=track_r)
            band_t = int(min(w * 0.036, board_area_h * 0.072))
            cav_rect = (int(-track_r * 0.5 + w * 0.015 + band_t), track_top + band_t, int(w + track_r - w * 0.03 - band_t * 2), int(board_area_h * 0.96 - band_t * 1.4))
            draw_h_grad(screen, (max(0, cav_rect[0]), cav_rect[1], min(w, cav_rect[2]), cav_rect[3]), [
                (0.0, (200, 52, 48)),
                (0.32, (125, 30, 43)),
                (0.50, (25, 20, 38)),
                (0.68, (23, 66, 125)),
                (1.0, (38, 120, 208)),
            ])
            for i in range(4):
                sy_sl = int(board_area_h * (0.815 + i * 0.036))
                pygame.draw.rect(screen, (12, 12, 18), (int(w * 0.08), sy_sl, int(w * 0.84), max(2, int(board_area_h * 0.012))))

            max_bw = w * 0.61
            max_bh = board_area_h * 0.53
            pitch_y_ratio = 1.24
            cell_px = min(max_bw / BOARD_COLS, max_bh / (BOARD_ROWS * pitch_y_ratio))
            cell_py = cell_px * pitch_y_ratio
            mod_w = cell_px * 0.86
            mod_h = cell_py * 0.86
            mat_w = BOARD_COLS * cell_px
            mat_h = BOARD_ROWS * cell_py
            board_x = (w - mat_w) / 2.0
            board_y = board_area_h * 0.51 - mat_h / 2.0

            bpx = cell_px * 0.55
            bpy = cell_py * 0.42
            bx_r = board_x - bpx
            by_r = board_y - bpy
            bw_r = mat_w + bpx * 2
            bh_r = mat_h + bpy * 2
            b_rect = pygame.Rect(int(bx_r), int(by_r), int(bw_r), int(bh_r))
            pygame.draw.rect(screen, (5, 5, 7), b_rect, border_radius=10)
            pygame.draw.rect(screen, (222, 232, 246), b_rect, width=2, border_radius=10)

            top_bw = min(w * 0.145, bw_r * 0.24)
            top_bh = top_bw * 0.56
            top_bx = (w - top_bw) / 2.0
            top_by = max(board_area_h * 0.028, by_r - top_bh - board_area_h * 0.02)

            side_space = bx_r - w * 0.025
            side_bw = min(w * 0.138, side_space * 0.86)
            side_bh = side_bw * 0.48
            left_bx = bx_r - (side_space - side_bw) / 2.0 - side_bw
            right_bx = bx_r + bw_r + (side_space - side_bw) / 2.0
            side_by = by_r + bh_r * 0.5 - side_bh / 2.0

            draw_framed_score_box(top_bx, top_by, top_bw, top_bh, c_str, (226, 236, 248), 7, False, False)
            draw_framed_score_box(left_bx, side_by, side_bw, side_bh, l_str, (226, 236, 248), 7, game.screen_mode == "GAMEPLAY" and game.active_team == "left", urgent)
            draw_framed_score_box(right_bx, side_by, side_bw, side_bh, r_str, (226, 236, 248), 7, game.screen_mode == "GAMEPLAY" and game.active_team == "right", False)
            if game.screen_mode != "OPENING":
                lc_s = ui_font_small.render(l_name, True, led_on if (game.screen_mode == "GAMEPLAY" and game.active_team == "left") else (255, 235, 235))
                rc_s = ui_font_small.render(r_name, True, led_on if (game.screen_mode == "GAMEPLAY" and game.active_team == "right") else (230, 242, 255))
                screen.blit(lc_s, (int(left_bx + (side_bw - lc_s.get_width()) / 2), int(side_by + side_bh + 6)))
                screen.blit(rc_s, (int(right_bx + (side_bw - rc_s.get_width()) / 2), int(side_by + side_bh + 6)))

        elif game.version == "v4":
            # Versi 4: Retro Blok (Opryland07 Vintage Charcoal Grid + Block Bars)
            screen.fill((25, 27, 24))
            max_bw = w * 0.90
            max_bh = board_area_h * 0.72
            pitch_y_ratio = 1.24
            cell_px = min(max_bw / BOARD_COLS, max_bh / (BOARD_ROWS * pitch_y_ratio))
            cell_py = cell_px * pitch_y_ratio
            mod_w = cell_px * 0.86
            mod_h = cell_py * 0.86
            mat_w = BOARD_COLS * cell_px
            mat_h = BOARD_ROWS * cell_py
            board_x = (w - mat_w) / 2.0
            board_y = board_area_h * 0.56 - mat_h / 2.0

            bpx = cell_px * 0.60
            bpy = cell_py * 0.40
            bx_r = board_x - bpx
            by_r = board_y - bpy
            bw_r = mat_w + bpx * 2
            bh_r = mat_h + bpy * 2
            pygame.draw.rect(screen, (32, 34, 30), (int(bx_r), int(by_r), int(bw_r), int(bh_r)))
            pygame.draw.rect(screen, (56, 59, 52), (int(bx_r), int(by_r), int(bw_r), int(bh_r)), width=2)

            top_bar_h = max(board_area_h * 0.115, by_r - board_area_h * 0.03)
            top_bar_y = max(board_area_h * 0.015, by_r - top_bar_h - 2)
            top_bar_w = bw_r * 0.62
            top_bar_x = (w - top_bar_w) / 2.0
            pygame.draw.rect(screen, (59, 61, 55), (int(top_bar_x), int(top_bar_y), int(top_bar_w), int(top_bar_h)))
            pygame.draw.rect(screen, (108, 111, 102), (int(top_bar_x), int(top_bar_y), int(top_bar_w), int(top_bar_h)), width=2)

            sbox_h = top_bar_h * 0.72
            sbox_w = min(top_bar_w * 0.25, sbox_h * 2.45)
            sbox_y = top_bar_y + (top_bar_h - sbox_h) / 2.0
            c_bx = (w - sbox_w) / 2.0
            l_bx = top_bar_x + top_bar_w * 0.05
            r_bx = top_bar_x + top_bar_w - top_bar_w * 0.05 - sbox_w

            draw_framed_score_box(l_bx, sbox_y, sbox_w, sbox_h, l_str, (106, 110, 100), 2, game.screen_mode == "GAMEPLAY" and game.active_team == "left", urgent)
            draw_framed_score_box(c_bx, sbox_y, sbox_w, sbox_h, c_str, (132, 136, 125), 2, False, False)
            draw_framed_score_box(r_bx, sbox_y, sbox_w, sbox_h, r_str, (106, 110, 100), 2, game.screen_mode == "GAMEPLAY" and game.active_team == "right", False)

            for r_g in range(BOARD_ROWS):
                for c_g in range(BOARD_COLS):
                    pygame.draw.rect(screen, (45, 48, 42), (int(board_x + c_g * cell_px), int(board_y + r_g * cell_py), int(mod_w), int(mod_h)), width=1)

            if game.screen_mode != "OPENING":
                lc_s = ui_font_small.render(l_name, True, led_on if (game.screen_mode == "GAMEPLAY" and game.active_team == "left") else (220, 224, 205))
                rc_s = ui_font_small.render(r_name, True, led_on if (game.screen_mode == "GAMEPLAY" and game.active_team == "right") else (220, 224, 205))
                screen.blit(lc_s, (int(l_bx + (sbox_w - lc_s.get_width()) / 2), int(by_r + bh_r + 5)))
                screen.blit(rc_s, (int(r_bx + (sbox_w - rc_s.get_width()) / 2), int(by_r + bh_r + 5)))

        elif game.version == "v5":
            # Versi 5: Biru Klasik (Classic Royal Blue Rectangular Board)
            draw_h_grad(screen, (0, 0, w, board_area_h), [(0.0, (0, 104, 240)), (0.5, (0, 95, 226)), (1.0, (0, 78, 196))])
            bev = max(4, int(board_area_h * 0.012))
            pygame.draw.line(screen, (71, 155, 255), (0, 0), (w, 0), bev)
            pygame.draw.line(screen, (71, 155, 255), (0, 0), (0, board_area_h), bev)
            pygame.draw.line(screen, (0, 50, 133), (0, board_area_h - 1), (w, board_area_h - 1), bev)
            pygame.draw.line(screen, (0, 50, 133), (w - 1, 0), (w - 1, board_area_h), bev)

            max_bw = w * 0.65
            max_bh = board_area_h * 0.64
            pitch_y_ratio = 1.24
            cell_px = min(max_bw / BOARD_COLS, max_bh / (BOARD_ROWS * pitch_y_ratio))
            cell_py = cell_px * pitch_y_ratio
            mod_w = cell_px * 0.86
            mod_h = cell_py * 0.86
            mat_w = BOARD_COLS * cell_px
            mat_h = BOARD_ROWS * cell_py
            board_x = (w - mat_w) / 2.0
            board_y = board_area_h * 0.525 - mat_h / 2.0

            bpx = cell_px * 0.42
            bpy = cell_py * 0.34
            bx_r = board_x - bpx
            by_r = board_y - bpy
            bw_r = mat_w + bpx * 2
            bh_r = mat_h + bpy * 2
            pygame.draw.rect(screen, (0, 0, 0), (int(bx_r), int(by_r), int(bw_r), int(bh_r)))
            pygame.draw.rect(screen, (0, 44, 120), (int(bx_r), int(by_r), int(bw_r), int(bh_r)), width=max(2, int(board_area_h * 0.006)))

            for r_g in range(BOARD_ROWS + 1):
                gy = int(board_y + r_g * cell_py - cell_py * 0.07)
                pygame.draw.line(screen, (27, 29, 25), (int(board_x - 2), gy), (int(board_x + mat_w + 2), gy), 1)
            for c_g in range(BOARD_COLS + 1):
                gx = int(board_x + c_g * cell_px - cell_px * 0.07)
                pygame.draw.line(screen, (27, 29, 25), (gx, int(board_y - 2)), (gx, int(board_y + mat_h + 2)), 1)

            side_space = bx_r - w * 0.018
            side_bw = min(w * 0.145, side_space * 0.88)
            side_bh = side_bw * 0.48
            left_bx = bx_r - (side_space - side_bw) / 2.0 - side_bw
            right_bx = bx_r + bw_r + (side_space - side_bw) / 2.0
            side_by = by_r + bh_r * 0.5 - side_bh / 2.0
            top_bw = side_bw * 1.04
            top_bh = min(side_bh * 1.05, max(28, by_r - board_area_h * 0.036))
            top_bx = (w - top_bw) / 2.0
            top_by = max(board_area_h * 0.018, (by_r - top_bh) / 2.0)

            draw_framed_score_box(top_bx, top_by, top_bw, top_bh, c_str, (0, 42, 116), 2, False, False)
            draw_framed_score_box(left_bx, side_by, side_bw, side_bh, l_str, (0, 42, 116), 2, game.screen_mode == "GAMEPLAY" and game.active_team == "left", urgent)
            draw_framed_score_box(right_bx, side_by, side_bw, side_bh, r_str, (0, 42, 116), 2, game.screen_mode == "GAMEPLAY" and game.active_team == "right", False)
            if game.screen_mode != "OPENING":
                lc_s = ui_font_small.render(l_name, True, led_on if (game.screen_mode == "GAMEPLAY" and game.active_team == "left") else (235, 244, 255))
                rc_s = ui_font_small.render(r_name, True, led_on if (game.screen_mode == "GAMEPLAY" and game.active_team == "right") else (235, 244, 255))
                screen.blit(lc_s, (int(left_bx + (side_bw - lc_s.get_width()) / 2), int(side_by + side_bh + 6)))
                screen.blit(rc_s, (int(right_bx + (side_bw - rc_s.get_width()) / 2), int(side_by + side_bh + 6)))

        else:
            # Versi 1: Klasik (Full-Black LED Bezel)
            screen.fill(led_bg)
            pad_x = w * 0.025
            pad_y = board_area_h * 0.04
            avail_w = w - pad_x * 2
            avail_h = board_area_h - pad_y * 2

            pitch_y_ratio = 1.26
            total_v_pitches = 1.28 + 0.34 + 1.0 + 0.36 + BOARD_ROWS
            cell_px = min(avail_w / TOP_TOTAL_COLS, avail_h / (total_v_pitches * pitch_y_ratio))
            cell_py = cell_px * pitch_y_ratio
            mod_w = cell_px * 0.86
            mod_h = cell_py * 0.86

            grid_w = TOP_TOTAL_COLS * cell_px
            origin_x = (w - grid_w) / 2.0
            origin_y = (board_area_h - total_v_pitches * cell_py) / 2.0

            score_y = origin_y
            score_h = mod_h * 1.18
            team_y = score_y + cell_py * (1.28 + 0.34)
            board_y = team_y + cell_py * (1.0 + 0.36)
            board_x = origin_x + BOARD_OFFSET_X * cell_px

            for i in range(4):
                draw_char_module(
                    screen, origin_x + i * cell_px, score_y, mod_w, score_h, l_str[i],
                    led_flash if urgent else led_on, led_off, led_hot, 1.0, game.font_mgr
                )

            c_px = cell_px * 1.18
            c_mw = mod_w * 1.18
            c_mh = score_h * 1.1
            c_start_x = origin_x + (grid_w - c_px * 4) / 2.0
            c_top_y = score_y - (c_mh - score_h) * 0.25
            for i in range(4):
                draw_char_module(screen, c_start_x + i * c_px, c_top_y, c_mw, c_mh, c_str[i], led_on, led_off, led_hot, 1.0, game.font_mgr)

            for i in range(4):
                draw_char_module(
                    screen, origin_x + (TOP_TOTAL_COLS - 4 + i) * cell_px, score_y, mod_w, score_h, r_str[i],
                    led_on, led_off, led_hot, 1.0, game.font_mgr
                )

            team_chars = [" "] * TOP_TOTAL_COLS
            for i, ch in enumerate(l_name):
                team_chars[i] = ch
            for i, ch in enumerate(r_name):
                team_chars[TOP_TOTAL_COLS - len(r_name) + i] = ch

            pulse = 0.88 + 0.12 * math.sin(now * 6.5) if game.screen_mode == "GAMEPLAY" else 1.0
            for c in range(TOP_TOTAL_COLS):
                is_active = game.screen_mode == "GAMEPLAY" and (
                    (game.active_team == "left" and c < len(l_name))
                    or (game.active_team == "right" and c >= TOP_TOTAL_COLS - len(r_name))
                )
                draw_char_module(
                    screen,
                    origin_x + c * cell_px,
                    team_y,
                    mod_w,
                    mod_h,
                    team_chars[c],
                    led_flash if is_active else led_on,
                    led_off,
                    led_hot,
                    pulse if is_active else 1.0,
                    game.font_mgr,
                )

        row_rects.clear()
        elapsed = max(0.0, now - game.screen_entered_at)

        if game.screen_mode == "OPENING":
            title_val = " ".join(str(game.theme.get("title", get_default_title(game.language))).upper().split()) or get_default_title(game.language)
            sub_val = str(game.theme.get("subtitle", "")).upper()
            anim_mode = str(game.theme.get("animation", "shimmer"))
            ttf_title_grid = game.font_mgr.get_title_grid(title_val, BOARD_COLS * MODULE_COLS, 6 * MODULE_ROWS)
            giant_rows = [2, 3, 4, 5, 6, 7] if ttf_title_grid is not None else get_giant_title_rows(title_val)
            giant_row_set = set(giant_rows)
            first_giant_row = giant_rows[0] if giant_rows else 2
            for r in range(BOARD_ROWS):
                my = board_y + r * cell_py
                for c in range(BOARD_COLS):
                    mx = board_x + c * cell_px
                    if r in giant_row_set:
                        row_order = max(0, r - first_giant_row)
                        row_el = max(0.0, elapsed - row_order * 0.12)
                        if row_el <= 0:
                            draw_char_module(screen, mx, my, mod_w, mod_h, " ", led_on, led_off, led_hot)
                            continue
                        sweep_c = min(BOARD_COLS + 4, row_el * 36.0) if anim_mode in ("sweep", "shimmer") else BOARD_COLS + 4
                        shimmer = anim_mode == "shimmer" and elapsed > 1.2 and abs(c - ((elapsed * 9) % (BOARD_COLS + 16) - 8)) < 1.8
                        if ttf_title_grid is not None:
                            draw_led_module(
                                screen, mx, my, mod_w, mod_h,
                                lambda dx, dy, cc=c, lr=r - 2, sc=sweep_c: cc <= sc and ttf_title_grid[lr * MODULE_ROWS + dy][cc * MODULE_COLS + dx],
                                led_flash if shimmer else led_on, led_off, led_hot
                            )
                        else:
                            draw_led_module(
                                screen, mx, my, mod_w, mod_h,
                                lambda dx, dy, cc=c, br=r, sc=sweep_c, tv=title_val: cc <= sc and is_giant_title_dot_lit(tv, cc, br, dx, dy),
                                led_flash if shimmer else led_on, led_off, led_hot
                            )
                    elif r == 8 and sub_val:
                        sub = sub_val[:BOARD_COLS]
                        pad_s = (BOARD_COLS - len(sub)) // 2
                        ch = sub[c - pad_s] if 0 <= c - pad_s < len(sub) else " "
                        draw_char_module(screen, mx, my, mod_w, mod_h, ch, led_on, led_off, led_hot, 1.0, game.font_mgr)
                    else:
                        draw_char_module(screen, mx, my, mod_w, mod_h, " ", led_on, led_off, led_hot)

        elif game.screen_mode == "GAMEPLAY":
            chars = [[" "] * BOARD_COLS for _ in range(BOARD_ROWS)]
            alphas = [[1.0] * BOARD_COLS for _ in range(BOARD_ROWS)]
            visible_count = min(8, len(game.round_answers))
            start_row = 0 if visible_count >= 8 else 1

            for i in range(visible_count):
                row = start_row + i
                ans = game.round_answers[i]
                chars[row][4] = str(i + 1)
                row_rects.append((i, pygame.Rect(int(board_x + 3 * cell_px), int(board_y + row * cell_py), int(23 * cell_px), int(cell_py))))
                if game.revealed[i]:
                    rev_el = max(0.0, now - game.reveal_times[i])
                    prog = min(1.0, rev_el / 0.38)
                    vis_cols = int(prog * 19)
                    txt = ans["text"].upper()[:16]
                    pts_s = f"{int(ans['points']):>2}"
                    for k in range(min(16, len(txt))):
                        if k <= vis_cols:
                            chars[row][6 + k] = txt[k]
                    if prog >= 0.85:
                        chars[row][23] = pts_s[0]
                        chars[row][24] = pts_s[1]
                elif game.version == "v4":
                    for k in range(16):
                        chars[row][6 + k] = "▓"
                        alphas[row][6 + k] = 0.56
                    chars[row][23] = "▓"
                    chars[row][24] = "▓"
                    alphas[row][23] = 0.56
                    alphas[row][24] = 0.56
                else:
                    for k in range(13):
                        chars[row][6 + k] = "-"
                        alphas[row][6 + k] = 0.28
                    chars[row][23] = "-"
                    chars[row][24] = "-"
                    alphas[row][23] = 0.28
                    alphas[row][24] = 0.28

            subtotal_row = min(9, visible_count + 2)
            total_word = get_total_label(game.language)
            for i, ch in enumerate(total_word):
                chars[subtotal_row][20 - len(total_word) + i] = ch
            bank_s = f"{min(9999, game.round_bank):>4}"
            for i in range(4):
                chars[subtotal_row][21 + i] = bank_s[i]

            def x_rows(strikes: int) -> List[int]:
                if strikes <= 0:
                    return []
                if strikes == 1:
                    return [3]
                if strikes == 2:
                    return [1, 5]
                return [1, 4, 7]

            lx_starts = x_rows(game.left_strikes)
            rx_starts = x_rows(game.right_strikes)
            left_strike_el = max(0.0, now - max(game.left_strike_at, game.screen_entered_at))
            right_strike_el = max(0.0, now - max(game.right_strike_at, game.screen_entered_at))

            # Animasi baris 1-10 untuk papan jawaban; strike X dari bawah ke atas (baris 10 hingga baris 2)
            for r in range(BOARD_ROWS):
                my = board_y + r * cell_py
                row_delay = r * 0.11
                row_el = max(0.0, elapsed - row_delay)
                is_row_loading = 0 < row_el < 0.28
                lx_row_el = get_strike_row_elapsed(r, lx_starts, left_strike_el, 0.09)
                rx_row_el = get_strike_row_elapsed(r, rx_starts, right_strike_el, 0.09)

                for c in range(BOARD_COLS):
                    mx = board_x + c * cell_px
                    left_xr = next((xr for xr in lx_starts if xr <= r < xr + 3), None) if c <= 2 else None
                    if left_xr is not None:
                        if lx_row_el <= 0:
                            draw_char_module(screen, mx, my, mod_w, mod_h, " ", led_on, led_off, led_hot)
                        else:
                            draw_led_module(
                                screen, mx, my, mod_w, mod_h,
                                lambda dx, dy, cc=c, rr=r - left_xr: is_big_x_dot_lit(cc, rr, dx, dy),
                                led_flash if lx_row_el < 0.22 else led_on, led_off, led_hot
                            )
                        continue

                    right_xr = next((xr for xr in rx_starts if xr <= r < xr + 3), None) if c >= 26 else None
                    if right_xr is not None:
                        if rx_row_el <= 0:
                            draw_char_module(screen, mx, my, mod_w, mod_h, " ", led_on, led_off, led_hot)
                        else:
                            draw_led_module(
                                screen, mx, my, mod_w, mod_h,
                                lambda dx, dy, cc=c - 26, rr=r - right_xr: is_big_x_dot_lit(cc, rr, dx, dy),
                                led_flash if rx_row_el < 0.22 else led_on, led_off, led_hot
                            )
                        continue

                    if row_el <= 0:
                        draw_char_module(screen, mx, my, mod_w, mod_h, " ", led_on, led_off, led_hot)
                        continue

                    draw_char_module(
                        screen, mx, my, mod_w, mod_h, chars[r][c],
                        led_flash if is_row_loading else led_on, led_off, led_hot, alphas[r][c], game.font_mgr
                    )

        else:
            # FAST MONEY
            chars = [[" "] * BOARD_COLS for _ in range(BOARD_ROWS)]
            for i in range(5):
                row = 2 + i
                le, re_slot = game.fm_left[i], game.fm_right[i]
                if le.revealed_text and le.text:
                    for k, ch in enumerate(le.text[:11]):
                        chars[row][k] = ch
                else:
                    for k in range(11):
                        chars[row][k] = "="
                if le.revealed_score:
                    sc = f"{min(99, le.points):>2}"
                    chars[row][12], chars[row][13] = sc[0], sc[1]
                else:
                    chars[row][12] = chars[row][13] = "░"
                if re_slot.revealed_score:
                    sc = f"{min(99, re_slot.points):>2}"
                    chars[row][15], chars[row][16] = sc[0], sc[1]
                else:
                    chars[row][15] = chars[row][16] = "░"
                if re_slot.revealed_text and re_slot.text:
                    txt = re_slot.text[:11]
                    pad = 11 - len(txt)
                    for k, ch in enumerate(txt):
                        chars[row][18 + pad + k] = ch
                else:
                    for k in range(11):
                        chars[row][18 + k] = "="
            total_word = get_total_label(game.language)
            for i, ch in enumerate(total_word):
                chars[9][11 - len(total_word) + i] = ch
            tot_s = f"{min(9999, game.fm_total):>4}"
            for i in range(4):
                chars[9][13 + i] = tot_s[i]

            for r in range(BOARD_ROWS):
                my = board_y + r * cell_py
                for c in range(BOARD_COLS):
                    draw_char_module(screen, board_x + c * cell_px, my, mod_w, mod_h, chars[r][c], led_on, led_off, led_hot, 1.0, game.font_mgr)

        # -------------------------------------------------------------------
        # Panel Kontrol Host Bawah (Normal vs Editor vs SFX & Font)
        # -------------------------------------------------------------------
        pygame.draw.rect(screen, (11, 11, 9), (0, board_area_h, w, h - board_area_h))
        pygame.draw.line(screen, (38, 38, 28), (0, board_area_h), (w, board_area_h), 1)

        action_rects.clear()
        field_rects.clear()
        bx = 20
        by = board_area_h + 10

        def draw_btn(key: str, label: str, x_pos: int, y_pos: int, active: bool = False, accent: bool = False, bh: int = 26) -> int:
            surf = ui_font_small.render(label, True, (0, 0, 0) if (active or accent) else (225, 225, 210))
            bw = surf.get_width() + 18
            rect = pygame.Rect(x_pos, y_pos, bw, bh)
            bg = led_on if (active or accent) else (22, 22, 17)
            pygame.draw.rect(screen, bg, rect, border_radius=4)
            pygame.draw.rect(screen, (64, 64, 46), rect, 1, border_radius=4)
            screen.blit(surf, (x_pos + 9, y_pos + (bh - surf.get_height()) // 2))
            action_rects.append((key, rect))
            return x_pos + bw + 6

        def draw_field(fkey: str, text: str, x_pos: int, y_pos: int, fw: int, fh: int = 26, placeholder: str = "", text_col: Tuple[int, int, int] = (242, 242, 232)) -> None:
            rect = pygame.Rect(x_pos, y_pos, fw, fh)
            focused = game.focused_field == fkey
            pygame.draw.rect(screen, (18, 18, 14) if focused else (13, 13, 10), rect, border_radius=4)
            pygame.draw.rect(screen, led_on if focused else (46, 46, 36), rect, 1, border_radius=4)
            disp = text if text else placeholder
            col = text_col if text else (105, 105, 90)
            if focused and int(now * 2.5) % 2 == 0:
                disp = f"{disp}|"
            clip_prev = screen.get_clip()
            screen.set_clip(rect.inflate(-8, -4))
            surf = ui_font_small.render(disp, True, col)
            screen.blit(surf, (x_pos + 7, y_pos + (fh - surf.get_height()) // 2))
            screen.set_clip(clip_prev)
            field_rects.append((fkey, rect))

        # Baris 1 Toolbar Utama: Layar + Editor + SFX/Font + Open/Save File
        bx = draw_btn("tab_opening", "Opening", bx, by, active=(game.screen_mode == "OPENING" and not game.editor_open and not game.sfx_panel_open))
        bx = draw_btn("tab_gameplay", "Gameplay", bx, by, active=(game.screen_mode == "GAMEPLAY" and not game.editor_open and not game.sfx_panel_open))
        bx = draw_btn("tab_fm", "Fast Money", bx, by, active=(game.screen_mode == "FAST_MONEY" and not game.editor_open and not game.sfx_panel_open))
        bx += 6
        bx = draw_btn("toggle_editor", "Editor Jawaban & Skor (F2)", bx, by, active=game.editor_open)
        bx = draw_btn("toggle_sfx", "SFX & Font (F3)", bx, by, active=game.sfx_panel_open)
        bx += 6
        bx = draw_btn("open_file", "Open File (Ctrl+O)", bx, by)
        bx = draw_btn("save_file", "Save File (Ctrl+S)", bx, by)
        bx += 6
        bx = draw_btn("cycle_lang", f"Bahasa: {game.language.upper()}", bx, by)
        bx = draw_btn("cycle_ver", f"Versi: {game.version.upper()}", bx, by)

        if game.sfx_panel_open:
            # ---------------------------------------------------------------
            # TAMPILAN PENGATURAN SOUND EFFECT & FONT (familiada.ttf)
            # ---------------------------------------------------------------
            ed_y = by + 34
            left_col_w = min(400, int(w * 0.34))
            right_col_x = 20 + left_col_w + 18
            right_col_w = max(420, w - right_col_x - 20)

            screen.blit(ui_font_bold.render(f"FONT LED: {game.font_mgr.font_name}", True, led_on), (20, ed_y))
            fy = ed_y + 24
            fx = draw_btn("font_mode_ttf_dots", "familiada.ttf Dot", 20, fy, active=(game.font_mgr.font_mode == "ttf_dots"))
            fx = draw_btn("font_mode_ttf_smooth", "familiada.ttf Halus", fx, fy, active=(game.font_mgr.font_mode == "ttf_smooth"))
            draw_btn("font_mode_bitmap", "Bitmap 5x7", fx, fy, active=(game.font_mgr.font_mode == "bitmap"))

            fy += 32
            fx = draw_btn("font_pick", "Pilih File .ttf/.otf", 20, fy)
            draw_btn("font_reset", "Pakai familiada.ttf", fx, fy)

            fy += 36
            screen.blit(ui_font_bold.render("GAYA SOUND EFFECT", True, led_on), (20, fy))
            fy += 24
            px = 20
            for pid, plabel in SOUND_PRESETS:
                px = draw_btn(f"sfx_preset_{pid}", plabel, px, fy, active=(game.audio.preset == pid))

            fy += 32
            screen.blit(ui_font_bold.render("BAHASA & BAHASA DAERAH", True, led_on), (20, fy))
            fy += 22
            lx = 20
            max_lx = 20 + left_col_w
            for lcode, llabel, _ltitle, _lword, _lscore, _lpts in BOARD_LANGUAGES:
                est_w = ui_font_small.size(llabel)[0] + 24
                if lx > 20 and lx + est_w > max_lx:
                    lx = 20
                    fy += 27
                lx = draw_btn(f"lang_{lcode}", llabel, lx, fy, active=(game.language == lcode), bh=23)

            fy += 28
            screen.blit(ui_font_small.render(game.feedback[:56], True, led_on), (20, fy))

            screen.blit(ui_font_bold.render("SLOT SOUND EFFECT (TES / GANTI .WAV .OGG .MP3)", True, led_on), (right_col_x, ed_y))
            sy0 = ed_y + 24
            col_w = (right_col_w - 14) // 2
            for idx, (skey, slabel) in enumerate(SFX_SLOTS):
                col_i = idx // 5
                row_i = idx % 5
                sx = right_col_x + col_i * (col_w + 14)
                sy = sy0 + row_i * 31
                is_custom = skey in game.audio.custom_sounds
                tag = os.path.basename(game.audio.custom_paths[skey])[:11] if is_custom else game.audio.preset
                screen.blit(ui_font_small.render(f"{slabel} ({tag})", True, led_on if is_custom else (210, 210, 195)), (sx, sy + 5))
                bx_s = sx + max(185, col_w - 122)
                bx_s = draw_btn(f"sfx_test_{skey}", "Tes", bx_s, sy, bh=24)
                bx_s = draw_btn(f"sfx_pick_{skey}", "Ganti", bx_s, sy, active=is_custom, bh=24)
                if is_custom:
                    draw_btn(f"sfx_reset_{skey}", "X", bx_s, sy, bh=24)

        elif game.editor_open:
            # ---------------------------------------------------------------
            # TAMPILAN EDITOR JAWABAN, PERTANYAAN & SKOR TIM
            # ---------------------------------------------------------------
            ed_y = by + 34
            left_col_w = min(350, int(w * 0.29))
            right_col_x = 20 + left_col_w + 18
            right_col_w = max(420, w - right_col_x - 20)

            # Kolom Kiri: Tim, Nama, Skor, Ronde & Multiplier
            screen.blit(ui_font_bold.render("TIM, NAMA & SKOR", True, led_on), (20, ed_y))
            draw_btn("swap_teams", "Tukar Nama", 195, ed_y - 3, bh=22)
            sy = ed_y + 22
            screen.blit(ui_font_small.render("Tim Kiri:", True, (170, 170, 150)), (20, sy + 5))
            draw_field("left_name", game.left_name, 98, sy, 122, 25, "TIM KIRI", led_on)
            draw_field("left_score", str(game.left_score), 226, sy, 56, 25, "0", led_on)
            nx = draw_btn("lscore_m10", "-10", 288, sy, bh=25)
            draw_btn("lscore_p10", "+10", nx, sy, bh=25)

            sy += 32
            screen.blit(ui_font_small.render("Tim Kanan:", True, (170, 170, 150)), (20, sy + 5))
            draw_field("right_name", game.right_name, 98, sy, 122, 25, "TIM KANAN", led_on)
            draw_field("right_score", str(game.right_score), 226, sy, 56, 25, "0", led_on)
            nx = draw_btn("rscore_m10", "-10", 288, sy, bh=25)
            draw_btn("rscore_p10", "+10", nx, sy, bh=25)

            sy += 34
            bx_t = draw_btn("mult_cycle", f"Poin: {game.multiplier}x", 20, sy)
            bx_t = draw_btn("switch_team", f"Giliran: {'Kiri' if game.active_team == 'left' else 'Kanan'}", bx_t, sy)
            draw_btn("clear_strikes", "Hapus X", bx_t, sy)

            sy += 32
            bx_q = draw_btn("prev_q", "< Soal", 20, sy)
            bx_q = draw_btn("next_q", "Soal >", bx_q, sy)
            draw_btn("new_q", "+ Soal Baru", bx_q, sy)

            sy += 34
            screen.blit(ui_font_small.render(game.feedback[:56], True, led_on), (20, sy))

            # Kolom Kanan: Pertanyaan & 1-8 Baris Jawaban (Teks + Skor)
            q_label = f"SOAL #{game.q_idx + 1}/{len(game.questions)} — PERTANYAAN & JAWABAN:"
            screen.blit(ui_font_bold.render(q_label, True, led_on), (right_col_x, ed_y))
            draw_field("question", game.current_question["question"], right_col_x, ed_y + 22, right_col_w, 26, "Tulis pertanyaan...")

            ans_y0 = ed_y + 54
            half_w = (right_col_w - 14) // 2
            for idx, ans in enumerate(game.round_answers[:8]):
                col_i = idx // 4
                row_i = idx % 4
                ax = right_col_x + col_i * (half_w + 14)
                ay = ans_y0 + row_i * 31
                rev_mark = "Buka" if game.revealed[idx] else "Tutup"
                nx = draw_btn(f"rev_row_{idx}", f"{idx + 1}:{rev_mark}", ax, ay, active=game.revealed[idx], bh=25)
                text_w = max(110, half_w - (nx - ax) - 86)
                draw_field(f"ans_text_{idx}", ans["text"], nx, ay, text_w, 25, "JAWABAN", (245, 245, 235))
                px = nx + text_w + 5
                draw_field(f"ans_pts_{idx}", str(ans["points"]), px, ay, 44, 25, "0", led_on)
                draw_btn(f"del_row_{idx}", "X", px + 49, ay, bh=25)

            if len(game.round_answers) < 8:
                draw_btn("add_row", "+ Tambah Baris Jawaban", right_col_x, ans_y0 + 4 * 31 + 2, bh=25)

        else:
            # ---------------------------------------------------------------
            # TAMPILAN KONTROL GAMEPLAY / OPENING / FAST MONEY
            # ---------------------------------------------------------------
            ay = by + 34
            ax = 20
            if game.screen_mode == "GAMEPLAY":
                ax = draw_btn("replay_rows", "Animasi Baris 1-10", ax, ay)
                ax = draw_btn("strike", "Salah (X)", ax, ay)
                ax = draw_btn("switch_team", "Ganti Tim", ax, ay)
                ax = draw_btn("award_left", f"+{game.round_bank} Kiri", ax, ay)
                ax = draw_btn("award_right", f"+{game.round_bank} Kanan", ax, ay)
                ax = draw_btn("reveal_all", "Buka Semua", ax, ay)
                ax = draw_btn("next_q", "Soal Berikutnya", ax, ay)
            elif game.screen_mode == "FAST_MONEY":
                ax = draw_btn("fm_timer", "Jeda Timer" if game.fm_running else "Mulai Timer", ax, ay, accent=not game.fm_running)

            q_y = ay + 34
            if game.screen_mode == "GAMEPLAY":
                q_text = f"Ronde {game.round_num} ({game.multiplier}x) — {game.current_question['question']}"
            elif game.screen_mode == "FAST_MONEY":
                q_text = f"Fast Money P{game.fm_player} Soal {game.fm_row + 1}: {game.fast_money_sets[game.fm_set_idx]['questions'][game.fm_row]['question']}"
            else:
                q_text = f"Tim Kiri: {game.left_name} ({game.left_score})  vs  Tim Kanan: {game.right_name} ({game.right_score})"

            screen.blit(ui_font_bold.render(q_text[:115], True, (242, 242, 232)), (20, q_y))

            inp_y = q_y + 26
            inp_rect = pygame.Rect(20, inp_y, min(540, w - 40), 30)
            pygame.draw.rect(screen, (16, 16, 12), inp_rect, border_radius=4)
            pygame.draw.rect(screen, (95, 95, 44), inp_rect, 1, border_radius=4)
            prompt = game.input_text if game.input_text else "Ketik jawaban lalu tekan Enter..."
            prompt_col = (245, 245, 235) if game.input_text else (115, 115, 98)
            screen.blit(ui_font.render(prompt, True, prompt_col), (30, inp_y + 6))

            screen.blit(ui_font_small.render(game.feedback, True, led_on), (20, inp_y + 38))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
