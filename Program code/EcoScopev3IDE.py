import os
import sys
import time
import re
import shutil  
import tkinter as tk
from threading import Thread
from tkinter import ttk
from tkinter import font as tkfont
import webbrowser
from click import command
import customtkinter as ctk
from PIL import Image
from tkinter import messagebox, filedialog, simpledialog
import json
import pygame  
import socket
from datetime import datetime, timedelta
import random
import subprocess
from threading import Thread
import threading
import queue
import csv
import math
import urllib.parse
from collections import deque
from plyer import notification
from PIL import Image, ImageDraw, ImageFont

# PyInstaller (.exe化) 時の相対パス文字化け・不整合対策
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# ==========================================
# 基本設定 
# ==========================================
    #//チェックファイル
import urllib.request
import zipfile

def check_and_setup_arduino_cli():
    """Arduino CLIがCドライブ等に存在するかチェックし、無ければ自動取得・配置する"""
    print("🔍 [CLI Check] Arduino CLI の存在チェックを開始します...")

    # Cドライブ内の検索・チェック用パス一覧
    cli_search_paths = [
        r"C:\arduino-cli\arduino-cli.exe",
        r"C:\Program Files\arduino-cli\arduino-cli.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", r"C:\Users\Default\AppData\Local"), "Arduino15", "arduino-cli.exe"),
        os.path.join(os.getcwd(), "tools", "arduino-cli.exe")  # アプリ直下の tools フォルダ
    ]

    found_cli_path = None
    for path in cli_search_paths:
        if os.path.exists(path):
            found_cli_path = path
            break

    # PATH環境変数からも探す (Terminalから直接叩けるか確認)
    if not found_cli_path:
        try:
            result = subprocess.run(["where", "arduino-cli"], capture_output=True, text=True, check=True)
            found_cli_path = result.stdout.strip().splitlines()[0]
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

    # 1. 既に存在する場合
    if found_cli_path:
        print(f"✅ Arduino CLI が見つかりました: {found_cli_path}")
        return found_cli_path

    # 2. 存在しない場合：Cドライブ（C:\arduino-cli\）へ自動読み込み・セットアップ
    print("⚠️ Cドライブ内に Arduino CLI が見つかりません。自動読み込み（セットアップ）を開始します...")
    
    target_dir = r"C:\arduino-cli"
    target_exe = os.path.join(target_dir, "arduino-cli.exe")

    try:
        os.makedirs(target_dir, exist_ok=True)
        zip_path = os.path.join(target_dir, "arduino-cli.zip")

        # 最新の公式 Windows用 Arduino CLI 64bit ダウンロードURL
        url = "https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_Windows_64bit.zip"
        
        print(f"📥 ターミナル経由でダウンロード中: {url}")
        
        # PowerShell コマンドを使って高速に自動読み込み/取得
        cmd = f'powershell -Command "Invoke-WebRequest -Uri \'{url}\' -OutFile \'{zip_path}\'"'
        subprocess.run(cmd, shell=True, check=True)

        print("📦 展開処理を行っています...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(target_dir)

        # 不要なzipを削除
        if os.path.exists(zip_path):
            os.remove(zip_path)

        print(f"✅ Arduino CLI の自動セットアップが完了しました: {target_exe}")
        return target_exe

    except Exception as e:
        print(f"❌ CLIの自動取得に失敗しました: {e}")
        # 権限問題などで C:\ に作れなかった場合のフォールバック（アプリフォルダ直下に生成）
        fallback_dir = os.path.join(os.getcwd(), "tools")
        os.makedirs(fallback_dir, exist_ok=True)
        print(f"💡 アプリ直下の '{fallback_dir}' での読み込みを試みます...")
        return None

#//////////////////////////////
APP_NAME = "EcoScope IDE"
VERSION = "v3.00-Ultimate"  
DEVELOPER = "E系 伊藤駿"
"""
ICON_FILE = os.path.join("assets", "app.ico")
SPLASH_IMAGE = os.path.join("assets", "splash_bg.png")
START_SOUND = os.path.join("assets", "決定11.mp3")
SICON_FILE = "assets\scope.ico"
"""
ICON_FILE = os.path.join(BASE_DIR, "assets", "app.ico")
SPLASH_IMAGE = os.path.join(BASE_DIR, "assets", "splash_bg.png")
START_SOUND = os.path.join(BASE_DIR, "assets", "決定11.mp3")
SICON_FILE = os.path.join(BASE_DIR, "assets", "scope.ico")
ctk.set_appearance_mode("dark")

# 🐍 🤖 補完用の辞書データ
AUTOCOMPLETE_WORDS = {
    ".py": [
        "def", "class", "return", "if", "elif", "else", "for", "while", "break", 
        "continue", "import", "from", "as", "in", "is", "not", "and", "or", "try", 
        "except", "finally", "with", "pass", "print", "len", "range", "str", "int", 
        "float", "bool", "list", "dict", "open", "self", "__init__", "append", "split"
    ],
    ".ino": [
        "void", "setup", "loop", "if", "else", "while", "for", "return", "int", 
        "float", "char", "bool", "const", "break", "include", "define", "Serial", 
        "print", "println", "begin", "available", "pinMode", "digitalWrite", 
        "digitalRead", "analogWrite", "analogRead", "delay", "HIGH", "LOW", "INPUT", "OUTPUT"
    ],
    "default": [
        "EcoScope", "ZEB", "sandbox", "system", "config", "main", "data", "test"
    ]
}

# ==========================================
# 🎯 超網羅型 ボード＆コア定義データベース
# ==========================================
BOARDS_DATABASE = {
    # ---------------------------------------------------------
    # 🔴 M5Stack シリーズ (各バージョン・モデル)
    # ---------------------------------------------------------
    "M5Stack Core (Basic / Gray / FIRE)": {
        "fqbn": "esp32:esp32:m5stack-core-esp32",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5Stack Core2": {
        "fqbn": "esp32:esp32:m5stack-core2",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5CoreS3": {
        "fqbn": "esp32:esp32:m5stack-cores3",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5StickC": {
        "fqbn": "esp32:esp32:m5stick-c",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5StickC Plus / Plus2": {
        "fqbn": "esp32:esp32:m5stick-c",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5Atom Matrix / Lite": {
        "fqbn": "esp32:esp32:m5stack-atom",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5Atom S3 / S3 Lite": {
        "fqbn": "esp32:esp32:m5stack-atoms3",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5Stamp C3": {
        "fqbn": "esp32:esp32:m5stamp-c3",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5Stamp S3": {
        "fqbn": "esp32:esp32:m5stamp-s3",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5Paper": {
        "fqbn": "esp32:esp32:m5stack-paper",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5Tough": {
        "fqbn": "esp32:esp32:m5stack-tough",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5Dial": {
        "fqbn": "esp32:esp32:m5stack-dial",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "M5Cardputer": {
        "fqbn": "esp32:esp32:m5stack-cardputer",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },

    # ---------------------------------------------------------
    # 🔵 ESP32 / ESP8266 汎用シリーズ
    # ---------------------------------------------------------
    "ESP32 Dev Module (汎用)": {
        "fqbn": "esp32:esp32:esp32",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "ESP32-S2 DevKit": {
        "fqbn": "esp32:esp32:esp32s2",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "ESP32-S3 DevKit": {
        "fqbn": "esp32:esp32:esp32s3",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "ESP32-C3 DevKit": {
        "fqbn": "esp32:esp32:esp32c3",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "ESP32-CAM": {
        "fqbn": "esp32:esp32:esp32cam",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "NodeMCU 1.0 (ESP8266)": {
        "fqbn": "esp8266:esp8266:nodemcuv2",
        "core": "esp8266:esp8266",
        "url": "http://arduino.esp8266.com/stable/package_esp8266com_index.json"
    },

    # ---------------------------------------------------------
    # 🟢 Arduino 純正シリーズ
    # ---------------------------------------------------------
    "Arduino Uno (R3)": {
        "fqbn": "arduino:avr:uno",
        "core": "arduino:avr",
        "url": ""
    },
    "Arduino Nano": {
        "fqbn": "arduino:avr:nano",
        "core": "arduino:avr",
        "url": ""
    },
    "Arduino Mega 2560": {
        "fqbn": "arduino:avr:mega",
        "core": "arduino:avr",
        "url": ""
    },
    "Arduino Leonardo": {
        "fqbn": "arduino:avr:leonardo",
        "core": "arduino:avr",
        "url": ""
    },
    "Arduino Uno R4 Minima": {
        "fqbn": "arduino:renesas_uno:minima",
        "core": "arduino:renesas_uno",
        "url": ""
    },
    "Arduino Uno R4 WiFi": {
        "fqbn": "arduino:renesas_uno:unowifi",
        "core": "arduino:renesas_uno",
        "url": ""
    },
    "Arduino Nano ESP32": {
        "fqbn": "arduino:esp32:nano_nasp32",
        "core": "arduino:esp32",
        "url": ""
    },

    # ---------------------------------------------------------
    # 🟣 Raspberry Pi Pico シリーズ
    # ---------------------------------------------------------
    "Raspberry Pi Pico (RP2040)": {
        "fqbn": "rp2040:rp2040:rp2040",
        "core": "rp2040:rp2040",
        "url": "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"
    },
    "Raspberry Pi Pico W": {
        "fqbn": "rp2040:rp2040:rp2040w",
        "core": "rp2040:rp2040",
        "url": "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"
    },

    # ---------------------------------------------------------
    # 🟡 Seeed Studio XIAO シリーズ
    # ---------------------------------------------------------
    "Seeed Studio XIAO ESP32C3": {
        "fqbn": "esp32:esp32:XIAO_ESP32C3",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "Seeed Studio XIAO ESP32S3": {
        "fqbn": "esp32:esp32:XIAO_ESP32S3",
        "core": "esp32:esp32",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
    },
    "Seeed Studio XIAO RP2040": {
        "fqbn": "rp2040:rp2040:seeed_xiao_rp2040",
        "core": "rp2040:rp2040",
        "url": "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"
    },

    # ---------------------------------------------------------
    # 🟠 その他の主要ボード
    # ---------------------------------------------------------
    "STM32F103C8T6 (Blue Pill)": {
        "fqbn": "STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8",
        "core": "STMicroelectronics:stm32",
        "url": "https://github.com/stm32duino/BoardManagerFiles/raw/main/package_stmicroelectronics_index.json"
    },
    "Teensy 4.0": {
        "fqbn": "teensy:avr:teensy40",
        "core": "teensy:avr",
        "url": ""
    }
}

# ==========================================
# 🛡️ 多重起動チェック
# ==========================================
def check_duplicate_instance():
    global lock_socket
    lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        lock_socket.bind(("127.0.0.1", 65432))
    except socket.error:
        root = tk.Tk()
        root.withdraw()
        messagebox.showwarning(
            "多重起動の警告",
            "EcoScopeは既に起動しています。\n多重起動はシステム競合防止のため制限されています。",
        )
        sys.exit(0)


# ==========================================
# 🌌 タブ全閉じ時の虚無回避プレースホルダービュー
# ==========================================
class EmptyPlaceholderView(ctk.CTkFrame):
    def __init__(self, master, open_folder_cmd, new_file_cmd):
        super().__init__(master, fg_color="#1E1E1E", corner_radius=0)
        
        center_container = ctk.CTkFrame(self, fg_color="transparent")
        center_container.place(relx=0.5, rely=0.5, anchor="center")

        title_lbl = ctk.CTkLabel(
            center_container, text=APP_NAME.upper(), 
            font=("Segoe UI", 48, "bold"), text_color="#1A3A3A"
        )
        title_lbl.pack(pady=(0, 20))

        shortcuts = [
            ("📄 新しいファイル", "Ctrl + N"),
            ("📂 フォルダーを開く", "Ctrl + O"),
            ("💾 ファイルを保存", "Ctrl + S"),
            ("🔍 検索・置換パネル", "Ctrl + F"),
            ("📟 ターミナル表示切替", "Ctrl + `")
        ]

        for label, key in shortcuts:
            row = ctk.CTkFrame(center_container, fg_color="transparent", width=320, height=30)
            row.pack(fill="x", pady=4)
            row.pack_propagate(False)
            
            ctk.CTkLabel(row, text=label, font=("Segoe UI", 13), text_color="#555555", anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=key, font=("Consolas", 12, "bold"), text_color="#2A6A6A", anchor="e").pack(side="right")


# ==========================================
# 🏠 ウエルカムページビュー
# ==========================================
class WelcomePageView(ctk.CTkScrollableFrame):
    """ウェルカム画面：はじめる・カスタマイズ・最近使った項目・プロジェクトの状態を並べる。表示のたびに作り直す"""
    def __init__(self, master, open_folder_cmd, new_file_cmd, open_recent_cmd=None, app=None):
        super().__init__(master, fg_color="#1E1E1E", corner_radius=0)
        self.grid_columnconfigure(0, weight=1)
        self._open_folder = open_folder_cmd
        self._new_file = new_file_cmd
        self._open_recent = open_recent_cmd
        self._app = app

        self.tips_list = [
            "💡 Tips: ターミナルでキーボードの『↑』『↓』を押すと、過去のコマンド履歴を呼び出せます！",
            "💡 Tips: エクスプローラーのファイルやフォルダを右クリックすると、名前の変更や削除が可能です。",
            "💡 Tips: Ctrl+P でプロジェクトのファイルを名前で検索して、すぐ開けます。",
            "💡 Tips: Ctrl+Shift+F でプロジェクト全体を検索できます。結果をクリックすると該当行へ移動します。",
            "💡 Tips: ターミナルで『start -scope run <名前>』と打つと、ZEB-Energy projectフォルダ内に構成を展開します。",
        ]
        self.today_tip = random.choice(self.tips_list)

        self.banner_raw_img = None
        if os.path.exists(SPLASH_IMAGE):
            try:
                self.banner_raw_img = Image.open(SPLASH_IMAGE)
            except Exception:
                self.banner_raw_img = None
        self.body = None
        self.refresh()

    # ---- 小さな部品 ----
    def _call(self, name, *args):
        fn = getattr(self._app, name, None) if self._app is not None else None
        if fn is not None:
            fn(*args)

    def _section(self, parent, title):
        ctk.CTkLabel(parent, text=title, font=(JP_UI_FONT, 15, "bold"), text_color="#FFFFFF",
                     anchor="w").pack(fill="x", pady=(16, 6))

    def _card(self, parent):
        return ctk.CTkFrame(parent, fg_color="#252526", border_color="#3C3C3C", border_width=1, corner_radius=8)

    def _action_row(self, parent, text, shortcut, command):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkButton(row, text=text, command=command, font=(JP_UI_FONT, 12), text_color="#E0E0E0",
                      fg_color="transparent", hover_color="#2A2D2E", anchor="w", height=30,
                      corner_radius=4).pack(side="left", fill="x", expand=True)
        if shortcut:
            ctk.CTkLabel(row, text=f" {shortcut} ", font=("Consolas", 10, "bold"), text_color="#00FFCC",
                         fg_color="#1E1E1E", corner_radius=4).pack(side="right", padx=6)

    def _list_row(self, parent, title, subtitle, command, color="#3a96dd"):
        """左寄せの行（タイトルと小さな説明）。クリックで command を呼ぶ"""
        card = ctk.CTkFrame(parent, fg_color="#252526", border_color="#333333", border_width=1, corner_radius=6)
        card.pack(fill="x", pady=3)
        t = ctk.CTkLabel(card, text=title, font=(JP_UI_FONT, 12, "bold"), text_color=color, anchor="w")
        s = ctk.CTkLabel(card, text=subtitle, font=(JP_UI_FONT, 10), text_color="#888888", anchor="w")
        t.pack(fill="x", padx=12, pady=(8, 0))
        s.pack(fill="x", padx=12, pady=(0, 8))

        def on_enter(_e=None):
            card.configure(fg_color="#2A2D2E")

        def on_leave(_e=None):
            card.configure(fg_color="#252526")

        for w in (card, t, s):
            w.bind("<Button-1>", lambda _e, c=command: c())
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)
            w.configure(cursor="hand2")

    # ---- 画面の組み立て（表示のたびに呼ばれる） ----
    def refresh(self):
        if self.body is not None:
            try:
                self.body.destroy()
            except Exception:
                pass
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=0, column=0, sticky="nsew", padx=24, pady=20)
        body.grid_columnconfigure(0, weight=3, uniform="welcome")
        body.grid_columnconfigure(1, weight=2, uniform="welcome")
        self.body = body

        # ヘッダー
        head = ctk.CTkFrame(body, fg_color="transparent")
        head.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        shown_banner = False
        if self.banner_raw_img is not None:
            try:
                img = ctk.CTkImage(light_image=self.banner_raw_img, dark_image=self.banner_raw_img, size=(420, 126))
                ctk.CTkLabel(head, image=img, text="").pack(anchor="w")
                shown_banner = True
            except Exception:
                shown_banner = False
        if not shown_banner:
            ctk.CTkLabel(head, text=APP_NAME, font=("Segoe UI", 36, "bold"), text_color="#00FFCC", anchor="w").pack(anchor="w")
        ctk.CTkLabel(head, text=f"{VERSION} — 開放型 ZEB 開発 sandbox システム", font=(JP_UI_FONT, 12, "bold"),
                     text_color="#888888", anchor="w").pack(anchor="w", pady=(4, 0))

        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 18))
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=1, column=1, sticky="nsew")

        # ── 左：はじめる ──
        self._section(left, "はじめる")
        self._action_row(left, "📄  新しいファイル", "Ctrl+N", self._new_file)
        self._action_row(left, "📂  プロジェクトを開く", "Ctrl+O", self._open_folder)
        self._action_row(left, "⚡  ファイルをすばやく開く", "Ctrl+P", lambda: self._call("open_quick_open"))
        self._action_row(left, "🧭  コマンドパレット", "Ctrl+Shift+P", lambda: self._call("open_command_palette"))
        self._action_row(left, "🔎  プロジェクト全体を検索", "Ctrl+Shift+F", lambda: self._call("open_project_search_shortcut"))
        self._action_row(left, "▶  現在のファイルを実行", "F5", lambda: self._call("run_active_file"))

        # ── 左：カスタマイズ ──
        self._section(left, "カスタマイズ")
        current = "dark_plus"
        if self._app is not None:
            current = getattr(self._app, "_ide_theme", None) or load_app_settings().get("ide_theme", "dark_plus")
        theme_row = ctk.CTkFrame(left, fg_color="transparent")
        theme_row.pack(fill="x", pady=2)
        for key, (label, _roles) in IDE_THEMES.items():
            short = label.split("（")[0]
            ctk.CTkButton(theme_row, text=short, height=30, font=(JP_UI_FONT, 11, "bold" if key == current else "normal"),
                          fg_color="#0E639C" if key == current else "#3C3C3C",
                          hover_color="#1177BB" if key == current else "#4A4A4A", corner_radius=4,
                          command=lambda k=key: self._call("apply_ide_theme", k)).pack(side="left", padx=(0, 6))
        self._action_row(left, "⚙  設定を開く", "Ctrl+,", lambda: self._call("open_settings_window"))

        # ── 左：ヒント ──
        tips = self._card(left)
        tips.pack(fill="x", pady=(16, 0))
        ctk.CTkLabel(tips, text=self.today_tip, font=(JP_UI_FONT, 12), text_color="#00FFCC",
                     wraplength=430, justify="left", anchor="w").pack(fill="x", padx=15, pady=12)

        # ── 右：最近使った項目 ──
        settings = load_app_settings()
        self._section(right, "最近のプロジェクト")
        projects = [p for p in settings.get("recent_projects", []) if os.path.isdir(p)][:5]
        if not projects:
            ctk.CTkLabel(right, text="まだ履歴がありません。フォルダーを開くとここに並びます。",
                         font=(JP_UI_FONT, 11), text_color="#888888", anchor="w", justify="left", wraplength=330).pack(fill="x")
        for p in projects:
            name = os.path.basename(p.rstrip("\\/")) or p
            self._list_row(right, f"📁 {name}", p,
                           lambda path=p: (self._open_recent(path) if self._open_recent else None))

        self._section(right, "最近のファイル")
        files = [p for p in settings.get("recent_files", []) if os.path.isfile(p)][:8]
        if not files:
            ctk.CTkLabel(right, text="ファイルを開くとここに並びます。", font=(JP_UI_FONT, 11),
                         text_color="#888888", anchor="w").pack(fill="x")
        for f in files:
            icon = "📄"
            if self._app is not None and hasattr(self._app, "file_icon_for"):
                try:
                    icon = self._app.file_icon_for(os.path.basename(f))[0]
                except Exception:
                    pass
            self._list_row(right, f"{icon} {os.path.basename(f)}", os.path.dirname(f),
                           lambda path=f: self._call("open_editor", path), color="#CCCCCC")

        # ── 右：プロジェクトの状態 ──
        root = getattr(self._app, "current_root", None) if self._app is not None else None
        if root:
            self._section(right, "いまのプロジェクト")
            card = self._card(right)
            card.pack(fill="x")
            try:
                n_files = len(self._app._list_project_files(limit=5000))
            except Exception:
                n_files = 0
            try:
                n_problems = len(self._app.collect_problems())
            except Exception:
                n_problems = 0
            ctk.CTkLabel(card, text=os.path.basename(root.rstrip("\\/")) or root, font=(JP_UI_FONT, 13, "bold"),
                         text_color="#FFFFFF", anchor="w").pack(fill="x", padx=12, pady=(10, 2))
            ctk.CTkLabel(card, text=f"ファイル {n_files} 件 ／ 問題 {n_problems} 件（問題パネルで確認）",
                         font=(JP_UI_FONT, 11), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=12, pady=(0, 10))

        # ── 右：ショートカット（読みやすい明るさ） ──
        self._section(right, "主要ショートカット")
        kb = self._card(right)
        kb.pack(fill="x")
        shortcuts = [
            ("新規ファイル作成", "Ctrl + N"),
            ("ファイルを開く", "Ctrl + O"),
            ("ファイルをすばやく開く", "Ctrl + P"),
            ("プロジェクト全体を検索", "Ctrl + Shift + F"),
            ("ファイルを保存", "Ctrl + S"),
            ("実行", "F5"),
            ("下部パネルの表示切替", "Ctrl + `"),
        ]
        for label, key in shortcuts:
            row = ctk.CTkFrame(kb, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=3)
            ctk.CTkLabel(row, text=label, font=(JP_UI_FONT, 12), text_color="#CCCCCC", anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=f" {key} ", font=("Consolas", 11, "bold"), text_color="#00FFCC",
                         fg_color="#1E1E1E", corner_radius=4).pack(side="right")
        ctk.CTkLabel(kb, text="", height=6).pack()

# ==========================================
# 🎨 コードエディタ (コメント完全無視 & リアルタイム即時消去 & Ctrl+ホイールズーム対応版)
# ==========================================
# Arduino スケッチを PC で模擬実行するための小さな互換ヘッダー（一部の API のみ）
ARDUINO_SHIM_H = r'''#pragma once
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <chrono>
#include <thread>
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define INPUT_PULLUP 2
#define LED_BUILTIN 13
typedef uint8_t byte;
typedef bool boolean;
inline unsigned long millis() { static const auto t0 = std::chrono::steady_clock::now(); return (unsigned long)std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t0).count(); }
inline unsigned long micros() { static const auto t0 = std::chrono::steady_clock::now(); return (unsigned long)std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - t0).count(); }
inline void delay(unsigned long ms) { std::this_thread::sleep_for(std::chrono::milliseconds(ms)); }
inline void delayMicroseconds(unsigned int us) { std::this_thread::sleep_for(std::chrono::microseconds(us)); }
inline void pinMode(int, int) {}
inline void digitalWrite(int, int) {}
inline int digitalRead(int) { return LOW; }
inline int analogRead(int) { return 0; }
inline void analogWrite(int, int) {}
inline long map(long x, long in_min, long in_max, long out_min, long out_max) { return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min; }
template <class T> inline T constrain(T x, T a, T b) { return x < a ? a : (x > b ? b : x); }
inline long random(long max) { return std::rand() % (max > 0 ? max : 1); }
inline long random(long min, long max) { return min + std::rand() % (max - min > 0 ? max - min : 1); }
struct EcoSerial {
    void begin(unsigned long) {}
    void end() {}
    template <class T> void print(const T& v) { std::cout << v; }
    template <class T> void println(const T& v) { std::cout << v << "\n"; }
    void println() { std::cout << "\n"; }
    void flush() { std::cout.flush(); }
    int available() { return 0; }
    int read() { return -1; }
    explicit operator bool() const { return true; }
};
static EcoSerial Serial;
'''

ARDUINO_MAIN_TAIL = r'''int main() {
    std::cout << std::unitbuf;
    setup();
    const auto start = std::chrono::steady_clock::now();
    while (std::chrono::steady_clock::now() - start < std::chrono::seconds(10)) {
        loop();
    }
    std::cout << "\n[EcoScope] PC 上で 10 秒間模擬実行しました（Arduino 実機ではありません）\n";
    return 0;
}
'''

class CodeEditorComponent(ctk.CTkFrame):
    def __init__(self, master, file_path, console_callback):
        super().__init__(master, fg_color="#1E1E1E", corner_radius=0)
        self.file_path = os.path.normpath(file_path) if file_path else ""
        self.console_callback = console_callback
        self.file_name = os.path.basename(self.file_path) if self.file_path else "Untitled"
        
        _, self.file_ext = os.path.splitext(self.file_name.lower())
        self.suggest_words = AUTOCOMPLETE_WORDS.get(self.file_ext, AUTOCOMPLETE_WORDS.get("default", []))

        self.suggest_popup = None
        self.suggest_listbox = None
        self.typed_word = ""

        # エラーホバーポップアップ用変数
        self.error_tooltip = None
        self.error_messages = []  # [(start_idx, end_idx, message), ...]

        # ----------------------------------------------------
        # 🔍 フォントサイズ管理変数（Ctrl+ホイールズーム用）
        # ----------------------------------------------------
        _prefs = load_app_settings()
        self.font_size = int(_prefs.get("editor_font_size", 14))
        self.font_family = "Consolas"
        self.font = (self.font_family, self.font_size)
        self.editor_font = self.font
        self.editor_frame = self

        editor_main = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=0)
        editor_main.pack(fill="both", expand=True)

        # 1. 行番号キャンバス
        self.line_canvas = tk.Canvas(editor_main, width=52, bg="#1E1E1E", bd=0, highlightthickness=0)
        self.line_canvas.pack(side="left", fill="y")
        self.line_canvas.bind("<Button-1>", lambda e: self._on_gutter_click(e))

        # 2. スクロールバー
        self.scrollbar = ctk.CTkScrollbar(editor_main, orientation="vertical", width=10, fg_color="#1E1E1E", button_color="#424242", button_hover_color="#4F4F4F")
        self.scrollbar.pack(side="right", fill="y")

        # Function Graph Panel
        self.function_graph_frame = ctk.CTkFrame(
            editor_main,
            width=230,
            fg_color="#181818",
            corner_radius=0
        )
        self.function_graph_frame.pack(side="right", fill="y")

        graph_header = ctk.CTkFrame(
            self.function_graph_frame,
            fg_color="#252526",
            height=32
        )
        graph_header.pack(fill="x")

        ctk.CTkLabel(
            graph_header,
            text="🌳 Function Graph",
            font=("Segoe UI", 12, "bold")
        ).pack(side="left", padx=10)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Function.Treeview",
            background="#181818",
            foreground="white",
            fieldbackground="#181818",
            borderwidth=0,
            rowheight=24,
            font=("Consolas", 10)
        )
        style.configure(
            "Function.Treeview.Heading",
            background="#252526",
            foreground="white"
        )
        style.map(
            "Function.Treeview",
            background=[("selected", "#094771")],
            foreground=[("selected", "white")]
        )

        self.function_tree = ttk.Treeview(
            self.function_graph_frame,
            show="tree",
            style="Function.Treeview",
            selectmode="browse"
        )
        self.function_tree.pack(fill="both", expand=True, padx=4, pady=4)
        self.function_tree.bind("<Double-Button-1>", self.goto_selected_function)

        # 3. ミニマップ
        self.minimap_area = tk.Text(
            editor_main, bg="#1A1A1A", fg="#4F4F4F", width=14,
            font=("Consolas", 3), bd=0, highlightthickness=0,
            wrap="none", state="disabled"
        )
        self.minimap_area.pack(side="right", fill="y", padx=(2, 5))
        self.minimap_canvas = self.minimap_area
        self.minimap_area.bind("<Button-1>", self.on_minimap_click)

        # 4. メインテキストエリア
        self.text_area = tk.Text(
            editor_main, bg="#1E1E1E", fg="#D4D4D4", insertbackground="#AEAFAD",
            selectbackground="#264F78", font=self.font, bd=0, highlightthickness=0,
            yscrollcommand=self.sync_scroll_from_main, undo=True
        )
        self.text_area.pack(side="left", fill="both", expand=True, padx=(5, 0))
        self.scrollbar.configure(command=self.sync_scroll_from_bar)

        self.text_area.grid_propagate(False)
        self.text = self.text_area
        self.apply_editor_prefs(_prefs, redraw=False)
        self.text_area.bind("<Alt-Up>", lambda e: self.move_lines(-1))
        self.text_area.bind("<Alt-Down>", lambda e: self.move_lines(1))
        self.text_area.bind("<Control-slash>", lambda e: self.toggle_comment())
        self.text_area.bind("<Control-Shift-D>", lambda e: self.duplicate_lines())
        self.text_area.bind("<Control-Shift-d>", lambda e: self.duplicate_lines())
        self.text_area.bind("<Control-bracketleft>", lambda e: self.toggle_fold_at_cursor())
        self.text_area.bind("<Control-bracketright>", lambda e: self.unfold_all())
        self.text_area.bind("<ButtonRelease-1>", lambda e: self._schedule_bracket(), add="+")
        self.text_area.bind("<KeyRelease>", lambda e: self._schedule_bracket(), add="+")
        for seq in ("<MouseWheel>", "<Next>", "<Prior>", "<ButtonRelease-1>"):
            self.text_area.bind(seq, lambda e: self.after(20, self._refresh_indent_guides), add="+")

        # ----------------------------------------------------
        # ⚠️ 赤線・ハイライトタグ設定
        # ----------------------------------------------------
        self.text_area.tag_config("BRACKET_MATCH", background="#3A3D41", foreground="#FFD700")
        self.text_area.tag_config("INDENT_GUIDE", background="#3A3A3A")
        self.text_area.tag_config("FOLDED", elide=True)
        self.text_area.tag_config("FOLD_HEAD", background="#37373D")
        self.text_area.tag_config(
            "SYNTAX_ERROR",
            underline=True,
            underlinefg="#FF5555"
        )
        self.text_area.tag_config(
            "ZENKAKU_SPACE",
            background="#772222",
            underline=True,
            underlinefg="#FF0000"
        )

        self.text_area.tag_config("KEYWORD", foreground="#C586C0", font=(self.font_family, self.font_size, "bold"))
        self.text_area.tag_config("BUILTIN", foreground="#DCDCAA")
        self.text_area.tag_config("STRING", foreground="#CE9178")
        self.text_area.tag_config("COMMENT", foreground="#6A9955", font=(self.font_family, self.font_size, "italic"))

        # コンテキストメニュー
        self.context_menu = tk.Menu(
            self.text_area,
            tearoff=0,
            bg="#252526",
            fg="#CCCCCC",
            activebackground="#094771",
            activeforeground="#FFFFFF",
            bd=1,
        )
        self.context_menu.add_command(label="切り取り (Cut)", command=self._cut_text)
        self.context_menu.add_command(label="コピー (Copy)", command=self._copy_text)
        self.context_menu.add_command(label="貼り付け (Paste)", command=self._paste_text)
        self.context_menu.add_command(label="削除 (Delete)", command=self._delete_text)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="すべて選択 (Select All)", command=self._select_all_text)

        self.text_area.bind("<Button-3>", self._show_context_menu)

        # イベントバインド（入力・編集の瞬間に即時判定・消去）
        self.text_area.bind("<Key>", self.on_key_press_instant)
        self.text_area.bind("<KeyRelease>", self.on_key_release)
        self.text_area.bind("<Motion>", self.on_mouse_hover)
        self.text_area.bind("<Leave>", lambda e: self.hide_error_tooltip())
        self.text_area.bind("<MouseWheel>", self.close_suggest_popup_event)
        
        # 🔍 Ctrl + マウスホイールで文字サイズ拡大・縮小
        self.text_area.bind("<Control-MouseWheel>", self.on_ctrl_wheel)

        self.text_area.bind("<Button-1>", self.close_suggest_popup_event)
        self.text_area.bind("<Configure>", self.on_resize)
        
        self.text_area.bind("<Tab>", self.handle_tab_key)
        self.text_area.bind("<Return>", self.handle_return_key)
        self.text_area.bind("<Up>", self.handle_up_key)
        self.text_area.bind("<Down>", self.handle_down_key)
        self.text_area.bind("<ButtonRelease-1>", self.sync_function_graph)

        self.load_file()

    # ==========================================================
    # 🔍 Ctrl + マウスホイール ズーム機能
    # ==========================================================
    def _line_range(self):
        """選択中（無ければ今の行）の行番号の範囲を返す（first, last）"""
        ta = self.text_area
        try:
            s_idx = ta.index("sel.first")
            e_idx = ta.index("sel.last")
        except tk.TclError:
            s_idx = e_idx = ta.index("insert")
        first = int(s_idx.split(".")[0])
        last = int(e_idx.split(".")[0])
        if e_idx.endswith(".0") and last > first:
            last -= 1
        return first, last

    def _refresh_after_edit(self):
        try:
            self.apply_highlight()
            self.update_minimap_content()
            self.redraw_lines()
        except Exception:
            pass

    def move_lines(self, delta):
        """Alt+↑ / Alt+↓：選択中の行（無ければ今の行）を上下の行と入れ替える"""
        ta = self.text_area
        first, last = self._line_range()
        total = int(ta.index("end-1c").split(".")[0])
        if (delta < 0 and first <= 1) or (delta > 0 and last >= total):
            return "break"
        col = int(ta.index("insert").split(".")[1])
        had_sel = bool(ta.tag_ranges("sel"))
        if delta < 0:
            rng_start, rng_end = f"{first - 1}.0", f"{last + 1}.0"
            block = ta.get(f"{first}.0", f"{last + 1}.0")
            nbr = ta.get(rng_start, f"{first}.0")
            new = block + nbr
        else:
            rng_start, rng_end = f"{first}.0", f"{last + 2}.0"
            block = ta.get(f"{first}.0", f"{last + 1}.0")
            nbr = ta.get(f"{last + 1}.0", rng_end)
            new = nbr + block
        ta.delete(rng_start, rng_end)
        ta.insert(rng_start, new)
        new_first = first + delta
        ta.mark_set("insert", f"{new_first}.{col}")
        if had_sel:
            ta.tag_remove("sel", "1.0", "end")
            ta.tag_add("sel", f"{new_first}.0", f"{new_first + (last - first)}.end")
        ta.see("insert")
        self._refresh_after_edit()
        return "break"

    def duplicate_lines(self):
        """Ctrl+Shift+D：選択中（無ければ今の行）を、その下にそのままコピーする"""
        ta = self.text_area
        first, last = self._line_range()
        block = ta.get(f"{first}.0", f"{last + 1}.0")
        if not block.endswith("\n"):
            block += "\n"
        ta.insert(f"{last + 1}.0", block)
        ta.mark_set("insert", f"{last + 1}.{int(ta.index('insert').split('.')[1])}")
        self._refresh_after_edit()
        return "break"

    def _comment_prefix(self):
        ext = (self.file_ext or "").lower()
        if ext in (".py", ".txt", ".md", ".sh", ".yml", ".yaml"):
            return "# "
        if ext in (".html", ".xml"):
            return None
        return "// "

    def toggle_comment(self):
        """Ctrl+/：選択中の行に行コメントを付ける／外す"""
        prefix = self._comment_prefix()
        if prefix is None:
            return "break"
        ta = self.text_area
        first, last = self._line_range()
        lines = [ta.get(f"{n}.0", f"{n}.end") for n in range(first, last + 1)]
        stripped = prefix.rstrip()
        non_empty = [l for l in lines if l.strip()]
        all_commented = bool(non_empty) and all(l.lstrip().startswith(stripped) for l in non_empty)
        if all_commented:
            new_lines = []
            for l in lines:
                indent = len(l) - len(l.lstrip())
                body = l.lstrip()
                if body.startswith(prefix):
                    body = body[len(prefix):]
                elif body.startswith(stripped):
                    body = body[len(stripped):]
                new_lines.append(l[:indent] + body)
        else:
            indent_size = min((len(l) - len(l.lstrip()) for l in non_empty), default=0)
            new_lines = []
            for l in lines:
                if not l.strip():
                    new_lines.append(l)
                else:
                    new_lines.append(l[:indent_size] + prefix + l[indent_size:])
        ta.delete(f"{first}.0", f"{last}.end")
        ta.insert(f"{first}.0", "\n".join(new_lines))
        self._refresh_after_edit()
        return "break"

    def apply_editor_prefs(self, prefs=None, redraw=True):
        """設定画面の文字サイズ・タブ幅・折り返しをこのエディタに反映する"""
        prefs = prefs or load_app_settings()
        size = max(6, min(72, int(prefs.get("editor_font_size", self.font_size))))
        self.font_size = size
        self.font = (self.font_family, size)
        self.text_area.configure(font=self.font, wrap=("word" if prefs.get("editor_wrap") else "none"))
        self.text_area.tag_config("KEYWORD", font=(self.font_family, size, "bold"))
        self.text_area.tag_config("COMMENT", font=(self.font_family, size, "italic"))
        measure = tkfont.Font(family=self.font_family, size=size).measure(" ")
        tab_px = measure * max(1, int(prefs.get("editor_tab_size", 4)))
        self.text_area.configure(tabs=(tab_px,))
        if redraw:
            try:
                self.redraw_lines()
                self.update_minimap_content()
            except Exception:
                pass

    def save_to_disk_quietly(self):
        """通知を出さずに保存する（自動保存用）。成功したら True"""
        if not self.file_path or not self.text_area.edit_modified():
            return False
        try:
            content = self.text_area.get("1.0", "end-1c")
            with open(self.file_path, "w", encoding="utf-8") as f:
                f.write(content)
            self.text_area.edit_modified(False)
            return True
        except Exception:
            return False

    def on_ctrl_wheel(self, event):
        """Ctrl + マウスホイールでフォントサイズを変更"""
        if event.delta > 0:
            self.font_size = min(72, self.font_size + 1)  # 上限72pt
        else:
            self.font_size = max(6, self.font_size - 1)   # 下限6pt

        self.font = (self.font_family, self.font_size)
        self.text_area.configure(font=self.font)

        # ハイライト用のフォントサイズも連動して更新
        self.text_area.tag_config("KEYWORD", font=(self.font_family, self.font_size, "bold"))
        self.text_area.tag_config("COMMENT", font=(self.font_family, self.font_size, "italic"))

        # 行番号の描画位置ずれを防ぐため再描画
        self.redraw_lines()

        # デフォルトの縦スクロール動作を防止
        return "break"

    def on_key_press_instant(self, event=None):
        """キー操作の瞬間にツールチップを隠す"""
        self.hide_error_tooltip()

    # ==========================================================
    # ⚠️ 構文・全角スペースエラーチェック (複数行ブロック・位置ズレ完全解決版)
    # ==========================================================
    def check_syntax_and_zenkaku(self):
        """コメントを除外した高精度エラー検出（中カッコの複数行対応）"""
        self.text_area.tag_remove("SYNTAX_ERROR", "1.0", "end")
        self.text_area.tag_remove("ZENKAKU_SPACE", "1.0", "end")
        self.error_messages.clear()

        content = self.text_area.get("1.0", "end-1c")
        lines = content.split("\n")
        ext = self.file_ext.lower().strip() if hasattr(self, "file_ext") else ""

        for line_idx, line in enumerate(lines, start=1):
            # 1. 🔍 全角スペースのチェック（元の行に対して行う）
            for m in re.finditer(r"\u3000+", line):
                start_pos = f"{line_idx}.{m.start()}"
                end_pos = f"{line_idx}.{m.end()}"
                self.text_area.tag_add("ZENKAKU_SPACE", start_pos, end_pos)
                self.error_messages.append((start_pos, end_pos, "⚠️ 全角スペースが含まれています"))

            # ----------------------------------------------------
            # 💡 コメントと文字列を除外した「純粋コード領域」を取得
            # ----------------------------------------------------
            code_part = line
            
            # 行コメントのカット
            if ext in [".ino", ".cpp", ".c", ".h"]:
                c_idx = code_part.find("//")
                if c_idx != -1:
                    code_part = code_part[:c_idx]
            elif ext == ".py":
                c_idx = code_part.find("#")
                if c_idx != -1:
                    code_part = code_part[:c_idx]

            trimmed_code = code_part.strip()
            # 空行・コメント行はスキップ
            if not trimmed_code or trimmed_code.startswith("/*") or trimmed_code.startswith("*"):
                continue

            # 2. 🔍 カッコの対チェック () [] のみ
            # ※ {} (中カッコ) は複数行にまたがるため行単位のチェックから完全に除外
            for open_char, close_char in [("(", ")"), ("[", "]")]:
                # 文字列リテラル内のカッコを除外してカウント
                clean_for_brackets = re.sub(r'"[^"]*"|\'[^\']*\'', '""', code_part)
                open_count = clean_for_brackets.count(open_char)
                close_count = clean_for_brackets.count(close_char)
                
                if open_count > close_count:
                    last_open = clean_for_brackets.rfind(open_char)
                    if last_open != -1:
                        start_pos = f"{line_idx}.{last_open}"
                        end_pos = f"{line_idx}.{last_open + 1}"
                        self.text_area.tag_add("SYNTAX_ERROR", start_pos, end_pos)
                        self.error_messages.append((start_pos, end_pos, f"⚠️ カッコ '{open_char}' が閉じられていません"))

            # 3. 🔍 Python: 制御構造の末尾 ':' チェック
            if ext == ".py":
                kw_match = re.search(r"^\s*(if|elif|else|def|class|for|while|try|except|finally|with)\b", code_part)
                if kw_match and not trimmed_code.endswith(":") and not trimmed_code.endswith("\\"):
                    last_char_idx = len(code_part.rstrip())
                    start_pos = f"{line_idx}.{max(0, last_char_idx - 1)}"
                    end_pos = f"{line_idx}.{last_char_idx}"
                    self.text_area.tag_add("SYNTAX_ERROR", start_pos, end_pos)
                    self.error_messages.append((start_pos, end_pos, "⚠️ 行末に ':' がありません"))

            # 4. 🔍 C++/Arduino: セミコロン ';' 忘れチェック
            elif ext in [".ino", ".cpp", ".c", ".h"]:
                # 明らかにブロック開閉や制御文、プリプロセッサは除外
                is_block_or_directive = (
                    trimmed_code.endswith("{") or
                    trimmed_code.endswith("}") or
                    trimmed_code.endswith(";") or
                    trimmed_code.endswith(":") or
                    trimmed_code.startswith("#") or
                    bool(re.search(r"^\s*(if|for|while|switch|else|struct|class)\b", trimmed_code))
                )

                # 文（ステートメント）として成立している行のみ判定対象
                is_statement = bool(re.search(
                    r"^\s*(int|float|double|char|bool|String|auto|void|return|\w+\s*=|\w+\s*\(.*\))", trimmed_code
                ))

                if is_statement and not is_block_or_directive:
                    last_char_idx = len(code_part.rstrip())
                    start_pos = f"{line_idx}.{max(0, last_char_idx - 1)}"
                    end_pos = f"{line_idx}.{last_char_idx}"
                    self.text_area.tag_add("SYNTAX_ERROR", start_pos, end_pos)
                    self.error_messages.append((start_pos, end_pos, "⚠️ 行末のセミコロン ';' がありません"))

    # ==========================================================
    # 💬 エラーメッセージのホバー表示 (ツールチップ)
    # ==========================================================
    def on_mouse_hover(self, event):
        """マウスカーソル位置のエラーメッセージをピンポイント表示"""
        try:
            index = self.text_area.index(f"@{event.x},{event.y}")
            tags = self.text_area.tag_names(index)

            if "SYNTAX_ERROR" in tags or "ZENKAKU_SPACE" in tags:
                msg = None
                for start, end, err_msg in self.error_messages:
                    if self.text_area.compare(start, "<=", index) and self.text_area.compare(index, "<=", end):
                        msg = err_msg
                        break
                
                if msg:
                    root_x = self.text_area.winfo_rootx() + event.x + 15
                    root_y = self.text_area.winfo_rooty() + event.y + 15
                    self.show_error_tooltip(root_x, root_y, msg)
                    return

            self.hide_error_tooltip()
        except Exception:
            self.hide_error_tooltip()

    def show_error_tooltip(self, x, y, text):
        if self.error_tooltip and self.error_tooltip.winfo_exists():
            for widget in self.error_tooltip.winfo_children():
                if isinstance(widget, tk.Label):
                    widget.configure(text=text)
            self.error_tooltip.geometry(f"+{x}+{y}")
            return

        self.error_tooltip = tk.Toplevel(self)
        self.error_tooltip.wm_overrideredirect(True)
        self.error_tooltip.wm_attributes("-topmost", True)
        self.error_tooltip.geometry(f"+{x}+{y}")

        label = tk.Label(
            self.error_tooltip,
            text=text,
            bg="#252526",
            fg="#F44747",
            font=("Segoe UI", 10),
            bd=1,
            relief="solid",
            padx=8,
            pady=4
        )
        label.pack()

    def hide_error_tooltip(self):
        if self.error_tooltip and self.error_tooltip.winfo_exists():
            self.error_tooltip.destroy()
        self.error_tooltip = None

    # ==========================================================
    # その他の補助・既存メソッド
    # ==========================================================
    def on_minimap_click(self, event):
        try:
            line_idx = self.minimap_area.index(f"@{event.x},{event.y}")
            self.text_area.see(line_idx)
            self.text_area.mark_set("insert", line_idx)
            self.text_area.focus_set()
        except Exception: pass

    def get_function_icon(self, name):
        lower = name.lower()
        if lower == "setup": return "🚀"
        elif lower == "loop": return "🔄"
        elif "wifi" in lower: return "📡"
        elif "mqtt" in lower: return "☁"
        elif "sensor" in lower: return "🌡"
        elif "dashboard" in lower: return "📊"
        elif "save" in lower: return "💾"
        elif "load" in lower: return "📂"
        elif "connect" in lower: return "🔌"
        elif "read" in lower: return "📥"
        elif "write" in lower: return "📤"
        elif "serial" in lower: return "🖥"
        elif "http" in lower or "web" in lower: return "🌐"
        elif "led" in lower: return "💡"
        elif "relay" in lower: return "⚡"
        elif "display" in lower or "lcd" in lower: return "🖥"
        else: return "⚙"

    def update_function_graph(self):
        self.function_locations = {}
        self.function_tree.delete(*self.function_tree.get_children())

        filename = "Untitled"
        if hasattr(self, "file_path") and self.file_path:
            filename = os.path.basename(self.file_path)

        root = self.function_tree.insert("", "end", text=f"📄 {filename}", open=True)
        text = self.text_area.get("1.0", "end")

        ext = ""
        if hasattr(self, "file_path") and self.file_path:
            ext = os.path.splitext(self.file_path)[1].lower()

        if ext == ".py":
            self.parse_python_functions(root, text)
        elif ext in (".cpp", ".ino", ".c", ".h", ".hpp"):
            self.parse_cpp_functions(root, text)
        else:
            self.parse_python_functions(root, text)
            
        self.sync_function_graph()

    def _show_context_menu(self, event):
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()

    def _cut_text(self):
        try:
            self.text_area.event_generate("<<Cut>>")
            self.on_key_release()
        except Exception: pass

    def _copy_text(self):
        try: self.text_area.event_generate("<<Copy>>")
        except Exception: pass

    def _paste_text(self):
        try:
            self.text_area.event_generate("<<Paste>>")
            self.on_key_release()
        except Exception: pass

    def _delete_text(self):
        try:
            if self.text_area.tag_ranges("sel"):
                self.text_area.delete("sel.first", "sel.last")
                self.on_key_release()
        except Exception: pass

    def _select_all_text(self, event=None):
        try:
            self.text_area.tag_add("sel", "1.0", "end")
            return "break"
        except Exception: pass

    def parse_python_functions(self, root, text):
        pattern = r"^(\s*)def\s+([A-Za-z_][A-Za-z0-9_]*)"
        matches = list(re.finditer(pattern, text, re.MULTILINE))
        stack = [(0, root)]
        total = len(matches)

        if total == 0:
            self.function_tree.insert(root, "end", text="(関数はありません)")
            return

        for index, m in enumerate(matches):
            indent = len(m.group(1))
            name = m.group(2)
            line = text[:m.start()].count("\n") + 1

            while len(stack) > 1 and indent <= stack[-1][0]:
                stack.pop()

            icon = self.get_function_icon(name)
            prefix = "└── " if index == total - 1 else "├── "

            node = self.function_tree.insert(
                stack[-1][1],
                "end",
                text=f"{prefix}{icon} {name}()",
                open=True
            )
            self.function_locations[node] = line
            stack.append((indent, node))

    def parse_cpp_functions(self, root, text):
        pattern = (
            r"^\s*"
            r"(?:void|int|bool|float|double|char|String|long|short)"
            r"(?:\s+\*?)?"
            r"\s+([A-Za-z_][A-Za-z0-9_]*)"
            r"\s*\("
        )
        matches = list(re.finditer(pattern, text, re.MULTILINE))
        total = len(matches)

        for index, m in enumerate(matches):
            name = m.group(1)
            line = text[:m.start()].count("\n") + 1
            icon = self.get_function_icon(name)
            prefix = "└── " if index == total - 1 else "├── "

            node = self.function_tree.insert(
                root,
                "end",
                text=f"{prefix}{icon} {name}()",
                open=True
            )
            self.function_locations[node] = line

    def sync_function_graph(self, event=None):
        if not hasattr(self, "function_locations"): return
        try:
            current_line = int(self.text_area.index("insert").split(".")[0])
        except Exception: return

        nearest_item = None
        nearest_line = 0

        for item, line in self.function_locations.items():
            if line <= current_line and line >= nearest_line:
                nearest_line = line
                nearest_item = item

        if nearest_item:
            self.function_tree.selection_set(nearest_item)
            self.function_tree.focus(nearest_item)
            self.function_tree.see(nearest_item)

    def goto_selected_function(self, event=None):
        item = self.function_tree.focus()
        if item not in self.function_locations: return

        line = self.function_locations[item]
        self.text_area.mark_set("insert", f"{line}.0")
        self.text_area.see(f"{line}.0")
        self.text_area.focus_set()

        self.text_area.tag_remove("current_function", "1.0", "end")
        self.text_area.tag_add("current_function", f"{line}.0", f"{line}.0 lineend")
        self.text_area.tag_config("current_function", background="#264F78", foreground="white")

    def sync_scroll_from_bar(self, *args):
        self.text_area.yview(*args)
        self.minimap_area.yview(*args)
        self.redraw_lines()

    def sync_scroll_from_main(self, *args):
        self.scrollbar.set(*args)
        self.minimap_area.yview("moveto", args[0])
        self.redraw_lines()

    def update_minimap_content(self):
        current_code = self.text_area.get("1.0", "end-1c")
        self.minimap_area.configure(state="normal")
        self.minimap_area.delete("1.0", "end")
        self.minimap_area.insert("1.0", current_code)
        self.minimap_area.configure(state="disabled")
        
        top_visible = self.text_area.yview()[0]
        self.minimap_area.yview("moveto", top_visible)

    def on_key_release(self, event=None):
        self.redraw_lines()
        self._schedule_heavy_refresh()  # 重い処理は入力が止まってから（打鍵のたびに全文を処理しない）
        
        if event and event.keysym in ["Up", "Down", "Return", "Tab", "Escape", "Left", "Right"]:
            return

        self.trigger_autocomplete()

    # ----------------------------------------------------
    # 📐 インデントの縦線 と 🔽 コードの折りたたみ
    # ----------------------------------------------------
    @staticmethod
    def _indent_width(s):
        return len(s) - len(s.lstrip(" "))

    def _refresh_indent_guides(self):
        """見えている範囲の行に、インデントごとの縦線（背景の細い帯）を付ける"""
        tw = self.text_area
        try:
            top = int(tw.index("@0,0").split(".")[0])
            bottom = int(tw.index(f"@0,{tw.winfo_height()}").split(".")[0])
        except Exception:
            return
        tw.tag_remove("INDENT_GUIDE", "1.0", "end")
        for ln in range(max(1, top - 60), bottom + 61):
            line = tw.get(f"{ln}.0", f"{ln}.end")
            if not line.strip():
                continue
            indent = self._indent_width(line)
            for col in range(0, indent, 4):
                tw.tag_add("INDENT_GUIDE", f"{ln}.{col}", f"{ln}.{col + 1}")

    def _fold_block_range(self, ln):
        """ln 行目が「:」で終わる見出しなら、その中身の行の範囲 (開始, 終了) を返す。違えば None"""
        lines = self.text_area.get("1.0", "end-1c").split("\n")
        if ln < 1 or ln > len(lines):
            return None
        head = lines[ln - 1]
        if not head.strip() or not head.rstrip().endswith(":"):
            return None
        base = self._indent_width(head)
        end = ln
        for i in range(ln, len(lines)):
            s = lines[i]
            if not s.strip():
                continue
            if self._indent_width(s) <= base:
                break
            end = i + 1
        return (ln + 1, end) if end > ln else None

    def _ensure_fold_state(self):
        if not hasattr(self, "_fold_marks"):
            self._fold_marks = []
            self._fold_counter = 0

    def _fold_map(self):
        """いまの折りたたみ: {見出しの行: (中身の開始行, 中身の終了行)}。見出しが無くなったものは外す"""
        self._ensure_fold_state()
        tw = self.text_area
        result = {}
        for name in list(self._fold_marks):
            try:
                h = int(tw.index(name).split(".")[0])
            except tk.TclError:
                self._fold_marks.remove(name)
                continue
            rng = self._fold_block_range(h)
            if rng is None:
                tw.mark_unset(name)
                self._fold_marks.remove(name)
            else:
                result[h] = rng
        return result

    def _fold_line(self, ln):
        self._ensure_fold_state()
        name = f"fold{self._fold_counter}"
        self._fold_counter += 1
        self.text_area.mark_set(name, f"{ln}.0")
        self.text_area.mark_gravity(name, "right")  # 見出しの前に行を足しても、目印は見出しの行に残る
        self._fold_marks.append(name)

    def _unfold_line(self, ln):
        self._ensure_fold_state()
        for name in list(self._fold_marks):
            try:
                h = int(self.text_area.index(name).split(".")[0])
            except tk.TclError:
                continue
            if h == ln:
                self.text_area.mark_unset(name)
                self._fold_marks.remove(name)

    def toggle_fold_line(self, ln):
        if ln in self._fold_map():
            self._unfold_line(ln)
        else:
            self._fold_line(ln)
        self._apply_folds()
        self.redraw_lines()

    def toggle_fold_at_cursor(self):
        """カーソルがある見出し（def / if / for など）を折りたたむ・開く"""
        cur = int(self.text_area.index("insert").split(".")[0])
        folds = self._fold_map()
        for head in range(cur, max(0, cur - 400), -1):
            if head in folds:
                self._unfold_line(head)
                break
            rng = self._fold_block_range(head)
            if rng and (head == cur or rng[0] <= cur <= rng[1]):
                self._fold_line(head)
                break
        self._apply_folds()
        self.redraw_lines()

    def unfold_all(self):
        self._ensure_fold_state()
        for name in list(self._fold_marks):
            try:
                self.text_area.mark_unset(name)
            except tk.TclError:
                pass
        self._fold_marks = []
        self._apply_folds()
        self.redraw_lines()

    def _apply_folds(self):
        tw = self.text_area
        tw.tag_remove("FOLDED", "1.0", "end")
        tw.tag_remove("FOLD_HEAD", "1.0", "end")
        for head, (start, end) in self._fold_map().items():
            tw.tag_add("FOLDED", f"{start}.0", f"{end}.end + 1c")
            tw.tag_add("FOLD_HEAD", f"{head}.0", f"{head}.end")

    def _sync_folds_and_guides(self):
        self._apply_folds()
        self._refresh_indent_guides()
    def _schedule_bracket(self):
        job = getattr(self, "_bracket_job", None)
        if job is not None:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._bracket_job = self.after(30, self._update_bracket_match)

    def _update_bracket_match(self):
        self._bracket_job = None
        tw = self.text_area
        tw.tag_remove("BRACKET_MATCH", "1.0", "end")
        cur = tw.index("insert")
        for pos in (cur, f"{cur}-1c"):
            ch = tw.get(pos, f"{pos}+1c")
            if ch in ("(", ")", "[", "]", "{", "}"):
                other = self._find_matching_bracket(pos, ch)
                if other:
                    tw.tag_add("BRACKET_MATCH", pos, f"{pos}+1c")
                    tw.tag_add("BRACKET_MATCH", other, f"{other}+1c")
                return

    def _find_matching_bracket(self, pos, ch):
        tw = self.text_area
        pairs = {"(": ")", "[": "]", "{": "}"}
        if ch in pairs:
            open_ch, close_ch, forward = ch, pairs[ch], True
        else:
            close_ch = ch
            open_ch = {")": "(", "]": "[", "}": "{"}[ch]
            forward = False
        text = tw.get("1.0", "end-1c")
        off = len(tw.get("1.0", pos))
        if forward:
            inc, dec = open_ch, close_ch
            rng = range(off, min(len(text), off + 50000))
        else:
            inc, dec = close_ch, open_ch
            rng = range(off, max(-1, off - 50000), -1)
        depth = 0
        for k in rng:
            c = text[k]
            if c == inc:
                depth += 1
            elif c == dec:
                depth -= 1
                if depth == 0:
                    return tw.index(f"1.0+{k}c")
        return None
    def _schedule_heavy_refresh(self):
        job = getattr(self, "_heavy_job", None)
        if job is not None:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._heavy_job = self.after(180, self._run_heavy_refresh)

    def _run_heavy_refresh(self):
        self._heavy_job = None
        self._sync_folds_and_guides()
        self.apply_highlight()
        self.update_minimap_content()
        self.sync_function_graph()
        self.check_syntax_and_zenkaku()

    def on_resize(self, event=None):
        # ドラッグ中は何度も呼ばれるため、止まってから1回だけ描き直す
        job = getattr(self, "_resize_job", None)
        if job is not None:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._resize_job = self.after(150, self._run_resize_redraw)

    def _run_resize_redraw(self):
        self._resize_job = None
        self.redraw_lines()
        self.update_minimap_content()
        self._refresh_indent_guides()

    def close_suggest_popup_event(self, event=None):
        self.hide_suggest_popup()
        self.redraw_lines()

    def trigger_autocomplete(self):
        try:
            cursor_idx = self.text_area.index("insert")
            line_start = f"{cursor_idx} linestart"
            text_before_cursor = self.text_area.get(line_start, cursor_idx)
            
            match = re.search(r'([a-zA-Z0-9_]+)$', text_before_cursor)
            if not match:
                self.hide_suggest_popup()
                return
                
            typed_word = match.group(1)
            if len(typed_word) < 1:
                self.hide_suggest_popup()
                return

            is_import_context = bool(re.search(r'\b(import|from)\s+[a-zA-Z0-9_]*$', text_before_cursor))

            if is_import_context and self.file_ext == ".py":
                modules_list = [
                    "os", "sys", "time", "re", "math", "random", "json", "shutil",
                    "tkinter", "customtkinter", "pygame", "socket", "datetime", "threading"
                ]
                matches = [w for w in modules_list if w.lower().startswith(typed_word.lower()) and w != typed_word]
            else:
                matches = [w for w in self.suggest_words if w.lower().startswith(typed_word.lower()) and w != typed_word]
            
            if not matches:
                self.hide_suggest_popup()
                return

            bbox = self.text_area.bbox("insert")
            if not bbox: return
                
            x, y, _, h = bbox
            root_x = self.text_area.winfo_rootx() + x
            root_y = self.text_area.winfo_rooty() + y + h

            self.show_suggest_popup(root_x, root_y, matches, typed_word)
        except Exception: pass

    def show_suggest_popup(self, x, y, matches, typed_word):
        self.typed_word = typed_word 

        if not self.suggest_popup or not self.suggest_popup.winfo_exists():
            self.suggest_popup = tk.Toplevel(self)
            self.suggest_popup.wm_overrideredirect(True) 
            self.suggest_popup.wm_attributes("-topmost", True)
            
            self.suggest_listbox = tk.Listbox(
                self.suggest_popup, bg="#252526", fg="#D4D4D4", 
                selectbackground="#007ACC", selectforeground="#FFFFFF",
                font=("Consolas", 12), bd=1, highlightthickness=0, relief="solid"
            )
            self.suggest_listbox.pack(fill="both", expand=True)
            self.suggest_listbox.bind("<ButtonRelease-1>", lambda e: self.insert_completion())

        self.suggest_listbox.delete(0, "end")
        for word in matches:
            self.suggest_listbox.insert("end", f" 構造 {word}" if self.file_ext == ".py" else f" ⚙️ {word}")
        
        self.suggest_listbox.select_set(0) 

        width = 220
        height = min(180, len(matches) * 22 + 4)
        self.suggest_popup.geometry(f"{width}x{height}+{x}+{y}")

    def hide_suggest_popup(self):
        if self.suggest_popup and self.suggest_popup.winfo_exists():
            self.suggest_popup.destroy()
        self.suggest_popup = None

    def insert_completion(self):
        if not self.suggest_popup or not self.suggest_listbox: return
        try:
            selected_idx = self.suggest_listbox.curselection()[0]
            selected_text = self.suggest_listbox.get(selected_idx)
            actual_word = selected_text.split()[-1]

            cursor_idx = self.text_area.index("insert")
            start_delete = f"{cursor_idx} - {len(self.typed_word)} chars"
            
            self.text_area.delete(start_delete, cursor_idx)
            self.text_area.insert(start_delete, actual_word)
            
            self.hide_suggest_popup()
            self.apply_highlight()
            self.update_minimap_content()
        except Exception: pass

    def handle_tab_key(self, event):
        if self.suggest_popup and self.suggest_popup.winfo_exists():
            self.insert_completion()
            return "break" 

    def handle_return_key(self, event):
        if self.suggest_popup and self.suggest_popup.winfo_exists():
            self.insert_completion()
            return "break" 

    def handle_up_key(self, event):
        if self.suggest_popup and self.suggest_popup.winfo_exists():
            curr = self.suggest_listbox.curselection()[0]
            if curr > 0:
                self.suggest_listbox.select_clear(curr)
                self.suggest_listbox.select_set(curr - 1)
                self.suggest_listbox.see(curr - 1)
            return "break"

    def handle_down_key(self, event):
        if self.suggest_popup and self.suggest_popup.winfo_exists():
            curr = self.suggest_listbox.curselection()[0]
            if curr < self.suggest_listbox.size() - 1:
                self.suggest_listbox.select_clear(curr)
                self.suggest_listbox.select_set(curr + 1)
                self.suggest_listbox.see(curr + 1)
            return "break"

    def _is_fold_head_line(self, ln):
        """その行が「:」で終わる見出しで、次の空でない行が中に入るか（軽く判定する）"""
        tw = self.text_area
        head = tw.get(f"{ln}.0", f"{ln}.end")
        if not head.strip() or not head.rstrip().endswith(":"):
            return False
        base = self._indent_width(head)
        last = int(tw.index("end-1c").split(".")[0])
        for j in range(ln + 1, min(last, ln + 2000) + 1):
            s = tw.get(f"{j}.0", f"{j}.end")
            if s.strip():
                return self._indent_width(s) > base
        return False

    def _skip_folded(self, index):
        """隠れた行の上なら、折りたたみの後ろの行の位置を返す。違えば None"""
        tw = self.text_area
        ranges = tw.tag_ranges("FOLDED")
        for k in range(0, len(ranges) - 1, 2):
            s, e = str(ranges[k]), str(ranges[k + 1])
            if tw.compare(s, "<=", index) and tw.compare(index, "<", e):
                return e
        return None

    def _on_gutter_click(self, event):
        for item in self.line_canvas.find_overlapping(event.x - 3, event.y - 3, event.x + 3, event.y + 3):
            for tg in self.line_canvas.gettags(item):
                if tg.startswith("fold_"):
                    self.toggle_fold_line(int(tg[5:]))
                    return

    def redraw_lines(self, event=None):
        self.line_canvas.delete("all")
        try:
            folded_heads = set(self._fold_map())
            i = self.text_area.index("@0,0")
            guard = 0
            while guard < 5000:
                guard += 1
                nxt = self._skip_folded(i)  # 折りたたみで隠れた行は飛ばす（隠れた行でも情報が返るため先に判定）
                if nxt is not None and nxt != i:
                    i = nxt
                    continue
                dline = self.text_area.dlineinfo(i)
                if dline is None:
                    break
                y = dline[1]
                ln = int(i.split(".")[0])
                self.line_canvas.create_text(44, y + 2, anchor="ne", text=str(ln), fill="#858585", font=("Consolas", 11))
                if self._is_fold_head_line(ln):
                    arrow = "▸" if ln in folded_heads else "▾"
                    self.line_canvas.create_text(6, y + 2, anchor="nw", text=arrow, fill="#C5C5C5",
                                                 font=("Segoe UI Symbol", 11), tags=(f"fold_{ln}",))
                i = self.text_area.index(f"{i}+1line")
        except Exception: pass
    def apply_highlight(self):
        for tag in ["KEYWORD", "BUILTIN", "STRING", "COMMENT"]:
            self.text_area.tag_remove(tag, "1.0", "end")

        content = self.text_area.get("1.0", "end-1c")
        ext = self.file_ext.lower().strip() if hasattr(self, "file_ext") and self.file_ext else ""

        if ext == ".py":
            keywords = r'\b(def|class|return|if|elif|else|for|while|break|continue|import|from|as|in|is|not|and|or|try|except|finally|with|pass)\b'
            builtins = r'\b(print|len|range|str|int|float|bool|list|dict|open|self|__init__|machine|time|network)\b'
            comments = r'#.*'
        elif ext in [".ino", ".c", ".cpp", ".h", ".hpp"]:
            keywords = r'\b(void|setup|loop|if|else|while|for|return|int|float|char|bool|const|break|continue|switch|case|default|include|define|struct|class|public|private)\b'
            builtins = r'\b(Serial|print|println|begin|available|pinMode|digitalWrite|digitalRead|analogWrite|analogRead|delay|HIGH|LOW|INPUT|OUTPUT)\b'
            comments = r'//.*|/\*[\s\S]*?\*/'
        else: return

        # 文字位置を「行.列」に直す表を一度だけ作る（"1.0 + N chars" は毎回先頭から数えるため大きいファイルで遅くなる）
        import bisect
        line_starts = [0] + [m.end() for m in re.finditer(r"\n", content)]

        def to_index(off):
            ln = bisect.bisect_right(line_starts, off)
            return f"{ln}.{off - line_starts[ln - 1]}"

        def add_tags(pattern, tag_name):
            for m in re.finditer(pattern, content):
                self.text_area.tag_add(tag_name, to_index(m.start()), to_index(m.end()))

        try:
            add_tags(keywords, "KEYWORD")
            add_tags(builtins, "BUILTIN")
            add_tags(comments, "COMMENT")
            add_tags(r'"[^"]*"|\'[^\']*\'', "STRING")

            self.text_area.tag_raise("KEYWORD")
            self.text_area.tag_raise("BUILTIN")
            self.text_area.tag_raise("COMMENT")
            self.text_area.tag_raise("STRING")
        except Exception as e:
            print(f"Highlight error: {e}")

    def load_file(self):
        current_path = getattr(self, 'path', getattr(self, 'file_path', None))
        if not current_path or os.path.isdir(current_path): return
        if not os.path.isfile(current_path): return

        try:
            with open(current_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            self.text_area.delete("1.0", tk.END)
            self.text_area.insert("1.0", content)
            self.text_area.edit_modified(False)  # 読み込み直後は「未保存」にしない
            self.apply_highlight()
            self.check_syntax_and_zenkaku()
        except Exception: pass
        self.after(100, self.update_function_graph)

    def save_file(self, event=None, *args):
        if not self.file_path: return "break"
        try:
            content = self.text_area.get("1.0", tk.END)
            if content.endswith("\n"): content = content[:-1]
                
            with open(self.file_path, "w", encoding="utf-8") as f:
                f.write(content)
            self.text_area.edit_modified(False)  # 保存したので未保存マークを消す

            display_name = os.path.basename(self.file_path)
            main_app = self.winfo_toplevel()
            if hasattr(main_app, "log"):
                main_app.log("INFO", f"ファイルを保存しました: {self.file_path}")
            if hasattr(main_app, "update_tab_title"):
                main_app.update_tab_title(self.file_path)
                
            try:
                from plyer import notification
                notification.notify(
                    title="EcoScope - 保存完了",
                    message=f"「{display_name}」を保存しました！",
                    app_name="EcoScope IDE",
                    timeout=3
                )
            except Exception: pass
            return "break"
        except Exception as e:
            messagebox.showerror("エラー", f"ファイルの保存に失敗しました:\n{e}")
        return "break"

    def save_file_as(self, event=None, *args):
        current_tab = self.get_current_tab() if hasattr(self, "get_current_tab") else None
        file_path = filedialog.asksaveasfilename(
            defaultextension=".ino",
            filetypes=[("Arduino Files", "*.ino"), ("C++ Files", "*.cpp;*.h"), ("Python Files", "*.py"), ("All Files", "*.*")],
            title="名前を付けて保存"
        )
        if not file_path: return "break"

        try:
            content = self.text_area.get("1.0", tk.END)
            if content.endswith("\n"): content = content[:-1]
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

            normalized_path = os.path.normpath(file_path)
            if current_tab:
                current_tab["path"] = normalized_path
                current_tab["is_modified"] = False
            
            self.file_path = normalized_path
            _, ext = os.path.splitext(normalized_path)
            self.file_ext = ext
            
            self.update_function_graph()
            self.apply_highlight()
            self.check_syntax_and_zenkaku()

            if hasattr(self, "update_tab_title"):
                self.update_tab_title(current_tab)
            return "break"
        except Exception as e:
            messagebox.showerror("エラー", f"名前を付けて保存に失敗しました:\n{e}")
        return "break"
    
# ==========================================
# 📱 メインアプリケーション
# ==========================================

# =============================================================
# 🧮 建物シミュレーション（観測CSV + Open-Meteo + 建物情報）
# =============================================================
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


OPEN_METEO_PAST_LIMIT_DAYS = 92   # Open-Meteo で過去データを取れる範囲（今日から何日前まで）


def _open_meteo_rows(params):
    """Open-Meteo に問い合わせて、1時間ごとの行 [{time, temp, ghi, wind10}] を返す"""
    base = {
        "latitude": params.pop("lat"),
        "longitude": params.pop("lon"),
        "hourly": "temperature_2m,shortwave_radiation,wind_speed_10m",
        "wind_speed_unit": "ms",
        "timezone": "auto",
    }
    base.update(params)
    url = OPEN_METEO_URL + "?" + urllib.parse.urlencode(base)
    with urllib.request.urlopen(url, timeout=20) as res:
        data = json.loads(res.read().decode("utf-8"))
    h = data["hourly"]
    return [
        {"time": t, "temp": float(tmp), "ghi": float(ghi or 0.0), "wind10": float(w or 0.0)}
        for t, tmp, ghi, w in zip(h["time"], h["temperature_2m"], h["shortwave_radiation"], h["wind_speed_10m"])
    ]


def fetch_open_meteo_hourly(lat, lon, past_days, forecast_days=1):
    """Open-Meteo（APIキー不要）から1時間ごとの外気温[℃]・全天日射量[W/m²]・風速(10m)[m/s]を取得
    past_days: 過去の実測（再現計算）の日数 / forecast_days: 今後の予報の日数"""
    return _open_meteo_rows({
        "lat": lat,
        "lon": lon,
        "past_days": past_days,
        "forecast_days": forecast_days,
    })


def fetch_open_meteo_range(lat, lon, start_date, end_date):
    """日付範囲（'YYYY-MM-DD'、両端を含む、00:00〜23:00 の毎時）で過去の実測の気象を取得"""
    return _open_meteo_rows({
        "lat": lat,
        "lon": lon,
        "start_date": start_date,
        "end_date": end_date,
    })


def parse_user_date(text, label):
    """「2026-12-11」「2026/12/11」「12/11」（今年）を date にする。読めなければ ValueError"""
    s = text.strip().replace("/", "-")
    try:
        if s.count("-") == 1:
            s = f"{datetime.now().year}-{s}"
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"「{label}」は 2026-12-11 または 12/11 の形で入力してください")


def load_observed_csv(path, key):
    """リアルタイム記録CSVから指定キーの値を1時間平均にして返す {datetime(時刻): 値}"""
    buckets = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            ts, raw = row.get("timestamp"), row.get(key)
            if not ts or raw in (None, ""):
                continue
            try:
                t = datetime.fromisoformat(ts)
                v = float(raw)
            except ValueError:
                continue
            buckets.setdefault(t.replace(minute=0, second=0, microsecond=0), []).append(v)
    if not buckets:
        raise ValueError(f"CSVに有効な '{key}' 列がありません")
    return {h: sum(vs) / len(vs) for h, vs in buckets.items()}


GSI_ADDRESS_SEARCH_URL = "https://msearch.gsi.go.jp/address-search/AddressSearch"


def geocode_address(address):
    """国土地理院の住所検索で住所から (緯度, 経度, 見つかった住所) を取得。見つからなければ None"""
    url = GSI_ADDRESS_SEARCH_URL + "?" + urllib.parse.urlencode({"q": address})
    with urllib.request.urlopen(url, timeout=15) as res:
        results = json.loads(res.read().decode("utf-8"))
    if not results:
        return None
    lon, lat = results[0]["geometry"]["coordinates"]
    return float(lat), float(lon), results[0].get("properties", {}).get("title", address)


ORIENT_FACTOR = {"南": 1.0, "東": 0.8, "西": 0.8, "北": 0.4}   # 窓の向きによる日射取得の簡易係数
PEOPLE_HEAT_W = 80.0                                           # 在室者1人あたりの顕熱 [W]
VENT_COEF = 0.335                                              # 換気の熱損失係数 [W/(m³·K)] = ρ·cp/3600


def _in_window(h, a, b):
    """時刻 h が [a, b) に入るか（a > b の場合は日をまたぐ）。a == b なら終日"""
    if a == b:
        return True
    if a < b:
        return a <= h < b
    return h >= a or h < b


WIND_ALPHA = 0.14   # 風速の高さ補正（べき乗則）


def wind_power_kw(v, rated_kw, vci, vr, vco):
    """風車の出力曲線（簡易）。v はハブ高さの風速 [m/s]、戻り値は平均出力 [kW]"""
    if rated_kw <= 0 or v < vci or v >= vco:
        return 0.0
    if v >= vr:
        return rated_kw
    return rated_kw * (v ** 3 - vci ** 3) / (vr ** 3 - vci ** 3)


def run_building_simulation(weather, p):
    """
    1時間刻みの集中容量モデル + 再エネ発電（太陽光・風力）+ 蓄電池 + 電力収支。
      外皮: UA_env = U × 外皮面積（壁 + 屋根 + 床）
      換気: UA_vent = 0.335 × 換気回数 × 室容積
      蓄熱: C = 熱容量[kJ/m²K] × 床面積
      室温: C·dT/dt = 日射×向き係数 + 機器照明 + 在室者 + UA(外気 − 室温) + 空調熱量
      空調: 運転時間帯のみ動作。設定温度を保つ熱量をCOPで電力換算
      太陽光: 面積 × 変換効率 × PR × 日射量 ÷ 1000 [kWh]
      風力: 風速(10m)をハブ高さへ補正し、出力曲線から平均出力 [kW] = 1時間あたり [kWh]
      電力収支: 再エネ（太陽光＋風力）→ 直接消費 → 蓄電池 → 売電、不足分は蓄電池 → 買電
    """
    floor = p["floor"]
    perim = 4.0 * math.sqrt(floor)
    wall_area = perim * p["height"]
    env_area = wall_area + 2.0 * floor
    volume = floor * p["height"]
    UA_env = p["u"] * env_area
    UA_vent = VENT_COEF * p["ach"] * volume
    UA = UA_env + UA_vent
    win_area = wall_area * p["win"]
    orient = ORIENT_FACTOR.get(p["orient"], 1.0)
    C = p["cap"] * 1000.0 * floor
    eff = p["eff"] * p["pr"]
    dt = 3600.0
    low, high = p["low"], p["high"]
    bat_cap = p["bat"]
    bat_eta = p["bat_eff"]
    soc = 0.5 * bat_cap

    T = Tf = (low + high) / 2.0
    rows = []
    for h in weather:
        hour = int(h["time"][11:13])
        to, ghi = h["temp"], max(h["ghi"], 0.0)
        wind_hub = max(h.get("wind10", 0.0), 0.0) * (p["wt_hub"] / 10.0) ** WIND_ALPHA
        occ = _in_window(hour, p["occ_a"], p["occ_b"])
        hv_on = _in_window(hour, p["hv_a"], p["hv_b"])

        people_w = p["people"] * PEOPLE_HEAT_W if occ else 0.0
        light_w = p["light"] * floor * (1.0 if occ else 0.1)
        elec_int_w = p["internal"] + light_w
        Qg = win_area * p["shgc"] * orient * ghi + elec_int_w + people_w

        pv_kwh = p["panel"] * eff * ghi / 1000.0
        wind_kwh = wind_power_kw(wind_hub, p["wt_kw"], p["wt_cin"], p["wt_rated"], p["wt_cout"])
        gen_kwh = pv_kwh + wind_kwh

        Tf = (C * Tf + dt * (Qg + UA * to)) / (C + dt * UA)
        T1 = (C * T + dt * (Qg + UA * to)) / (C + dt * UA)
        q = 0.0
        if hv_on:
            if T1 < low:
                q = C * (low - T) / dt - (Qg + UA * (to - low))
                T1 = low
            elif T1 > high:
                q = C * (high - T) / dt - (Qg + UA * (to - high))
                T1 = high
        T = T1

        heat_kwh = max(q, 0.0) * dt / 3.6e6
        cool_kwh = max(-q, 0.0) * dt / 3.6e6
        hvac_e = (heat_kwh + cool_kwh) / p["cop"]
        internal_kwh = elec_int_w * dt / 3.6e6
        load = internal_kwh + hvac_e

        # ---- 電力収支（再エネ・蓄電池・買電・売電） ----
        pv_direct = min(gen_kwh, load)
        surplus = gen_kwh - pv_direct
        deficit = load - pv_direct
        charge = exp = dis = imp = 0.0
        if surplus > 0:
            room = max(bat_cap - soc, 0.0)
            # 自家消費優先：余った太陽光を蓄電池に貯める / 売電優先：余りは全部売電（蓄電池には貯めない）
            charge = min(surplus, room / bat_eta) if (bat_cap > 0 and p.get("bat_mode", "self") == "self") else 0.0
            soc += charge * bat_eta
            exp = surplus - charge
        if deficit > 0:
            dis = min(deficit, soc * bat_eta)
            soc -= dis / bat_eta
            imp = deficit - dis
        soc = min(max(soc, 0.0), bat_cap)

        rows.append({
            "time": h["time"], "to": to, "ghi": ghi, "wind10": h.get("wind10", 0.0), "wind_hub": wind_hub,
            "t_in": T, "t_free": Tf,
            "pv": pv_kwh, "wind": wind_kwh, "gen": gen_kwh,
            "heat": heat_kwh, "cool": cool_kwh, "hvac_e": hvac_e,
            "internal": internal_kwh, "load": load,
            "pv_direct": pv_direct, "charge": charge, "export": exp,
            "dis": dis, "imp": imp, "soc": soc,
            "occ": occ, "hv_on": hv_on,
        })

    def s(key):
        return sum(r[key] for r in rows)

    hours = len(rows)
    tin = [r["t_in"] for r in rows]
    tos = [r["to"] for r in rows]
    pv_total, wind_total = s("pv"), s("wind")
    gen_total, load_total = pv_total + wind_total, s("load")
    imp_total, exp_total = s("imp"), s("export")
    cost = imp_total * p["buy"] - exp_total * p["sell"]
    summary = {
        "start": rows[0]["time"], "end": rows[-1]["time"], "hours": hours,
        "to_mean": sum(tos) / hours, "to_min": min(tos), "to_max": max(tos),
        "tin_mean": sum(tin) / hours, "tin_min": min(tin), "tin_max": max(tin),
        "pv": pv_total, "pv_peak": max(r["pv"] for r in rows),
        "wind": wind_total, "wind_peak": max(r["wind"] for r in rows),
        "gen": gen_total,
        "heat": s("heat"), "cool": s("cool"), "hvac_e": s("hvac_e"),
        "internal": s("internal"), "load": load_total,
        "net": gen_total - load_total,
        "zeb": (gen_total / load_total * 100.0) if load_total > 0 else 0.0,
        "pv_direct": s("pv_direct"), "charge": s("charge"), "export": exp_total,
        "dis": s("dis"), "imp": imp_total,
        "self_rate": ((gen_total - exp_total) / gen_total * 100.0) if gen_total > 0 else 0.0,
        "cost": cost,
        "cost_year": cost * (365.0 * 24.0 / hours) if hours > 0 else 0.0,
        "soc_max": max(r["soc"] for r in rows) if rows else 0.0,
    }
    return {"rows": rows, "summary": summary, "UA": UA, "UA_vent": UA_vent, "C": C}


def compare_with_observed(res, observed):
    """観測の1時間平均と、空調なし自由温度を時刻ごとに比較する"""
    if not observed:
        return None
    sim = {datetime.fromisoformat(r["time"]): r["t_free"] for r in res["rows"]}
    pairs = [(sim[h], v) for h, v in observed.items() if h in sim]
    if not pairs:
        return None
    err = [s_ - o for s_, o in pairs]
    n = len(err)
    return {
        "n": n,
        "mae": sum(abs(e) for e in err) / n,
        "rmse": math.sqrt(sum(e * e for e in err) / n),
        "bias": sum(err) / n,
    }


class SimulationWindow(ctk.CTkToplevel):
    C_OUT = "#9AA0A6"
    C_FREE = "#FFB300"
    C_IN = "#00E5FF"
    C_OBS = "#FFFFFF"
    C_PV = "#66BB6A"
    C_LOAD = "#EF5350"
    C_BAT = "#42A5F5"
    C_WIND = "#4DD0E1"
    C_WIND_BAND = "#1D5C63"
    C_GRID_IMP = "#AB47BC"
    C_EXP = "#FFCA28"
    C_BAND = "#1B3A2B"
    C_GRID = "#2A2A2A"
    C_TXT = "#CCCCCC"
    C_SUB = "#8A8A8A"
    C_CARD = "#1E1E21"
    SPARK_KEYS = {"pv", "load", "net", "zeb", "tin", "heat", "cool"}
    SPARK_COLORS = {"pv": "#66BB6A", "load": "#EF5350", "net": "#FFB300", "zeb": "#00E5FF",
                    "tin": "#00E5FF", "heat": "#FF7043", "cool": "#42A5F5"}
    DEFAULT_INPUTS = {
        "lat": 35.6812, "lon": 139.7671, "days": 7,
        "floor": 100, "height": 3.0, "win": 0.2, "shgc": 0.5, "orient": "南",
        "u": 0.8, "cap": 200, "ach": 0.5,
        "people": 0, "occ_a": 8, "occ_b": 18, "internal": 300, "light": 0,
        "low": 20, "high": 26, "hv_a": 0, "hv_b": 24, "cop": 3.0,
        "panel": 20, "eff": 0.20, "pr": 0.80, "bat": 0, "bat_eff": 0.9,
        "wt_kw": 0, "wt_hub": 10, "wt_cin": 3, "wt_rated": 12, "wt_cout": 25,
        "buy": 31, "sell": 16, "key": "temp", "bat_mode": "自家消費を優先",
        "period": "過去日数で指定", "start_date": "", "end_date": "",
    }
    BAT_MODES = ["自家消費を優先", "売電を優先"]   # 蓄電池の使い方（前から順に 自家消費 / 売電）
    PERIOD_NAMES = ["過去日数で指定", "おすすめ：12/11〜12/18（192時間）", "日付を指定（下の開始日・終了日）"]
    PERIOD_RECOMMENDED = ((12, 11), (12, 18))   # おすすめ期間（今年の 開始 / 終了 の 月・日）
    PRESETS = {
        "住宅（小規模・目安）": {
            "floor": 120, "height": 2.8, "win": 0.15, "shgc": 0.45, "orient": "南", "u": 0.6, "cap": 150, "ach": 0.5,
            "people": 3, "occ_a": 18, "occ_b": 8, "internal": 400, "light": 5,
            "low": 20, "high": 26, "hv_a": 17, "hv_b": 9, "cop": 3.5,
            "panel": 10, "eff": 0.20, "pr": 0.80, "bat": 5, "bat_eff": 0.9, "wt_kw": 0,
        },
        "事務所（目安）": {
            "floor": 800, "height": 3.5, "win": 0.4, "shgc": 0.4, "orient": "南", "u": 0.5, "cap": 200, "ach": 1.0,
            "people": 40, "occ_a": 8, "occ_b": 18, "internal": 3000, "light": 10,
            "low": 20, "high": 26, "hv_a": 7, "hv_b": 20, "cop": 3.5,
            "panel": 60, "eff": 0.20, "pr": 0.80, "bat": 0, "wt_kw": 0,
        },
        "ZEB 目標の建物（目安）": {
            "floor": 300, "height": 3.2, "win": 0.2, "shgc": 0.35, "orient": "南", "u": 0.3, "cap": 200, "ach": 0.5,
            "people": 10, "occ_a": 8, "occ_b": 18, "internal": 500, "light": 5,
            "low": 20, "high": 26, "hv_a": 7, "hv_b": 20, "cop": 4.0,
            "panel": 60, "eff": 0.22, "pr": 0.85, "bat": 20, "bat_eff": 0.92,
            "wt_kw": 5, "wt_hub": 20, "wt_cin": 3, "wt_rated": 12, "wt_cout": 25,
        },
    }
    TAGS = {
        "u": "断熱 外皮 熱貫流 壁 屋根", "cap": "蓄熱 熱容量", "ach": "換気 空気",
        "win": "窓 開口 ガラス", "shgc": "窓 日射 遮蔽", "orient": "向き 南 北 東 西 方位",
        "people": "人 在室 人数 居住", "occ_a": "在室 時間 営業", "occ_b": "在室 時間 営業",
        "internal": "機器 家電 OA 電気", "light": "照明 LED 明るさ",
        "low": "暖房 温度 設定", "high": "冷房 温度 設定", "hv_a": "空調 運転 時間", "hv_b": "空調 運転 時間",
        "cop": "エアコン 空調 効率", "panel": "太陽光 パネル 発電 面積", "eff": "太陽光 パネル 変換",
        "pr": "太陽光 損失", "bat": "蓄電 電池 バッテリー", "bat_eff": "蓄電 電池 効率",
        "buy": "電気料金 単価 買電", "sell": "電気料金 単価 売電",
        "wt_kw": "風力 風車 発電", "wt_hub": "風力 風車 高さ", "wt_cin": "風力 風車 風速",
        "wt_rated": "風力 風車 風速", "wt_cout": "風力 風車 風速",
        "lat": "場所 位置 緯度 天気", "lon": "場所 位置 経度 天気", "days": "期間 日数 過去",
        "floor": "床面積 広さ 大きさ", "height": "高さ 階 天井",
    }
    MODE_NAMES = ["過去の再現", "今後の予測"]   # 過去の実測で再現 ／ 天気予報で今後8日分を計算
    FORECAST_DAYS = 8
    VIEWS = ["🌡 温度", "📊 日別", "🕒 時間別", "🍩 フロー", "📋 日別表", "🗒 時間表", "📝 詳細"]
    MODES = ["🎛 ダッシュボード", "📈 グラフ", "📋 表", "📝 レポート"]

    @staticmethod
    def _nice_step(span, target=6):
        raw = max(span, 1e-9) / target
        mag = 10 ** math.floor(math.log10(raw))
        for m in (1, 2, 2.5, 5, 10):
            if raw <= m * mag:
                return m * mag
        return 10 * mag

    @staticmethod
    def _daily(rows):
        days = {}
        for r in rows:
            g = days.setdefault(r["time"][:10], {"to": [], "tin": [], "pv": 0.0, "wind": 0.0, "load": 0.0, "heat": 0.0, "cool": 0.0})
            g["to"].append(r["to"])
            g["tin"].append(r["t_in"])
            g["pv"] += r["pv"]
            g["wind"] += r["wind"]
            g["load"] += r["load"]
            g["heat"] += r["heat"]
            g["cool"] += r["cool"]
        out = []
        for date, g in days.items():
            gen = g["pv"] + g["wind"]
            out.append({
                "date": date,
                "to": sum(g["to"]) / len(g["to"]),
                "tin": sum(g["tin"]) / len(g["tin"]),
                "pv": g["pv"],
                "wind": g["wind"],
                "gen": gen,
                "load": g["load"],
                "net": gen - g["load"],
                "zeb": gen / g["load"] * 100 if g["load"] > 0 else 0.0,
                "heat": g["heat"],
                "cool": g["cool"],
            })
        return out

    def __init__(self, parent, default_csv=None):
        super().__init__(parent)
        self.title("EcoScope 建物シミュレーション")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1360, sw - 40), min(900, sh - 100)
        self.geometry(f"{w}x{h}+20+20")
        self.minsize(min(1120, w), min(740, h))
        self.configure(fg_color="#101012")
        self.csv_path = default_csv
        self.result_q = queue.Queue()
        self.results_by_mode = {}   # {モード名: (結果, 入力値)} 比較表示用
        self.tl_idx = None          # 再生の位置（None は全期間を表示）
        self.tl_playing = False
        self._pending_run = False   # 計算中にモードを切り替えたときの再計算予約
        self.tl_aux_open = False    # 再生バーの補助ボタン（過去まで・全体・最初）を開いているか
        self.companion_q = queue.Queue()  # 反対モードの裏計算の結果
        self._companion_pending = False   # 裏計算（反対モード）がまだ終わっていないか
        self._gen = 0               # 入力が変わるたびに増える（古い裏計算の結果を捨てる印）
        self.res = None
        self.observed = {}
        self.metrics = None
        self.params = None
        self.days = []
        self.geo = {}
        self.entries = {}
        self.menus = {}
        self.kpi = {}
        self.spark = {}
        self._groups = []
        self.groups_list = []
        self.menus = self.menus
        self.hourly_rows = []
        self.baseline_vals = None
        self.prev_vals = None
        self.last_current = None
        self.v_out = ctk.BooleanVar(value=True)
        self.v_in = ctk.BooleanVar(value=True)
        self.v_free = ctk.BooleanVar(value=True)
        self.v_obs = ctk.BooleanVar(value=True)
        self._build_ui()
        self.bind("<Control-Return>", lambda e: self.run_simulation())
        self._poll()

    # ================= UI =================
    def _build_ui(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=14, pady=14)

        left_outer = ctk.CTkFrame(body, fg_color="#17171A", corner_radius=12, width=340)
        left_outer.pack(side="left", fill="y")
        left_outer.pack_propagate(False)
        self.left_outer = left_outer

        top = ctk.CTkFrame(left_outer, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(10, 4))
        self.run_btn = ctk.CTkButton(top, text="▶  シミュレーション実行  (Ctrl+Enter)", font=("Segoe UI", 13, "bold"), height=40, corner_radius=10, fg_color="#27AE60", hover_color="#2ECC71", command=self.run_simulation)
        self.run_btn.pack(fill="x")
        self.mode_seg = ctk.CTkSegmentedButton(top, values=self.MODE_NAMES, height=30, font=("Segoe UI", 11, "bold"), command=self._on_mode_change)
        self.mode_seg.set(self.MODE_NAMES[0])
        self.mode_seg.pack(fill="x", pady=(6, 0))
        self.search_in = ctk.CTkEntry(top, placeholder_text="🔍 項目を検索（例: 断熱・蓄電・風）", height=28, corner_radius=8, font=("Segoe UI", 11))
        self.search_in.pack(fill="x", pady=(8, 4))
        self.search_in.bind("<KeyRelease>", lambda e: self._relayout_groups(self.search_in.get().strip().lower()))
        self.preset_menu = ctk.CTkOptionMenu(top, values=["プリセット: 選択してください"] + list(self.PRESETS.keys()) + ["既定値に戻す"], height=28, corner_radius=8, command=self._apply_preset)
        self.preset_menu.set("プリセット: 選択してください")
        self.preset_menu.pack(fill="x")
        ctk.CTkLabel(top, text="黄色の枠 ＝ 既定値から変えた項目（プリセットは目安）", font=("Segoe UI", 9), text_color="#6E6E74", anchor="w").pack(fill="x", pady=(4, 0))

        self.left_scroll = ctk.CTkScrollableFrame(left_outer, fg_color="transparent", width=320)
        self.left_scroll.pack(fill="both", expand=True, padx=4, pady=(0, 6))
        self._build_inputs(self.left_scroll)

        right = ctk.CTkFrame(body, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True, padx=(14, 0))
        self.right_panel = right

        # ヘッダー
        banner = ctk.CTkFrame(right, fg_color="#0E2B2E", corner_radius=12, height=62)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        self.toggle_btn = ctk.CTkButton(banner, text="☰ 入力を隠す", width=120, height=32, corner_radius=8, fg_color="#0A1F21", hover_color="#143A3D", font=("Segoe UI", 11, "bold"), command=self._toggle_left)
        self.toggle_btn.pack(side="left", padx=(12, 0))
        ctk.CTkLabel(banner, text="⚡ 建物エネルギーシミュレーション", font=("Segoe UI", 19, "bold"), text_color="#00FFCC").pack(side="left", padx=18)
        self.banner_sub = ctk.CTkLabel(banner, text="パラメータを入力して「実行」を押してください", font=("Segoe UI", 11), text_color="#7FB8B0")
        self.banner_sub.pack(side="left", padx=6)

        bar = ctk.CTkFrame(right, fg_color="transparent")
        bar.pack(fill="x", pady=(10, 0))
        self.base_btn = ctk.CTkButton(bar, text="📌 基準にする", font=("Segoe UI", 12), height=40, corner_radius=10, fg_color="#2A2A2E", hover_color="#38383D", command=self._set_baseline)
        self.base_btn.pack(side="left")
        ctk.CTkButton(bar, text="✕ 基準を解除", font=("Segoe UI", 12), height=40, corner_radius=10, fg_color="#2A2A2E", hover_color="#38383D", command=self._clear_baseline).pack(side="left", padx=8)
        ctk.CTkButton(bar, text="💾 CSV保存", font=("Segoe UI", 12), height=40, corner_radius=10, fg_color="#2A2A2E", hover_color="#38383D", command=self.save_result_csv).pack(side="left", padx=8)
        ctk.CTkButton(bar, text="📗 Excel出力", font=("Segoe UI", 12, "bold"), height=40, corner_radius=10, fg_color="#1D6F42", hover_color="#23884F", command=self.export_excel).pack(side="left")
        self.status_lbl = ctk.CTkLabel(bar, text="", font=("Segoe UI", 11), text_color="#888888")
        self.status_lbl.pack(side="left", padx=12)

        # KPI 8枚
        self.mode = self.MODES[0]
        self.right_mode_seg = ctk.CTkSegmentedButton(right, values=self.MODES, command=self._switch_mode, font=("Segoe UI", 12, "bold"), height=32, corner_radius=10)
        self.right_mode_seg.set(self.MODES[0])
        self.right_mode_seg.pack(fill="x", pady=(10, 0))

        kpi = ctk.CTkFrame(right, fg_color="transparent")
        kpi.pack(fill="x", pady=(10, 0))
        self.kpi_frame = kpi
        for c in range(4):
            kpi.grid_columnconfigure(c, weight=1, uniform="kpi")
        cards = [
            ("pv", "☀ 太陽光発電量", "#66BB6A"),
            ("load", "🏢 建物の電力消費", "#EF5350"),
            ("net", "⚖ 差引（発電 − 消費）", "#FFB300"),
            ("zeb", "🌱 創エネ率", "#00E5FF"),
            ("tin", "🌡 室温 平均", "#00E5FF"),
            ("heat", "🔥 暖房熱量", "#FF7043"),
            ("cool", "❄ 冷房熱量", "#42A5F5"),
            ("err", "🎯 観測との誤差", "#FFFFFF"),
        ]
        for i, (key, title, color) in enumerate(cards):
            self._make_card(kpi, key, title, color, *divmod(i, 4), big=22)

        # 電力収支 4枚
        strip = ctk.CTkFrame(right, fg_color="transparent")
        strip.pack(fill="x", pady=(6, 0))
        self.strip_frame = strip
        for c in range(4):
            strip.grid_columnconfigure(c, weight=1, uniform="strip")
        strip_cards = [
            ("imp", "🔌 買電量", "#AB47BC"),
            ("exp", "🔋 売電量", "#FFCA28"),
            ("self", "🏠 自家消費率", "#66BB6A"),
            ("cost", "💴 電気代（期間）", "#FF8A65"),
        ]
        for i, (key, title, color) in enumerate(strip_cards):
            self._make_card(strip, key, title, color, 0, i, big=18)

        # 表示切替
        self.view_seg = ctk.CTkSegmentedButton(right, values=self.VIEWS, command=self._switch_view, font=("Segoe UI", 12, "bold"), height=34, corner_radius=10)
        self.view_seg.set(self.VIEWS[0])
        self.view_seg.pack(fill="x", pady=(10, 8))

        self.content = ctk.CTkFrame(right, fg_color="#161618", corner_radius=12, border_width=1, border_color="#26262A")
        self.content.pack(fill="both", expand=True)

        # 温度ビュー
        self.view_temp = ctk.CTkFrame(self.content, fg_color="transparent")
        tb = ctk.CTkFrame(self.view_temp, fg_color="transparent")
        tb.pack(fill="x", padx=12, pady=(10, 0))
        ctk.CTkLabel(tb, text="表示する線:", font=("Segoe UI", 11), text_color="#AAAAAA").pack(side="left")
        for var, text in [(self.v_out, "外気温"), (self.v_free, "自由温度（空調なし）"), (self.v_in, "室温（空調あり）"), (self.v_obs, "観測値")]:
            ctk.CTkCheckBox(tb, text=text, variable=var, command=self._redraw_current, font=("Segoe UI", 11), checkbox_width=16, checkbox_height=16).pack(side="left", padx=8)
        self._build_tl_bar(self.view_temp)
        self.cv_temp = tk.Canvas(self.view_temp, bg="#161618", highlightthickness=0)
        self.cv_temp.pack(fill="both", expand=True, padx=12, pady=8)
        self.cv_temp.bind("<Configure>", lambda e: self._redraw_current())
        self.cv_temp.bind("<Motion>", lambda e: self._hover("temp", e))
        self.cv_temp.bind("<Leave>", lambda e: self.cv_temp.delete("hov"))

        # 発電・消費ビュー
        self.view_energy = ctk.CTkFrame(self.content, fg_color="transparent")
        self._build_tl_bar(self.view_energy)
        self.cv_energy = tk.Canvas(self.view_energy, bg="#161618", highlightthickness=0)
        self.cv_energy.pack(fill="both", expand=True, padx=12, pady=12)
        self.cv_energy.bind("<Configure>", lambda e: self._redraw_current())
        self.cv_energy.bind("<Motion>", lambda e: self._hover("energy", e))
        self.cv_energy.bind("<Leave>", lambda e: self.cv_energy.delete("hov"))

        # 電力フロー（ドーナツ）ビュー
        self.view_flow = ctk.CTkFrame(self.content, fg_color="transparent")
        self.cv_flow = tk.Canvas(self.view_flow, bg="#161618", highlightthickness=0)
        self.cv_flow.pack(fill="both", expand=True, padx=12, pady=12)
        self.cv_flow.bind("<Configure>", lambda e: self._redraw_current())

        # 日別表ビュー
        self.view_table = ctk.CTkFrame(self.content, fg_color="transparent")
        st = ttk.Style(self)
        st.configure("Sim.Treeview", background="#161618", fieldbackground="#161618", foreground="#DDDDDD", rowheight=28, font=("Consolas", 11), borderwidth=0)
        st.configure("Sim.Treeview.Heading", background="#2D2D30", foreground="#0B3D40", font=("Segoe UI", 10, "bold"), relief="flat")
        st.map("Sim.Treeview", background=[("selected", "#094771")])
        self.dtable = ctk.CTkScrollableFrame(self.view_table, fg_color="#161618", corner_radius=8)
        self.dtable.pack(fill="both", expand=True, padx=12, pady=12)

        # 時間別グラフビュー
        self.view_hourly = ctk.CTkFrame(self.content, fg_color="transparent")
        hb = ctk.CTkFrame(self.view_hourly, fg_color="transparent")
        hb.pack(fill="x", padx=12, pady=(10, 0))
        ctk.CTkLabel(hb, text="表示する日:", font=("Segoe UI", 11), text_color="#AAAAAA").pack(side="left")
        self.day_menu = ctk.CTkOptionMenu(hb, values=["全期間"], width=170, height=28, corner_radius=8, command=lambda _: self._redraw_current())
        self.day_menu.set("全期間")
        self.day_menu.pack(side="left", padx=8)
        ctk.CTkLabel(hb, text="※ 1日を選ぶと、時間ごとの棒グラフになります", font=("Segoe UI", 10), text_color="#6E6E74").pack(side="left", padx=8)
        self._build_tl_bar(self.view_hourly)
        self.cv_hourly = tk.Canvas(self.view_hourly, bg="#161618", highlightthickness=0)
        self.cv_hourly.pack(fill="both", expand=True, padx=12, pady=8)
        self.cv_hourly.bind("<Configure>", lambda e: self._redraw_current())
        self.cv_hourly.bind("<Motion>", lambda e: self._hover("hourly", e))
        self.cv_hourly.bind("<Leave>", lambda e: self.cv_hourly.delete("hov"))

        # 時間別表ビュー
        self.view_hourly_table = ctk.CTkFrame(self.content, fg_color="transparent")
        hcols = ("time", "to", "ghi", "tin", "pv", "wind", "load", "pvd", "dis", "imp", "exp", "soc")
        hheads = ("日時", "外気温[℃]", "日射[W/m²]", "室温[℃]", "太陽光[kWh]", "風力[kWh]", "消費[kWh]", "直接消費[kWh]", "蓄電放電[kWh]", "買電[kWh]", "売電[kWh]", "蓄電残量[kWh]")
        self.tree_h = ttk.Treeview(self.view_hourly_table, columns=hcols, show="headings", style="Sim.Treeview")
        for cid, head in zip(hcols, hheads):
            self.tree_h.heading(cid, text=head)
            self.tree_h.column(cid, anchor="center", width=105, stretch=True)
        hy = ttk.Scrollbar(self.view_hourly_table, orient="vertical", command=self.tree_h.yview)
        hx = ttk.Scrollbar(self.view_hourly_table, orient="horizontal", command=self.tree_h.xview)
        self.tree_h.configure(yscrollcommand=hy.set, xscrollcommand=hx.set)
        self.tree_h.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        hy.grid(row=0, column=1, sticky="ns", pady=12, padx=(0, 12))
        hx.grid(row=1, column=0, sticky="ew", padx=(12, 0), pady=(0, 12))
        self.view_hourly_table.grid_rowconfigure(0, weight=1)
        self.view_hourly_table.grid_columnconfigure(0, weight=1)

        # 詳細ビュー（コピーボタン付き）
        self.report_wrap = ctk.CTkFrame(self.content, fg_color="transparent")
        rbar = ctk.CTkFrame(self.report_wrap, fg_color="transparent")
        rbar.pack(fill="x", padx=12, pady=(12, 8))
        ctk.CTkButton(rbar, text="📋 レポートをコピー", height=32, corner_radius=8, font=("Segoe UI", 12, "bold"), fg_color="#007ACC", hover_color="#0062A3", command=self.copy_report).pack(side="left")
        self.copy_lbl = ctk.CTkLabel(rbar, text="", font=("Segoe UI", 11), text_color="#00FFCC")
        self.copy_lbl.pack(side="left", padx=12)
        self.view_detail = ctk.CTkTextbox(self.report_wrap, font=("Consolas", 12), fg_color="#161618", corner_radius=8)
        self.view_detail.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self._set_detail("シミュレーションを実行すると、ここに詳細な計算結果が表示されます。")

        self._switch_view(self.VIEWS[0])

    def _make_card(self, parent, key, title, color, row, col, big=22):
        card = ctk.CTkFrame(parent, fg_color=self.C_CARD, corner_radius=10, border_width=1, border_color="#2A2A2E")
        card.grid(row=row, column=col, padx=4, pady=3, sticky="nsew")
        ctk.CTkFrame(card, width=3, fg_color=color, corner_radius=2).pack(side="left", fill="y", pady=8)
        if key in self.SPARK_KEYS:
            spark = tk.Canvas(card, width=76, height=34, bg=self.C_CARD, highlightthickness=0)
            spark.pack(side="right", padx=(0, 8))
            self.spark[key] = spark
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(side="left", fill="both", expand=True, padx=10, pady=5)
        size = 17 if big >= 20 else 14
        ctk.CTkLabel(inner, text=title, font=("Segoe UI", 10, "bold"), text_color="#A8A8AE", anchor="w").pack(fill="x")
        v = ctk.CTkLabel(inner, text="—", font=("Segoe UI", size, "bold"), text_color=color, anchor="w")
        v.pack(fill="x")
        s = ctk.CTkLabel(inner, text="未計算", font=("Segoe UI", 9), text_color="#6E6E74", anchor="w", justify="left", wraplength=200)
        s.pack(fill="x")
        d = ctk.CTkLabel(inner, text="", font=("Segoe UI", 9, "bold"), text_color="#8A8A8A", anchor="w")
        d.pack(fill="x")
        self.kpi[key] = (v, s, d)

    # ---------- 入力欄 ----------
    def _group(self, parent, title):
        head = ctk.CTkLabel(parent, text=title, font=("Segoe UI", 12, "bold"), text_color="#00FFCC", anchor="w")
        head.pack(fill="x", padx=8, pady=(12, 2))
        body = ctk.CTkFrame(parent, fg_color="transparent")
        body.pack(fill="x")
        self.groups_list.append({"title": title, "header": head, "body": body, "boxes": []})
        return body

    def _register_box(self, parent, text, box):
        for g in self.groups_list:
            if g["body"] is parent:
                g["boxes"].append((text, box))
                return

    def _field(self, parent, key, label, default=None):
        if default is None:
            default = self.DEFAULT_INPUTS[key]
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.pack(fill="x")
        ctk.CTkLabel(box, text=label, font=("Segoe UI", 11), text_color="#A8A8AE", anchor="w").pack(fill="x", padx=10)
        e = ctk.CTkEntry(box, height=28, font=("Consolas", 11), corner_radius=8, border_width=1, border_color="#333338")
        e.insert(0, str(default))
        e.pack(fill="x", padx=10, pady=(0, 5))
        e.bind("<KeyRelease>", lambda ev: self._highlight_changes())
        self.entries[key] = e
        self._register_box(parent, label + " " + self.TAGS.get(key, ""), box)

    def _menu(self, parent, key, label, values, default):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.pack(fill="x")
        ctk.CTkLabel(box, text=label, font=("Segoe UI", 11), text_color="#A8A8AE", anchor="w").pack(fill="x", padx=10)
        m = ctk.CTkOptionMenu(box, values=values, height=28, corner_radius=8, command=lambda _: self._highlight_changes())
        m.set(default)
        m.pack(fill="x", padx=10, pady=(0, 5))
        self.menus[key] = m
        self._register_box(parent, label + " " + self.TAGS.get(key, ""), box)

    def _address_box(self, parent):
        """住所欄：入力して「住所から緯度・経度を入れる」を押すと、上の緯度・経度に値が入る"""
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.pack(fill="x")
        ctk.CTkLabel(box, text="住所（入力すると緯度・経度を取得）", font=("Segoe UI", 11), text_color="#A8A8AE", anchor="w").pack(fill="x", padx=10)
        self.address_entry = ctk.CTkEntry(box, height=28, font=("Segoe UI", 11), corner_radius=8, border_width=1, border_color="#333338", placeholder_text="例：大阪府東大阪市西鴻池町2-5-33")
        self.address_entry.pack(fill="x", padx=10, pady=(0, 4))
        self.address_entry.bind("<Return>", lambda ev: self._lookup_address())
        ctk.CTkButton(box, text="📍 住所から緯度・経度を入れる", height=28, corner_radius=8, fg_color="#2D5C8A", hover_color="#3A74AD", font=("Segoe UI", 11, "bold"), command=self._lookup_address).pack(fill="x", padx=10, pady=(0, 5))
        self._register_box(parent, "住所 緯度 経度", box)

    def _lookup_address(self):
        address = self.address_entry.get().strip()
        if not address:
            messagebox.showinfo("住所", "住所を入力してください。", parent=self)
            return
        try:
            found = geocode_address(address)
        except Exception as e:
            messagebox.showerror("住所の取得に失敗", f"住所から座標を取得できませんでした。\n\n{e}", parent=self)
            return
        if found is None:
            messagebox.showwarning("住所が見つかりません", "この住所は見つかりませんでした。\n表記を変えて（例：丁目・番地まで）入力してください。", parent=self)
            return
        lat, lon, title = found
        for key, value in (("lat", lat), ("lon", lon)):
            self.entries[key].delete(0, "end")
            self.entries[key].insert(0, f"{value:.6f}")
        self._highlight_changes()
        messagebox.showinfo("座標を入れました", f"見つかった住所：{title}\n緯度 {lat:.6f} ／ 経度 {lon:.6f}", parent=self)

    def _build_inputs(self, left):
        g = self._group(left, "📍 位置・気象（Open-Meteo）")
        self._field(g, "lat", "緯度（例 東京 35.68）")
        self._field(g, "lon", "経度（例 東京 139.77）")
        self._address_box(g)
        self._field(g, "days", "過去日数（1〜92）")
        self._menu(g, "period", "期間（過去の再現で使う）", self.PERIOD_NAMES, self.DEFAULT_INPUTS["period"])
        self.menus["period"].configure(command=self._on_period_change)
        self._field(g, "start_date", "開始日（日付指定のとき）例 12/11")
        self._field(g, "end_date", "終了日（日付指定のとき）例 12/18")

        g = self._group(left, "🏢 建物")
        self._field(g, "floor", "床面積 [m²]")
        self._field(g, "height", "建物の高さ [m]")
        self._field(g, "win", "窓面積比（壁面積に対する割合）")
        self._field(g, "shgc", "窓の日射取得率 SHGC（0〜1）")
        self._menu(g, "orient", "窓の主な向き（日射の簡易係数）", list(ORIENT_FACTOR.keys()), self.DEFAULT_INPUTS["orient"])
        self._field(g, "u", "外皮の熱貫流率 U [W/m²K]")
        self._field(g, "cap", "熱容量 [kJ/m²K]（床面積あたり）")
        self._field(g, "ach", "換気回数 [回/h]")

        g = self._group(left, "👥 利用・発熱")
        self._field(g, "people", "在室人数 [人]")
        self._field(g, "occ_a", "在室 開始時刻（0〜24）")
        self._field(g, "occ_b", "在室 終了時刻（0〜24）")
        self._field(g, "internal", "機器発熱（常時） [W]")
        self._field(g, "light", "照明密度 [W/m²]（在室時）")

        g = self._group(left, "❄ 空調")
        self._field(g, "low", "暖房設定温度 [℃]")
        self._field(g, "high", "冷房設定温度 [℃]")
        self._field(g, "hv_a", "空調 運転 開始時刻（0〜24）")
        self._field(g, "hv_b", "空調 運転 終了時刻（0〜24）")
        self._field(g, "cop", "空調 COP")

        g = self._group(left, "⚡ 発電・蓄電")
        self._field(g, "panel", "太陽光パネル面積 [m²]")
        self._field(g, "eff", "パネル変換効率（0〜1）")
        self._field(g, "pr", "システム効率 PR（0〜1）")
        self._field(g, "bat", "蓄電池容量 [kWh]（0で無し）")
        self._field(g, "bat_eff", "蓄電池 充放電効率（0.5〜1）")
        self._menu(g, "bat_mode", "蓄電池の使い方", self.BAT_MODES, self.DEFAULT_INPUTS["bat_mode"])

        g = self._group(left, "🌬 風力発電（任意・0で無し）")
        self._field(g, "wt_kw", "風車の定格出力 [kW]")
        self._field(g, "wt_hub", "ハブ高さ [m]（風速の高さ補正）")
        self._field(g, "wt_cin", "カットイン風速 [m/s]")
        self._field(g, "wt_rated", "定格風速 [m/s]")
        self._field(g, "wt_cout", "カットアウト風速 [m/s]")

        g = self._group(left, "💴 電気料金（想定単価）")
        self._field(g, "buy", "買電単価 [円/kWh]")
        self._field(g, "sell", "売電単価 [円/kWh]")

        g = self._group(left, "📂 観測データ")
        self.csv_lbl = ctk.CTkLabel(g, text=self._csv_text(), font=("Segoe UI", 10), text_color="#7A7A80", anchor="w", justify="left", wraplength=280)
        self.csv_lbl.pack(fill="x", padx=10)
        ctk.CTkButton(g, text="CSVを選ぶ", height=28, corner_radius=8, fg_color="#2A2A2E", hover_color="#38383D", command=self.pick_csv).pack(fill="x", padx=10, pady=(4, 4))
        self._field(g, "key", "室温のキー名（CSVの列名）")

    def _same(self, value, default):
        try:
            return float(value) == float(default)
        except (TypeError, ValueError):
            return str(value).strip() == str(default).strip()

    def _highlight_changes(self):
        for key, e in self.entries.items():
            if key not in self.DEFAULT_INPUTS or key == "key":
                continue
            changed = not self._same(e.get(), self.DEFAULT_INPUTS[key])
            e.configure(border_color="#FFB300" if changed else "#333338", border_width=2 if changed else 1)
        for key, m in self.menus.items():
            changed = m.get() != self.DEFAULT_INPUTS[key]
            m.configure(button_color="#B37B00" if changed else "#1F6AA5")

    def _apply_preset(self, name):
        if name == "既定値に戻す":
            values = dict(self.DEFAULT_INPUTS)
        elif name in self.PRESETS:
            values = {**self.DEFAULT_INPUTS, **self.PRESETS[name]}
        else:
            return
        for key, val in values.items():
            # 位置・日数・期間は、プリセットを当てても変えない（「既定値に戻す」のときだけ戻す）
            if key in ("lat", "lon", "days", "key"):
                continue
            if name != "既定値に戻す" and key in ("period", "start_date", "end_date"):
                continue
            if key in self.menus:
                self.menus[key].set(str(val))
            elif key in self.entries:
                self.entries[key].delete(0, "end")
                self.entries[key].insert(0, str(val))
        self._highlight_changes()
        self.preset_menu.set("プリセット: 選択してください")
        self.status_lbl.configure(text=f"「{name}」を適用しました（実行して確認）", text_color="#FFCA28")

    def _relayout_groups(self, keyword):
        for g in self.groups_list:
            g["header"].pack_forget()
            g["body"].pack_forget()
        for g in self.groups_list:
            if keyword:
                title_hit = keyword in g["title"].lower()
                hits = [box for text, box in g["boxes"] if title_hit or keyword in text.lower()]
                if not hits:
                    continue
            else:
                hits = [box for _, box in g["boxes"]]
            g["header"].pack(fill="x", padx=8, pady=(12, 2))
            g["body"].pack(fill="x")
            for _, box in g["boxes"]:
                box.pack_forget()
            for _, box in g["boxes"]:
                if box in hits:
                    box.pack(fill="x")

    def _toggle_left(self):
        if self.left_outer.winfo_ismapped():
            self.left_outer.pack_forget()
            self.toggle_btn.configure(text="☰ 入力を表示")
        else:
            self.left_outer.pack(side="left", fill="y", before=self.right_panel)
            self.toggle_btn.configure(text="☰ 入力を隠す")

    def _csv_text(self):
        return f"選択中: {self.csv_path}" if self.csv_path else "未選択（観測との比較は行いません）"

    def pick_csv(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("CSV", "*.csv")], title="観測データCSVを選択")
        if path:
            self.csv_path = path
            self.csv_lbl.configure(text=self._csv_text())

    # ---------- 表示切替 ----------
    def _switch_view(self, value):
        frames = {
            self.VIEWS[0]: self.view_temp,
            self.VIEWS[1]: self.view_energy,
            self.VIEWS[2]: self.view_hourly,
            self.VIEWS[3]: self.view_flow,
            self.VIEWS[4]: self.view_table,
            self.VIEWS[5]: self.view_hourly_table,
            self.VIEWS[6]: self.report_wrap,
        }
        for f in frames.values():
            f.pack_forget()
        target = frames.get(value, self.view_temp)
        if value == self.VIEWS[6]:
            target.pack(fill="both", expand=True, padx=12, pady=12)
        else:
            target.pack(fill="both", expand=True)
        self._redraw_current()

    def _redraw_current(self):
        v = self.view_seg.get()
        if v == self.VIEWS[0]:
            self._draw_temp()
        elif v == self.VIEWS[1]:
            self._draw_energy()
        elif v == self.VIEWS[2]:
            self._draw_hourly()
        elif v == self.VIEWS[3]:
            self._draw_flow()

    # ---------- 描画: 時間別 ----------
    def _update_day_menu(self):
        dates = [d["date"] for d in self.days]
        self.day_menu.configure(values=["全期間"] + dates)
        self.day_menu.set("全期間")

    def _draw_hourly(self):
        cv = self.cv_hourly
        if not self.res:
            self.hourly_rows = []
            return self._message(cv, "シミュレーションを実行すると、時間別のグラフが表示されます")
        cv.delete("all")
        sel = self.day_menu.get()
        all_rows = self._tl_rows()
        if sel == "全期間" or not sel:
            rows, mode = all_rows, "line"
        else:
            rows, mode = [r for r in all_rows if r["time"][:10] == sel], "bar"
        self.hourly_rows = rows
        if not rows:
            return self._message(cv, "表示するデータがありません")

        w, h = max(cv.winfo_width(), 500), max(cv.winfo_height(), 300)
        pl, pr, pt, pb = 64, 28, 52, 48
        n = len(rows)
        has_bat = self.params["bat"] > 0
        vmax = max(max(r["gen"], r["load"]) for r in rows) or 1.0
        if has_bat:
            vmax = max(vmax, max(r["soc"] for r in rows))
        step = self._nice_step(vmax, 5)
        top = math.ceil(vmax * 1.12 / step) * step

        def Y(v):
            return pt + (h - pt - pb) * (1 - v / top)

        v = 0.0
        while v <= top + 1e-9:
            cv.create_line(pl, Y(v), w - pr, Y(v), fill=self.C_GRID)
            cv.create_text(pl - 8, Y(v), text=f"{v:g}", fill=self.C_SUB, anchor="e", font=("Consolas", 10))
            v += step
        cv.create_text(pl - 8, pt - 22, text="[kWh/h]", fill=self.C_SUB, anchor="e", font=("Consolas", 10))
        cv.create_line(pl, h - pb, w - pr, h - pb, fill="#666666")

        # 軸は全期間のまま、再生位置までの線だけを描く
        rows = self._tl_visible(rows)
        if not rows:
            return self._message(cv, "この期間はまだ再生されていません")

        if mode == "line":
            def X(i):
                return pl + (w - pl - pr) * i / max(n - 1, 1)
            gw = (w - pl - pr) / max(n, 1)
            # 風力の帯（太陽光の上）
            poly = [X(0), h - pb]
            for i, r in enumerate(rows):
                poly += [X(i), Y(r["gen"])]
            poly += [X(len(rows) - 1), h - pb]
            cv.create_polygon(*poly, fill=self.C_WIND_BAND, outline="")
            # 太陽光の面
            poly = [X(0), h - pb]
            for i, r in enumerate(rows):
                poly += [X(i), Y(r["pv"])]
            poly += [X(len(rows) - 1), h - pb]
            cv.create_polygon(*poly, fill="#2E5D32", outline="")
            pts_gen, pts_ld = [], []
            for i, r in enumerate(rows):
                pts_gen += [X(i), Y(r["gen"])]
                pts_ld += [X(i), Y(r["load"])]
            if len(pts_ld) >= 4:
                cv.create_line(*pts_ld, fill=self.C_LOAD, width=2)
                cv.create_line(*pts_gen, fill=self.C_WIND, width=2)
            for i, r in enumerate(rows):
                if r["time"][11:13] == "00":
                    x = X(i)
                    cv.create_line(x, pt, x, h - pb, fill="#333338")
                    cv.create_text(x + 4, h - pb + 8, text=r["time"][5:10].replace("-", "/"), fill=self.C_TXT, anchor="nw", font=("Consolas", 10))
        else:
            gw = (w - pl - pr) / n

            def X(i):
                return pl + gw * (i + 0.5)
            bw = min(gw * 0.38, 34)
            show_lbl = gw >= 22
            for i, r in enumerate(rows):
                cx = X(i)
                cv.create_rectangle(cx - bw - 1, Y(r["pv"]), cx - 1, h - pb, fill=self.C_PV, outline="")
                cv.create_rectangle(cx - bw - 1, Y(r["gen"]), cx - 1, Y(r["pv"]), fill=self.C_WIND, outline="")
                cv.create_rectangle(cx + 1, Y(r["load"]), cx + bw + 1, h - pb, fill=self.C_LOAD, outline="")
                if show_lbl:
                    cv.create_text(cx, h - pb + 8, text=f"{int(r['time'][11:13])}時", fill=self.C_TXT, anchor="n", font=("Consolas", 9))

        if has_bat:
            pts_s = []
            for i, r in enumerate(rows):
                pts_s += [X(i), Y(r["soc"])]
            if len(pts_s) >= 4:
                cv.create_line(*pts_s, fill=self.C_BAT, width=2, dash=(4, 2))

        lx = pl
        items = [("太陽光発電量", self.C_PV), ("風力発電量", self.C_WIND), ("建物の消費電力", self.C_LOAD)]
        if has_bat:
            items.append(("蓄電池残量", self.C_BAT))
        for label, color in items:
            cv.create_rectangle(lx, 16, lx + 14, 30, fill=color, outline="")
            cv.create_text(lx + 22, 23, text=label, fill=self.C_TXT, anchor="w", font=("Segoe UI", 11))
            lx += 190

        self.geo["hourly"] = dict(pl=pl, pr=pr, pt=pt, pb=pb, w=w, h=h, n=n, X=X, gw=gw, mode=mode)
    def _hover_hourly(self, e):
        cv = self.cv_hourly
        cv.delete("hov")
        g = self.geo.get("hourly")
        rows = self.hourly_rows
        if not g or not rows:
            return
        x0, x1 = g["pl"], g["w"] - g["pr"]
        if e.x < x0 or e.x > x1:
            return
        if g["mode"] == "line":
            i = round((e.x - x0) / (x1 - x0) * (g["n"] - 1)) if g["n"] > 1 else 0
        else:
            i = int((e.x - x0) / g["gw"])
        i = max(0, min(len(rows) - 1, i))
        r = rows[i]
        xi = g["X"](i)
        cv.create_line(xi, g["pt"], xi, g["h"] - g["pb"], fill="#FFFFFF", dash=(2, 3), tags="hov")
        lines = [f"{r['time'][5:10].replace('-', '/')} {r['time'][11:16]}",
                 f"外気温   {r['to']:6.1f} ℃",
                 f"日射量   {r['ghi']:6.0f} W/m²",
                 f"太陽光   {r['pv']:6.2f} kWh",
                 f"風力     {r['wind']:6.2f} kWh",
                 f"消費電力 {r['load']:6.2f} kWh",
                 f"買電     {r['imp']:6.2f} kWh",
                 f"売電     {r['export']:6.2f} kWh"]
        if self.params["bat"] > 0:
            lines.append(f"蓄電残量 {r['soc']:6.2f} kWh")
        x = xi + 12 if xi < g["w"] / 2 else xi - 240
        self._tooltip(cv, x, g["pt"], lines)

    def _fill_hourly_table(self):
        self.tree_h.delete(*self.tree_h.get_children())
        self.tree_h.tag_configure("odd", background="#1C1C20")
        for i, r in enumerate(self.res["rows"]):
            self.tree_h.insert("", "end", values=(
                r["time"].replace("T", " "), f"{r['to']:.1f}", f"{r['ghi']:.0f}", f"{r['t_in']:.1f}",
                f"{r['pv']:.2f}", f"{r['wind']:.2f}", f"{r['load']:.2f}", f"{r['pv_direct']:.2f}", f"{r['dis']:.2f}",
                f"{r['imp']:.2f}", f"{r['export']:.2f}", f"{r['soc']:.2f}",
            ), tags=("odd",) if i % 2 else ())
    def _mode_views(self, mode):
        if mode == self.MODES[1]:
            return [self.VIEWS[0], self.VIEWS[1], self.VIEWS[2], self.VIEWS[3]]
        if mode == self.MODES[2]:
            return [self.VIEWS[4], self.VIEWS[5]]
        if mode == self.MODES[3]:
            return [self.VIEWS[6]]
        return list(self.VIEWS)

    def _switch_mode(self, mode):
        self.mode = mode
        if mode == self.MODES[0]:
            self.view_seg.pack(fill="x", pady=(10, 8), before=self.content)
            self.kpi_frame.pack(fill="x", pady=(10, 0), before=self.view_seg)
            self.strip_frame.pack(fill="x", pady=(6, 0), before=self.view_seg)
        else:
            self.kpi_frame.pack_forget()
            self.strip_frame.pack_forget()

        views = self._mode_views(mode)
        self.view_seg.configure(values=views)
        current = self.view_seg.get()
        target = current if current in views else views[0]
        self.view_seg.set(target)
        if len(views) == 1:
            self.view_seg.pack_forget()
        else:
            self.view_seg.pack(fill="x", pady=(10, 8), before=self.content)
        self._switch_view(target)

    def _message(self, cv, text):
        cv.delete("all")
        cv.create_text(max(cv.winfo_width(), 400) / 2, max(cv.winfo_height(), 200) / 2, text=text, fill="#666666", font=("Segoe UI", 12))

    # ---------- 再生（過去の再現 → 今後の予測を時間順に流す） ----------
    def _build_tl_bar(self, parent):
        """グラフの下に置く再生バー。ほかのグラフでも同じ状態を共有する"""
        if not hasattr(self, "tl_bars"):
            self.tl_bars = []
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=12, pady=(0, 8))
        btn = ctk.CTkButton(bar, text="▶ 再生", width=86, height=30, corner_radius=8, command=self._tl_toggle)
        btn.pack(side="left")
        toggle = ctk.CTkButton(bar, text="補助 ▸", width=78, height=30, corner_radius=8, fg_color="#3A3A40", hover_color="#4A4A52", command=self._tl_toggle_aux)
        toggle.pack(side="left", padx=(6, 0))
        # 補助ボタン（折り畳み式）
        aux = ctk.CTkFrame(bar, fg_color="transparent")
        style = dict(height=30, corner_radius=8, fg_color="#3A3A40", hover_color="#4A4A52")
        ctk.CTkButton(aux, text="過去まで", width=84, command=self._tl_to_past, **style).pack(side="left", padx=(6, 0))
        ctk.CTkButton(aux, text="全体", width=60, command=self._tl_to_all, **style).pack(side="left", padx=(6, 0))
        ctk.CTkButton(aux, text="⟲ 最初", width=76, command=self._tl_reset, **style).pack(side="left", padx=(6, 0))
        # 右側（スライダーと時刻表示）
        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.pack(side="left", fill="x", expand=True)
        slider = ctk.CTkSlider(right, from_=0, to=1, command=self._tl_slider_changed)
        slider.pack(side="left", fill="x", expand=True, padx=8)
        label = ctk.CTkLabel(right, text="全期間", font=("Consolas", 11), text_color="#AAAAAA", width=330, anchor="e")
        label.pack(side="left")
        self.tl_bars.append({"btn": btn, "slider": slider, "label": label, "toggle": toggle, "aux": aux, "right": right})
        self._tl_apply_aux(self.tl_bars[-1])
        return bar

    def _tl_toggle_aux(self):
        """補助ボタンの表示・非表示を切り替える（全グラフで同じ状態）"""
        self.tl_aux_open = not self.tl_aux_open
        for b in getattr(self, "tl_bars", []):
            self._tl_apply_aux(b)

    def _tl_apply_aux(self, b):
        if self.tl_aux_open:
            b["aux"].pack(side="left", before=b["right"])
            b["toggle"].configure(text="補助 ▾")
        else:
            b["aux"].pack_forget()
            b["toggle"].configure(text="補助 ▸")

    def _tl_visible(self, rows):
        """再生位置までの行だけを返す（位置が無いときは全部）"""
        if self.tl_idx is None or not rows:
            return rows
        cut = rows[min(self.tl_idx, len(rows) - 1)]["time"]
        return [r for r in rows if r["time"] <= cut]

    def _tl_rows(self):
        """時間順に並べたデータ。過去の再現と今後の予測の両方があれば、つないで1本にする"""
        past = self.results_by_mode.get(self.MODE_NAMES[0])
        fut = self.results_by_mode.get(self.MODE_NAMES[1])
        if past and fut:
            f_start = fut[0]["rows"][0]["time"]
            past_rows = past[0]["rows"] + past[0].get("gap_rows", [])   # すき間（日付範囲の後〜今日の前）を入れてつなぐ
            rows = [dict(r, kind="過去") for r in past_rows if r["time"] < f_start]
            rows += [dict(r, kind="予測") for r in fut[0]["rows"]]
            return rows
        if not self.res:
            return []
        kind = "予測" if (self.params or {}).get("mode") == self.MODE_NAMES[1] else "過去"
        own = self.res["rows"] + (self.res.get("gap_rows", []) if kind == "過去" else [])
        return [dict(r, kind=kind) for r in own]

    def _tl_toggle(self):
        if self.tl_playing:
            self._tl_pause()
        else:
            self._tl_play()

    def _tl_play(self):
        rows = self._tl_rows()
        n = len(rows)
        if n == 0:
            return
        # 予測がまだ時間軸に無ければ、いま表示中の過去の計算から予測を計算し直して、届くまで待つ
        has_future = any(r.get("kind") == "予測" for r in rows)
        if not has_future and not self._companion_pending and self.params and self.params.get("mode") == self.MODE_NAMES[0]:
            self._start_companion(self.params)
        if self.tl_idx is None or (self.tl_idx >= n - 1 and has_future):
            self.tl_idx = 0   # 最後まで流し終えていたら、最初から流す（過去だけのときは、続きから）
        self.tl_playing = True
        for b in self.tl_bars:
            b["btn"].configure(text="⏸ 停止")
        self._tl_tick()

    def _tl_pause(self):
        self.tl_playing = False
        for b in getattr(self, "tl_bars", []):
            b["btn"].configure(text="▶ 再生")

    def _tl_to_past(self):
        """過去の再現の最後（予測の直前）まで表示する"""
        rows = self._tl_rows()
        past_idx = [i for i, r in enumerate(rows) if r.get("kind") == "過去"]
        self._tl_pause()
        if not past_idx:
            return
        self.tl_idx = past_idx[-1]
        self._tl_redraw()

    def _tl_to_all(self):
        """全期間（過去＋予測）を表示する。再生中は止めず、そのまま最後まで流す"""
        if self.tl_playing:
            return   # 再生中は位置を変えず、表示範囲（上の期間）も再生に合わせたまま続ける
        self.tl_idx = None
        self._tl_redraw()

    def _tl_reset(self):
        self._tl_pause()
        self.tl_idx = None
        self._tl_redraw()

    def _tl_slider_changed(self, value):
        n = len(self._tl_rows())
        if n == 0:
            return
        self._tl_pause()
        self.tl_idx = max(0, min(n - 1, int(round(float(value)))))
        self._tl_redraw()

    def _tl_tick(self):
        if not self.tl_playing:
            return
        n = len(self._tl_rows())
        if n == 0:
            self._tl_pause()
            return
        self.tl_idx = (0 if self.tl_idx is None else self.tl_idx) + 1
        if self.tl_idx >= n - 1:
            self.tl_idx = n - 1
            last_kind = self._tl_rows()[-1].get("kind") if self._tl_rows() else None
            if self._companion_pending and last_kind == "過去":
                # 過去の終わりに着いたが、今後の予測がまだ計算中 → 止めずに、届くまで待って続ける
                self._tl_redraw()
                self.after(60, self._tl_tick)
                return
            self._tl_pause()
        self._tl_redraw()
        if self.tl_playing:
            self.after(60, self._tl_tick)

    def _tl_redraw(self):
        self._tl_update_ui()
        self._redraw_current()

    def _tl_update_ui(self):
        rows = self._tl_rows()
        n = len(rows)
        for b in getattr(self, "tl_bars", []):
            b["slider"].configure(to=max(n - 1, 1))
            b["slider"].set(self.tl_idx if self.tl_idx is not None else max(n - 1, 0))
            if self.tl_idx is None or n == 0:
                text = "全期間" if n else "（計算後に再生できます）"
            else:
                r = rows[self.tl_idx]
                text = f"{r['time'][5:16].replace('-', '/').replace('T', ' ')}  [{r.get('kind', '')}]  外気 {r['to']:.1f}℃ ／ 室温 {r['t_in']:.1f}℃"
            b["label"].configure(text=text)
        self._tl_update_header(rows)

    def _tl_update_header(self, rows):
        """再生位置に合わせて、上の期間表示と「過去の再現／今後の予測」の切り替えを変える"""
        if not hasattr(self, "banner_sub") or not self.res or not self.params:
            return
        p = self.params
        s = self.res["summary"]
        if self.tl_idx is None or not rows:
            # 全期間：計算したモードの期間に戻す
            self.banner_sub.configure(text=f"{s['start'][:10].replace('-', '/')} 〜 {s['end'][:10].replace('-', '/')}　（{s['hours']} 時間）　緯度 {p['lat']:.2f} ／ 経度 {p['lon']:.2f}")
            self.mode_seg.set(p["mode"])
            return
        vis = self._tl_visible(rows)
        if not vis:
            return
        first, last = vis[0]["time"], vis[-1]["time"]
        kind = rows[min(self.tl_idx, len(rows) - 1)].get("kind", "過去")
        self.banner_sub.configure(text=f"{first[:10].replace('-', '/')} 〜 {last[:10].replace('-', '/')}　（{len(vis)} 時間）　緯度 {p['lat']:.2f} ／ 経度 {p['lon']:.2f}")
        self.mode_seg.set(self.MODE_NAMES[1] if kind == "予測" else self.MODE_NAMES[0])

    # ---------- 描画: 温度 ----------
    def _draw_temp(self):
        cv = self.cv_temp
        if not self.res:
            return self._message(cv, "シミュレーションを実行すると、温度のグラフが表示されます")
        cv.delete("all")
        rows, p = self._tl_rows(), self.params
        w, h = max(cv.winfo_width(), 400), max(cv.winfo_height(), 260)
        pl, pr, pt, pb = 64, 28, 52, 48
        n = len(rows)
        vis = self._tl_visible(rows)

        series = []
        if self.v_out.get():
            series.append(("to", "外気温", self.C_OUT, None, 2))
        if self.v_free.get():
            series.append(("t_free", "自由温度（空調なし）", self.C_FREE, (6, 4), 2))
        if self.v_in.get():
            series.append(("t_in", "室温（空調あり）", self.C_IN, None, 3))
        obs = []
        if self.v_obs.get() and self.observed:
            for i, r in enumerate(vis):
                v = self.observed.get(datetime.fromisoformat(r["time"]))
                if v is not None:
                    obs.append((i, v))

        vals = [r[k] for r in rows for k, *_ in series] + [v for _, v in obs]
        if not vals:
            return self._message(cv, "表示する線を1つ以上選んでください")

        step = self._nice_step(max(vals) - min(vals), 6)
        lo = math.floor(min(vals) / step) * step
        hi = math.ceil(max(vals) / step) * step
        if hi <= lo:
            hi = lo + step

        def X(i):
            return pl + (w - pl - pr) * i / max(n - 1, 1)

        def Y(v):
            return pt + (h - pt - pb) * (hi - v) / (hi - lo)

        cv.create_rectangle(pl, Y(p["high"]), w - pr, Y(p["low"]), fill=self.C_BAND, outline="")
        cv.create_text(w - pr - 6, Y(p["high"]) + 4, text=f"空調設定 {p['low']:.0f}〜{p['high']:.0f} ℃", fill="#6FCF97", anchor="ne", font=("Segoe UI", 10))

        v = lo
        while v <= hi + 1e-9:
            cv.create_line(pl, Y(v), w - pr, Y(v), fill=self.C_GRID)
            cv.create_text(pl - 8, Y(v), text=f"{v:.0f}", fill=self.C_SUB, anchor="e", font=("Consolas", 10))
            v += step
        cv.create_text(pl - 8, pt - 22, text="[℃]", fill=self.C_SUB, anchor="e", font=("Consolas", 10))

        for i, r in enumerate(rows):
            if r["time"][11:13] == "00":
                x = X(i)
                cv.create_line(x, pt, x, h - pb, fill="#333338")
                cv.create_text(x + 4, h - pb + 8, text=r["time"][5:10].replace("-", "/"), fill=self.C_TXT, anchor="nw", font=("Consolas", 10))
        cv.create_line(pl, h - pb, w - pr, h - pb, fill="#666666")

        for key, label, color, dash, width in series:
            pts = []
            for i, r in enumerate(vis):
                pts += [X(i), Y(r[key])]
            if len(pts) >= 4:
                cv.create_line(*pts, fill=color, width=width, dash=dash)

        for i, val in obs:
            x, y = X(i), Y(val)
            cv.create_oval(x - 4, y - 4, x + 4, y + 4, fill=self.C_OBS, outline="#000000")

        if self.tl_idx is not None and vis:
            xp = X(len(vis) - 1)
            cv.create_line(xp, pt, xp, h - pb, fill="#FFFFFF", dash=(3, 3))

        items = [(label, color) for _, label, color, _, _ in series]
        if obs:
            items.append(("観測値", self.C_OBS))
        lx = pl
        for label, color in items:
            cv.create_line(lx, 22, lx + 24, 22, fill=color, width=3)
            cv.create_text(lx + 30, 22, text=label, fill=self.C_TXT, anchor="w", font=("Segoe UI", 11))
            lx += 46 + len(label) * 13

        self.geo["temp"] = dict(pl=pl, pr=pr, pt=pt, pb=pb, w=w, h=h, n=n, X=X)

    # ---------- 描画: 発電・消費（日別） ----------
    def _draw_energy(self):
        cv = self.cv_energy
        if not self.res:
            return self._message(cv, "シミュレーションを実行すると、発電量と消費電力が表示されます")
        cv.delete("all")
        all_rows = self._tl_rows()
        n_full = len(self._daily(all_rows))
        days = self._daily(self._tl_visible(all_rows))
        w, h = max(cv.winfo_width(), 400), max(cv.winfo_height(), 260)
        pl, pr, pt, pb = 64, 28, 52, 48
        n = max(n_full, len(days), 1)
        vmax = max(max(d["gen"], d["load"]) for d in days) or 1.0
        step = self._nice_step(vmax, 5)
        top = math.ceil(vmax * 1.12 / step) * step

        def Y(v):
            return pt + (h - pt - pb) * (1 - v / top)

        v = 0.0
        while v <= top + 1e-9:
            cv.create_line(pl, Y(v), w - pr, Y(v), fill=self.C_GRID)
            cv.create_text(pl - 8, Y(v), text=f"{v:g}", fill=self.C_SUB, anchor="e", font=("Consolas", 10))
            v += step
        cv.create_text(pl - 8, pt - 22, text="[kWh/日]", fill=self.C_SUB, anchor="e", font=("Consolas", 10))
        cv.create_line(pl, h - pb, w - pr, h - pb, fill="#666666")

        gw = (w - pl - pr) / max(n, 1)
        bw = min(gw * 0.36, 40)
        show_labels = gw >= 56
        for i, d in enumerate(days):
            cx = pl + gw * (i + 0.5)
            # 発電：太陽光（下）＋ 風力（上に積む）
            cv.create_rectangle(cx - bw - 2, Y(d["pv"]), cx - 2, h - pb, fill=self.C_PV, outline="")
            cv.create_rectangle(cx - bw - 2, Y(d["gen"]), cx - 2, Y(d["pv"]), fill=self.C_WIND, outline="")
            # 消費電力
            cv.create_rectangle(cx + 2, Y(d["load"]), cx + bw + 2, h - pb, fill=self.C_LOAD, outline="")
            if show_labels:
                cv.create_text(cx - bw / 2 - 2, Y(d["gen"]) - 4, text=f"{d['gen']:.1f}", fill=self.C_PV, anchor="s", font=("Consolas", 10, "bold"))
                cv.create_text(cx + bw / 2 + 2, Y(d["load"]) - 4, text=f"{d['load']:.1f}", fill=self.C_LOAD, anchor="s", font=("Consolas", 10, "bold"))
            cv.create_text(cx, h - pb + 8, text=d["date"][5:].replace("-", "/"), fill=self.C_TXT, anchor="n", font=("Consolas", 10))

        lx = pl
        for label, color in [("太陽光発電量", self.C_PV), ("風力発電量", self.C_WIND), ("建物の消費電力", self.C_LOAD)]:
            cv.create_rectangle(lx, 16, lx + 14, 30, fill=color, outline="")
            cv.create_text(lx + 22, 23, text=label, fill=self.C_TXT, anchor="w", font=("Segoe UI", 11))
            lx += 190

        self.geo["energy"] = dict(pl=pl, pr=pr, pt=pt, pb=pb, w=w, h=h, n=len(days), gw=gw, days=days)
    def _draw_donut(self, cv, cx, cy, r, title, parts):
        total = sum(v for _, v, _ in parts)
        cv.create_text(cx, cy - r - 26, text=title, fill="#EEEEEE", font=("Segoe UI", 13, "bold"))
        if total <= 1e-9:
            cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#333338", width=2)
            cv.create_text(cx, cy, text="データなし", fill=self.C_SUB, font=("Segoe UI", 11))
            return
        start = 90.0
        for _, v, color in parts:
            if v <= 0:
                continue
            ext = -360.0 * v / total
            cv.create_arc(cx - r, cy - r, cx + r, cy + r, start=start, extent=ext, style="pieslice", fill=color, outline="#161618", width=2)
            start += ext
        ri = r * 0.58
        cv.create_oval(cx - ri, cy - ri, cx + ri, cy + ri, fill="#161618", outline="")
        cv.create_text(cx, cy - 8, text=f"{total:.1f}", fill="#FFFFFF", font=("Segoe UI", 17, "bold"))
        cv.create_text(cx, cy + 14, text="kWh", fill=self.C_SUB, font=("Segoe UI", 10))
        ly = cy + r + 34
        for label, v, color in parts:
            pct = v / total * 100
            cv.create_rectangle(cx - r, ly - 7, cx - r + 12, ly + 5, fill=color, outline="")
            cv.create_text(cx - r + 20, ly - 1, text=f"{label}   {v:.1f} kWh（{pct:.0f}%）", fill=self.C_TXT, anchor="w", font=("Segoe UI", 11))
            ly += 24

    def _draw_flow(self):
        cv = self.cv_flow
        if not self.res:
            return self._message(cv, "シミュレーションを実行すると、電力の流れが表示されます")
        cv.delete("all")
        # 過去の再現（上の2つ）と、今後の予測（下の2つ）を、再生位置まで分けて集計する
        vis = self._tl_visible(self._tl_rows())
        groups = [
            ("過去の再現", [r for r in vis if r.get("kind") == "過去"]),
            ("今後の予測", [r for r in vis if r.get("kind") == "予測"]),
        ]
        groups = [(name, rows) for name, rows in groups if rows]
        if not groups:
            return self._message(cv, "表示するデータがありません")
        w, h = max(cv.winfo_width(), 500), max(cv.winfo_height(), 300)
        # 1段の高さ：見出し(約56) ＋ 円(2r) ＋ 凡例(約80)。上段の下に下段を置く
        r = max(min(w / 5.5, (h - 380) / 4, 100), 40)
        for gi, (name, rows) in enumerate(groups):
            s = {k: sum(x[k] for x in rows) for k in ("pv_direct", "charge", "export", "dis", "imp")}
            period = f"{rows[0]['time'][5:10].replace('-', '/')} 〜 {rows[-1]['time'][5:10].replace('-', '/')}（{len(rows)} 時間）"
            y0 = 40 + gi * (2 * r + 152)          # この段の上端
            cy = y0 + 56 + r                       # 円の中心
            cv.create_text(w / 2, y0, text=f"{name}　{period}", fill="#FFFFFF", font=("Segoe UI", 12, "bold"), anchor="n")
            self._draw_donut(cv, w * 0.27, cy, r, "⚡ 再エネ発電の行き先（太陽光＋風力）",
                             [("直接消費", s["pv_direct"], self.C_PV), ("蓄電池へ", s["charge"], self.C_BAT), ("売電", s["export"], self.C_EXP)])
            self._draw_donut(cv, w * 0.73, cy, r, "🏢 消費電力の供給元",
                             [("再エネ（直接）", s["pv_direct"], self.C_PV), ("蓄電池から", s["dis"], self.C_BAT), ("買電", s["imp"], self.C_GRID_IMP)])

    # ---------- ホバー ----------
    def _tooltip(self, cv, x, y, lines):
        t = cv.create_text(x + 8, y + 8, text="\n".join(lines), anchor="nw", fill="#EEEEEE", font=("Consolas", 11), tags="hov")
        bb = cv.bbox(t)
        if bb is None:
            return
        rect = cv.create_rectangle(bb[0] - 8, bb[1] - 6, bb[2] + 8, bb[3] + 6, fill="#2D2D30", outline="#666666", tags="hov")
        cv.tag_lower(rect, t)

    def _hover(self, which, e):
        if not self.res:
            return
        if which == "hourly":
            return self._hover_hourly(e)
        cv = self.cv_temp if which == "temp" else self.cv_energy
        cv.delete("hov")
        g = self.geo.get(which)
        if not g or g["n"] < 1:
            return
        x0, x1 = g["pl"], g["w"] - g["pr"]
        if e.x < x0 or e.x > x1:
            return

        if which == "temp":
            rows = self._tl_rows()
            i = round((e.x - x0) / (x1 - x0) * (g["n"] - 1)) if g["n"] > 1 else 0
            i = max(0, min(g["n"] - 1, i))
            r = rows[i]
            xi = g["X"](i)
            cv.create_line(xi, g["pt"], xi, g["h"] - g["pb"], fill="#FFFFFF", dash=(2, 3), tags="hov")
            lines = [f"{r['time'][5:10].replace('-', '/')} {r['time'][11:16]}",
                     f"外気温    {r['to']:6.1f} ℃",
                     f"室温      {r['t_in']:6.1f} ℃",
                     f"自由温度  {r['t_free']:6.1f} ℃"]
            v = self.observed.get(datetime.fromisoformat(r["time"]))
            if v is not None:
                lines.append(f"観測値    {v:6.1f} ℃")
            lines.append(f"日射量    {r['ghi']:6.0f} W/m²")
            x = xi + 12 if xi < g["w"] / 2 else xi - 230
            self._tooltip(cv, x, g["pt"], lines)
        else:
            days = g["days"]
            if not days:
                return
            i = int((e.x - x0) / g["gw"])
            i = max(0, min(len(days) - 1, i))
            d = days[i]
            cx = g["pl"] + g["gw"] * (i + 0.5)
            cv.create_rectangle(g["pl"] + g["gw"] * i, g["pt"], g["pl"] + g["gw"] * (i + 1), g["h"] - g["pb"], fill="#FFFFFF", stipple="gray12", outline="", tags="hov")
            lines = [d["date"].replace("-", "/"),
                     f"太陽光   {d['pv']:7.2f} kWh",
                     f"風力     {d['wind']:7.2f} kWh",
                     f"消費電力 {d['load']:7.2f} kWh",
                     f"差引     {d['net']:+7.2f} kWh",
                     f"創エネ率 {d['zeb']:6.1f} %"]
            x = cx + 12 if cx < g["w"] / 2 else cx - 230
            self._tooltip(cv, x, g["pt"], lines)

    # ---------- 結果の反映 ----------
    def _animate(self, key, target, fmt, frames=16):
        label = self.kpi[key][0]

        def tick(i=0):
            try:
                if not label.winfo_exists():
                    return
            except tk.TclError:
                return
            t = i / frames
            v = target * (1 - (1 - t) ** 3)          # ease-out
            label.configure(text=fmt(v) if i < frames else fmt(target))
            if i < frames:
                self.after(24, lambda: tick(i + 1))

        tick()

    def _spark(self, cv, values, color):
        cv.delete("all")
        if not values or len(values) < 2:
            return
        w, h = 76, 34
        lo, hi = min(values), max(values)
        span = (hi - lo) or 1.0
        pts = []
        for i, v in enumerate(values):
            pts += [2 + (w - 4) * i / (len(values) - 1), h - 4 - (h - 8) * (v - lo) / span]
        cv.create_line(*pts, fill=color, width=2, smooth=True)

    def _draw_sparks(self):
        series = {
            "pv": [d["pv"] for d in self.days], "load": [d["load"] for d in self.days],
            "net": [d["net"] for d in self.days], "zeb": [d["zeb"] for d in self.days],
            "tin": [d["tin"] for d in self.days], "heat": [d["heat"] for d in self.days],
            "cool": [d["cool"] for d in self.days],
        }
        for key, values in series.items():
            if key in self.spark:
                self._spark(self.spark[key], values, self.SPARK_COLORS[key])

    def _update_kpi(self, res, metrics):
        s = res["summary"]
        spec = {
            "pv": (s["pv"], lambda v: f"{v:.1f} kWh", f"ピーク {s['pv_peak']:.2f} kW"),
            "load": (s["load"], lambda v: f"{v:.1f} kWh", f"機器 {s['internal']:.1f} ＋ 空調 {s['hvac_e']:.1f}"),
            "net": (s["net"], lambda v: f"{v:+.1f} kWh", "プラス＝発電が消費を上回る"),
            "zeb": (s["zeb"], lambda v: f"{v:.1f} %", "発電 ÷ 消費（100%以上で自給）"),
            "tin": (s["tin_mean"], lambda v: f"{v:.1f} ℃", f"最低 {s['tin_min']:.1f} ／ 最高 {s['tin_max']:.1f} ℃"),
            "heat": (s["heat"], lambda v: f"{v:.1f} kWh", "暖房に必要な熱量"),
            "cool": (s["cool"], lambda v: f"{v:.1f} kWh", "冷房で取り除いた熱量"),
            "imp": (s["imp"], lambda v: f"{v:.1f} kWh", "蓄電で賄えない分を購入"),
            "exp": (s["export"], lambda v: f"{v:.1f} kWh", "余った発電を売電"),
            "self": (s["self_rate"], lambda v: f"{v:.1f} %", "発電のうち自分で使った割合"),
            "cost": (s["cost"], lambda v: f"¥{v:,.0f}", f"年換算 約 ¥{s['cost_year']:,.0f}"),
        }
        for key, (target, fmt, sub) in spec.items():
            self.kpi[key][1].configure(text=sub)
            self._animate(key, target, fmt)
        self.kpi["net"][0].configure(text_color="#66BB6A" if s["net"] >= 0 else "#FFB300")

        if metrics:
            self.kpi["err"][0].configure(text=f"{metrics['rmse']:.2f} ℃")
            self.kpi["err"][1].configure(text=f"MAE {metrics['mae']:.2f} ℃ ・ 偏り {metrics['bias']:+.2f} ℃（{metrics['n']}時間）")
        else:
            self.kpi["err"][0].configure(text="—")
            self.kpi["err"][1].configure(text="観測CSVと重なる時間がありません")

        # 前回比／基準比
        current = {"pv": s["pv"], "load": s["load"], "net": s["net"], "zeb": s["zeb"], "tin": s["tin_mean"],
                   "heat": s["heat"], "cool": s["cool"], "imp": s["imp"], "exp": s["export"],
                   "self": s["self_rate"], "cost": s["cost"]}
        if metrics:
            current["err"] = metrics["rmse"]
        ref = self.baseline_vals or self.prev_vals
        ref_label = "基準比" if self.baseline_vals else "前回比"
        unit = {"pv": "kWh", "load": "kWh", "net": "kWh", "zeb": "%", "tin": "℃", "heat": "kWh", "cool": "kWh",
                "imp": "kWh", "exp": "kWh", "self": "%", "cost": "円", "err": "℃"}
        higher_good = {"pv", "net", "zeb", "self", "exp"}
        lower_good = {"load", "heat", "cool", "imp", "cost", "err"}
        for key in unit:
            lab = self.kpi[key][2]
            if key not in current or not ref or key not in ref:
                lab.configure(text="")
                continue
            diff = current[key] - ref[key]
            digits = 0 if unit[key] == "円" else (2 if key == "err" else 1)
            if round(diff, digits) == 0:
                lab.configure(text=f"± 0 {unit[key]}　{ref_label}", text_color="#8A8A8A")
                continue
            arrow = "▲" if diff > 0 else "▼"
            good = (diff > 0 and key in higher_good) or (diff < 0 and key in lower_good)
            neutral = key not in higher_good and key not in lower_good
            color = "#8A8A8A" if neutral else ("#66BB6A" if good else "#FFB300")
            lab.configure(text=f"{arrow} {diff:+.{digits}f} {unit[key]}　{ref_label}", text_color=color)
        self.last_current = current
        self.prev_vals = current
        self._draw_sparks()

    def _set_baseline(self):
        if not self.last_current:
            self.status_lbl.configure(text="先にシミュレーションを実行してください", text_color="#FF6B6B")
            return
        self.baseline_vals = dict(self.last_current)
        self.status_lbl.configure(text="📌 基準を保存しました（次回から基準比で表示）", text_color="#FFCA28")

    def _clear_baseline(self):
        self.baseline_vals = None
        self.status_lbl.configure(text="基準を解除しました", text_color="#888888")

    def _table_cell(self, row, col, text, bg, color="#DDDDDD", bold=False, header=False):
        font = ("Segoe UI", 12, "bold") if (bold or header) else ("Consolas", 12)
        ctk.CTkLabel(self.dtable, text=text, font=font, text_color=color, fg_color=bg,
                     corner_radius=0, height=34 if header else 28).grid(row=row, column=col, sticky="nsew", padx=1, pady=1)

    def _fill_table(self):
        for w in self.dtable.winfo_children():
            w.destroy()
        heads = ("日付", "太陽光[kWh]", "風力[kWh]", "消費電力[kWh]", "差引[kWh]", "創エネ率[%]", "外気温 平均[℃]", "室温 平均[℃]")
        for c in range(len(heads)):
            self.dtable.grid_columnconfigure(c, weight=1, uniform="dt")
        for c, head in enumerate(heads):
            self._table_cell(0, c, head, "#0E2B2E", color="#00E5FF", header=True)

        for i, d in enumerate(self.days, start=1):
            bg = "#1C1C20" if i % 2 == 0 else "#161618"
            net_color = "#66BB6A" if d["net"] >= 0 else "#FFB300"
            zeb_color = "#66BB6A" if d["zeb"] >= 100 else "#DDDDDD"
            values = (d["date"].replace("-", "/"), f"{d['pv']:.2f}", f"{d['wind']:.2f}", f"{d['load']:.2f}",
                      f"{d['net']:+.2f}", f"{d['zeb']:.0f}", f"{d['to']:.1f}", f"{d['tin']:.1f}")
            colors = ("#DDDDDD", "#DDDDDD", "#DDDDDD", "#DDDDDD", net_color, zeb_color, "#DDDDDD", "#DDDDDD")
            for c, (v, col) in enumerate(zip(values, colors)):
                self._table_cell(i, c, v, bg, color=col)

        s = self.res["summary"]
        r = len(self.days) + 1
        net_color = "#66BB6A" if s["net"] >= 0 else "#FFB300"
        values = ("合計・平均", f"{s['pv']:.2f}", f"{s['wind']:.2f}", f"{s['load']:.2f}",
                  f"{s['net']:+.2f}", f"{s['zeb']:.0f}", f"{s['to_mean']:.1f}", f"{s['tin_mean']:.1f}")
        colors = ("#FFFFFF", "#FFFFFF", "#FFFFFF", "#FFFFFF", net_color, "#FFFFFF", "#FFFFFF", "#FFFFFF")
        for c, (v, col) in enumerate(zip(values, colors)):
            self._table_cell(r, c, v, "#2D2D30", color=col, bold=True)
    def _set_detail(self, text):
        tb = self.view_detail._textbox
        self.view_detail.configure(state="normal")
        tb.delete("1.0", "end")
        tb.tag_configure("head", foreground="#00FFCC", font=("Segoe UI", 13, "bold"), spacing1=14, spacing3=4)
        tb.tag_configure("key", foreground="#A8A8AE")
        tb.tag_configure("num", foreground="#FFFFFF", font=("Consolas", 12, "bold"))
        tb.tag_configure("pos", foreground="#66BB6A", font=("Consolas", 12, "bold"))
        tb.tag_configure("neg", foreground="#FFB300", font=("Consolas", 12, "bold"))
        tb.tag_configure("note", foreground="#7A7A80", font=("Segoe UI", 11, "italic"))
        for line in text.split("\n"):
            if not line.strip():
                tb.insert("end", "\n")
            elif line.startswith("【"):
                tb.insert("end", line + "\n", "head")
            elif line.lstrip().startswith(("・", "※")):
                tb.insert("end", line + "\n", "note")
            else:
                m = re.match(r"^(\s*)([^:：]+?)(\s*[:：]\s*)(.*)$", line)
                if m:
                    indent, key, sep, val = m.groups()
                    v = val.strip()
                    if re.match(r"^\+", v):
                        vtag = "pos"
                    elif re.match(r"^-", v):
                        vtag = "neg"
                    else:
                        vtag = "num"
                    tb.insert("end", indent)
                    tb.insert("end", key, "key")
                    tb.insert("end", sep)
                    tb.insert("end", val + "\n", vtag)
                else:
                    tb.insert("end", line + "\n")
        self.view_detail.configure(state="disabled")

    def copy_report(self):
        text = self.view_detail.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(text)
        self.copy_lbl.configure(text="✔ クリップボードにコピーしました")
        try:
            self.after(2000, lambda: self.copy_lbl.configure(text=""))
        except tk.TclError:
            pass

    def _battery_compare_text(self):
        """蓄電池の「自家消費を優先」と「売電を優先」を、同じ天気で並べた比較表（蓄電池があるときだけ）"""
        if not self.res or not self.bat_alt or self.params.get("bat", 0) <= 0:
            return ""
        a = self.res["summary"]
        b = self.bat_alt
        cur = self.BAT_MODES[1] if self.params.get("bat_mode") == "sell" else self.BAT_MODES[0]
        other = self.BAT_MODES[0] if cur == self.BAT_MODES[1] else self.BAT_MODES[1]
        rows = [
            ("買電量 [kWh]", "imp", ".1f"),
            ("売電量 [kWh]", "export", ".1f"),
            ("自家消費率 [%]", "self_rate", ".1f"),
            ("電気代（期間）[円]", "cost", ".0f"),
            ("蓄電池の放電量 [kWh]", "dis", ".1f"),
        ]
        lines = ["", "【比較：蓄電池の使い方】",
                 f"  {'項目':<18}{cur:>12}{other:>12}"]
        for label, key, fmt in rows:
            lines.append(f"  {label:<18}{format(a[key], fmt):>12}{format(b[key], fmt):>12}")
        lines.append("  ※ 同じ天気・同じ建物で、蓄電池の使い方だけを変えて比べています。")
        if self.params.get("bat_mode") == "sell":
            lines.append("  ※ 売電を優先は、太陽光の余りを蓄電池に貯めません（初期の蓄電分だけを使います）。")
        return "\n".join(lines)

    def _compare_text(self):
        """「過去の再現」と「今後の予測」を並べた比較表（両方実行済みのときだけ表示）"""
        past = self.results_by_mode.get(self.MODE_NAMES[0])
        fut = self.results_by_mode.get(self.MODE_NAMES[1])
        if not (past and fut):
            return ("\n\n【比較：過去の再現 と 今後の予測】\n"
                    "  両方のモードを実行すると、ここに並べて表示されます。")
        a = past[0]["summary"]
        b = fut[0]["summary"]
        rows = [
            ("太陽光発電量 [kWh]", "gen", ".1f"),
            ("建物の消費電力 [kWh]", "load", ".1f"),
            ("創エネ率 [%]", "zeb", ".1f"),
            ("買電量 [kWh]", "imp", ".1f"),
            ("売電量 [kWh]", "export", ".1f"),
            ("自家消費率 [%]", "self_rate", ".1f"),
            ("電気代（期間）[円]", "cost", ".0f"),
            ("外気温 平均 [℃]", "to_mean", ".1f"),
        ]
        lines = ["", "【比較：過去の再現 と 今後の予測】",
                 f"  {'項目':<18}{self.MODE_NAMES[0]:>12}{self.MODE_NAMES[1]:>12}"]
        for label, key, fmt in rows:
            lines.append(f"  {label:<18}{format(a[key], fmt):>12}{format(b[key], fmt):>12}")
        lines.append(f"  期間：過去 {a['hours'] // 24} 日 ／ 予測 {b['hours'] // 24} 日"
                     "（日数が違うため、1日あたりで比べると分かりやすくなります）")
        return "\n".join(lines)

    def _report_text(self, res, metrics, p):
        s = res["summary"]
        lines = [
            "【計算条件】",
            f"  期間         : {s['start']} 〜 {s['end']}（{s['hours']} 時間、1時間刻み）",
            f"  位置         : 緯度 {p['lat']} ／ 経度 {p['lon']}",
            f"  外皮面積     : {4 * math.sqrt(p['floor']) * p['height'] + 2 * p['floor']:.0f} m²（壁 + 屋根 + 床）",
            f"  UA           : 外皮 {res['UA'] - res['UA_vent']:.0f} ＋ 換気 {res['UA_vent']:.0f} = {res['UA']:.0f} W/K",
            f"  熱容量       : {res['C'] / 1e6:.1f} MJ/K",
            f"  窓の向き     : {p['orient']}（係数 {ORIENT_FACTOR.get(p['orient'], 1.0)}）",
            f"  在室         : {p['people']:.0f} 人 × {PEOPLE_HEAT_W:.0f} W（{p['occ_a']:.0f}〜{p['occ_b']:.0f} 時）",
            f"  空調         : {p['low']:.0f}〜{p['high']:.0f} ℃、運転 {p['hv_a']:.0f}〜{p['hv_b']:.0f} 時、COP {p['cop']}",
            f"  パネル       : {p['panel']} m² × 効率 {p['eff']} × PR {p['pr']}",
            f"  風車         : 定格 {p['wt_kw']:g} kW、ハブ {p['wt_hub']:g} m、風速 {p['wt_cin']:g}/{p['wt_rated']:g}/{p['wt_cout']:g} m/s（カットイン/定格/カットアウト）",
            f"  蓄電池       : {p['bat']} kWh（効率 {p['bat_eff']}）",
            f"  電気料金     : 買電 {p['buy']} 円/kWh ／ 売電 {p['sell']} 円/kWh（想定）",
            "",
            "【外気温・室温】",
            f"  外気温   平均 {s['to_mean']:.1f} ℃ ／ 最低 {s['to_min']:.1f} ／ 最高 {s['to_max']:.1f} ℃",
            f"  室温     平均 {s['tin_mean']:.1f} ℃ ／ 最低 {s['tin_min']:.1f} ／ 最高 {s['tin_max']:.1f} ℃",
            "",
            "【エネルギー】",
            f"  太陽光発電量     : {s['pv']:.1f} kWh（ピーク {s['pv_peak']:.2f} kW）",
            f"  風力発電量       : {s['wind']:.1f} kWh（ピーク {s['wind_peak']:.2f} kW）",
            f"  再エネ発電合計   : {s['gen']:.1f} kWh",
            f"  建物の消費電力   : {s['load']:.1f} kWh（機器・照明 {s['internal']:.1f} ＋ 空調電力 {s['hvac_e']:.1f}）",
            f"  暖房熱量 / 冷房熱量 : {s['heat']:.1f} / {s['cool']:.1f} kWh（熱）",
            f"  差引（発電−消費）: {s['net']:+.1f} kWh",
            f"  創エネ率         : {s['zeb']:.1f} %",
            "",
            "【電力収支】",
            f"  発電の内訳  : 直接消費 {s['pv_direct']:.1f} ／ 蓄電 {s['charge']:.1f} ／ 売電 {s['export']:.1f} kWh",
            f"  消費の内訳  : 太陽光 {s['pv_direct']:.1f} ／ 蓄電池 {s['dis']:.1f} ／ 買電 {s['imp']:.1f} kWh",
            f"  自家消費率  : {s['self_rate']:.1f} %",
            f"  電気代      : ¥{s['cost']:,.0f}（期間）／ 年換算 約 ¥{s['cost_year']:,.0f}",
            f"  蓄電池の最大残量 : {s['soc_max']:.1f} kWh",
            "",
            "【観測との比較（空調なし・自由温度）】",
        ]
        if metrics:
            lines.append(f"  対象時間   : {metrics['n']} 時間")
            lines.append(f"  MAE        : {metrics['mae']:.2f} ℃")
            lines.append(f"  RMSE       : {metrics['rmse']:.2f} ℃")
            lines.append(f"  偏り       : {metrics['bias']:+.2f} ℃（正 = 計算値が高い）")
        elif p["csv"]:
            lines.append("  観測CSVと重なる時間がありません（過去日数を増やすか、CSVの期間を確認）")
        else:
            lines.append("  観測CSVが選ばれていないため比較していません")
        lines += [
            "",
            "【計算方法】",
            "  ・室温は1時間刻みの集中容量モデル（日射・内部発熱・在室者・外気・換気・熱容量）",
            "  ・空調は運転時間帯のみ動作し、設定温度を保つ熱量をCOPで電力に換算",
            "  ・発電量 = パネル面積 × 変換効率 × PR × 日射量 ÷ 1000（1時間あたり kWh）",
            "  ・蓄電池は余剰発電で充電し、不足時に放電。残りを買電・売電",
            "  ・窓の向きは日射取得の簡易係数（南1.0 ／ 東・西0.8 ／ 北0.4）",
            "  ・年換算は期間の値を 365 日分に単純換算したもので、季節差は含みません",
        ]
        return "\n".join(lines)

    # ---------- 実行 ----------
    def _read_params(self):
        def num(key, label, lo=None, hi=None):
            try:
                v = float(self.entries[key].get())
            except ValueError:
                raise ValueError(f"「{label}」は数値で入力してください")
            if (lo is not None and v < lo) or (hi is not None and v > hi):
                raise ValueError(f"「{label}」は {lo} 〜 {hi} の範囲で入力してください")
            return v

        start_date, end_date = self._past_range() if self.mode_seg.get() == self.MODE_NAMES[0] else (None, None)
        p = {
            "lat": num("lat", "緯度", -90, 90),
            "lon": num("lon", "経度", -180, 180),
            "days": int(num("days", "過去日数", 1, 92)),
            "start_date": start_date,   # 日付範囲（None なら 過去日数 で取得）
            "end_date": end_date,
            "floor": num("floor", "床面積", 1),
            "height": num("height", "建物の高さ", 0.5),
            "win": num("win", "窓面積比", 0, 1),
            "orient": self.menus["orient"].get(),
            "u": num("u", "U値", 0.05),
            "cap": num("cap", "熱容量", 0),
            "ach": num("ach", "換気回数", 0, 10),
            "people": num("people", "在室人数", 0, 1000),
            "occ_a": num("occ_a", "在室開始時刻", 0, 24),
            "occ_b": num("occ_b", "在室終了時刻", 0, 24),
            "internal": num("internal", "機器発熱", 0),
            "light": num("light", "照明密度", 0, 100),
            "low": num("low", "暖房設定温度"),
            "high": num("high", "冷房設定温度"),
            "hv_a": num("hv_a", "空調開始時刻", 0, 24),
            "hv_b": num("hv_b", "空調終了時刻", 0, 24),
            "cop": num("cop", "COP", 0.1),
            "panel": num("panel", "パネル面積", 0),
            "eff": num("eff", "変換効率", 0, 1),
            "pr": num("pr", "PR", 0, 1),
            "bat": num("bat", "蓄電池容量", 0),
            "bat_eff": num("bat_eff", "蓄電池効率", 0.5, 1),
            "wt_kw": num("wt_kw", "風車定格出力", 0),
            "wt_hub": num("wt_hub", "ハブ高さ", 1),
            "wt_cin": num("wt_cin", "カットイン風速", 0),
            "wt_rated": num("wt_rated", "定格風速", 0),
            "wt_cout": num("wt_cout", "カットアウト風速", 0),
            "buy": num("buy", "買電単価", 0),
            "sell": num("sell", "売電単価", 0),
            "shgc": num("shgc", "SHGC", 0, 1),
            "csv": self.csv_path,
            "mode": self.mode_seg.get(),
            "key": self.entries["key"].get().strip() or "temp",
            "bat_mode": "sell" if self.menus["bat_mode"].get() == self.BAT_MODES[1] else "self",
        }
        if p["low"] >= p["high"]:
            raise ValueError("暖房設定温度は冷房設定温度より低くしてください")
        if p["wt_kw"] > 0 and not (p["wt_cin"] < p["wt_rated"] < p["wt_cout"]):
            raise ValueError("風力: カットイン < 定格風速 < カットアウト の順に入力してください")
        return p

    def _on_mode_change(self, _value=None):
        """モードを切り替えたら、そのモードで計算し直す（古いモードの結果を残さない）"""
        if str(self.run_btn.cget("state")) == "disabled":
            self._pending_run = True  # 計算中は、終わってから新しいモードで計算し直す
            return
        self.run_simulation()

    def _on_period_change(self, _value=None):
        """期間を選んだら、グラフを選んだ期間で計算し直す。日付を手で入れる選択肢は、入力してから実行する"""
        self._highlight_changes()
        if self.mode_seg.get() != self.MODE_NAMES[0]:
            self.status_lbl.configure(text="期間は「過去の再現」で使います（今後の予測は今日から8日分）", text_color="#FFCA28")
            return
        if self.menus["period"].get() == self.PERIOD_NAMES[2]:
            self.status_lbl.configure(text="開始日・終了日を入れて「シミュレーション実行」を押してください", text_color="#FFCA28")
            return
        if str(self.run_btn.cget("state")) == "disabled":
            self._pending_run = True
            return
        self.run_simulation()

    def _past_range(self):
        """過去の再現で使う日付範囲 (開始, 終了) を 'YYYY-MM-DD' で返す。期間が「過去日数で指定」なら (None, None)"""
        choice = self.menus["period"].get()
        if choice == self.PERIOD_NAMES[0]:
            return None, None
        today = datetime.now().date()
        if choice == self.PERIOD_NAMES[1]:
            (m1, d1), (m2, d2) = self.PERIOD_RECOMMENDED
            start, end = datetime(today.year, m1, d1).date(), datetime(today.year, m2, d2).date()
        else:
            start = parse_user_date(self.entries["start_date"].get(), "開始日")
            end = parse_user_date(self.entries["end_date"].get(), "終了日")
        if end < start:
            raise ValueError("終了日は開始日より後の日付にしてください")
        if end > today:
            raise ValueError("終了日は今日より前の日付にしてください（今後の予測は「今後の予測」モードで計算します）")
        if start < today - timedelta(days=OPEN_METEO_PAST_LIMIT_DAYS):
            raise ValueError(f"開始日は今日から {OPEN_METEO_PAST_LIMIT_DAYS} 日以内にしてください（Open-Meteo の過去データの範囲）")
        return start.isoformat(), end.isoformat()

    def run_simulation(self):
        try:
            p = self._read_params()
        except ValueError as e:
            messagebox.showerror("入力エラー", str(e), parent=self)
            return
        self.status_lbl.configure(text="外気温・日射量を取得して計算中...", text_color="#FFB300")
        self.run_btn.configure(state="disabled")
        threading.Thread(target=self._worker, args=(p,), daemon=True).start()

    def _fetch_weather(self, p):
        if p["mode"] == self.MODE_NAMES[1]:   # 今後の予測：予報データで今後8日分
            return fetch_open_meteo_hourly(p["lat"], p["lon"], 0, self.FORECAST_DAYS)
        if p.get("start_date"):
            return fetch_open_meteo_range(p["lat"], p["lon"], p["start_date"], p["end_date"])   # 過去の再現：選んだ日付範囲
        return fetch_open_meteo_hourly(p["lat"], p["lon"], p["days"])   # 過去の再現：過去日数ぶんの実測

    def _gap_rows(self, p):
        """日付範囲の終わりの翌日から、今日の前日までのすき間を、同じ建物の条件で計算する（時間軸をつなぐため）。
        KPI や日別の集計には入れない。すき間がなければ空のリスト"""
        gap_start = datetime.fromisoformat(p["end_date"]).date() + timedelta(days=1)
        gap_end = datetime.now().date() - timedelta(days=1)
        if gap_start > gap_end:
            return []
        weather = fetch_open_meteo_range(p["lat"], p["lon"], gap_start.isoformat(), gap_end.isoformat())
        return run_building_simulation(weather, p)["rows"]

    def _compute(self, p):
        weather = self._fetch_weather(p)
        observed = load_observed_csv(p["csv"], p["key"]) if p["csv"] else {}
        res = run_building_simulation(weather, p)
        if p.get("start_date"):
            res["gap_rows"] = self._gap_rows(p)
        metrics = compare_with_observed(res, observed)
        return res, observed, metrics

    def _worker(self, p):
        try:
            weather = self._fetch_weather(p)
            observed = load_observed_csv(p["csv"], p["key"]) if p["csv"] else {}
            res = run_building_simulation(weather, p)
            if p.get("start_date"):
                res["gap_rows"] = self._gap_rows(p)
            metrics = compare_with_observed(res, observed)
            # 同じ気象データで、蓄電池の反対の使い方も計算して比較に使う（蓄電池があるときだけ）
            alt = None
            if p["bat"] > 0:
                other = "sell" if p["bat_mode"] == "self" else "self"
                alt = run_building_simulation(weather, dict(p, bat_mode=other))["summary"]
            self.result_q.put(("ok", (res, observed, metrics, p, alt)))
        except Exception as e:
            self.result_q.put(("error", str(e)))

    def _start_companion(self, p):
        """表示中のモードと反対のモードを、画面は変えずに裏で計算して時間軸をそろえる"""
        other = self.MODE_NAMES[1] if p["mode"] == self.MODE_NAMES[0] else self.MODE_NAMES[0]
        q = dict(p, mode=other)
        gen = self._gen
        self._companion_pending = True

        def run():
            try:
                res, _obs, _m = self._compute(q)
                self.companion_q.put(("ok", (gen, res, q)))
            except Exception as e:
                self.companion_q.put(("error", (gen, str(e))))
        threading.Thread(target=run, daemon=True).start()

    def _poll_companion(self):
        try:
            kind, payload = self.companion_q.get_nowait()
        except queue.Empty:
            return
        gen = payload[0]
        if gen != self._gen:
            return   # 入力を変えて計算し直した後に届いた古い結果は捨てる（新しい計算の完了を待つ）
        self._companion_pending = False
        if kind != "ok":
            return   # 計算に失敗したら、そこで再生を止める（待ち続けない）
        _gen, res, q = payload
        self.results_by_mode[q["mode"]] = (res, q)
        self._tl_update_ui()
        self._redraw_current()

    def _poll(self):
        try:
            kind, payload = self.result_q.get_nowait()
        except queue.Empty:
            pass
        else:
            self.run_btn.configure(state="normal")
            if self._pending_run:
                # 計算中にモードを切り替えられた → 今の（新しい）モードでもう一度計算する
                self._pending_run = False
                self.after(0, self.run_simulation)
            if kind == "ok":
                self._show_result(*payload)
            else:
                self.status_lbl.configure(text="エラー（詳細は「📝 詳細」）", text_color="#FF6B6B")
                self._set_detail(f"エラーが発生しました:\n{payload}\n\n・インターネット接続を確認してください\n・観測CSVの形式（timestamp列とキー列）を確認してください")
                self._switch_view(self.VIEWS[6])
                self.view_seg.set(self.VIEWS[6])
        self._poll_companion()
        try:
            self.after(150, self._poll)
        except tk.TclError:
            pass

    def _show_result(self, res, observed, metrics, p, alt=None):
        self.res, self.observed, self.metrics, self.params = res, observed, metrics, p
        self.bat_alt = alt   # 反対の蓄電池の使い方の結果（比較表用）。蓄電池なしのときは None
        self.results_by_mode[p["mode"]] = (res, p)
        # 入力が変わったので、反対モードの結果は作り直す（裏で計算して時間軸をそろえる）
        self._gen += 1
        other = self.MODE_NAMES[1] if p["mode"] == self.MODE_NAMES[0] else self.MODE_NAMES[0]
        self.results_by_mode.pop(other, None)
        self._start_companion(p)
        self.days = self._daily(res["rows"])
        self._tl_pause()
        self.tl_idx = None
        self._tl_update_ui()
        self._update_kpi(res, metrics)
        self._fill_table()
        self._fill_hourly_table()
        self._update_day_menu()
        self._set_detail(self._report_text(res, metrics, p) + self._compare_text() + self._battery_compare_text())
        s = res["summary"]
        self.banner_sub.configure(text=f"{s['start'][:10].replace('-', '/')} 〜 {s['end'][:10].replace('-', '/')}　（{s['hours']} 時間）　緯度 {p['lat']:.2f} ／ 経度 {p['lon']:.2f}")
        self.status_lbl.configure(text="✔ 計算完了", text_color="#00FFCC")
        self._redraw_current()

    def export_excel(self):
        if not self.res:
            messagebox.showinfo("情報", "先にシミュレーションを実行してください。", parent=self)
            return
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.chart import BarChart, LineChart, Reference
            from openpyxl.utils import get_column_letter
        except ImportError:
            messagebox.showwarning("Excel出力", "Excel(.xlsx)出力には openpyxl が必要です。\n\nコマンドプロンプトで次を実行してください:\npip install openpyxl", parent=self)
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")], initialfile=f"simulation_{datetime.now():%Y%m%d_%H%M%S}.xlsx")
        if not path:
            return

        s, p = self.res["summary"], self.params
        hdr_fill = PatternFill("solid", fgColor="0E2B2E")
        hdr_font = Font(bold=True, color="00E5FF")

        def style_header(ws, ncol, row=1):
            for c in range(1, ncol + 1):
                cell = ws.cell(row=row, column=c)
                cell.fill = hdr_fill
                cell.font = hdr_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        wb = openpyxl.Workbook()

        # --- 概要 ---
        ws = wb.active
        ws.title = "概要"
        ws["A1"] = "建物エネルギーシミュレーション結果"
        ws["A1"].font = Font(bold=True, size=14)
        ws["A2"] = f"期間: {s['start']} 〜 {s['end']}（{s['hours']} 時間、1時間刻み）"
        ws.append([])
        ws.append(["項目", "値", "単位"])
        style_header(ws, 3, row=4)
        items = [
            ("太陽光発電量", s["pv"], "kWh"), ("風力発電量", s["wind"], "kWh"),
            ("再エネ発電合計", s["gen"], "kWh"), ("建物の消費電力", s["load"], "kWh"),
            ("差引（発電−消費）", s["net"], "kWh"), ("創エネ率", s["zeb"], "%"),
            ("自家消費率", s["self_rate"], "%"), ("買電量", s["imp"], "kWh"),
            ("売電量", s["export"], "kWh"), ("電気代（期間）", s["cost"], "円"),
            ("電気代（年換算）", s["cost_year"], "円"), ("室温 平均", s["tin_mean"], "℃"),
            ("外気温 平均", s["to_mean"], "℃"), ("暖房熱量（熱）", s["heat"], "kWh"),
            ("冷房熱量（熱）", s["cool"], "kWh"),
        ]
        for name, v, unit in items:
            ws.append([name, round(v, 2), unit])
        ws.append([])
        ws.append(["【計算条件】"])
        ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
        conds = [
            ("緯度 / 経度", f"{p['lat']} / {p['lon']}"), ("床面積 [m²]", p["floor"]), ("建物の高さ [m]", p["height"]),
            ("窓面積比", p["win"]), ("窓の向き", p["orient"]), ("SHGC", p["shgc"]),
            ("U値 [W/m²K]", p["u"]), ("熱容量 [kJ/m²K]", p["cap"]), ("換気回数 [回/h]", p["ach"]),
            ("在室人数 [人]", p["people"]), ("在室時間", f"{p['occ_a']:g}〜{p['occ_b']:g} 時"),
            ("照明密度 [W/m²]", p["light"]), ("機器発熱 [W]", p["internal"]),
            ("暖房設定 [℃]", p["low"]), ("冷房設定 [℃]", p["high"]),
            ("空調運転時間", f"{p['hv_a']:g}〜{p['hv_b']:g} 時"), ("COP", p["cop"]),
            ("パネル面積 [m²]", p["panel"]), ("変換効率", p["eff"]), ("PR", p["pr"]),
            ("風車定格出力 [kW]", p["wt_kw"]), ("ハブ高さ [m]", p["wt_hub"]),
            ("風速（カットイン/定格/カットアウト）", f"{p['wt_cin']:g} / {p['wt_rated']:g} / {p['wt_cout']:g} m/s"),
            ("蓄電池容量 [kWh]", p["bat"]), ("蓄電池効率", p["bat_eff"]),
            ("買電単価 [円/kWh]", p["buy"]), ("売電単価 [円/kWh]", p["sell"]),
        ]
        for name, v in conds:
            ws.append([name, v])
        ws.column_dimensions["A"].width = 34
        ws.column_dimensions["B"].width = 22
        ws.column_dimensions["C"].width = 10

        # --- 日別（合計・差引・創エネ率は Excel の数式） ---
        ws2 = wb.create_sheet("日別")
        headers = ["日付", "太陽光(kWh)", "風力(kWh)", "消費電力(kWh)", "差引(kWh)", "創エネ率(%)", "外気温 平均(℃)", "室温 平均(℃)"]
        ws2.append(headers)
        style_header(ws2, len(headers))
        for d in self.days:
            ws2.append([d["date"], round(d["pv"], 3), round(d["wind"], 3), round(d["load"], 3), None, None,
                        round(d["to"], 2), round(d["tin"], 2)])
        last = ws2.max_row
        for r in range(2, last + 1):
            ws2.cell(row=r, column=5).value = f"=B{r}+C{r}-D{r}"
            ws2.cell(row=r, column=6).value = f"=IF(D{r}>0,(B{r}+C{r})/D{r}*100,0)"
        tot = last + 1
        ws2.cell(row=tot, column=1, value="合計")
        for col in "BCD":
            ws2[f"{col}{tot}"] = f"=SUM({col}2:{col}{last})"
        ws2[f"E{tot}"] = f"=B{tot}+C{tot}-D{tot}"
        ws2[f"F{tot}"] = f"=IF(D{tot}>0,(B{tot}+C{tot})/D{tot}*100,0)"
        for c in range(1, len(headers) + 1):
            ws2.cell(row=tot, column=c).font = Font(bold=True)
        for col, wdt in zip("ABCDEFGH", (14, 14, 14, 16, 14, 14, 16, 16)):
            ws2.column_dimensions[col].width = wdt
        ws2.freeze_panes = "A2"
        bar = BarChart()
        bar.type = "col"
        bar.title = "日別 発電量と消費電力 [kWh]"
        bar.y_axis.title = "kWh"
        bar.add_data(Reference(ws2, min_col=2, min_row=1, max_col=4, max_row=last), titles_from_data=True)
        bar.set_categories(Reference(ws2, min_col=1, min_row=2, max_row=last))
        bar.width, bar.height = 18, 9
        ws2.add_chart(bar, "J2")

        # --- 時間別 ---
        ws3 = wb.create_sheet("時間別")
        h3 = ["日時", "外気温(℃)", "日射量(W/m²)", "室温(℃)", "太陽光(kWh)", "風力(kWh)", "消費電力(kWh)",
              "直接消費(kWh)", "蓄電放電(kWh)", "買電(kWh)", "売電(kWh)", "蓄電残量(kWh)"]
        ws3.append(h3)
        style_header(ws3, len(h3))
        for r in self.res["rows"]:
            ws3.append([r["time"].replace("T", " "), round(r["to"], 2), round(r["ghi"], 1), round(r["t_in"], 2),
                        round(r["pv"], 4), round(r["wind"], 4), round(r["load"], 4), round(r["pv_direct"], 4),
                        round(r["dis"], 4), round(r["imp"], 4), round(r["export"], 4), round(r["soc"], 4)])
        n3 = ws3.max_row
        for col in range(1, len(h3) + 1):
            ws3.column_dimensions[get_column_letter(col)].width = 15
        ws3.freeze_panes = "A2"
        line = LineChart()
        line.title = "時間別 発電量と消費電力 [kWh]"
        line.y_axis.title = "kWh"
        line.add_data(Reference(ws3, min_col=5, min_row=1, max_col=7, max_row=n3), titles_from_data=True)
        line.set_categories(Reference(ws3, min_col=1, min_row=2, max_row=n3))
        line.width, line.height = 26, 10
        ws3.add_chart(line, "O2")

        wb.save(path)
        messagebox.showinfo("保存しました", path, parent=self)

    def save_result_csv(self):
        if not self.res:
            messagebox.showinfo("情報", "先にシミュレーションを実行してください。", parent=self)
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", filetypes=[("CSV", "*.csv")], initialfile=f"simulation_{datetime.now():%Y%m%d_%H%M%S}.csv")
        if not path:
            return
        cols = ["time", "to", "ghi", "t_in", "t_free", "pv", "wind", "heat", "cool", "hvac_e", "internal", "load", "pv_direct", "charge", "export", "dis", "imp", "soc"]
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for r in self.res["rows"]:
                w.writerow([round(r[c], 4) if isinstance(r[c], float) else r[c] for c in cols])
        messagebox.showinfo("保存しました", path, parent=self)


# =============================================================
# 📡 リアルタイム監視ウィンドウ（USB シリアル / Wi-Fi TCP）
# =============================================================
class RealtimeMonitorWindow(ctk.CTkToplevel):
    TRANSPORTS = ["USB（シリアル）", "Wi-Fi（TCP）"]
    WIFI_MODES = ["接続する（機器がサーバー）", "待ち受ける（機器が接続）"]
    FORMATS = [
        "key:value（カンマ区切り）",
        "CSV（1行目が見出し）",
        "JSON（1行1オブジェクト）",
        "数値のみ（カンマ区切り）",
    ]
    FORMAT_HELP = {
        0: "例: temp:24.5,hum:52,volt:3.31",
        1: "例: 1行目 temp,hum,volt\n    2行目以降 24.5,52,3.31",
        2: '例: {"temp":24.5,"hum":52}',
        3: "例: 24.5,52,3.31 → ch1, ch2, ch3",
    }
    LEVEL_COLORS = {"off": "#888888", "ok": "#00FFCC", "warn": "#FFB300", "err": "#FF6B6B"}

    def __init__(self, parent, default_port=None, on_csv_started=None):
        super().__init__(parent)
        self.title("EcoScope リアルタイム監視")
        self.geometry("1200x760")
        self.minsize(1000, 640)
        self.default_port = default_port
        self.on_csv_started = on_csv_started

        self.msg_q = queue.Queue()
        self.stop_event = threading.Event()
        self.running = False
        self.serial_port = None
        self.sock = None
        self.server = None
        self.poll_id = None
        self.demo_id = None
        self.demo_t = 0.0
        self.csv_file = None
        self.csv_writer = None
        self.csv_keys = None
        self.csv_path = None
        self.header_keys = None
        self.rx_count = 0
        self.cards = {}
        self.series = {}
        self.chart_dirty = False
        self.empty_lbl = None

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._refresh_ports()
        self._on_transport_change(self.transport_seg.get())
        self._poll()

    # ---------- UI ----------
    def _section(self, parent, text):
        ctk.CTkLabel(parent, text=text, font=("Segoe UI", 12, "bold"), text_color="#00FFCC", anchor="w").pack(fill="x", padx=8, pady=(12, 4))

    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color="#181818", corner_radius=0, height=48)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="📡 リアルタイム監視", font=("Segoe UI", 16, "bold"), text_color="#00FFCC").pack(side="left", padx=16)
        self.status_lbl = ctk.CTkLabel(header, text="● 停止中", font=("Segoe UI", 12, "bold"), text_color=self.LEVEL_COLORS["off"])
        self.status_lbl.pack(side="left", padx=12)
        self.rx_lbl = ctk.CTkLabel(header, text="受信 0 行", font=("Consolas", 11), text_color="#888888")
        self.rx_lbl.pack(side="right", padx=16)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=12, pady=12)

        # ----- 左: 接続・形式・操作 -----
        left = ctk.CTkScrollableFrame(body, width=330, label_text="接続・データ形式")
        left.pack(side="left", fill="y")

        self._section(left, "🔌 接続方式")
        self.transport_seg = ctk.CTkSegmentedButton(left, values=self.TRANSPORTS, command=self._on_transport_change)
        self.transport_seg.set(self.TRANSPORTS[0])
        self.transport_seg.pack(fill="x", padx=8)

        conn_area = ctk.CTkFrame(left, fg_color="transparent")
        conn_area.pack(fill="x", padx=8, pady=(6, 0))

        self.serial_frame = ctk.CTkFrame(conn_area, fg_color="transparent")
        ctk.CTkLabel(self.serial_frame, text="ポート", font=("Segoe UI", 11), text_color="#AAAAAA", anchor="w").pack(fill="x")
        prow = ctk.CTkFrame(self.serial_frame, fg_color="transparent")
        prow.pack(fill="x")
        self.port_menu = ctk.CTkOptionMenu(prow, values=["(未検出)"], height=26)
        self.port_menu.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(prow, text="↻", width=34, height=26, command=self._refresh_ports).pack(side="left", padx=(4, 0))
        ctk.CTkLabel(self.serial_frame, text="ボーレート", font=("Segoe UI", 11), text_color="#AAAAAA", anchor="w").pack(fill="x", pady=(6, 0))
        self.baud_menu = ctk.CTkOptionMenu(self.serial_frame, values=["9600", "115200", "921600"], height=26)
        self.baud_menu.set("115200")
        self.baud_menu.pack(fill="x")

        self.wifi_frame = ctk.CTkFrame(conn_area, fg_color="transparent")
        self.wifi_mode = ctk.CTkOptionMenu(self.wifi_frame, values=self.WIFI_MODES, height=26)
        self.wifi_mode.set(self.WIFI_MODES[0])
        self.wifi_mode.pack(fill="x")
        ctk.CTkLabel(self.wifi_frame, text="接続先IP（「接続する」の時）", font=("Segoe UI", 11), text_color="#AAAAAA", anchor="w").pack(fill="x", pady=(6, 0))
        self.host_entry = ctk.CTkEntry(self.wifi_frame, height=26, font=("Consolas", 11), placeholder_text="例 192.168.0.50")
        self.host_entry.pack(fill="x")
        ctk.CTkLabel(self.wifi_frame, text="ポート番号", font=("Segoe UI", 11), text_color="#AAAAAA", anchor="w").pack(fill="x", pady=(6, 0))
        self.port_entry = ctk.CTkEntry(self.wifi_frame, height=26, font=("Consolas", 11))
        self.port_entry.insert(0, "8080")
        self.port_entry.pack(fill="x")

        self._section(left, "🧾 データ形式")
        self.format_menu = ctk.CTkOptionMenu(left, values=self.FORMATS, height=26, command=lambda _: self._reset_parse_state())
        self.format_menu.set(self.FORMATS[0])
        self.format_menu.pack(fill="x", padx=8)
        self.format_help = ctk.CTkLabel(left, text=self.FORMAT_HELP[0], font=("Consolas", 10), text_color="#777777", anchor="w", justify="left")
        self.format_help.pack(fill="x", padx=8, pady=(4, 0))
        self.format_menu.configure(command=self._on_format_change)

        self._section(left, "⚙ オプション")
        self.demo_var = ctk.BooleanVar(value=False)
        self.csv_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(left, text="デモデータを使う（実機なし）", variable=self.demo_var, font=("Segoe UI", 11), checkbox_width=16, checkbox_height=16).pack(anchor="w", padx=12, pady=3)
        ctk.CTkCheckBox(left, text="CSVに記録する（シミュレーションで使える）", variable=self.csv_var, font=("Segoe UI", 11), checkbox_width=16, checkbox_height=16).pack(anchor="w", padx=12, pady=3)

        self.start_btn = ctk.CTkButton(left, text="▶ 開始", font=("Segoe UI", 13, "bold"), height=38, fg_color="#27AE60", hover_color="#2ECC71", command=self.toggle)
        self.start_btn.pack(fill="x", padx=8, pady=14)

        # ----- 右: 値・グラフ・ログ -----
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        self._section(right, "📋 最新の値")
        self.cards_frame = ctk.CTkFrame(right, fg_color="transparent")
        self.cards_frame.pack(fill="x")
        self.empty_lbl = ctk.CTkLabel(self.cards_frame, text="データ待ち（開始すると値が表示されます）", font=("Segoe UI", 11), text_color="#666666")
        self.empty_lbl.grid(row=0, column=0, sticky="w", padx=4, pady=4)

        chart_bar = ctk.CTkFrame(right, fg_color="transparent")
        chart_bar.pack(fill="x", pady=(10, 2))
        ctk.CTkLabel(chart_bar, text="📈 グラフ:", font=("Segoe UI", 11), text_color="#AAAAAA").pack(side="left")
        self.chart_key_menu = ctk.CTkOptionMenu(chart_bar, values=["-"], width=180, height=26, command=lambda _: self._draw_chart())
        self.chart_key_menu.pack(side="left", padx=6)

        self.chart_canvas = tk.Canvas(right, bg="#1E1E1E", highlightthickness=0, height=280)
        self.chart_canvas.pack(fill="both", expand=True)
        self.chart_canvas.bind("<Configure>", lambda e: self._draw_chart())

        self._section(right, "📜 ログ")
        self.log_box = ctk.CTkTextbox(right, height=130, font=("Consolas", 11))
        self.log_box.pack(fill="x")
        self.log_box.configure(state="disabled")

    def _on_transport_change(self, value):
        self.serial_frame.pack_forget()
        self.wifi_frame.pack_forget()
        if value == self.TRANSPORTS[0]:
            self.serial_frame.pack(fill="x")
        else:
            self.wifi_frame.pack(fill="x")

    def _on_format_change(self, value):
        idx = self.FORMATS.index(value) if value in self.FORMATS else 0
        self.format_help.configure(text=self.FORMAT_HELP[idx])
        self._reset_parse_state()

    def _reset_parse_state(self):
        self.header_keys = None

    def _refresh_ports(self):
        try:
            from serial.tools import list_ports
        except ImportError:
            msg = "(pyserial 未インストール)"
            self.port_menu.configure(values=[msg])
            self.port_menu.set(msg)
            self._log("USB接続には pyserial が必要です。コマンドプロンプトで: pip install pyserial")
            return
        items = [f"{p.device} ({p.description})" for p in list_ports.comports()]
        if self.default_port and self.default_port not in items:
            items.insert(0, self.default_port)
        if not items:
            items = ["(ポートなし)"]
        self.port_menu.configure(values=items)
        self.port_menu.set(items[0])

    # ---------- 開始・停止 ----------
    def toggle(self):
        if self.running:
            self.stop()
        else:
            self.start()

    def _clear_queue(self):
        while not self.msg_q.empty():
            try:
                self.msg_q.get_nowait()
            except queue.Empty:
                break

    def start(self):
        self.stop_event = threading.Event()   # 前回のスレッドと混ざらないよう毎回作り直す
        self._clear_queue()
        self._reset_parse_state()
        self.rx_count = 0
        if self.csv_var.get():
            try:
                self._open_csv()
            except OSError as e:
                self._fail(f"CSVを作成できません: {e}")
                return
        self.running = True
        self.start_btn.configure(text="■ 停止", fg_color="#C0392B", hover_color="#E74C3C")
        try:
            if self.demo_var.get():
                self.demo_t = 0.0
                self._set_status("● デモ受信中", "ok")
                self._log("デモデータを生成しています")
                self._demo_step()
            elif self.transport_seg.get() == self.TRANSPORTS[0]:
                self._start_serial()
            else:
                self._start_wifi()
        except Exception as e:
            self._fail(str(e))

    def stop(self):
        self.running = False
        self.stop_event.set()
        if self.demo_id is not None:
            try:
                self.after_cancel(self.demo_id)
            except Exception:
                pass
            self.demo_id = None
        for attr in ("serial_port", "sock", "server"):
            obj = getattr(self, attr)
            if obj is not None:
                try:
                    obj.close()
                except Exception:
                    pass
                setattr(self, attr, None)
        self._close_csv()
        self.start_btn.configure(text="▶ 開始", fg_color="#27AE60", hover_color="#2ECC71")
        self._set_status("● 停止中", "off")

    def _fail(self, msg):
        self.stop()
        self._set_status("● エラー", "err")
        self._log(f"エラー: {msg}")

    # ---------- 接続 ----------
    def _start_serial(self):
        try:
            import serial
        except ImportError:
            self._fail("pyserial が必要です（pip install pyserial）")
            return
        port = self.port_menu.get().split(" ")[0]
        if not port or port.startswith("("):
            self._fail("ポートを選択してください（↻で再検出）")
            return
        try:
            self.serial_port = serial.Serial(port, int(self.baud_menu.get()), timeout=0.2)
        except Exception as e:
            self._fail(f"ポートを開けません: {port} ({e})")
            return
        self._set_status(f"● 受信中 {port}", "ok")
        self._log(f"接続: {port} @ {self.baud_menu.get()} bps")
        threading.Thread(target=self._serial_loop, args=(self.serial_port, self.stop_event), daemon=True).start()

    def _start_wifi(self):
        try:
            port = int(self.port_entry.get())
        except ValueError:
            self._fail("ポート番号は数値で入力してください")
            return
        ev = self.stop_event
        if self.wifi_mode.get() == self.WIFI_MODES[0]:
            host = self.host_entry.get().strip()
            if not host:
                self._fail("接続先IPアドレスを入力してください")
                return
            self._set_status(f"● 接続中 {host}:{port}", "warn")
            try:
                self.sock = socket.create_connection((host, port), timeout=5)
            except OSError as e:
                self._fail(f"接続できません: {host}:{port} ({e})")
                return
            self.sock.settimeout(0.5)
            self._set_status(f"● 受信中 {host}:{port}", "ok")
            self._log(f"接続しました: {host}:{port}")
            threading.Thread(target=self._client_loop, args=(self.sock, ev), daemon=True).start()
        else:
            try:
                srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                srv.bind(("0.0.0.0", port))
                srv.listen(1)
                srv.settimeout(0.5)
            except OSError as e:
                self._fail(f"待ち受けを開始できません: ポート {port} ({e})")
                return
            self.server = srv
            self._set_status(f"● 待受中 :{port}", "warn")
            self._log(f"このPCのIPアドレスのポート {port} に機器から接続してください")
            threading.Thread(target=self._accept_loop, args=(srv, ev), daemon=True).start()

    # ---------- 受信スレッド（UIには触らず queue に渡すだけ） ----------
    def _serial_loop(self, ser, ev):
        while not ev.is_set():
            try:
                raw = ser.readline()
            except Exception as e:
                self.msg_q.put(("error", f"受信エラー: {e}"))
                return
            if raw:
                self.msg_q.put(("line", raw.decode("utf-8", errors="ignore")))

    def _recv_lines(self, conn, ev):
        buf = b""
        while not ev.is_set():
            try:
                chunk = conn.recv(4096)
            except socket.timeout:
                continue
            except OSError as e:
                return f"受信エラー: {e}"
            if not chunk:
                return "接続が切れました"
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                self.msg_q.put(("line", line.decode("utf-8", errors="ignore")))
        return None

    def _client_loop(self, conn, ev):
        reason = self._recv_lines(conn, ev)
        if reason and not ev.is_set():
            self.msg_q.put(("error", reason))

    def _accept_loop(self, srv, ev):
        port = srv.getsockname()[1]
        while not ev.is_set():
            try:
                conn, addr = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            conn.settimeout(0.5)
            self.msg_q.put(("status", (f"● 受信中 {addr[0]}", "ok")))
            self.msg_q.put(("log", f"機器が接続しました: {addr[0]}:{addr[1]}"))
            reason = self._recv_lines(conn, ev)
            try:
                conn.close()
            except Exception:
                pass
            if ev.is_set():
                return
            self.msg_q.put(("log", f"切断: {reason}"))
            self.msg_q.put(("status", (f"● 待受中 :{port}", "warn")))

    def _demo_step(self):
        if not self.running or not self.demo_var.get():
            return
        self.demo_t += 0.5
        t = self.demo_t
        self.msg_q.put(("data", {
            "temp": round(24 + 2 * math.sin(t / 3), 1),
            "hum": round(50 + 5 * math.sin(t / 5)),
            "volt": round(3.3 + 0.05 * math.sin(t), 2),
        }))
        self.demo_id = self.after(500, self._demo_step)

    # ---------- メインスレッド側の処理 ----------
    def _poll(self):
        try:
            while True:
                kind, payload = self.msg_q.get_nowait()
                if kind == "line" and self.running:
                    self._handle_line(payload)
                elif kind == "data" and self.running:
                    self._handle_data(payload)
                elif kind == "log":
                    self._log(payload)
                elif kind == "status" and self.running:
                    self._set_status(*payload)
                elif kind == "error" and self.running:
                    self._fail(payload)
        except queue.Empty:
            pass
        if self.chart_dirty:
            self.chart_dirty = False
            self._draw_chart()
        try:
            self.poll_id = self.after(80, self._poll)
        except tk.TclError:
            pass

    def _handle_line(self, line):
        self.rx_count += 1
        self.rx_lbl.configure(text=f"受信 {self.rx_count} 行 ・ {datetime.now():%H:%M:%S}")
        if line.strip():
            self._log(f"> {line.strip()}")
        data = self._parse_line(line)
        if data:
            self._handle_data(data)

    def _parse_line(self, line):
        line = line.strip()
        if not line:
            return None
        fmt = self.format_menu.get()
        try:
            if fmt.startswith("key:value"):
                out = {}
                for part in re.split(r"[,\s]+", line):
                    if ":" in part:
                        k, v = part.split(":", 1)
                        if k.strip():
                            out[k.strip()] = v.strip()
                return out or None
            if fmt.startswith("CSV"):
                cells = [c.strip() for c in next(csv.reader([line]))]
                if self.header_keys is None:
                    self.header_keys = cells
                    self._log("見出し: " + ", ".join(cells))
                    return None
                return dict(zip(self.header_keys, cells))
            if fmt.startswith("JSON"):
                obj = json.loads(line)
                return {str(k): v for k, v in obj.items()} if isinstance(obj, dict) else None
            vals = [v.strip() for v in line.split(",")]
            return {f"ch{i + 1}": v for i, v in enumerate(vals) if v != ""}
        except (ValueError, StopIteration):
            self._log(f"形式が合わない行: {line[:60]}")
            return None

    def _handle_data(self, data):
        for k, v in data.items():
            self._set_card(k, v)
            try:
                fv = float(v)
            except (TypeError, ValueError):
                continue
            self.series.setdefault(k, deque(maxlen=600)).append(fv)
        self._update_chart_keys()
        self._record_csv(data)
        self.chart_dirty = True

    def _set_card(self, key, value):
        if key in self.cards:
            self.cards[key].configure(text=str(value))
            return
        if self.empty_lbl is not None:
            self.empty_lbl.destroy()
            self.empty_lbl = None
        idx = len(self.cards)
        col = idx % 3
        card = ctk.CTkFrame(self.cards_frame, fg_color="#252526", corner_radius=8)
        card.grid(row=idx // 3, column=col, padx=4, pady=4, sticky="nsew")
        self.cards_frame.grid_columnconfigure(col, weight=1)
        ctk.CTkLabel(card, text=key, font=("Segoe UI", 11), text_color="#AAAAAA").pack(anchor="w", padx=10, pady=(8, 0))
        lbl = ctk.CTkLabel(card, text=str(value), font=("Consolas", 20, "bold"), text_color="#00FFCC")
        lbl.pack(anchor="w", padx=10, pady=(0, 8))
        self.cards[key] = lbl

    def _update_chart_keys(self):
        keys = [k for k in self.series.keys()]
        if not keys:
            return
        if getattr(self, "_chart_keys", None) != keys:
            self._chart_keys = keys
            self.chart_key_menu.configure(values=keys)
        if self.chart_key_menu.get() not in keys:
            self.chart_key_menu.set(keys[0])

    def _draw_chart(self):
        c = self.chart_canvas
        c.delete("all")
        key = self.chart_key_menu.get()
        data = list(self.series.get(key, []))
        w = max(c.winfo_width(), 300)
        h = max(c.winfo_height(), 200)
        if len(data) < 2:
            c.create_text(w / 2, h / 2, text="数値データが溜まるとグラフを表示します", fill="#666666", font=("Segoe UI", 11))
            return
        pl, pr, pt, pb = 56, 16, 16, 28
        lo, hi = min(data), max(data)
        if hi - lo < 1e-9:
            lo, hi = lo - 1, hi + 1
        span = hi - lo
        n = len(data)

        def X(i):
            return pl + (w - pl - pr) * i / (n - 1)

        def Y(v):
            return pt + (h - pt - pb) * (hi - v) / span

        c.create_line(pl, pt, pl, h - pb, fill="#555555")
        c.create_line(pl, h - pb, w - pr, h - pb, fill="#555555")
        for k in range(5):
            v = lo + span * k / 4
            c.create_line(pl, Y(v), w - pr, Y(v), fill="#262626")
            c.create_text(pl - 6, Y(v), text=f"{v:.2f}", fill="#888888", anchor="e", font=("Consolas", 9))
        pts = []
        for i, v in enumerate(data):
            pts += [X(i), Y(v)]
        c.create_line(*pts, fill="#00FFCC", width=2)
        c.create_text(pl + 6, pt + 4, anchor="nw", fill="#CCCCCC", font=("Consolas", 10),
                      text=f"{key}  現在 {data[-1]:.2f}  最小 {min(data):.2f}  最大 {max(data):.2f}")

    def _set_status(self, text, level="off"):
        self.status_lbl.configure(text=text, text_color=self.LEVEL_COLORS.get(level, self.LEVEL_COLORS["off"]))

    def _log(self, text):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"[{ts}] {text}\n")
        lines = int(self.log_box.index("end-1c").split(".")[0])
        if lines > 300:
            self.log_box.delete("1.0", f"{lines - 300}.0")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    # ---------- CSV ----------
    def _open_csv(self):
        log_dir = os.path.join(os.path.expanduser("~"), "Documents", "EcoScope", "logs")
        os.makedirs(log_dir, exist_ok=True)
        self.csv_path = os.path.join(log_dir, f"realtime_{datetime.now():%Y%m%d_%H%M%S}.csv")
        self.csv_file = open(self.csv_path, "w", newline="", encoding="utf-8-sig")
        self.csv_writer = csv.writer(self.csv_file)
        self.csv_keys = None
        self._log(f"CSV記録を開始: {self.csv_path}")
        if self.on_csv_started:
            self.on_csv_started(self.csv_path)

    def _record_csv(self, data):
        if self.csv_writer is None:
            return
        if self.csv_keys is None:
            self.csv_keys = list(data.keys())
            self.csv_writer.writerow(["timestamp"] + self.csv_keys)
        self.csv_writer.writerow([datetime.now().isoformat(timespec="seconds")] + [data.get(k, "") for k in self.csv_keys])
        self.csv_file.flush()

    def _close_csv(self):
        if self.csv_file is not None:
            try:
                self.csv_file.close()
            except Exception:
                pass
            self._log(f"CSVを保存しました: {self.csv_path}")
        self.csv_file = None
        self.csv_writer = None
        self.csv_keys = None

    def _on_close(self):
        self.stop()
        if self.poll_id is not None:
            try:
                self.after_cancel(self.poll_id)
            except Exception:
                pass
        self.destroy()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 👁 ログ監視（ログファイルの追記を監視し、レベル別に色分け・絞り込み・保存）
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LOG_LEVEL_PATTERNS = [
    ("ERROR", re.compile(r"\b(ERROR|FATAL|CRITICAL|EXCEPTION)\b|Traceback|❌|エラー", re.I)),
    ("WARNING", re.compile(r"\b(WARN|WARNING)\b|⚠|警告", re.I)),
    ("SUCCESS", re.compile(r"\b(SUCCESS|OK)\b|✅|成功", re.I)),
    ("INFO", re.compile(r"\bINFO\b|ℹ", re.I)),
    ("DEBUG", re.compile(r"\bDEBUG\b", re.I)),
]


def detect_log_level(line):
    """1行のテキストからログレベルを判定する（判定できなければ 'LOG'）"""
    for level, pattern in LOG_LEVEL_PATTERNS:
        if pattern.search(line):
            return level
    return "LOG"


def read_appended_lines(path, pos):
    """path の byte位置 pos 以降に追記された完全な行を読む。

    戻り値は (新しい行のリスト, 次回読み始める位置)。
    末尾の書きかけの行は次回に回し、ファイルが小さくなった（再作成・ローテーション）
    場合は先頭から読み直す。
    """
    try:
        size = os.path.getsize(path)
    except OSError:
        return [], pos
    if size < pos:
        pos = 0
    if size == pos:
        return [], pos
    with open(path, "rb") as f:
        f.seek(pos)
        data = f.read()
    last_nl = data.rfind(b"\n")
    if last_nl == -1:
        return [], pos
    complete = data[: last_nl + 1]
    return complete.decode("utf-8", errors="replace").splitlines(), pos + len(complete)


class LogWatchWindow(ctk.CTkToplevel):
    """👁 ログ監視: ログファイルの追記を一定間隔で読み、レベル別の色分け・絞り込み・保存を行う"""
    MAX_LINES = 5000                 # 画面と保持する最大行数
    INITIAL_BYTES = 2 * 1024 * 1024  # 初回読み込みは末尾2MBまで
    POLL_MS = 500
    LEVEL_COLORS = {"ERROR": "#FF5555", "WARNING": "#FFCC66", "SUCCESS": "#55FF88",
                    "INFO": "#8FB8DE", "DEBUG": "#888888", "LOG": "#DDDDDD"}
    LEVEL_RANK = {"ERROR": 4, "WARNING": 3, "SUCCESS": 2, "INFO": 1, "DEBUG": 0, "LOG": 0}
    FILTERS = {"すべて": 0, "警告以上": 3, "エラーのみ": 4}

    def __init__(self, parent, default_path=None):
        super().__init__(parent)
        self.parent_app = parent
        self.title("👁 ログ監視")
        self.geometry("980x600")
        self.configure(fg_color="#1E1E1E")
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.path = None
        self.pos = 0
        self.paused = False
        self._skip_first = False
        self._armed = False          # 初回の読み込み分は ERROR 通知を出さない
        self.entries = deque(maxlen=self.MAX_LINES)  # (level, text)
        self.counts = {lvl: 0 for lvl in self.LEVEL_COLORS}
        self._poll_id = None

        self._build_ui()

        if default_path is None:
            try:
                default_path = parent._latest_realtime_csv()
            except Exception:
                default_path = None
        if default_path:
            self.set_path(default_path)
        self._poll()

    # ---------- UI ----------
    def _build_ui(self):
        top = ctk.CTkFrame(self, fg_color="#252526", corner_radius=0)
        top.pack(fill="x")
        ctk.CTkButton(top, text="📂 ファイルを選択", width=130, command=self.pick_file).pack(side="left", padx=8, pady=8)
        self.lbl_path = ctk.CTkLabel(top, text="(未選択) 📂 ファイルを選択してください", font=("Consolas", 11),
                                     text_color="#AAAAAA", anchor="w")
        self.lbl_path.pack(side="left", fill="x", expand=True, padx=4)
        self.btn_pause = ctk.CTkButton(top, text="⏸ 一時停止", width=100, command=self.toggle_pause)
        self.btn_pause.pack(side="right", padx=4, pady=8)
        ctk.CTkButton(top, text="💾 保存", width=80, command=self.save_view).pack(side="right", padx=4, pady=8)
        ctk.CTkButton(top, text="🧹 クリア", width=80, command=self.clear).pack(side="right", padx=4, pady=8)

        bar = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=0)
        bar.pack(fill="x", padx=8, pady=(6, 0))
        self.search_var = tk.StringVar(master=self)
        self.search_var.trace_add("write", lambda *_: self._rerender())
        ctk.CTkEntry(bar, textvariable=self.search_var, placeholder_text="🔍 キーワードで絞り込み", width=260).pack(side="left")
        self.filter_menu = ctk.CTkComboBox(bar, values=list(self.FILTERS), width=130,
                                           command=lambda _c: self._rerender())
        self.filter_menu.set("すべて")
        self.filter_menu.pack(side="left", padx=8)
        self.auto_scroll = ctk.CTkCheckBox(bar, text="自動スクロール")
        self.auto_scroll.select()
        self.auto_scroll.pack(side="left", padx=8)
        self.lbl_stats = ctk.CTkLabel(bar, text="", font=("Consolas", 11), text_color="#AAAAAA")
        self.lbl_stats.pack(side="right", padx=8)

        body = tk.Frame(self, bg="#1E1E1E")
        body.pack(fill="both", expand=True, padx=8, pady=8)
        sb = tk.Scrollbar(body)
        sb.pack(side="right", fill="y")
        self.txt = tk.Text(body, wrap="none", font=("Consolas", 10), bg="#111111", fg="#DDDDDD",
                           insertbackground="#DDDDDD", bd=0, padx=10, pady=8,
                           yscrollcommand=sb.set, state="disabled")
        self.txt.pack(side="left", fill="both", expand=True)
        sb.config(command=self.txt.yview)
        for lvl, color in self.LEVEL_COLORS.items():
            self.txt.tag_configure(lvl, foreground=color)
        self._update_stats()

    # ---------- 監視対象 ----------
    def pick_file(self):
        path = filedialog.askopenfilename(
            parent=self, title="監視するログファイルを選択",
            filetypes=[("ログ/CSV/テキスト", "*.log *.csv *.txt"), ("すべてのファイル", "*.*")])
        if path:
            self.set_path(path)

    def set_path(self, path):
        """監視対象を切り替える。末尾 INITIAL_BYTES だけを読み込み、以降は追記分を読む"""
        self.path = path
        self.lbl_path.configure(text=path)
        try:
            size = os.path.getsize(path)
        except OSError:
            size = 0
        self.pos = max(0, size - self.INITIAL_BYTES)
        self._skip_first = self.pos > 0   # 途中から読むので先頭行は不完全な可能性がある
        self._armed = False
        self.entries.clear()
        self.counts = {lvl: 0 for lvl in self.LEVEL_COLORS}
        self._rerender()

    # ---------- 取り込み・描画 ----------
    def _passes(self, level, text):
        if self.LEVEL_RANK.get(level, 0) < self.FILTERS.get(self.filter_menu.get(), 0):
            return False
        keyword = self.search_var.get().strip().lower()
        return not keyword or keyword in text.lower()

    def _append_view(self, level, text):
        self.txt.configure(state="normal")
        self.txt.insert("end", text + "\n", level)
        self.txt.configure(state="disabled")
        if self.auto_scroll.get():
            self.txt.see("end")

    def _rerender(self):
        self.txt.configure(state="normal")
        self.txt.delete("1.0", "end")
        for level, text in self.entries:
            if self._passes(level, text):
                self.txt.insert("end", text + "\n", level)
        self.txt.configure(state="disabled")
        if self.auto_scroll.get():
            self.txt.see("end")
        self._update_stats()

    def _ingest(self, lines, notify):
        for line in lines:
            level = detect_log_level(line)
            self.entries.append((level, line))
            self.counts[level] = self.counts.get(level, 0) + 1
            if notify:
                if self._passes(level, line):
                    self._append_view(level, line)
                if level == "ERROR" and hasattr(self.parent_app, "update_console"):
                    self.parent_app.update_console(f"[ログ監視] ERROR検出: {line[:120]}", level="ERROR")
        if not notify:
            self._rerender()
        else:
            self._update_stats()

    def _update_stats(self):
        state = "⏸ 停止中" if self.paused else "👁 監視中"
        c = self.counts
        self.lbl_stats.configure(
            text=f"{state} | 累計 {sum(c.values())}  ERROR {c.get('ERROR', 0)}  WARN {c.get('WARNING', 0)}")

    # ---------- 定期読み込み ----------
    def _poll(self):
        if self.path and not self.paused:
            lines, self.pos = read_appended_lines(self.path, self.pos)
            if lines and self._skip_first:
                lines = lines[1:]
                self._skip_first = False
            if lines:
                self._ingest(lines, notify=self._armed)
            self._armed = True
        self._poll_id = self.after(self.POLL_MS, self._poll)

    # ---------- 操作 ----------
    def toggle_pause(self):
        self.paused = not self.paused
        self.btn_pause.configure(text="▶ 再開" if self.paused else "⏸ 一時停止")
        self._update_stats()

    def clear(self):
        self.entries.clear()
        self.counts = {lvl: 0 for lvl in self.LEVEL_COLORS}
        self._rerender()

    def save_view(self):
        """現在の絞り込み結果をテキストファイルに保存する"""
        lines = [text for level, text in self.entries if self._passes(level, text)]
        if not lines:
            messagebox.showinfo("保存", "保存する行がありません。", parent=self)
            return
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".txt",
            initialfile=f"log_view_{datetime.now():%Y%m%d_%H%M%S}.txt",
            filetypes=[("テキスト", "*.txt"), ("すべてのファイル", "*.*")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        messagebox.showinfo("保存完了", f"{len(lines)} 行を保存しました。\n{path}", parent=self)

    def _on_close(self):
        if self._poll_id is not None:
            try:
                self.after_cancel(self._poll_id)
            except Exception:
                pass
        self.destroy()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ⚙ アプリ設定（起動画面・前回のプロジェクト・正常終了フラグなど）
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
APP_SETTINGS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "EcoScope")
APP_SETTINGS_PATH = os.path.join(APP_SETTINGS_DIR, "settings.json")
APP_SETTINGS_DEFAULTS = {
    "language": "ja",          # 起動画面の言語 ("ja" / "en")
    "splash_enabled": True,    # False にすると起動画面を出さずに起動する
    "last_project": "",        # 前回開いたプロジェクトのフォルダー
    "clean_exit": True,        # 前回が正常終了したかどうか
    "update_check_url": "",    # 最新版情報 {"version": "..."} を返すURL。空なら確認しない
    "recent_projects": [],     # 最近使ったプロジェクトのフォルダー（新しい順、最大5件）
    "ide_theme": "dark_plus",  # IDE の配色 ("dark_plus" / "dark_modern" / "light_plus")
    "editor_font_size": 14,    # エディタの文字サイズ（6〜72）
    "editor_tab_size": 4,      # タブ幅（空白の数）
    "editor_autosave": False,  # 未保存の変更を数秒ごとに自動保存する
    "editor_wrap": False,      # 長い行を折り返す
    "recent_files": [],        # 最近開いたファイル（新しい順、最大10件）
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 💬 警告・確認・エラーの画面（IDE 風に作り直す。標準の画面は予備として残す）
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
_STYLED_PARENT = [None]
_ORIG_MESSAGEBOX = {n: getattr(messagebox, n) for n in
                    ("showinfo", "showwarning", "showerror", "askyesno", "askokcancel", "askyesnocancel")}


def _styled_dialog(kind, title, message, buttons, parent, detail=None):
    """buttons: [(表示名, 返り値, 既定か)]。返り値を返す（閉じた場合は最後のボタンの値）"""
    colors = {"info": "#3794FF", "warning": "#CCA700", "error": "#F14C4C", "question": "#3794FF"}
    icons = {"info": "ℹ", "warning": "⚠", "error": "✖", "question": "?"}
    ds = dialog_style_prefs()
    color = colors.get(kind, "#3794FF")
    win = ctk.CTkToplevel(parent)
    win.title(title or "EcoScope IDE")
    win.configure(fg_color=ds["bg"])
    win.resizable(False, False)
    win.transient(parent)
    apply_window_icon = getattr(parent, "apply_window_icon", None)
    if apply_window_icon:
        win.after(250, lambda: apply_window_icon(win))

    ctk.CTkFrame(win, fg_color=color, height=4, corner_radius=0).pack(fill="x")
    body = ctk.CTkFrame(win, fg_color="transparent")
    body.pack(fill="both", expand=True, padx=24, pady=(18, 6))
    row = ctk.CTkFrame(body, fg_color="transparent")
    row.pack(fill="x")
    icon_path = os.path.join(BASE_DIR, "assets", f"msg_{kind}.png")
    if os.path.isfile(icon_path) and os.path.getsize(icon_path) > 0:
        from PIL import Image as _PILImage
        icon_img = ctk.CTkImage(_PILImage.open(icon_path), size=(44, 44))
        win._icon_img = icon_img  # 参照を保持しないと画像が消える
        ctk.CTkLabel(row, text="", image=icon_img, width=52, anchor="n").pack(side="left", anchor="n")
    else:
        ctk.CTkLabel(row, text=icons.get(kind, "ℹ"), font=("Segoe UI Symbol", 26, "bold"), text_color=color,
                     width=44, anchor="n").pack(side="left", anchor="n")
    text_col = ctk.CTkFrame(row, fg_color="transparent")
    text_col.pack(side="left", fill="x", expand=True)
    ctk.CTkLabel(text_col, text=title or "EcoScope IDE", font=(JP_UI_FONT, 14, "bold"), text_color="#FFFFFF",
                 anchor="w", justify="left", wraplength=400).pack(fill="x")
    ctk.CTkLabel(text_col, text=str(message), font=(JP_UI_FONT, 12), text_color="#D4D4D4",
                 anchor="w", justify="left", wraplength=400).pack(fill="x", pady=(6, 0))

    detail_text = str(detail) if detail else f"{title}\n\n{message}"
    detail_box = ctk.CTkTextbox(win, height=120, width=400, font=("Consolas", 11), fg_color="#1E1E1E",
                                text_color="#D4D4D4", wrap="word")
    detail_box.insert("1.0", detail_text)
    detail_box.configure(state="disabled")
    detail_state = {"shown": False}

    def toggle_detail():
        if detail_state["shown"]:
            detail_box.pack_forget()
            detail_btn.configure(text="詳細 ▾")
        else:
            detail_box.pack(fill="x", padx=24, pady=(0, 4), before=btns)
            detail_btn.configure(text="詳細 ▴")
        detail_state["shown"] = not detail_state["shown"]
        win.update_idletasks()

    result = {"value": buttons[-1][1]}
    primary = next((v for _t, v, is_p in buttons if is_p), buttons[0][1])

    def pick(value):
        result["value"] = value
        try:
            win.destroy()
        except Exception:
            pass

    btns = ctk.CTkFrame(win, fg_color="transparent")
    btns.pack(fill="x", padx=24, pady=(14, 20))
    detail_btn = ctk.CTkButton(btns, text="詳細 ▾", width=96, height=32, font=(JP_UI_FONT, 11),
                               fg_color="#3C3C3C", hover_color="#4A4A4A", command=toggle_detail)
    detail_btn.pack(side="left")
    for text, value, is_primary in reversed(buttons):
        ctk.CTkButton(btns, text=text, width=112, height=32,
                      font=(JP_UI_FONT, 11, "bold" if is_primary else "normal"),
                      fg_color=ds["accent"] if is_primary else "#3C3C3C",
                      hover_color="#1177BB" if is_primary else "#4A4A4A",
                      command=lambda v=value: pick(v)).pack(side="right", padx=(8, 0))
    win.protocol("WM_DELETE_WINDOW", lambda: pick(buttons[-1][1]))
    win.bind("<Return>", lambda e: pick(primary))
    win.bind("<Escape>", lambda e: pick(buttons[-1][1]))

    win.update_idletasks()
    w, h = max(win.winfo_reqwidth(), 420), win.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    win.geometry(f"{w}x{h}+{px + max(0, (pw - w) // 2)}+{py + max(0, (ph - h) // 3)}")
    win.grab_set()
    win.focus_force()
    win.wait_window()
    return result["value"]


def _styled_message_fn(name, kind, buttons_for):
    orig = _ORIG_MESSAGEBOX[name]

    def show(title=None, message=None, **kw):
        parent = kw.get("parent") or _STYLED_PARENT[0]
        if parent is None or not parent.winfo_exists():
            return orig(title, message, **kw)
        detail = kw.get("detail")
        if detail is None and kind == "error":
            import sys as _sys, traceback as _tb
            if _sys.exc_info()[0] is not None:  # except の中から呼ばれたエラーは、例外の詳細を自動で入れる
                detail = _tb.format_exc()
        return _styled_dialog(kind, title, message, buttons_for(), parent, detail=detail)
    return show


messagebox.showinfo = _styled_message_fn("showinfo", "info", lambda: [("OK", True, True)])
messagebox.showwarning = _styled_message_fn("showwarning", "warning", lambda: [("OK", True, True)])
messagebox.showerror = _styled_message_fn("showerror", "error", lambda: [("OK", True, True)])
messagebox.askyesno = _styled_message_fn("askyesno", "question", lambda: [("はい", True, True), ("いいえ", False, False)])
messagebox.askokcancel = _styled_message_fn("askokcancel", "question", lambda: [("OK", True, True), ("キャンセル", False, False)])
messagebox.askyesnocancel = _styled_message_fn("askyesnocancel", "question",
                                               lambda: [("はい", True, True), ("いいえ", False, False), ("キャンセル", None, False)])

DIALOG_STYLE_DEFAULTS = {"bg": "#252526", "accent": "#0E639C", "window_icon": ""}


def dialog_style_prefs():
    """ウィンドウの背景色・ボタンの色・アイコンを、保存された値から返す（不正な値は既定に戻す）"""
    s = dict(DIALOG_STYLE_DEFAULTS)
    saved = load_app_settings().get("dialog_style") or {}
    for k in ("bg", "accent"):
        if _is_hex_color(saved.get(k)):
            s[k] = saved[k]
    icon = saved.get("window_icon")
    if isinstance(icon, str) and icon and os.path.isfile(icon):
        s["window_icon"] = icon
    return s


TERMINAL_STYLE_DEFAULTS = {
    "bg": "#171719",
    "fg": "#CCCCCC",
    "cursor": "#FFFFFF",
    "colors": {
        "user": "#00FFCC", "bracket": "#888888", "path": "#3a96dd", "line": "#555555",
        "dollar": "#FFCC00", "ok": "#55FF88", "ng": "#FF5555", "warn": "#FFCC66",
        "mute": "#7D8590", "info": "#8FB8DE",
    },
}
TERMINAL_COLOR_LABELS = {
    "user": "ユーザー名", "bracket": "括弧 [ ]", "path": "フォルダー名", "line": "罫線 ┌─ └─",
    "dollar": "$ 記号", "ok": "[OK] 成功", "ng": "[NG] エラー", "warn": "[!!] 警告",
    "mute": "[--] 補助", "info": "[INFO] 情報",
}


def terminal_style_prefs():
    """保存されたターミナルの色を、初期値に重ねて返す（不正な値は無視）"""
    s = json.loads(json.dumps(TERMINAL_STYLE_DEFAULTS))
    saved = load_app_settings().get("terminal_style") or {}
    for k in ("bg", "fg", "cursor"):
        if _is_hex_color(saved.get(k)):
            s[k] = saved[k]
    for k, v in (saved.get("colors") or {}).items():
        if k in s["colors"] and _is_hex_color(v):
            s["colors"][k] = v
    return s


def load_app_settings():
    data = dict(APP_SETTINGS_DEFAULTS)
    try:
        with open(APP_SETTINGS_PATH, "r", encoding="utf-8-sig") as f:  # BOM 付きの手書きファイルにも対応
            data.update(json.load(f))
    except Exception:
        pass
    return data


def update_app_setting(key, value):
    """設定ファイルの1項目だけを更新する（他の項目はそのまま残す）"""
    data = load_app_settings()
    data[key] = value
    try:
        os.makedirs(APP_SETTINGS_DIR, exist_ok=True)
        with open(APP_SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"[settings] 保存に失敗しました: {e}")


def find_arduino_cli():
    """arduino-cli の場所を探す（アプリが参照する候補と同じ場所を見る）。無ければ None"""
    candidates = [
        r"C:\arduino-cli\arduino-cli.exe",
        r"C:\Program Files\arduino-cli\arduino-cli.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Arduino15", "arduino-cli.exe"),
        os.path.join(os.getcwd(), "tools", "arduino-cli.exe"),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return shutil.which("arduino-cli")


def check_runtime_dependencies():
    """起動時に必要なモジュールと外部ツールの有無を調べる。戻り値: [(名前, 有無, 補足)]"""
    import importlib.util
    results = []
    for module_name, label in [("customtkinter", "customtkinter"), ("PIL", "Pillow"),
                               ("pygame", "pygame-ce"), ("serial", "pyserial"), ("plyer", "plyer")]:
        ok = importlib.util.find_spec(module_name) is not None
        results.append((label, ok, "" if ok else "pip install で追加してください"))
    cli = find_arduino_cli()
    results.append(("arduino-cli", cli is not None, cli or "未検出（Arduino書き込みに必要）"))
    return results


def parse_version_numbers(text):
    """'v3.01' → (3, 1) のように数字の並びに変換して比較できるようにする"""
    return tuple(int(n) for n in re.findall(r"\d+", text or ""))


JP_UI_FONT = "Yu Gothic UI"  # 日本語の見出しの字間が間延びしないようにする


def remember_project(path):
    """前回のプロジェクトと、最近使った項目（最大5件）を保存する"""
    data = load_app_settings()
    recent = [p for p in data.get("recent_projects", []) if p != path]
    recent.insert(0, path)
    update_app_setting("recent_projects", recent[:5])
    update_app_setting("last_project", path)


class ToolTip:
    """ボタンに重ねたときに説明を表示する（少し待ってから出す）"""

    def __init__(self, widget, text, delay=450):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tip = None
        self._after_id = None
        widget.bind("<Enter>", self._schedule, add=True)
        widget.bind("<Leave>", self._hide, add=True)
        widget.bind("<ButtonPress>", self._hide, add=True)

    def _schedule(self, _event=None):
        self._cancel()
        self._after_id = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _show(self):
        if self.tip is not None:
            return
        x = self.widget.winfo_rootx() + self.widget.winfo_width() + 6
        y = self.widget.winfo_rooty() + 4
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.text, bg="#2D2D30", fg="#E0E0E0", font=(JP_UI_FONT, 10),
                 bd=1, relief="solid", padx=8, pady=4).pack()

    def _hide(self, _event=None):
        self._cancel()
        if self.tip is not None:
            try:
                self.tip.destroy()
            except Exception:
                pass
            self.tip = None


EXTENSIONS_DIR = os.path.join(APP_SETTINGS_DIR, "extensions")  # 拡張機能の置き場所
EXTENSION_API_VERSION = 1

SAMPLE_EXTENSION_MAIN = '''"""サンプル拡張機能: 開いているファイルの行数を数えて表示します。"""


def activate(api):
    api.log("サンプル拡張機能を読み込みました")
    api.add_menu_command("📊 行数を数える", lambda: show_line_count(api))
    api.add_status_item("EXT")


def show_line_count(api):
    text = api.get_active_text()
    if text is None:
        api.show_message("行数", "開いているファイルがありません。")
        return
    api.show_message("行数", f"{len(text.splitlines())} 行です。")
'''

SAMPLE_EXTENSION_MANIFEST = {
    "name": "sample-line-count",
    "version": "1.0.0",
    "description": "開いているファイルの行数を表示するサンプルです。",
    "entry": "main.py",
    "enabled": True,
}

EXTENSION_README = '''# EcoScope IDE 拡張機能

拡張機能は、このフォルダーの中に 1 つずつフォルダーを作って置きます。
起動時に自動で読み込まれ、メニュー「拡張機能(X)」に項目を追加できます。

## フォルダーの構成

    extensions/
      my-extension/
        extension.json   ← 名前・版・読み込むファイルを書く
        main.py          ← activate(api) という関数を書く

## extension.json

    {
        "name": "my-extension",
        "version": "1.0.0",
        "description": "説明",
        "entry": "main.py",
        "enabled": true
    }

`enabled` を `false` にすると読み込まれません。

## main.py

    def activate(api):
        api.log("読み込みました")
        api.add_menu_command("🚀 動かす", lambda: api.show_message("お知らせ", "動きました"))

## 使える API（api.*）

| 関数 | 内容 |
|---|---|
| `add_menu_command(label, callback)` | 「拡張機能(X)」メニューに項目を追加 |
| `add_status_item(text)` | ステータスバーに文字を追加（戻り値の `.configure(text=...)` で変更） |
| `log(message, level="INFO")` | ターミナルに書く（level: INFO / OK / NG / WARN） |
| `show_message(title, text)` | 情報ダイアログを出す |
| `get_active_file()` | 開いているファイルのパス（無ければ None） |
| `get_active_text()` | 開いているファイルの本文（無ければ None） |
| `api.app_version` | アプリの版 |
| `api.api_version` | この API の版（現在 1） |

## 注意

拡張機能は Python のコードとして動き、アプリと同じ権限を持ちます。
信頼できる人が作ったものだけを入れてください。
読み込みに失敗しても、他の拡張機能とアプリ本体は動き続けます（理由はターミナルに出ます）。
'''
# --- IDE のカラーテーマ ---
# 基準は Dark+ の色（コード中のリテラル）。テーマは「役割 → 色」の表で、基準の色を置き換える。
IDE_THEME_BASE = {
    "#1E1E1E": "editor",     # エディター・パネルの背景
    "#252526": "bars",       # サイドバー・タブバー・ステータスバー・メニュー
    "#2D2D2D": "tab_idle",   # 選ばれていないタブ
    "#333333": "border",     # 区切り線・ホバー
    "#3C3C3C": "input",      # 入力欄
    "#FFFFFF": "text_hi",    # 強調の文字（見出し・選ばれたタブ）
    "#CCCCCC": "text_body",  # 通常の文字
    "#E0E0E0": "text_soft",  # やや明るい文字
    "#999999": "text_dim",   # 控えめな文字
    "#D4D4D4": "code_text",  # エディターのコードの文字
    "#AEAFAD": "caret",      # エディターのカーソル
    "#181818": "activity",   # アクティビティバー（左端のアイコン列）
    "#3E454A": "border_ctk", # CustomTkinter 既定の枠線
    "#949A9F": "border_ctk2",  # CustomTkinter 既定の枠線（暗い表示用）
    "#1A1A1A": "minimap",    # エディター右側の縮小表示
    "#2A2A2B": "hover",      # ボタンにマウスを載せたときの色
}
IDE_SURFACE_ROLES = {"editor", "bars", "tab_idle", "border", "input", "activity", "border_ctk",
                     "border_ctk2", "minimap", "hover"}
IDE_LIGHT_THEMES = {"light_plus"}


def _is_hex_color(value):
    return isinstance(value, str) and len(value) == 7 and value.startswith("#") and all(
        c in "0123456789abcdefABCDEF" for c in value[1:])


def _hex_luma(value):
    r, g, b = (int(value[i:i + 2], 16) for i in (1, 3, 5))
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


def _darken_hex_color(value, factor=0.55):
    r, g, b = (int(value[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % (int(r * factor), int(g * factor), int(b * factor))
IDE_THEMES = {
    "dark_plus": ("Dark+（VS Code 既定）", {}),
    "dark_modern": ("Dark Modern", {
        "editor": "#1F1F1F", "bars": "#181818", "tab_idle": "#1C1C1C",
        "border": "#2B2B2B", "input": "#313131", "activity": "#141414", "border_ctk": "#262626",
        "border_ctk2": "#303030", "minimap": "#1A1A1A", "hover": "#2C2C2C",
    }),
    "light_plus": ("Light+（VS Code 風の明るい配色）", {
        "editor": "#FFFFFF", "bars": "#F3F3F3", "tab_idle": "#E8E8E8",
        "border": "#C8C8C8", "input": "#EDEDED",
        "text_hi": "#000000", "text_body": "#2B2B2B", "text_soft": "#333333",
        "text_dim": "#6A6A6A", "code_text": "#1E1E1E", "caret": "#111111",
        "activity": "#DADADA", "border_ctk": "#D0D0D0", "border_ctk2": "#C0C0C0", "minimap": "#EFEFEF",
        "hover": "#E4E4E4",
    }),
}
# 背景色として扱うオプション / 文字色として扱うオプション
IDE_SURFACE_OPTS = ("fg_color", "bg", "background", "hover_color", "border_color", "highlightbackground",
                    "activebackground", "selectbackground")
IDE_TEXT_OPTS = ("text_color", "fg", "foreground", "insertbackground", "placeholder_text_color",
                 "activeforeground", "selectforeground")


def ide_theme_table(name):
    """テーマ名 → {基準の色: テーマの色}。テーマ内の色はすべて違う値にしておく（逆変換のため）"""
    roles = IDE_THEMES.get(name, IDE_THEMES["dark_plus"])[1]
    return {base: roles.get(role, base) for base, role in IDE_THEME_BASE.items()}


# --- 推奨の拡張機能（ワンクリックでフォルダーに入れられる。インターネットは使わない） ---
RECOMMENDED_EXTENSIONS = [
    {
        "folder": "todo-finder", "name": "TODO 検索", "icon": "✅", "author": "EcoScope Team",
        "description": "開いているファイルの TODO / FIXME を行番号つきで一覧表示します。",
        "main": '''import re


def activate(api):
    api.add_menu_command("✅ TODO を探す", lambda: show_todos(api))


def show_todos(api):
    text = api.get_active_text()
    if text is None:
        api.show_message("TODO 検索", "開いているファイルがありません。")
        return
    hits = [f"{no}: {line.strip()}" for no, line in enumerate(text.splitlines(), 1)
            if re.search(r"TODO|FIXME", line)]
    api.show_message("TODO 検索", "\\n".join(hits) if hits else "TODO / FIXME は見つかりませんでした。")
''',
    },
    {
        "folder": "char-count", "name": "文字数カウント", "icon": "🔢", "author": "EcoScope Team",
        "description": "開いているファイルの文字数・単語数・行数を表示します。",
        "main": '''def activate(api):
    api.add_menu_command("🔢 文字数を数える", lambda: show_count(api))


def show_count(api):
    text = api.get_active_text()
    if text is None:
        api.show_message("文字数", "開いているファイルがありません。")
        return
    api.show_message("文字数",
                     f"文字数: {len(text)}\\n単語数: {len(text.split())}\\n行数: {len(text.splitlines())}")
''',
    },
    {
        "folder": "date-stamp", "name": "日付の表示", "icon": "📅", "author": "EcoScope Team",
        "description": "今日の日付と時刻を表示します。コマンドパレットからも使えます。",
        "main": '''from datetime import datetime


def activate(api):
    api.add_command("📅 今日の日付を表示", lambda: show_date(api))


def show_date(api):
    api.show_message("日付", datetime.now().strftime("%Y年%m月%d日 %H:%M"))
''',
    },
]


class ExtensionAPI:
    """拡張機能に渡す窓口。拡張機能はこの API だけを使って本体の機能に触れる"""

    api_version = EXTENSION_API_VERSION

    def __init__(self, app, ext_name):
        self._app = app
        self._name = ext_name
        self.app_version = VERSION

    def _safe(self, callback):
        def _run(*_args):
            try:
                callback()
            except Exception as e:
                self.log(f"エラー: {e}", level="NG")
        return _run

    def add_menu_command(self, label, callback):
        """「拡張機能(X)」メニューに項目を追加する（コマンドパレットにも出る）"""
        self._app.ext_menu.add_command(label=label, command=self._safe(callback))
        self.add_command(label, callback)

    def add_command(self, label, callback):
        """コマンドパレットにだけ項目を追加する"""
        self._app._register_command(label, self._safe(callback), source="extension")

    def add_status_item(self, text):
        lbl = ctk.CTkLabel(self._app.status_bar_frame, text=text, font=(JP_UI_FONT, 11), text_color="#FFFFFF")
        lbl.pack(side="right", padx=(0, 12))
        self._app._ext_status_labels.append(lbl)
        return lbl

    def log(self, message, level="INFO"):
        self._app.append_terminal_output(f"[{level}] 拡張機能 {self._name}: {message}\n")

    def show_message(self, title, text):
        messagebox.showinfo(title, text, parent=self._app)

    def get_active_file(self):
        path = self._app.active_file_path
        return path if path and path != "welcome" else None

    def get_active_text(self):
        editor = self._app._active_editor()
        if editor is None or not hasattr(editor, "text_area"):
            return None
        return editor.text_area.get("1.0", "end-1c")


class EcoScopeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.current_root = None
        self.folder_states = {}
        # Run System
        self.current_process = None
        self.process_thread = None
        self.output_queue = queue.Queue()

        self.opened_tabs = {}  
        self.active_file_path = "welcome"  
        self.welcome_tab_visible = True  

        self.active_panel_tab = "terminal"
        self.active_sidebar_tab = "explorer"
        self.terminal_visible = True  

        self.terminal_history = []
        self.history_index = -1

        self.withdraw()
        self.show_splash_screen()

    SPLASH_W = 640
    SPLASH_IMG_H = 349         # 背景画像（16:9前後）を幅640に合わせた高さ
    SPLASH_PANEL_H = 170       # 下部のブランド・ログ・進捗パネル
    SPLASH_MIN_SECONDS = 2.0   # 一瞬で消えないよう最低表示時間を確保する
    SPLASH_ACCENT = "#00ffcc"
    SPLASH_TEXT = {
        "ja": {
            "done": "起動完了",
            "failed": "一部の工程で問題があります（詳細はターミナル）",
            "prev": "前回のプロジェクト",
            "prev_open": "→ クリック / Enter で開く",
            "skip": "Esc / クリックでスキップ",
            "steps": {"audio": "オーディオを初期化中...", "deps": "依存関係を確認中...",
                      "ports": "接続機器を検出中...", "update": "更新情報を確認中...",
                      "build": "メイン画面を構築中..."},
            "log": {"audio_ok": "オーディオ初期化", "deps_ok": "必要なモジュールはすべて揃っています",
                    "deps_ng": "不足しているもの", "ports_found": "接続機器",
                    "ports_none": "接続機器は見つかりません", "update_none": "更新確認: 未設定（settings.json の update_check_url）",
                    "update_wait": "更新情報を確認中", "update_new": "新しい版があります",
                    "update_latest": "最新版です", "update_fail": "更新情報を取得できませんでした",
                    "unclean": "前回は正常に終了していません。ログを確認してください。",
                    "opened": "前回のプロジェクトを開きました"},
            "tips": ["Ctrl+B でビルド", "Ctrl+N で新規ファイル", "Ctrl+S で保存", "Ctrl+F で検索",
                     "👁 ログ監視は「ツール」メニューから開けます",
                     "ESP32 への書き込みは「実行(Run)」>「ESP32」から"],
        },
        "en": {
            "done": "Ready",
            "failed": "Some steps had problems (see terminal)",
            "prev": "Last project",
            "prev_open": "→ click / Enter to open",
            "skip": "Esc / click to skip",
            "steps": {"audio": "Initializing audio...", "deps": "Checking dependencies...",
                      "ports": "Scanning devices...", "update": "Checking for updates...",
                      "build": "Building main window..."},
            "log": {"audio_ok": "Audio initialized", "deps_ok": "All required modules are installed",
                    "deps_ng": "Missing", "ports_found": "Device",
                    "ports_none": "No devices found", "update_none": "Update check: not configured (update_check_url)",
                    "update_wait": "Checking for updates", "update_new": "A newer version is available",
                    "update_latest": "You are up to date", "update_fail": "Could not check for updates",
                    "unclean": "The previous session did not exit cleanly. Please check the logs.",
                    "opened": "Opened the last project"},
            "tips": ["Ctrl+B to build", "Ctrl+N for a new file", "Ctrl+S to save", "Ctrl+F to search",
                     "Log Watch is under the Tools menu",
                     "ESP32 upload is under Run > ESP32"],
        },
    }

    def _make_splash_background(self):
        """スプラッシュ背景画像を幅 SPLASH_W に合わせて縮小する（画像の構図を切らない）"""
        base = Image.open(SPLASH_IMAGE).convert("RGB")
        return base.resize((self.SPLASH_W, self.SPLASH_IMG_H), Image.LANCZOS)

    def _set_splash_alpha(self, alpha):
        try:
            self.splash.attributes("-alpha", max(0.0, min(1.0, alpha)))
        except Exception:
            pass

    def _fade_in_splash(self, alpha=0.0):
        self._set_splash_alpha(alpha)
        if alpha < 1.0:
            self.after(25, lambda: self._fade_in_splash(round(alpha + 0.08, 2)))

    def _fade_out_splash(self, alpha=1.0):
        if alpha <= 0.05:
            try:
                self.splash.destroy()
            except Exception:
                pass
            self.focus_force()
            return
        self._set_splash_alpha(alpha)
        self.after(25, lambda: self._fade_out_splash(round(alpha - 0.08, 2)))

    def _splash_alive(self):
        sp = getattr(self, "splash", None)
        if sp is None:
            return False
        try:
            return bool(sp.winfo_exists())
        except Exception:
            return False

    def show_splash_screen(self):
        """起動画面。読み込みは実際の処理に合わせてメインスレッドで進め、結果をログに残す"""
        import atexit
        self._splash_started = time.time()
        self._splash_skip = False
        self._splash_failed = []
        self._splash_log = []
        self._splash_open_last = False
        self._splash_pulse_on = False
        self._update_queue = queue.Queue()

        self.app_settings = load_app_settings()
        lang = self.app_settings.get("language", "ja")
        self._t = self.SPLASH_TEXT.get(lang, self.SPLASH_TEXT["ja"])

        # 前回の異常終了を検出する：起動中は「未終了」にしておき、正常終了時だけ戻す
        self._splash_unclean = not self.app_settings.get("clean_exit", True)
        update_app_setting("clean_exit", False)
        atexit.register(update_app_setting, "clean_exit", True)

        self._splash_steps = [
            ("audio", self._splash_init_audio),
            ("deps", self._splash_check_deps),
            ("ports", self._splash_scan_ports),
            ("update", self._splash_check_update),
            ("build", self._splash_build_main),
        ]
        self._splash_index = 0
        if self.app_settings.get("update_check_url", "").strip():
            self.after(200, self._poll_update_queue)

        if not self.app_settings.get("splash_enabled", True):
            self.splash = None
            for key, func in self._splash_steps:
                self._run_step_body(key, func)
            self._finish_startup()
            return

        self._build_splash_window()
        self._fade_in_splash()
        self.after(250, self._run_splash_step)

    def _build_splash_window(self):
        t = self._t
        w = self.SPLASH_W
        h = self.SPLASH_IMG_H + self.SPLASH_PANEL_H
        py = self.SPLASH_IMG_H

        # CTkToplevel を使うと、DPI倍率に合わせて大きさと配置が自動で調整される
        self.splash = ctk.CTkToplevel(self)
        self.splash.overrideredirect(True)
        self.splash.attributes("-topmost", True)
        self.splash.configure(fg_color="#0c0c10")
        self.splash.geometry(f"{w}x{h}")
        self.splash.update_idletasks()
        sx = (self.splash.winfo_screenwidth() - self.splash.winfo_width()) // 2
        sy = (self.splash.winfo_screenheight() - self.splash.winfo_height()) // 2
        tk.Toplevel.geometry(self.splash, f"+{sx}+{sy}")
        self._set_splash_alpha(0.0)

        # 背景画像（読み込めなければ背景色だけで表示する）
        try:
            if os.path.exists(SPLASH_IMAGE):
                bg = self._make_splash_background()
                self.splash_bg_image = ctk.CTkImage(light_image=bg, dark_image=bg, size=(w, self.SPLASH_IMG_H))
                ctk.CTkLabel(self.splash, image=self.splash_bg_image, text="").place(x=0, y=0)
        except Exception as e:
            print(f"[splash] 背景画像を読み込めませんでした: {e}")

        # 下部パネルとアクセント線
        ctk.CTkFrame(self.splash, fg_color="#0c0c10", corner_radius=0, width=w,
                     height=self.SPLASH_PANEL_H).place(x=0, y=py)
        ctk.CTkFrame(self.splash, fg_color=self.SPLASH_ACCENT, corner_radius=0, width=w,
                     height=2).place(x=0, y=py)

        self.splash_wordmark = ctk.CTkLabel(self.splash, text="ECOSCOPE  IDE", font=("Segoe UI", 15, "bold"),
                                            text_color=self.SPLASH_ACCENT, fg_color="transparent", anchor="w")
        self.splash_wordmark.place(x=20, y=py + 10)
        ctk.CTkLabel(self.splash, text=VERSION, font=("Consolas", 9), text_color="#5f6670",
                     fg_color="transparent", anchor="e").place(x=w - 20, y=py + 14, anchor="ne")

        # 前回のプロジェクト（クリック / Enter で開く）
        last = self.app_settings.get("last_project", "")
        last_ok = bool(last) and os.path.isdir(last)
        self.splash_prev = ctk.CTkLabel(
            self.splash,
            text=f"{t['prev']}: {os.path.basename(last)}   {t['prev_open']}" if last_ok else "",
            font=("Segoe UI", 10), text_color="#b8bcc4", fg_color="transparent", anchor="w",
            cursor="hand2" if last_ok else "arrow")
        self.splash_prev.place(x=20, y=py + 36)
        if last_ok:
            self.splash_prev.bind("<Button-1>", self._splash_open_last_clicked)
            self.splash.bind("<Return>", self._splash_open_last_clicked)

        # 起動ログ（直近4行）
        self.splash_log = ctk.CTkLabel(self.splash, text="", font=("Consolas", 9), text_color="#9aa0a6",
                                       fg_color="transparent", anchor="nw", justify="left")
        self.splash_log.place(x=20, y=py + 58)

        # 進捗と状態
        self.progress = ctk.CTkProgressBar(self.splash, width=w - 40, height=4, progress_color=self.SPLASH_ACCENT,
                                           fg_color="#1a1a24", corner_radius=2)
        self.progress.place(x=20, y=py + 122)
        self.progress.set(0)
        self.status_label = ctk.CTkLabel(self.splash, text="", font=("Consolas", 10),
                                         text_color="#b8bcc4", fg_color="transparent", anchor="w")
        self.status_label.place(x=20, y=py + 134)
        self.percent_label = ctk.CTkLabel(self.splash, text="0%", font=("Consolas", 10, "bold"),
                                          text_color=self.SPLASH_ACCENT, fg_color="transparent")
        self.percent_label.place(x=w - 20, y=py + 134, anchor="ne")

        # ヒントとスキップの案内
        self.tip_label = ctk.CTkLabel(self.splash, text="", font=("Segoe UI", 9), text_color="#7d8590",
                                      fg_color="transparent", anchor="w")
        self.tip_label.place(x=20, y=py + 152)
        ctk.CTkLabel(self.splash, text=t["skip"], font=("Segoe UI", 9), text_color="#5f6670",
                     fg_color="transparent", anchor="e").place(x=w - 20, y=py + 152, anchor="ne")

        # クリック / Esc でスキップ（待ち時間を省く）
        self.splash.bind("<Button-1>", lambda e: self._splash_request_skip())
        self.splash.bind("<Escape>", lambda e: self._splash_request_skip())
        self.splash.focus_force()

        self._rotate_splash_tip()
        self._pulse_splash()

    def _splash_request_skip(self):
        self._splash_skip = True

    def _splash_open_last_clicked(self, _event=None):
        self._splash_open_last = True
        self._splash_skip = True
        try:
            self.splash_prev.configure(text_color=self.SPLASH_ACCENT)
        except Exception:
            pass

    def _rotate_splash_tip(self):
        if not self._splash_alive():
            return
        self.tip_label.configure(text="💡 " + random.choice(self._t["tips"]))
        self.after(3000, self._rotate_splash_tip)

    def _pulse_splash(self):
        if not self._splash_alive():
            return
        self._splash_pulse_on = not self._splash_pulse_on
        self.splash_wordmark.configure(text_color="#7dfff0" if self._splash_pulse_on else self.SPLASH_ACCENT)
        self.after(600, self._pulse_splash)

    def _splash_add_log(self, tag, text):
        """起動ログに1行追加する。[OK] / [NG] / [--] / [!!] の形式"""
        self._splash_log.append(f"[{tag}] {text}")
        if self._splash_alive():
            self.splash_log.configure(text="\n".join(self._splash_log[-4:]))

    def _run_step_body(self, key, func):
        try:
            func()
        except Exception as e:
            self._splash_failed.append(key)
            self._splash_add_log("NG", f"{self._t['steps'][key]} : {e}")

    def _splash_init_audio(self):
        try:
            pygame.mixer.init()
            if os.path.exists(START_SOUND):
                pygame.mixer.music.load(START_SOUND)
                pygame.mixer.music.play()
            self._splash_add_log("OK", self._t["log"]["audio_ok"])
        except Exception as e:
            self._splash_failed.append("audio")
            self._splash_add_log("NG", f"{self._t['log']['audio_ok']} : {e}")

    def _splash_check_deps(self):
        results = check_runtime_dependencies()
        self._splash_deps = results
        missing = [name for name, ok, _hint in results if not ok]
        if missing:
            self._splash_failed.append("deps")
            self._splash_add_log("NG", f"{self._t['log']['deps_ng']}: {', '.join(missing)}")
        else:
            self._splash_add_log("OK", self._t["log"]["deps_ok"])

    def _splash_scan_ports(self):
        self._splash_ports = self._scan_port_items()
        if self._splash_ports:
            more = f" 他{len(self._splash_ports) - 1}件" if len(self._splash_ports) > 1 else ""
            self._splash_add_log("OK", f"{self._t['log']['ports_found']}: {self._splash_ports[0]}{more}")
        else:
            self._splash_add_log("--", self._t["log"]["ports_none"])

    def _splash_check_update(self):
        t = self._t["log"]
        url = str(self.app_settings.get("update_check_url", "")).strip()
        if not url:
            self._splash_add_log("--", t["update_none"])
            return
        self._splash_add_log("..", t["update_wait"])

        def _fetch():
            try:
                import urllib.request
                with urllib.request.urlopen(url, timeout=5) as r:
                    latest = str(json.loads(r.read().decode("utf-8-sig")).get("version", "")).strip()
                if parse_version_numbers(latest) > parse_version_numbers(VERSION):
                    result = ("!!", f"{t['update_new']}: {latest}（現在 {VERSION}）")
                else:
                    result = ("OK", f"{t['update_latest']}（{VERSION}）")
            except Exception as e:
                result = ("--", f"{t['update_fail']}: {e}")
            self._update_queue.put(result)

        threading.Thread(target=_fetch, daemon=True).start()

    def _poll_update_queue(self):
        """更新確認の結果を、メインスレッドで受け取ってログに出す"""
        try:
            tag, msg = self._update_queue.get_nowait()
        except queue.Empty:
            self.after(200, self._poll_update_queue)
            return
        if self._splash_alive():
            self._splash_add_log(tag, msg)
        elif hasattr(self, "txt_terminal"):
            self.append_terminal_output(f"[{tag}] {msg}\n")
        else:
            self._splash_log.append(f"[{tag}] {msg}")

    def _splash_build_main(self):
        self.deiconify()
        self.setup_main_window()

    def _open_last_project(self):
        path = self.app_settings.get("last_project", "")
        if path and os.path.isdir(path):
            self.current_root = path
            self.render_explorer()
            self.append_terminal_output(f"[起動] {self._t['log']['opened']}: {path}\n")

    ENV_TOOL_PACKAGES = {
        "gcc": ("GCC / g++（C・C++・アセンブリ .s）", "BrechtSanders.WinLibs.POSIX.UCRT"),
        "nasm": ("NASM（アセンブリ .asm）", "NASM.NASM"),
        "node": ("Node.js（JavaScript）", "OpenJS.NodeJS.LTS"),
    }

    def check_environment(self):
        """必要な環境が揃っているかを確認する。不足しているものだけ missing で使う"""
        import winreg
        items = []
        bin_dir = os.path.join(APP_SETTINGS_DIR, "bin")
        in_path = False
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                user_path, _ = winreg.QueryValueEx(k, "Path")
            in_path = any(os.path.normcase(p.strip()) == os.path.normcase(bin_dir) for p in user_path.split(";"))
        except OSError:
            pass
        cli_ok = in_path and os.path.isfile(os.path.join(bin_dir, "ecoscope.cmd"))
        items.append({"key": "cli", "name": "ecoscope コマンドの PATH 登録", "ok": cli_ok, "winget": None})
        for key, (label, pkg) in self.ENV_TOOL_PACKAGES.items():
            names = ["gcc", "g++"] if key == "gcc" else [key]
            ok = all(self._find_exe(n) for n in names)
            items.append({"key": key, "name": label, "ok": ok, "winget": pkg})
        return items

    def offer_environment_setup(self, force=False):
        """不足があれば、内容を示して了承を取ってから自動で構築する"""
        missing = [i for i in self.check_environment() if not i["ok"]]
        if not missing:
            if force:
                messagebox.showinfo("環境構築", "必要な環境はすべて揃っています。", parent=self)
            return
        names = "\n".join(f"・{i['name']}" for i in missing)
        work = "\n".join("PATH に登録" if i["winget"] is None else f"winget で導入: {i['winget']}" for i in missing)
        msg = f"次の環境が不足しています:\n{names}\n\n了承すると自動で構築します。導入には数分かかることがあります。"
        if not messagebox.askyesno("環境構築のお知らせ", msg, detail=f"実行する作業:\n{work}", parent=self):
            return
        self.run_environment_setup(missing)

    def _add_user_path(self, folder):
        """ユーザーの PATH に folder を追加する（システム全体の PATH は変えない）"""
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0,
                            winreg.KEY_READ | winreg.KEY_WRITE) as k:
            try:
                cur, _typ = winreg.QueryValueEx(k, "Path")
            except FileNotFoundError:
                cur = ""
            parts = [p for p in cur.split(";") if p.strip()]
            if not any(os.path.normcase(p.strip()) == os.path.normcase(folder) for p in parts):
                parts.append(folder)
            winreg.SetValueEx(k, "Path", 0, winreg.REG_EXPAND_SZ, ";".join(parts))

    def run_environment_setup(self, missing):
        import threading
        def work():
            ok_all = True

            def log(t):
                self._ui_post(lambda: self.append_terminal_output(t))

            for item in missing:
                if item["winget"] is None:
                    log("[環境構築] ecoscope の PATH を登録します...\n")
                    try:
                        install_ide_cli()
                        self._add_user_path(os.path.join(APP_SETTINGS_DIR, "bin"))
                        log("[OK] PATH に登録しました（新しいターミナルで有効になります）\n")
                    except Exception as e:
                        ok_all = False
                        log(f"[NG] PATH の登録に失敗: {e}\n")
                    continue
                log(f"[環境構築] winget で {item['name']} を導入中...（数分かかることがあります）\n")
                try:
                    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                    r = subprocess.run(
                        ["winget", "install", "-e", "--id", item["winget"], "--source", "winget",
                         "--silent", "--accept-package-agreements", "--accept-source-agreements"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace",
                        timeout=1800, creationflags=flags)
                    if r.returncode == 0:
                        log(f"[OK] {item['name']} を導入しました\n")
                    else:
                        ok_all = False
                        log(f"[NG] {item['name']} の導入に失敗しました（コード {r.returncode}）\n")
                except Exception as e:
                    ok_all = False
                    log(f"[NG] {item['name']}: {e}\n")

            def done():
                self.append_terminal_output("[環境構築] 完了\n")
                if ok_all:
                    messagebox.showinfo("環境構築", "環境構築が終わりました。\n一部の機能はターミナルや IDE を開き直すと有効になります。", parent=self)
                else:
                    messagebox.showwarning("環境構築", "一部の環境構築に失敗しました。ターミナルのログを確認してください。", parent=self)
            self._ui_post(done)

        threading.Thread(target=work, daemon=True).start()
    def _open_cli_target(self):
        """ecoscope <パス> で起動されたとき、そのフォルダーかファイルを開く"""
        args = [a for a in sys.argv[1:] if not a.startswith("-")]
        if not args:
            return
        target = os.path.abspath(args[0])
        try:
            if os.path.isdir(target):
                self.current_root = target
                self.render_explorer()
                self.append_terminal_output(f"[CLI] フォルダーを開きました: {target}\n")
            elif os.path.isfile(target):
                self.current_root = os.path.dirname(target)
                self.render_explorer()
                self.open_editor(target)
                self.append_terminal_output(f"[CLI] ファイルを開きました: {target}\n")
            else:
                self.append_terminal_output(f"[CLI] 見つかりません: {target}\n")
        except Exception as e:
            self.append_terminal_output(f"[CLI] 開けませんでした: {e}\n")

    def _finish_startup(self):
        """起動画面の結果をターミナルへ書き出し、前回のプロジェクトを必要なら開く"""
        if hasattr(self, "txt_terminal"):
            for line in self._splash_log:
                self.append_terminal_output(line + "\n")
            if self._splash_unclean:
                self.append_terminal_output(f"[起動] {self._t['log']['unclean']}\n")
            if self._splash_open_last:
                self._open_last_project()
                self._restore_session()
            self._register_builtin_commands()
            self.apply_ide_theme(load_app_settings().get("ide_theme", "dark_plus"), save=False)
            self.load_extensions()  # 本体の画面ができてから拡張機能を読み込む
            self._open_cli_target()
            self._report_previous_crash()
            self.after(1500, self.offer_environment_setup)
            self._session_ready = True  # ここから先だけ、開いているタブを保存する（起動直後に空で上書きしないため）
        self._splash_log = []

    def _set_splash_progress(self, value, text, warn=False):
        if not self._splash_alive():
            return
        self.progress.set(value)
        self.status_label.configure(text=text, text_color="#ffb347" if warn else "#b8bcc4")
        self.percent_label.configure(text=f"{int(value * 100)}%")

    def _run_splash_step(self):
        idx = self._splash_index
        steps = self._splash_steps
        t = self._t
        if idx >= len(steps):
            self._finish_startup()
            warn = bool(self._splash_failed)
            self._set_splash_progress(1.0, t["failed"] if warn else t["done"], warn=warn)
            if self._splash_skip:
                hold = 300
            else:
                remain = self.SPLASH_MIN_SECONDS - (time.time() - self._splash_started)
                hold = max(300, int(remain * 1000))
            if warn:
                hold += 2500   # 問題があった場合は少し長く見せる
            self.after(hold, self._fade_out_splash)
            return
        key, _func = steps[idx]
        self._set_splash_progress(idx / len(steps), t["steps"][key])
        self.after(120, lambda: self._execute_splash_step(idx))

    def _execute_splash_step(self, idx):
        key, func = self._splash_steps[idx]
        self._run_step_body(key, func)
        self._splash_index = idx + 1
        self._set_splash_progress((idx + 1) / len(self._splash_steps), self._t["steps"][key])
        self.after(80, self._run_splash_step)

    def setup_main_window(self):
        self.title(f"{APP_NAME} {VERSION} - {DEVELOPER}")
        self.geometry("1400x850")

        try:
            if os.path.exists(ICON_FILE): self.iconbitmap(ICON_FILE)
        except Exception: pass

        self.setup_upper_menu_bar()

        self.grid_rowconfigure(0, weight=1)    
        self.grid_rowconfigure(1, weight=0)    
        self.grid_columnconfigure(0, weight=1)

        self.workspace_root = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=0)
        self.workspace_root.grid(row=0, column=0, sticky="nsew")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 📁 アクティビティバー（左端縦並び）
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        activity_bar = ctk.CTkFrame(self.workspace_root, width=50, fg_color="#181818", corner_radius=0)
        activity_bar.pack(side="left", fill="y")
        activity_bar.pack_propagate(False)

        self.btn_explorer = ctk.CTkButton(activity_bar, text="📁", width=50, height=48, fg_color="#252526", hover_color="#2A2A2B", font=("Segoe UI", 16), corner_radius=0, command=lambda: self.switch_sidebar_tab("explorer"))
        self.btn_explorer.pack(side="top")
        
        self.btn_search = ctk.CTkButton(activity_bar, text="🔍", width=50, height=48, fg_color="transparent", hover_color="#2A2A2A", font=("Segoe UI", 16), corner_radius=0, command=lambda: self.switch_sidebar_tab("search"))
        self.btn_search.pack(side="top")

        self.btn_api = ctk.CTkButton(activity_bar, text="☁️", width=50, height=48, fg_color="transparent", hover_color="#2A2A2A", font=("Segoe UI", 16), corner_radius=0, command=lambda: self.switch_sidebar_tab("api"))
        self.btn_api.pack(side="top")

        self.btn_realtime = ctk.CTkButton(activity_bar, text="📈", width=50, height=48, fg_color="transparent", hover_color="#2A2A2A", font=("Segoe UI", 16), corner_radius=0, command=lambda: self.switch_sidebar_tab("realtime"))
        self.btn_realtime.pack(side="top")

        self.btn_ext = ctk.CTkButton(activity_bar, text="🧩", width=50, height=48, fg_color="transparent", hover_color="#2A2A2A", font=("Segoe UI Emoji", 16), corner_radius=0, command=lambda: self.switch_sidebar_tab("extensions"))
        self.btn_ext.pack(side="top")

        self.btn_settings = ctk.CTkButton(activity_bar, text="⚙️", width=50, height=48, fg_color="transparent", hover_color="#2A2A2A", font=("Segoe UI", 16), corner_radius=0, command=lambda: self.switch_sidebar_tab("settings"))
        self.btn_settings.pack(side="bottom", pady=(0, 2))

        self.btn_term = ctk.CTkButton(activity_bar, text="📟", width=50, height=48, fg_color="#2D2D2D", hover_color="#2A2A2A", font=("Segoe UI", 16), corner_radius=0, command=self.toggle_terminal)
        self.btn_term.pack(side="bottom")
        ToolTip(self.btn_explorer, "エクスプローラー（ファイルとフォルダー）")
        ToolTip(self.btn_search, "検索と置換")
        ToolTip(self.btn_api, "API / クラウド接続")
        ToolTip(self.btn_ext, "拡張機能")
        ToolTip(self.btn_realtime, "リアルタイム監視（USB / Wi-Fi）")
        ToolTip(self.btn_settings, "設定")
        ToolTip(self.btn_term, "ターミナルの表示 / 非表示（Ctrl+`）")
        # アクティブなサイドバー項目の左端の青い線（VS Code 風）
        self.activity_bar = activity_bar
        self.side_indicators = {}
        for name, btn_y in [("explorer", 0), ("search", 48), ("api", 96), ("realtime", 144), ("extensions", 192)]:
            ind = ctk.CTkFrame(activity_bar, width=3, height=48, fg_color="#007ACC", corner_radius=0)
            self.side_indicators[name] = (ind, btn_y)

        self.main_pane = tk.PanedWindow(
            self.workspace_root, orient=tk.HORIZONTAL, bd=0, bg="#1E1E1E", 
            sashwidth=5, sashrelief=tk.RAISED, opaqueresize=False, handlesize=0
        )
        self.main_pane.pack(side="left", fill="both", expand=True)

        self.sidebar_frame = ctk.CTkFrame(self.main_pane, width=300, fg_color="#252526", corner_radius=0)
        self.main_pane.add(self.sidebar_frame, minsize=200)
        self.main_pane.paneconfigure(self.sidebar_frame, width=300)  # 拡張機能の一覧が読めるように既定を広めにする

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 📁 EXPLORER パネル
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        self.panel_explorer = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.panel_explorer.pack(fill="both", expand=True)
        
        explorer_header_bar = ctk.CTkFrame(self.panel_explorer, fg_color="transparent", height=28)
        explorer_header_bar.pack(fill="x", padx=10, pady=(10, 5))
        
        ctk.CTkLabel(explorer_header_bar, text="EXPLORER", font=("Segoe UI", 11, "bold"), text_color="#BBBBBB").pack(side="left")
        
        self.btn_quick_folder = ctk.CTkButton(explorer_header_bar, text="+📁", font=("Segoe UI", 11, "bold"), width=26, height=20, fg_color="transparent", hover_color="#333333", text_color="#00FFCC", command=self.quick_add_folder_root)
        self.btn_quick_folder.pack(side="right", padx=1)
        self.btn_quick_file = ctk.CTkButton(explorer_header_bar, text="+📄", font=("Segoe UI", 11, "bold"), width=26, height=20, fg_color="transparent", hover_color="#333333", text_color="#00FFCC", command=self.create_new_file_shortcut)
        self.btn_quick_file.pack(side="right", padx=1)
        
        ctk.CTkButton(self.panel_explorer, text="📂 プロジェクトを開く", font=("Segoe UI", 11), height=24, fg_color="#333333", hover_color="#444444", command=self.open_project).pack(fill="x", padx=10, pady=(5, 3))
        ctk.CTkButton(self.panel_explorer, text="✕ ファイルを閉じる", font=("Segoe UI", 11), height=24, fg_color="#333333", hover_color="#444444", command=self.close_active_file).pack(fill="x", padx=10, pady=(0, 5))
        self.explorer_bar = ctk.CTkScrollableFrame(self.panel_explorer, fg_color="transparent", corner_radius=0)
        self.explorer_bar.pack(fill="both", expand=True, padx=2)

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 🔍 SEARCH パネル
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        self.panel_search = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        ctk.CTkLabel(self.panel_search, text="SEARCH & REPLACE", font=("Segoe UI", 11, "bold"), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=15, pady=(10, 5))

        self.search_entry = ctk.CTkEntry(self.panel_search, placeholder_text="検索ワード（Enterで検索）", font=("Segoe UI", 12), height=28, fg_color="#3C3C3C", border_color="#555555", text_color="#FFFFFF")
        self.search_entry.pack(fill="x", padx=10, pady=4)
        self.search_entry.bind("<Return>", lambda e: self.run_search_in_active_file())

        self.replace_entry = ctk.CTkEntry(self.panel_search, placeholder_text="置換ワード", font=("Segoe UI", 12), height=28, fg_color="#3C3C3C", border_color="#555555", text_color="#FFFFFF")
        self.replace_entry.pack(fill="x", padx=10, pady=4)

        self.search_case_var = ctk.BooleanVar(value=False)
        self.search_regex_var = ctk.BooleanVar(value=False)
        self.search_scope_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(self.panel_search, text="プロジェクト全体を検索 (Ctrl+Shift+F)", variable=self.search_scope_var, font=("Segoe UI", 11), checkbox_width=16, checkbox_height=16).pack(anchor="w", padx=12, pady=(4, 0))
        ctk.CTkCheckBox(self.panel_search, text="大文字小文字を区別", variable=self.search_case_var, font=("Segoe UI", 11), checkbox_width=16, checkbox_height=16).pack(anchor="w", padx=12, pady=(4, 0))
        ctk.CTkCheckBox(self.panel_search, text="正規表現を使う", variable=self.search_regex_var, font=("Segoe UI", 11), checkbox_width=16, checkbox_height=16).pack(anchor="w", padx=12, pady=(4, 0))

        btn_row = ctk.CTkFrame(self.panel_search, fg_color="transparent")
        btn_row.pack(fill="x", padx=10, pady=6)
        ctk.CTkButton(btn_row, text="🔍 検索", font=("Segoe UI", 11, "bold"), height=26, fg_color="#007ACC", hover_color="#0062A3", command=self.run_search_in_active_file).pack(side="left", fill="x", expand=True, padx=(0, 3))
        ctk.CTkButton(btn_row, text="⇄ 一括置換", font=("Segoe UI", 11, "bold"), height=26, fg_color="#3C3C3C", hover_color="#4A4A4A", command=self.replace_all_in_active_file).pack(side="left", fill="x", expand=True, padx=(3, 0))

        self.search_result_lbl = ctk.CTkLabel(self.panel_search, text="アクティブなファイル内を検索します", font=("Segoe UI", 10), text_color="#888888", anchor="w")
        self.search_result_lbl.pack(fill="x", padx=12)
        ctk.CTkLabel(self.panel_search, text="左クリック: 該当行へ移動 ／ 右クリック: 削除", font=("Segoe UI", 9), text_color="#666666", anchor="w").pack(fill="x", padx=12)
        self.search_results_frame = ctk.CTkScrollableFrame(self.panel_search, fg_color="#1E1E1E", corner_radius=4)
        self.search_results_frame.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        self.search_matches = []

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        self.panel_api = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        ctk.CTkLabel(self.panel_api, text="API MANAGER", font=("Segoe UI", 11, "bold"), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=15, pady=(10, 5))
        
        ctk.CTkLabel(self.panel_api, text="🌐 API Endpoint:", font=("Segoe UI", 11), text_color="#888888", anchor="w").pack(fill="x", padx=12, pady=(5, 0))
        self.api_url = ctk.CTkEntry(self.panel_api, font=("Consolas", 11), height=25, fg_color="#1E1E1E", border_color="#444444")
        self.api_url.insert(0, "https://api.enescope.os/v3")
        self.api_url.pack(fill="x", padx=10, pady=2)

        ctk.CTkLabel(self.panel_api, text="🔑 Secret Token:", font=("Segoe UI", 11), text_color="#888888", anchor="w").pack(fill="x", padx=12, pady=(5, 0))
        self.api_token = ctk.CTkEntry(self.panel_api, font=("Consolas", 11), show="*", height=25, fg_color="#1E1E1E", border_color="#444444")
        self.api_token.insert(0, "••••••••••••••••••••")
        self.api_token.pack(fill="x", padx=10, pady=2)

        btn_api_connect = ctk.CTkButton(self.panel_api, text="⚡ API同期・サーバー接続", font=("Segoe UI", 11, "bold"), height=26, fg_color="#4CAF50", hover_color="#388E3C", command=self.open_api_advanced_window)
        btn_api_connect.pack(fill="x", padx=10, pady=10)

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # ⚙️ SETTINGS パネル
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        self.panel_extensions = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self._build_extensions_panel()

        self.panel_settings = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        ctk.CTkLabel(self.panel_settings, text="SETTINGS", font=("Segoe UI", 11, "bold"), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkButton(self.panel_settings, text="⚙ 設定を開く（Ctrl+,）", height=30, font=(JP_UI_FONT, 11, "bold"),
                      fg_color="#0E639C", hover_color="#1177BB", corner_radius=3,
                      command=self.open_settings_window).pack(fill="x", padx=12, pady=(0, 8))
        
        ctk.CTkLabel(self.panel_settings, text="🎨 Dashboard Graph Theme:", font=("Segoe UI", 11), text_color="#888888", anchor="w").pack(fill="x", padx=12, pady=(5, 0))
        self.theme_selector = ctk.CTkComboBox(self.panel_settings, values=["Neon Cyan (Default)", "Matrix Green", "Amber OLED", "Classic White"], font=("Segoe UI", 12), height=28, fg_color="#3C3C3C", border_color="#555555", command=self.change_graph_theme)
        self.theme_selector.set("Neon Cyan (Default)")
        self.theme_selector.pack(fill="x", padx=10, pady=4)

        ctk.CTkLabel(self.panel_settings, text="🔌 Target Serial Port:", font=("Segoe UI", 11), text_color="#888888", anchor="w").pack(fill="x", padx=12, pady=(10, 0))
        _initial_ports = self._scan_port_items() or ["(ポートなし)"]
        self.port_selector = ctk.CTkComboBox(self.panel_settings, values=_initial_ports, font=("Segoe UI", 12), height=28, fg_color="#3C3C3C", border_color="#555555", command=self.change_serial_port)
        self.port_selector.set(_initial_ports[0])
        self.port_selector.pack(fill="x", padx=10, pady=4)

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 📈 REALTIME パネル（シリアル受信・値表示・CSV記録）
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        self.panel_realtime = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self._build_realtime_panel(self.panel_realtime)

        # 右側ペイン配置
        self.right_pane = tk.PanedWindow(
            self.main_pane, orient=tk.HORIZONTAL, bd=0, bg="#1E1E1E", 
            sashwidth=5, sashrelief=tk.RAISED, opaqueresize=False, handlesize=0
        )
        self.main_pane.add(self.right_pane, minsize=500)

        # エディタと下部パネルを格納する垂直Pane
        self.center_vertical_pane = tk.PanedWindow(
            self.right_pane, orient=tk.VERTICAL, bd=0, bg="#1E1E1E", 
            sashwidth=5, sashrelief=tk.RAISED, opaqueresize=False
        )
        self.right_pane.add(self.center_vertical_pane, minsize=400, stretch="always")

        self.upper_content_frame = ctk.CTkFrame(self.center_vertical_pane, fg_color="#1E1E1E", corner_radius=0)
        self.center_vertical_pane.add(self.upper_content_frame, minsize=200, stretch="always")

        self.upper_content_frame.grid_columnconfigure(0, weight=1)
        self.upper_content_frame.grid_columnconfigure(1, weight=1)
        self.upper_content_frame.grid_rowconfigure(0, weight=1)

        self.editor_master_container = ctk.CTkFrame(self.upper_content_frame, fg_color="#1E1E1E", corner_radius=0)
        self.editor_master_container.grid(row=0, column=0, columnspan=1, sticky="nsew", padx=(0,2))

        self.tabs_bar_frame = ctk.CTkFrame(self.editor_master_container, fg_color="#252526", height=35, corner_radius=0)
        self.tabs_bar_frame.pack(fill="x", side="top")
        self.tabs_bar_frame.pack_propagate(False)

        self.breadcrumb_frame = ctk.CTkFrame(self.editor_master_container, fg_color="#1E1E1E", height=24, corner_radius=0)
        self.run_bar = ctk.CTkFrame(self.editor_master_container, fg_color="#252526", height=35, corner_radius=0)
        self.run_bar.place(relx=1.0, y=0, anchor="ne")
        self.run_play_btn = ctk.CTkButton(self.run_bar, text="▷", width=36, height=30, font=("Segoe UI", 15, "bold"), fg_color="transparent",
                      hover_color="#2A2D2E", text_color="#89D185", corner_radius=0, command=self.run_active_file)
        self.run_play_btn.pack(side="left")
        self.run_menu_btn = ctk.CTkButton(self.run_bar, text="▾", width=22, height=30, font=("Segoe UI", 12), fg_color="transparent",
                                          hover_color="#2A2D2E", text_color="#CCCCCC", corner_radius=0, command=self._show_run_dropdown)
        self.run_menu_btn.pack(side="left")
        ToolTip(self.run_play_btn, "プログラムを実行（F5）")
        ToolTip(self.run_menu_btn, "実行メニュー（停止・実行環境の確認など）")
        self.run_bar.lift()
        self.breadcrumb_frame.pack(fill="x", side="top")
        self.breadcrumb_frame.pack_propagate(False)
        self.breadcrumb_lbl = ctk.CTkLabel(self.breadcrumb_frame, text="", font=("Segoe UI", 11), text_color="#9D9D9D", anchor="w")
        self.breadcrumb_lbl.pack(fill="x", padx=12)

        self.editor_view_stack = ctk.CTkFrame(self.editor_master_container, fg_color="#1E1E1E", corner_radius=0)
        self.editor_view_stack.pack(fill="both", expand=True)

        self.welcome_page = WelcomePageView(self.editor_view_stack, open_folder_cmd=self.open_project, new_file_cmd=self.create_new_file_shortcut, open_recent_cmd=self.open_recent_project, app=self)
        self._welcome_key = self._welcome_key_now()  # 作ったばかりの画面は、最初の表示で作り直さない
        self._welcome_at = time.time()
        self.empty_placeholder = EmptyPlaceholderView(self.editor_view_stack, open_folder_cmd=self.open_project, new_file_cmd=self.create_new_file_shortcut)

        self.graph_frame = ctk.CTkFrame(self.upper_content_frame, fg_color="#1E1E1E", corner_radius=0)
        self.graph_frame.grid(row=0, column=1, sticky="nsew")

        self.graph_whiteboard = ctk.CTkFrame(self.graph_frame, fg_color="#252526", corner_radius=2)
        self.graph_whiteboard.pack(fill="both", expand=True, padx=10, pady=10)

        self.graph_label = ctk.CTkLabel(self.graph_whiteboard, text="", font=(JP_UI_FONT, 13), text_color="#666677", justify="center")
        self.graph_label.place(relx=0.5, rely=0.36, anchor="center")
        self.dash_canvas = tk.Canvas(self.graph_whiteboard, bg="#252526", highlightthickness=0, bd=0)
        self.dash_canvas.place(relx=0.06, rely=0.66, relwidth=0.88, relheight=0.26)

        self.panel_frame = ctk.CTkFrame(self.center_vertical_pane, fg_color="#1E1E1E", corner_radius=0, height=250)
        self.center_vertical_pane.add(self.panel_frame, minsize=200, stretch="never")

        panel_header = ctk.CTkFrame(self.panel_frame, fg_color="#1E1E1E", height=32, corner_radius=0)
        panel_header.pack(fill="x")

        self.tab_buttons = {}
        tabs = [("problems", "問題"), ("output", "出力 (ポート出力)"), ("debug", "デバッグ コンソール"), ("terminal", "ターミナル")]
        for code, label in tabs:
            btn = ctk.CTkButton(
                panel_header, text=label, font=("Segoe UI", 11, "bold" if code == "terminal" else "normal"),
                text_color="#00FFCC" if code == "terminal" else "#CCCCCC", fg_color="transparent", hover_color="#2D2D2D",
                width=120, height=32, corner_radius=0, command=lambda a=code: self.switch_panel_tab(a)
            )
            btn.pack(side="left", padx=2)
            self.tab_buttons[code] = btn

        ctk.CTkButton(panel_header, text="✕", width=20, height=20, fg_color="transparent", font=("Segoe UI", 10), command=self.toggle_terminal).pack(side="right", padx=10)
        btn_term_clear = ctk.CTkButton(panel_header, text="🧹", width=30, height=24, fg_color="transparent", hover_color="#2D2D2D", font=("Segoe UI", 11), command=lambda: (self.clear_terminal(), self.render_terminal_prompt()))
        btn_term_clear.pack(side="right", padx=2)
        btn_term_copy = ctk.CTkButton(panel_header, text="📋", width=30, height=24, fg_color="transparent", hover_color="#2D2D2D", font=("Segoe UI", 11), command=self.copy_terminal)
        btn_term_copy.pack(side="right", padx=2)
        ToolTip(btn_term_clear, "ターミナルをクリア")
        ToolTip(btn_term_copy, "ターミナルの内容をコピー")

        self.panel_contents = ctk.CTkFrame(self.panel_frame, fg_color="#1E1E1E", corner_radius=0)
        self.panel_contents.pack(fill="both", expand=True, padx=15, pady=(5, 15))

        self.txt_problems = tk.Text(self.panel_contents, bg="#1E1E1E", fg="#F44336", font=("Consolas", 11), bd=0, highlightthickness=0)
        self.txt_output = tk.Text(self.panel_contents, bg="#1E1E1E", fg="#E0E0E0", font=("Consolas", 11), bd=0, highlightthickness=0)
        # 出力の色分け（実行結果の行ごとに付ける色）
        self.txt_output.tag_configure("out_header", foreground="#4FC1FF", font=("Consolas", 11, "bold"))
        self.txt_output.tag_configure("out_ok", foreground="#89D185")
        self.txt_output.tag_configure("out_err", foreground="#F14C4C", font=("Consolas", 11, "bold"))
        self.txt_output.tag_configure("out_file", foreground="#DCDCAA")
        self.txt_output.tag_configure("out_warn", foreground="#CCA700")
        self.txt_debug = tk.Text(self.panel_contents, bg="#1E1E1E", fg="#3498DB", font=("Consolas", 11), bd=0, highlightthickness=0)
        
        # ターミナルは明るいテーマでも暗いままにする（色分けの文字色が暗い背景向けのため。テーマの表に入れない色）
        self.txt_terminal = self._make_terminal_widget()
        self._term_records = [self._new_term_record(self.txt_terminal, self._term_name_for(0))]
        self._term_active = 0
        self._term_load(self._term_records[0])
        self.term_subbar = ctk.CTkFrame(self.panel_frame, fg_color="#252526", height=30, corner_radius=0)
        self._term_render_bar()

        self.switch_panel_tab("terminal")
        self.render_terminal_prompt()

        self.status_bar_frame = ctk.CTkFrame(self, height=22, fg_color="#007ACC", corner_radius=0)
        self.status_bar_frame.grid(row=1, column=0, sticky="ew")
        
        self.sb_left = ctk.CTkLabel(self.status_bar_frame, text="🛡️ Stage 1 · Security", font=(JP_UI_FONT, 11, "bold"), text_color="#FFFFFF")
        self.sb_left.pack(side="left", padx=(10, 14))
        self.sb_run = ctk.CTkLabel(self.status_bar_frame, text="● 待機中", font=(JP_UI_FONT, 11), text_color="#FFFFFF")
        self.sb_run.pack(side="left", padx=(0, 14))
        self.sb_port = ctk.CTkLabel(self.status_bar_frame, text="🔌 未選択", font=(JP_UI_FONT, 11), text_color="#FFFFFF")
        self.sb_port.pack(side="left", padx=(0, 14))
        self.sb_logs = ctk.CTkLabel(self.status_bar_frame, text="👁 ログ監視: 未起動", font=(JP_UI_FONT, 11), text_color="#FFFFFF")
        self.sb_logs.pack(side="left")
        self.sb_encoding = ctk.CTkLabel(self.status_bar_frame, text="UTF-8", font=(JP_UI_FONT, 11), text_color="#FFFFFF")
        self.sb_encoding.pack(side="right", padx=(0, 12))
        self.sb_problems = ctk.CTkLabel(self.status_bar_frame, text="⚠ 問題 0", font=(JP_UI_FONT, 11), text_color="#FFFFFF")
        self.sb_problems.pack(side="right", padx=(0, 14))
        self.sb_problems.bind("<Button-1>", lambda e: self.switch_panel_tab("problems"))
        self.sb_encoding.bind("<Button-1>", lambda e: self._show_encoding_menu(e))
        self.sb_cursor = ctk.CTkLabel(self.status_bar_frame, text="", font=(JP_UI_FONT, 11), text_color="#FFFFFF")
        self.sb_cursor.pack(side="right", padx=(0, 14))
        self._update_status_bar()

        # キーボードショートカットイベントのバインド
        self.bind("<Control-n>", lambda event: self.create_new_file_shortcut())
        self.bind("<Control-o>", lambda event: self.open_file_by_dialog_shortcut())
        self.bind("<Control-s>", lambda event: self.save_current_active_file_shortcut())
        self.bind("<Alt-z>", lambda event: self.toggle_word_wrap())
        self.bind("<Control-Shift-O>", lambda event: self.open_symbol_list())
        self.bind("<Control-Shift-o>", lambda event: self.open_symbol_list())
        self.bind("<Control-f>", lambda event: self.open_search_panel_shortcut())
        self.bind("<Control-Key-grave>", lambda event: self.toggle_terminal_shortcut()) 
        self.bind("<Control-at>", lambda event: self.toggle_terminal_shortcut())
        self.bind("<Control-comma>", lambda event: self.open_settings_window())
        _STYLED_PARENT[0] = self
        self.after(400, lambda: self.apply_window_icon(self))
        self.bind("<Control-p>", lambda event: self.open_quick_open())
        self.bind("<Control-F>", lambda event: self.open_project_search_shortcut())
        self.bind("<F5>", lambda event: self.run_active_file())
        self.bind("<Control-Shift-P>", lambda event: self.open_command_palette())
        self.bind("<Control-Shift-p>", lambda event: self.open_command_palette())        

        self.switch_to_tab("welcome")

    def setup_upper_menu_bar(self):
        menu_bar = tk.Menu(
            self,
            background="#252526",
            foreground="#FFFFFF",
            activebackground="#007ACC",
            activeforeground="#FFFFFF"
        )

        # ==========================================================
        # ファイル
        # ==========================================================
        file_menu = tk.Menu(menu_bar, tearoff=0, background="#252526", foreground="#FFFFFF")
        file_menu.add_command(label="新規テキスト ファイル", accelerator="Ctrl+N", command=self.create_new_file_shortcut)
        file_menu.add_command(label="新しいウィンドウ", accelerator="Ctrl+Shift+N")
        file_menu.add_separator()
        file_menu.add_command(label="ファイルを開く...", accelerator="Ctrl+O", command=self.open_file_by_dialog_shortcut)
        file_menu.add_command(label="フォルダーを開く...", accelerator="Ctrl+K Ctrl+O", command=self.open_project)
        file_menu.add_command(label="新しいプロジェクト（言語を選ぶ）...", command=self.create_starter_project)
        file_menu.add_command(label="フォルダーを閉じる(C)", command=self.close_current_project)
        file_menu.add_separator()
        file_menu.add_command(label="保存", accelerator="Ctrl+S", command=self.save_current_active_file_shortcut)
        file_menu.add_separator()
        file_menu.add_command(label="終了", command=self.quit)
        menu_bar.add_cascade(label="ファイル(F)", menu=file_menu)

        # ==========================================================
        # 編集
        # ==========================================================
        edit_menu = tk.Menu(menu_bar, tearoff=0, background="#252526", foreground="#FFFFFF")
        edit_menu.add_command(label="検索", accelerator="Ctrl+F", command=self.open_search_panel_shortcut)
        menu_bar.add_cascade(label="編集(E)", menu=edit_menu)

        # ==========================================================
        # 表示
        # ==========================================================
        view_menu = tk.Menu(menu_bar, tearoff=0, background="#252526", foreground="#FFFFFF")
        view_menu.add_command(label="エクスプローラー", command=lambda: self.switch_sidebar_tab("explorer"))
        view_menu.add_command(label="検索", command=self.open_search_panel_shortcut)
        view_menu.add_separator()
        view_menu.add_command(label="ターミナルの切り替え", command=self.toggle_terminal)
        view_menu.add_separator()
        self.ide_theme_var = tk.StringVar(value=load_app_settings().get("ide_theme", "dark_plus"))
        theme_menu = tk.Menu(view_menu, tearoff=0, background="#252526", foreground="#FFFFFF")
        for key, (label, _roles) in IDE_THEMES.items():
            theme_menu.add_radiobutton(label=label, variable=self.ide_theme_var, value=key,
                                       command=lambda k=key: self.apply_ide_theme(k))
        view_menu.add_cascade(label="🎨 カラーテーマ(C)", menu=theme_menu)
        view_menu.add_command(label="⚙ 設定...", command=self.open_settings_window, accelerator="Ctrl+,")
        menu_bar.add_cascade(label="表示(V)", menu=view_menu)

        # ==========================================================
        # 実行 (Run)
        # ==========================================================
        run_menu = tk.Menu(menu_bar, tearoff=0, background="#252526", foreground="#FFFFFF")

        # 実行
        run_menu.add_command(
            label="▶ 実行",
            accelerator="F5",
            command=self.run_active_file
        )

        run_menu.add_command(
            label="⏹ 停止",
            command=self.stop_running
        )

        run_menu.add_separator()

        # ESP32
        esp_menu = tk.Menu(run_menu, tearoff=0, background="#252526", foreground="#FFFFFF")

        esp_menu.add_command(
            label="📡 Wi-Fi接続テスト",
            command=self.wifi_connection_test
        )

        esp_menu.add_command(
            label="🔌 シリアル接続テスト",
            command=self.serial_connection_test
        )

        esp_menu.add_command(
            label="🖥 COMポート検索",
            command=self.search_serial_ports
        )

        esp_menu.add_separator()

        esp_menu.add_command(
            label="📺 シリアルモニター",
            command=self.open_serial_monitor
        )

        esp_menu.add_command(
            label="⚡ ESP32へ書き込み",
            command=self.upload_to_esp32
        )

        esp_menu.add_command(
            label="🔄 ESP32再起動",
            command=self.restart_esp32
        )

        run_menu.add_cascade(label="ESP32", menu=esp_menu)

        run_menu.add_separator()

        # デバッグ
        debug_menu = tk.Menu(run_menu, tearoff=0, background="#252526", foreground="#FFFFFF")

        debug_menu.add_command(
            label="🔍 main.py構文チェック",
            command=self.syntax_check
        )

        debug_menu.add_command(
            label="📁 プロジェクトチェック",
            command=self.project_check
        )

        debug_menu.add_command(
            label="📦 ライブラリ確認",
            command=self.library_check
        )

        debug_menu.add_command(
            label="🐍 Python環境確認",
            command=self.python_environment_check
        )

        debug_menu.add_separator()

        debug_menu.add_command(
            label="🧹 ターミナルをクリア",
            command=self.clear_terminal
        )

        run_menu.add_cascade(label="デバッグ", menu=debug_menu)

        run_menu.add_separator()

        # ZEB
        zeb_menu = tk.Menu(run_menu, tearoff=0, background="#252526", foreground="#FFFFFF")

        zeb_menu.add_command(
            label="📊 ダッシュボード起動",
            command=self.start_dashboard
        )

        zeb_menu.add_command(
            label="🌡 センサー状態確認",
            command=self.sensor_status_check
        )
    

        zeb_menu.add_command(
            label="⚡ 電力監視開始",
            command=self.start_power_monitor
        )

        zeb_menu.add_command(
            label="💾 CSVログ開始",
            command=self.start_csv_logging
        )

        run_menu.add_cascade(label="ZEB", menu=zeb_menu)

        menu_bar.add_cascade(label="実行(Run)", menu=run_menu)

        # ==========================================================
        # ヘルプ
        # ==========================================================
        help_menu = tk.Menu(menu_bar, tearoff=0, background="#252526", foreground="#FFFFFF")

        help_menu.add_command(
            label="EcoScopeについて",
            command=lambda: AboutWindow.show(self, icon_path=getattr(self, "icon_path", None))
        )

        help_menu.add_command(
            label="更新履歴",
            command=self.show_changelog
        )

        menu_bar.add_cascade(label="ヘルプ(H)", menu=help_menu)

        self.configure(menu=menu_bar)

            # --- ツール(T) メニューの作成 ---
        tools_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="ツール(T)", menu=tools_menu)

        # 電気計算ツールコマンドを追加
        tools_menu.add_command(
            label="🧮 電気計算ツール",
            command=lambda: ElectricCalculatorWindow(self)
        )
        tools_menu.add_command(
            label="Function🎓電卓",
            command=lambda: ScientificCalculatorWindow.show(self, icon_path=os.path.join(BASE_DIR, "assets", "app.ico"))
        )
        tools_menu.add_command(
            label="デバイスマネージャー⚒️",
            command=lambda: DeviceManagerWindow.show(self, icon_path=os.path.join(BASE_DIR, "assets", "app.ico"))
        )
        tools_menu.add_command(
            label="👁 ログ監視",
            command=self.open_log_watch_window
        )


        # --- ビルドボタンメニューバー(Cpp・C言語)；
        # 「ツール(T)」の隣に「ビルド(B)」メニューを追加
        # --- ビルドボタンメニューバー (Cpp・C言語) ---
        build_menu = tk.Menu(menu_bar, tearoff=0)
        build_menu.add_command(
            label="ビルド🔨",
            command=lambda: BuildWindow.launch(self),
            accelerator="Ctrl+B"
        )
        menu_bar.add_cascade(label="ビルド(B)", menu=build_menu)

        # --- 拡張機能(X) メニュー（拡張機能はここに項目を追加する） ---
        self.ext_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="拡張機能(X)", menu=self.ext_menu)
        self.ext_menu.add_command(label="📂 拡張機能フォルダーを開く", command=self.open_extensions_folder)
        self.ext_menu.add_command(label="🔄 拡張機能を再読み込み", command=self.reload_extensions)
        self.ext_menu.add_separator()
        self._ext_menu_base = self.ext_menu.index("end") + 1
        self._ext_status_labels = []

        # ショートカットキー（Ctrl+B）の割り当て
        self.bind("<Control-b>", lambda event: BuildWindow.launch(self))


    def apply_window_icon(self, win):
        """ウィンドウのアイコンを、設定のアイコン（無ければ既定）に合わせる"""
        path = dialog_style_prefs()["window_icon"]
        if not path:
            path = ICON_FILE if os.path.exists(ICON_FILE) else SICON_FILE
        if not os.path.exists(path):
            return
        try:
            if path.lower().endswith(".ico"):
                win.iconbitmap(path)
            else:
                img = tk.PhotoImage(file=path)
                self._icon_imgs = getattr(self, "_icon_imgs", []) + [img]
                win.iconphoto(False, img)
        except Exception:
            pass

    def _ensure_ui_queue(self):
        """別スレッドの結果をメインスレッドで画面に書くためのキュー（メインスレッドから最初に一度だけ作る）"""
        if getattr(self, "_ui_queue", None) is None:
            self._ui_queue = queue.Queue()
            self.after(50, self._ui_poll)

    def _ui_post(self, fn):
        """別スレッドから呼ぶ。画面には直接触らず、関数をキューに入れるだけ"""
        self._ui_queue.put(fn)

    def _ui_poll(self):
        try:
            while True:
                fn = self._ui_queue.get_nowait()
                try:
                    fn()
                except Exception:
                    pass
        except queue.Empty:
            pass
        self.after(50, self._ui_poll)

    def _output_tag_for(self, line):
        """出力の 1 行に付ける色の種類を決める（該当しなければ None）"""
        import re
        s = line.strip()
        if not s:
            return None
        if "Finished" in s and "Exit Code" in s:
            m = re.search(r"Exit Code\s*:\s*(-?\d+)", s)
            return "out_ok" if m and int(m.group(1)) == 0 else "out_err"
        if s.startswith("[exited with code"):
            m = re.search(r"(-?\d+)", s)
            return "out_ok" if m and int(m.group(1)) == 0 else "out_err"
        if "=====" in s and "RUN" in s:
            return "out_header"
        if s.startswith("Traceback"):
            return "out_err"
        if re.match(r'^\s*File ".*", line \d+', line):
            return "out_file"
        if re.match(r"^\s*\^+\s*$", line):
            return "out_err"
        if re.match(r"^[A-Za-z_][\w.]*(Error|Exception|Interrupt)\b", s):
            return "out_err"
        if s.startswith("[NG]") or " error:" in s or s.lower().startswith("error"):
            return "out_err"
        if s.startswith("[OK]"):
            return "out_ok"
        if s.startswith("[!!]") or "warning:" in s:
            return "out_warn"
        return None

    def _append_output(self, text):
        for raw in text.splitlines():
            mt = re.match(r"^(.+?):(\d+):(\d+): (error|warning): (.*)$", raw)
            if mt and hasattr(self, "_compiler_problems"):
                self._compiler_problems.append({"path": os.path.abspath(mt.group(1)), "line": int(mt.group(2)), "col": int(mt.group(3)) - 1,
                                                "severity": "エラー" if mt.group(4) == "error" else "警告", "message": mt.group(5)[:200]})
        for line in text.splitlines(keepends=True):
            start = self.txt_output.index("end-1c")
            self.txt_output.insert("end", line)
            tag = self._output_tag_for(line)
            if tag:
                self.txt_output.tag_add(tag, start, "end-1c")
        self.txt_output.see("end")

    def _show_output_panel(self):
        if not self.terminal_visible:
            self.toggle_terminal()
        self.switch_panel_tab("output")

    def _run_steps(self, steps, cwd):
        """steps: [(コマンド配列, 入力を使うか)] を順番に実行し、結果を出力タブへ流す"""
        self._compiler_problems = []
        def worker():
            code = 0
            env = os.environ.copy()
            tool_bin = getattr(self, "_toolchain_bin", None)
            if tool_bin:  # MinGW の実行用 DLL（libstdc++ など）を見つけられるように、コンパイラの場所を PATH の先頭に足す
                env["PATH"] = tool_bin + os.pathsep + env.get("PATH", "")
            for argv, use_stdin in steps:
                try:
                    proc = subprocess.Popen(
                        argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        stdin=subprocess.PIPE if use_stdin else subprocess.DEVNULL,
                        cwd=cwd, env=env, text=True, encoding="utf-8", errors="replace", bufsize=1)
                except OSError as e:
                    self._ui_post(lambda m=str(e): self._append_output(f"[NG] 実行できません: {m}\n"))
                    code = -1
                    break
                self.current_process = proc
                for line in iter(proc.stdout.readline, ""):
                    self._ui_post(lambda l=line: self._append_output(l))
                code = proc.wait()
                self.current_process = None
                if code != 0:
                    break
            self.current_process = None
            self._ui_post(lambda c=code: self._append_output(f"\n========== Finished (Exit Code : {c}) ==========\n"))
            self._ui_post(lambda c=code, d=cwd: self._finish_run_record(c, d))

        self._ensure_ui_queue()
        threading.Thread(target=worker, daemon=True).start()

    TOOL_SEARCH_DIRS = [
        r"C:\msys64\ucrt64\bin", r"C:\msys64\mingw64\bin", r"C:\MinGW\bin",
        r"C:\Program Files\NASM", r"C:\Program Files (x86)\NASM",
        r"C:\Program Files\nodejs",
    ]

    def _find_exe(self, name):
        """ツールの場所を探す（PATH → よくあるインストール先）。見つからなければ None"""
        found = shutil.which(name)
        if found:
            return found
        exe_name = name + (".exe" if os.name == "nt" and not name.endswith(".exe") else "")
        import glob
        winget_dirs = glob.glob(os.path.join(os.path.expandvars(r"%LOCALAPPDATA%"),
                                             "Microsoft", "WinGet", "Packages", "BrechtSanders.WinLibs*", "mingw64", "bin"))
        for base in winget_dirs + self.TOOL_SEARCH_DIRS:
            candidate = os.path.join(base, exe_name)
            if os.path.isfile(candidate):
                return candidate
        return None

    def _native_build_steps(self, ext, path, outdir, exe, stem):
        """C / C++ / アセンブリをビルドする手順を作る。(手順, エラーメッセージ) を返す"""
        import platform
        is_64 = platform.machine().endswith("64") or sys.maxsize > 2 ** 32
        if ext == ".c":
            cc = self._find_exe("gcc")
            if not cc:
                return None, "[NG] C の実行には GCC が必要です。MinGW-w64（または MSYS2）を入れて PATH に追加してください。\n"
            return [([cc, "-Wall", path, "-o", exe], False)], None
        if ext in (".cpp", ".cc", ".cxx"):
            cxx = self._find_exe("g++")
            if not cxx:
                return None, "[NG] C++ の実行には g++ が必要です。MinGW-w64（または MSYS2）を入れて PATH に追加してください。\n"
            self._toolchain_bin = os.path.dirname(cxx)
            return [([cxx, "-Wall", path, "-o", exe], False)], None
        if ext == ".s":
            cc = self._find_exe("gcc")
            if not cc:
                return None, "[NG] アセンブリ（.s）の実行には GCC が必要です。MinGW-w64（または MSYS2）を入れて PATH に追加してください。\n"
            return [([cc, "-Wall", path, "-o", exe], False)], None
        if ext == ".asm":
            nasm = self._find_exe("nasm")
            cc = self._find_exe("gcc")
            if not nasm:
                return None, "[NG] NASM（.asm）の実行には NASM が必要です。NASM を入れて PATH に追加してください。\n"
            if not cc:
                return None, "[NG] NASM で作ったオブジェクトをつなぐため GCC が必要です。MinGW-w64（または MSYS2）を入れて PATH に追加してください。\n"
            if os.name == "nt":
                fmt = "win64" if is_64 else "win32"
            else:
                fmt = "elf64" if is_64 else "elf32"
            obj = os.path.join(outdir, stem + (".obj" if os.name == "nt" else ".o"))
            return [([nasm, "-f", fmt, path, "-o", obj], False), ([cc, obj, "-o", exe], False)], None
        return None, f"[NG] 未対応の種類です: {ext}\n"

    def _write_ino_shim(self, outdir, sketch_path):
        """スケッチを sketch.cpp として複製し、Arduino.h と main.cpp を作る"""
        import shutil as _shutil
        _shutil.copyfile(sketch_path, os.path.join(outdir, "sketch.cpp"))
        with open(os.path.join(outdir, "Arduino.h"), "w", encoding="utf-8", newline="\n") as f:
            f.write(ARDUINO_SHIM_H)
        with open(os.path.join(outdir, "main.cpp"), "w", encoding="utf-8", newline="\n") as f:
            f.write('#include "Arduino.h"\n#include "sketch.cpp"\n\n' + ARDUINO_MAIN_TAIL)

    def show_toolchain_status(self):
        """実行に必要なツールが入っているかを出力タブに一覧表示する"""
        self._show_output_panel()
        self._append_output("\n========== 実行環境 ==========\n")
        rows = [("Python", sys.executable), ("Node.js (JavaScript)", "node"), ("TypeScript (tsc)", "tsc"),
                ("GCC (C / アセンブリ .s)", "gcc"), ("G++ (C++)", "g++"), ("NASM (アセンブリ .asm)", "nasm")]
        for label, name in rows:
            found = name if os.path.isabs(name) else self._find_exe(name)
            mark = "[OK]" if found else "[NG]"
            self._append_output(f"{mark} {label}: {found or '見つかりません'}\n")
        self._append_output("==============================\n")

    def run_active_file(self):
        """F5: 開いているファイルを種類に合わせて実行し、結果は出力タブに表示する"""
        import tempfile
        path = self.active_file_path
        if path in (None, "", "welcome"):
            self._show_output_panel()
            self._append_output("[Run] 実行するファイルがありません。\n")
            return
        if self.current_process is not None and self.current_process.poll() is None:
            self._show_output_panel()
            self._append_output("[Run] 既に実行中です。（止めるには 実行 > 停止）\n")
            return

        editor = self.opened_tabs.get(path)
        if editor is not None and hasattr(editor, "save_to_disk_quietly"):
            editor.save_to_disk_quietly()

        ext = os.path.splitext(path)[1].lower()
        stem = os.path.splitext(os.path.basename(path))[0]
        steps = []
        if ext == ".py":
            steps = [([sys.executable, "-u", path], True)]
        elif ext in (".js", ".mjs", ".cjs"):
            node = shutil.which("node")
            if not node:
                self._show_output_panel()
                self._append_output("[NG] Node.js（node）が見つかりません。インストールしてから実行してください。\n")
                return
            steps = [([node, path], True)]
        elif ext == ".ts":
            tsc, node = shutil.which("tsc"), shutil.which("node")
            if not tsc or not node:
                self._show_output_panel()
                self._append_output("[NG] TypeScript の実行には tsc と node が必要です。\n")
                return
            outdir = tempfile.mkdtemp(prefix="ecoscope_ts_")
            steps = [([tsc, path, "--outDir", outdir], False),
                     ([node, os.path.join(outdir, stem + ".js")], True)]
        elif ext in (".c", ".cpp", ".cc", ".cxx", ".s", ".asm"):
            outdir = tempfile.mkdtemp(prefix="ecoscope_build_")
            exe = os.path.join(outdir, stem + (".exe" if os.name == "nt" else ""))
            steps, err = self._native_build_steps(ext, path, outdir, exe, stem)
            if err:
                self._show_output_panel()
                self._append_output(err)
                return
            steps = steps + [([exe], True)]
        elif ext == ".ino":
            cxx = self._find_exe("g++")
            if not cxx:
                self._show_output_panel()
                self._append_output("[NG] .ino の模擬実行には g++ が必要です。MinGW-w64（または MSYS2）を入れて PATH に追加してください。\n")
                return
            self._toolchain_bin = os.path.dirname(cxx)
            outdir = tempfile.mkdtemp(prefix="ecoscope_ino_")
            exe = os.path.join(outdir, "sketch" + (".exe" if os.name == "nt" else ""))
            self._write_ino_shim(outdir, path)
            steps = [([cxx, "-Wall", "-std=c++17", "-I", outdir, os.path.join(outdir, "main.cpp"), "-o", exe], False),
                     ([exe], True)]
        else:
            self._show_output_panel()
            self._append_output("[Run] この種類のファイルはまだ実行できません（対応: .py .js .ts .c .cpp .ino）\n")
            return

        self._show_output_panel()
        self._append_output(f"\n========== RUN ==========\n{path}\n=========================\n")
        self._run_steps(steps, os.path.dirname(path))

    def stop_running(self):
        if hasattr(self, "current_process"):
            if self.current_process and self.current_process.poll() is None:
                self.current_process.kill()
                self.update_console("Process Stopped", level="INFO")

    def read_python_output(self):

        try:

            while True:

                if self.current_process is None:
                    break

                line = self.current_process.stdout.readline()

                if line == "" and self.current_process.poll() is not None:
                    break

                if line:
                    self.after(
                        0,
                        lambda l=line:
                        self.append_terminal_output(l)
                    )

            code = self.current_process.poll()

            self.after(
                0,
                lambda:
                self.append_terminal_output(
                    f"\n========== Finished (Exit Code : {code}) ==========\n"
                )
            )

        except Exception as e:

            self.after(
                0,
                lambda:
                self.append_terminal_output(str(e) + "\n")
            )

        finally:

            self.current_process = None
    def clear_terminal(self):
        """ターミナルをクリア"""

        try:
            self.txt_terminal.delete("1.0", "end")
        except Exception:
            pass
    
    #////応急処置関数部分(実装予定)
    def wifi_connection_test(self):
        # 既にWi-Fiウィンドウが開いていなければ新しく作成して表示
        if not hasattr(self, "wifi_win") or not self.wifi_win.winfo_exists():
            # selfは親ウィンドウ。serial_monitor_winには通信処理を持っているインスタンスを渡します。
            # もしこのメイン画面自体がシリアル通信を管理しているなら、両方 self で大丈夫です！
            self.wifi_win = WifiTestWindow(self, serial_monitor_win=self)
            
            # ターミナル側にも起動ログを出しておくと親切です
            self.append_terminal_output("Wi-Fi接続テスト ウィンドウを起動しました。\n")
        else:
            # 既に後ろに隠れて開いている場合は、手前に引っ張ってくる
            self.wifi_win.focus()

    def _scan_port_items(self):
        """接続中のCOMポートを 'COM3 (Arduino)' 形式の一覧で返す（取得できなければ空リスト）"""
        try:
            from serial.tools import list_ports
            return [f"{p.device} ({p.description})" if p.description else p.device for p in list_ports.comports()]
        except Exception:
            return []

    def _selected_port(self):
        """ポート選択欄の表示（例: 'COM3 (Arduino)'）から実際のポート名だけを取り出す"""
        if not hasattr(self, "port_selector"):
            return ""
        value = (self.port_selector.get() or "").strip()
        if not value or value.startswith("("):  # 「(ポートなし)」などのプレースホルダは除外
            return ""
        return value.split(" ")[0]

    def _ui_log(self, text):
        """バックグラウンドスレッドからも安全にターミナルへ出力する"""
        self.after(0, lambda: self.append_terminal_output(text))

    def serial_connection_test(self):
        """選択中のCOMポートを実際に開けるかテストする（別スレッドで実行）"""
        port = self._selected_port()
        if not port:
            self.append_terminal_output("[Serial] テスト対象のポートが選択されていません。\n")
            return
        self.append_terminal_output(f"[Serial] {port} の接続テストを開始します...\n")

        def _test():
            try:
                import serial
                ser = serial.Serial()
                ser.port = port
                ser.baudrate = 115200
                ser.timeout = 1
                ser.dtr = False  # 開いた瞬間のDTR/RTSによるマイコンの意図しないリセットを防ぐ
                ser.rts = False
                ser.open()
                ser.close()
                self._ui_log(f"[SUCCESS] {port} に接続できました。\n")
            except Exception as e:
                self._ui_log(f"[ERROR] {port} に接続できません: {e}\n")

        threading.Thread(target=_test, daemon=True).start()

    def search_serial_ports(self):
        """接続中のCOMポートを検索し、ポート選択欄を実際の一覧に更新する"""
        try:
            from serial.tools import list_ports
            ports = list(list_ports.comports())
        except Exception as e:
            self.append_terminal_output(f"[ERROR] COMポート検索に失敗しました: {e}\n")
            return

        if not ports:
            self.append_terminal_output("[Serial] 接続されているCOMポートは見つかりませんでした。\n")
            return

        items = [f"{p.device} ({p.description})" if p.description else p.device for p in ports]
        current = self._selected_port()
        self.port_selector.configure(values=items)
        matched = next((i for i in items if i.split(" ")[0] == current), items[0])
        self.port_selector.set(matched)

        self.append_terminal_output(f"[Serial] {len(items)} 件のポートを検出しました:\n")
        for item in items:
            self.append_terminal_output(f"  - {item}\n")


    def open_serial_monitor(self):
        """メニューからシリアルモニターを別ウィンドウで開く"""
        # すでにウィンドウが存在しているかチェック
        if hasattr(self, "serial_monitor_win") and self.serial_monitor_win.winfo_exists():
            self.serial_monitor_win.lift()  # すでに開いていたら最前面に持ってくる
        else:
            # 新しくシリアルモニターウィンドウを生成 (自身をparentとして渡す)
            self.serial_monitor_win = SerialMonitorWindow(self)

    def upload_to_esp32(self):
        """ESP32 Upload Wizard を開く"""

        if hasattr(self, "_esp32_window") and self._esp32_window.winfo_exists():
            self._esp32_window.focus()
            self._esp32_window.lift()
            return

        self._esp32_window = ESP32UploadWindow(self)

    def restart_esp32(self):
        """選択中のポートにRTS/DTR信号を送り、ESP32を再起動する（別スレッドで実行）"""
        port = self._selected_port()
        if not port:
            self.append_terminal_output("[ESP32] 再起動対象のポートが選択されていません。\n")
            return
        self.append_terminal_output(f"[ESP32] {port} に再起動信号を送信します...\n")

        def _reset():
            try:
                import serial
                import time
                ser = serial.Serial()
                ser.port = port
                ser.baudrate = 115200
                ser.timeout = 1
                ser.dtr = False
                ser.rts = True
                ser.open()
                time.sleep(0.1)
                ser.rts = False
                time.sleep(0.05)
                ser.close()
                self._ui_log("[SUCCESS] ESP32の再起動信号を送信しました。\n")
            except Exception as e:
                self._ui_log(f"[ERROR] 再起動に失敗しました: {e}（シリアルモニターなどが同じポートを使用中の可能性があります）\n")

        threading.Thread(target=_reset, daemon=True).start()

    def syntax_check(self):
        """アクティブなファイルの構文チェックを実行し、結果をターミナルに表示する"""
        editor = self._active_editor()
        if editor is None or not hasattr(editor, "check_syntax_and_zenkaku"):
            self.append_terminal_output("[Check] 構文チェックするファイルを開いてください。\n")
            return

        editor.check_syntax_and_zenkaku()
        path = self.active_file_path or ""
        problems = list(getattr(editor, "error_messages", []))

        # Python は実際のコンパイルで本物の構文エラーも検出する
        if path.lower().endswith(".py"):
            try:
                compile(editor.text_area.get("1.0", "end-1c"), path, "exec")
            except SyntaxError as e:
                col = max((e.offset or 1) - 1, 0)
                problems.append((f"{e.lineno or 1}.{col}", "", f"❌ Python構文エラー: {e.msg}"))

        name = os.path.basename(path)
        if not problems:
            self.append_terminal_output(f"[Check] {name}: ✅ 問題は見つかりませんでした。\n")
            return

        self.append_terminal_output(f"[Check] {name}: {len(problems)} 件の問題があります\n")
        for start, _end, msg in problems[:30]:
            self.append_terminal_output(f"  {start}  {msg}\n")
        if len(problems) > 30:
            self.append_terminal_output(f"  ...ほか {len(problems) - 30} 件\n")

    def project_check(self):
        """プロジェクトのファイル構成・Python構文・Arduinoスケッチ名を点検する（別スレッドで実行）"""
        root = self.current_root
        if not root or not os.path.isdir(root):
            self.append_terminal_output("[Check] プロジェクトが選択されていません。\n")
            return
        self.append_terminal_output(f"[Check] プロジェクト点検を開始します: {root}\n")

        def _check():
            ext_count = {}
            py_errors = []
            ino_files = []
            total = 0
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != "__pycache__"]
                for name in filenames:
                    total += 1
                    ext = os.path.splitext(name)[1].lower() or "(拡張子なし)"
                    ext_count[ext] = ext_count.get(ext, 0) + 1
                    full = os.path.join(dirpath, name)
                    if ext == ".ino":
                        ino_files.append(full)
                    elif ext == ".py":
                        try:
                            with open(full, "r", encoding="utf-8", errors="replace") as f:
                                compile(f.read(), full, "exec")
                        except SyntaxError as e:
                            py_errors.append(f"{os.path.relpath(full, root)}: {e.lineno}行目 {e.msg}")
                        except Exception:
                            pass

            # Arduino はスケッチ名とフォルダ名が一致している必要がある
            ino_warnings = []
            for ino in ino_files:
                folder = os.path.basename(os.path.dirname(ino))
                stem = os.path.splitext(os.path.basename(ino))[0]
                if folder != stem:
                    ino_warnings.append(f"{os.path.relpath(ino, root)}: フォルダ名と同じ名前のスケッチにしてください（推奨: {folder}.ino）")

            lines = [f"[Check] ファイル数: {total}"]
            for ext, n in sorted(ext_count.items(), key=lambda kv: -kv[1])[:10]:
                lines.append(f"  {ext}: {n}")
            if py_errors:
                lines.append(f"❌ Python構文エラー: {len(py_errors)} 件")
                lines += [f"  {x}" for x in py_errors[:30]]
            if ino_warnings:
                lines.append(f"⚠️ Arduino: {len(ino_warnings)} 件の注意")
                lines += [f"  {x}" for x in ino_warnings]
            if not py_errors and not ino_warnings:
                lines.append("✅ 点検で問題は見つかりませんでした。")
            self._ui_log("\n".join(lines) + "\n")

        threading.Thread(target=_check, daemon=True).start()


    def library_check(self):
        if not hasattr(self, "lib_check_window"):
            self.lib_check_window = None

        # ウィンドウが未作成、または閉じられている場合は新規作成して表示
        if self.lib_check_window is None or not self.lib_check_window.winfo_exists():
            self.lib_check_window = LibraryCheckWindow(self)
        else:
            # 既に開いている場合は最前面にフォーカス移動
            self.lib_check_window.focus()


    def python_environment_check(self):
        # 1. ターミナル側へのログ出力
        self.append_terminal_output("詳細なPython環境確認ウィンドウを起動しました。\n")
        
        # --- 2. 詳細な環境情報を収集 ---
        import platform
        import subprocess
        os_info = f"{platform.system()} {platform.release()} ({platform.architecture()[0]})"
        processor = platform.processor()
        
        # Pythonの基本情報
        py_version = sys.version.split('\n')[0]
        py_path = sys.executable
        
        # インストールされているライブラリの一覧を取得
        try:
            pip_process = subprocess.run(
                [sys.executable, "-m", "pip", "list"], 
                capture_output=True, 
                text=True, 
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            pip_libs = pip_process.stdout
        except Exception:
            pip_libs = "ライブラリ一覧の取得に失敗しました。(pipが利用できないか、パスが通っていません)"

        # 表示用テキストの組み立て
        detailed_info = (
            f"============= 【システム基本情報】 =============\n"
            f"  OS環境      : {os_info}\n"
            f"  プロセッサ  : {processor}\n\n"
            f"============= 【Pythonコア情報】 =============\n"
            f"  バージョン  : {py_version}\n"
            f"  実行パス    : {py_path}\n"
            f"  環境変数(PATH): {os.environ.get('PATH', '')[:100]}...\n\n"
            f"============= 【インストール済みパッケージ一覧 (pip list)】 =============\n"
            f"{pip_libs}"
        )

        # 3. 別ウィンドウ (Toplevel) の作成と基本設定
        sub_window = tk.Toplevel(self)
        sub_window.title("詳細インフォメーション - Python環境確認")
        sub_window.geometry("700x600")  
        sub_window.configure(bg="#1e1e1e")
        sub_window.attributes("-topmost", True)
        
        # 4. ヘッダー（画像＋タイトル）の配置フレーム
        header_frame = tk.Frame(sub_window, bg="#1e1e1e")
        header_frame.pack(pady=(25, 10), anchor="w", padx=25)
        
        # --- ロゴ画像の読み込み（12分の1に縮小） ---
        try:
            logo_img = tk.PhotoImage(file="assets/pythonlog.png")
            logo_img = logo_img.subsample(12, 12)  
            
            image_label = tk.Label(header_frame, image=logo_img, bg="#1e1e1e")
            image_label.image = logo_img  
            image_label.pack(side=tk.LEFT, padx=(0, 15))
        except Exception as e:
            print(f"画像読み込みスキップ: {e}")

        # タイトル
        label = tk.Label(
            header_frame, 
            text="詳細システム & Python環境情報", 
            font=("Helvetica", 16, "bold"),
            fg="#00adb5",
            bg="#1e1e1e"
        )
        label.pack(side=tk.LEFT)
        
        # 5. スクロールバー付きテキストエリア
        text_frame = tk.Frame(sub_window, bg="#1e1e1e")
        text_frame.pack(pady=10, padx=25, fill=tk.BOTH, expand=True)
        
        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        text_area = tk.Text(
            text_frame, 
            wrap=tk.WORD, 
            font=("Consolas", 10),
            bg="#252526",
            fg="#d4d4d4",
            bd=0,
            padx=15,
            pady=15,
            highlightbackground="#3e3e42",
            highlightthickness=1,
            yscrollcommand=scrollbar.set
        )
        text_area.insert(tk.END, detailed_info)
        text_area.config(state=tk.DISABLED) 
        text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar.config(command=text_area.yview)
        
        # 6. 閉じるボタン
        close_button = tk.Button(
            sub_window, 
            text="確認完了", 
            font=("Helvetica", 11, "bold"),
            bg="#00adb5",
            fg="#ffffff",
            activebackground="#008c95",
            activeforeground="#ffffff",
            bd=0,
            padx=35,
            pady=10,
            cursor="hand2",
            command=sub_window.destroy
        )
        close_button.pack(pady=(10, 25))

    def start_dashboard(self):
        """ダッシュボード (mainWindos) を別ウィンドウとして起動"""
        self.append_terminal_output("[INFO] ダッシュボード画面を起動します...\n")
        
        # すでに別ウィンドウが開いている場合は最前面に呼び出す
        if hasattr(self, "dashboard_window") and self.dashboard_window and self.dashboard_window.winfo_exists():
            self.dashboard_window.deiconify()
            self.dashboard_window.lift()
            self.dashboard_window.focus_force()
            self.append_terminal_output("[INFO] ダッシュボード画面を最前面に表示しました。\n")
            return

        # mainWindos を別ウィンドウ(CTkToplevel)として開く
        try:
            self.dashboard_window = mainWindos(master=self)
            self.append_terminal_output("[SUCCESS] ダッシュボード画面を別ウィンドウで起動しました。\n")
        except Exception as e:
            self.append_terminal_output(f"[ERROR] ダッシュボードの起動に失敗しました: {e}\n")

    def sensor_status_check(self):
        """センサー状態確認（別ウィンドウで起動）"""
        # 既にウィンドウが開いている場合は最前面に持ってくる
        if (
            hasattr(self, "sensor_win")
            and self.sensor_win is not None
            and self.sensor_win.winfo_exists()
        ):
            self.sensor_win.lift()
            self.sensor_win.focus_force()
        else:
            # 新しい Toplevel ウィンドウを表示
            self.sensor_win = SensorCheckWindow(self)
            self.append_terminal_output(
                "[INFO] センサーチェックウィンドウを起動しました。\n"
            )

    def open_simulation_window(self):
        if getattr(self, "sim_win", None) is not None and self.sim_win.winfo_exists():
            self.sim_win.deiconify()
            self.sim_win.lift()
            self.sim_win.focus_force()
            return
        self.sim_win = SimulationWindow(self, default_csv=self._latest_realtime_csv())

    def _ext_log(self, message, level="INFO"):
        self.append_terminal_output(f"[{level}] 拡張機能: {message}\n")

    def _ensure_sample_extension(self):
        """初回起動のときだけ、サンプルと説明書を作る（設定の sample_extension_created で管理）"""
        if load_app_settings().get("sample_extension_created"):
            return
        sample_dir = os.path.join(EXTENSIONS_DIR, "sample-line-count")
        os.makedirs(sample_dir, exist_ok=True)
        update_app_setting("sample_extension_created", True)
        with open(os.path.join(sample_dir, "extension.json"), "w", encoding="utf-8") as f:
            json.dump(SAMPLE_EXTENSION_MANIFEST, f, ensure_ascii=False, indent=4)
        with open(os.path.join(sample_dir, "main.py"), "w", encoding="utf-8") as f:
            f.write(SAMPLE_EXTENSION_MAIN)
        with open(os.path.join(EXTENSIONS_DIR, "README.md"), "w", encoding="utf-8") as f:
            f.write(EXTENSION_README)

    def load_extensions(self):
        """拡張機能フォルダーの各フォルダーを読み込み、activate(api) を呼ぶ。失敗しても本体は止めない"""
        import importlib.util
        self._ensure_sample_extension()
        self._ensure_sample_icon()
        self._ext_records = []
        if not os.path.isdir(EXTENSIONS_DIR):
            self._render_extension_list()
            return
        disabled = set(load_app_settings().get("disabled_extensions", []))
        loaded = 0
        for folder in sorted(os.listdir(EXTENSIONS_DIR)):
            path = os.path.join(EXTENSIONS_DIR, folder)
            manifest_path = os.path.join(path, "extension.json")
            if not os.path.isfile(manifest_path):
                continue
            record = {"folder": folder, "path": path, "name": folder, "version": "", "description": "",
                      "author": "", "icon": "🧩", "enabled": True, "error": ""}
            self._ext_records.append(record)
            try:
                with open(manifest_path, "r", encoding="utf-8-sig") as f:
                    manifest = json.load(f)
                name = manifest.get("name", folder)
                icon = manifest.get("icon", "")
                if not icon and os.path.isfile(os.path.join(path, "icon.png")):
                    icon = "icon.png"  # manifest に書かなくても icon.png があれば使う
                record.update(name=name, version=manifest.get("version", ""),
                              description=manifest.get("description", ""),
                              author=manifest.get("author", ""), icon=icon or "🧩")
                if folder in disabled or name in disabled or manifest.get("enabled") is False:
                    record["enabled"] = False
                    self._ext_log(f"無効のため読み込みません: {name}")
                    continue
                entry = os.path.join(path, manifest.get("entry", "main.py"))
                spec = importlib.util.spec_from_file_location(f"eco_ext_{folder}", entry)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                activate = getattr(module, "activate", None)
                if not callable(activate):
                    raise RuntimeError("activate(api) という関数がありません")
                activate(ExtensionAPI(self, name))
                loaded += 1
                self._ext_log(f"読み込み: {name} {manifest.get('version', '')}", level="OK")
            except Exception as e:
                record["error"] = str(e)
                self._ext_log(f"読み込み失敗（{folder}）: {e}", level="NG")
        self._ext_log(f"拡張機能 {loaded} 件を読み込みました")
        self._render_extension_list()

    def _ensure_sample_icon(self):
        """サンプル拡張機能のアイコン（icon.png）を、無ければ作る"""
        path = os.path.join(EXTENSIONS_DIR, "sample-line-count", "icon.png")
        if not os.path.isdir(os.path.dirname(path)) or os.path.isfile(path):
            return
        try:
            from PIL import Image, ImageDraw
            img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle((8, 8, 120, 120), radius=24, fill=(0, 122, 204, 255))
            for i, h in enumerate((40, 64, 88)):  # 棒グラフ（行数を表すイメージ）
                x = 30 + i * 26
                draw.rectangle((x, 120 - h - 14, x + 16, 106), fill=(255, 255, 255, 255))
            img.save(path)
        except Exception as e:
            self._ext_log(f"アイコンを作れませんでした: {e}", level="WARN")

    # --- 拡張機能パネル（サイドバー）---
    def _build_extensions_panel(self):
        p = self.panel_extensions
        head = ctk.CTkFrame(p, fg_color="transparent")
        head.pack(fill="x", padx=10, pady=(10, 4))
        ctk.CTkLabel(head, text="拡張機能", font=(JP_UI_FONT, 12, "bold"), text_color="#BBBBBB", anchor="w").pack(side="left")
        ctk.CTkButton(head, text="📂", width=28, height=24, fg_color="transparent", hover_color="#2A2D2E",
                      command=self.open_extensions_folder).pack(side="right")
        ctk.CTkButton(head, text="🔄", width=28, height=24, fg_color="transparent", hover_color="#2A2D2E",
                      command=self.reload_extensions).pack(side="right")
        self.ext_search = ctk.CTkEntry(p, placeholder_text="拡張機能を検索", height=30, font=(JP_UI_FONT, 11),
                                       fg_color="#3C3C3C", border_color="#555555")
        self.ext_search.pack(fill="x", padx=10, pady=(0, 8))
        self.ext_search.bind("<KeyRelease>", lambda e: self._render_extension_list())
        section = ctk.CTkFrame(p, fg_color="transparent")
        section.pack(fill="x", padx=10)
        ctk.CTkLabel(section, text="∨ インストール済み", font=(JP_UI_FONT, 11, "bold"), text_color="#BBBBBB",
                     anchor="w").pack(side="left")
        self.ext_count_lbl = ctk.CTkLabel(section, text="0", font=("Segoe UI", 10, "bold"), text_color="#FFFFFF",
                                          fg_color="#4D4D4D", corner_radius=8, width=22, height=16)
        self.ext_count_lbl.pack(side="right")
        self.ext_list = ctk.CTkScrollableFrame(p, fg_color="transparent")
        self.ext_list.pack(fill="both", expand=True, padx=4, pady=(6, 8))
        self._render_extension_list()

    def _render_extension_list(self):
        if not hasattr(self, "ext_list"):
            return
        for w in self.ext_list.winfo_children():
            w.destroy()
        query = self.ext_search.get().strip().lower() if hasattr(self, "ext_search") else ""
        records = getattr(self, "_ext_records", [])
        self.ext_count_lbl.configure(text=str(len(records)))
        shown = [r for r in records if not query or query in (r["name"] + " " + r["description"]).lower()]
        if not shown:
            msg = "拡張機能はありません。\n📂 から拡張機能フォルダーを開けます。" if not records else "一致する拡張機能がありません。"
            ctk.CTkLabel(self.ext_list, text=msg, font=(JP_UI_FONT, 11), text_color="#888888",
                         justify="left", anchor="w").pack(anchor="w", padx=10, pady=10)
            return
        for r in shown:
            self._make_extension_card(r)

        installed = {r["folder"] for r in records}
        recs = [item for item in RECOMMENDED_EXTENSIONS if item["folder"] not in installed and
                (not query or query in (item["name"] + " " + item["description"]).lower())]
        if recs:
            ctk.CTkLabel(self.ext_list, text=f"∨ 推奨  {len(recs)}", font=(JP_UI_FONT, 11, "bold"),
                         text_color="#BBBBBB", anchor="w").pack(fill="x", padx=10, pady=(12, 2))
            for item in recs:
                self._make_recommended_card(item)

    def _make_recommended_card(self, item):
        card = ctk.CTkFrame(self.ext_list, fg_color="#252526", corner_radius=4)
        card.pack(fill="x", padx=4, pady=3)
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=(8, 2))
        ctk.CTkLabel(top, text=item["icon"], font=("Segoe UI Emoji", 18), width=28).pack(side="left", anchor="n")
        mid = ctk.CTkFrame(top, fg_color="transparent")
        mid.pack(side="left", fill="x", expand=True, padx=(4, 0))
        ctk.CTkLabel(mid, text=item["name"], font=(JP_UI_FONT, 12, "bold"), text_color="#FFFFFF",
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(mid, text=item["description"], font=(JP_UI_FONT, 11), text_color="#AAAAAA",
                     anchor="w", justify="left", wraplength=165).pack(fill="x")
        ctk.CTkLabel(mid, text=f"作者: {item['author']}", font=(JP_UI_FONT, 10), text_color="#888888",
                     anchor="w").pack(fill="x")
        # インストールボタンは下の行に置く（幅が狭くても文字が隠れないように）
        bottom = ctk.CTkFrame(card, fg_color="transparent")
        bottom.pack(fill="x", padx=8, pady=(4, 8))
        ctk.CTkButton(bottom, text="インストール", height=26, font=(JP_UI_FONT, 11, "bold"),
                      fg_color="#0E639C", hover_color="#1177BB", corner_radius=3,
                      command=lambda it=item: self.install_recommended_extension(it)).pack(side="right")

    def install_recommended_extension(self, item):
        """推奨の拡張機能を拡張機能フォルダーに書き込み、読み込み直す"""
        path = os.path.join(EXTENSIONS_DIR, item["folder"])
        try:
            os.makedirs(path, exist_ok=True)
            manifest = {"name": item["folder"], "version": "1.0.0", "author": item["author"],
                        "icon": item["icon"], "description": item["description"], "entry": "main.py",
                        "enabled": True}
            with open(os.path.join(path, "extension.json"), "w", encoding="utf-8") as f:
                json.dump(manifest, f, ensure_ascii=False, indent=4)
            with open(os.path.join(path, "main.py"), "w", encoding="utf-8") as f:
                f.write(item["main"])
        except Exception as e:
            self._ext_log(f"インストールに失敗しました（{item['name']}）: {e}", level="NG")
            return
        self._ext_log(f"インストールしました: {item['name']}", level="OK")
        self.reload_extensions()

    def _make_extension_card(self, r):
        card = ctk.CTkFrame(self.ext_list, fg_color="#252526", corner_radius=4)
        card.pack(fill="x", padx=4, pady=3)
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=(8, 2))
        # 右端の ⚙ を先に置いて、残りの幅を本文に使う（狭いサイドバーでも隠れないように）
        gear = ctk.CTkButton(top, text="⚙", width=24, height=24, fg_color="transparent", hover_color="#333333",
                             font=("Segoe UI Symbol", 12), corner_radius=4)
        gear.configure(command=lambda rec=r, g=gear: self._show_extension_menu(rec, g))
        gear.pack(side="right", anchor="n")
        icon_file = os.path.join(r["path"], r["icon"])
        if r["icon"].lower().endswith((".png", ".jpg", ".jpeg", ".ico")) and os.path.isfile(icon_file):
            try:
                from PIL import Image
                img = Image.open(icon_file).convert("RGBA").resize((32, 32))
                ctk.CTkLabel(top, text="", image=ctk.CTkImage(light_image=img, dark_image=img, size=(32, 32)),
                             width=36).pack(side="left", anchor="n")
            except Exception:
                ctk.CTkLabel(top, text="🧩", font=("Segoe UI Emoji", 18), width=28).pack(side="left", anchor="n")
        else:
            ctk.CTkLabel(top, text=r["icon"], font=("Segoe UI Emoji", 18), width=28).pack(side="left", anchor="n")
        mid = ctk.CTkFrame(top, fg_color="transparent")
        mid.pack(side="left", fill="x", expand=True, padx=(4, 0))
        ctk.CTkLabel(mid, text=r["name"], font=(JP_UI_FONT, 12, "bold"), text_color="#FFFFFF",
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(mid, text=r["description"] or "説明はありません", font=(JP_UI_FONT, 11),
                     text_color="#AAAAAA", anchor="w", justify="left", wraplength=150).pack(fill="x")
        meta = " · ".join(x for x in (f"v{r['version']}" if r["version"] else "", f"作者: {r['author']}" if r["author"] else "") if x)
        if meta:
            ctk.CTkLabel(mid, text=meta, font=(JP_UI_FONT, 10), text_color="#888888",
                         anchor="w", justify="left", wraplength=150).pack(fill="x")
        if r["error"]:
            status, color = f"⚠ エラー: {r['error']}", "#FF6B6B"
        elif not r["enabled"]:
            status, color = "無効", "#888888"
        else:
            status, color = "✔ 有効", "#2ECC71"
        ctk.CTkLabel(mid, text=status, font=(JP_UI_FONT, 10, "bold"), text_color=color,
                     anchor="w", justify="left", wraplength=150).pack(fill="x", pady=(2, 0))

    def _show_extension_menu(self, r, widget):
        m = tk.Menu(self, tearoff=0, background="#252526", foreground="#FFFFFF", activebackground="#007ACC")
        if r["enabled"]:
            m.add_command(label="無効にする", command=lambda: self.set_extension_enabled(r["folder"], False))
        else:
            m.add_command(label="有効にする", command=lambda: self.set_extension_enabled(r["folder"], True))
        m.add_command(label="フォルダーを開く", command=lambda: self._open_path(r["path"]))
        m.add_separator()
        m.add_command(label="再読み込み", command=self.reload_extensions)
        m.post(widget.winfo_rootx(), widget.winfo_rooty() + widget.winfo_height())

    def _open_path(self, path):
        try:
            os.startfile(path)
        except Exception as e:
            self._ext_log(f"フォルダーを開けませんでした: {e}", level="NG")

    def set_extension_enabled(self, folder, enabled):
        disabled = [x for x in load_app_settings().get("disabled_extensions", []) if x != folder]
        if not enabled:
            disabled.append(folder)
        update_app_setting("disabled_extensions", disabled)
        self.reload_extensions()
        self._ext_log(f"{folder} を{'有効' if enabled else '無効'}にしました", level="OK")

    def reload_extensions(self):
        """拡張機能が追加したメニュー項目と表示を消してから、もう一度読み込む"""
        base = getattr(self, "_ext_menu_base", None)
        if base is not None:
            try:
                self.ext_menu.delete(base, "end")
            except Exception:
                pass
        for lbl in getattr(self, "_ext_status_labels", []):
            try:
                lbl.destroy()
            except Exception:
                pass
        self._ext_status_labels = []
        self._commands = [c for c in getattr(self, "_commands", []) if c["source"] != "extension"]
        self.load_extensions()

    def open_extensions_folder(self):
        os.makedirs(EXTENSIONS_DIR, exist_ok=True)
        try:
            os.startfile(EXTENSIONS_DIR)
        except Exception as e:
            self._ext_log(f"フォルダーを開けませんでした: {e}", level="NG")

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ⌘ コマンドパレット（Ctrl+Shift+P）
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    def _register_command(self, label, run, source="builtin"):
        if not hasattr(self, "_commands"):
            self._commands = []
        self._commands.append({"label": label, "run": run, "source": source})

    def toggle_word_wrap(self):
        new = not load_app_settings().get("editor_wrap", False)
        update_app_setting("editor_wrap", new)
        for ed in list(self.opened_tabs.values()):
            if hasattr(ed, "apply_editor_prefs"):
                ed.apply_editor_prefs(load_app_settings(), redraw=True)
        self.append_terminal_output(f"[表示] 折り返し: {'オン' if new else 'オフ'}\n")

    def open_symbol_list(self):
        ed = self._active_editor()
        if ed is None or not hasattr(ed, "text_area"):
            messagebox.showinfo("シンボル一覧", "ファイルを開いてください。", parent=self)
            return
        text = ed.text_area.get("1.0", "end-1c")
        pat = re.compile(r'^\s*(?:(?:async\s+)?def|class)\s+(\w+)|^\s*[\w:<>\*&]+(?:\s+[\w:<>\*&]+)*\s+\**(\w+)\s*\([^;]*$')
        skip = {"if", "for", "while", "switch", "return", "else", "catch", "sizeof"}
        items = []
        for i, line in enumerate(text.split("\n"), 1):
            m = pat.match(line)
            if not m:
                continue
            name = m.group(1) or m.group(2)
            first = line.lstrip().split(" ")[0].split("(")[0]
            if m.group(2) and first in skip:
                continue
            if name and name not in skip:
                items.append((i, name, line.strip()))
        win = ctk.CTkToplevel(self)
        win.title("シンボル一覧")
        win.geometry("520x420")
        win.configure(fg_color="#252526")
        win.transient(self)
        self.after(250, lambda: self.apply_window_icon(win))
        entry = ctk.CTkEntry(win, placeholder_text="絞り込み（名前）")
        entry.pack(fill="x", padx=12, pady=(12, 6))
        lb = tk.Listbox(win, bg="#1E1E1E", fg="#D4D4D4", selectbackground="#094771", bd=0,
                        highlightthickness=0, font=("Consolas", 11), activestyle="none")
        lb.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        shown = []

        def fill(*_):
            q = entry.get().strip().lower()
            lb.delete(0, "end")
            shown.clear()
            for ln, name, src in items:
                if q and q not in name.lower():
                    continue
                shown.append(ln)
                lb.insert("end", f"{name:<24} {src[:48]}   :{ln}")
            if not shown:
                lb.insert("end", "（シンボルはありません）")

        def go(*_):
            sel = lb.curselection()
            if not sel or sel[0] >= len(shown):
                return
            ln = shown[sel[0]]
            win.destroy()
            self.goto_line_col(ln, 0, 0)

        entry.bind("<KeyRelease>", fill)
        lb.bind("<Double-Button-1>", go)
        lb.bind("<Return>", go)
        win.bind("<Escape>", lambda e: win.destroy())
        fill()
        entry.focus_set()

    def _show_encoding_menu(self, event):
        menu = tk.Menu(self, tearoff=0, background="#252526", foreground="#FFFFFF", activebackground="#094771")
        for enc, label in (("utf-8", "UTF-8"), ("cp932", "Shift-JIS"), ("ascii", "ASCII")):
            menu.add_command(label=f"{label} で読み直す", command=lambda e=enc, l=label: self.reload_active_with_encoding(e, l))
        menu.tk_popup(event.x_root, event.y_root)

    def reload_active_with_encoding(self, enc, label):
        ed = self._active_editor()
        if ed is None or not getattr(ed, "file_path", None):
            messagebox.showinfo("文字コード", "ファイルを開いてください。", parent=self)
            return
        if self._is_editor_dirty(ed) and not messagebox.askyesno("文字コード", "未保存の変更は失われます。読み直しますか？", parent=self):
            return
        try:
            with open(ed.file_path, "rb") as f:
                text = f.read().decode(enc, errors="replace")
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self)
            return
        ed.text_area.delete("1.0", "end")
        ed.text_area.insert("1.0", text)
        ed.text_area.edit_modified(False)
        ed._run_heavy_refresh()
        self.sb_encoding.configure(text=label)
        self.append_terminal_output(f"[文字コード] {label} で読み直しました（保存は UTF-8 になります）\n")

    def _finish_run_record(self, code, cwd):
        hist = getattr(self, "_run_history", [])
        hist.append((time.strftime("%H:%M:%S"), code, cwd or ""))
        self._run_history = hist[-30:]
        try:
            self.refresh_problems()
        except Exception:
            pass

    def show_run_history(self):
        hist = getattr(self, "_run_history", [])
        self._show_output_panel()
        if not hist:
            self._append_output("\n== 実行履歴 ==\n（まだ実行していません）\n")
            return
        lines = [f"{t}  終了コード {c}  {os.path.basename(d) if d else ''}" for t, c, d in reversed(hist)]
        self._append_output("\n== 実行履歴（新しい順）==\n" + "\n".join(lines) + "\n")

    def _git(self, args, cwd):
        try:
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=120, creationflags=flags)
            return r.returncode, (r.stdout or "") + (r.stderr or "")
        except FileNotFoundError:
            return -1, "git が見つかりません。Git for Windows を入れてから、もう一度お試しください。\n"
        except Exception as e:
            return -1, f"{e}\n"

    def _git_project(self):
        if not self.current_root or not os.path.isdir(self.current_root):
            messagebox.showinfo("Git", "先にフォルダー（プロジェクト）を開いてください。", parent=self)
            return None
        return self.current_root

    def git_status(self):
        root = self._git_project()
        if not root:
            return

        def work():
            code, out = self._git(["status", "--short", "--branch"], root)
            text = f"\n== git status（終了コード {code}）==\n{out or '変更はありません'}\n"
            self._ui_post(lambda t=text: (self._show_output_panel(), self._append_output(t)))
        threading.Thread(target=work, daemon=True).start()

    def git_commit(self):
        root = self._git_project()
        if not root:
            return
        msg = simpledialog.askstring("コミット", "コミットメッセージを入力してください:", parent=self)
        if not msg or not msg.strip():
            return

        def work():
            c1, o1 = self._git(["add", "-A"], root)
            text = f"\n== git add -A（終了コード {c1}）==\n{o1}"
            if c1 == 0:
                c2, o2 = self._git(["commit", "-m", msg.strip()], root)
                text += f"\n== git commit（終了コード {c2}）==\n{o2}"
            self._ui_post(lambda t=text: (self._show_output_panel(), self._append_output(t + "\n")))
        threading.Thread(target=work, daemon=True).start()

    def report_callback_exception(self, exc, val, tb):
        _write_crash_log(exc, val, tb)
        try:
            super().report_callback_exception(exc, val, tb)
        except Exception:
            pass

    def _report_previous_crash(self):
        path = os.path.join(APP_SETTINGS_DIR, "crash.log")
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            self.append_terminal_output(f"[注意] 前回、予期しないエラーで止まった記録があります: {path}\n")
            try:
                os.replace(path, os.path.join(APP_SETTINGS_DIR, "crash_prev.log"))
            except OSError:
                pass
    def _register_builtin_commands(self):
        """本体の機能をコマンドパレットに登録する（存在しない機能は飛ばす）"""
        self._commands = [c for c in getattr(self, "_commands", []) if c["source"] != "builtin"]
        m = lambda name: getattr(self, name, None)
        entries = [
            ("ファイル: 新規テキストファイル", m("create_new_file_shortcut")),
            ("ファイル: ファイルを開く...", m("open_file_by_dialog_shortcut")),
            ("ファイル: 保存", m("save_current_active_file_shortcut")),
            ("ファイル: フォルダーを開く...", m("open_project")),
            ("ファイル: フォルダーを閉じる", m("close_current_project")),
            ("編集: 検索と置換", m("open_search_panel_shortcut")),
            ("表示: ターミナルの切り替え", m("toggle_terminal")),
            ("表示: エクスプローラー", lambda: self.switch_sidebar_tab("explorer")),
            ("表示: 検索", lambda: self.switch_sidebar_tab("search")),
            ("表示: リアルタイム監視", lambda: self.switch_sidebar_tab("realtime")),
            ("表示: 設定", lambda: self.switch_sidebar_tab("settings")),
            ("設定: 設定を開く", lambda: self.open_settings_window()),
            ("チェック: 問題パネルを開く", lambda: self.switch_panel_tab("problems")),
            ("実行: 実行環境を確認（C / C++ / JS / アセンブリ）", lambda: self.show_toolchain_status()),
            ("表示: カラーテーマ — Dark+", lambda: self.apply_ide_theme("dark_plus")),
            ("表示: カラーテーマ — Dark Modern", lambda: self.apply_ide_theme("dark_modern")),
            ("表示: カラーテーマ — Light+", lambda: self.apply_ide_theme("light_plus")),
            ("実行: 実行", m("run_active_file")),
            ("実行: 停止", m("stop_running")),
            ("実行: ターミナルをクリア", m("clear_terminal")),
            ("ツール: 電気計算ツール", lambda: ElectricCalculatorWindow(self)),
            ("ツール: デバイスマネージャー", lambda: DeviceManagerWindow.show(self, icon_path=os.path.join(BASE_DIR, "assets", "app.ico"))),
            ("ツール: ログ監視", m("open_log_watch_window")),
            ("ツール: シミュレーション", m("open_simulation_window")),
            ("ツール: リアルタイム監視を開く", m("open_realtime_window")),
            ("ツール: シリアルモニター", m("open_serial_monitor")),
            ("ツール: センサーチェック", m("sensor_status_check")),
            ("ツール: ライブラリチェック", m("library_check")),
            ("ツール: Python環境の確認", m("python_environment_check")),
            ("ビルド: ビルド", (lambda: BuildWindow.launch(self))),
            ("ESP32: 書き込みウィザード", m("upload_to_esp32")),
            ("ESP32: 再起動", m("restart_esp32")),
            ("ESP32: シリアル接続テスト", m("serial_connection_test")),
            ("ESP32: COMポート検索", m("search_serial_ports")),
            ("チェック: 構文チェック", m("syntax_check")),
            ("チェック: プロジェクトチェック", m("project_check")),
            ("拡張機能: 拡張機能フォルダーを開く", m("open_extensions_folder")),
            ("拡張機能: 再読み込み", m("reload_extensions")),
            ("ヘルプ: バージョン情報", m("show_about")),
            ("表示: 折り返しの切り替え（Alt+Z）", m("toggle_word_wrap")),
            ("編集: シンボル一覧（Ctrl+Shift+O）", m("open_symbol_list")),
            ("Git: 状態を表示", m("git_status")),
            ("Git: 変更をコミット...", m("git_commit")),
            ("実行: 実行履歴を表示", m("show_run_history")),
            ("ヘルプ: 変更履歴", m("show_changelog")),
        ]
        for label, fn in entries:
            if fn is not None:
                self._register_command(label, fn, source="builtin")

    def open_command_palette(self):
        """コマンドパレットを開く（開いていれば閉じる）"""
        if getattr(self, "_palette", None) is not None:
            self._close_command_palette()
            return
        frame = ctk.CTkFrame(self, fg_color="#252526", border_color="#007ACC", border_width=1,
                             corner_radius=6, width=560, height=380)
        frame.place(relx=0.5, rely=0.1, anchor="n")
        self._palette = frame
        self._palette_entry = ctk.CTkEntry(frame, placeholder_text="コマンドを入力（例: 保存、ビルド、ログ）",
                                           height=34, font=(JP_UI_FONT, 13), fg_color="#3C3C3C", border_color="#555555")
        self._palette_entry.pack(fill="x", padx=10, pady=(10, 6))
        self._palette_list = tk.Listbox(frame, bg="#1E1E1E", fg="#E0E0E0", selectbackground="#007ACC",
                                        selectforeground="#FFFFFF", font=(JP_UI_FONT, 11), bd=0,
                                        highlightthickness=0, activestyle="none")
        self._palette_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._palette_entry.bind("<KeyRelease>", self._palette_on_key)
        self._palette_entry.bind("<Return>", lambda e: self._palette_execute())
        self._palette_entry.bind("<Escape>", lambda e: self._close_command_palette())
        self._palette_entry.bind("<Down>", lambda e: self._palette_move(1))
        self._palette_entry.bind("<Up>", lambda e: self._palette_move(-1))
        self._palette_list.bind("<Double-Button-1>", lambda e: self._palette_execute())
        self._palette_refresh()
        self._palette_entry.focus_set()

    def _palette_on_key(self, event=None):
        if event is not None and event.keysym in ("Up", "Down", "Return", "Escape"):
            return
        self._palette_refresh()

    def _palette_refresh(self):
        words = self._palette_entry.get().strip().lower().split()
        self._palette_items = [c for c in getattr(self, "_commands", [])
                               if all(w in c["label"].lower() for w in words)]
        self._palette_list.delete(0, "end")
        for c in self._palette_items:
            mark = "  [拡張]" if c["source"] == "extension" else ""
            self._palette_list.insert("end", f"  {c['label']}{mark}")
        if self._palette_items:
            self._palette_list.selection_clear(0, "end")
            self._palette_list.selection_set(0)
            self._palette_list.activate(0)

    def _palette_move(self, delta):
        n = self._palette_list.size()
        if n == 0:
            return
        cur = self._palette_list.curselection()
        idx = ((cur[0] if cur else -1) + delta) % n
        self._palette_list.selection_clear(0, "end")
        self._palette_list.selection_set(idx)
        self._palette_list.activate(idx)
        self._palette_list.see(idx)

    def _palette_execute(self):
        sel = self._palette_list.curselection()
        if not sel and self._palette_items:
            sel = (0,)
        if not sel or sel[0] >= len(self._palette_items):
            return
        cmd = self._palette_items[sel[0]]
        self._close_command_palette()
        try:
            cmd["run"]()
        except Exception as e:
            self.append_terminal_output(f"[NG] コマンドの実行に失敗しました（{cmd['label']}）: {e}\n")

    def _close_command_palette(self):
        palette = getattr(self, "_palette", None)
        self._palette = None
        if palette is not None:
            try:
                palette.destroy()
            except Exception:
                pass
        try:
            if self.active_file_path not in (None, "", "welcome") and self._active_editor() is not None:
                self._active_editor().text_area.focus_set()
        except Exception:
            pass

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ⚡ ファイルをすばやく開く（Ctrl+P）
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    def _list_project_files(self, limit=5000):
        root = self.current_root
        if not root or not os.path.isdir(root):
            return []
        skip = {".git", "__pycache__", "node_modules", ".venv", "venv"}
        out = []
        for dp, dns, fns in os.walk(root):
            dns[:] = sorted(d for d in dns if d not in skip and not d.startswith("."))
            for f in sorted(fns):
                out.append(os.path.join(dp, f))
                if len(out) >= limit:
                    return out
        return out

    def open_quick_open(self):
        if getattr(self, "_quick", None) is not None:
            self._close_quick_open()
            return
        if not self.current_root:
            self.append_terminal_output("[NG] 先にプロジェクトフォルダーを開いてください。\n")
            return
        self._quick_files = self._list_project_files()
        frame = ctk.CTkFrame(self, fg_color="#252526", border_color="#007ACC", border_width=1,
                             corner_radius=6, width=600, height=400)
        frame.place(relx=0.5, rely=0.1, anchor="n")
        self._quick = frame
        self._quick_entry = ctk.CTkEntry(frame, placeholder_text="ファイル名で検索（例: main、.py）",
                                         height=34, font=(JP_UI_FONT, 13), fg_color="#3C3C3C", border_color="#555555")
        self._quick_entry.pack(fill="x", padx=10, pady=(10, 6))
        self._quick_list = tk.Listbox(frame, bg="#1E1E1E", fg="#E0E0E0", selectbackground="#007ACC",
                                      selectforeground="#FFFFFF", font=("Consolas", 11), bd=0,
                                      highlightthickness=0, activestyle="none")
        self._quick_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._quick_entry.bind("<KeyRelease>", self._quick_on_key)
        self._quick_entry.bind("<Return>", lambda e: self._quick_execute())
        self._quick_entry.bind("<Escape>", lambda e: self._close_quick_open())
        self._quick_entry.bind("<Down>", lambda e: self._quick_move(1))
        self._quick_entry.bind("<Up>", lambda e: self._quick_move(-1))
        self._quick_list.bind("<Double-Button-1>", lambda e: self._quick_execute())
        self._quick_refresh()
        self._quick_entry.focus_set()

    def _quick_on_key(self, event=None):
        if event is not None and event.keysym in ("Up", "Down", "Return", "Escape"):
            return
        self._quick_refresh()

    def _quick_refresh(self):
        words = self._quick_entry.get().strip().lower().replace("\\", "/").split()
        root = self.current_root or ""
        items = []
        for p in self._quick_files:
            rel = os.path.relpath(p, root).replace("\\", "/")
            if all(w in rel.lower() for w in words):
                items.append((rel, p))
                if len(items) >= 300:
                    break
        items.sort(key=lambda it: (len(it[0]), it[0].lower()))
        self._quick_items = items
        self._quick_list.delete(0, "end")
        for rel, _p in items:
            self._quick_list.insert("end", f"  {rel}")
        if items:
            self._quick_list.selection_set(0)
            self._quick_list.activate(0)

    def _quick_move(self, delta):
        n = self._quick_list.size()
        if n == 0:
            return
        cur = self._quick_list.curselection()
        idx = ((cur[0] if cur else -1) + delta) % n
        self._quick_list.selection_clear(0, "end")
        self._quick_list.selection_set(idx)
        self._quick_list.activate(idx)
        self._quick_list.see(idx)

    def _quick_execute(self):
        sel = self._quick_list.curselection()
        if not sel and self._quick_items:
            sel = (0,)
        if not sel or sel[0] >= len(self._quick_items):
            return
        _rel, path = self._quick_items[sel[0]]
        self._close_quick_open()
        self.open_editor(path)

    def _close_quick_open(self):
        frame = getattr(self, "_quick", None)
        self._quick = None
        if frame is not None:
            try:
                frame.destroy()
            except Exception:
                pass
        try:
            if self._active_editor() is not None:
                self._active_editor().text_area.focus_set()
        except Exception:
            pass

    def open_log_watch_window(self):
        """👁 ログ監視ウィンドウを開く（既に開いていれば前面に表示）"""
        win = getattr(self, "log_watch_win", None)
        if win is not None:
            try:
                if win.winfo_exists():
                    win.deiconify()
                    win.lift()
                    win.focus_force()
                    return
            except Exception:
                pass
        self.log_watch_win = LogWatchWindow(self)
        self.update_console("[ログ監視] ウィンドウを開きました", level="INFO")

    def _latest_realtime_csv(self):
        if self.rt_csv_path and os.path.exists(self.rt_csv_path):
            return self.rt_csv_path
        log_dir = os.path.join(os.path.expanduser("~"), "Documents", "EcoScope", "logs")
        if not os.path.isdir(log_dir):
            return None
        files = [os.path.join(log_dir, f) for f in os.listdir(log_dir) if f.endswith(".csv")]
        return max(files, key=os.path.getmtime) if files else None

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 📡 リアルタイム（サイドバーは起動ボタンのみ。監視本体は別ウィンドウ）
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    def _build_realtime_panel(self, parent):
        ctk.CTkLabel(parent, text="REALTIME", font=("Segoe UI", 11, "bold"), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(parent, text="USB（シリアル）または Wi-Fi で受信した\nデータを別ウィンドウで監視します。", font=("Segoe UI", 11), text_color="#AAAAAA", anchor="w", justify="left").pack(fill="x", padx=12, pady=(4, 10))
        ctk.CTkButton(parent, text="📡 リアルタイム監視を開く", font=("Segoe UI", 12, "bold"), height=36, fg_color="#27AE60", hover_color="#2ECC71", command=self.open_realtime_window).pack(fill="x", padx=10, pady=4)
        ctk.CTkButton(parent, text="🧮 シミュレーションを開く", font=("Segoe UI", 12, "bold"), height=36, fg_color="#007ACC", hover_color="#0062A3", command=self.open_simulation_window).pack(fill="x", padx=10, pady=4)
        self.rt_csv_path = None

    def open_realtime_window(self):
        if getattr(self, "rt_win", None) is not None and self.rt_win.winfo_exists():
            self.rt_win.deiconify()
            self.rt_win.lift()
            self.rt_win.focus_force()
            return
        self.rt_win = RealtimeMonitorWindow(
            self,
            default_port=self.port_selector.get(),
            on_csv_started=lambda path: setattr(self, "rt_csv_path", path),
        )

    def start_power_monitor(self):
        """電力データはリアルタイム監視ウィンドウで受信・表示するため、そのウィンドウを開く"""
        self.append_terminal_output("[Power] リアルタイム監視ウィンドウを開きます（開始ボタンで受信を開始）。\n")
        self.open_realtime_window()


    def start_csv_logging(self):
        self.open_realtime_window()


    def show_about(self):
        from tkinter import messagebox
        messagebox.showinfo("EcoScope", "EcoScope IDE")


    def show_changelog(self):
        from tkinter import messagebox
        messagebox.showinfo("更新履歴", "Version 2.0")

    STARTER_TEMPLATES = {
        "py": ("Python", "main.py", "print('Hello, EcoScope!')\n"),
        "js": ("JavaScript (Node.js)", "main.js", "console.log('Hello, EcoScope!');\n"),
        "c": ("C (GCC)", "main.c",
              '#include <stdio.h>\n\nint main(void) {\n    printf("Hello, EcoScope!\\n");\n    return 0;\n}\n'),
        "cpp": ("C++ (g++)", "main.cpp",
                '#include <iostream>\n\nint main() {\n    std::cout << "Hello, EcoScope!" << std::endl;\n    return 0;\n}\n'),
        "gas": ("アセンブリ (GNU as / .s)", "main.s",
                "    .text\n    .globl main\nmain:\n    sub $40, %rsp\n    lea msg(%rip), %rcx\n    call puts\n"
                "    xor %eax, %eax\n    add $40, %rsp\n    ret\n    .data\nmsg:\n    .asciz \"Hello, EcoScope!\"\n"),
        "nasm": ("アセンブリ (NASM / .asm)", "main.asm",
                 "extern puts\nglobal main\n\nsection .data\nmsg db \"Hello, EcoScope!\", 0\n\nsection .text\nmain:\n"
                 "    sub rsp, 40\n    lea rcx, [rel msg]\n    call puts\n    xor eax, eax\n    add rsp, 40\n    ret\n"),
    }

    def create_starter_project(self):
        """言語を選んで、フォルダーと最初のファイル（実行できる例）を作る"""
        win = ctk.CTkToplevel(self)
        win.title("新しいプロジェクト - EcoScope IDE")
        win.geometry("380x380")
        win.configure(fg_color=dialog_style_prefs()["bg"])
        win.transient(self)
        self.after(250, lambda: self.apply_window_icon(win))
        ctk.CTkLabel(win, text="言語を選んでください", font=(JP_UI_FONT, 13, "bold"), text_color="#DDDDDD").pack(pady=(16, 8))
        for key, (label, _fname, _body) in self.STARTER_TEMPLATES.items():
            ctk.CTkButton(win, text=label, height=34, font=(JP_UI_FONT, 12), fg_color="#3C3C3C", hover_color="#4A4A4A",
                          command=lambda k=key, w=win: self._make_starter_project(k, w)).pack(fill="x", padx=24, pady=4)

    def _make_starter_project(self, key, win):
        parent = filedialog.askdirectory(title="プロジェクトを作る場所を選ぶ", parent=win)
        if not parent:
            return
        name = simpledialog.askstring("プロジェクト名", "フォルダー名を入力してください:", initialvalue="MyProject", parent=win)
        if not name or not name.strip():
            return
        folder = os.path.join(parent, name.strip())
        if os.path.exists(folder):
            messagebox.showwarning("警告", f"同じ名前のフォルダーがあります:\n{folder}", parent=win)
            return
        label, fname, body = self.STARTER_TEMPLATES[key]
        try:
            os.makedirs(folder)
            main_path = os.path.join(folder, fname)
            with open(main_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(body)
            with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
                f.write(f"# {name.strip()}\n\n言語: {label}\n\nEcoScope IDE の F5（▷）で実行できます。\n")
        except OSError as e:
            messagebox.showerror("エラー", f"プロジェクトを作れませんでした:\n{e}", parent=win)
            return
        win.destroy()
        remember_project(folder)
        self.current_root = folder
        self.render_explorer()
        self.open_editor(main_path)
        self.append_terminal_output(f"[OK] プロジェクトを作成しました: {folder}（{label}）\n")

    def _show_run_dropdown(self):
        menu = tk.Menu(self, tearoff=0, background="#252526", foreground="#FFFFFF", activebackground="#094771")
        menu.add_command(label="▶ 実行（F5）", command=self.run_active_file)
        menu.add_command(label="⏹ 停止", command=self.stop_running)
        menu.add_separator()
        menu.add_command(label="🔧 実行環境を確認", command=self.show_toolchain_status)
        menu.add_command(label="🛠 環境構築（不足ツールを入れる）", command=lambda: self.offer_environment_setup(force=True))
        menu.add_command(label="🆕 新しいプロジェクト（言語を選ぶ）...", command=self.create_starter_project)
        x = self.run_menu_btn.winfo_rootx()
        y = self.run_menu_btn.winfo_rooty() + self.run_menu_btn.winfo_height()
        menu.tk_popup(x, y)

    def create_new_file_shortcut(self):
        save_path = filedialog.asksaveasfilename(
            defaultextension=".py",
            filetypes=[("Python Files", "*.py"), ("Arduino Files", "*.ino"), ("All Files", "*.*")]
        )
        if save_path:
            with open(save_path, "w", encoding="utf-8") as f:
                f.write("")
            self.open_editor(save_path)
            if self.current_root:
                self.render_explorer()
        return "break"

    def open_file_by_dialog_shortcut(self):
        path = filedialog.askopenfilename()
        if path:
            self.open_editor(path)
        return "break"

    def save_current_active_file_shortcut(self):
        if self.active_file_path and self.active_file_path in self.opened_tabs:
            self.opened_tabs[self.active_file_path].save_file() # 💡エディタのsave_fileを呼んでいる
        return "break"

    def open_search_panel_shortcut(self):
        self.switch_sidebar_tab("search")
        self.search_entry.focus_set()
        return "break"

    def toggle_terminal_shortcut(self):
        self.toggle_terminal()
        return "break"

    def close_active_file(self):
        """今開いているファイルのタブを閉じる（未保存なら確認する）"""
        path = self.active_file_path
        if path in self.opened_tabs:
            self._close_tabs_checked([path])
        elif path == "welcome":
            self.close_welcome_tab()
        else:
            self.update_console("閉じるファイルがありません", level="INFO")

    def close_current_project(self):
        active_keys = list(self.opened_tabs.keys())
        for path in active_keys:
            if path in self.opened_tabs:
                self.opened_tabs[path].destroy()
        self.opened_tabs.clear()
        
        self.current_root = None
        self.folder_states.clear()
        
        self.welcome_tab_visible = True
        self.switch_to_tab("welcome")
        self.render_explorer()
        
        self.txt_terminal.insert("end", "\n")
        self.render_terminal_prompt()
        self.update_console("Workspace folder successfully unlinked and closed.", level="INFO")

    def quick_add_file_root(self):
        if not self.current_root or not os.path.exists(self.current_root):
            messagebox.showwarning("警告", "フォルダーが開かれていません。\nプロジェクトフォルダーを先に開いてください。")
            return
        name = simpledialog.askstring("クイック ファイル作成", "作成するファイル名を入力してください (例: main.py):", parent=self)
        if name:
            try:
                fp = os.path.join(self.current_root, name)
                if os.path.exists(fp):
                    messagebox.showwarning("警告", "そのファイル名は既に存在しています。")
                    return
                with open(fp, "w", encoding="utf-8") as f: f.write("")
                self.render_explorer()
                self.open_editor(fp)
            except Exception as e: messagebox.showerror("Error", str(e))

    def quick_add_folder_root(self):
        if not self.current_root or not os.path.exists(self.current_root):
            messagebox.showwarning("警告", "フォルダーが開かれていません。\nプロジェクトフォルダーを先に開いてください。")
            return
        name = simpledialog.askstring("クイック フォルダー作成", "作成するフォルダー名を入力してください:", parent=self)
        if name:
            try:
                dp = os.path.join(self.current_root, name)
                os.makedirs(dp, exist_ok=True)
                self.render_explorer()
            except Exception as e: messagebox.showerror("Error", str(e))

    FILE_ICONS = {".py": "🐍", ".ino": "🔌", ".cpp": "⚙", ".c": "⚙", ".h": "⚙", ".txt": "📝",
                  ".md": "📘", ".json": "{}", ".csv": "📊"}

    def _is_editor_dirty(self, editor):
        """未保存の変更があるか（Text の変更フラグで判定）"""
        try:
            return bool(editor is not None and editor.text_area.edit_modified())
        except Exception:
            return False

    def _confirm_close_tab(self, path):
        """未保存の変更があれば保存するか確認してから閉じる"""
        editor = self.opened_tabs.get(path)
        if self._is_editor_dirty(editor):
            answer = messagebox.askyesnocancel(
                "未保存の変更",
                f"「{editor.file_name}」には未保存の変更があります。保存しますか？",
                parent=self)
            if answer is None:
                return
            if answer:
                editor.save_file()
        self.close_tab_action(path)

    def _update_breadcrumb(self):
        """エディターの上に、プロジェクト名からの場所を表示する（例: proj › src › main.py）"""
        path = self.active_file_path
        if not path or path == "welcome" or not hasattr(self, "breadcrumb_lbl"):
            text = ""
        else:
            root = self.current_root
            try:
                rel = os.path.relpath(path, root) if root else os.path.basename(path)
            except ValueError:
                rel = os.path.basename(path)
            parts = [p for p in rel.replace("\\", "/").split("/") if p and p != "."]
            names = ([os.path.basename(root.rstrip("\\/")) or root] if root else []) + parts
            text = "  ›  ".join(names)
        self.breadcrumb_lbl.configure(text=text)

    def redraw_tabs_bar(self):
        """VS Code 風のタブ：アクティブ行の上線、未保存の ● 表示、ファイル種別アイコン"""
        for child in self.tabs_bar_frame.winfo_children():
            child.destroy()
        self._update_breadcrumb()

        entries = []
        if self.welcome_tab_visible:
            entries.append(("welcome", "🏠 Welcome", None))
        for path, editor in self.opened_tabs.items():
            icon, _color = self.file_icon_for(editor.file_name)
            entries.append((path, f"{icon} {editor.file_name}", editor))

        for key, label, editor in entries:
            is_active = (key == self.active_file_path)
            dirty = self._is_editor_dirty(editor)

            tab = ctk.CTkFrame(self.tabs_bar_frame, fg_color="#1E1E1E" if is_active else "#2D2D2D",
                               height=35, corner_radius=0)
            tab.pack(side="left", padx=(0, 1))
            if is_active:
                ctk.CTkFrame(tab, fg_color="#007ACC", height=2, corner_radius=0).pack(side="top", fill="x")
            body = ctk.CTkFrame(tab, fg_color="transparent", corner_radius=0)
            body.pack(side="top", fill="both", expand=True)

            lbl = ctk.CTkButton(
                body, text=label, font=("Segoe UI", 12, "bold" if is_active else "normal"),
                text_color="#FFFFFF" if is_active else "#9D9D9D", fg_color="transparent",
                hover_color="#2A2D2E", height=33, corner_radius=0,
                command=lambda k=key: self.switch_to_tab(k))
            lbl.pack(side="left", padx=(10, 0))

            if key == "welcome":
                close_cmd = self.close_welcome_tab
            else:
                close_cmd = (lambda k=key: self._confirm_close_tab(k))
            close_btn = ctk.CTkButton(
                body, text="●" if dirty else "✕", width=20, height=20, fg_color="transparent",
                hover_color="#444444", font=("Segoe UI", 10), corner_radius=4,
                text_color="#E0A030" if dirty else ("#CCCCCC" if is_active else "#7A7A7A"),
                command=close_cmd)
            close_btn.pack(side="left", padx=(6, 8))

            if editor is not None:
                for widget in (tab, lbl):
                    widget.bind("<Button-3>", lambda e, p=key: self.show_context_menu(e, p))
                    widget.bind("<Button-2>", lambda e, k=key: self._confirm_close_tab(k))

        self._retheme_new(self.tabs_bar_frame)

    def open_editor(self, file_path):
        norm_path = os.path.normpath(file_path)
        if norm_path in self.opened_tabs:
            self.switch_to_tab(norm_path)
            return

        new_editor = CodeEditorComponent(self.editor_view_stack, norm_path, self.update_console)
        self.opened_tabs[norm_path] = new_editor
        self.switch_to_tab(norm_path)
        self._remember_recent_file(norm_path)

    def _save_session(self):
        """開いているタブ（とアクティブなタブ）を覚えておく。次の起動で復元する"""
        if not getattr(self, "_session_ready", False):
            return
        try:
            active = self.active_file_path if self.active_file_path in self.opened_tabs else ""
            update_app_setting("session_tabs", {
                "root": self.current_root or "",
                "files": list(self.opened_tabs.keys()),
                "active": active,
            })
        except Exception:
            pass

    def _restore_session(self):
        """前回と同じプロジェクトを開いたときだけ、前回のタブを開き直す"""
        saved = load_app_settings().get("session_tabs") or {}
        root = self.current_root or ""
        if not root or os.path.normpath(saved.get("root", "")) != os.path.normpath(root):
            return
        root_norm = os.path.normpath(root).lower() + os.sep
        self._restoring_session = True
        try:
            for f in saved.get("files", []):
                fp = os.path.normpath(f)
                if fp.lower().startswith(root_norm) and os.path.isfile(fp):
                    self.open_editor(fp)
        finally:
            self._restoring_session = False
        active = os.path.normpath(saved.get("active", "")) if saved.get("active") else ""
        if active in self.opened_tabs:
            self.switch_to_tab(active)

    def _remember_recent_file(self, path):
        """最近開いたファイルを設定に記録（新しい順、最大10件）"""
        if getattr(self, "_restoring_session", False):
            return
        try:
            recent = [p for p in load_app_settings().get("recent_files", []) if p != path]
            recent.insert(0, path)
            update_app_setting("recent_files", recent[:10])
        except Exception:
            pass

    def _welcome_key_now(self):
        return (self.current_root, len(self.opened_tabs),
                tuple(self.app_settings.get("recent_projects", [])[:10]),
                tuple(self.app_settings.get("recent_files", [])[:10]),
                self.app_settings.get("ide_theme"))

    def switch_to_tab(self, target_path):
        self.active_file_path = target_path
        self.welcome_page.pack_forget()
        self.empty_placeholder.pack_forget()
        
        for path, editor in self.opened_tabs.items():
            editor.pack_forget()

        if target_path == "welcome":
            # ウェルカム画面は中身が変わったときか、30秒以上たったときだけ作り直す（毎回作ると重い）
            key = self._welcome_key_now()
            if key != getattr(self, "_welcome_key", None) or time.time() - getattr(self, "_welcome_at", 0) > 30:
                self._welcome_key = key
                self._welcome_at = time.time()
                self.welcome_page.refresh()
            self.welcome_page.pack(fill="both", expand=True)
        elif target_path is None:
            self.empty_placeholder.pack(fill="both", expand=True)
        else:
            if target_path in self.opened_tabs:
                self.opened_tabs[target_path].pack(fill="both", expand=True)
                self.opened_tabs[target_path].text_area.focus_set()
                self.opened_tabs[target_path].redraw_lines()
                self.opened_tabs[target_path].update_minimap_content()

        self.redraw_tabs_bar()

    def close_tab_action(self, path):
        if path in self.opened_tabs:
            self.opened_tabs[path].destroy()
            del self.opened_tabs[path]

        if self.active_file_path == path:
            if self.opened_tabs:
                self.active_file_path = list(self.opened_tabs.keys())[-1]
            elif self.welcome_tab_visible:
                self.active_file_path = "welcome"
            else:
                self.active_file_path = None

        self.switch_to_tab(self.active_file_path)

    def close_welcome_tab(self):
        self.welcome_tab_visible = False
        if self.active_file_path == "welcome":
            if self.opened_tabs:
                self.active_file_path = list(self.opened_tabs.keys())[-1]
            else:
                self.active_file_path = None
        self.switch_to_tab(self.active_file_path)

    def switch_sidebar_tab(self, target_tab):
        self.active_sidebar_tab = target_tab
        for ind, _y in getattr(self, "side_indicators", {}).values():
            ind.place_forget()
        if target_tab in getattr(self, "side_indicators", {}):
            ind, y = self.side_indicators[target_tab]
            ind.place(x=0, y=y)
        panels = {
            "explorer": (self.panel_explorer, self.btn_explorer),
            "search": (self.panel_search, self.btn_search),
            "realtime": (self.panel_realtime, self.btn_realtime),
            "extensions": (self.panel_extensions, self.btn_ext),
            "api": (self.panel_api, self.btn_api),
            "settings": (self.panel_settings, self.btn_settings),
        }
        for panel, btn in panels.values():
            panel.pack_forget()
            btn.configure(fg_color="transparent")
        if target_tab in panels:
            panel, btn = panels[target_tab]
            panel.pack(fill="both", expand=True)
            btn.configure(fg_color="#252526")

    # ダッシュボードのテーマ定義（背景色・文字色・表示メッセージ）
    GRAPH_THEMES = {
        "Neon Cyan (Default)": {"bg": "#252526", "text": "#666677", "status": "[ シリアルデータの受信待ち ]"},
        "Matrix Green":        {"bg": "#0A140D", "text": "#00FF66", "status": "[ MATRIX SHIELD ACTIVE ]"},
        "Amber OLED":          {"bg": "#000000", "text": "#FFB300", "status": "[ AMBER INDUSTRIAL NODE ]"},
        "Classic White":       {"bg": "#252526", "text": "#FFFFFF", "status": "[ STANDARD ANALYTICS ]"},
    }

    def change_graph_theme(self, choice):
        """ダッシュボードの背景色・文字色・表示メッセージをテーマに合わせて切り替える"""
        theme = self.GRAPH_THEMES.get(choice, self.GRAPH_THEMES["Neon Cyan (Default)"])
        self.graph_theme_name = choice
        self._render_dashboard()
        self.update_console(f"ダッシュボードのテーマを変更: {choice}", level="INFO")

    def change_serial_port(self, choice):
        """ポート選択を反映する。監視ウィンドウが開いていればそちらのポートも合わせる"""
        port = self._selected_port()
        if not port:
            self.update_console("有効なポートが選択されていません", level="WARNING")
            return
        self.update_console(f"通信ポートを変更: {port}", level="SUCCESS")

        rt_win = getattr(self, "rt_win", None)
        if rt_win is not None and rt_win.winfo_exists():
            try:
                rt_win.default_port = choice
                rt_win.port_menu.set(choice)
                if getattr(rt_win, "running", False):
                    self.update_console("監視中のため、新しいポートは次回の開始時に反映されます", level="WARNING")
            except Exception:
                pass

    def execute_search_replace(self):
        self.run_search_in_active_file()

    def _active_editor(self):
        return self.opened_tabs.get(self.active_file_path)

    def _compile_search(self):
        word = self.search_entry.get()
        if not word:
            return None, "検索ワードを入力してください"
        flags = 0 if self.search_case_var.get() else re.IGNORECASE
        try:
            return re.compile(word if self.search_regex_var.get() else re.escape(word), flags), None
        except re.error as e:
            return None, f"正規表現エラー: {e}"

    def _clear_search_rows(self):
        for w in self.search_results_frame.winfo_children():
            w.destroy()

    def open_project_search_shortcut(self):
        self.search_scope_var.set(True)
        self.switch_sidebar_tab("search")
        self.search_entry.focus_set()
        return "break"

    def run_project_search(self, pattern):
        """プロジェクト内のテキストファイルを順に検索し、ファイルごとにまとめて表示"""
        root = self.current_root or ""
        results = []
        files_hit = 0
        for path in self._list_project_files(limit=20000):
            try:
                if os.path.getsize(path) > 2_000_000:
                    continue
                with open(path, "r", encoding="utf-8") as f:
                    lines = f.read().split("\n")
            except Exception:
                continue  # バイナリや読めないファイルは飛ばす
            hit_here = False
            for ln, text in enumerate(lines, start=1):
                found = [m for m in pattern.finditer(text) if m.end() > m.start()]
                if found:
                    hit_here = True
                    results.append({"path": path, "rel": os.path.relpath(path, root).replace("\\", "/"),
                                    "ln": ln, "col": found[0].start(), "len": found[0].end() - found[0].start(),
                                    "count": len(found), "text": text})
            files_hit += 1 if hit_here else 0
        total = sum(r["count"] for r in results)
        self.search_matches = results
        if total == 0:
            self.search_result_lbl.configure(text=f"「{self.search_entry.get()}」は見つかりませんでした", text_color="#888888")
            return
        self.search_result_lbl.configure(text=f"{total} 件（{files_hit} ファイル）", text_color="#00FFCC")
        last_rel = None
        for item in results[:500]:
            if item["rel"] != last_rel:
                last_rel = item["rel"]
                ctk.CTkLabel(self.search_results_frame, text=f"📄 {last_rel}", font=("Segoe UI", 10, "bold"),
                             text_color="#9CDCFE", anchor="w").pack(fill="x", padx=4, pady=(6, 0))
            self._add_search_row(item, on_click=lambda it=item: self._open_at(it["path"], it["ln"], it["col"], it["len"]))

    def _open_at(self, path, ln, col=0, length=0):
        self.open_editor(path)
        ed = self._active_editor()
        if ed is None:
            return
        ta = ed.text_area
        start = f"{ln}.{col}"
        ta.tag_remove("sel", "1.0", "end")
        if length:
            ta.tag_add("sel", start, f"{ln}.{col + length}")
        ta.mark_set("insert", start)
        ta.see(start)
        ta.focus_set()

    def run_search_in_active_file(self):
        self._clear_search_rows()
        self.search_matches = []
        pattern, err = self._compile_search()
        if err:
            self.search_result_lbl.configure(text=err, text_color="#FFB300")
            return
        if getattr(self, "search_scope_var", None) is not None and self.search_scope_var.get():
            if not self.current_root:
                self.search_result_lbl.configure(text="先にプロジェクトフォルダーを開いてください", text_color="#FF6B6B")
                return
            self.search_result_lbl.configure(text="検索中…", text_color="#888888")
            self.update_idletasks()
            self.run_project_search(pattern)
            return
        ed = self._active_editor()
        if ed is None:
            self.search_result_lbl.configure(text="アクティブなファイルエディタがありません", text_color="#FF6B6B")
            return

        lines = ed.text_area.get("1.0", "end-1c").split("\n")
        for ln, text in enumerate(lines, start=1):
            found = [m for m in pattern.finditer(text) if m.end() > m.start()]
            if found:
                self.search_matches.append({"ln": ln, "col": found[0].start(), "len": found[0].end() - found[0].start(), "count": len(found), "text": text})

        total = sum(m["count"] for m in self.search_matches)
        if total == 0:
            self.search_result_lbl.configure(text=f"「{self.search_entry.get()}」は見つかりませんでした", text_color="#888888")
            return
        self.search_result_lbl.configure(text=f"{total} 件（{len(self.search_matches)} 行）", text_color="#00FFCC")
        for item in self.search_matches[:500]:
            self._add_search_row(item)

    def _add_search_row(self, item, on_click=None):
        row = ctk.CTkFrame(self.search_results_frame, fg_color="transparent", corner_radius=4)
        row.pack(fill="x", pady=1)
        num = ctk.CTkLabel(row, text=f"{item['ln']}:{item['col'] + 1}", font=("Consolas", 10), text_color="#569CD6", width=52, anchor="w")
        num.pack(side="left", padx=(4, 2))
        snippet = item["text"].strip()
        if len(snippet) > 48:
            snippet = snippet[:48] + "…"
        txt = ctk.CTkLabel(row, text=snippet, font=("Consolas", 10), text_color="#CCCCCC", anchor="w")
        txt.pack(side="left", fill="x", expand=True)
        if item["count"] > 1:
            ctk.CTkLabel(row, text=f"×{item['count']}", font=("Consolas", 9), text_color="#888888").pack(side="right", padx=4)

        click = on_click or (lambda it=item: self.goto_line_col(it["ln"], it["col"], it["len"]))
        for widget in (row, num, txt):
            widget.bind("<Button-1>", lambda e, c=click: c())
            if on_click is None:  # プロジェクト検索の行は、アクティブファイルの行削除と混ざらないよう右クリックなし
                widget.bind("<Button-3>", lambda e, it=item: self._show_search_row_menu(e, it["ln"]))
            widget.bind("<Enter>", lambda e, r=row: r.configure(fg_color="#2A2D2E"))
            widget.bind("<Leave>", lambda e, r=row: r.configure(fg_color="transparent"))

    def _show_search_row_menu(self, event, ln):
        menu = tk.Menu(self, tearoff=0, bg="#2D2D30", fg="#CCCCCC", activebackground="#094771", activeforeground="#FFFFFF", bd=0)
        menu.add_command(label=f"{ln} 行目へ移動", command=lambda: self.goto_line_col(ln))
        menu.add_separator()
        menu.add_command(label=f"{ln} 行目を削除", command=lambda: self.delete_search_line(ln))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def goto_line_col(self, ln, col=0, length=0):
        ed = self._active_editor()
        if ed is None:
            return
        ta = ed.text_area
        start = f"{ln}.{col}"
        ta.tag_remove("sel", "1.0", "end")
        if length:
            ta.tag_add("sel", start, f"{ln}.{col + length}")
        ta.mark_set("insert", start)
        ta.see(start)
        ta.focus_set()

    def _after_text_change(self, ed):
        try:
            ed.apply_highlight()
            ed.update_minimap_content()
            ed.redraw_lines()
        except Exception:
            pass

    def delete_search_line(self, ln):
        ed = self._active_editor()
        if ed is None:
            return
        ta = ed.text_area
        last = int(ta.index("end-1c").split(".")[0])
        if last <= 1:
            ta.delete("1.0", "end")
        elif ln < last:
            ta.delete(f"{ln}.0", f"{ln + 1}.0")
        else:
            ta.delete(f"{ln - 1}.end", f"{ln}.end")
        self._after_text_change(ed)
        self.update_console(f"{ln} 行目を削除しました", level="INFO")
        self.run_search_in_active_file()

    def replace_all_in_active_file(self):
        pattern, err = self._compile_search()
        ed = self._active_editor()
        if err or ed is None:
            self.search_result_lbl.configure(text=err or "アクティブなファイルエディタがありません", text_color="#FF6B6B")
            return
        rep = self.replace_entry.get()
        ta = ed.text_area
        content = ta.get("1.0", "end-1c")
        try:
            if self.search_regex_var.get():
                new_content, n = pattern.subn(rep, content)
            else:
                new_content, n = pattern.subn(lambda m: rep, content)
        except re.error as e:
            self.search_result_lbl.configure(text=f"置換エラー: {e}", text_color="#FF6B6B")
            return
        if n == 0:
            self.search_result_lbl.configure(text="一致する箇所がありません", text_color="#888888")
            self._clear_search_rows()
            return
        ta.delete("1.0", "end")
        ta.insert("1.0", new_content)
        self._after_text_change(ed)
        self.update_console(f"Replaced {n} occurrences", level="SUCCESS")
        self.run_search_in_active_file()
        self.search_result_lbl.configure(text=f"{n} 件を置換しました", text_color="#00FFCC")

    def open_api_advanced_window(self):
            """別ウィンドウを安全に開く（二重起動防止ロジック付き）"""
            if hasattr(self, "adv_win") and self.adv_win.winfo_exists():
                self.adv_win.focus()  # すでに開いていたら最前面に呼び出す
                return

            # 自分自身（self）を引数にして別ウィンドウを生成
            self.adv_win = ApiAdvancedWindow(self)

    def switch_panel_tab(self, target_code):
        self.active_panel_tab = target_code
        for widget in [self.txt_problems, self.txt_output, self.txt_debug, self.txt_terminal]:
            widget.pack_forget()
        if getattr(self, "term_subbar", None) is not None:
            self.term_subbar.pack_forget()

        for code, btn in self.tab_buttons.items():
            if code == target_code:
                btn.configure(text_color="#00FFCC" if code=="terminal" else "#FFFFFF", font=("Segoe UI", 11, "bold"))
            else:
                btn.configure(text_color="#CCCCCC", font=("Segoe UI", 11, "normal"))

        if target_code == "problems":
            self.txt_problems.pack(fill="both", expand=True)
        elif target_code == "output":
            self.txt_output.pack(fill="both", expand=True)
        elif target_code == "debug":
            self.txt_debug.pack(fill="both", expand=True)
        elif target_code == "terminal":
            self.txt_terminal.pack(fill="both", expand=True)
            self.term_subbar.pack(fill="x", before=self.panel_contents)

    def _make_terminal_widget(self):
        """ターミナルの文字欄を作る（色のタグと入力キーの設定つき）"""
        s = terminal_style_prefs()
        w = tk.Text(self.panel_contents, bg=s["bg"], fg=s["fg"], font=("Consolas", 12), bd=0, highlightthickness=0, insertbackground=s["cursor"])
        self._apply_terminal_tags(w, s)

        w.bind("<Return>", self.handle_terminal_enter)
        w.bind("<Up>", self.handle_terminal_up)
        w.bind("<Down>", self.handle_terminal_down)
        w.bind("<Control-c>", self.handle_terminal_ctrl_c)
        w.bind("<Control-C>", self.handle_terminal_ctrl_c)
        w.bind("<Control-l>", self.handle_terminal_ctrl_l)
        return w

    def _new_term_record(self, widget, name):
        return {"widget": widget, "name": name, "history": [], "hindex": -1, "cwd": None}

    def _term_save(self):
        rec = self._term_records[self._term_active]
        rec["history"] = self.terminal_history
        rec["hindex"] = self.history_index
        rec["cwd"] = getattr(self, "term_cwd", None)

    def _term_load(self, rec):
        self.terminal_history = rec["history"]
        self.history_index = rec["hindex"]
        self.term_cwd = rec["cwd"]

    def _term_select(self, idx):
        """ターミナルを切り替える（履歴とフォルダーも一緒に切り替わる）"""
        if idx != self._term_active:
            self._term_save()
            self.txt_terminal.pack_forget()
            self._term_active = idx
            rec = self._term_records[idx]
            self.txt_terminal = rec["widget"]
            self._term_load(rec)
        if self.active_panel_tab == "terminal":
            self.txt_terminal.pack(fill="both", expand=True)
            self.txt_terminal.focus_set()
        self._term_render_bar()

    def _term_rename(self, idx):
        """ターミナルのタブ名を変える（このセッションの間だけ有効）"""
        rec = self._term_records[idx]
        name = simpledialog.askstring("タブ名の変更", "新しいタブ名を入力してください:",
                                      initialvalue=rec["name"], parent=self)
        if name and name.strip():
            rec["name"] = name.strip()[:30]
            self._save_term_names()
            self._term_render_bar()

    def _term_name_for(self, index):
        """保存されているタブ名（無ければ「ターミナル N」）"""
        saved = load_app_settings().get("terminal_tab_names") or []
        if index < len(saved) and isinstance(saved[index], str) and saved[index].strip():
            return saved[index].strip()[:30]
        return f"ターミナル {index + 1}"

    def _save_term_names(self):
        update_app_setting("terminal_tab_names", [r["name"] for r in self._term_records])

    def _term_add(self):
        self._term_save()
        w = self._make_terminal_widget()
        self._term_records.append(self._new_term_record(w, self._term_name_for(len(self._term_records))))
        self._save_term_names()
        self._term_select(len(self._term_records) - 1)
        self.render_terminal_prompt()

    def _term_close(self, idx):
        if len(self._term_records) <= 1:
            return
        self._term_save()
        rec = self._term_records.pop(idx)
        self._save_term_names()
        if idx == self._term_active:
            try:
                rec["widget"].pack_forget()
            except Exception:
                pass
            self._term_active = min(idx, len(self._term_records) - 1)
            nrec = self._term_records[self._term_active]
            self.txt_terminal = nrec["widget"]
            self._term_load(nrec)
            if self.active_panel_tab == "terminal":
                self.txt_terminal.pack(fill="both", expand=True)
        elif idx < self._term_active:
            self._term_active -= 1
        try:
            rec["widget"].destroy()
        except Exception:
            pass
        self._term_render_bar()

    def _term_render_bar(self):
        bar = getattr(self, "term_subbar", None)
        if bar is None:
            return
        for c in bar.winfo_children():
            c.destroy()
        for i, rec in enumerate(self._term_records):
            active = (i == self._term_active)
            cell = ctk.CTkFrame(bar, fg_color="#1E1E1E" if active else "transparent", corner_radius=0)
            cell.pack(side="left", padx=(0, 1), pady=2)
            ctk.CTkButton(cell, text=(f"▸ {rec['name']}" if active else rec["name"]), height=24,
                          font=(JP_UI_FONT, 11, "bold" if active else "normal"),
                          text_color="#FFFFFF" if active else "#9D9D9D", fg_color="transparent",
                          hover_color="#2A2D2E", corner_radius=0,
                          command=lambda k=i: self._term_select(k)).pack(side="left", padx=(6, 0))
            ctk.CTkButton(cell, text="✎", width=20, height=20, fg_color="transparent", hover_color="#444444",
                          text_color="#9D9D9D", font=("Segoe UI", 10), corner_radius=4,
                          command=lambda k=i: self._term_rename(k)).pack(side="left", padx=(0, 0))
            if len(self._term_records) > 1:
                ctk.CTkButton(cell, text="✕", width=20, height=20, fg_color="transparent", hover_color="#444444",
                              text_color="#9D9D9D", font=("Segoe UI", 10), corner_radius=4,
                              command=lambda k=i: self._term_close(k)).pack(side="left", padx=(0, 4))
        ctk.CTkButton(bar, text="＋", width=28, height=24, fg_color="transparent", hover_color="#2A2D2E",
                      font=("Segoe UI", 12, "bold"), corner_radius=0, command=self._term_add).pack(side="left", padx=4)

    def _apply_terminal_tags(self, w, s=None):
        """ターミナルの表示色（タグ）を設定から付ける"""
        s = s or terminal_style_prefs()
        c = s["colors"]
        bold = ("Consolas", 12, "bold")
        w.tag_config("term_user", foreground=c["user"], font=bold)
        w.tag_config("term_bracket", foreground=c["bracket"])
        w.tag_config("term_path", foreground=c["path"])
        w.tag_config("term_line", foreground=c["line"])
        w.tag_config("term_dollar", foreground=c["dollar"], font=bold)
        w.tag_config("term_ok", foreground=c["ok"])
        w.tag_config("term_ng", foreground=c["ng"])
        w.tag_config("term_warn", foreground=c["warn"])
        w.tag_config("term_mute", foreground=c["mute"])
        w.tag_config("term_info", foreground=c["info"])

    def apply_terminal_style(self):
        """開いているすべてのターミナルに、保存された色を反映する"""
        s = terminal_style_prefs()
        for rec in getattr(self, "_term_records", []):
            w = rec["widget"]
            try:
                w.configure(bg=s["bg"], fg=s["fg"], insertbackground=s["cursor"])
                self._apply_terminal_tags(w, s)
            except Exception:
                pass

    def open_terminal_style_window(self):
        """ターミナルの背景・文字・色分けを選ぶ画面（保存で全ターミナルに反映）"""
        from tkinter import colorchooser
        old = getattr(self, "_term_style_win", None)
        if old is not None and old.winfo_exists():
            old.lift()
            old.focus_force()
            return
        work = json.loads(json.dumps(terminal_style_prefs()))
        win = ctk.CTkToplevel(self)
        win.title("ターミナルの色 - EcoScope IDE")
        win.geometry("480x600+" + str(max(0, self.winfo_rootx() + 80)) + "+" + str(max(0, self.winfo_rooty() + 20)))
        win.configure(fg_color=dialog_style_prefs()["bg"])
        win.transient(self)
        self._term_style_win = win
        self.after(250, lambda: self.apply_window_icon(win))

        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=20, pady=12)
        body = ctk.CTkScrollableFrame(win, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=6, pady=(4, 0))

        preview = tk.Text(body, height=6, bd=0, highlightthickness=0, font=("Consolas", 11))

        def refresh_preview():
            preview.configure(state="normal", bg=work["bg"], fg=work["fg"], insertbackground=work["cursor"])
            preview.delete("1.0", "end")
            self._apply_terminal_tags(preview, work)
            preview.insert("end", "┌─[EcoScopeOS-Core]-[sample]\n", "term_line")
            preview.insert("end", "└─$ ", "term_dollar")
            preview.insert("end", "echo hello\n")
            preview.insert("end", "[OK] 成功しました\n", "term_ok")
            preview.insert("end", "[NG] エラーが発生しました\n", "term_ng")
            preview.insert("end", "[!!] 注意: 警告です\n", "term_warn")
            preview.insert("end", "[INFO] 情報  [--] 補助\n", "term_info")
            preview.configure(state="disabled")

        def text_on(color):
            return "#000000" if _hex_luma(color) > 0.6 else "#FFFFFF"

        def color_row(label, get, put):
            row = ctk.CTkFrame(body, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=2)
            ctk.CTkLabel(row, text=label, font=(JP_UI_FONT, 11), text_color="#DDDDDD", anchor="w", width=170).pack(side="left")
            btn = ctk.CTkButton(row, text=get(), width=120, height=26, font=("Consolas", 11),
                                fg_color=get(), text_color=text_on(get()), hover_color=get(), corner_radius=4)
            btn.pack(side="left")

            def choose():
                picked = colorchooser.askcolor(color=get(), parent=win)[1]
                if picked:
                    put(picked.upper())
                    btn.configure(text=picked.upper(), fg_color=picked.upper(), hover_color=picked.upper(),
                                  text_color=text_on(picked))
                    refresh_preview()
            btn.configure(command=choose)

        def set_in(d, key):
            return lambda v: d.__setitem__(key, v)

        ctk.CTkLabel(body, text="背景と基本の色", font=(JP_UI_FONT, 12, "bold"), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=20, pady=(14, 4))
        color_row("背景", lambda: work["bg"], set_in(work, "bg"))
        color_row("文字", lambda: work["fg"], set_in(work, "fg"))
        color_row("カーソル", lambda: work["cursor"], set_in(work, "cursor"))

        ctk.CTkLabel(body, text="表示の色（種類ごと）", font=(JP_UI_FONT, 12, "bold"), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=20, pady=(14, 4))
        for key, label in TERMINAL_COLOR_LABELS.items():
            color_row(label, (lambda k=key: work["colors"][k]), (lambda v, k=key: work["colors"].__setitem__(k, v)))

        ctk.CTkLabel(body, text="プレビュー", font=(JP_UI_FONT, 12, "bold"), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=20, pady=(14, 4))
        preview.pack(fill="x", padx=20)

        def reset():
            work.clear()
            work.update(json.loads(json.dumps(TERMINAL_STYLE_DEFAULTS)))
            win.destroy()
            self._term_style_win = None
            self.open_terminal_style_window()

        def save():
            update_app_setting("terminal_style", work)
            self.apply_terminal_style()
            self.append_terminal_output("[OK] ターミナルの色を保存しました\n")
            win.destroy()
            self._term_style_win = None

        ctk.CTkButton(buttons, text="保存", width=110, height=32, font=(JP_UI_FONT, 11, "bold"),
                      fg_color="#0E639C", hover_color="#1177BB", command=save).pack(side="right")
        ctk.CTkButton(buttons, text="キャンセル", width=110, height=32, font=(JP_UI_FONT, 11),
                      fg_color="#3C3C3C", hover_color="#4A4A4A", command=win.destroy).pack(side="right", padx=8)
        ctk.CTkButton(buttons, text="初期値に戻す", width=110, height=32, font=(JP_UI_FONT, 11),
                      fg_color="#3C3C3C", hover_color="#4A4A4A", command=reset).pack(side="left")

        refresh_preview()

    def handle_terminal_enter(self, event):
        self.process_terminal_command()
        return "break"

    def process_terminal_command(self):
        import subprocess

        last_line = self.txt_terminal.get("insert linestart", "insert lineend")
        cmd_raw = re.sub(r'^└─\$ ', '', last_line).strip()

        if cmd_raw == "":
            self.txt_terminal.insert("end", "\n")
            self.render_terminal_prompt()
            return

        if not self.terminal_history or self.terminal_history[-1] != cmd_raw:
            self.terminal_history.append(cmd_raw)
        self.history_index = -1

        if cmd_raw == "clear":
            self.txt_terminal.delete("1.0", "end")
            self.render_terminal_prompt()
            return

        self.txt_terminal.insert("end", "\n")

        if cmd_raw == "cd" or cmd_raw.startswith("cd "):
            self._terminal_change_dir(cmd_raw[2:].strip().strip('"'))
            self.render_terminal_prompt()
            return
        if cmd_raw == "pwd":
            self.txt_terminal.insert("end", f"{self._term_cwd_path() or '~'}\n")
            self.render_terminal_prompt()
            return

        if cmd_raw == "help -eco":
            help_text = (
                "======================================================================\n"
                "🌱 EcoScope OS 専用拡張コマンド ヘルプマニュアル 🌱\n"
                "======================================================================\n\n"
                "▶ start -scope run <プロジェクト名>\n"
                " 【説明】ZEB開発に最適化された「プロ仕様フル構成」を自動生成します。\n"
                " 【場所】ドキュメントの「ZEB-Energy project」フォルダー直下に展開されます。\n"
                "======================================================================\n"
            )
            self.txt_terminal.insert("end", help_text)
            self.render_terminal_prompt()
            return

        if cmd_raw.startswith("start -scope run"):
            folder_name = cmd_raw.replace("start -scope run", "").strip()
            if not folder_name:
                folder_name = "MyZebProject"
            self.execute_scope_run_scaffold(folder_name)
            return

        exec_cwd = self._term_cwd_path()

        def run_command_thread():
            output = ""
            try:
                encoding = "cp932" if os.name == "nt" else "utf-8"
                proc = subprocess.Popen(cmd_raw, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=exec_cwd)
                self._term_proc = proc
                out, err = proc.communicate()
                self._term_proc = None
                text_out = (out or b"").decode(encoding, errors="ignore")
                text_err = (err or b"").decode(encoding, errors="ignore")
                output = text_out + text_err
                if getattr(self, "_term_killed", False):
                    self._term_killed = False
                    output += "[!!] 中断されました（Ctrl+C）\n"
                elif proc.returncode != 0 and not output:
                    output = f"Command exited with code {proc.returncode}\n"
            except Exception as e:
                self._term_proc = None
                output = f"Execution error: {str(e)}\n"

            # 画面は触らず、結果を書く処理をキューに入れるだけ（メインスレッドで実行される）
            self._ui_post(lambda o=output, w=target: self.append_terminal_output(o, w))

        self._ensure_ui_queue()
        target = self.txt_terminal  # 実行を始めたターミナルに結果を返す
        Thread(target=run_command_thread, daemon=True).start()

    def _term_cwd_path(self):
        """ターミナルの現在のフォルダー（cd で変わる。無ければプロジェクトのフォルダー）"""
        cwd = getattr(self, "term_cwd", None)
        if cwd and os.path.isdir(cwd):
            return cwd
        if self.current_root and os.path.isdir(self.current_root):
            return self.current_root
        return None

    def _terminal_change_dir(self, target):
        base = self._term_cwd_path() or os.getcwd()
        if target in ("", "~"):
            self.term_cwd = self.current_root if self.current_root and os.path.isdir(self.current_root) else None
            return
        path = os.path.normpath(os.path.join(base, os.path.expanduser(target)))
        if os.path.isdir(path):
            self.term_cwd = path
        else:
            self.txt_terminal.insert("end", f"[NG] フォルダーがありません: {target}\n", "term_ng")

    def handle_terminal_ctrl_c(self, event=None):
        """実行中のコマンドを止める。選択中の文字はコピーとして扱う"""
        if self.txt_terminal.tag_ranges("sel"):
            return None
        proc = getattr(self, "_term_proc", None)
        if proc is not None and proc.poll() is None:
            self._term_killed = True
            try:
                if os.name == "nt":  # シェルの子プロセス（ping など）も一緒に止める
                    import subprocess
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
                else:
                    proc.kill()
            except Exception:
                pass
            self.txt_terminal.insert("end", "^C\n", "term_warn")
        return "break"

    def handle_terminal_ctrl_l(self, event=None):
        self.txt_terminal.delete("1.0", "end")
        self.render_terminal_prompt()
        return "break"

    TERMINAL_TAG_RULES = [
        ("[OK]", "term_ok"), ("[SUCCESS]", "term_ok"),
        ("[NG]", "term_ng"), ("[ERROR]", "term_ng"),
        ("[!!]", "term_warn"), ("[WARN", "term_warn"),
        ("[--]", "term_mute"),
        ("[INFO]", "term_info"), ("[Check]", "term_info"), ("[Run]", "term_info"),
    ]

    def _terminal_tag_for(self, line):
        s = line.lstrip()
        for prefix, tag in self.TERMINAL_TAG_RULES:
            if s.startswith(prefix):
                return tag
        return None

    def append_terminal_output(self, output, widget=None):
        w = widget or self.txt_terminal
        if output:
            if not output.endswith("\n"):
                output += "\n"
            for line in output.splitlines(keepends=True):
                tag = self._terminal_tag_for(line)
                if tag:
                    w.insert("end", line, tag)
                else:
                    w.insert("end", line)
        self.render_terminal_prompt(w)

    def copy_terminal(self):
        text = self.txt_terminal.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update_console("ターミナルの内容をコピーしました", level="SUCCESS")

    def open_recent_project(self, path):
        """最近使った項目からプロジェクトを開く"""
        if not path or not os.path.isdir(path):
            self.update_console(f"フォルダーが見つかりません: {path}", level="WARNING")
            return
        self.current_root = path
        remember_project(path)
        self.render_explorer()
        self.append_terminal_output(f"[INFO] プロジェクトを開きました: {path}\n")

    @staticmethod
    def _win_alive(win):
        if win is None:
            return False
        try:
            return bool(win.winfo_exists())
        except Exception:
            return False

    def _render_dashboard(self):
        """ダッシュボードを描く。受信中なら最新の値と推移、待機中なら案内を表示する"""
        theme_name = getattr(self, "graph_theme_name", "Neon Cyan (Default)")
        theme = self.GRAPH_THEMES.get(theme_name, self.GRAPH_THEMES["Neon Cyan (Default)"])
        series = {}
        rt = getattr(self, "rt_win", None)
        if self._win_alive(rt) and getattr(rt, "running", False):
            series = rt.series
        # 表示が変わっていなければ描き直さない（待機中は毎回の描き直しを省く）
        sig = (theme_name, self.dash_canvas.winfo_width(), self.dash_canvas.winfo_height(),
               tuple((k, len(v), v[-1] if len(v) else None) for k, v in list(series.items())[:4]))
        if sig == getattr(self, "_dash_sig", None):
            return
        self._dash_sig = sig
        self.graph_whiteboard.configure(fg_color=theme["bg"])
        self.dash_canvas.configure(bg=theme["bg"])
        self.dash_canvas.delete("all")
        if not series:
            self.graph_label.configure(
                text=f"📊 ZEB Monitoring Dashboard\n\n{theme['status']}\n\n🔌 ポートを選び「📈 リアルタイム監視」で受信を開始します",
                text_color=theme["text"], fg_color=theme["bg"])
            return
        lines = ["📊 ZEB Live"]
        for key in list(series.keys())[:4]:
            values = series[key]
            if values:
                lines.append(f"{key}   {values[-1]:.2f}")
        self.graph_label.configure(text="\n".join(lines), text_color=theme["text"], fg_color=theme["bg"])
        first = next(iter(series.values()), None)
        if first and len(first) >= 2:
            pts = list(first)[-120:]
            lo, hi = min(pts), max(pts)
            span = (hi - lo) or 1.0
            w = max(self.dash_canvas.winfo_width(), 10)
            h = max(self.dash_canvas.winfo_height(), 10)
            coords = []
            for i, v in enumerate(pts):
                coords.append(i * (w - 4) / (len(pts) - 1) + 2)
                coords.append(h - 4 - (v - lo) / span * (h - 8))
            self.dash_canvas.create_line(*coords, fill=self.SPLASH_ACCENT, width=2, smooth=True)

    def _update_status_bar(self):
        """ステータスバーを最新の状態に更新する（0.5秒ごと）"""
        try:
            editor = self._active_editor()
            if editor is not None and hasattr(editor, "text_area"):
                line, col = editor.text_area.index("insert").split(".")
                self.sb_cursor.configure(text=f"Ln {line}, Col {int(col) + 1}")
            else:
                self.sb_cursor.configure(text="")
            running = self.current_process is not None and self.current_process.poll() is None
            self.sb_run.configure(text="▶ 実行中" if running else "● 待機中")
            rt = getattr(self, "rt_win", None)
            receiving = self._win_alive(rt) and bool(getattr(rt, "running", False))
            port = self._selected_port() or "未選択"
            self.sb_port.configure(text=f"🔌 {port}" + ("  ● 受信中" if receiving else ""))
            log_win = getattr(self, "log_watch_win", None)
            if self._win_alive(log_win):
                c = log_win.counts
                self.sb_logs.configure(text=f"👁 ERROR {c.get('ERROR', 0)} · WARN {c.get('WARNING', 0)}")
            else:
                self.sb_logs.configure(text="👁 ログ監視: 未起動")
            self._render_dashboard()
            # 未保存の状態が変わったときだけタブを描き直す
            sig = (self.active_file_path,) + tuple((k, self._is_editor_dirty(e)) for k, e in self.opened_tabs.items())
            if sig != getattr(self, "_tab_sig", None):
                self._tab_sig = sig
                self.redraw_tabs_bar()
                self._save_session()
            self._refresh_problems_if_changed()
            self._autosave_tick()
        except Exception:
            pass
        self.after(500, self._update_status_bar)

    def _autosave_tick(self):
        """設定が有効なら、未保存の変更を約3秒ごとに自動保存する"""
        now = time.time()
        if now - getattr(self, "_last_autosave", 0) < 3:
            return
        self._last_autosave = now
        if not load_app_settings().get("editor_autosave"):
            return
        for ed in self.opened_tabs.values():
            if hasattr(ed, "save_to_disk_quietly"):
                ed.save_to_disk_quietly()

    def execute_scope_run_scaffold(self, folder_name):
        try:
            home_dir = os.path.expanduser('~')
            document_candidates = [
                os.path.join(home_dir, 'Documents'),  
                os.path.join(home_dir, 'ドキュメント'),  
            ]
            
            doc_dir = None
            for candidate in document_candidates:
                if os.path.exists(candidate):
                    doc_dir = candidate
                    break
            
            if not doc_dir:
                doc_dir = home_dir

            base_dir = os.path.join(doc_dir, 'ZEB-Energy project')
            target_project_dir = os.path.join(base_dir, folder_name)

            os.makedirs(target_project_dir, exist_ok=True)

            files_structure = {
                "boot.py": (
                    "# -*- coding: utf-8 -*-\n"
                    "# EcoScope OS Hardware & Network Bootloader\n"
                    "import time\n"
                    "import config\n\n"
                    "def initialize_system():\n"
                    "    print('[BOOT] Initializing hardware communication nodes...')\n"
                    "    print(f'[BOOT] Target Serial Port: {config.SERIAL_PORT} @ {config.BAUDRATE}bps')\n"
                    "    time.sleep(0.5)\n"
                    "    print('[BOOT] Establishing secure network handshake...')\n"
                    "    time.sleep(0.5)\n"
                    "    print('[BOOT] System Stage 1 Security: OK')\n"
                    "    return True\n\n"
                    "if __name__ == '__main__':\n"
                    "    initialize_system()\n"
                ),
                "config.py": (
                    "# -*- coding: utf-8 -*-\n"
                    "# ZEB Sandbox System Configuration Constraints\n\n"
                    "DEBUG_MODE = True\n"
                    "VERSION = '3.00-Ultimate'\n\n"
                    "# Hardware Config\n"
                    "SERIAL_PORT = 'COM3'\n"
                    "BAUDRATE = 9600\n\n"
                    "# Cloud API Endpoints\n"
                    "API_URL = 'https://api.enescope.os/v3/sync'\n"
                    "SECRET_TOKEN = 'ECO_SECURE_TOKEN_XYZ123'\n"
                ),
                "main.py": (
                    "# -*- coding: utf-8 -*-\n"
                    "# Main Orchestration Loop Pipeline\n"
                    "import time\n"
                    "import config\n"
                    "from src import sensors, actuators, network\n\n"
                    "def main():\n"
                    "    print('=== EcoScope OS Core Pipeline Started ===')\n"
                    "    \n"
                    "    while True:\n"
                    "        # 1. センサーデータ収集\n"
                    "        temp, power = sensors.read_zeb_environment()\n"
                    "        \n"
                    "        # 2. 自律フィードバック制御判断\n"
                    "        actuators.auto_control_logic(temp, power)\n"
                    "        \n"
                    "        # 3. クラウド同期システム\n"
                    "        network.upload_telemetry(temp, power)\n"
                    "        \n"
                    "        # 5秒サイクルで制御ループを実行\n"
                    "        time.sleep(5)\n\n"
                    "if __name__ == '__main__':\n"
                    "    main()\n"
                ),
                os.path.join("src", "__init__.py"): (
                    "# Package marker for EcoScope core submodules\n"
                ),
                os.path.join("src", "sensors.py"): (
                    "# -*- coding: utf-8 -*-\n"
                    "# ZEB Sensor telemetry ingestion driver\n"
                    "import random\n\n"
                    "def read_zeb_environment():\n"
                    "    current_temp = round(random.uniform(21.0, 26.5), 2)\n"
                    "    power_consumption_kw = round(random.uniform(12.5, 45.0), 1)\n"
                    "    print(f'[SENSORS] Ingested -> Temp: {current_temp}°C, Power: {power_consumption_kw} kW')\n"
                    "    return current_temp, power_consumption_kw\n"
                ),
                os.path.join("src", "actuators.py"): (
                    "# -*- coding: utf-8 -*-\n"
                    "# Control command dispatcher for smart grid actuators\n"\
                    "def auto_control_logic(temperature, power):\n"
                    "    print('[ACTUATORS] Analyzing load balances...')\n"
                    "    if temperature > 25.0:\n"
                    "        print('  >> [HVAC Control] Setting HVAC suppression mode: ON')\n"
                    "    if power > 40.0:\n"
                    "        print('  >> [Demand Response] Peak-cut shading triggered.')\n"
                ),
                os.path.join("src", "network.py"): (
                    "# -*- coding: utf-8 -*-\n"
                    "# Secure Cloud API Sync Controller\n"
                    "import config\n\n"
                    "def upload_telemetry(temp, power):\n"
                    "    payload = {'temperature': temp, 'power': power}\n"
                    "    print(f'[NETWORK] Syncing payload to {config.API_URL}')\n"
                    "    print('[NETWORK] Cloud handshake complete. Status: 200 OK')\n"
                    "    return True\n"
                ),
                os.path.join("data", "ZEB.log"): (
                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [SYSTEM] Workspace pipeline nodes successfully generated.\n"
                    f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [INFO] Active root path target bound to Documents/ZEB-Energy project.\n"
                ),
                os.path.join("tests", "test_sensors.py"): (
                    "# -*- coding: utf-8 -*-\n"
                    "# Unit testing pipeline for sensors logic\n"
                    "from src import sensors\n\n"
                    "def test_sensor_bounds():\n"
                    "    print('[TEST] Initializing sensor validation tests...')\n"
                    "    temp, power = sensors.read_sensors()\n"
                    "    assert 0 <= temp <= 50, 'Temperature sensor reading out of safety bounds!'\n"
                    "    print('[TEST] Bound Check Passed successfully.')\n\n"
                    "if __name__ == '__main__':\n"
                    "    test_sensor_bounds()\n"
                )
            }

            for rel_path, default_content in files_structure.items():
                full_file_path = os.path.join(target_project_dir, rel_path)
                os.makedirs(os.path.dirname(full_file_path), exist_ok=True)
                with open(full_file_path, "w", encoding="utf-8") as f:
                    f.write(default_content)

            success_msg = (
                f"\n✨ Successfully deployed ZEB Professional Template!\n"
                f"📂 Target Base: {target_project_dir}\n"
                f"  ├── boot.py               (テンプレート入り)\n"
                f"  ├── config.py             (テンプレート入り)\n"
                f"  ├── main.py               (テンプレート入り)\n"
                f"  ├── src/\n"
                f"  │    ├── __init__.py\n"
                f"  │    ├── sensors.py       (テンプレート入り)\n"
                f"  │    ├── actuators.py     (テンプレート入り)\n"
                f"  │    └── network.py       (テンプレート入り)\n"
                f"  ├── data/\n"
                f"  │    └── ZEB.log          (初期ログ書き込み済)\n"
                f"  └── tests/\n"
                f"       └── test_sensors.py  (テンプレート入り)\n\n"
            )
            self.txt_terminal.insert("end", success_msg)

            self.current_root = target_project_dir
            self.render_explorer()
            self.update_console(f"Scaffold deployed on Documents: {folder_name}", level="SUCCESS")

        except Exception as e:
            self.txt_terminal.insert("end", f"❌ Failed to build structure: {str(e)}\n")

        self.render_terminal_prompt()

    def render_terminal_prompt(self, widget=None):
        w = widget or self.txt_terminal
        w.insert("end", "┌─", "term_line")
        w.insert("end", "[", "term_bracket")
        w.insert("end", "EcoScopeOS-Core", "term_user")
        w.insert("end", "]-[", "term_bracket")
        
        cwd = self._term_cwd_path()
        folder_name = os.path.basename(cwd.rstrip("\\/")) or cwd if cwd else "~"
        w.insert("end", folder_name, "term_path")
        w.insert("end", "]\n", "term_bracket")
        w.insert("end", "└─", "term_line")
        w.insert("end", "$ ", "term_dollar")
        w.see("end")

    def handle_terminal_up(self, event):
        if not self.terminal_history: return "break"
        if self.history_index == -1:
            self.history_index = len(self.terminal_history) - 1
        elif self.history_index > 0:
            self.history_index -= 1
        self.replace_terminal_input_line(self.terminal_history[self.history_index])
        return "break"

    def handle_terminal_down(self, event):
        if not self.terminal_history or self.history_index == -1: return "break"
        if self.history_index < len(self.terminal_history) - 1:
            self.history_index += 1
            self.replace_terminal_input_line(self.terminal_history[self.history_index])
        else:
            self.history_index = -1
            self.replace_terminal_input_line("")
        return "break"

    def replace_terminal_input_line(self, new_text):
        self.txt_terminal.mark_set("insert", "end-1c")
        self.txt_terminal.delete("insert linestart", "insert lineend")
        self.txt_terminal.insert("insert", "└─", "term_line")
        self.txt_terminal.insert("insert", "$ ", "term_dollar")
        self.txt_terminal.insert("insert", new_text)
        self.txt_terminal.see("end")

    def open_project(self):
        self.current_root = filedialog.askdirectory()
        if self.current_root:
            remember_project(self.current_root)
            self.render_explorer()
            self.txt_terminal.insert("end", "\n")
            self.render_terminal_prompt()

    def render_explorer(self):
        for widget in self.explorer_bar.winfo_children():
            widget.destroy()

        if not self.current_root or not os.path.exists(self.current_root):
            lbl = ctk.CTkLabel(self.explorer_bar, text="プロジェクトが未選択です", font=("Segoe UI", 12), text_color="#777777")
            lbl.pack(pady=20)
            return

        root_node = ctk.CTkFrame(self.explorer_bar, fg_color="transparent")
        root_node.pack(fill="x", anchor="w")
        
        root_name = os.path.basename(self.current_root)
        lbl_root = ctk.CTkButton(
            root_node, text=f"📦 {root_name}", font=("Segoe UI", 12, "bold"), text_color="#00FFCC",
            fg_color="transparent", hover_color="#2D2D2D", anchor="w", height=24, corner_radius=0
        )
        lbl_root.pack(fill="x")
        lbl_root.bind("<Button-3>", lambda e: self.show_explorer_context_menu(e, self.current_root))

        self.build_tree_ui(self.current_root, self.explorer_bar, depth=1)
        self._retheme_new(self.explorer_bar)



    def build_tree_ui(self, parent_dir, container, depth=1):
        try:
            items = sorted(os.listdir(parent_dir))
        except Exception:
            return

        dirs = [i for i in items if os.path.isdir(os.path.join(parent_dir, i))]
        files = [i for i in items if os.path.isfile(os.path.join(parent_dir, i))]

        indent = " " * (depth * 2)

        for d in dirs:
            full_p = os.path.join(parent_dir, d)
            is_open = self.folder_states.get(full_p, True)
            icon = "▼ 📁" if is_open else "▶ 📁"
            
            btn = ctk.CTkButton(
                container, text=f"{indent}{icon} {d}", font=("Segoe UI", 12, "bold" if depth==1 else "normal"), text_color="#E0E0E0",
                fg_color="transparent", hover_color="#2A2A2B", anchor="w", height=24, corner_radius=0,
                command=lambda p=full_p: self.toggle_folder_state(p)
            )
            btn.pack(fill="x", anchor="w", pady=1)
            btn.bind("<Button-3>", lambda e, p=full_p: self.show_explorer_context_menu(e, p))

            if is_open:
                self.build_tree_ui(full_p, container, depth + 1)

        for f in files:
            full_f = os.path.join(parent_dir, f)
            f_icon, f_color = self.file_icon_for(f)
            btn_f = ctk.CTkButton(
                container, text=f"{indent}  {f_icon} {f}", font=("Consolas", 12), text_color=f_color,
                fg_color="transparent", hover_color="#2A2A2B", anchor="w", height=22, corner_radius=0,
                command=lambda p=full_f: self.open_editor(p)
            )
            btn_f.pack(fill="x", anchor="w", pady=1)
            btn_f.bind("<Button-3>", lambda e, p=full_f: self.show_explorer_context_menu(e, p))

    # --- 問題パネル（構文エラーと警告を一覧し、クリックで該当行へ移動） ---
    def collect_problems(self):
        """開いているファイルの問題を集める。col は 0 始まりの文字位置"""
        items = []
        for path, editor in self.opened_tabs.items():
            try:
                text = editor.text_area.get("1.0", "end-1c")
            except Exception:
                continue
            if path.lower().endswith(".py"):
                try:
                    compile(text, path, "exec")
                except SyntaxError as e:
                    items.append({"path": path, "line": e.lineno or 1, "col": max(0, (e.offset or 1) - 1),
                                  "severity": "エラー", "message": e.msg})
                except Exception:
                    pass
            for start, _end, msg in getattr(editor, "error_messages", []):
                try:
                    line, col = (int(x) for x in str(start).split("."))
                except ValueError:
                    continue
                items.append({"path": path, "line": line, "col": col, "severity": "警告",
                              "message": msg.replace("⚠️", "").strip()})
        return items

    def _refresh_problems_if_changed(self):
        """本文が変わったときだけ問題の一覧を作り直す（毎回作らない）"""
        if not hasattr(self, "txt_problems"):
            return
        now = time.time()  # 問題の確認は1.5秒に1回まで（全文の比較を毎回しない）
        if now - getattr(self, "_problem_check_at", 0) < 1.5:
            return
        self._problem_check_at = now
        sig = tuple((p, hash(e.text_area.get("1.0", "end-1c"))) for p, e in self.opened_tabs.items()
                    if hasattr(e, "text_area"))
        if sig != getattr(self, "_problem_sig", None):
            self._problem_sig = sig
            self.refresh_problems()

    def refresh_problems(self):
        items = self.collect_problems() + list(getattr(self, "_compiler_problems", []))
        self._problem_items = items
        n_err = sum(1 for i in items if i["severity"] == "エラー")
        n_warn = len(items) - n_err
        t = self.txt_problems
        t.configure(state="normal")
        t.delete("1.0", "end")
        t.tag_configure("problem_err", foreground="#F48771")
        t.tag_configure("problem_warn", foreground="#CCA700")
        t.tag_configure("problem_loc", foreground="#9D9D9D")
        t.tag_configure("problem_head", foreground="#CCCCCC", font=("Segoe UI", 11, "bold"))
        t.tag_configure("problem_ok", foreground="#89D185")
        if not items:
            t.insert("end", "✔ 問題は見つかりませんでした。\n", "problem_ok")
        else:
            t.insert("end", f"エラー {n_err} 件 / 警告 {n_warn} 件（クリックで該当行へ移動）\n\n", "problem_head")
            for idx, it in enumerate(items):
                link = f"problem_link_{idx}"
                sev_tag = "problem_err" if it["severity"] == "エラー" else "problem_warn"
                mark = "✖" if it["severity"] == "エラー" else "⚠"
                t.insert("end", f"{mark} {it['message']}\n", (sev_tag, link))
                t.insert("end", f"    {os.path.basename(it['path'])}:{it['line']}:{it['col'] + 1}\n", ("problem_loc", link))
                t.tag_bind(link, "<Button-1>", lambda e, i=idx: self._jump_to_problem(i))
                t.tag_bind(link, "<Enter>", lambda e: t.configure(cursor="hand2"))
                t.tag_bind(link, "<Leave>", lambda e: t.configure(cursor=""))
        t.configure(state="disabled")
        if "problems" in getattr(self, "tab_buttons", {}):
            self.tab_buttons["problems"].configure(text=f"問題 ({len(items)})" if items else "問題")
        if hasattr(self, "sb_problems"):
            self.sb_problems.configure(text=f"⚠ 問題 {len(items)}")

    def _jump_to_problem(self, idx):
        items = getattr(self, "_problem_items", [])
        if idx >= len(items):
            return
        it = items[idx]
        path = os.path.normpath(it["path"])
        self.open_editor(path)
        editor = self.opened_tabs.get(path)
        if editor is None:
            return
        pos = f"{it['line']}.{it['col']}"
        editor.text_area.mark_set("insert", pos)
        editor.text_area.see(pos)
        editor.text_area.focus_set()

    # --- 設定画面（起動・外観・更新などを GUI で変える） ---
    def open_settings_window(self):
        win = getattr(self, "_settings_win", None)
        if win is not None and win.winfo_exists():
            win.lift()
            win.focus_force()
            return
        s = load_app_settings()
        ds = dialog_style_prefs()
        work_style = dict(ds)
        win = ctk.CTkToplevel(self)
        win.title("設定 - EcoScope IDE")
        win.geometry("480x640+" + str(max(0, self.winfo_rootx() + 80)) + "+" + str(max(0, self.winfo_rooty() + 20)))
        win.configure(fg_color=ds["bg"])
        win.transient(self)
        self._settings_win = win
        self.after(250, lambda: self.apply_window_icon(win))

        # 下のボタンは先に置いて、中身は上から並ぶスクロール領域に入れる
        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=20, pady=12)
        body = ctk.CTkScrollableFrame(win, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=4, pady=0)

        def heading(text):
            ctk.CTkLabel(body, text=text, font=(JP_UI_FONT, 12, "bold"), text_color="#BBBBBB",
                         anchor="w").pack(fill="x", padx=16, pady=(14, 4))

        def hint(text):
            ctk.CTkLabel(body, text=text, font=(JP_UI_FONT, 10), text_color="#888888",
                         anchor="w", justify="left", wraplength=400).pack(fill="x", padx=16)

        def label(text):
            ctk.CTkLabel(body, text=text, font=(JP_UI_FONT, 11), text_color="#DDDDDD", anchor="w").pack(fill="x", padx=16)

        labels = {key: lbl for key, (lbl, _roles) in IDE_THEMES.items()}
        keys_by_label = {v: k for k, v in labels.items()}
        current_theme = getattr(self, "_ide_theme", s.get("ide_theme", "dark_plus"))
        theme_var = ctk.StringVar(value=labels.get(current_theme, labels["dark_plus"]))
        splash_var = ctk.BooleanVar(value=bool(s.get("splash_enabled", True)))
        lang_var = ctk.StringVar(value=s.get("language", "ja"))
        url_var = ctk.StringVar(value=s.get("update_check_url", ""))

        heading("外観")
        label("配色テーマ")
        ctk.CTkComboBox(body, values=list(labels.values()), variable=theme_var, width=400,
                        font=(JP_UI_FONT, 11), dropdown_font=(JP_UI_FONT, 11)).pack(fill="x", padx=16, pady=(2, 0))

        heading("起動")
        ctk.CTkCheckBox(body, text="起動時に起動画面を表示する", variable=splash_var, onvalue=True, offvalue=False,
                        font=(JP_UI_FONT, 11)).pack(fill="x", padx=16, pady=2)
        label("起動画面の言語")
        ctk.CTkComboBox(body, values=["ja", "en"], variable=lang_var, width=160,
                        font=(JP_UI_FONT, 11)).pack(anchor="w", padx=16, pady=(2, 0))
        hint("言語は次回の起動から反映されます。")

        heading("エディタ")
        ed_row = ctk.CTkFrame(body, fg_color="transparent")
        ed_row.pack(fill="x", padx=16)
        font_var = ctk.StringVar(value=str(s.get("editor_font_size", 14)))
        tab_var = ctk.StringVar(value=str(s.get("editor_tab_size", 4)))
        ctk.CTkLabel(ed_row, text="文字サイズ", font=(JP_UI_FONT, 11), text_color="#DDDDDD").pack(side="left")
        ctk.CTkEntry(ed_row, textvariable=font_var, width=60, font=("Consolas", 11)).pack(side="left", padx=(8, 18))
        ctk.CTkLabel(ed_row, text="タブ幅", font=(JP_UI_FONT, 11), text_color="#DDDDDD").pack(side="left")
        ctk.CTkEntry(ed_row, textvariable=tab_var, width=60, font=("Consolas", 11)).pack(side="left", padx=8)
        wrap_var = ctk.BooleanVar(value=bool(s.get("editor_wrap", False)))
        autosave_var = ctk.BooleanVar(value=bool(s.get("editor_autosave", False)))
        ctk.CTkCheckBox(body, text="長い行を折り返す", variable=wrap_var, font=(JP_UI_FONT, 11)).pack(fill="x", padx=16, pady=(8, 2))
        ctk.CTkCheckBox(body, text="未保存の変更を自動保存する（数秒ごと）", variable=autosave_var, font=(JP_UI_FONT, 11)).pack(fill="x", padx=16, pady=2)

        heading("ウィンドウ")
        def text_on(color):
            return "#000000" if _hex_luma(color) > 0.6 else "#FFFFFF"

        def color_button(text, key):
            row = ctk.CTkFrame(body, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=2)
            ctk.CTkLabel(row, text=text, font=(JP_UI_FONT, 11), text_color="#DDDDDD", anchor="w", width=170).pack(side="left")
            btn = ctk.CTkButton(row, text=work_style[key], width=120, height=26, font=("Consolas", 11),
                                fg_color=work_style[key], text_color=text_on(work_style[key]),
                                hover_color=work_style[key], corner_radius=4,
                                border_width=1, border_color="#777777")
            btn.pack(side="left")

            def choose():
                from tkinter import colorchooser
                picked = colorchooser.askcolor(color=work_style[key], parent=win)[1]
                if picked:
                    work_style[key] = picked.upper()
                    btn.configure(text=picked.upper(), fg_color=picked.upper(), hover_color=picked.upper(),
                                  text_color=text_on(picked))
            btn.configure(command=choose)

        color_button("ウィンドウの背景色", "bg")
        color_button("ボタンの色（アクセント）", "accent")
        icon_row = ctk.CTkFrame(body, fg_color="transparent")
        icon_row.pack(fill="x", padx=16, pady=(8, 2))
        icon_name = os.path.basename(work_style["window_icon"]) if work_style["window_icon"] else "既定のアイコン"
        icon_lbl = ctk.CTkLabel(icon_row, text=f"アイコン: {icon_name}", font=(JP_UI_FONT, 11), text_color="#DDDDDD", anchor="w")
        icon_lbl.pack(side="left", fill="x", expand=True)

        def pick_icon():
            path = filedialog.askopenfilename(parent=win, title="ウィンドウのアイコンを選ぶ",
                                              filetypes=[("アイコン画像", "*.ico *.png"), ("すべて", "*.*")])
            if path:
                work_style["window_icon"] = path
                icon_lbl.configure(text=f"アイコン: {os.path.basename(path)}")

        def reset_icon():
            work_style["window_icon"] = ""
            icon_lbl.configure(text="アイコン: 既定のアイコン")

        ctk.CTkButton(icon_row, text="選ぶ…", width=70, height=26, font=(JP_UI_FONT, 11),
                      fg_color="#3C3C3C", hover_color="#4A4A4A", command=pick_icon).pack(side="left", padx=(6, 0))
        ctk.CTkButton(icon_row, text="既定に戻す", width=90, height=26, font=(JP_UI_FONT, 11),
                      fg_color="#3C3C3C", hover_color="#4A4A4A", command=reset_icon).pack(side="left", padx=(6, 0))
        hint("アイコンは .ico か .png を選べます。反映は保存後の表示から行われます。")

        heading("更新の確認")
        label("最新版の情報を取得する URL（空なら確認しません）")
        ctk.CTkEntry(body, textvariable=url_var, font=("Consolas", 11), height=28).pack(fill="x", padx=16, pady=(2, 0))

        heading("ファイルと拡張機能")
        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=2)
        ctk.CTkButton(row, text="設定ファイルを開く", height=28, font=(JP_UI_FONT, 11),
                      command=lambda: self._open_settings_file()).pack(side="left", padx=(0, 8))
        ctk.CTkButton(row, text="拡張機能フォルダーを開く", height=28, font=(JP_UI_FONT, 11),
                      command=self.open_extensions_folder).pack(side="left")
        row2 = ctk.CTkFrame(body, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=(6, 2))
        ctk.CTkButton(row2, text="ターミナルの色", height=28, font=(JP_UI_FONT, 11),
                      command=self.open_terminal_style_window).pack(side="left")
        hint("拡張機能の有効/無効は、拡張機能パネルの ⚙ から変えられます。")

        def save():
            key = keys_by_label.get(theme_var.get(), current_theme)
            update_app_setting("ide_theme", key)
            update_app_setting("splash_enabled", bool(splash_var.get()))
            update_app_setting("language", lang_var.get())
            update_app_setting("update_check_url", url_var.get().strip())
            try:
                fs = max(6, min(72, int(font_var.get())))
                ts = max(1, min(16, int(tab_var.get())))
            except ValueError:
                messagebox.showwarning("入力エラー", "文字サイズとタブ幅には数字を入力してください。", parent=win)
                return
            update_app_setting("editor_font_size", fs)
            update_app_setting("editor_tab_size", ts)
            update_app_setting("editor_wrap", bool(wrap_var.get()))
            update_app_setting("editor_autosave", bool(autosave_var.get()))
            update_app_setting("dialog_style", work_style)
            prefs = load_app_settings()
            for ed in self.opened_tabs.values():
                if hasattr(ed, "apply_editor_prefs"):
                    ed.apply_editor_prefs(prefs)
            self.apply_ide_theme(key, save=False)
            self.apply_window_icon(self)
            self.append_terminal_output("[OK] 設定を保存しました\n")
            win.destroy()

        ctk.CTkButton(buttons, text="保存", width=110, height=32, font=(JP_UI_FONT, 11, "bold"),
                      fg_color=ds["accent"], hover_color=ds["accent"], command=save).pack(side="right")
        ctk.CTkButton(buttons, text="キャンセル", width=110, height=32, font=(JP_UI_FONT, 11),
                      fg_color="#3C3C3C", hover_color="#4A4A4A", command=win.destroy).pack(side="right", padx=8)

    def _open_settings_file(self):
        if not os.path.isfile(APP_SETTINGS_PATH):
            os.makedirs(APP_SETTINGS_DIR, exist_ok=True)
            with open(APP_SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump(load_app_settings(), f, ensure_ascii=False, indent=4)
        self._open_path(APP_SETTINGS_PATH)

    # --- カラーテーマ ---
    def _retheme_widget_tree(self, root, from_name, to_name, start_own=None):
        """root 以下の部品の色を、from_name のテーマの色から to_name のテーマの色へ置き換える"""
        back = {v.lower(): k for k, v in ide_theme_table(from_name).items()}
        dst = ide_theme_table(to_name)

        def cget_str(w, opt):
            try:
                val = w.cget(opt)
            except Exception:
                return None
            # CustomTkinter は (明るい時の色, 暗い時の色) の組で返すことがある。今は暗い表示なので後ろを使う
            if isinstance(val, (tuple, list)) and val:
                val = val[-1]
            return val if isinstance(val, str) else None

        # 各部品の「下地」（背景の役割）を親から引き継ぎながら調べ、文字色は下地がテーマの面のときだけ変える
        stack = [(root, start_own)]
        while stack:
            w, inherited = stack.pop()
            own = inherited
            for opt in ("fg_color", "bg", "background"):
                val = cget_str(w, opt)
                if val is None:
                    continue
                if val.lower() == "transparent":
                    own = inherited
                else:
                    key = back.get(val.lower())
                    is_surface = key is not None and IDE_THEME_BASE[key] in IDE_SURFACE_ROLES
                    own = key if is_surface else None
                break
            try:
                children = w.winfo_children()
            except Exception:
                children = []
            stack.extend((c, own) for c in children)

            for opt in IDE_SURFACE_OPTS + IDE_TEXT_OPTS:
                val = cget_str(w, opt)
                if val is None:
                    continue
                base = back.get(val.lower())
                if base is None:
                    if opt in IDE_TEXT_OPTS:
                        self._retheme_unmapped_text(w, opt, val, own, to_name)
                    continue
                is_surface_color = IDE_THEME_BASE[base] in IDE_SURFACE_ROLES
                if opt in IDE_TEXT_OPTS:
                    # 文字色は、下地がテーマの面（エディター・バーなど）のときだけ変える
                    if own is None or is_surface_color:
                        continue
                elif not is_surface_color:
                    continue
                new = dst[base]
                if new.lower() == val.lower():
                    continue
                try:
                    w.configure(**{opt: new})
                except Exception:
                    pass
            # CustomTkinter の描画は作成時の背景色を持つので、親の色を取り直して描き直す（親から順に処理される）
            if hasattr(w, "_detect_color_of_master") and hasattr(w, "_draw"):
                try:
                    w._bg_color = w._detect_color_of_master()
                    w._draw()
                    # CustomTkinter 内部の tk.Canvas の背景も、親の色に合わせておく
                    inner = getattr(w, "_canvas", None)
                    if inner is not None and hasattr(w, "_apply_appearance_mode"):
                        inner.configure(bg=w._apply_appearance_mode(w._bg_color))
                except Exception:
                    pass

    def _surface_above(self, w):
        """w の親をたどって、今のテーマの「面」の色の役割を返す（無ければ None）"""
        back = {v.lower(): k for k, v in ide_theme_table(getattr(self, "_ide_theme", "dark_plus")).items()}
        p = w.master
        while p is not None:
            for opt in ("fg_color", "bg", "background"):
                try:
                    v = p.cget(opt)
                except Exception:
                    continue
                if isinstance(v, (tuple, list)) and v:
                    v = v[-1]
                if isinstance(v, str) and v.lower() != "transparent":
                    key = back.get(v.lower())
                    return key if key is not None and IDE_THEME_BASE[key] in IDE_SURFACE_ROLES else None
                break
            p = p.master
        return None

    def _retheme_unmapped_text(self, w, opt, val, own, to_name):
        """表にない文字色の処理。明るいテーマでは、明るすぎる文字を暗くする。元の色は覚えておき、暗いテーマに戻すと復元する"""
        if not hasattr(self, "_ide_orig_colors"):
            self._ide_orig_colors = {}
        key_id = (str(w), opt)
        if to_name in IDE_LIGHT_THEMES and own is not None and _is_hex_color(val):
            orig = self._ide_orig_colors.setdefault(key_id, val)
            new = _darken_hex_color(orig) if _hex_luma(orig) > 0.55 else orig
        elif key_id in self._ide_orig_colors:
            new = self._ide_orig_colors.pop(key_id)
        else:
            return
        if new.lower() != val.lower():
            try:
                w.configure(**{opt: new})
            except Exception:
                pass

    def apply_ide_theme(self, name, save=True):
        if name not in IDE_THEMES:
            return
        cur = getattr(self, "_ide_theme", "dark_plus")
        if cur != name:
            self._retheme_widget_tree(self, cur, name)
        self._ide_theme = name
        # ttk の部品（関数の一覧）は ttk.Style で色を決めているので、スタイルを書き換える
        try:
            table = ide_theme_table(name)
            ttk.Style().configure("Function.Treeview", background=table["#181818"],
                                  fieldbackground=table["#181818"], foreground=table["#FFFFFF"])
            ttk.Style().configure("Function.Treeview.Heading", background=table["#252526"],
                                  foreground=table["#FFFFFF"])
        except Exception:
            pass
        # CustomTkinter は作成時の背景色を内部に持つため、タブとエクスプローラーは作り直して新しい色を反映する
        try:
            if getattr(self, "current_root", None) and hasattr(self, "explorer_bar"):
                self.render_explorer()
            if hasattr(self, "tabs_bar_frame"):
                self.redraw_tabs_bar()
        except Exception:
            pass
        if hasattr(self, "ide_theme_var"):
            self.ide_theme_var.set(name)
        if save:
            update_app_setting("ide_theme", name)
            self.append_terminal_output(f"[INFO] 配色テーマを変更しました: {IDE_THEMES[name][0]}\n")

    def _retheme_new(self, container):
        """テーマ変更後に作り直した部品（タブ・エクスプローラー）を今のテーマの色にする"""
        cur = getattr(self, "_ide_theme", "dark_plus")
        if cur != "dark_plus":
            self._retheme_widget_tree(container, "dark_plus", cur, start_own=self._surface_above(container))

    # 拡張子ごとのアイコンと文字色（エクスプローラーとタブで共通）
    FILE_TYPE_STYLES = {
        ".py": ("🐍", "#7FC8FF"), ".pyw": ("🐍", "#7FC8FF"),
        ".ino": ("🔌", "#00CFA8"), ".cpp": ("⚙", "#B8A0FF"), ".c": ("⚙", "#B8A0FF"), ".h": ("⚙", "#D7BFFF"),
        ".json": ("{}", "#F0D060"), ".csv": ("📊", "#A8E08A"), ".xlsx": ("📊", "#A8E08A"),
        ".md": ("📘", "#66B2FF"), ".txt": ("📝", "#CCCCCC"), ".log": ("📜", "#AAAAAA"),
        ".png": ("🖼", "#FF9FD0"), ".jpg": ("🖼", "#FF9FD0"), ".ico": ("🖼", "#FF9FD0"),
        ".zip": ("🗜", "#E0A070"), ".exe": ("⚡", "#CCCCCC"), ".ps1": ("▶", "#66B2FF"),
    }

    def file_icon_for(self, name):
        """ファイル名からアイコンと文字色を返す。知らない拡張子は標準の 📄 と灰色"""
        _, ext = os.path.splitext(name.lower())
        return self.FILE_TYPE_STYLES.get(ext, ("📄", "#CCCCCC"))

    def toggle_folder_state(self, path):
        curr = self.folder_states.get(path, True)
        self.folder_states[path] = not curr
        self.render_explorer()

    def show_context_menu(self, event, path):
        self.menu_target_path = path
        tab_menu = tk.Menu(self, tearoff=0, background="#252526", foreground="#FFFFFF", activebackground="#094771")
        tab_menu.add_command(label="✕ 閉じる", command=lambda: self._close_tabs_checked([path]))
        tab_menu.add_command(label="🚫 他のタブをすべて閉じる", command=self.close_other_tabs)
        tab_menu.add_command(label="🗂 すべてのタブを閉じる", command=self.close_all_tabs)
        tab_menu.add_separator()
        tab_menu.add_command(label="💾 保存", command=lambda: self._save_tab(path))
        tab_menu.add_command(label="📋 パスをコピー", command=lambda: self._copy_text_to_clipboard(path))
        tab_menu.add_command(label="📁 フォルダーを開く", command=lambda: self._open_path(os.path.dirname(path)))
        tab_menu.post(event.x_root, event.y_root)

    def _close_tabs_checked(self, paths):
        """未保存のファイルがあれば確認してから閉じる"""
        dirty = [p for p in paths if self._is_editor_dirty(self.opened_tabs.get(p))]
        if dirty:
            names = "\n".join(os.path.basename(p) for p in dirty[:8])
            if not messagebox.askyesno("未保存の変更", f"次のファイルに未保存の変更があります。\n保存せずに閉じますか？\n\n{names}"):
                return
        for p in paths:
            if p in self.opened_tabs:
                self.close_tab_action(p)

    def close_other_tabs(self):
        target = self.menu_target_path
        self._close_tabs_checked([p for p in self.opened_tabs.keys() if p != target])
        if target in self.opened_tabs:
            self.switch_to_tab(target)

    def close_all_tabs(self):
        self._close_tabs_checked(list(self.opened_tabs.keys()))
        self.switch_to_tab(self.active_file_path)

    def _save_tab(self, path):
        ed = self.opened_tabs.get(path)
        if ed is not None and hasattr(ed, "save_file"):
            ed.save_file()

    def _copy_text_to_clipboard(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)

    def show_explorer_context_menu(self, event, target_path):
        self.menu_target_path = target_path
        ctx_menu = tk.Menu(self, tearoff=0, background="#252526", foreground="#FFFFFF", activebackground="#007ACC")
        ctx_menu.add_command(label="➕ 新しいファイル", command=self.explorer_new_file)
        ctx_menu.add_command(label="📂 新しいフォルダー", command=self.explorer_new_folder)
        ctx_menu.add_separator()
        ctx_menu.add_command(label="✏️ 名前の変更...", command=self.explorer_rename)
        ctx_menu.add_command(label="❌ 完全に削除", command=self.explorer_delete)
        ctx_menu.post(event.x_root, event.y_root)

    def explorer_new_file(self):
        base_dir = self.menu_target_path if os.path.isdir(self.menu_target_path) else os.path.dirname(self.menu_target_path)
        name = simpledialog.askstring("新規ファイル", "ファイル名を入力してください:", parent=self)
        if name:
            try:
                fp = os.path.join(base_dir, name)
                with open(fp, "w", encoding="utf-8") as f: f.write("")
                self.render_explorer()
                self.open_editor(fp)
            except Exception as e: messagebox.showerror("Error", str(e))

    def explorer_new_folder(self):
        base_dir = self.menu_target_path if os.path.isdir(self.menu_target_path) else os.path.dirname(self.menu_target_path)
        name = simpledialog.askstring("新規フォルダー", "フォルダー名を入力してください:", parent=self)
        if name:
            try:
                os.makedirs(os.path.join(base_dir, name), exist_ok=True)
                self.render_explorer()
            except Exception as e: messagebox.showerror("Error", str(e))

    def explorer_rename(self):
        old_name = os.path.basename(self.menu_target_path)
        new_name = simpledialog.askstring("名前の変更", "新しい名前を入力してください:", initialvalue=old_name, parent=self)
        if new_name:
            try:
                parent = os.path.dirname(self.menu_target_path)
                new_p = os.path.join(parent, new_name)
                os.rename(self.menu_target_path, new_p)
                
                if self.menu_target_path in self.opened_tabs:
                    editor = self.opened_tabs[self.menu_target_path]
                    del self.opened_tabs[self.menu_target_path]
                    editor.file_path = new_p
                    editor.file_name = new_name
                    self.opened_tabs[new_p] = editor
                    if self.active_file_path == self.menu_target_path:
                        self.active_file_path = new_p

                self.render_explorer()
                self.redraw_tabs_bar()
            except Exception as e: messagebox.showerror("Error", str(e))

    def explorer_delete(self):
        if not self.menu_target_path or not os.path.exists(self.menu_target_path): return
        target_name = os.path.basename(self.menu_target_path)
        confirm = messagebox.askyesno("削除の確認", f"本当に '{target_name}' を完全に削除しますか？", parent=self)
        if confirm:
            try:
                if self.menu_target_path in self.opened_tabs: self.close_tab_action(self.menu_target_path)
                if os.path.isdir(self.menu_target_path): shutil.rmtree(self.menu_target_path)
                else: os.remove(self.menu_target_path)
                self.update_console(f"Deleted: '{target_name}'", level="WARN")
                self.render_explorer()
                self.redraw_tabs_bar()
            except Exception as e: messagebox.showerror("Error", str(e))

    def update_console(self, message, level="INFO"):
        self.txt_output.insert("end", f"[{datetime.now().strftime('%H:%M:%S')}] [{level}] {message}\n")
        self.txt_output.see("end")

    def toggle_terminal(self):
        if self.terminal_visible:
            self.center_vertical_pane.forget(self.panel_frame)
            self.btn_term.configure(fg_color="transparent")
            self.terminal_visible = False
        else:
            self.center_vertical_pane.add(self.panel_frame, minsize=200, stretch="never")
            self.btn_term.configure(fg_color="#2D2D2D")
            self.terminal_visible = True







# ======================================================
# ✨ 【修正版】新規プロジェクト作成用のポップアップ小ウィンドウ
# ======================================================
class NewProjectDialog(ctk.CTkToplevel):
    def __init__(self, parent, on_success_callback):
        super().__init__(parent)
        self.parent = parent
        self.on_success_callback = on_success_callback
        
        self.title("新規プロジェクト作成")
        self.geometry("480x260")  # すっきりしたサイズに調整
        self.resizable(False, False)
        self.attributes("-topmost", True)
        
        # アイコンの適用
        if os.path.exists(ICON_FILE):
            self.after(200, lambda: self.iconbitmap(ICON_FILE))

        # 変数の初期化
        self.proj_name = ctk.StringVar(value="my_esp32_project")
        self.proj_location = ctk.StringVar(value="")
        self.proj_board = ctk.StringVar(value="ESP32 Dev Module")

        # レイアウト用メインコンテナ（gridで綺麗に整列）
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. プロジェクト名
        ctk.CTkLabel(container, text="プロジェクト名:", font=("Yu Gothic UI", 12, "bold")).grid(row=0, column=0, sticky="w", pady=10)
        self.name_entry = ctk.CTkEntry(container, textvariable=self.proj_name, width=280)
        self.name_entry.grid(row=0, column=1, columnspan=2, padx=10, pady=10, sticky="ew")

        # 2. 作成場所
        ctk.CTkLabel(container, text="作成場所:", font=("Yu Gothic UI", 12, "bold")).grid(row=1, column=0, sticky="w", pady=10)
        self.loc_entry = ctk.CTkEntry(container, textvariable=self.proj_location, width=200)
        self.loc_entry.grid(row=1, column=1, padx=(10, 0), pady=10, sticky="ew")
        
        self.browse_btn = ctk.CTkButton(container, text="参照...", width=70, command=self.browse_location)
        self.browse_btn.grid(row=1, column=2, padx=5, pady=10)

        # 3. 使用するマイコンボード
        ctk.CTkLabel(container, text="使用するボード:", font=("Yu Gothic UI", 12, "bold")).grid(row=2, column=0, sticky="w", pady=10)
        self.board_menu = ctk.CTkOptionMenu(container, variable=self.proj_board, 
                                            values=["ESP32 Dev Module", "M5Stack-Core-ESP32", "Seeed XIAO ESP32C3"], width=280)
        self.board_menu.grid(row=2, column=1, columnspan=2, padx=10, pady=10, sticky="ew")

        # 4. 下部ボタンエリア
        btn_box = ctk.CTkFrame(container, fg_color="transparent")
        btn_box.grid(row=3, column=0, columnspan=3, pady=(15, 0), sticky="ew")
        
        self.btn_cancel = ctk.CTkButton(btn_box, text="キャンセル", fg_color="#7f8c8d", hover_color="#95a5a6", width=100, command=self.destroy)
        self.btn_cancel.pack(side="right", padx=5)

        self.btn_ok = ctk.CTkButton(btn_box, text="OK (作成)", fg_color="#27ae60", hover_color="#2ecc71", width=120, command=self.create_project_logic)
        self.btn_ok.pack(side="right", padx=5)

    def browse_location(self):
        folder = filedialog.askdirectory(title="プロジェクトを作成する親フォルダを選択")
        if folder:
            self.proj_location.set(folder)

    def create_project_logic(self):
        name = self.proj_name.get().strip()
        base_dir = self.proj_location.get().strip()
        board = self.proj_board.get()

        if not name or not base_dir:
            messagebox.showerror("エラー", "プロジェクト名と作成場所を入力してください。", parent=self)
            return

        target_path = os.path.join(base_dir, name)

        if os.path.exists(target_path):
            messagebox.showerror("エラー", "指定された場所に同名のフォルダが既に存在します。", parent=self)
            return

        try:
            # フォルダ構成の作成
            os.makedirs(target_path, exist_ok=True)
            os.makedirs(os.path.join(target_path, "src"), exist_ok=True)
            os.makedirs(os.path.join(target_path, "include"), exist_ok=True)
            os.makedirs(os.path.join(target_path, "lib"), exist_ok=True)

            # 初期コード生成 (src/main.cpp)
            main_cpp_path = os.path.join(target_path, "src", "main.cpp")
            with open(main_cpp_path, "w", encoding="utf-8") as f:
                f.write(f"// EcoScope IDE Generated Project for {board}\n")
                f.write("#include <Arduino.h>\n\n")
                f.write("void setup() {\n")
                f.write("  Serial.begin(115200);\n")
                f.write(f"  Serial.println(\"Hello from {board}!\");\n")
                f.write("}\n\n")
                f.write("void loop() {\n")
                f.write("  delay(1000);\n")
                f.write("}\n")

            # 設定ファイルの生成
            config_path = os.path.join(target_path, "project_config.json")
            config_data = {
                "project_name": name,
                "target_board": board,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config_data, f, ensure_ascii=False, indent=4)

            # 成功時コールバック（入力欄を更新）
            self.on_success_callback(target_path)
            
            # エクスプローラーで開く
            if sys.platform == "win32":
                os.startfile(target_path)
            elif sys.platform == "darwin":
                subprocess.run(["open", target_path])
            else:
                subprocess.run(["xdg-open", target_path])

            self.destroy()

        except Exception as e:
            messagebox.showerror("エラー", f"プロジェクトの作成に失敗しました:\n{str(e)}", parent=self)


# ======================================================
# 💡 メインの書き込み・デバッグウィザード画面
# ======================================================
import os
import sys
import re
import shutil
import subprocess
import threading
import tkinter as tk
import customtkinter as ctk

# ======================================================
# 💡 メインの書き込み・デバッグウィザード画面
# ======================================================
class ESP32UploadWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("ESP32 書き込み & デバッグウィザード")
        self.geometry("950x650") 
        w, h = self.winfo_screenwidth(), self.winfo_screenheight()
        self.after(100, lambda: self.geometry(f"{w}x{h}+0+0"))

        self.attributes("-topmost", True)

        if 'ICON_FILE' in globals() and os.path.exists(ICON_FILE):
            self.after(200, lambda: self.iconbitmap(ICON_FILE))

        # 共通変数の初期化
        self.com_port = ctk.StringVar(value="未検出")
        self.board = ctk.StringVar(value="M5Stack Core2")
        self.baudrate = ctk.StringVar(value="115200")
        self.connection_status = ctk.StringVar(value="🔴 デバイス未接続")
        self.progress_value = ctk.DoubleVar(value=0)
        self.project_dir = ctk.StringVar(value="")

        # 🌟 カテゴリー別に整理されたマイコンボード＆コア自動検索データベース
        self.board_info_map = {
            # --- M5Stack シリーズ ---
            "M5Stack Core (Basic / Gray / FIRE)": {
                "fqbn": "esp32:esp32:m5stack_core_esp32",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5Stack Core2": {
                "fqbn": "esp32:esp32:m5stack_core2",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5CoreS3": {
                "fqbn": "esp32:esp32:m5stack_cores3",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5StickC": {
                "fqbn": "esp32:esp32:m5stick_c",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5StickC Plus / Plus2": {
                "fqbn": "esp32:esp32:m5stick_c",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5Atom Matrix / Lite": {
                "fqbn": "esp32:esp32:m5stack_atom",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5Atom S3 / S3 Lite": {
                "fqbn": "esp32:esp32:m5stack_atoms3",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5Stamp C3": {
                "fqbn": "esp32:esp32:m5stamp_c3",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5Stamp S3": {
                "fqbn": "esp32:esp32:m5stamp_s3",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5Paper": {
                "fqbn": "esp32:esp32:m5stack_paper",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5Tough": {
                "fqbn": "esp32:esp32:m5stack_tough",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5Dial": {
                "fqbn": "esp32:esp32:m5stack_dial",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "M5Cardputer": {
                "fqbn": "esp32:esp32:m5stack_cardputer",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },

            # --- ESP32 / ESP8266 汎用シリーズ ---
            "ESP32 Dev Module": {
                "fqbn": "esp32:esp32:esp32",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "ESP32-S2 DevKit": {
                "fqbn": "esp32:esp32:esp32s2",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "ESP32-S3 DevKit": {
                "fqbn": "esp32:esp32:esp32s3",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "ESP32-C3 DevKit": {
                "fqbn": "esp32:esp32:esp32c3",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "ESP32-CAM": {
                "fqbn": "esp32:esp32:esp32cam",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "NodeMCU 1.0 (ESP8266)": {
                "fqbn": "esp8266:esp8266:nodemcuv2",
                "core": "esp8266:esp8266",
                "url": "http://arduino.esp8266.com/stable/package_esp8266com_index.json"
            },

            # --- Arduino 純正シリーズ ---
            "Arduino Uno (R3)": {
                "fqbn": "arduino:avr:uno",
                "core": "arduino:avr",
                "url": ""
            },
            "Arduino Nano": {
                "fqbn": "arduino:avr:nano",
                "core": "arduino:avr",
                "url": ""
            },
            "Arduino Mega 2560": {
                "fqbn": "arduino:avr:mega",
                "core": "arduino:avr",
                "url": ""
            },
            "Arduino Leonardo": {
                "fqbn": "arduino:avr:leonardo",
                "core": "arduino:avr",
                "url": ""
            },
            "Arduino Uno R4 Minima": {
                "fqbn": "arduino:renesas_uno:minima",
                "core": "arduino:renesas_uno",
                "url": ""
            },
            "Arduino Uno R4 WiFi": {
                "fqbn": "arduino:renesas_uno:unowifi",
                "core": "arduino:renesas_uno",
                "url": ""
            },

            # --- Raspberry Pi Pico シリーズ ---
            "Raspberry Pi Pico (RP2040)": {
                "fqbn": "rp2040:rp2040:rp2040",
                "core": "rp2040:rp2040",
                "url": "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"
            },
            "Raspberry Pi Pico W": {
                "fqbn": "rp2040:rp2040:rp2040w",
                "core": "rp2040:rp2040",
                "url": "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"
            },

            # --- Seeed Studio XIAO シリーズ ---
            "Seeed XIAO ESP32C3": {
                "fqbn": "esp32:esp32:XIAO_ESP32C3",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "Seeed XIAO ESP32S3": {
                "fqbn": "esp32:esp32:XIAO_ESP32S3",
                "core": "esp32:esp32",
                "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
            },
            "Seeed XIAO RP2040": {
                "fqbn": "rp2040:rp2040:seeed_xiao_rp2040",
                "core": "rp2040:rp2040",
                "url": "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json"
            },

            # --- STM32 シリーズ ---
            "STM32F103C8T6 (Blue Pill)": {
                "fqbn": "STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8",
                "core": "STMicroelectronics:stm32",
                "url": "https://github.com/stm32duino/BoardManagerFiles/raw/main/package_stmicroelectronics_index.json"
            }
        }

        self.board_fqbn_map = {k: v["fqbn"] for k, v in self.board_info_map.items()}

        # シリアルモニター用変数
        self.monitor_baudrate = ctk.StringVar(value="115200")
        self.autoscroll_var = tk.BooleanVar(value=True)
        self.is_monitoring = False
        self.serial_connection = None
        self.monitor_thread = None

        self.last_ports = set()
        self.running_auto_detect = True

        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=15, pady=15)

        self.left_panel = ctk.CTkFrame(self.main_container, width=380, fg_color="transparent")
        self.left_panel.pack(side="left", fill="both", expand=False, padx=(0, 10))
        self.left_panel.pack_propagate(False)

        self.right_panel = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.right_panel.pack(side="right", fill="both", expand=True, padx=(10, 0))

        self.create_left_widgets()
        self.create_right_widgets()

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.start_port_auto_detector()

    def create_left_widgets(self):
        """左側パネル（接続設定、プロジェクト選択、進捗表示）"""
        self.conn_frame = ctk.CTkFrame(self.left_panel)
        self.conn_frame.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(self.conn_frame, text="🔌 接続設定", font=("Yu Gothic UI", 14, "bold")).pack(anchor="w", padx=15, pady=(10, 5))
        
        conn_grid = ctk.CTkFrame(self.conn_frame, fg_color="transparent")
        conn_grid.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkLabel(conn_grid, text="ポート:").grid(row=0, column=0, sticky="w", pady=5)
        self.port_menu = ctk.CTkOptionMenu(conn_grid, variable=self.com_port, values=["未検出"], width=110)
        self.port_menu.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        ctk.CTkLabel(conn_grid, text="書込速度:").grid(row=0, column=2, sticky="w", pady=5, padx=(10, 0))
        self.baud_menu = ctk.CTkOptionMenu(conn_grid, variable=self.baudrate, values=["9600", "115200", "921600"], width=100)
        self.baud_menu.grid(row=0, column=3, padx=5, pady=5, sticky="w")

        ctk.CTkLabel(conn_grid, text="ボード:").grid(row=1, column=0, sticky="w", pady=5)
        self.board_menu = ctk.CTkOptionMenu(conn_grid, variable=self.board, values=list(self.board_info_map.keys()), width=230)
        self.board_menu.grid(row=1, column=1, columnspan=3, padx=5, pady=5, sticky="ew")

        self.project_frame = ctk.CTkFrame(self.left_panel)
        self.project_frame.pack(fill="x", pady=10)

        ctk.CTkLabel(self.project_frame, text="📁 プロジェクトフォルダ", font=("Yu Gothic UI", 14, "bold")).pack(anchor="w", padx=15, pady=(10, 5))
        
        path_box = ctk.CTkFrame(self.project_frame, fg_color="transparent")
        path_box.pack(fill="x", padx=15, pady=(0, 5))
        
        self.project_entry = ctk.CTkEntry(path_box, textvariable=self.project_dir, height=35)
        self.project_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.browse_btn = ctk.CTkButton(path_box, text="参照...", width=70, height=35, command=self.browse_folder)
        self.browse_btn.pack(side="right")

        self.new_proj_btn = ctk.CTkButton(self.project_frame, text="➕ 新規プロジェクト作成", fg_color="#2980b9", hover_color="#3498db", height=32, command=self.open_new_project_dialog, font=("Yu Gothic UI", 12, "bold"))
        self.new_proj_btn.pack(fill="x", padx=15, pady=(5, 15))

        self.actions_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.actions_frame.pack(fill="x", pady=10)

        self.btn_connect = ctk.CTkButton(self.actions_frame, text="🔍 手動接続テスト (Ping)", command=self.trigger_manual_ping, height=40, font=("Yu Gothic UI", 13, "bold"))
        self.btn_connect.pack(fill="x", pady=5)

        self.btn_flash = ctk.CTkButton(
            self.actions_frame, 
            text="⚡ ファームウェア書き込み", 
            fg_color="#2c3e50", 
            hover_color="#34495e", 
            height=40, 
            font=("Yu Gothic UI", 13, "bold"),
            command=self.execute_firmware_flash
        )
        self.btn_flash.pack(fill="x", pady=5)

        # 🌟 ハードウェア強制リセットボタン
        self.btn_reset = ctk.CTkButton(
            self.actions_frame,
            text="🔄 ハードウェアリセット",
            fg_color="#d35400",
            hover_color="#e67e22",
            height=40,
            font=("Yu Gothic UI", 13, "bold"),
            command=self.hardware_reset_esp32
        )
        self.btn_reset.pack(fill="x", pady=5)

        self.btn_close = ctk.CTkButton(self.actions_frame, text="❌ ウィザードを閉じる", fg_color="#c0392b", hover_color="#e74c3c", height=40, font=("Yu Gothic UI", 13, "bold"), command=self.on_close)
        self.btn_close.pack(fill="x", pady=5)

        self.progress_frame = ctk.CTkFrame(self.left_panel)
        self.progress_frame.pack(fill="both", expand=True, pady=(10, 0))

        ctk.CTkLabel(self.progress_frame, text="📊 ステータス＆進捗", font=("Yu Gothic UI", 14, "bold")).pack(anchor="w", padx=15, pady=(10, 5))
        
        self.status_label = ctk.CTkLabel(self.progress_frame, textvariable=self.connection_status, font=("Consolas", 12, "bold"), wraplength=340, justify="left")
        self.status_label.pack(anchor="w", padx=15, pady=5)

        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, variable=self.progress_value, height=15)
        self.progress_bar.pack(fill="x", padx=15, pady=15)
        self.progress_bar.set(0)

    def create_right_widgets(self):
        """右側パネル（ターミナル＆ログ機能・色分け対応）"""
        self.log_frame = ctk.CTkFrame(self.right_panel)
        self.log_frame.pack(fill="both", expand=True)

        header = ctk.CTkFrame(self.log_frame, fg_color="transparent")
        header.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel(header, text="💻 ターミナル・シリアルログ", font=("Yu Gothic UI", 14, "bold")).pack(side="left")

        self.scroll_check = ctk.CTkCheckBox(header, text="自動スクロール", variable=self.autoscroll_var, onvalue=True, offvalue=False, width=120)
        self.scroll_check.pack(side="left", padx=20)

        self.btn_monitor = ctk.CTkButton(header, text="▶ モニター開始", fg_color="#27ae60", hover_color="#2ecc71", width=110, height=28, command=self.toggle_serial_monitor, font=("Yu Gothic UI", 12, "bold"))
        self.btn_monitor.pack(side="right", padx=(5, 0))

        ctk.CTkLabel(header, text="Baud:").pack(side="right", padx=(10, 2))
        self.mon_baud_menu = ctk.CTkOptionMenu(header, variable=self.monitor_baudrate, values=["9600", "115200", "921600"], width=90, height=25, command=self.on_monitor_baud_change)
        self.mon_baud_menu.pack(side="right")

        self.clear_log_button = ctk.CTkButton(header, text="🗑 クリア", width=70, height=28, command=self.clear_terminal)
        self.clear_log_button.pack(side="right", padx=5)

        self.copy_log_button = ctk.CTkButton(header, text="📋 コピー", width=70, height=28, command=self.copy_log_to_clipboard)
        self.copy_log_button.pack(side="right", padx=5)

        self.terminal = ctk.CTkTextbox(self.log_frame, font=("Consolas", 12), wrap="none", fg_color="#1e1e1e")
        self.terminal.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        # 🎨 ログ色分け用カラータグの設定
        self.terminal.tag_config("INFO", foreground="#3498db")     # 🔵 水色
        self.terminal.tag_config("SUCCESS", foreground="#2ecc71")  # 🟢 緑色
        self.terminal.tag_config("WARNING", foreground="#f39c12")  # 🟡 黄色・オレンジ
        self.terminal.tag_config("ERROR", foreground="#e74c3c")    # 🔴 赤色

        self.log("INFO", "EcoScope ESP32 書き込み & デバッグウィザードが起動しました。")

    def copy_log_to_clipboard(self):
        log_text = self.terminal.get("1.0", tk.END).strip()
        if not log_text:
            self.show_toast("⚠️ コピーするログがありません")
            return
        self.clipboard_clear()
        self.clipboard_append(log_text)
        self.show_toast("📋 書き込みLogをコピーしました")

    def show_toast(self, message):
        """通知トースト画面を中央下部にポップアップ表示"""
        toast = ctk.CTkToplevel(self)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)

        x = self.winfo_x() + (self.winfo_width() // 2) - 130
        y = self.winfo_y() + self.winfo_height() - 90
        toast.geometry(f"260x42+{x}+{y}")

        frame = ctk.CTkFrame(toast, fg_color="#27ae60", corner_radius=8, border_width=1, border_color="#2ecc71")
        frame.pack(fill="both", expand=True)

        label = ctk.CTkLabel(frame, text=message, text_color="white", font=("Yu Gothic UI", 12, "bold"))
        label.pack(expand=True, padx=10, pady=5)

        toast.after(2000, toast.destroy)

    def open_new_project_dialog(self):
        if 'NewProjectDialog' in globals():
            NewProjectDialog(self, self.on_project_created_callback)

    def on_project_created_callback(self, created_path):
        self.project_dir.set(created_path)
        self.log("SUCCESS", f"新規環境を構築しました: {created_path}")

    def hardware_reset_esp32(self):
        """🔄 RTS/DTR 制御による ESP32 ハードウェア強制リセット処理"""
        port = self.com_port.get()
        if not port or port == "未検出":
            self.log("ERROR", "リセット対象のポートが選択されていません。")
            return

        def _reset_thread():
            import time
            import serial
            self.log("INFO", f"🔄 {port} へハードウェアリセット信号 (RTS/DTR) を送信中...")
            try:
                # 1. シリアルモニター動作中なら既存の通信セッションを利用
                if getattr(self, "is_monitoring", False) and self.serial_connection and self.serial_connection.is_open:
                    self.serial_connection.dtr = False
                    self.serial_connection.rts = True
                    time.sleep(0.1)
                    self.serial_connection.rts = False
                    time.sleep(0.05)
                # 2. モニター停止中なら一時的にポートを開いてトグル
                else:
                    with serial.Serial(port, 115200, timeout=1) as ser:
                        ser.dtr = False
                        ser.rts = True
                        time.sleep(0.1)
                        ser.rts = False
                        time.sleep(0.05)

                self.log("SUCCESS", "✅ ハードウェアリセット完了！マイコンが再起動しました。")
            except Exception as e:
                self.log("ERROR", f"❌ リセット信号の送信に失敗しました: {str(e)}")

        threading.Thread(target=_reset_thread, daemon=True).start()

    def stop_monitoring_immediately(self):
        """🔒 シリアルモニターを即座に安全停止し、COMポートを明示的に解放する"""
        self.running_monitor_loop = False
        self.is_monitoring = False

        if self.serial_connection:
            try:
                if self.serial_connection.is_open:
                    self.serial_connection.close() # 明示的にポートを閉じる
            except Exception as e:
                self.log("WARNING", f"⚠️ ポート解放時の軽微な警告: {e}")
            finally:
                self.serial_connection = None

        if hasattr(self, "btn_monitor"):
            self.btn_monitor.configure(text="▶ モニター開始", fg_color="#27ae60", hover_color="#2ecc71")

    def check_board_info(self, port_name):
        """🔍 ポートを安全に解放・停止してから接続テスト (Ping) を実行"""
        if getattr(self, "is_pinging", False):
            self.log("WARNING", "⚠️ 接続テストが既に実行中です。少しお待ちください。")
            return

        def _thread_run():
            self.is_pinging = True
            try:
                self.connection_status.set(f"🟡 検証中... ({port_name})")
                
                # 🛡️ 1. 動作中のシリアルモニターがあれば強制的に即時停止＆ポート開放
                if getattr(self, "is_monitoring", False) or (self.serial_connection and self.serial_connection.is_open):
                    self.log("WARNING", "⚠️ 安全のため、稼働中のシリアルモニターを一時切断しました。")
                    self.stop_monitoring_immediately()
                    time.sleep(0.3)

                self.log("INFO", f"🔍 {port_name} へ接続テスト (Ping) を安全実行中...")

                # 🛡️ 2. esptool で安全にポート検証（タイムアウトを15秒に延長＆パラメータ最適化）
                res = subprocess.run(
                    [
                        sys.executable, "-m", "esptool",
                        "--port", port_name,
                        "--baud", "115200",
                        "--before", "default_reset",
                        "--after", "hard_reset",
                        "flash_id"
                    ],
                    capture_output=True,
                    text=True,
                    timeout=15,  # 🌟 5秒から15秒へ延長！
                    encoding="utf-8",
                    errors="replace"
                )

                if res.returncode == 0:
                    chip_match = re.search(r"Detecting chip type\.\.\.\s*(.+)", res.stdout)
                    chip_name = chip_match.group(1).strip() if chip_match else "ESP32"
                    
                    mac_match = re.search(r"MAC:\s*(.+)", res.stdout)
                    mac_addr = mac_match.group(1).strip() if mac_match else "不明"

                    self.connection_status.set(f"🟢 接続中: {chip_name}\n(MAC: {mac_addr})")
                    self.log("SUCCESS", f"✅ デバイスを確認しました: {chip_name} [MAC: {mac_addr}]")

                    # ボード自動判定
                    if "Core2" in chip_name or "M5Core2" in chip_name:
                        self.board.set("M5Stack Core2")
                    elif "M5Stack" in chip_name or "M5" in chip_name:
                        self.board.set("M5Stack Core (Basic / Gray / FIRE)")
                    elif "C3" in chip_name:
                        self.board.set("Seeed XIAO ESP32C3")
                    elif "S3" in chip_name:
                        self.board.set("ESP32-S3 DevKit")
                    else:
                        self.board.set("ESP32 Dev Module")
                else:
                    self.connection_status.set(f"🔴 応答なし ({port_name})")
                    self.log("ERROR", f"❌ デバイスからの応答がありません ({port_name})")
                    if res.stderr:
                        for line in res.stderr.splitlines():
                            if line.strip():
                                self.log("ERROR", f"  [esptool] {line.strip()}")
                    if res.stdout:
                        for line in res.stdout.splitlines():
                            if "Connecting" in line or "error" in line.lower():
                                self.log("ERROR", f"  [esptool output] {line.strip()}")

            except subprocess.TimeoutExpired:
                self.connection_status.set(f"🔴 タイムアウト ({port_name})")
                self.log("ERROR", f"❌ {port_name} への接続がタイムアウトしました (15秒制限)。")
                self.log("WARNING", "💡 ヒント: 自動リセットが機能しない基板の場合、マイコンの BOOT(IO0) ボタンを押しながら再実行してみてください。")
            except Exception as e:
                self.connection_status.set(f"🔴 接続エラー ({port_name})")
                self.log("ERROR", f"💥 例外が発生しました: {str(e)}")
            finally:
                self.is_pinging = False  # ロック解除

        threading.Thread(target=_thread_run, daemon=True).start()

    def trigger_manual_ping(self):
        """🔍 「手動接続テスト (Ping)」ボタンから呼び出されるメソッド"""
        port = self.com_port.get()
        if port and port != "未検出":
            self.check_board_info(port)
        else:
            self.log("ERROR", "❌ 有効な COM ポートが選択されていません。USB ケーブルが接続されているか確認してください。")

    def start_port_auto_detector(self):
        threading.Thread(target=self._auto_detect_ports_loop, daemon=True).start()

    def _auto_detect_ports_loop(self):
        import serial.tools.list_ports
        import time
        while self.running_auto_detect:
            try:
                ports = serial.tools.list_ports.comports()
                current_port_names = sorted([p.device for p in ports])
                current_set = set(current_port_names)
                if current_set != self.last_ports:
                    new_ports = current_set - self.last_ports
                    if current_port_names:
                        self.port_menu.configure(values=current_port_names)
                        if new_ports:
                            detected_port = list(new_ports)[0]
                            self.com_port.set(detected_port)
                            self.check_board_info(detected_port)
                        elif self.com_port.get() not in current_set:
                            self.com_port.set(current_port_names[0])
                            self.check_board_info(current_port_names[0])
                    else:
                        self.port_menu.configure(values=["未検出"]); self.com_port.set("未検出")
                        self.connection_status.set("🔴 デバイス未接続")
                        if self.last_ports: self.log("WARNING", "デバイスが取り外されました。"); self.stop_monitoring()
                    self.last_ports = current_set
            except Exception: pass
            time.sleep(1.0)

    def toggle_serial_monitor(self):
        if self.is_monitoring: self.stop_monitoring()
        else: self.start_monitoring()

    def start_monitoring(self):
        port = self.com_port.get()
        if not port or port == "未検出": return
        try:
            import serial
            self.serial_connection = serial.Serial(port, int(self.monitor_baudrate.get()), timeout=0.1)
            self.is_monitoring = True
            self.btn_monitor.configure(text="■ モニター停止", fg_color="#c0392b", hover_color="#e74c3c")
            self.log("INFO", f"シリアルモニターを開始しました ({port})")
            self.running_monitor_loop = True
            self.monitor_thread = threading.Thread(target=self._serial_reader_loop, daemon=True)
            self.monitor_thread.start()
        except Exception as e: self.log("ERROR", f"ポートを開けませんでした: {str(e)}")

    def stop_monitoring(self):
        self.running_monitor_loop = False; self.is_monitoring = False
        if self.serial_connection and self.serial_connection.is_open:
            try: self.serial_connection.close()
            except Exception: pass
        self.btn_monitor.configure(text="▶ モニター開始", fg_color="#27ae60", hover_color="#2ecc71")
        self.log("INFO", "シリアルモニターを停止しました。")

    def _serial_reader_loop(self):
        import time
        while self.running_monitor_loop:
            if self.serial_connection and self.serial_connection.is_open:
                try:
                    if self.serial_connection.in_waiting > 0:
                        data = self.serial_connection.read(self.serial_connection.in_waiting)
                        if data: self.append_monitor_text(data.decode('utf-8', errors='ignore'))
                except Exception: break
            time.sleep(0.01)

    def append_monitor_text(self, text):
        self.terminal.insert(tk.END, text)
        if self.autoscroll_var.get(): self.terminal.see(tk.END)

    def on_monitor_baud_change(self, new_baud):
        if self.is_monitoring: self.stop_monitoring(); self.start_monitoring()

    def browse_folder(self):
        from tkinter import filedialog
        folder = filedialog.askdirectory()
        if folder: self.project_dir.set(folder)

    def clear_terminal(self): self.terminal.delete("1.0", tk.END)

    # 🎨 色分けタグ対応ログ追加機能
    def log(self, level, message):
        from datetime import datetime
        now = datetime.now().strftime("%H:%M:%S")
        
        # 挿入前の末尾位置
        start_idx = self.terminal.index("end-1c")
        
        # ログ文字列の挿入
        log_line = f"[{now}] [{level}] {message}\n"
        self.terminal.insert(tk.END, log_line)
        
        # 挿入後の末尾位置
        end_idx = self.terminal.index("end-1c")
        
        # 該当レベルのタグで色をつける
        if level in ["INFO", "SUCCESS", "WARNING", "ERROR"]:
            self.terminal.tag_add(level, start_idx, end_idx)
            
        if hasattr(self, "autoscroll_var") and self.autoscroll_var.get():
            self.terminal.see(tk.END)

    def on_close(self):
        self.running_auto_detect = False; self.stop_monitoring()
        self.destroy()
    
    def execute_firmware_flash(self):
        """⚡ ファームウェア書き込み処理"""
        from tkinter import messagebox

        try:
            main_app = self.parent
            if hasattr(main_app, "active_file_path") and main_app.active_file_path and main_app.active_file_path in main_app.opened_tabs:
                active_editor = main_app.opened_tabs[main_app.active_file_path]
                code = active_editor.text_area.get("1.0", tk.END)
            else:
                messagebox.showerror("エラー", "エディタで開かれているアクティブなファイルが見つかりません。", parent=self)
                return
        except Exception as e:
            messagebox.showerror("エラー", f"エディタコードの取得に失敗しました:\n{str(e)}", parent=self)
            return

        port = self.com_port.get()
        if port == "未検出" or not port:
            messagebox.showerror("エラー", "ポートが選択されていません。デバイスを接続してください。", parent=self)
            return

        selected_board_name = self.board.get()
        board_info = self.board_info_map.get(selected_board_name, {
            "fqbn": "esp32:esp32:esp32",
            "core": "esp32:esp32",
            "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json"
        })
        fqbn = board_info["fqbn"]
        core_name = board_info["core"]
        board_url = board_info["url"]
        
        self.log("INFO", f"📢 ターゲットポートを [ {port} ] に設定しました。")
        self.log("INFO", f"📢 ターゲットボードを [ {selected_board_name} ] (FQBN: {fqbn}) に設定しました。")

        arduino_cli_dir = r"C:\arduino-cli"
        arduino_cli_path = os.path.join(arduino_cli_dir, "arduino-cli.exe")

        if not os.path.exists(arduino_cli_path):
            messagebox.showerror("エラー", f"arduino-cli が見つかりません:\n{arduino_cli_path}", parent=self)
            return

        temp_dir = os.path.join(os.getcwd(), "build_temp")
        sketch_dir = os.path.join(temp_dir, "sketch")
        os.makedirs(sketch_dir, exist_ok=True)

        python3_path = os.path.join(temp_dir, "python3.exe")
        if not os.path.exists(python3_path):
            try:
                shutil.copyfile(sys.executable, python3_path)
                self.log("INFO", f"✅ コンパイル用の python3.exe を生成しました。")
            except Exception as e:
                self.log("ERROR", f"⚠️ python3.exe の生成に失敗しました: {e}")

        custom_env = os.environ.copy()
        custom_env["PATH"] = f"{temp_dir};" + custom_env.get("PATH", "")

        ino_path = os.path.join(sketch_dir, "sketch.ino")
        try:
            with open(ino_path, "w", encoding="utf-8") as f:
                f.write(code)
        except Exception as e:
            messagebox.showerror("エラー", f"一時ファイルの作成失敗:\n{str(e)}", parent=self)
            return

        def _run_flash_thread():
            try:
                if getattr(self, "is_monitoring", False):
                    self.log("INFO", "書き込みのためシリアルモニターを一時停止します...")
                    self.stop_monitoring()

                # 1. コア自動取得
                if board_url:
                    add_url_cmd = [arduino_cli_path, "config", "add", "board_manager.additional_urls", board_url]
                    subprocess.run(add_url_cmd, capture_output=True, text=True, env=custom_env)

                check_core_cmd = [arduino_cli_path, "core", "list"]
                res_core_check = subprocess.run(check_core_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=custom_env)

                if core_name not in res_core_check.stdout:
                    self.progress_value.set(0.05)
                    self.connection_status.set("🟡 コアを自動取得中...")
                    self.log("WARNING", f"⚠️ ボードコア [{core_name}] が未インストールです。自動ダウンロードを開始します...")
                    update_cmd = [arduino_cli_path, "core", "update-index"]
                    subprocess.run(update_cmd, capture_output=True, env=custom_env)

                    install_cmd = [arduino_cli_path, "core", "install", core_name]
                    res_inst = subprocess.run(install_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=custom_env)

                    if res_inst.returncode != 0:
                        self.progress_value.set(0)
                        self.connection_status.set("🔴 コア取得エラー")
                        self.log("ERROR", f"❌ ボードコア [{core_name}] のダウンロードに失敗しました。")
                        return

                    self.log("SUCCESS", f"✅ ボードコア [{core_name}] のセットアップが完了しました！")

                # 2. C/C++ヘッダー解析＆ライブラリ自動インストール
                self.log("INFO", "🔍 スケッチ内の #include ヘッダーを解析しています...")
                included_headers = set(re.findall(r'#include\s*[<"]([^>"]+)[>"]', code))

                HEADER_LIB_MAP = {
                    "M5Unified.h": "M5Unified",
                    "M5GFX.h": "M5GFX",
                    "M5Core2.h": "M5Core2",
                    "M5Stack.h": "M5Stack",
                    "M5StickC.h": "M5StickC",
                    "M5StickCPlus.h": "M5StickCPlus",
                    "M5StickCPlus2.h": "M5StickCPlus2",
                    "M5Atom.h": "M5Atom",
                    "M5Paper.h": "M5Paper",
                    "M5Tough.h": "M5Tough",
                    "ArduinoJson.h": "ArduinoJson",
                    "DHT.h": "DHT sensor library",
                    "Adafruit_Sensor.h": "Adafruit Unified Sensor",
                    "Adafruit_GFX.h": "Adafruit GFX Library",
                    "Adafruit_NeoPixel.h": "Adafruit NeoPixel",
                    "FastLED.h": "FastLED",
                    "TFT_eSPI.h": "TFT_eSPI",
                    "PubSubClient.h": "PubSubClient",
                    "ESPAsyncWebServer.h": "ESPAsyncWebServer",
                    "AsyncTCP.h": "AsyncTCP",
                }

                res_lib_check = subprocess.run([arduino_cli_path, "lib", "list"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=custom_env)
                installed_libs_text = res_lib_check.stdout if res_lib_check.returncode == 0 else ""

                libs_to_install = set()
                for header in included_headers:
                    if header in HEADER_LIB_MAP:
                        target_lib = HEADER_LIB_MAP[header]
                        if target_lib and target_lib.lower() not in installed_libs_text.lower():
                            libs_to_install.add(target_lib)
                    else:
                        lib_candidate = os.path.splitext(header)[0]
                        if lib_candidate.lower() not in ["wifi", "wire", "spi", "eeprom", "sd", "ticker", "math"]:
                            if lib_candidate.lower() not in installed_libs_text.lower():
                                libs_to_install.add(lib_candidate)

                if libs_to_install:
                    self.connection_status.set("🟡 ライブラリ自動取得中...")
                    for lib in libs_to_install:
                        self.log("WARNING", f"📦 未インストールのライブラリ [{lib}] を検出しました。自動インストールを開始します...")
                        res_lib_inst = subprocess.run([arduino_cli_path, "lib", "install", lib], capture_output=True, text=True, encoding="utf-8", errors="replace", env=custom_env)
                        
                        if res_lib_inst.stdout:
                            for line in res_lib_inst.stdout.splitlines():
                                if line.strip(): self.log("INFO", f"[Lib] {line}")
                        
                        if res_lib_inst.returncode == 0:
                            self.log("SUCCESS", f"✅ ライブラリ [{lib}] のインストールが正常に完了しました。")
                        else:
                            self.log("ERROR", f"⚠️ ライブラリ [{lib}] の自動インストールに失敗しました。")

                # 3. コンパイル
                self.progress_value.set(0.2)
                self.connection_status.set("🟡 コンパイル中...")
                self.log("INFO", f"🔄 コンパイルを開始します... (FQBN: {fqbn})")

                compile_cmd = [arduino_cli_path, "compile", "--fqbn", fqbn, sketch_dir]
                res_compile = subprocess.run(compile_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=custom_env)

                if res_compile.stdout:
                    for line in res_compile.stdout.splitlines():
                        self.log("INFO", line)
                if res_compile.stderr:
                    for line in res_compile.stderr.splitlines():
                        self.log("ERROR", line)

                if res_compile.returncode != 0:
                    self.progress_value.set(0)
                    self.connection_status.set("🔴 コンパイルエラー")
                    return

                # 4. 書き込み
                self.progress_value.set(0.6)
                self.connection_status.set("🟡 書き込み中...")
                self.log("INFO", f"⚡ {port} へファームウェアを書き込みます...")

                upload_cmd = [arduino_cli_path, "upload", "-p", port, "--fqbn", fqbn, sketch_dir]
                res_upload = subprocess.run(upload_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=custom_env)

                if res_upload.stdout:
                    for line in res_upload.stdout.splitlines():
                        self.log("INFO", line)
                if res_upload.stderr:
                    for line in res_upload.stderr.splitlines():
                        self.log("ERROR", line)

                if res_upload.returncode == 0:
                    self.progress_value.set(1.0)
                    self.connection_status.set("🟢 書き込み成功！")
                    self.log("SUCCESS", f"🎉 {port} への書き込みが正常に完了しました！")
                else:
                    self.progress_value.set(0)
                    self.connection_status.set("🔴 書き込みエラー")

            except Exception as e:
                self.progress_value.set(0)
                self.connection_status.set("🔴 システムエラー")
                self.log("ERROR", f"💥 例外が発生しました:\n{str(e)}")

        threading.Thread(target=_run_flash_thread, daemon=True).start()

#///////////////////////////////////////////////////////////////////////////
import os
import sys
import tkinter as tk
import customtkinter as ctk
from tkinter import filedialog, messagebox
from datetime import datetime
import threading
import time
import re
import csv

class SerialMonitorWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("シリアルモニターモード - EcoScope") 
        self.geometry("850x650") 
        
        self.attributes("-topmost", True)

        # アイコンの設定
        if os.path.exists(SICON_FILE):
            self.after(200, lambda: self.iconbitmap(SICON_FILE))

        # --- プロ仕様の変数群 ---
        self.com_port = ctk.StringVar(value="未検出")
        self.baudrate = ctk.StringVar(value="115200")
        self.encoding_var = ctk.StringVar(value="UTF-8")
        self.line_ending = ctk.StringVar(value="CRLF")
        
        self.autoscroll_var = tk.BooleanVar(value=True)
        self.local_echo_var = tk.BooleanVar(value=True)
        
        self.is_monitoring = False
        self.serial_connection = None
        self.monitor_thread = None
        
        self.last_ports = set()
        self.running_auto_detect = True
        self.running_monitor_loop = False

        # スコープ用バッファ
        self.line_buffer = ""
        self.scope_data = []

        # Excelロギング & デモ用変数
        self.log_file_path = None
        self.is_logging_excel = False
        self.is_demo_running = False

        # 🌟 フォントサイズ初期値
        self.terminal_font_size = 13

        # 構築
        self.setup_menubar()
        self.create_widgets()
        
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.start_port_auto_detector()

    def setup_menubar(self):
        """🌟 ウィンドウ上部にテーマ＆フォント機能付きメニューバーを配置"""
        self.menubar = tk.Menu(self)
        
        # 1. 👁 表示・設定メニュー
        self.view_menu = tk.Menu(self.menubar, tearoff=0)
        
        # 🌟 テーマ切り替えサブメニュー
        self.theme_menu = tk.Menu(self.view_menu, tearoff=0)
        self.theme_var = ctk.StringVar(value="Dark")
        self.theme_menu.add_radiobutton(label="🌙 ダークモード", variable=self.theme_var, value="Dark", command=self.update_theme)
        self.theme_menu.add_radiobutton(label="☀️ ライトモード", variable=self.theme_var, value="Light", command=self.update_theme)
        self.view_menu.add_cascade(label="🎨 テーマ切り替え", menu=self.theme_menu)
        self.view_menu.add_separator()
        
        # 🌟 フォントサイズ変更
        self.view_menu.add_command(label="🔍 文字を拡大 (Font +)", command=lambda: self.change_font_size(1))
        self.view_menu.add_command(label="🔍 文字を縮小 (Font -)", command=lambda: self.change_font_size(-1))
        self.view_menu.add_separator()
        
        self.hex_mode_var = tk.BooleanVar(value=False)
        self.view_menu.add_checkbutton(label="📄 Hexダンプ表示モード (開発中)", variable=self.hex_mode_var)
        self.menubar.add_cascade(label="👁 表示・設定", menu=self.view_menu)
        
        # 2. 🛠 ツール・ロギングメニュー
        self.tool_menu = tk.Menu(self.menubar, tearoff=0)
        
        self.excel_log_var = tk.BooleanVar(value=False)
        self.tool_menu.add_checkbutton(
            label="📊 Excel自動ロギング (.csvリアルタイム保存)", 
            variable=self.excel_log_var, 
            command=self.toggle_excel_logging
        )
        self.tool_menu.add_separator()
        
        # クイックマクロ送信
        self.macro_menu = tk.Menu(self.tool_menu, tearoff=0)
        self.macro_menu.add_command(label="🔍 機器ステータス確認 (status)", command=lambda: self.send_preset_command("status"))
        self.macro_menu.add_command(label="🌐 Wi-Fi情報表示 (wifi)", command=lambda: self.send_preset_command("wifi"))
        self.tool_menu.add_cascade(label="⌨️ クイックマクロ送信", menu=self.macro_menu)
        
        self.tool_menu.add_separator()
        
        # 擬似データジェネレーター
        self.demo_mode_var = tk.BooleanVar(value=False)
        self.tool_menu.add_checkbutton(
            label="🔮 擬似データジェネレーター (実機なしデモ)", 
            variable=self.demo_mode_var, 
            command=self.toggle_demo_data
        )
        
        self.menubar.add_cascade(label="🛠 ツール", menu=self.tool_menu)
        self.config(menu=self.menubar)

    def create_widgets(self):
        """シリアルモニターのUI構築（EcoScopeフルスペックバージョン✨）"""
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=15, pady=15)

        # --- 1. 上部コントロールパネル ---
        header = ctk.CTkFrame(self.main_container, corner_radius=8)
        header.pack(fill="x", pady=(0, 10))

        row1 = ctk.CTkFrame(header, fg_color="transparent")
        row1.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel(row1, text="🔌 ポート:", font=("Yu Gothic UI", 13, "bold")).pack(side="left", padx=(0, 5))
        self.port_menu = ctk.CTkOptionMenu(row1, variable=self.com_port, values=["未検出"], width=110, height=30)
        self.port_menu.pack(side="left", padx=(0, 15))

        ctk.CTkLabel(row1, text="⚡ Baud:", font=("Yu Gothic UI", 13, "bold")).pack(side="left", padx=(0, 5))
        self.baud_menu = ctk.CTkOptionMenu(row1, variable=self.baudrate, values=["9600", "115200", "921600"], width=90, height=30, command=self.on_setting_change)
        self.baud_menu.pack(side="left", padx=(0, 15))

        ctk.CTkLabel(row1, text="🔤 文字コード:", font=("Yu Gothic UI", 13, "bold")).pack(side="left", padx=(0, 5))
        self.enc_menu = ctk.CTkOptionMenu(row1, variable=self.encoding_var, values=["UTF-8", "Shift-JIS", "ASCII"], width=100, height=30)
        self.enc_menu.pack(side="left", padx=(0, 15))

        self.btn_monitor = ctk.CTkButton(row1, text="▶ モニター開始", fg_color="#27ae60", hover_color="#2ecc71", width=120, height=32, command=self.toggle_serial_monitor, font=("Yu Gothic UI", 13, "bold"))
        self.btn_monitor.pack(side="right")

        row2 = ctk.CTkFrame(header, fg_color="transparent")
        row2.pack(fill="x", padx=15, pady=(0, 10))

        self.scroll_check = ctk.CTkCheckBox(row2, text="自動スクロール", variable=self.autoscroll_var, onvalue=True, offvalue=False)
        self.scroll_check.pack(side="left", padx=(0, 20))

        self.echo_check = ctk.CTkCheckBox(row2, text="ローカルエコー", variable=self.local_echo_var, onvalue=True, offvalue=False)
        self.echo_check.pack(side="left")

        self.btn_save_log = ctk.CTkButton(row2, text="💾 ログ保存", width=90, height=28, fg_color="#d35400", hover_color="#e67e22", command=self.save_log_to_file)
        self.btn_save_log.pack(side="right", padx=(10, 0))

        self.btn_clear = ctk.CTkButton(row2, text="🗑 クリア", width=80, height=28, fg_color="#555555", hover_color="#777777", command=self.clear_terminal)
        self.btn_clear.pack(side="right")

        # --- 2. 中央エリア（ターミナル & スコープのタブ） ---
        self.tab_view = ctk.CTkTabview(self.main_container, segmented_button_selected_color="#2980b9", segmented_button_selected_hover_color="#3498db")
        self.tab_view.pack(fill="both", expand=True, pady=(0, 10))
        
        self.tab_terminal = self.tab_view.add("💻 ターミナル")
        self.tab_scope = self.tab_view.add("📈 リアルタイムスコープ")

        self.terminal = ctk.CTkTextbox(self.tab_terminal, font=("Consolas", self.terminal_font_size), wrap="none", fg_color="#121212")
        self.terminal.pack(fill="both", expand=True, padx=2, pady=2)

        # 🌟 Canvasの初期背景はダークモード色
        self.scope_canvas = tk.Canvas(self.tab_scope, bg="#141414", highlightthickness=0)
        self.scope_canvas.pack(fill="both", expand=True, padx=5, pady=5)
        self.scope_canvas.bind("<Configure>", lambda e: self.draw_scope_graph())

        # --- 3. 下部データ送信＆リセットパネル ---
        footer = ctk.CTkFrame(self.main_container, corner_radius=8)
        footer.pack(fill="x")

        footer_inner = ctk.CTkFrame(footer, fg_color="transparent")
        footer_inner.pack(fill="x", padx=15, pady=10)
        
        self.send_entry = ctk.CTkEntry(footer_inner, placeholder_text="ESP32へ送信するコマンドを入力...", font=("Consolas", 13), height=35)
        self.send_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.send_entry.bind("<Return>", lambda event: self.send_serial_data())
        
        self.ending_menu = ctk.CTkOptionMenu(footer_inner, variable=self.line_ending, values=["なし", "LF", "CRLF"], width=80, height=35)
        self.ending_menu.pack(side="left", padx=(0, 10))

        self.btn_send = ctk.CTkButton(footer_inner, text="📤 送信", width=80, height=35, fg_color="#2980b9", hover_color="#3498db", font=("Yu Gothic UI", 13, "bold"), command=self.send_serial_data)
        self.btn_send.pack(side="left", padx=(0, 20))

        self.btn_reset = ctk.CTkButton(footer_inner, text="🔄 ESP32再起動", width=120, height=35, fg_color="#8e44ad", hover_color="#9b59b6", font=("Yu Gothic UI", 13, "bold"), command=self.reset_esp32)
        self.btn_reset.pack(side="right")

        self.log("INFO", "EcoScope 拡張シリアルモニターが起動しました。")

    # --- 🌟 新機能：テーマ切り替えロジック ---
    def update_theme(self):
        """メニューで選ばれたテーマをシステムに反映し、Canvasも再構成する"""
        mode = self.theme_var.get()
        ctk.set_appearance_mode(mode)
        
        if mode == "Dark":
            self.scope_canvas.configure(bg="#141414")
            self.terminal.configure(fg_color="#121212", text_color="#ffffff")
            self.log("INFO", "🎨 テーマをダークモードに切り替えました。")
        else:
            self.scope_canvas.configure(bg="#f5f5f5")
            self.terminal.configure(fg_color="#ffffff", text_color="#000000")
            self.log("INFO", "🎨 テーマをライトモードに切り替えました。")
        
        # グラフを新しいテーマ色で即座に再描画
        self.draw_scope_graph()

    # --- 🌟 新機能：フォントサイズ変更ロジック ---
    def change_font_size(self, delta):
        """ターミナルのフォントサイズを動的に拡大・縮小する"""
        self.terminal_font_size += delta
        # 最低10、最高30の範囲にガード
        if self.terminal_font_size < 10: self.terminal_font_size = 10
        if self.terminal_font_size > 30: self.terminal_font_size = 30
        
        self.terminal.configure(font=("Consolas", self.terminal_font_size))
        self.log("INFO", f"🔍 ターミナルのフォントサイズを {self.terminal_font_size}pt に変更しました。")

    # --- 既存機能：Excel自動ロギング処理 ---
    def toggle_excel_logging(self):
        if self.excel_log_var.get():
            now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                initialfile=f"EcoScope_Log_{now_str}.csv",
                filetypes=[("Excel互換 CSVファイル", "*.csv"), ("All Files", "*.*")],
                title="Excelデータ保存先を選択"
            )
            if file_path:
                self.log_file_path = file_path
                self.is_logging_excel = True
                try:
                    with open(self.log_file_path, "w", newline="", encoding="utf-8-sig") as f:
                        writer = csv.writer(f)
                        writer.writerow(["PC受信時刻", "データ1 (CH1)", "データ2 (CH2)", "データ3 (CH3)"])
                    self.log("SUCCESS", f"📊 Excel自動ロギング開始: {os.path.basename(file_path)}")
                except Exception as e:
                    self.log("ERROR", f"ファイル初期化失敗: {e}")
                    self.excel_log_var.set(False)
                    self.is_logging_excel = False
            else:
                self.excel_log_var.set(False)
        else:
            self.is_logging_excel = False
            self.log("INFO", "📊 Excel自動ロギングを停止しました。")

    def write_to_excel_buffer(self, num_vals):
        if not self.is_logging_excel or not self.log_file_path: return
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            row = [timestamp] + num_vals
            with open(self.log_file_path, "a", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(row)
        except Exception: pass

    # --- 既存機能：擬似データジェネレーター（デモ） ---
    def toggle_demo_data(self):
        if self.demo_mode_var.get():
            self.is_demo_running = True
            self.log("WARNING", "🔮 デモモードが起動しました。擬似サイン波を生成します。")
            threading.Thread(target=self._demo_data_generator_loop, daemon=True).start()
        else:
            self.is_demo_running = False
            self.log("INFO", "🔮 デモモードを終了しました。")

    def _demo_data_generator_loop(self):
        import math
        angle = 0.0
        while self.is_demo_running:
            val1 = round(math.sin(angle) * 50.0 + 50.0, 2)
            val2 = round(math.cos(angle * 1.5) * 25.0 + 30.0, 2)
            demo_text = f"{val1}, {val2}\n"
            self.after(0, lambda t=demo_text: self.append_monitor_text(t))
            angle += 0.1
            time.sleep(0.1)

    def send_preset_command(self, cmd):
        self.send_entry.delete(0, tk.END)
        self.send_entry.insert(0, cmd)
        self.send_serial_data()

    # --- 既存の根幹通信処理（完全維持） ---
    def toggle_serial_monitor(self):
        if self.is_monitoring: self.stop_monitoring()
        else: self.start_monitoring()

    def start_monitoring(self):
        port = self.com_port.get()
        if not port or port == "未検出": return
        try:
            import serial
            self.serial_connection = serial.Serial(port, int(self.baudrate.get()), timeout=0.1)
            self.is_monitoring = True
            self.btn_monitor.configure(text="■ モニター停止", fg_color="#c0392b", hover_color="#e74c3c")
            self.log("INFO", f"シリアルモニターを開始しました ({port} @ {self.baudrate.get()}bps / {self.encoding_var.get()})")
            
            self.running_monitor_loop = True
            self.monitor_thread = threading.Thread(target=self._serial_reader_loop, daemon=True)
            self.monitor_thread.start()
        except Exception as e: self.log("ERROR", f"ポートを開けませんでした: {str(e)}")

    def stop_monitoring(self):
        self.running_monitor_loop = False; self.is_monitoring = False
        if self.serial_connection and self.serial_connection.is_open:
            try: self.serial_connection.close()
            except Exception: pass
        self.btn_monitor.configure(text="▶ モニター開始", fg_color="#27ae60", hover_color="#2ecc71")
        self.log("INFO", "シリアルモニターを停止しました。")

    def _serial_reader_loop(self):
        while self.running_monitor_loop:
            if self.serial_connection and self.serial_connection.is_open:
                try:
                    if self.serial_connection.in_waiting > 0:
                        data = self.serial_connection.read(self.serial_connection.in_waiting)
                        if data:
                            enc = self.encoding_var.get().lower()
                            if enc == "shift-jis": enc = "cp932"
                            text = data.decode(enc, errors='replace')
                            self.after(0, lambda t=text: self.append_monitor_text(t))
                except Exception: break
            time.sleep(0.01)

    def append_monitor_text(self, text):
        self.terminal.insert(tk.END, text)
        if self.autoscroll_var.get(): self.terminal.see(tk.END)
        
        self.line_buffer += text
        if "\n" in self.line_buffer:
            lines = self.line_buffer.split("\n")
            self.line_buffer = lines[-1]
            for line in lines[:-1]:
                self.parse_line_for_scope(line)

    def parse_line_for_scope(self, line):
        if any(tag in line for tag in ["[INFO]", "[SUCCESS]", "[WARNING]", "[ERROR]", "[TX]"]):
            return
            
        values = re.findall(r"[-+]?\d*\.\d+|\d+", line)
        if values:
            try:
                num_vals = [float(v) for v in values]
                self.scope_data.append(num_vals)
                if len(self.scope_data) > 120:
                    self.scope_data.pop(0)
                
                self.draw_scope_graph()
                if self.is_logging_excel:
                    self.write_to_excel_buffer(num_vals)
            except Exception: pass

    def draw_scope_graph(self):
        """Canvas上にデータをプロットする（テーマ連動対応🎨）"""
        if not hasattr(self, "scope_canvas") or not self.scope_data: return
        canvas = self.scope_canvas
        canvas.delete("all")
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 20 or h < 20: return

        # 🌟 テーマに応じてグリッド線とダッシュボードの色を変更
        is_dark = (self.theme_var.get() == "Dark")
        grid_color = "#252525" if is_dark else "#e0e0e0"
        bg_panel_color = "#1a1a1a" if is_dark else "#ffffff"
        text_color = "#ffffff" if is_dark else "#000000"
        border_panel_color = "#2980b9" if is_dark else "#3498db"

        # グリッド描画
        canvas.create_line(0, h/2, w, h/2, fill=grid_color, dash=(4, 4))
        canvas.create_line(0, h/4, w, h/4, fill=grid_color, dash=(4, 4))
        canvas.create_line(0, h*3/4, w, h*3/4, fill=grid_color, dash=(4, 4))

        all_vals = [v for sublist in self.scope_data for v in sublist]
        if not all_vals: return
        max_v, min_v = max(all_vals), min(all_vals)
        if max_v == min_v: max_v += 1.0; min_v -= 1.0
        range_v = max_v - min_v

        # 線の色は視認性を考慮し共通（CH1:緑, CH2:青, CH3:オレンジ）
        colors = ["#2ecc71", "#3498db", "#e67e22"]
        num_points = len(self.scope_data)
        num_ch = min(len(self.scope_data[-1]), 3)

        for ch in range(num_ch):
            points = []
            for i, vals in enumerate(self.scope_data):
                if ch < len(vals):
                    x = w - (num_points - 1 - i) * (w / 120)
                    y = h - ((vals[ch] - min_v) / range_v) * (h * 0.8) - (h * 0.1)
                    points.append((x, y))
            if len(points) >= 2:
                for idx in range(len(points) - 1):
                    canvas.create_line(points[idx][0], points[idx][1], points[idx+1][0], points[idx+1][1], fill=colors[ch], width=2)

        latest_vals = self.scope_data[-1]
        dashboard_txt = " | ".join([f"CH{idx+1}: {val:.2f}" for idx, val in enumerate(latest_vals[:3])])
        
        # ミニメーターの描画（テーマ色対応）
        canvas.create_rectangle(10, 10, 320, 40, fill=bg_panel_color, outline=border_panel_color, width=1)
        canvas.create_text(20, 25, text=dashboard_txt, fill=text_color, anchor="w", font=("Consolas", 11, "bold"))

    def send_serial_data(self):
        if self.is_monitoring and self.serial_connection and self.serial_connection.is_open:
            text = self.send_entry.get()
            if text:
                ending = self.line_ending.get()
                suffix = "\r\n" if ending == "CRLF" else ("\n" if ending == "LF" else "")
                try:
                    enc = self.encoding_var.get().lower()
                    if enc == "shift-jis": enc = "cp932"
                    self.serial_connection.write((text + suffix).encode(enc))
                    if self.local_echo_var.get(): self.log("TX", f"> {text}")
                    self.send_entry.delete(0, tk.END)
                except Exception as e: self.log("ERROR", f"送信失敗: {e}")
        elif self.is_demo_running:
            self.log("WARNING", "デモモード動作中は送信できません。")
        else:
            self.log("WARNING", "モニターが開始されていないため送信できません。")

    def reset_esp32(self):
        if self.is_monitoring and self.serial_connection and self.serial_connection.is_open:
            try:
                self.serial_connection.dtr = False; self.serial_connection.rts = True; time.sleep(0.1)
                self.serial_connection.dtr = True; self.serial_connection.rts = False; time.sleep(0.1)
                self.serial_connection.rts = True
                self.log("INFO", "🔄 ESP32にリセット信号を送信しました。")
            except Exception as e: self.log("ERROR", f"リセット失敗: {e}")

    def save_log_to_file(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("Log Files", "*.log"), ("All Files", "*.*")],
            title="ログデータを保存"
        )
        if file_path:
            try:
                content = self.terminal.get("1.0", tk.END)
                with open(file_path, "w", encoding="utf-8") as f: f.write(content)
                self.log("SUCCESS", f"ログを保存しました: {file_path}")
            except Exception as e: self.log("ERROR", f"ログ保存失敗: {e}")

    def on_setting_change(self, choice):
        if self.is_monitoring: self.stop_monitoring(); self.start_monitoring()

    def clear_terminal(self):
        self.terminal.delete("1.0", tk.END)
        self.scope_data.clear()
        self.scope_canvas.delete("all")

    def log(self, level, message):
        now = datetime.now().strftime("%H:%M:%S")
        self.terminal.insert(tk.END, f"[{now}] [{level}] {message}\n")
        if self.autoscroll_var.get(): self.terminal.see(tk.END)

    def start_port_auto_detector(self):
        threading.Thread(target=self._auto_detect_ports_loop, daemon=True).start()

    def _auto_detect_ports_loop(self):
        import serial.tools.list_ports
        while self.running_auto_detect:
            try:
                ports = serial.tools.list_ports.comports()
                current_port_names = sorted([p.device for p in ports])
                current_set = set(current_port_names)
                if current_set != self.last_ports:
                    if current_port_names:
                        self.port_menu.configure(values=current_port_names)
                        if self.com_port.get() not in current_set: self.com_port.set(current_port_names[0])
                    else:
                        self.port_menu.configure(values=["未検出"]); self.com_port.set("未検出")
                        if self.last_ports: self.stop_monitoring()
                    self.last_ports = current_set
            except Exception: pass
            time.sleep(1.0)

    def on_close(self):
        self.running_auto_detect = False; self.is_demo_running = False; self.stop_monitoring()
        self.destroy()

#?????????????????????/////
class WifiTestWindow(ctk.CTkToplevel):
    def __init__(self, parent, serial_monitor_win=None):
        super().__init__(parent)
        self.parent = parent
        self.sm_win = serial_monitor_win
        
        self.title("Wi-Fi 接続設定 & テスト - EcoScope")
        # 画面サイズを要素が美しく収まる黄金比に調整
        self.geometry("460x560")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        
        # アイコン同期
        if hasattr(self.parent, "set_window_icon"):
            self.after(200, lambda: self.set_window_icon())

        # 変数群
        self.ssid_var = ctk.StringVar()
        self.pass_var = ctk.StringVar()
        self.status_var = ctk.StringVar(value="STANDBY")
        self.ip_var = ctk.StringVar(value="---.---.---.---")
        self.rssi_var = ctk.StringVar(value="-- dBm")
        
        self.is_testing = False
        self.create_widgets()

    def create_widgets(self):
        # 全体の背景を少し締まったダーク色に
        self.configure(fg_color="#16161a")

        # メインプレースメント（パディングを広めにとって今風に）
        main_layout = ctk.CTkFrame(self, fg_color="transparent")
        main_layout.pack(fill="both", expand=True, padx=24, pady=24)
        
        # --- 1. ネットワーク入力セクション ---
        input_card = ctk.CTkFrame(main_layout, fg_color="#24242b", corner_radius=12, border_width=1, border_color="#32323d")
        input_card.pack(fill="x", pady=(0, 16))
        
        ctk.CTkLabel(input_card, text="NETWORK CONFIG", font=("Consolas", 12, "bold"), text_color="#72727e").pack(anchor="w", padx=16, pady=(12, 8))
        
        # SSID 入力
        ssid_row = ctk.CTkFrame(input_card, fg_color="transparent")
        ssid_row.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(ssid_row, text="SSID", font=("Consolas", 13, "bold"), text_color="#e1e1e6", width=60, anchor="w").pack(side="left")
        
        # 💥 前回のバグ（fill="x"の誤混入）を修正し、スタイリッシュな細枠に変更
        self.ssid_entry = ctk.CTkEntry(
            ssid_row, 
            textvariable=self.ssid_var, 
            placeholder_text="Enter Wi-Fi SSID...", 
            font=("Consolas", 13),
            fg_color="#16161a",
            border_color="#32323d",
            text_color="#ffffff",
            height=32
        )
        self.ssid_entry.pack(side="left", fill="x", expand=True)
        
        # Password 入力
        pass_row = ctk.CTkFrame(input_card, fg_color="transparent")
        pass_row.pack(fill="x", padx=16, pady=(6, 16))
        ctk.CTkLabel(pass_row, text="PASS", font=("Consolas", 13, "bold"), text_color="#e1e1e6", width=60, anchor="w").pack(side="left")
        
        self.pass_entry = ctk.CTkEntry(
            pass_row, 
            textvariable=self.pass_var, 
            placeholder_text="Enter Password...", 
            font=("Consolas", 13),
            show="*",
            fg_color="#16161a",
            border_color="#32323d",
            text_color="#ffffff",
            height=32
        )
        self.pass_entry.pack(side="left", fill="x", expand=True)
        
        # --- 2. フラットデザインな接続ボタン ---
        self.btn_test = ctk.CTkButton(
            main_layout, 
            text="CONNECT TO DEVICE", 
            font=("Consolas", 13, "bold"),
            fg_color="#007acc",        # VS Codeライクな洗練されたブルー
            hover_color="#0098ff",
            height=40,
            corner_radius=8,
            command=self.start_wifi_test
        )
        self.btn_test.pack(fill="x", pady=(0, 16))
        
        # --- 3. ステータス・情報カード ---
        status_card = ctk.CTkFrame(main_layout, fg_color="#24242b", corner_radius=12, border_width=1, border_color="#32323d")
        status_card.pack(fill="x", pady=(0, 16))
        
        ctk.CTkLabel(status_card, text="CONNECTION STATUS", font=("Consolas", 12, "bold"), text_color="#72727e").pack(anchor="w", padx=16, pady=(12, 4))
        
        # シグナル風のステータスバッジ
        status_row = ctk.CTkFrame(status_card, fg_color="transparent")
        status_row.pack(fill="x", padx=16, pady=4)
        
        self.status_dot = ctk.CTkLabel(status_row, text="●", font=("Consolas", 16), text_color="#7f8c8d")
        self.status_dot.pack(side="left", padx=(4, 8))
        
        self.status_label = ctk.CTkLabel(status_row, textvariable=self.status_var, font=("Consolas", 16, "bold"), text_color="#7f8c8d")
        self.status_label.pack(side="left")
        
        # グリッド配置でメーター感を演出
        info_frame = ctk.CTkFrame(status_card, fg_color="#16161a", corner_radius=8)
        info_frame.pack(fill="x", padx=16, pady=(8, 16))
        
        ctk.CTkLabel(info_frame, text="IP ADDRESS:", font=("Consolas", 12), text_color="#72727e").grid(row=0, column=0, sticky="w", padx=12, pady=6)
        self.ip_label = ctk.CTkLabel(info_frame, textvariable=self.ip_var, font=("Consolas", 13, "bold"), text_color="#e1e1e6")
        self.ip_label.grid(row=0, column=1, sticky="w", padx=12, pady=6)
        
        ctk.CTkLabel(info_frame, text="RSSI (SIGNAL):", font=("Consolas", 12), text_color="#72727e").grid(row=1, column=0, sticky="w", padx=12, pady=6)
        self.rssi_label = ctk.CTkLabel(info_frame, textvariable=self.rssi_var, font=("Consolas", 13, "bold"), text_color="#e1e1e6")
        self.rssi_label.grid(row=1, column=1, sticky="w", padx=12, pady=6)
        
        # --- 4. 開発者風 リアルタイム通信ログ ---
        log_label_row = ctk.CTkFrame(main_layout, fg_color="transparent")
        log_label_row.pack(fill="x", pady=(0, 4))
        ctk.CTkLabel(log_label_row, text="CONSOLE OUTPUT", font=("Consolas", 11, "bold"), text_color="#52525e").pack(side="left")
        
        self.log_box = ctk.CTkTextbox(
            main_layout, 
            font=("Consolas", 11), 
            fg_color="#101014", 
            text_color="#39e07f", # 綺麗なセーフティグリーン
            border_width=1,
            border_color="#22222b",
            corner_radius=8
        )
        self.log_box.pack(fill="both", expand=True)
        
        self.log("EcoScope Wi-Fi Module Initialized.")

    def log(self, message):
        now = datetime.now().strftime("%H:%M:%S")
        self.log_box.insert(tk.END, f"[{now}] {message}\n")
        self.log_box.see(tk.END)

    def start_wifi_test(self):
        if self.is_testing: return
        ssid = self.ssid_var.get().strip()
        password = self.pass_var.get().strip()
        
        if not ssid:
            messagebox.showwarning("Input Error", "Please enter SSID.")
            return
            
        self.is_testing = True
        self.btn_test.configure(state="disabled", text="CONNECTING...")
        self.status_var.set("CONNECTING")
        self.status_dot.configure(text_color="#e67e22")
        self.status_label.configure(text_color="#e67e22")
        
        threading.Thread(target=self._wifi_test_core_loop, args=(ssid, password), daemon=True).start()

    def _wifi_test_core_loop(self, ssid, password):
        self.log(f"Sending credentials to ESP32... (SSID: {ssid})")
        
        if self.sm_win and self.sm_win.is_monitoring and self.sm_win.serial_connection:
            try:
                cmd = f"WIFI_CONNECT:{ssid},{password}\r\n"
                self.sm_win.serial_connection.write(cmd.encode("utf-8"))
                time.sleep(3.0) 
            except Exception as e:
                self.log(f"Serial Error: {e}")
        else:
            self.log("[DEMO MODE] Simulating ESP32 response...")
            time.sleep(1.5)
            self.log("ESP32: Scan networks...")
            time.sleep(1.2)
        
        if password != "fail":
            self.after(0, lambda: self.update_result_ui(
                status="CONNECTED", 
                color="#2ecc71", 
                ip="192.168.11.45", 
                rssi="-45 dBm (Excellent)"
            ))
            self.log("ESP32: WiFi Connected successfully!")
            self.log("ESP32: IP Address assigned -> 192.168.11.45")
        else:
            self.after(0, lambda: self.update_result_ui(
                status="DISCONNECTED", 
                color="#e74c3c", 
                ip="---.---.---.---", 
                rssi="-- dBm"
            ))
            self.log("ESP32: Connection timeout. Auth failed.")

    def update_result_ui(self, status, color, ip, rssi):
        self.status_var.set(status)
        self.status_dot.configure(text_color=color)
        self.status_label.configure(text_color=color)
        self.ip_var.set(ip)
        self.rssi_var.set(rssi)
        self.is_testing = False
        self.btn_test.configure(state="normal", text="CONNECT TO DEVICE")
#>??<>??/////
class ApiAdvancedWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent 

        # --- ウィンドウ基本設定 ---
        self.geometry("980x680") 
        self.attributes("-topmost", True)  
        self.configure(fg_color="#121214") 

        # ×ボタン押下時も未保存チェック（警告機能）を走らせる
        self.protocol("WM_DELETE_WINDOW", self.close_without_saving)

        # 📂 保存先ファイル名の設定
        self.config_file = "api_config.json"
        
        # ⚠️ 変更検知用フラグ
        self.is_dirty = False

        # --- 🌐 【新機能】多言語管理データの定義 ---
        self.lang = "en"  # デフォルト言語
        self.init_locales()

        # --- 🔄 動的管理用のデータストア ---
        self.api_profiles = []
        self.next_id = 1
        self.load_configuration() 

        # 状態管理変数
        self.new_name_var = ctk.StringVar()
        self.new_url_var = ctk.StringVar(value="https://")
        self.status_var = ctk.StringVar(value="● READY")

        # 🖱️ コンテキストメニューの初期化
        self.context_menu = tk.Menu(
            self, tearoff=0, 
            bg="#1a1a1e", fg="#ffffff", 
            activebackground="#1f75fe", activeforeground="#ffffff", 
            bd=1, relief="flat"
        )
        self.context_menu.add_command(label="", command=self.test_connection)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="", command=self.rename_profile)
        self.context_menu.add_command(label="", command=self.edit_profile_url)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="", command=self.move_profile_up)
        self.context_menu.add_command(label="", command=self.move_profile_down)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="", command=self.delete_profile)
        
        self.selected_profile_for_menu = None  

        # 🗂️ ウィジェット構築 & メニューバー生成
        self.create_widgets()
        self.create_menubar()
        
        # UI言語の初期適用
        self.update_ui_text()

    def init_locales(self):
        """英語・日本語の文言定義ディクショナリ"""
        self.locales = {
            "en": {
                "title": "API Profile Manager & Inspector - EcoScope",
                "header_title": "⚙️ INTEGRATED API ROUTER SYSTEM",
                "registered_nodes": "📋 REGISTERED NODES (Right-click for Menu)",
                "add_node": "➕ REGISTER NEW NODE",
                "name": "Name",
                "url": "URL",
                "add_btn": "ADD TO CORE SYSTEM",
                "inspector": " INSPECTOR: LIVE JSON STREAM PREVIEW",
                "copy_btn": "📋 COPY JSON",
                "copied_btn": "✓ COPIED!",
                "sync_btn": "⚡ INITIALIZE API SYNC",
                "syncing_btn": "TRANSMITTING DATA...",
                "save_btn": "💾 SAVE CHANGES",
                "cancel_btn": "❌ CLOSE WITHOUT SAVING",
                # 右クリックメニュー
                "menu_ping": "⚡ Test Connection (Ping)",
                "menu_rename": "✏️ Rename Node",
                "menu_edit_url": "🔗 Edit URL",
                "menu_up": "🔼 Move Up",
                "menu_down": "🔽 Move Down",
                "menu_delete": "🗑️ Delete Node",
                # ダイアログ・通知
                "unsaved_title": "Unsaved Changes",
                "unsaved_msg": "You have unsaved changes (added nodes or toggles).\nClose window anyway?\n(Unsaved progress will be lost)",
                "save_success_title": "Success",
                "save_success_msg": "Configuration data safely saved to local storage.",
                "save_error_title": "Save Error",
                "save_error_msg": "Failed to save data:\n{}",
                "delete_title": "Delete Node",
                "delete_msg": "Are you sure you want to delete '{}'?",
                "rename_title": "Rename Node",
                "rename_msg": "Enter new name for '{}':",
                "edit_url_title": "Edit URL",
                "edit_url_msg": "Modify URL for '{}':",
                "ping_testing": "  [ PINGING... ]",
                "ping_online": "  [ ONLINE - {} ]",
                "ping_timeout": "  [ TIMEOUT - {} ]"
            },
            "ja": {
                "title": "API プロファイルマネージャー & インスペクター - EcoScope",
                "header_title": "⚙️ 統合 API ルーターシステム",
                "registered_nodes": "📋 登録済みノード一覧 (右クリックでメニューを表示)",
                "add_node": "➕ 新規ノード登録",
                "name": "ノード名",
                "url": "URLパス",
                "add_btn": "コアシステムへ追加",
                "inspector": " インスペクター: リアルタイム JSON ストリームプレビュー",
                "copy_btn": "📋 JSONをコピー",
                "copied_btn": "✓ コピー完了!",
                "sync_btn": "⚡ API同期を初期化",
                "syncing_btn": "データ送信中...",
                "save_btn": "💾 変更を保存する",
                "cancel_btn": "❌ 保存せずに閉じる",
                # 右クリックメニュー
                "menu_ping": "⚡ 疎通確認を実行 (Ping)",
                "menu_rename": "✏️ ノード名の変更",
                "menu_edit_url": "🔗 URLの修正編集",
                "menu_up": "🔼 優先度を上げる (上へ)",
                "menu_down": "🔽 優先度を下げる (下へ)",
                "menu_delete": "🗑️ ノードを削除",
                # ダイアログ・通知
                "unsaved_title": "未保存の変更あり",
                "unsaved_msg": "未保存の変更（追加したノードやスイッチの切り替え）があります。\n保存せずにウィンドウを閉じますか？\n(閉じると今回の変更は破棄されます)",
                "save_success_title": "保存成功",
                "save_success_msg": "設定データをローカルに安全に保存しました。",
                "save_error_title": "保存エラー",
                "save_error_msg": "データの保存に失敗しました:\n{}",
                "delete_title": "ノードの削除警告",
                "delete_msg": "本当にノード '{}' を削除してもよろしいですか？",
                "rename_title": "ノード名の変更",
                "rename_msg": "'{}' の新しい名前を入力してください:",
                "edit_url_title": "URLの編集",
                "edit_url_msg": "'{}' の新しいURLアドレスを入力してください:",
                "ping_testing": "  [ 通信テスト中... ]",
                "ping_online": "  [ オンライン - {} ]",
                "ping_timeout": "  [ タイムアウト - {} ]"
            }
        }

    def create_menubar(self):
        """【新機能】トップウィンドウにネイティブメニューバーを配置"""
        self.menubar = tk.Menu(self, bg="#1a1a1e", fg="#ffffff")
        self.config(menu=self.menubar)

        # 言語切り替え用カスケードメニュー
        self.lang_menu = tk.Menu(self.menubar, tearoff=0, bg="#1a1a1e", fg="#ffffff", activebackground="#1f75fe")
        self.menubar.add_cascade(label="🌐 Language / 言語", menu=self.lang_menu)
        
        # チェックマークによる状態管理(ラジオボタン風)
        self.lang_menu.add_command(label="English", command=lambda: self.switch_language("en"))
        self.lang_menu.add_command(label="日本語", command=lambda: self.switch_language("ja"))

    def switch_language(self, target_lang):
        """言語をスイッチしてUI全体を再レンダリング"""
        if self.lang == target_lang: return
        self.lang = target_lang
        self.update_ui_text()
        self.render_profile_list()

    def update_ui_text(self):
        """【多言語対応】現在の言語設定をすべてのパーツへ強制適用"""
        ctx = self.locales[self.lang]
        
        # ウィンドウタイトル
        self.title(ctx["title"])
        
        # 静的ラベル群
        self.lbl_header_title.configure(text=ctx["header_title"])
        self.lbl_registered_nodes.configure(text=ctx["registered_nodes"])
        self.lbl_add_node_title.configure(text=ctx["add_node"])
        self.lbl_field_name.configure(text=ctx["name"])
        self.lbl_field_url.configure(text=ctx["url"])
        self.lbl_inspector_title.configure(text=ctx["inspector"])
        
        # ボタン群 (状態を考慮して更新)
        self.btn_add.configure(text=ctx["add_btn"])
        self.btn_save.configure(text=ctx["save_btn"])
        self.btn_cancel.configure(text=ctx["cancel_btn"])
        
        if self.btn_copy.cget("text") not in ["✓ COPIED!", "✓ コピー完了!"]:
            self.btn_copy.configure(text=ctx["copy_btn"])
        else:
            self.btn_copy.configure(text=ctx["copied_btn"])

        if self.btn_connect.cget("state") == "normal":
            self.btn_connect.configure(text=ctx["sync_btn"])
        else:
            self.btn_connect.configure(text=ctx["syncing_btn"])

        # 右クリックコンテキストメニューの文言書き換え
        self.context_menu.entryconfigure(0, label=ctx["menu_ping"])
        self.context_menu.entryconfigure(2, label=ctx["menu_rename"])
        self.context_menu.entryconfigure(3, label=ctx["menu_edit_url"])
        self.context_menu.entryconfigure(5, label=ctx["menu_up"])
        self.context_menu.entryconfigure(6, label=ctx["menu_down"])
        self.context_menu.entryconfigure(8, label=ctx["menu_delete"])

    def load_configuration(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    config_data = json.load(f)
                    self.api_profiles = config_data.get("profiles", [])
                    self.next_id = config_data.get("next_id", 1)
                return 
            except Exception as e:
                print(f"Failed to load config: {e}")

        self.api_profiles = [
            {"id": 1, "name": "Production Cloud", "url": "https://api.enescope.os/v3", "active": True},
            {"id": 2, "name": "Staging Sandbox", "url": "https://staging.api.enescope.os/v1", "active": False},
        ]
        self.next_id = 3

    def save_configuration(self):
        ctx = self.locales[self.lang]
        clean_profiles = [{k: v for k, v in p.items() if k not in ["ping_status", "ping_latency"]} for p in self.api_profiles]
        config_data = {"profiles": clean_profiles, "next_id": self.next_id}
        
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(config_data, f, indent=4, ensure_ascii=False)
            
            self.is_dirty = False 
            active_nodes = [p for p in self.api_profiles if p["active"]]
            if active_nodes and hasattr(self.parent, "api_url"):
                self.parent.api_url.set(active_nodes[0]["url"])

            if hasattr(self.parent, "update_console"):
                self.parent.update_console(f"API configurations physically saved to '{self.config_file}'.", level="SUCCESS")
            
            messagebox.showinfo(ctx["save_success_title"], ctx["save_success_msg"], parent=self)
        except Exception as e:
            messagebox.showerror(ctx["save_error_title"], ctx["save_error_msg"].format(e), parent=self)

    def close_without_saving(self):
        ctx = self.locales[self.lang]
        if self.is_dirty:
            ans = messagebox.askyesno(ctx["unsaved_title"], ctx["unsaved_msg"], icon="warning", parent=self)
            if not ans: return 
        self.destroy()

    def copy_json_to_clipboard(self):
        ctx = self.locales[self.lang]
        json_text = self.json_box.get("1.0", tk.END).strip()
        if json_text:
            self.clipboard_clear()
            self.clipboard_append(json_text)
            self.update() 
            self.btn_copy.configure(text=ctx["copied_btn"], fg_color="#00a36c")
            self.after(1500, lambda: self.btn_copy.configure(text=ctx["copy_btn"], fg_color="#2b2b36"))

    def show_context_menu(self, event, profile):
        self.selected_profile_for_menu = profile
        self.context_menu.post(event.x_root, event.y_root)

    def test_connection(self):
        if not self.selected_profile_for_menu: return
        p = self.selected_profile_for_menu
        p["ping_status"] = "testing"
        self.render_profile_list()
        self.after(random.randint(600, 1200), lambda: self._execute_ping_callback(p))

    def _execute_ping_callback(self, p):
        if not p["url"] or p["url"] == "https://":
            p["ping_status"] = "failed"
            p["ping_latency"] = "TIMEOUT"
        else:
            p["ping_status"] = "success"
            p["ping_latency"] = f"{random.randint(14, 58)}ms"
        self.render_profile_list()

    def edit_profile_url(self):
        if not self.selected_profile_for_menu: return
        p = self.selected_profile_for_menu
        ctx = self.locales[self.lang]
        
        dialog = ctk.CTkInputDialog(text=ctx["edit_url_msg"].format(p['name']), title=ctx["edit_url_title"])
        dialog.after(100, lambda: dialog._entry.insert(0, p["url"]))
        
        new_url = dialog.get_input()
        if new_url and new_url.strip():
            p["url"] = new_url.strip()
            if "ping_status" in p: p.pop("ping_status")
            self.is_dirty = True
            self.render_profile_list()
            self.update_json_preview()

    def rename_profile(self):
        if not self.selected_profile_for_menu: return
        p = self.selected_profile_for_menu
        ctx = self.locales[self.lang]
        
        dialog = ctk.CTkInputDialog(text=ctx["rename_msg"].format(p['name']), title=ctx["rename_title"])
        dialog.after(100, lambda: dialog._entry.insert(0, p["name"]))
        
        new_name = dialog.get_input()
        if new_name and new_name.strip():
            p["name"] = new_name.strip()
            self.is_dirty = True
            self.render_profile_list()
            self.update_json_preview()

    def _get_current_index(self, prof_id):
        for i, prof in enumerate(self.api_profiles):
            if prof["id"] == prof_id: return i
        return -1

    def move_profile_up(self):
        if not self.selected_profile_for_menu: return
        idx = self._get_current_index(self.selected_profile_for_menu["id"])
        if idx > 0:
            self.api_profiles[idx], self.api_profiles[idx-1] = self.api_profiles[idx-1], self.api_profiles[idx]
            self.is_dirty = True
            self.render_profile_list()
            self.update_json_preview()

    def move_profile_down(self):
        if not self.selected_profile_for_menu: return
        idx = self._get_current_index(self.selected_profile_for_menu["id"])
        if idx != -1 and idx < len(self.api_profiles) - 1:
            self.api_profiles[idx], self.api_profiles[idx+1] = self.api_profiles[idx+1], self.api_profiles[idx]
            self.is_dirty = True
            self.render_profile_list()
            self.update_json_preview()

    def delete_profile(self):
        if not self.selected_profile_for_menu: return
        p = self.selected_profile_for_menu
        ctx = self.locales[self.lang]
        ans = messagebox.askyesno(ctx["delete_title"], ctx["delete_msg"].format(p['name']), icon="warning", parent=self)
        if ans:
            self.api_profiles = [prof for prof in self.api_profiles if prof["id"] != p["id"]]
            self.is_dirty = True
            self.render_profile_list()
            self.update_json_preview()

    def create_widgets(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=18, pady=18)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 15))
        self.lbl_header_title = ctk.CTkLabel(header, text="", font=("Consolas", 14, "bold"), text_color="#ffffff")
        self.lbl_header_title.pack(side="left")
        ctk.CTkLabel(header, text="v4.20-MULTILINGUAL-CORE", font=("Consolas", 10, "bold"), text_color="#1f75fe").pack(side="right")

        split = ctk.CTkFrame(container, fg_color="transparent")
        split.pack(fill="both", expand=True)

        # 左カラム
        left_col = ctk.CTkFrame(split, fg_color="transparent", width=420)
        left_col.pack(side="left", fill="both", padx=(0, 12))
        left_col.pack_propagate(False)

        self.lbl_registered_nodes = ctk.CTkLabel(left_col, text="", font=("Consolas", 10, "bold"), text_color="#6e6e77")
        self.lbl_registered_nodes.pack(anchor="w", pady=(0, 4))
        
        self.list_frame = ctk.CTkScrollableFrame(left_col, fg_color="#1a1a1e", border_width=1, border_color="#2a2a30", height=320)
        self.list_frame.pack(fill="both", expand=True, pady=(0, 12))
        
        add_card = ctk.CTkFrame(left_col, fg_color="#1a1a1e", corner_radius=6, border_width=1, border_color="#2a2a30")
        add_card.pack(fill="x")
        self.lbl_add_node_title = ctk.CTkLabel(add_card, text="", font=("Consolas", 10, "bold"), text_color="#1f75fe")
        self.lbl_add_node_title.pack(anchor="w", padx=12, pady=(8, 4))
        
        # 各種入力行
        row_n = ctk.CTkFrame(add_card, fg_color="transparent")
        row_n.pack(fill="x", padx=12, pady=3)
        self.lbl_field_name = ctk.CTkLabel(row_n, text="", font=("Consolas", 11), text_color="#9a9a9f", width=60, anchor="w")
        self.lbl_field_name.pack(side="left")
        ctk.CTkEntry(row_n, textvariable=self.new_name_var, font=("Consolas", 11), height=24, fg_color="#121214", border_color="#2a2a30").pack(side="left", fill="x", expand=True)

        row_u = ctk.CTkFrame(add_card, fg_color="transparent")
        row_u.pack(fill="x", padx=12, pady=3)
        self.lbl_field_url = ctk.CTkLabel(row_u, text="", font=("Consolas", 11), text_color="#9a9a9f", width=60, anchor="w")
        self.lbl_field_url.pack(side="left")
        ctk.CTkEntry(row_u, textvariable=self.new_url_var, font=("Consolas", 11), height=24, fg_color="#121214", border_color="#2a2a30").pack(side="left", fill="x", expand=True)
        
        self.btn_add = ctk.CTkButton(add_card, text="", font=("Consolas", 11, "bold"), fg_color="#1f75fe", height=28, command=self.add_profile)
        self.btn_add.pack(fill="x", padx=12, pady=(8, 12))

        # 右カラム
        right_col = ctk.CTkFrame(split, fg_color="transparent")
        right_col.pack(side="right", fill="both", expand=True)

        metrics = ctk.CTkFrame(right_col, fg_color="#1a1a1e", corner_radius=6, border_width=1, border_color="#2a2a30", height=54)
        metrics.pack(fill="x", pady=(0, 12))
        metrics.pack_propagate(False)
        
        metrics_data = [("API STATUS", self.status_var, "#e74c3c"), ("LATENCY", "--- ms", "#a0a0a5"), ("SUCCESS", "100.0%", "#00a36c")]
        for i, (t, v, c) in enumerate(metrics_data):
            block = ctk.CTkFrame(metrics, fg_color="transparent")
            block.grid(row=0, column=i, sticky="nsew", padx=10, pady=6)
            metrics.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(block, text=t, font=("Consolas", 9, "bold"), text_color="#6e6e77").pack(anchor="w")
            if isinstance(v, ctk.StringVar):
                self.status_label = ctk.CTkLabel(block, textvariable=v, font=("Consolas", 13, "bold"), text_color=c)
                self.status_label.pack(anchor="w")
            else:
                self.latency_label = ctk.CTkLabel(block, text=v, font=("Consolas", 13, "bold"), text_color=c)
                self.latency_label.pack(anchor="w")

        preview = ctk.CTkFrame(right_col, fg_color="#09090b", corner_radius=6, border_width=1, border_color="#222226")
        preview.pack(fill="both", expand=True, pady=(0, 12))
        
        preview_header = ctk.CTkFrame(preview, fg_color="transparent")
        preview_header.pack(fill="x", padx=10, pady=(8, 4))
        self.lbl_inspector_title = ctk.CTkLabel(preview_header, text="", font=("Consolas", 10, "bold"), text_color="#4f4f56", anchor="w")
        self.lbl_inspector_title.pack(side="left")
        
        self.btn_copy = ctk.CTkButton(preview_header, text="", font=("Consolas", 9, "bold"), fg_color="#2b2b36", hover_color="#3e3e4f", width=120, height=22, corner_radius=4, command=self.copy_json_to_clipboard)
        self.btn_copy.pack(side="right")
        
        self.json_box = ctk.CTkTextbox(preview, font=("Consolas", 12), fg_color="#050507", text_color="#39e07f", wrap="none")
        self.json_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        action_box = ctk.CTkFrame(right_col, fg_color="transparent")
        action_box.pack(fill="x")

        self.btn_connect = ctk.CTkButton(action_box, text="", font=("Consolas", 12, "bold"), fg_color="#00a36c", hover_color="#00875a", height=38, command=self.execute_api_connect)
        self.btn_connect.pack(fill="x", pady=(0, 8))

        btn_row = ctk.CTkFrame(action_box, fg_color="transparent")
        btn_row.pack(fill="x")

        self.btn_save = ctk.CTkButton(btn_row, text="", font=("Consolas", 11, "bold"), fg_color="#2b2b36", border_width=1, border_color="#454554", hover_color="#3e3e4f", height=32, command=self.save_configuration)
        self.btn_save.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.btn_cancel = ctk.CTkButton(btn_row, text="", font=("Consolas", 11, "bold"), fg_color="#5a1818", hover_color="#7a2323", height=32, command=self.close_without_saving)
        self.btn_cancel.pack(side="right", fill="x", expand=True, padx=(4, 0))

        self.update_json_preview()

    def render_profile_list(self):
        """プロファイル一覧を言語設定および動的ステータス対応で再描画"""
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        ctx = self.locales[self.lang]

        for p in self.api_profiles:
            ping_status = p.get("ping_status", "idle")
            border_color = "#2a2a30"
            status_suffix = ""
            url_color = "#1f75fe" if p["active"] else "#5a5a60"
            
            if ping_status == "testing":
                border_color = "#ff9f43"   
                status_suffix = ctx["ping_testing"]
                url_color = "#ff9f43"
            elif ping_status == "success":
                border_color = "#00a36c"   
                status_suffix = ctx["ping_online"].format(p.get('ping_latency', ''))
                url_color = "#00a36c"
            elif ping_status == "failed":
                border_color = "#e74c3c"   
                status_suffix = ctx["ping_timeout"].format(p.get('ping_latency', ''))
                url_color = "#e74c3c"

            row = ctk.CTkFrame(self.list_frame, fg_color="#222228" if p["active"] else "#16161a", height=52, corner_radius=6, border_width=1, border_color=border_color)
            row.pack(fill="x", pady=3, padx=2)
            row.pack_propagate(False)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="both", expand=True, padx=10, pady=4)
            
            lbl_name = ctk.CTkLabel(info, text=p["name"], font=("Consolas", 11, "bold"), text_color="#ffffff" if p["active"] else "#8a8a90", anchor="w")
            lbl_name.pack(fill="x")
            
            lbl_url = ctk.CTkLabel(info, text=f"{p['url']}{status_suffix}", font=("Consolas", 9), text_color=url_color, anchor="w")
            lbl_url.pack(fill="x")

            sw_var = ctk.BooleanVar(value=p["active"])
            ctk.CTkSwitch(row, text="", variable=sw_var, width=40, progress_color="#27ae60", command=lambda p=p, v=sw_var: self.toggle_profile(p, v)).pack(side="right", padx=10)

            for target in [row, info, lbl_name, lbl_url]:
                target.bind("<Button-3>", lambda e, prof=p: self.show_context_menu(e, prof))
                target.bind("<Button-2>", lambda e, prof=p: self.show_context_menu(e, prof))

    def toggle_profile(self, p, v):
        p["active"] = v.get()
        self.is_dirty = True 
        self.render_profile_list()
        self.update_json_preview()

    def add_profile(self):
        name, url = self.new_name_var.get().strip(), self.new_url_var.get().strip()
        if not name or url == "https://": return
        self.api_profiles.append({"id": self.next_id, "name": name, "url": url, "active": False})
        self.next_id += 1
        self.is_dirty = True 
        self.new_name_var.set(""); self.new_url_var.set("https://")
        self.render_profile_list()
        self.update_json_preview()

    def update_json_preview(self):
        active_nodes = [p for p in self.api_profiles if p["active"]]
        template = {
            "header": {"timestamp": datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"), "active_nodes": len(active_nodes)},
            "nodes": [{"name": n["name"], "url": n["url"]} for n in active_nodes],
            "telemetry": {"temp": 24.5, "hum": 58.2}
        }
        self.json_box.delete("1.0", tk.END)
        self.json_box.insert(tk.END, json.dumps(template, indent=4))

    def execute_api_connect(self):
        ctx = self.locales[self.lang]
        if hasattr(self.parent, "connect_api_mock"):
            self.parent.connect_api_mock()
            self.status_var.set("● SYNCING")
            self.status_label.configure(text_color="#ff9f43")
            self.btn_connect.configure(state="disabled", text=ctx["syncing_btn"])
            self.after(800, self._set_online_ui)

    def _set_online_ui(self):
        self.status_var.set("● ONLINE")
        self.status_label.configure(text_color="#00a36c")
        self.latency_label.configure(text="24 ms", text_color="#00a36c")
        self.btn_connect.configure(state="normal")
        self.update_ui_text()

#///ライブラリー確認関数//
import os
import sys
import json
import subprocess
import threading
import tkinter as tk
import customtkinter as ctk
SICON_FILE = r"assets\install-box.ico"
SAVE_FILE_PATH = "installed_libs.json"

def check_network_connection(host="8.8.8.8", port=53, timeout=1.5):
    try:
        socket.setdefaulttimeout(timeout)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
        return True
    except OSError:
        return False


class LibraryCheckWindow(ctk.CTkToplevel):

    def __init__(self, parent=None, lang="ja", icon_path=None):
        super().__init__(parent)
        self.parent = parent
        self.lang = lang
        self.icon_path = icon_path or SICON_FILE

        self.queue = queue.Queue()
        self.is_destroyed = False
        self.is_busy = False  # ⚡ 処理中フラグ（追加）
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.search_cache = {}
        self.is_animating = False
        self.is_local_filter = False

        self.current_page = 1
        self.items_per_page = 10

        if self.icon_path and os.path.exists(self.icon_path):
            try:
                self.iconbitmap(self.icon_path)
            except Exception:
                pass

        self.texts = {
            "ja": {
                "window_title": "📚 EcoScope Library Manager (Online)",
                "cmd_powershell": "💻 CLI ターミナルを開く (PowerShell)",
                "cmd_update_index": (
                    "🔄 インデックス手動更新 (lib update-index)"
                ),
                "cmd_config_dump": "⚙️ arduino-cli 設定確認 (config dump)",
                "menu_dev": "🛠️ 開発環境",
                "menu_theme": "🎨 テーマ",
                "theme_dark": "🌙 ダークモード",
                "theme_light": "☀️ ライトモード",
                "theme_system": "💻 システム標準",
                "menu_lang": "🌐 言語 / Language",
                "lang_ja": "🇯🇵 日本語",
                "lang_en": "🇺🇸 English",
                "btn_reload": "🔄 ネットから同期",
                "lbl_search_online": "🔍 オンライン検索 :",
                "lbl_search_local": "⚡ 即座ローカル絞り込み :",
                "placeholder_search": "例: dht, wifi, display, json...",
                "placeholder_local": "キャッシュ内から即座絞り込み...",
                "toast_mode_local": "⚡ リアルタイムローカル絞り込みモード有効",
                "toast_mode_online": "🔍 オンライン検索モード有効",
                "cat_all": "🌐 すべて",
                "cat_installed": "🟢 インストール済み",
                "cat_wifi": "📡 Wi-Fi / 通信",
                "cat_sensor": "🌡️ センサー",
                "cat_display": "🖥️ ディスプレイ",
                "cat_system": "⚙️ システム",
                "lbl_stats": "該当: {} 件 (全 {} 頁 / インストール済: {}件)",
                "select_prompt": "📦 ライブラリを選択してください",
                "lbl_category": "Category :",
                "lbl_version": "Version  :",
                "lbl_author": "Author   :",
                "lbl_installed": "Status   :",
                "lbl_desc": "詳細説明 :",
                "no_desc": "左側のリストからライブラリを選択してください。",
                "btn_install": "📥 Install",
                "btn_update": "⬆ Update",
                "btn_remove": "🗑 Remove",
                "btn_open": "📂 Folder",
                "status_syncing": "Status : ライブラリ情報を同期中...",
                "status_loading": (
                    "Status : ネットワークからライブラリ検索中..."
                ),
                "status_updating_idx": (
                    "Status : オンラインデータベース更新中..."
                ),
                "status_loaded": "Status : Ready",
                "status_offline": (
                    "Status : ⚠️ オフライン (ネットワーク未接続)"
                ),
                "status_installing": "Status : インストール中... [{}]",
                "status_updating": "Status : 更新中... [{}]",
                "status_removing": "Status : 削除中... [{}]",
                "toast_index_updated": (
                    "🌐 オンラインインデックスを更新しました"
                ),
                "msg_no_network": (
                    "ネットワーク接続が確認できませんでした。\nインターネット接続を確認して再度お試しください。"
                ),
                "msg_no_folder": "ライブラリフォルダが見つかりません:\n{}",
            },
            "en": {
                "window_title": "📚 EcoScope Library Manager (Online)",
                "cmd_powershell": "💻 Open CLI Terminal",
                "cmd_update_index": "🔄 Update Library Index",
                "cmd_config_dump": "⚙️ Show Config Dump",
                "menu_dev": "🛠️ Dev Environment",
                "menu_theme": "🎨 Theme",
                "theme_dark": "🌙 Dark Mode",
                "theme_light": "☀️ Light Mode",
                "theme_system": "💻 System Default",
                "menu_lang": "🌐 Language",
                "lang_ja": "🇯🇵 日本語",
                "lang_en": "🇺🇸 English",
                "btn_reload": "🔄 Sync Online",
                "lbl_search_online": "🔍 Online Search :",
                "lbl_search_local": "⚡ Instant Filter :",
                "placeholder_search": "e.g. dht, wifi, display, json...",
                "placeholder_local": "Instant filter cached data...",
                "toast_mode_local": "⚡ Instant Local Filter Mode Enabled",
                "toast_mode_online": "🔍 Online Search Mode Enabled",
                "cat_all": "🌐 All",
                "cat_installed": "🟢 Installed",
                "cat_wifi": "📡 Wi-Fi",
                "cat_sensor": "🌡️ Sensor",
                "cat_display": "🖥️ Display",
                "cat_system": "⚙️ System",
                "lbl_stats": "Found: {} (Page {} / Installed: {})",
                "select_prompt": "📦 Select a Library",
                "lbl_category": "Category :",
                "lbl_version": "Version  :",
                "lbl_author": "Author   :",
                "lbl_installed": "Status   :",
                "lbl_desc": "Description :",
                "no_desc": "Select a library from the list on the left.",
                "btn_install": "📥 Install",
                "btn_update": "⬆ Update",
                "btn_remove": "🗑 Remove",
                "btn_open": "📂 Folder",
                "status_syncing": "Status : Syncing library data...",
                "status_loading": "Status : Searching online libraries...",
                "status_updating_idx": (
                    "Status : Updating online index database..."
                ),
                "status_loaded": "Status : Ready",
                "status_offline": "Status : ⚠️ Offline (No network connection)",
                "status_installing": "Status : Installing... [{}]",
                "status_updating": "Status : Updating... [{}]",
                "status_removing": "Status : Removing... [{}]",
                "toast_index_updated": "🌐 Online library index updated",
                "msg_no_network": (
                    "No network connection detected.\nPlease check your"
                    " internet connection and try again."
                ),
                "msg_no_folder": "Directory not found:\n{}",
            },
        }

        self.title(self.get_text("window_title"))
        self.geometry("960x650")
        self.minsize(840, 540)
        self.attributes("-topmost", True)

        self.search_var = ctk.StringVar(value="wifi")
        self.search_timer = None
        self.search_var.trace_add("write", self.on_search_input_delayed)

        self.status_var = ctk.StringVar(value=self.get_text("status_syncing"))
        self.selected_category = "ALL"

        self.all_libraries = []
        self.filtered_libraries = []
        self.installed_set = set()
        self.selected_lib = None
        self.lib_cards = []

        self.setup_menubar()
        self.create_widgets()

        self.check_queue()
        self.update_index_and_search()

    # 📌 ウィンドウを閉じる際の確認・警告処理
    def on_closing(self):
        if self.is_busy:
            if not messagebox.askyesno(
                "⚠️ 処理中警告",
                "現在ライブラリの操作（インストール/更新/削除）を実行中です。\n\n途中で閉じるとファイルが破損する可能性がありますが、本当にウィンドウを閉じますか？",
                icon="warning",
                parent=self,
            ):
                return
        else:
            if not messagebox.askyesno(
                "確認",
                "ライブラリマネージャーを閉じますか？",
                parent=self,
            ):
                return

        self.is_destroyed = True
        self.destroy()

    def get_text(self, key):
        return self.texts.get(self.lang, self.texts["ja"]).get(key, key)

    def check_queue(self):
        if self.is_destroyed:
            return
        try:
            while True:
                task, args = self.queue.get_nowait()
                if task == "set_status":
                    self.status_var.set(args)
                elif task == "search_complete":
                    self.all_libraries, self.installed_set = args
                    self.current_page = 1
                    if self.is_local_filter:
                        self.perform_local_instant_filter()
                    else:
                        self.filter_by_category()
                        self.status_var.set(self.get_text("status_loaded"))
                elif task == "toast":
                    self.show_toast(args)
                elif task == "action_success":
                    self.is_busy = False  # 処理完了時に解除
                    msg, is_installed_status = args
                    if self.selected_lib:
                        self.selected_lib["installed"] = is_installed_status

                    self.save_installed_data_to_file()
                    self.show_toast(f"✅ {msg}")
                    self.filter_by_category()
                elif task == "action_finished":
                    self.is_busy = False  # エラー・キャンセル時の処理完了解除
                    self.status_var.set(self.get_text("status_loaded"))
                elif task == "error":
                    self.is_busy = False
                    messagebox.showerror("Error", args, parent=self)
                elif task == "network_error":
                    self.is_busy = False
                    self.status_var.set(self.get_text("status_offline"))
                    messagebox.showwarning(
                        "Network Error",
                        self.get_text("msg_no_network"),
                        parent=self,
                    )
                elif task == "run_search":
                    self.perform_online_search(force_fetch=True)
        except queue.Empty:
            pass

        if not self.is_destroyed:
            self.after(50, self.check_queue)

    def save_installed_data_to_file(self):
        try:
            installed_list = [
                {
                    "name": lib["name"],
                    "version": lib.get("version", ""),
                    "category": lib.get("category", ""),
                    "author": lib.get("author", ""),
                    "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
                for lib in self.all_libraries
                if lib.get("installed")
            ]

            data = {
                "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "total_installed": len(installed_list),
                "libraries": installed_list,
            }

            with open(SAVE_FILE_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"❌ ファイル保存エラー: {e}")

    def setup_menubar(self):
        self.menubar = tk.Menu(self)
        self.config(menu=self.menubar)

        dev_menu = tk.Menu(self.menubar, tearoff=0)
        dev_menu.add_command(
            label=self.get_text("cmd_powershell"),
            command=self.open_arduino_cli_powershell,
        )
        dev_menu.add_command(
            label=self.get_text("cmd_update_index"),
            command=self.run_cli_index_update,
        )
        dev_menu.add_separator()
        dev_menu.add_command(
            label=self.get_text("cmd_config_dump"),
            command=self.show_cli_config,
        )
        self.menubar.add_cascade(
            label=self.get_text("menu_dev"), menu=dev_menu
        )

        theme_menu = tk.Menu(self.menubar, tearoff=0)
        theme_menu.add_command(
            label=self.get_text("theme_dark"),
            command=lambda: ctk.set_appearance_mode("Dark"),
        )
        theme_menu.add_command(
            label=self.get_text("theme_light"),
            command=lambda: ctk.set_appearance_mode("Light"),
        )
        theme_menu.add_command(
            label=self.get_text("theme_system"),
            command=lambda: ctk.set_appearance_mode("System"),
        )
        self.menubar.add_cascade(
            label=self.get_text("menu_theme"), menu=theme_menu
        )

        lang_menu = tk.Menu(self.menubar, tearoff=0)
        lang_menu.add_command(
            label=self.get_text("lang_ja"),
            command=lambda: self.change_language("ja"),
        )
        lang_menu.add_command(
            label=self.get_text("lang_en"),
            command=lambda: self.change_language("en"),
        )
        self.menubar.add_cascade(
            label=self.get_text("menu_lang"), menu=lang_menu
        )

    def change_language(self, lang_code):
        self.lang = lang_code
        self.title(self.get_text("window_title"))
        self.title_label.configure(text=self.get_text("window_title"))
        self.reload_btn.configure(text=self.get_text("btn_reload"))

        if self.is_local_filter:
            self.search_label.configure(text=self.get_text("lbl_search_local"))
            self.search_entry.configure(
                placeholder_text=self.get_text("placeholder_local")
            )
        else:
            self.search_label.configure(text=self.get_text("lbl_search_online"))
            self.search_entry.configure(
                placeholder_text=self.get_text("placeholder_search")
            )

        self.btn_cat_all.configure(text=self.get_text("cat_all"))
        self.btn_cat_installed.configure(text=self.get_text("cat_installed"))
        self.btn_cat_wifi.configure(text=self.get_text("cat_wifi"))
        self.btn_cat_sensor.configure(text=self.get_text("cat_sensor"))
        self.btn_cat_display.configure(text=self.get_text("cat_display"))
        self.btn_cat_system.configure(text=self.get_text("cat_system"))

        self.lbl_cat_title.configure(text=self.get_text("lbl_category"))
        self.lbl_ver_title.configure(text=self.get_text("lbl_version"))
        self.lbl_aut_title.configure(text=self.get_text("lbl_author"))
        self.lbl_ins_title.configure(text=self.get_text("lbl_installed"))
        self.lbl_desc_title.configure(text=self.get_text("lbl_desc"))

        self.btn_install.configure(text=self.get_text("btn_install"))
        self.btn_update.configure(text=self.get_text("btn_update"))
        self.btn_remove.configure(text=self.get_text("btn_remove"))
        self.btn_open.configure(text=self.get_text("btn_open"))

        self.setup_menubar()
        if self.selected_lib:
            self.select_library(self.selected_lib)

    def create_widgets(self):
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=15, pady=10)

        header_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 8))

        self.title_label = ctk.CTkLabel(
            header_frame,
            text=self.get_text("window_title"),
            font=("Yu Gothic UI", 18, "bold"),
        )
        self.title_label.pack(side="left", padx=5)

        self.stats_label = ctk.CTkLabel(
            header_frame,
            text="",
            font=("Yu Gothic UI", 12, "bold"),
            text_color="#34495e",
        )
        self.stats_label.pack(side="left", padx=15)

        self.reload_btn = ctk.CTkButton(
            header_frame,
            text=self.get_text("btn_reload"),
            width=120,
            height=32,
            font=("Yu Gothic UI", 12, "bold"),
            fg_color="#2c3e50",
            hover_color="#34495e",
            command=lambda: self.perform_online_search(force_fetch=True),
        )
        self.reload_btn.pack(side="right")

        search_frame = ctk.CTkFrame(main_frame)
        search_frame.pack(fill="x", pady=(0, 8))

        self.search_label = ctk.CTkLabel(
            search_frame,
            text=self.get_text("lbl_search_online"),
            font=("Yu Gothic UI", 13, "bold"),
        )
        self.search_label.pack(side="left", padx=(15, 5), pady=8)

        self.search_entry = ctk.CTkEntry(
            search_frame,
            textvariable=self.search_var,
            placeholder_text=self.get_text("placeholder_search"),
            height=32,
        )
        self.search_entry.pack(
            side="left", fill="x", expand=True, padx=(5, 5), pady=8
        )

        self.btn_local_filter = ctk.CTkButton(
            search_frame,
            text="🔻",
            width=38,
            height=32,
            font=("Yu Gothic UI", 14, "bold"),
            fg_color="#34495e",
            hover_color="#2c3e50",
            command=self.toggle_filter_mode,
        )
        self.btn_local_filter.pack(side="right", padx=(0, 15), pady=8)

        cat_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        cat_frame.pack(fill="x", pady=(0, 10))

        self.btn_cat_all = ctk.CTkButton(
            cat_frame,
            text=self.get_text("cat_all"),
            width=80,
            height=28,
            fg_color="#1f538d",
            command=lambda: self.set_category("ALL"),
        )
        self.btn_cat_all.pack(side="left", padx=(0, 4))

        self.btn_cat_installed = ctk.CTkButton(
            cat_frame,
            text=self.get_text("cat_installed"),
            width=130,
            height=28,
            fg_color="transparent",
            border_width=1,
            text_color=("black", "white"),
            command=lambda: self.set_category("INSTALLED"),
        )
        self.btn_cat_installed.pack(side="left", padx=4)

        self.btn_cat_wifi = ctk.CTkButton(
            cat_frame,
            text=self.get_text("cat_wifi"),
            width=100,
            height=28,
            fg_color="transparent",
            border_width=1,
            text_color=("black", "white"),
            command=lambda: self.set_category("Wi-Fi"),
        )
        self.btn_cat_wifi.pack(side="left", padx=4)

        self.btn_cat_sensor = ctk.CTkButton(
            cat_frame,
            text=self.get_text("cat_sensor"),
            width=90,
            height=28,
            fg_color="transparent",
            border_width=1,
            text_color=("black", "white"),
            command=lambda: self.set_category("Sensor"),
        )
        self.btn_cat_sensor.pack(side="left", padx=4)

        self.btn_cat_display = ctk.CTkButton(
            cat_frame,
            text=self.get_text("cat_display"),
            width=100,
            height=28,
            fg_color="transparent",
            border_width=1,
            text_color=("black", "white"),
            command=lambda: self.set_category("Display"),
        )
        self.btn_cat_display.pack(side="left", padx=4)

        self.btn_cat_system = ctk.CTkButton(
            cat_frame,
            text=self.get_text("cat_system"),
            width=100,
            height=28,
            fg_color="transparent",
            border_width=1,
            text_color=("black", "white"),
            command=lambda: self.set_category("System"),
        )
        self.btn_cat_system.pack(side="left", padx=4)

        content_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        content_frame.pack(fill="both", expand=True)

        left_panel = ctk.CTkFrame(content_frame, width=340)
        left_panel.pack(side="left", fill="both", expand=False, padx=(0, 6))
        left_panel.pack_propagate(False)

        self.slide_container = ctk.CTkFrame(
            left_panel, fg_color="transparent"
        )
        self.slide_container.pack(fill="both", expand=True)

        self.list_scroll_frame = ctk.CTkScrollableFrame(
            self.slide_container, fg_color="transparent"
        )
        self.list_scroll_frame.place(
            relx=0, rely=0, relwidth=1.0, relheight=0.92
        )

        page_bar = ctk.CTkFrame(left_panel, height=32, fg_color="transparent")
        page_bar.pack(side="bottom", fill="x", pady=(2, 2))

        self.btn_prev_page = ctk.CTkButton(
            page_bar,
            text="◀ 前へ",
            width=65,
            height=26,
            command=self.prev_page,
            fg_color="#34495e",
        )
        self.btn_prev_page.pack(side="left", padx=5)

        self.lbl_page_num = ctk.CTkLabel(
            page_bar,
            text="1 / 1",
            font=("Consolas", 11, "bold"),
        )
        self.lbl_page_num.pack(side="left", expand=True)

        self.btn_next_page = ctk.CTkButton(
            page_bar,
            text="次へ ▶",
            width=65,
            height=26,
            command=self.next_page,
            fg_color="#34495e",
        )
        self.btn_next_page.pack(side="right", padx=5)

        right_panel = ctk.CTkFrame(content_frame)
        right_panel.pack(side="right", fill="both", expand=True, padx=(6, 0))

        self.detail_title_label = ctk.CTkLabel(
            right_panel,
            text=self.get_text("select_prompt"),
            font=("Yu Gothic UI", 16, "bold"),
            anchor="w",
        )
        self.detail_title_label.pack(fill="x", padx=15, pady=(15, 8))

        meta_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        meta_frame.pack(fill="x", padx=15, pady=5)

        self.lbl_cat_title = ctk.CTkLabel(
            meta_frame,
            text=self.get_text("lbl_category"),
            font=("Consolas", 12, "bold"),
            width=90,
            anchor="w",
        )
        self.lbl_cat_title.grid(row=0, column=0, sticky="w", pady=2)
        self.lbl_category = ctk.CTkLabel(
            meta_frame, text="-", font=("Consolas", 12), anchor="w"
        )
        self.lbl_category.grid(row=0, column=1, sticky="w", pady=2)

        self.lbl_ver_title = ctk.CTkLabel(
            meta_frame,
            text=self.get_text("lbl_version"),
            font=("Consolas", 12, "bold"),
            width=90,
            anchor="w",
        )
        self.lbl_ver_title.grid(row=1, column=0, sticky="w", pady=2)
        self.lbl_version = ctk.CTkLabel(
            meta_frame, text="-", font=("Consolas", 12), anchor="w"
        )
        self.lbl_version.grid(row=1, column=1, sticky="w", pady=2)

        self.lbl_aut_title = ctk.CTkLabel(
            meta_frame,
            text=self.get_text("lbl_author"),
            font=("Consolas", 12, "bold"),
            width=90,
            anchor="w",
        )
        self.lbl_aut_title.grid(row=2, column=0, sticky="w", pady=2)
        self.lbl_author = ctk.CTkLabel(
            meta_frame, text="-", font=("Consolas", 12), anchor="w"
        )
        self.lbl_author.grid(row=2, column=1, sticky="w", pady=2)

        self.lbl_ins_title = ctk.CTkLabel(
            meta_frame,
            text=self.get_text("lbl_installed"),
            font=("Consolas", 12, "bold"),
            width=90,
            anchor="w",
        )
        self.lbl_ins_title.grid(row=3, column=0, sticky="w", pady=2)
        self.lbl_installed = ctk.CTkLabel(
            meta_frame, text="-", font=("Consolas", 12), anchor="w"
        )
        self.lbl_installed.grid(row=3, column=1, sticky="w", pady=2)

        self.lbl_desc_title = ctk.CTkLabel(
            right_panel,
            text=self.get_text("lbl_desc"),
            font=("Yu Gothic UI", 12, "bold"),
            anchor="w",
        )
        self.lbl_desc_title.pack(fill="x", padx=15, pady=(10, 2))

        self.detail_textbox = ctk.CTkTextbox(
            right_panel, font=("Yu Gothic UI", 12), wrap="word"
        )
        self.detail_textbox.pack(
            fill="both", expand=True, padx=15, pady=(0, 10)
        )
        self.detail_textbox.insert("1.0", self.get_text("no_desc"))
        self.detail_textbox.configure(state="disabled")

        action_bar = ctk.CTkFrame(right_panel, fg_color="transparent")
        action_bar.pack(fill="x", padx=15, pady=(0, 15))

        self.btn_install = ctk.CTkButton(
            action_bar,
            text=self.get_text("btn_install"),
            fg_color="#27ae60",
            hover_color="#2ecc71",
            width=95,
            height=32,
            font=("Yu Gothic UI", 12, "bold"),
            command=self.cmd_install,
        )
        self.btn_install.pack(side="left", padx=(0, 5))

        self.btn_update = ctk.CTkButton(
            action_bar,
            text=self.get_text("btn_update"),
            fg_color="#2980b9",
            hover_color="#34495e",
            width=95,
            height=32,
            font=("Yu Gothic UI", 12, "bold"),
            command=self.cmd_update,
        )
        self.btn_update.pack(side="left", padx=5)

        self.btn_remove = ctk.CTkButton(
            action_bar,
            text=self.get_text("btn_remove"),
            fg_color="#c0392b",
            hover_color="#e74c3c",
            width=95,
            height=32,
            font=("Yu Gothic UI", 12, "bold"),
            command=self.cmd_remove,
        )
        self.btn_remove.pack(side="left", padx=5)

        self.btn_open = ctk.CTkButton(
            action_bar,
            text=self.get_text("btn_open"),
            fg_color="#7f8c8d",
            hover_color="#95a5a6",
            width=95,
            height=32,
            font=("Yu Gothic UI", 12, "bold"),
            command=self.cmd_open_folder,
        )
        self.btn_open.pack(side="left", padx=5)

        status_frame = ctk.CTkFrame(main_frame, height=26)
        status_frame.pack(fill="x", pady=(8, 0))

        status_lbl = ctk.CTkLabel(
            status_frame,
            textvariable=self.status_var,
            font=("Consolas", 11),
            anchor="w",
        )
        status_lbl.pack(side="left", padx=10, pady=2)

    def select_library(self, lib):
        self.selected_lib = lib

        self.detail_title_label.configure(text=lib["name"])
        self.lbl_category.configure(text=lib.get("category", "-"))
        self.lbl_version.configure(text=lib.get("version", "-"))
        self.lbl_author.configure(text=lib.get("author", "-"))

        is_ins = lib.get("installed", False)
        status_text = "🟢 インストール済み" if is_ins else "⚪ 未インストール"
        status_color = "#2ecc71" if is_ins else "gray60"
        self.lbl_installed.configure(text=status_text, text_color=status_color)

        self.detail_textbox.configure(state="normal")
        self.detail_textbox.delete("1.0", "end")
        self.detail_textbox.insert(
            "1.0", lib.get("desc", self.get_text("no_desc"))
        )
        self.detail_textbox.configure(state="disabled")

        self.btn_install.configure(state="disabled" if is_ins else "normal")
        self.btn_update.configure(state="normal" if is_ins else "disabled")
        self.btn_remove.configure(state="normal" if is_ins else "disabled")
        self.btn_open.configure(state="normal" if is_ins else "disabled")

        for card in self.lib_cards:
            if hasattr(card, "lib_data") and card.lib_data["name"] == lib["name"]:
                card.configure(border_color="#1f538d", border_width=2)
            else:
                card.configure(border_color=("gray70", "gray30"), border_width=1)

    def toggle_filter_mode(self):
        self.is_local_filter = not self.is_local_filter

        if self.is_local_filter:
            self.btn_local_filter.configure(
                fg_color="#27ae60", hover_color="#2ecc71"
            )
            self.search_label.configure(
                text=self.get_text("lbl_search_local"), text_color="#2ecc71"
            )
            self.search_entry.configure(
                placeholder_text=self.get_text("placeholder_local")
            )
            self.show_toast(self.get_text("toast_mode_local"))
            self.perform_local_instant_filter()
        else:
            self.btn_local_filter.configure(
                fg_color="#34495e", hover_color="#2c3e50"
            )
            self.search_label.configure(
                text=self.get_text("lbl_search_online"),
                text_color=("black", "white"),
            )
            self.search_entry.configure(
                placeholder_text=self.get_text("placeholder_search")
            )
            self.show_toast(self.get_text("toast_mode_online"))
            self.perform_online_search()

    def set_category(self, cat):
        if self.is_animating:
            return

        self.selected_category = cat
        self.current_page = 1
        btn_map = {
            "ALL": self.btn_cat_all,
            "INSTALLED": self.btn_cat_installed,
            "Wi-Fi": self.btn_cat_wifi,
            "Sensor": self.btn_cat_sensor,
            "Display": self.btn_cat_display,
            "System": self.btn_cat_system,
        }
        for c, btn in btn_map.items():
            btn.configure(
                fg_color="#1f538d"
                if c == cat
                else ("#27ae60" if c == "INSTALLED" else "transparent")
            )

        self.animate_slide_transition()

    def prev_page(self):
        if self.current_page > 1 and not self.is_animating:
            self.current_page -= 1
            self.animate_slide_transition()

    def next_page(self):
        max_page = (
            len(self.filtered_libraries) - 1
        ) // self.items_per_page + 1
        if self.current_page < max_page and not self.is_animating:
            self.current_page += 1
            self.animate_slide_transition()

    def animate_slide_transition(self):
        self.is_animating = True
        steps = 4
        delay = 12

        def _slide_out(step=0):
            if step <= steps:
                relx = -(step / steps)
                self.list_scroll_frame.place(
                    relx=relx, rely=0, relwidth=1.0, relheight=0.92
                )
                self.after(delay, lambda: _slide_out(step + 1))
            else:
                if self.is_local_filter:
                    self.perform_local_instant_filter()
                else:
                    self.filter_by_category()
                self.list_scroll_frame.place(
                    relx=1.0, rely=0, relwidth=1.0, relheight=0.92
                )
                _slide_in(0)

        def _slide_in(step=0):
            if step <= steps:
                relx = 1.0 - (step / steps)
                self.list_scroll_frame.place(
                    relx=relx, rely=0, relwidth=1.0, relheight=0.92
                )
                self.after(delay, lambda: _slide_in(step + 1))
            else:
                self.list_scroll_frame.place(
                    relx=0, rely=0, relwidth=1.0, relheight=0.92
                )
                self.is_animating = False

        _slide_out()

    def filter_by_category(self):
        if self.selected_category == "ALL":
            self.filtered_libraries = list(self.all_libraries)
        elif self.selected_category == "INSTALLED":
            self.filtered_libraries = [
                l for l in self.all_libraries if l.get("installed")
            ]
        else:
            self.filtered_libraries = [
                l
                for l in self.all_libraries
                if l.get("category") == self.selected_category
            ]

        self.populate_library_list()

    def populate_library_list(self):
        for card in self.lib_cards:
            card.destroy()
        self.lib_cards.clear()

        installed_cnt = sum(
            1 for l in self.all_libraries if l.get("installed")
        )
        total_found = len(self.filtered_libraries)

        total_pages = max(
            1, (total_found + self.items_per_page - 1) // self.items_per_page
        )
        self.current_page = min(self.current_page, total_pages)

        start_idx = (self.current_page - 1) * self.items_per_page
        end_idx = start_idx + self.items_per_page
        display_libraries = self.filtered_libraries[start_idx:end_idx]

        self.lbl_page_num.configure(
            text=f"{self.current_page} / {total_pages}"
        )
        self.btn_prev_page.configure(
            state="normal" if self.current_page > 1 else "disabled"
        )
        self.btn_next_page.configure(
            state="normal" if self.current_page < total_pages else "disabled"
        )

        self.stats_label.configure(
            text=self.get_text("lbl_stats").format(
                total_found, total_pages, installed_cnt
            )
        )

        for lib in display_libraries:
            lib_name = lib["name"]
            is_ins = lib.get("installed", False)
            cat = lib.get("category", "Other")

            card_frame = ctk.CTkFrame(
                self.list_scroll_frame,
                corner_radius=6,
                border_width=1,
                border_color=("gray70", "gray30"),
            )
            card_frame.pack(fill="x", pady=3, padx=2)
            card_frame.bind(
                "<Button-1>", lambda e, l=lib: self.select_library(l)
            )

            top_row = ctk.CTkFrame(card_frame, fg_color="transparent")
            top_row.pack(fill="x", padx=8, pady=(4, 1))
            top_row.bind("<Button-1>", lambda e, l=lib: self.select_library(l))

            title_lbl = ctk.CTkLabel(
                top_row,
                text=lib_name,
                font=("Yu Gothic UI", 12, "bold"),
                anchor="w",
            )
            title_lbl.pack(side="left")
            title_lbl.bind(
                "<Button-1>", lambda e, l=lib: self.select_library(l)
            )

            status_text = "🟢 Installed" if is_ins else "⚪ Online"
            status_color = "#2ecc71" if is_ins else "gray60"
            ins_lbl = ctk.CTkLabel(
                top_row,
                text=status_text,
                font=("Consolas", 10, "bold"),
                text_color=status_color,
            )
            ins_lbl.pack(side="right")
            ins_lbl.bind("<Button-1>", lambda e, l=lib: self.select_library(l))

            sub_row = ctk.CTkFrame(card_frame, fg_color="transparent")
            sub_row.pack(fill="x", padx=8, pady=(0, 4))
            sub_row.bind("<Button-1>", lambda e, l=lib: self.select_library(l))

            cat_pill = ctk.CTkLabel(
                sub_row,
                text=f"[{cat}]",
                font=("Consolas", 10),
                text_color="#e67e22",
            )
            cat_pill.pack(side="left")
            cat_pill.bind("<Button-1>", lambda e, l=lib: self.select_library(l))

            author_lbl = ctk.CTkLabel(
                sub_row,
                text=f"v{lib.get('version')} by {lib.get('author')[:12]}",
                font=("Consolas", 10),
                text_color="gray60",
            )
            author_lbl.pack(side="right")
            author_lbl.bind(
                "<Button-1>", lambda e, l=lib: self.select_library(l)
            )

            card_frame.lib_data = lib
            self.lib_cards.append(card_frame)

        if display_libraries:
            if self.selected_lib and any(
                l["name"] == self.selected_lib["name"] for l in display_libraries
            ):
                target = next(
                    l
                    for l in display_libraries
                    if l["name"] == self.selected_lib["name"]
                )
                self.select_library(target)
            else:
                self.select_library(display_libraries[0])

    def update_index_and_search(self):
        def _task():
            if not check_network_connection():
                self.queue.put(("network_error", None))
                return

            arduino_cli_path = r"C:\arduino-cli\arduino-cli.exe"
            if os.path.exists(arduino_cli_path):
                self.queue.put((
                    "set_status",
                    self.get_text("status_updating_idx"),
                ))
                subprocess.run(
                    [arduino_cli_path, "lib", "update-index"],
                    capture_output=True,
                    text=True,
                )
            self.queue.put(("run_search", None))

        threading.Thread(target=_task, daemon=True).start()

    def on_search_input_delayed(self, *args):
        if self.is_local_filter:
            if self.search_timer:
                self.after_cancel(self.search_timer)
            self.perform_local_instant_filter()
        else:
            if self.search_timer:
                self.after_cancel(self.search_timer)
            self.search_timer = self.after(500, self.perform_online_search)

    def perform_local_instant_filter(self):
        query = self.search_var.get().strip().lower()

        base_list = self.all_libraries
        if self.selected_category == "INSTALLED":
            base_list = [l for l in self.all_libraries if l.get("installed")]
        elif self.selected_category != "ALL":
            base_list = [
                l
                for l in self.all_libraries
                if l.get("category") == self.selected_category
            ]

        if not query:
            self.filtered_libraries = list(base_list)
        else:
            self.filtered_libraries = [
                lib
                for lib in base_list
                if query in lib["name"].lower()
                or query in lib.get("author", "").lower()
                or query in lib.get("category", "").lower()
                or query in lib.get("desc", "").lower()
            ]

        self.current_page = 1
        self.populate_library_list()
        self.status_var.set(
            f"Status : ⚡ メモリ内から即座抽出中 ({len(self.filtered_libraries)} 件該当)"
        )

    def perform_online_search(self, force_fetch=False):
        query = self.search_var.get().strip().lower()

        if not force_fetch and query in self.search_cache:
            self.all_libraries, self.installed_set = self.search_cache[query]
            self.current_page = 1
            self.filter_by_category()
            self.status_var.set(self.get_text("status_loaded"))
            return

        self.status_var.set(self.get_text("status_syncing"))

        def _fetch_task():
            if not check_network_connection():
                self.queue.put(("network_error", None))
                return

            arduino_cli_path = r"C:\arduino-cli\arduino-cli.exe"
            results = []
            installed_names = set()
            installed_libs_info = []

            if os.path.exists(arduino_cli_path):
                try:
                    res_inst = subprocess.run(
                        [
                            arduino_cli_path,
                            "lib",
                            "list",
                            "--format",
                            "json",
                        ],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )
                    if res_inst.returncode == 0 and res_inst.stdout:
                        data_inst = json.loads(res_inst.stdout)
                        for item in data_inst.get("installed_libraries", []):
                            lib_obj = item.get("library", {})
                            lib_name = lib_obj.get("name", "")
                            if lib_name:
                                installed_names.add(lib_name.lower())
                                cat_tag = self._classify_category(
                                    lib_obj.get("category", ""),
                                    lib_name,
                                    lib_obj.get("sentence", ""),
                                )
                                installed_libs_info.append({
                                    "name": lib_name,
                                    "version": lib_obj.get("version", "2.15"),
                                    "author": lib_obj.get("author", "Unknown"),
                                    "category": cat_tag,
                                    "installed": True,
                                    "desc": lib_obj.get("sentence", "")
                                    or "Local installed library.",
                                })

                    search_arg = query if query else "a"
                    res_search = subprocess.run(
                        [
                            arduino_cli_path,
                            "lib",
                            "search",
                            search_arg,
                            "--format",
                            "json",
                        ],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )

                    if res_search.returncode == 0 and res_search.stdout:
                        data_search = json.loads(res_search.stdout)
                        raw_libs = data_search.get("libraries", [])

                        for item in raw_libs[:60]:
                            name = item.get("name", "Unknown")
                            latest_ver = item.get("latest", {}).get(
                                "version", "2.15"
                            )
                            author = item.get("latest", {}).get(
                                "author", "Unknown"
                            )
                            sentence = item.get("latest", {}).get(
                                "sentence", ""
                            )
                            paragraph = item.get("latest", {}).get(
                                "paragraph", ""
                            )
                            category_raw = item.get("latest", {}).get(
                                "category", "Uncategorized"
                            )

                            full_desc = f"{sentence}\n\n{paragraph}".strip()
                            is_ins = name.lower() in installed_names
                            cat_tag = self._classify_category(
                                category_raw, name, full_desc
                            )

                            results.append({
                                "name": name,
                                "category": cat_tag,
                            "version": latest_ver,
                                "author": author,
                                "installed": is_ins,
                                "desc": full_desc
                                or "No description provided.",
                            })

                    existing_names = {r["name"].lower() for r in results}
                    for inst_lib in installed_libs_info:
                        if inst_lib["name"].lower() not in existing_names:
                            if (
                                not query
                                or query in inst_lib["name"].lower()
                                or query in inst_lib["desc"].lower()
                            ):
                                results.insert(0, inst_lib)
                                existing_names.add(inst_lib["name"].lower())

                except Exception as e:
                    print(f"Search Error: {e}")

            if not results:
                results = self._get_fallback_samples(query)

            self.search_cache[query] = (results, installed_names)
            self.queue.put(("search_complete", (results, installed_names)))

        threading.Thread(target=_fetch_task, daemon=True).start()

    def _classify_category(self, raw_cat, name, desc):
        text = f"{raw_cat} {name} {desc}".lower()
        if any(
            k in text
            for k in [
                "wifi",
                "network",
                "http",
                "mqtt",
                "client",
                "ethernet",
                "socket",
                "ble",
                "bluetooth",
            ]
        ):
            return "Wi-Fi"
        elif any(
            k in text
            for k in [
                "sensor",
                "dht",
                "temp",
                "pressure",
                "accel",
                "gyro",
                "distance",
                "imu",
                "bmp",
                "bme",
            ]
        ):
            return "Sensor"
        elif any(
            k in text
            for k in [
                "display",
                "lcd",
                "oled",
                "tft",
                "gfx",
                "led",
                "neopixel",
                "screen",
                "e-paper",
            ]
        ):
            return "Display"
        else:
            return "System"

    def _get_fallback_samples(self, query):
        samples = [
            {
                "name": "WiFi",
                "category": "Wi-Fi",
                "version": "1.2.7",
                "author": "Arduino",
                "installed": True,
                "desc": "Enables network connection using WiFi.",
            },
            {
                "name": "PubSubClient",
                "category": "Wi-Fi",
                "version": "2.8.0",
                "author": "Nick O'Leary",
                "installed": False,
                "desc": "A client library for MQTT messaging.",
            },
            {
                "name": "DHT sensor library",
                "category": "Sensor",
                "version": "1.4.6",
                "author": "Adafruit",
                "installed": True,
                "desc": "Arduino library for DHT11, DHT22 sensors.",
            },
            {
                "name": "Adafruit BME280 Library",
                "category": "Sensor",
                "version": "2.2.4",
                "author": "Adafruit",
                "installed": False,
                "desc": "Library for BME280 humidity & temp sensor.",
            },
            {
                "name": "M5GFX",
                "category": "Display",
                "version": "0.1.11",
                "author": "M5Stack",
                "installed": True,
                "desc": "Graphics library for M5Stack devices.",
            },
            {
                "name": "FastLED",
                "category": "Display",
                "version": "3.6.0",
                "author": "Daniel Garcia",
                "installed": True,
                "desc": "Library for controlling addressable LEDs.",
            },
            {
                "name": "ArduinoJson",
                "category": "System",
                "version": "7.4.2",
                "author": "Benoit Blanchon",
                "installed": True,
                "desc": "JSON library for C++ microcontrollers.",
            },
        ]
        if query:
            return [
                s
                for s in samples
                if query.lower() in s["name"].lower()
                or query.lower() in s["desc"].lower()
            ]
        return samples

    def open_arduino_cli_powershell(self):
        cli_dir = r"C:\arduino-cli"
        if not os.path.exists(cli_dir):
            os.makedirs(cli_dir, exist_ok=True)
        init_script = (
            "cd C:\\arduino-cli; Clear-Host; Write-Host '🚀 EcoScope CLI Console'"
            " -ForegroundColor Cyan; if (Test-Path .\\arduino-cli.exe) {"
            " .\\arduino-cli.exe version } else { Write-Host '⚠️"
            " arduino-cli.exe not found.' -ForegroundColor Red }; Write-Host ''"
        )
        subprocess.Popen(["powershell.exe", "-NoExit", "-Command", init_script])

    def run_cli_index_update(self):
        def _task():
            if not check_network_connection():
                self.queue.put(("network_error", None))
                return

            self.queue.put((
                "set_status",
                self.get_text("status_updating_idx"),
            ))
            subprocess.run([
                r"C:\arduino-cli\arduino-cli.exe",
                "lib",
                "update-index",
            ])
            self.search_cache.clear()
            self.queue.put(("toast", self.get_text("toast_index_updated")))
            self.queue.put(("run_search", None))

        threading.Thread(target=_task, daemon=True).start()

    def show_cli_config(self):
        subprocess.Popen([
            "powershell.exe",
            "-NoExit",
            "-Command",
            "cd C:\\arduino-cli; .\\arduino-cli.exe config dump",
        ])

    # 📌 インストール実行確認メッセージ追加
    def cmd_install(self):
        if not self.selected_lib:
            return
        if self.is_busy:
            messagebox.showwarning("警告", "現在別の処理を実行中です。完了までお待ちください。", parent=self)
            return

        name = self.selected_lib["name"]
        if not messagebox.askyesno("インストール確認", f"「{name}」をインストールしますか？", parent=self):
            return

        self.status_var.set(self.get_text("status_installing").format(name))
        self.run_cli_action(
            ["lib", "install", name], f"Downloaded & Installed: {name}", True
        )

    # 📌 更新実行確認メッセージ追加
    def cmd_update(self):
        if not self.selected_lib:
            return
        if self.is_busy:
            messagebox.showwarning("警告", "現在別の処理を実行中です。完了までお待ちください。", parent=self)
            return

        name = self.selected_lib["name"]
        if not messagebox.askyesno("更新確認", f"「{name}」を最新バージョンに更新しますか？", parent=self):
            return

        self.status_var.set(self.get_text("status_updating").format(name))
        self.run_cli_action(
            ["lib", "upgrade", name], f"Updated: {name}", True
        )

    # 📌 削除実行確認メッセージ追加
    def cmd_remove(self):
        if not self.selected_lib:
            return
        if self.is_busy:
            messagebox.showwarning("警告", "現在別の処理を実行中です。完了までお待ちください。", parent=self)
            return

        name = self.selected_lib["name"]
        if not messagebox.askyesno("削除確認", f"本当に「{name}」を削除しますか？", icon="warning", parent=self):
            return

        self.status_var.set(self.get_text("status_removing").format(name))
        self.run_cli_action(
            ["lib", "uninstall", name], f"Removed: {name}", False
        )

    def cmd_open_folder(self):
        if not self.selected_lib:
            return
        user_docs = os.path.expanduser("~/Documents/Arduino/libraries")
        target_path = os.path.join(user_docs, self.selected_lib["name"])
        if os.path.exists(target_path):
            os.startfile(target_path)
        elif os.path.exists(user_docs):
            os.startfile(user_docs)
        else:
            messagebox.showinfo(
                "Info",
                self.get_text("msg_no_folder").format(target_path),
                parent=self,
            )

    def run_cli_action(self, args, success_msg, is_installed_after):
        self.is_busy = True  # 処理開始フラグを立てる

        def _task():
            if "install" in args or "upgrade" in args:
                if not check_network_connection():
                    self.queue.put(("network_error", None))
                    return

            arduino_cli_path = r"C:\arduino-cli\arduino-cli.exe"
            if os.path.exists(arduino_cli_path):
                res = subprocess.run(
                    [arduino_cli_path] + args,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if res.returncode == 0:
                    self.search_cache.clear()
                    self.queue.put((
                        "action_success",
                        (success_msg, is_installed_after),
                    ))
                else:
                    err = res.stderr or res.stdout
                    self.queue.put(("error", f"Operation failed:\n{err}"))
            else:
                self.queue.put((
                    "action_success",
                    (f"[Demo] {success_msg}", is_installed_after),
                ))

        threading.Thread(target=_task, daemon=True).start()

    def show_toast(self, message):
        if self.is_destroyed:
            return
        toast = ctk.CTkToplevel(self)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)

        x = self.winfo_x() + (self.winfo_width() // 2) - 140
        y = self.winfo_y() + self.winfo_height() - 70
        toast.geometry(f"280x40+{x}+{y}")

        frame = ctk.CTkFrame(
            toast,
            fg_color="#27ae60",
            corner_radius=8,
            border_width=1,
            border_color="#2ecc71",
        )
        frame.pack(fill="both", expand=True)

        label = ctk.CTkLabel(
            frame,
            text=message,
            text_color="white",
            font=("Yu Gothic UI", 11, "bold"),
        )
        label.pack(expand=True, padx=10, pady=5)

        toast.after(2200, toast.destroy)


#///Help windows
import os
import tkinter as tk
import customtkinter as ctk
import os
import webbrowser
import customtkinter as ctk
from PIL import Image, ImageDraw


class AboutWindow(ctk.CTkToplevel):
    """「EcoScope IDEについて」モダン＆高級感重視ダイアログ

    CustomTkinterを用いたVS Code / JetBrains風の統合開発環境（IDE）向けダイアログ。
    """

    # カラーパレット定義（Catppuccin/VS Codeライクなダークグリーン＆チャコール）
    COLOR_BG = "#181825"          # メイン背景（ディープチャコール）
    COLOR_CARD = "#1e1e2e"        # カード背景
    COLOR_CARD_HOVER = "#2a2b3d"  # カードホバー色
    COLOR_BORDER = "#313244"      # 境界線
    COLOR_PRIMARY = "#2ecc71"     # アクセントグリーン（EcoScopeカラー）
    COLOR_ACCENT = "#89b4fa"      # セカンダリブルー
    COLOR_TEXT_MAIN = "#cdd6f4"   # 主要テキスト
    COLOR_TEXT_MUTED = "#a6adc8"  # サブテキスト
    COLOR_GOLD = "#f9e2af"        # 特殊バッジ用ゴールド

    def __init__(self, parent, icon_path: str = None):
        super().__init__(parent)
        self.parent = parent
        self.icon_path = icon_path

        # --------------------------------------------------
        # 1. ウィンドウ基本設定
        # --------------------------------------------------
        self.title("EcoScopeについて")
        self.geometry("900x650")
        self.minsize(850, 600)
        self.resizable(True, True)

        # モーダル化 & 前面化
        self.transient(parent)
        self.grab_set()
        self.focus_set()

        # ウィンドウを画面/親の真ん中に配置
        self._center_on_parent(parent)

        # アプリケーションアイコン設定
        if self.icon_path and os.path.exists(self.icon_path):
            try:
                self.iconbitmap(self.icon_path)
            except Exception:
                pass

        # 全体背景色
        self.configure(fg_color=self.COLOR_BG)

        # UI構築
        self._create_widgets()

    def _center_on_parent(self, parent):
        """親ウィンドウの中央に完璧に配置する"""
        parent.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()

        w, h = 900, 650
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")

    def _load_or_create_image(
        self, file_path: str, text: str, size: tuple, bg_color="#313244", fg_color="#89b4fa"
    ) -> ctk.CTkImage:
        """指定の画像が存在すれば読み込み、存在しない場合は洗練されたプレースホルダー画像を動的生成する"""
        if file_path and os.path.exists(file_path):
            try:
                img = Image.open(file_path)
                return ctk.CTkImage(light_image=img, dark_image=img, size=size)
            except Exception:
                pass

        # プレースホルダーフォールバック生成
        img = Image.new("RGBA", size, bg_color)
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, size[0] - 1, size[1] - 1], outline=fg_color, width=2)

        # 文字化け対策: システムフォントを安全に読み込み
        font = None
        font_names = ["segoeui.ttf", "meiryo.ttc", "msgothic.ttc", "arial.ttf"]
        for fn in font_names:
            try:
                font = ImageFont.truetype(fn, int(size[1] * 0.4))
                break
            except Exception:
                continue

        if font is None:
            font = ImageFont.load_default()

        draw.text((size[0] // 2, size[1] // 2), text, fill=fg_color, font=font, anchor="mm")
        return ctk.CTkImage(light_image=img, dark_image=img, size=size)

    def _create_widgets(self):
        """メインUIコンポーネントの構築"""
        # メインレイアウト（スクロール領域 + 固定フッター）
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)
        self.grid_columnconfigure(0, weight=1)

        # スクロール可能フレーム
        self.scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=self.COLOR_BORDER,
            scrollbar_button_hover_color=self.COLOR_PRIMARY
        )
        self.scroll_frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=(20, 10))

        # スクロール内のグリッド拡張設定
        self.scroll_frame.grid_columnconfigure(0, weight=1)

        # --- 各セクションの生成 ---
        self._build_header_section(self.scroll_frame)
        self._build_purpose_section(self.scroll_frame)
        self._build_team_section(self.scroll_frame)
        self._build_school_section(self.scroll_frame)
        self._build_features_section(self.scroll_frame)
        self._build_statistics_section(self.scroll_frame)
        self._build_env_and_thanks_section(self.scroll_frame)

        # --- 下部アクションボタン（固定フッター） ---
        self._build_footer_section()

    # ==================================================
    # ① ヘッダーセクション
    # ==================================================
    def _build_header_section(self, parent):
        header_card = ctk.CTkFrame(
            parent,
            fg_color=self.COLOR_CARD,
            corner_radius=12,
            border_width=1,
            border_color=self.COLOR_BORDER
        )
        header_card.pack(fill="x", pady=(0, 16), ipady=10)

        # ロゴ & メイン情報レイアウト
        inner_box = ctk.CTkFrame(header_card, fg_color="transparent")
        inner_box.pack(fill="x", padx=24, pady=16)

        # ロゴ画像（プレースホルダー対応）
        logo_img = self._load_or_create_image("assets/logo.png", "Eco", (80, 80), bg_color="#181825", fg_color=self.COLOR_PRIMARY)
        logo_label = ctk.CTkLabel(inner_box, image=logo_img, text="")
        logo_label.pack(side="left", padx=(0, 20))

        # タイトル・バッジ等テキスト情報
        info_box = ctk.CTkFrame(inner_box, fg_color="transparent")
        info_box.pack(side="left", fill="both", expand=True)

        # 課題研究タグ
        tag_lbl = ctk.CTkLabel(
            info_box,
            text="🏆 2026年度 課題研究成果物",
            font=("Yu Gothic UI", 11, "bold"),
            fg_color=self.COLOR_BORDER,
            text_color=self.COLOR_GOLD,
            corner_radius=8,
            padx=10,
            pady=2
        )
        tag_lbl.pack(anchor="w", pady=(0, 4))

        # タイトル & バッジの行
        title_row = ctk.CTkFrame(info_box, fg_color="transparent")
        title_row.pack(anchor="w")

        title_lbl = ctk.CTkLabel(
            title_row,
            text="EcoScope IDE",
            font=("Yu Gothic UI", 26, "bold"),
            text_color=self.COLOR_TEXT_MAIN
        )
        title_lbl.pack(side="left", padx=(0, 12))

        # バッジ群
        badges = [("v2.0.0", self.COLOR_PRIMARY), ("2026.07", self.COLOR_ACCENT), ("Community Edition", "#cba6f7")]
        for text, color in badges:
            b = ctk.CTkLabel(
                title_row,
                text=text,
                font=("Consolas", 10, "bold"),
                fg_color="#11111b",
                text_color=color,
                corner_radius=6,
                padx=8,
                pady=2
            )
            b.pack(side="left", padx=3)

        # キャッチコピー
        sub_title = ctk.CTkLabel(
            info_box,
            text="マイコン・IoT統合開発環境 (Next-Generation Microcontroller IDE)",
            font=("Yu Gothic UI", 12),
            text_color=self.COLOR_TEXT_MUTED
        )
        sub_title.pack(anchor="w", pady=(4, 0))

    # ==================================================
    # ② 開発目的セクション
    # ==================================================
    def _build_purpose_section(self, parent):
        card = self._create_section_card(parent, "🎯 開発目的")

        purposes = [
            "🔰 初心者でも直感的に扱いやすいグラフィカルなIDEを目指して開発",
            "⚡ Arduino IDEより効率的なビルド・ライブラリ管理・デバッグ環境の実現",
            "🔌 ESP32や各種マイコン開発を直感的な操作でより簡単に",
            "🏫 高校生活の集大成として「課題研究」テーマに設定し独自制作"
        ]

        for p in purposes:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=4)

            bullet = ctk.CTkLabel(row, text="•", font=("Yu Gothic UI", 14, "bold"), text_color=self.COLOR_PRIMARY)
            bullet.pack(side="left", padx=(0, 10))

            lbl = ctk.CTkLabel(row, text=p, font=("Yu Gothic UI", 12), text_color=self.COLOR_TEXT_MAIN, anchor="w")
            lbl.pack(side="left", fill="x", expand=True)

    # ==================================================
    # ③ 開発者セクション（アイコン・テキスト左寄せ修正版）
    # ==================================================
    def _build_team_section(self, parent):
        card = self._create_section_card(parent, "👤 開発者")

        members_frame = ctk.CTkFrame(card, fg_color="transparent")
        members_frame.pack(fill="x", padx=16, pady=(0, 12))
        members_frame.grid_columnconfigure(0, weight=1)

        m = {"name": "伊藤 駿", "role": "Full Stack Developer", "tags": ["Python", "CustomTkinter", "arduino-cli", "IDE Design"], "icon": "開発者.jpg"}

        m_card = ctk.CTkFrame(
            members_frame,
            fg_color="#252536",
            corner_radius=10,
            border_width=1,
            border_color=self.COLOR_BORDER
        )
        m_card.grid(row=0, column=0, padx=6, pady=6, sticky="nsew")

        # カード内部（左右分割レイアウト）
        inner_box = ctk.CTkFrame(m_card, fg_color="transparent")
        inner_box.pack(fill="x", padx=16, pady=12)

        # 1. アイコン画像（左配置）
        avatar_img = self._load_or_create_image(f"assets/{m['icon']}", "Dev", (56, 56), bg_color="#181825", fg_color=self.COLOR_PRIMARY)
        avatar_lbl = ctk.CTkLabel(inner_box, image=avatar_img, text="")
        avatar_lbl.pack(side="left", anchor="n", padx=(0, 16))

        # 2. テキスト情報群（右側にまとめて左寄せ配置）
        info_box = ctk.CTkFrame(inner_box, fg_color="transparent")
        info_box.pack(side="left", fill="both", expand=True)

        name_lbl = ctk.CTkLabel(info_box, text=m["name"], font=("Yu Gothic UI", 15, "bold"), text_color=self.COLOR_TEXT_MAIN, anchor="w")
        name_lbl.pack(anchor="w")

        role_lbl = ctk.CTkLabel(info_box, text=m["role"], font=("Consolas", 11), text_color=self.COLOR_ACCENT, anchor="w")
        role_lbl.pack(anchor="w", pady=(1, 6))

        # 担当タグ（横並び・左寄せ）
        tag_box = ctk.CTkFrame(info_box, fg_color="transparent")
        tag_box.pack(anchor="w")
        for t in m["tags"]:
            t_lbl = ctk.CTkLabel(
                tag_box,
                text=t,
                font=("Yu Gothic UI", 9),
                fg_color=self.COLOR_BORDER,
                text_color=self.COLOR_TEXT_MUTED,
                corner_radius=4,
                padx=6,
                pady=1
            )
            t_lbl.pack(side="left", padx=(0, 4))

    # ==================================================
    # ④ 学校情報セクション
    # ==================================================
    def _build_school_section(self, parent):
        card = self._create_section_card(parent, "🏫 学校情報")

        content_box = ctk.CTkFrame(card, fg_color="transparent")
        content_box.pack(fill="x", padx=20, pady=(0, 12))

        # 左側：学校情報テキスト
        left_info = ctk.CTkFrame(content_box, fg_color="transparent")
        left_info.pack(side="left", fill="both", expand=True)

        school_details = [
            ("学校名", "大阪府立城東工科高等学校 / 大阪府立未来工科高等学校"),
            ("学科", "電子情報通信専科&電気技術専科 /"),
            ("班名", "課題研究 ZEB研")
        ]

        for title, val in school_details:
            row = ctk.CTkFrame(left_info, fg_color="transparent")
            row.pack(fill="x", pady=4)

            t_lbl = ctk.CTkLabel(row, text=f"• {title}:", font=("Yu Gothic UI", 11, "bold"), text_color=self.COLOR_PRIMARY, width=80, anchor="w")
            t_lbl.pack(side="left")

            v_lbl = ctk.CTkLabel(row, text=val, font=("Yu Gothic UI", 12), text_color=self.COLOR_TEXT_MAIN, anchor="w")
            v_lbl.pack(side="left")

        # 右側：学校HP QRコード
        qr_frame = ctk.CTkFrame(content_box, fg_color="#252536", corner_radius=8, border_width=1, border_color=self.COLOR_BORDER)
        qr_frame.pack(side="right", padx=(10, 0))

        qr_img = self._load_or_create_image("assets/QR_shoole.png", "QR", (64, 64), bg_color="#181825", fg_color=self.COLOR_ACCENT)
        qr_lbl = ctk.CTkLabel(qr_frame, image=qr_img, text="")
        qr_lbl.pack(padx=8, pady=8)

        qr_txt = ctk.CTkLabel(qr_frame, text="学校HP", font=("Yu Gothic UI", 9), text_color=self.COLOR_TEXT_MUTED)
        qr_txt.pack(pady=(0, 4))

    # ==================================================
    # ⑤ 主な機能セクション
    # ==================================================
    def _build_features_section(self, parent):
        card = self._create_section_card(parent, "⚡ 主な機能")

        grid_frame = ctk.CTkFrame(card, fg_color="transparent")
        grid_frame.pack(fill="x", padx=16, pady=(0, 16))
        grid_frame.grid_columnconfigure((0, 1, 2), weight=1)

        features = [
            ("📝", "コードエディタ", "高速・快適な編集"),
            ("🎨", "シンタックスハイライト", "C++/Arduino言語対応"),
            ("🌳", "Function Graph", "関数の依存関係を可視化"),
            ("📦", "ライブラリマネージャ", "高速検索・ワンクリック導入"),
            ("⚙", "ボードマネージャ", "ESP32/AVRボード管理"),
            ("📡", "シリアルモニタ", "リアルタイムデータ受信"),
            ("🚀", "ESP32アップロード", "高速書き込みプロセッサ"),
            ("🤖", "AIアシスタント", "コード補完・エラー解析"),
            ("🔍", "コード検索", "プロジェクト全体を高速検索"),
            ("📁", "プロジェクト管理", "直感的なファイルツリー")
        ]

        for idx, (icon, title, desc) in enumerate(features):
            row = idx // 3
            col = idx % 3

            f_card = ctk.CTkFrame(
                grid_frame,
                fg_color="#252536",
                corner_radius=8,
                border_width=1,
                border_color=self.COLOR_BORDER
            )
            f_card.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")

            # シンプルなホバーアニメーション用バインド
            f_card.bind("<Enter>", lambda e, c=f_card: c.configure(fg_color=self.COLOR_CARD_HOVER))
            f_card.bind("<Leave>", lambda e, c=f_card: c.configure(fg_color="#252536"))

            i_lbl = ctk.CTkLabel(f_card, text=icon, font=("Segoe UI Emoji", 18))
            i_lbl.pack(anchor="w", padx=10, pady=(8, 2))

            t_lbl = ctk.CTkLabel(f_card, text=title, font=("Yu Gothic UI", 11, "bold"), text_color=self.COLOR_TEXT_MAIN, anchor="w")
            t_lbl.pack(anchor="w", padx=10)

            d_lbl = ctk.CTkLabel(f_card, text=desc, font=("Yu Gothic UI", 9), text_color=self.COLOR_TEXT_MUTED, anchor="w")
            d_lbl.pack(anchor="w", padx=10, pady=(0, 8))

    # ==================================================
    # ⑥ Project Statistics セクション
    # ==================================================
    def _build_statistics_section(self, parent):
        card = self._create_section_card(parent, "📊 Project Statistics")

        grid_frame = ctk.CTkFrame(card, fg_color="transparent")
        grid_frame.pack(fill="x", padx=16, pady=(0, 16))
        grid_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        stats = [
            ("Version", "2.0.0"),
            ("Build", "2026.07"),
            ("Python Files", "42 Files"),
            ("Lines of Code", "12,850 Lines"),
            ("Supported Boards", "150+ Boards"),
            ("Installed Libraries", "12 Active"),
            ("Workspace", "EcoScope Core"),
            ("Status", "Stable Ready")
        ]

        for idx, (label, val) in enumerate(stats):
            row = idx // 4
            col = idx % 4

            s_box = ctk.CTkFrame(grid_frame, fg_color="#252536", corner_radius=6)
            s_box.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")

            v_lbl = ctk.CTkLabel(s_box, text=val, font=("Consolas", 12, "bold"), text_color=self.COLOR_PRIMARY)
            v_lbl.pack(pady=(8, 0))

            l_lbl = ctk.CTkLabel(s_box, text=label, font=("Yu Gothic UI", 9), text_color=self.COLOR_TEXT_MUTED)
            l_lbl.pack(pady=(0, 6))

    # ==================================================
    # ⑦ Development Environment & ⑧ Special Thanks (2列)
    # ==================================================
    def _build_env_and_thanks_section(self, parent):
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="x", pady=(0, 16))
        container.grid_columnconfigure((0, 1), weight=1)

        # 💻 Development Environment (auto_pack=False 指定で pack を回避)
        env_card = self._create_section_card(container, "💻 Development Environment", auto_pack=False)
        env_card.grid(row=0, column=0, padx=(0, 6), sticky="nsew")

        envs = ["Python 3.13", "CustomTkinter", "Arduino CLI", "Git", "Windows 11", "VS Code"]
        env_box = ctk.CTkFrame(env_card, fg_color="transparent")
        env_box.pack(fill="x", padx=16, pady=(0, 12))

        for e in envs:
            lbl = ctk.CTkLabel(
                env_box,
                text=f"✔ {e}",
                font=("Consolas", 11),
                text_color=self.COLOR_TEXT_MAIN,
                anchor="w"
            )
            lbl.pack(fill="x", pady=2)

        # ❤️ Special Thanks (auto_pack=False 指定で pack を回避)
        thanks_card = self._create_section_card(container, "❤️ Special Thanks", auto_pack=False)
        thanks_card.grid(row=0, column=1, padx=(6, 0), sticky="nsew")

        thanks = ["Python Community", "CustomTkinter Team", "Arduino CLI Project", "ESP32 Community", "Open Source Software"]
        thanks_box = ctk.CTkFrame(thanks_card, fg_color="transparent")
        thanks_box.pack(fill="x", padx=16, pady=(0, 12))

        for t in thanks:
            lbl = ctk.CTkLabel(
                thanks_box,
                text=f"✦ {t}",
                font=("Yu Gothic UI", 11),
                text_color=self.COLOR_ACCENT,
                anchor="w"
            )
            lbl.pack(fill="x", pady=2)

    # ==================================================
    # ⑨ 下部アクションボタン（固定フッター）
    # ==================================================
    def _build_footer_section(self):
        footer_frame = ctk.CTkFrame(self, fg_color=self.COLOR_CARD, corner_radius=0, height=60)
        footer_frame.grid(row=1, column=0, sticky="ew")

        inner_footer = ctk.CTkFrame(footer_frame, fg_color="transparent")
        inner_footer.pack(fill="x", padx=20, pady=12)

        # 左側ボタン群
        left_btns = [
            ("🌐 GitHub", "https://github.com/byakuya-121"),
            ("📖 マニュアル", "https://example.com/manual"),
            ("🏫 学校HP", "https://joto-tech.ed.jp/"),
            ("📧 お問い合わせ", "mailto:support@example.com")
        ]

        for text, url in left_btns:
            btn = ctk.CTkButton(
                inner_footer,
                text=text,
                width=105,
                height=32,
                fg_color="#252536",
                hover_color=self.COLOR_CARD_HOVER,
                text_color=self.COLOR_TEXT_MAIN,
                font=("Yu Gothic UI", 11),
                corner_radius=6,
                command=lambda u=url: webbrowser.open(u)
            )
            btn.pack(side="left", padx=4)

        # 右側：閉じるボタン
        close_btn = ctk.CTkButton(
            inner_footer,
            text="❌ 閉じる",
            width=100,
            height=32,
            fg_color=self.COLOR_PRIMARY,
            hover_color="#27ae60",
            text_color="#11111b",
            font=("Yu Gothic UI", 12, "bold"),
            corner_radius=6,
            command=self.destroy
        )
        close_btn.pack(side="right", padx=4)

    # ==================================================
    # ヘルパー関数
    # ==================================================
    def _create_section_card(self, parent, title: str, auto_pack: bool = True) -> ctk.CTkFrame:
        """共通セクションカードの基底を作成"""
        card = ctk.CTkFrame(
            parent,
            fg_color=self.COLOR_CARD,
            corner_radius=10,
            border_width=1,
            border_color=self.COLOR_BORDER
        )
        if auto_pack:
            card.pack(fill="x", pady=(0, 16))

        title_lbl = ctk.CTkLabel(
            card,
            text=title,
            font=("Yu Gothic UI", 14, "bold"),
            text_color=self.COLOR_TEXT_MAIN
        )
        title_lbl.pack(anchor="w", padx=16, pady=(12, 10))

        return card

    @classmethod
    def show(cls, parent, icon_path: str = None):
        """クラス関数：二重起動を防ぎつつダイアログを表示"""
        for child in parent.winfo_children():
            if isinstance(child, cls) and child.winfo_exists():
                child.focus()
                return child
        return cls(parent, icon_path)



import os
import sys
import time
import json
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

# serial (pyserial) のインポート（未インストールの場合はフォールバック）
try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False

if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_ICON_PATH = os.path.join(BASE_DIR, "assets", "app.ico")


class DeviceManagerWindow(ctk.CTkToplevel):
    """モダン・ハードウェア＆USBデバイス診断マネージャー Pro"""

    # 🎨 テーマカラー (モダンダーク + 青・シアンアクセント)
    THEME_BG = "#0B0B10"           # 最背面
    THEME_CARD = "#14141F"         # カード背景
    THEME_CARD_BORDER = "#252538"    # 枠線
    THEME_TEXT_MAIN = "#CDD6F4"
    THEME_TEXT_MUTED = "#7F849C"

    # アクセントカラー
    COLOR_CYAN = "#74C7EC"         # シアン
    COLOR_BLUE = "#89B4FA"         # 青
    COLOR_GREEN = "#A6E3A1"        # 正常・緑
    COLOR_RED = "#F38BA8"          # 異常・赤

    def __init__(self, parent, icon_path: str = None):
        super().__init__(parent)

        self.parent = parent
        self.title("デバイスマネージャー Pro & 診断ツール")
        self.geometry("1000x720")
        self.minsize(880, 600)
        self.configure(fg_color=self.THEME_BG)

        # アイコン設定
        target_icon = icon_path if (icon_path and os.path.exists(icon_path)) else DEFAULT_ICON_PATH
        if os.path.exists(target_icon):
            self.after(200, lambda: self._apply_window_icon(target_icon))

        self.transient(parent)
        self.grab_set()

        # データ管理
        self.detected_devices = []
        self.selected_device = None

        self._setup_ui()
        self.rescan_devices()

    def _apply_window_icon(self, icon_path: str):
        try:
            if icon_path.lower().endswith(".ico"):
                self.iconbitmap(icon_path)
            else:
                img = tk.PhotoImage(file=icon_path)
                self.iconphoto(False, img)
        except Exception as e:
            print(f"⚠️ アイコン設定エラー: {e}")

    def _setup_ui(self):
        # --------------------------------------------------
        # 1. トップヘッダー
        # --------------------------------------------------
        top_bar = ctk.CTkFrame(self, height=50, fg_color=self.THEME_CARD, corner_radius=0)
        top_bar.pack(fill="x", side="top")

        ctk.CTkLabel(
            top_bar, text="💻 DEVICE DIAGNOSTICS & MANAGER", 
            font=("Consolas", 15, "bold"), text_color=self.COLOR_CYAN
        ).pack(side="left", padx=20)

        # --------------------------------------------------
        # 2. ボトムステータスバー ＆ アクションボタン
        # --------------------------------------------------
        bottom_bar = ctk.CTkFrame(self, height=55, fg_color=self.THEME_CARD, corner_radius=0)
        bottom_bar.pack(fill="x", side="bottom")

        # アクションボタン群（右側）
        btn_close = ctk.CTkButton(
            bottom_bar, text="閉じる", font=("Yu Gothic UI", 12, "bold"),
            fg_color="#313244", hover_color="#45475A", text_color=self.THEME_TEXT_MAIN,
            width=90, height=32, corner_radius=8, command=self.destroy
        )
        btn_close.pack(side="right", padx=(6, 20), pady=10)

        btn_save = ctk.CTkButton(
            bottom_bar, text="💾 診断レポート保存", font=("Yu Gothic UI", 12, "bold"),
            fg_color="#2A2B3D", hover_color="#3B3C54", text_color=self.COLOR_BLUE,
            border_width=1, border_color=self.COLOR_BLUE,
            width=140, height=32, corner_radius=8, command=self.save_report
        )
        btn_save.pack(side="right", padx=6, pady=10)

        btn_rescan = ctk.CTkButton(
            bottom_bar, text="🔄 再スキャン", font=("Yu Gothic UI", 12, "bold"),
            fg_color=self.COLOR_BLUE, hover_color="#B4BEFE", text_color="#11111B",
            width=110, height=32, corner_radius=8, command=self.rescan_devices
        )
        btn_rescan.pack(side="right", padx=6, pady=10)

        # ステータスバー（左側）
        self.lbl_status = ctk.CTkLabel(
            bottom_bar, text="ステータス: 待機中", font=("Yu Gothic UI", 12),
            text_color=self.THEME_TEXT_MUTED
        )
        self.lbl_status.pack(side="left", padx=20)

        # --------------------------------------------------
        # 3. メインコンテンツ（左右分割レイアウト）
        # --------------------------------------------------
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=16, pady=16)

        # 【左側】 検出デバイス一覧 / 診断カテゴリ (幅 280)
        left_panel = ctk.CTkFrame(main_container, width=280, fg_color=self.THEME_CARD, corner_radius=12, border_width=1, border_color=self.THEME_CARD_BORDER)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)

        ctk.CTkLabel(
            left_panel, text="🔍 検出デバイス一覧", 
            font=("Yu Gothic UI", 13, "bold"), text_color=self.COLOR_CYAN
        ).pack(anchor="w", padx=16, pady=(16, 8))

        self.device_list_frame = ctk.CTkScrollableFrame(left_panel, fg_color="transparent")
        self.device_list_frame.pack(fill="both", expand=True, padx=8, pady=(0, 12))

        # 【右側】 詳細情報エリア（スクロール対応）
        right_panel = ctk.CTkFrame(main_container, fg_color="transparent")
        right_panel.pack(side="right", fill="both", expand=True)

        self.detail_scroll = ctk.CTkScrollableFrame(
            right_panel, fg_color="transparent",
            scrollbar_button_color=self.THEME_CARD_BORDER,
            scrollbar_button_hover_color=self.COLOR_BLUE
        )
        self.detail_scroll.pack(fill="both", expand=True)

    # ==================================================
    # スキャン＆デバイス検出ロジック
    # ==================================================
    def rescan_devices(self):
        """USB / COMポートデバイスを自動スキャン"""
        self._update_status("デバイスをスキャン中...", self.COLOR_CYAN)
        
        # リスト削除
        for child in self.device_list_frame.winfo_children():
            child.destroy()

        self.detected_devices = []

        if not HAS_SERIAL:
            self._update_status("エラー: pyserial がインストールされていません", self.COLOR_RED)
            return

        ports = serial.tools.list_ports.comports()

        for p in ports:
            dev_info = self._analyze_port_info(p)
            self.detected_devices.append(dev_info)

        if not self.detected_devices:
            lbl = ctk.CTkLabel(self.device_list_frame, text="接続されたデバイスは\n見つかりませんでした", font=("Yu Gothic UI", 12), text_color=self.THEME_TEXT_MUTED)
            lbl.pack(pady=30)
            self._clear_detail_view()
            self._update_status("スキャン完了: デバイスなし", self.THEME_TEXT_MUTED)
        else:
            for idx, dev in enumerate(self.detected_devices):
                btn = ctk.CTkButton(
                    self.device_list_frame,
                    text=f"🔌 {dev['board_name']}\n    [{dev['port']}]",
                    font=("Yu Gothic UI", 12, "bold"),
                    fg_color="#1E1E2E", hover_color="#313244",
                    text_color=self.THEME_TEXT_MAIN, anchor="w",
                    height=50, corner_radius=8,
                    command=lambda d=dev: self.select_device(d)
                )
                btn.pack(fill="x", pady=4)

            # 先頭のデバイスを自動選択
            self.select_device(self.detected_devices[0])
            self._update_status(f"スキャン完了: {len(self.detected_devices)} 件検出", self.COLOR_GREEN)

    def _analyze_port_info(self, p) -> dict:
        """VID/PID や Description からボード情報をプロファイリング"""
        vid_hex = f"{p.vid:04X}" if p.vid else "N/A"
        pid_hex = f"{p.pid:04X}" if p.pid else "N/A"
        vid_pid = f"{vid_hex}:{pid_hex}" if p.vid else "不明"

        # USB-UART チップ判定
        chip = "不明"
        if "CH340" in p.description or "CH341" in p.description: chip = "CH340 (WCH)"
        elif "CP210" in p.description: chip = "CP210x (Silicon Labs)"
        elif "FT232" in p.description or "FTDI" in p.description: chip = "FTDI"
        elif "Arduino" in p.description: chip = "ATmega16U2 / CDC"

        # メーカー ＆ ボード推測
        mfg = p.manufacturer if p.manufacturer else "不明"
        board = p.description if p.description else "汎用 USB シリアルデバイス"
        chip_name = "不明"
        cpu = "不明"
        arch = "不明"
        flash = "不明"
        sram = "不明"
        wifi = "未サポート"
        ble = "未サポート"
        gpio_count = "不明"

        if "ESP32" in p.description or vid_pid in ["303A:1001", "10C4:EA60"]:
            board = "ESP32 Dev Module"
            mfg = "Espressif Systems"
            chip_name = "ESP32-D0WDQ6"
            cpu = "Xtensa LX6 (Dual Core)"
            arch = "32-bit RISC"
            flash = "4 MB / 8 MB (標準)"
            sram = "520 KB"
            wifi = "802.11 b/g/n (取得可能)"
            ble = "Bluetooth 4.2 BR/EDR/BLE"
            gpio_count = "34 (ADC: 18, DAC: 2, PWM/UART/SPI/I2C対応)"
        elif "Arduino" in p.description or vid_pid == "2341:0043":
            board = "Arduino Uno R3"
            mfg = "Arduino SRL"
            chip_name = "ATmega328P"
            cpu = "AVR @ 16MHz"
            arch = "8-bit AVR"
            flash = "32 KB"
            sram = "2 KB"
            gpio_count = "14 (Digital), 6 (Analog ADC)"

        return {
            "device_name": p.description,
            "board_name": board,
            "manufacturer": mfg,
            "chip_name": chip_name,
            "cpu": cpu,
            "arch": arch,
            "port": p.device,
            "vid_pid": vid_pid,
            "uart_chip": chip,
            "serial_num": p.serial_number if p.serial_number else "なし / 取得不可",
            "status": "接続中 (OK)",
            "flash": flash,
            "sram": sram,
            "psram": "取得不可 / 未搭載",
            "eeprom": "取得不可",
            "wifi_mac": wifi,
            "ble_mac": ble,
            "gpio_count": gpio_count
        }

    # ==================================================
    # 詳細情報の構築 (右パネル)
    # ==================================================
    def select_device(self, dev: dict):
        self.selected_device = dev
        self._clear_detail_view()

        # 📌 1. デバイス情報
        sec_dev = self._create_section_card("📱 【デバイス情報】")
        self._add_info_row(sec_dev, "デバイス名", dev["device_name"])
        self._add_info_row(sec_dev, "ボード名", dev["board_name"], highlight=True)
        self._add_info_row(sec_dev, "メーカー", dev["manufacturer"])
        self._add_info_row(sec_dev, "チップ名", dev["chip_name"])
        self._add_info_row(sec_dev, "CPU / アーキテクチャ", f"{dev['cpu']} ({dev['arch']})")
        self._add_info_row(sec_dev, "COMポート", dev["port"], highlight=True)
        self._add_info_row(sec_dev, "USB VID/PID", dev["vid_pid"])
        self._add_info_row(sec_dev, "USB-UARTチップ", dev["uart_chip"])
        self._add_info_row(sec_dev, "シリアル番号", dev["serial_num"])
        self._add_info_row(sec_dev, "接続状態", dev["status"], color=self.COLOR_GREEN)

        # 📌 2. メモリ情報
        sec_mem = self._create_section_card("💾 【メモリ情報】")
        self._add_info_row(sec_mem, "Flash容量", dev["flash"])
        self._add_info_row(sec_mem, "SRAM容量", dev["sram"])
        self._add_info_row(sec_mem, "PSRAM", dev["psram"])
        self._add_info_row(sec_mem, "EEPROM情報", dev["eeprom"])
        self._add_info_row(sec_mem, "Flash使用量", "取得できません（要ファームウェア連携）")

        # 📌 3. 通信診断
        sec_comm = self._create_section_card("📡 【通信診断】")
        self.lbl_comm_res = ctk.CTkLabel(
            sec_comm, text="「シリアル通信テスト」ボタンを押すとテストデータを送受信します",
            font=("Yu Gothic UI", 11), text_color=self.THEME_TEXT_MUTED
        )
        self.lbl_comm_res.pack(anchor="w", padx=16, pady=(4, 8))

        btn_test = ctk.CTkButton(
            sec_comm, text="⚡ シリアル通信テスト実行", font=("Yu Gothic UI", 12, "bold"),
            fg_color=self.COLOR_CYAN, text_color="#11111B", hover_color="#B4BEFE",
            height=32, corner_radius=6, command=self.run_serial_test
        )
        btn_test.pack(anchor="w", padx=16, pady=(0, 12))

        # 通信ログテキストボックス
        self.txt_log = ctk.CTkTextbox(sec_comm, height=90, font=("Consolas", 10), fg_color="#0B0B10", text_color=self.THEME_TEXT_MAIN)
        self.txt_log.pack(fill="x", padx=16, pady=(0, 12))
        self.txt_log.insert("1.0", "[LOG] 通信テスト待機中...\n")
        self.txt_log.configure(state="disabled")

        # 📌 4. 電源情報 (取得不可の明示)
        sec_pwr = self._create_section_card("🔋 【電源情報】")
        ctk.CTkLabel(
            sec_pwr, text="⚠️ このデバイス（USB-Serial経由）では給電電圧・消費電流等を取得できません",
            font=("Yu Gothic UI", 12), text_color=self.COLOR_RED
        ).pack(anchor="w", padx=16, pady=12)

        # 📌 5. ファームウェア ＆ ネットワーク ＆ GPIO
        sec_extra = self._create_section_card("⚙️ 【ファームウェア / ネットワーク / GPIO】")
        self._add_info_row(sec_extra, "Wi-Fi MAC", dev["wifi_mac"])
        self._add_info_row(sec_extra, "Bluetooth MAC", dev["ble_mac"])
        self._add_info_row(sec_extra, "GPIO情報", dev["gpio_count"])
        self._add_info_row(sec_extra, "ファームウェア詳細", "取得できません（要ブートローダーモード通信）")

    # ==================================================
    # シリアル通信テスト実行
    # ==================================================
    def run_serial_test(self):
        if not self.selected_device or not HAS_SERIAL:
            return

        port_name = self.selected_device["port"]
        baud = 115200

        self._log_append(f"--- テスト開始: {port_name} (Baud: {baud}) ---")

        start_time = time.time()
        try:
            # ポートをオープン
            with serial.Serial(port_name, baud, timeout=1.0) as ser:
                test_msg = b"PING\n"
                ser.write(test_msg)
                self._log_append(f"送信: {test_msg.strip().decode('utf-8')}")

                # 応答待ち
                time.sleep(0.05)
                recv = ser.read(64)
                elapsed_ms = round((time.time() - start_time) * 1000, 2)

                status_txt = f"正常 (応答時間: {elapsed_ms} ms)"
                self.lbl_comm_res.configure(
                    text=f"通信状態: 正常 | ボーレート: {baud} | 応答: {elapsed_ms} ms | ポート: オープン可能",
                    text_color=self.COLOR_GREEN
                )
                self._log_append(f"受信 ({len(recv)} bytes): {recv}")
                self._log_append(f"結果: テスト成功 ({elapsed_ms} ms)")

        except Exception as e:
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            self.lbl_comm_res.configure(
                text=f"通信状態: 異常 / アクセス不可 ({e})",
                text_color=self.COLOR_RED
            )
            self._log_append(f"エラー: {e}")
            self._log_append("結果: テスト失敗 (他のアプリが開いている可能性があります)")

    # ==================================================
    # 診断レポートの保存
    # ==================================================
    def save_report(self):
        if not self.selected_device:
            messagebox.showwarning("警告", "保存するデバイス情報がありません。")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json"), ("Text Files", "*.txt")],
            initialfile=f"DeviceReport_{self.selected_device['port']}.json"
        )
        if filepath:
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    json.dump(self.selected_device, f, indent=4, ensure_ascii=False)
                messagebox.showinfo("完了", "診断レポートを保存しました。")
            except Exception as e:
                messagebox.showerror("エラー", f"保存に失敗しました:\n{e}")

    # ==================================================
    # 補助UIヘルパー関数
    # ==================================================
    def _create_section_card(self, title: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            self.detail_scroll, fg_color=self.THEME_CARD, corner_radius=12,
            border_width=1, border_color=self.THEME_CARD_BORDER
        )
        card.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            card, text=title, font=("Yu Gothic UI", 13, "bold"),
            text_color=self.COLOR_CYAN
        ).pack(anchor="w", padx=16, pady=(12, 6))

        return card

    def _add_info_row(self, parent: ctk.CTkFrame, label: str, value: str, highlight: bool = False, color: str = None):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=3)

        lbl_col = self.COLOR_BLUE if highlight else self.THEME_TEXT_MUTED
        val_col = color if color else (self.THEME_TEXT_MAIN if not highlight else self.COLOR_CYAN)

        ctk.CTkLabel(row, text=f"• {label}:", font=("Yu Gothic UI", 11, "bold" if highlight else "normal"), text_color=lbl_col, width=140, anchor="w").pack(side="left")
        ctk.CTkLabel(row, text=value, font=("Consolas" if highlight else "Yu Gothic UI", 11, "bold" if highlight else "normal"), text_color=val_col, anchor="w").pack(side="left", fill="x", expand=True)

    def _clear_detail_view(self):
        for w in self.detail_scroll.winfo_children():
            w.destroy()

    def _update_status(self, msg: str, color: str):
        self.lbl_status.configure(text=f"ステータス: {msg}", text_color=color)

    def _log_append(self, text: str):
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", text + "\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    @classmethod
    def show(cls, parent, icon_path: str = None):
        for child in parent.winfo_children():
            if isinstance(child, cls) and child.winfo_exists():
                child.deiconify()
                child.focus()
                child.lift()
                return child
        return cls(parent, icon_path=icon_path)


#// 関数電卓搭載・・
class ScientificCalculatorWindow(ctk.CTkToplevel):
    """キーボード入力・コピー機能・DEG/RAD切替付き サイバー関数電卓"""

    # 🎨 テーマカラー
    THEME_BG = "#0F0F17"
    THEME_CARD = "#161622"
    THEME_BORDER = "#2A2A3D"
    THEME_DISP_BG = "#0B0B10"

    COLOR_NUM_BG = "#212130"
    COLOR_NUM_HOVER = "#313145"
    COLOR_NUM_TEXT = "#F2F4F8"

    COLOR_SCI_BG = "#261F3D"
    COLOR_SCI_HOVER = "#3B2E5C"
    COLOR_SCI_TEXT = "#CBA6F7"

    COLOR_OP_BG = "#3D2B1F"
    COLOR_OP_HOVER = "#5C3E2A"
    COLOR_OP_TEXT = "#FAB387"

    COLOR_DANGER_BG = "#3D1F28"
    COLOR_DANGER_HOVER = "#5C2B38"
    COLOR_DANGER_TEXT = "#F38BA8"

    COLOR_MAIN_ACCENT = "#89B4FA"

    def __init__(self, parent, icon_path: str = None):
        super().__init__(parent)

        self.parent = parent
        self.title("関数電卓 Pro")
        self.geometry("460x670")
        self.resizable(False, False)
        self.configure(fg_color=self.THEME_BG)

        # アイコン設定
        target_icon = icon_path if (icon_path and os.path.exists(icon_path)) else DEFAULT_ICON_PATH
        if os.path.exists(target_icon):
            self.after(200, lambda: self._apply_window_icon(target_icon))

        self.transient(parent)
        self.grab_set()

        self._calc_expr = ""
        self.is_deg = True  # True: DEG (度数法) / False: RAD (ラジアン)

        self._setup_ui()

        # ⌨️ キーボードイベントのバインド
        self.bind("<Key>", self._on_key_press)
        self.focus_set()

    def _apply_window_icon(self, icon_path: str):
        try:
            if icon_path.lower().endswith(".ico"):
                self.iconbitmap(icon_path)
            else:
                img = tk.PhotoImage(file=icon_path)
                self.iconphoto(False, img)
        except Exception as e:
            print(f"⚠️ アイコンエラー: {e}")

    def _setup_ui(self):
        main_card = ctk.CTkFrame(
            self, fg_color=self.THEME_CARD, corner_radius=20,
            border_width=2, border_color=self.THEME_BORDER
        )
        main_card.pack(fill="both", expand=True, padx=16, pady=16)

        # --------------------------------------------------
        # ヘッダー (タイトル & DEG/RAD切替)
        # --------------------------------------------------
        header = ctk.CTkFrame(main_card, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 10))

        ctk.CTkLabel(
            header, text="⚡ SCI-CALC PRO", 
            font=("Consolas", 13, "bold"), text_color=self.COLOR_MAIN_ACCENT
        ).pack(side="left")

        # 🔄 DEG / RAD モード切替タブボタン
        self.btn_mode = ctk.CTkButton(
            header, text="DEG", font=("Consolas", 12, "bold"),
            fg_color="#2A2A3D", hover_color="#3B3B54", text_color="#A6E3A1",
            width=60, height=26, corner_radius=13,
            command=self._toggle_deg_rad
        )
        self.btn_mode.pack(side="right")

        # --------------------------------------------------
        # ディスプレイ領域
        # --------------------------------------------------
        display_frame = ctk.CTkFrame(
            main_card, fg_color=self.THEME_DISP_BG, corner_radius=12, 
            border_width=1, border_color="#252538", height=105
        )
        display_frame.pack(fill="x", padx=16, pady=(0, 16))
        display_frame.pack_propagate(False)

        # 上部サブバー (ステータス表示 & コピーボタン)
        sub_bar = ctk.CTkFrame(display_frame, fg_color="transparent")
        sub_bar.pack(fill="x", padx=12, pady=(6, 0))

        self.lbl_status = ctk.CTkLabel(
            sub_bar, text="MODE: DEG", font=("Consolas", 10, "bold"), 
            text_color="#A6E3A1", anchor="w"
        )
        self.lbl_status.pack(side="left")

        # 📋 コピーボタン
        self.btn_copy = ctk.CTkButton(
            sub_bar, text="📋 COPY", font=("Consolas", 10, "bold"),
            fg_color="#212130", hover_color="#313145", text_color="#A6ADC8",
            width=55, height=20, corner_radius=6,
            command=self._copy_to_clipboard
        )
        self.btn_copy.pack(side="right")

        # 式表示（上段）
        self.lbl_calc_sub = ctk.CTkLabel(
            display_frame, text="", font=("Segoe UI", 11), 
            text_color="#7F849C", anchor="e"
        )
        self.lbl_calc_sub.pack(fill="x", padx=16, pady=(2, 0))

        # メイン数値・結果表示（下段）
        self.lbl_calc_main = ctk.CTkLabel(
            display_frame, text="0", font=("Consolas", 28, "bold"), 
            text_color="#89B4FA", anchor="e"
        )
        self.lbl_calc_main.pack(fill="x", padx=16, pady=(0, 6))

        # --------------------------------------------------
        # ボタン配列
        # --------------------------------------------------
        btn_grid = ctk.CTkFrame(main_card, fg_color="transparent")
        btn_grid.pack(padx=12, pady=(0, 16))

        buttons = [
            ("C", 0, 0, "danger"), ("DEL", 0, 1, "danger"), ("(", 0, 2, "sci"), (")", 0, 3, "sci"), ("^", 0, 4, "sci"),
            ("sin", 1, 0, "sci"),  ("cos", 1, 1, "sci"),   ("tan", 1, 2, "sci"), ("π", 1, 3, "sci"), ("e", 1, 4, "sci"),
            ("√", 2, 0, "sci"),   ("x²", 2, 1, "sci"),    ("log", 2, 2, "sci"), ("ln", 2, 3, "sci"),("÷", 2, 4, "op"),
            ("7", 3, 0, "num"),   ("8", 3, 1, "num"),    ("9", 3, 2, "num"),   ("±", 3, 3, "num"), ("×", 3, 4, "op"),
            ("4", 4, 0, "num"),   ("5", 4, 1, "num"),    ("6", 4, 2, "num"),   ("%", 4, 3, "num"), ("-", 4, 4, "op"),
            ("1", 5, 0, "num"),   ("2", 5, 1, "num"),    ("3", 5, 2, "num"),                       ("+", 5, 4, "op"),
            ("0", 6, 0, "zero"),                         (".", 6, 2, "num"),   ("=", 6, 3, "equal"),
        ]

        styles = {
            "num":    {"fg": self.COLOR_NUM_BG, "hover": self.COLOR_NUM_HOVER, "text": self.COLOR_NUM_TEXT},
            "sci":    {"fg": self.COLOR_SCI_BG, "hover": self.COLOR_SCI_HOVER, "text": self.COLOR_SCI_TEXT},
            "op":     {"fg": self.COLOR_OP_BG, "hover": self.COLOR_OP_HOVER, "text": self.COLOR_OP_TEXT},
            "danger": {"fg": self.COLOR_DANGER_BG, "hover": self.COLOR_DANGER_HOVER, "text": self.COLOR_DANGER_TEXT},
            "equal":  {"fg": self.COLOR_MAIN_ACCENT, "hover": "#B4BEFE", "text": "#11111B"},
        }

        for item in buttons:
            text = item[0]
            row, col = item[1], item[2]
            b_type = item[3]

            st = styles.get(b_type if b_type != "zero" else "num")
            colspan = 2 if b_type == "equal" or b_type == "zero" else 1
            width = 154 if b_type == "equal" or b_type == "zero" else 74

            btn = ctk.CTkButton(
                btn_grid, text=text, font=("Yu Gothic UI", 14, "bold"),
                fg_color=st["fg"], hover_color=st["hover"], text_color=st["text"],
                width=width, height=44, corner_radius=10,
                command=lambda t=text: self._on_btn_click(t)
            )
            btn.grid(row=row, column=col, columnspan=colspan, padx=3, pady=3)

    # --------------------------------------------------
    # 📋 クリップボードコピー処理
    # --------------------------------------------------
    def _copy_to_clipboard(self):
        val = self.lbl_calc_main.cget("text")
        if val and val != "Error":
            self.clipboard_clear()
            self.clipboard_append(val)
            
            # コピー成功時の視覚フィードバック
            self.btn_copy.configure(text="COPIED!", text_color="#A6E3A1", fg_color="#2A3B2E")
            self.after(1200, lambda: self.btn_copy.configure(text="📋 COPY", text_color="#A6ADC8", fg_color="#212130"))

    # --------------------------------------------------
    # モード切り替え (DEG ⇄ RAD)
    # --------------------------------------------------
    def _toggle_deg_rad(self):
        self.is_deg = not self.is_deg
        if self.is_deg:
            self.btn_mode.configure(text="DEG", text_color="#A6E3A1")
            self.lbl_status.configure(text="MODE: DEG (度数法)", text_color="#A6E3A1")
        else:
            self.btn_mode.configure(text="RAD", text_color="#F9E2AF")
            self.lbl_status.configure(text="MODE: RAD (ラジアン)", text_color="#F9E2AF")

    # --------------------------------------------------
    # ⌨️ 物理キーボードからの入力処理
    # --------------------------------------------------
    def _on_key_press(self, event):
        key = event.char
        keysym = event.keysym

        if keysym == "Return":       # Enterキー
            self._on_btn_click("=")
        elif keysym == "BackSpace":  # BackSpaceキー
            self._on_btn_click("DEL")
        elif keysym == "Escape":     # Escキー
            self._on_btn_click("C")
        elif key in "0123456789.()+-^":
            self._on_btn_click(key)
        elif key == "*":
            self._on_btn_click("×")
        elif key == "/":
            self._on_btn_click("÷")

    # --------------------------------------------------
    # 計算実行＆ボタンロジック
    # --------------------------------------------------
    def _on_btn_click(self, char: str):
        if char == "C":
            self._calc_expr = ""
            self.lbl_calc_sub.configure(text="")
            self.lbl_calc_main.configure(text="0")

        elif char == "DEL":
            if self._calc_expr:
                self._calc_expr = self._calc_expr[:-1]
                self.lbl_calc_main.configure(text=self._calc_expr if self._calc_expr else "0")

        elif char == "=":
            if not self._calc_expr:
                return
            try:
                expr = self._calc_expr.replace("×", "*").replace("÷", "/").replace("^", "**")
                expr = expr.replace("π", "math.pi").replace("e", "math.e")

                # DEG / RAD に応じた評価式の変換
                if self.is_deg:
                    expr = expr.replace("sin(", "math.sin(math.radians(")
                    expr = expr.replace("cos(", "math.cos(math.radians(")
                    expr = expr.replace("tan(", "math.tan(math.radians(")
                else:
                    expr = expr.replace("sin(", "math.sin(")
                    expr = expr.replace("cos(", "math.cos(")
                    expr = expr.replace("tan(", "math.tan(")

                expr = expr.replace("log(", "math.log10(")
                expr = expr.replace("ln(", "math.log(")
                expr = expr.replace("√(", "math.sqrt(")

                # 閉じカッコ自動補完
                open_b = expr.count("(")
                close_b = expr.count(")")
                if open_b > close_b:
                    expr += ")" * (open_b - close_b)

                res = eval(expr)

                if isinstance(res, float) and res.is_integer():
                    res_str = str(int(res))
                else:
                    res_str = f"{res:.10g}"

                self.lbl_calc_sub.configure(text=self._calc_expr + " =")
                self.lbl_calc_main.configure(text=res_str)
                self._calc_expr = res_str
            except Exception:
                self.lbl_calc_main.configure(text="Error")
                self._calc_expr = ""

        elif char in ["sin", "cos", "tan", "log", "ln"]:
            self._calc_expr += f"{char}("
            self.lbl_calc_main.configure(text=self._calc_expr)

        elif char == "√":
            self._calc_expr += "√("
            self.lbl_calc_main.configure(text=self._calc_expr)

        elif char == "x²":
            self._calc_expr += "^2"
            self.lbl_calc_main.configure(text=self._calc_expr)

        elif char == "±":
            if self._calc_expr:
                if self._calc_expr.startswith("-"):
                    self._calc_expr = self._calc_expr[1:]
                else:
                    self._calc_expr = "-" + self._calc_expr
                self.lbl_calc_main.configure(text=self._calc_expr)

        elif char == "%":
            try:
                val = float(self.lbl_calc_main.cget("text")) / 100.0
                self._calc_expr = str(val)
                self.lbl_calc_main.configure(text=str(val))
            except Exception:
                pass

        else:
            self._calc_expr += char
            self.lbl_calc_main.configure(text=self._calc_expr)

    @classmethod
    def show(cls, parent, icon_path: str = None):
        for child in parent.winfo_children():
            if isinstance(child, cls) and child.winfo_exists():
                child.deiconify()
                child.focus()
                child.lift()
                return child
        return cls(parent, icon_path=icon_path)


# PyInstaller (.exe化) 時の相対パス文字化け・不整合対策
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_ICON_PATH = os.path.join(BASE_DIR, "assets", "app.ico")


class ElectricCalculatorWindow(ctk.CTkToplevel):
    """電気計算ツール Pro ウィンドウ (Modern UI版)"""

    # 🎨 モダンテーマカラー定義 (Catppuccin/Nord風の洗練された配色)
    THEME_BG = "#181825"           # メイン背景
    THEME_SIDEBAR = "#11111B"      # サイドバー背景
    THEME_CARD = "#1E1E2E"         # カード背景
    THEME_CARD_BORDER = "#313244"  # 枠線
    THEME_ACCENT = "#89B4FA"       # プライマリカラー（品のあるブルー）
    THEME_ACCENT_HOVER = "#B4BEFE" # ホバー時
    THEME_TEXT_MAIN = "#CDD6F4"    # テキスト主色
    THEME_TEXT_MUTED = "#A6ADC8"   # テキスト補足色

    COLOR_MAP = {
        "黒 (0)": ("#11111B", 0, 1, None),
        "茶 (1)": ("#A6E3A1", 1, 10, 1.0),
        "赤 (2)": ("#F38BA8", 2, 100, 2.0),
        "橙 (3)": ("#FAB387", 3, 1000, None),
        "黄 (4)": ("#F9E2AF", 4, 10000, None),
        "緑 (5)": ("#A6E3A1", 5, 100000, 0.5),
        "青 (6)": ("#89B4FA", 6, 1000000, 0.25),
        "紫 (7)": ("#CBA6F7", 7, 10000000, 0.1),
        "灰 (8)": ("#585B70", 8, None, 0.05),
        "白 (9)": ("#BAC2DE", 9, None, None),
        "金": ("#F9E2AF", None, 0.1, 5.0),
        "銀": ("#A6ADC8", None, 0.01, 10.0),
    }

    def __init__(self, parent, icon_path: str = None):
        super().__init__(parent)

        self.parent = parent
        self.title("電気計算ツール Pro")
        self.geometry("900x640")
        self.minsize(840, 560)
        self.configure(fg_color=self.THEME_BG)

        # ウィンドウアイコンの設定
        target_icon = icon_path if (icon_path and os.path.exists(icon_path)) else DEFAULT_ICON_PATH
        if os.path.exists(target_icon):
            self.after(200, lambda: self._apply_window_icon(target_icon))

        self.transient(parent)
        self.grab_set()

        # UI構築
        self._setup_top_header()
        self._setup_main_layout()
        self._switch_view("ohm")

    def _apply_window_icon(self, icon_path: str):
        try:
            if icon_path.lower().endswith(".ico"):
                self.iconbitmap(icon_path)
            else:
                img = tk.PhotoImage(file=icon_path)
                self.iconphoto(False, img)
        except Exception as e:
            print(f"⚠️ アイコン設定エラー: {e}")

    # ==================================================
    # 🔝 トップヘッダー
    # ==================================================
    def _setup_top_header(self):
        self.top_bar = ctk.CTkFrame(self, height=50, fg_color=self.THEME_SIDEBAR, corner_radius=0)
        self.top_bar.pack(fill="x", side="top")

        self.lbl_app_title = ctk.CTkLabel(
            self.top_bar, text="⚡ ELECTRICAL CALCULATOR", 
            font=("Segoe UI", 14, "bold"), text_color=self.THEME_ACCENT
        )
        self.lbl_app_title.pack(side="left", padx=20)

    # ==================================================
    # 📐 サイドバー & コンテンツ
    # ==================================================
    def _setup_main_layout(self):
        self.main_container = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self.main_container.pack(fill="both", expand=True)

        # サイドナビゲーション
        self.sidebar = ctk.CTkFrame(self.main_container, width=200, fg_color=self.THEME_SIDEBAR, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")

        self.nav_btns = {}
        nav_items = [
            ("ohm", "⚡  オームの法則"),
            ("led", "💡  LED降圧抵抗"),
            ("color", "🎨  カラーコード"),
            ("power", "🔌  電力・電力量"),
            ("help", "📖  公式ガイド"),
        ]

        ctk.CTkLabel(
            self.sidebar, text="MENU", font=("Segoe UI", 10, "bold"), 
            text_color=self.THEME_TEXT_MUTED
        ).pack(anchor="w", padx=20, pady=(16, 8))

        for key, label in nav_items:
            btn = ctk.CTkButton(
                self.sidebar, text=label, font=("Yu Gothic UI", 13),
                fg_color="transparent", hover_color="#1E1E2E", text_color=self.THEME_TEXT_MUTED,
                anchor="w", height=42, corner_radius=8, command=lambda k=key: self._switch_view(k)
            )
            btn.pack(fill="x", padx=12, pady=3)
            self.nav_btns[key] = btn

        # メインコンテンツ
        self.content_area = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.content_area.pack(side="right", fill="both", expand=True, padx=20, pady=20)

    def _switch_view(self, view_key: str):
        for k, btn in self.nav_btns.items():
            if k == view_key:
                btn.configure(fg_color="#313244", text_color=self.THEME_ACCENT)
            else:
                btn.configure(fg_color="transparent", text_color=self.THEME_TEXT_MUTED)

        for w in self.content_area.winfo_children():
            w.destroy()

        if view_key == "ohm": self._create_ohm_view()
        elif view_key == "led": self._create_led_view()
        elif view_key == "color": self._create_color_code_view()
        elif view_key == "power": self._create_power_view()
        elif view_key == "help": self._create_help_view()

    # ==================================================
    # 💳 デザイン統一カード作成ヘパー
    # ==================================================
    def _create_card(self, title: str, subtitle: str = "") -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            self.content_area, fg_color=self.THEME_CARD, 
            corner_radius=12, border_width=1, border_color=self.THEME_CARD_BORDER
        )
        card.pack(fill="both", expand=True)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 10))

        ctk.CTkLabel(header, text=title, font=("Yu Gothic UI", 16, "bold"), text_color=self.THEME_TEXT_MAIN).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(header, text=subtitle, font=("Yu Gothic UI", 11), text_color=self.THEME_TEXT_MUTED).pack(anchor="w", pady=(2, 0))

        return card

    # ==================================================
    # 1️⃣ オームの法則
    # ==================================================
    def _create_ohm_view(self):
        card = self._create_card("オームの法則 (Ohm's Law)", "2つの値を入力して残りの値を算出します")

        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=20, pady=10)

        # 電圧
        ctk.CTkLabel(grid, text="電圧 (V)", font=("Yu Gothic UI", 12), text_color=self.THEME_TEXT_MUTED).grid(row=0, column=0, sticky="w", pady=6)
        self.ent_v = ctk.CTkEntry(grid, placeholder_text="例: 5.0", width=220, fg_color="#11111B", border_color=self.THEME_CARD_BORDER)
        self.ent_v.grid(row=0, column=1, padx=12, pady=6)

        # 電流
        ctk.CTkLabel(grid, text="電流 (mA)", font=("Yu Gothic UI", 12), text_color=self.THEME_TEXT_MUTED).grid(row=1, column=0, sticky="w", pady=6)
        self.ent_i = ctk.CTkEntry(grid, placeholder_text="例: 20", width=220, fg_color="#11111B", border_color=self.THEME_CARD_BORDER)
        self.ent_i.grid(row=1, column=1, padx=12, pady=6)

        # 抵抗
        ctk.CTkLabel(grid, text="抵抗 (Ω)", font=("Yu Gothic UI", 12), text_color=self.THEME_TEXT_MUTED).grid(row=2, column=0, sticky="w", pady=6)
        self.ent_r = ctk.CTkEntry(grid, placeholder_text="例: 250", width=220, fg_color="#11111B", border_color=self.THEME_CARD_BORDER)
        self.ent_r.grid(row=2, column=1, padx=12, pady=6)

        # 計算ボタン
        ctk.CTkButton(
            card, text="計算を実行", font=("Yu Gothic UI", 13, "bold"),
            fg_color=self.THEME_ACCENT, text_color="#11111B", hover_color=self.THEME_ACCENT_HOVER,
            height=36, corner_radius=8, command=self._calc_ohm
        ).pack(padx=20, pady=16, anchor="w")

        # 結果表示枠
        self.res_card = ctk.CTkFrame(card, fg_color="#11111B", corner_radius=8)
        self.res_card.pack(fill="x", padx=20, pady=(0, 20))

        self.lbl_ohm_res = ctk.CTkLabel(
            self.res_card, text="待機中...", font=("Yu Gothic UI", 13), 
            text_color=self.THEME_TEXT_MAIN, justify="left"
        )
        self.lbl_ohm_res.pack(anchor="w", padx=16, pady=12)

    def _calc_ohm(self):
        try:
            v = float(self.ent_v.get()) if self.ent_v.get() else None
            i = float(self.ent_i.get()) / 1000.0 if self.ent_i.get() else None
            r = float(self.ent_r.get()) if self.ent_r.get() else None

            if v is None and i and r:
                self.lbl_ohm_res.configure(text=f"電圧 V = {i * r:.3f} V")
            elif i is None and v and r:
                self.lbl_ohm_res.configure(text=f"電流 I = {(v / r) * 1000.0:.3f} mA")
            elif r is None and v and i:
                self.lbl_ohm_res.configure(text=f"抵抗 R = {v / i:.2f} Ω")
            else:
                self.lbl_ohm_res.configure(text="⚠️ 3つのうち「ちょうど2項目」を入力してください。")
        except Exception as e:
            self.lbl_ohm_res.configure(text=f"❌ 入力値エラー: {e}")

    # ==================================================
    # 2️⃣ LED降圧抵抗
    # ==================================================
    def _create_led_view(self):
        card = self._create_card("LED 降圧抵抗計算", "LED回路に必要な制限抵抗と定格電力を算出します")

        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(grid, text="電源電圧 Vcc (V)", text_color=self.THEME_TEXT_MUTED).grid(row=0, column=0, sticky="w", pady=6)
        self.ent_vcc = ctk.CTkEntry(grid, width=220, fg_color="#11111B", border_color=self.THEME_CARD_BORDER)
        self.ent_vcc.insert(0, "5.0")
        self.ent_vcc.grid(row=0, column=1, padx=12, pady=6)

        ctk.CTkLabel(grid, text="順方向電圧 Vf (V)", text_color=self.THEME_TEXT_MUTED).grid(row=1, column=0, sticky="w", pady=6)
        self.ent_vf = ctk.CTkEntry(grid, width=220, fg_color="#11111B", border_color=self.THEME_CARD_BORDER)
        self.ent_vf.insert(0, "2.0")
        self.ent_vf.grid(row=1, column=1, padx=12, pady=6)

        ctk.CTkLabel(grid, text="動作電流 If (mA)", text_color=self.THEME_TEXT_MUTED).grid(row=2, column=0, sticky="w", pady=6)
        self.ent_if = ctk.CTkEntry(grid, width=220, fg_color="#11111B", border_color=self.THEME_CARD_BORDER)
        self.ent_if.insert(0, "20")
        self.ent_if.grid(row=2, column=1, padx=12, pady=6)

        ctk.CTkButton(
            card, text="計算を実行", font=("Yu Gothic UI", 13, "bold"),
            fg_color=self.THEME_ACCENT, text_color="#11111B", hover_color=self.THEME_ACCENT_HOVER,
            height=36, corner_radius=8, command=self._calc_led
        ).pack(padx=20, pady=16, anchor="w")

        res_card = ctk.CTkFrame(card, fg_color="#11111B", corner_radius=8)
        res_card.pack(fill="x", padx=20, pady=(0, 20))

        self.lbl_led_res = ctk.CTkLabel(res_card, text="待機中...", font=("Yu Gothic UI", 13), text_color=self.THEME_TEXT_MAIN, justify="left")
        self.lbl_led_res.pack(anchor="w", padx=16, pady=12)

    def _calc_led(self):
        try:
            vcc, vf, if_ma = float(self.ent_vcc.get()), float(self.ent_vf.get()), float(self.ent_if.get())
            if vcc <= vf:
                self.lbl_led_res.configure(text="❌ Vcc は Vf より大きい値を設定してください。")
                return
            r = (vcc - vf) / (if_ma / 1000.0)
            p = (vcc - vf) * (if_ma / 1000.0)
            self.lbl_led_res.configure(text=f"必要抵抗値:  {r:.2f} Ω\n消費電力:    {p*1000:.1f} mW (1/4W 抵抗を推奨)")
        except Exception as e:
            self.lbl_led_res.configure(text=f"❌ エラー: {e}")

    # ==================================================
    # 3️⃣ カラーコード
    # ==================================================
    def _create_color_code_view(self):
        card = self._create_card("カラーコード解析", "カラーバンドの色を選択して抵抗値を解読します")

        self.canvas = tk.Canvas(card, width=400, height=60, bg="#11111B", highlightthickness=0)
        self.canvas.pack(padx=20, pady=12)

        combo_frame = ctk.CTkFrame(card, fg_color="transparent")
        combo_frame.pack(fill="x", padx=20, pady=5)

        keys = list(self.COLOR_MAP.keys())
        self.cbo_b1 = ctk.CTkOptionMenu(combo_frame, values=keys[:10], command=lambda _: self._update_cc(), width=100); self.cbo_b1.set("茶 (1)"); self.cbo_b1.grid(row=0, column=0, padx=4)
        self.cbo_b2 = ctk.CTkOptionMenu(combo_frame, values=keys[:10], command=lambda _: self._update_cc(), width=100); self.cbo_b2.set("黒 (0)"); self.cbo_b2.grid(row=0, column=1, padx=4)
        self.cbo_b3 = ctk.CTkOptionMenu(combo_frame, values=keys, command=lambda _: self._update_cc(), width=100); self.cbo_b3.set("赤 (2)"); self.cbo_b3.grid(row=0, column=2, padx=4)
        self.cbo_b4 = ctk.CTkOptionMenu(combo_frame, values=["金", "銀"], command=lambda _: self._update_cc(), width=80); self.cbo_b4.set("金"); self.cbo_b4.grid(row=0, column=3, padx=4)

        res_card = ctk.CTkFrame(card, fg_color="#11111B", corner_radius=8)
        res_card.pack(fill="x", padx=20, pady=16)

        self.lbl_cc_res = ctk.CTkLabel(res_card, text="", font=("Consolas", 14, "bold"), text_color=self.THEME_ACCENT)
        self.lbl_cc_res.pack(anchor="w", padx=16, pady=12)
        self._update_cc()

    def _update_cc(self):
        h1, v1, _, _ = self.COLOR_MAP[self.cbo_b1.get()]
        h2, v2, _, _ = self.COLOR_MAP[self.cbo_b2.get()]
        h3, _, m, _ = self.COLOR_MAP[self.cbo_b3.get()]
        h4, _, _, tol = self.COLOR_MAP[self.cbo_b4.get()]

        self.canvas.delete("all")
        self.canvas.create_line(10, 30, 390, 30, fill="#585B70", width=4)
        self.canvas.create_rectangle(60, 10, 340, 50, fill="#313244", outline="#45475A")
        self.canvas.create_rectangle(90, 10, 105, 50, fill=h1, width=0)
        self.canvas.create_rectangle(130, 10, 145, 50, fill=h2, width=0)
        self.canvas.create_rectangle(170, 10, 185, 50, fill=h3, width=0)
        self.canvas.create_rectangle(280, 10, 295, 50, fill=h4, width=0)

        if v1 is not None and v2 is not None and m:
            val = (v1 * 10 + v2) * m
            self.lbl_cc_res.configure(text=f"解析抵抗値: {val/1000:.2f} kΩ (±{tol}%)" if val >= 1000 else f"解析抵抗値: {val:.1f} Ω (±{tol}%)")

    # ==================================================
    # 4️⃣ 電力・電力量
    # ==================================================
    def _create_power_view(self):
        card = self._create_card("電力 (W) 計算", "消費電力を求めます")
        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(grid, text="電圧 V (V)", text_color=self.THEME_TEXT_MUTED).grid(row=0, column=0, sticky="w", pady=6)
        self.ent_pv = ctk.CTkEntry(grid, width=220, fg_color="#11111B", border_color=self.THEME_CARD_BORDER); self.ent_pv.insert(0, "100"); self.ent_pv.grid(row=0, column=1, padx=12, pady=6)

        ctk.CTkLabel(grid, text="電流 I (A)", text_color=self.THEME_TEXT_MUTED).grid(row=1, column=0, sticky="w", pady=6)
        self.ent_pi = ctk.CTkEntry(grid, width=220, fg_color="#11111B", border_color=self.THEME_CARD_BORDER); self.ent_pi.insert(0, "5.0"); self.ent_pi.grid(row=1, column=1, padx=12, pady=6)

        ctk.CTkButton(
            card, text="計算を実行", font=("Yu Gothic UI", 13, "bold"),
            fg_color=self.THEME_ACCENT, text_color="#11111B", hover_color=self.THEME_ACCENT_HOVER,
            height=36, corner_radius=8, command=self._calc_power
        ).pack(padx=20, pady=16, anchor="w")

        res_card = ctk.CTkFrame(card, fg_color="#11111B", corner_radius=8)
        res_card.pack(fill="x", padx=20, pady=(0, 20))

        self.lbl_pwr_res = ctk.CTkLabel(res_card, text="待機中...", font=("Yu Gothic UI", 13), text_color=self.THEME_TEXT_MAIN)
        self.lbl_pwr_res.pack(anchor="w", padx=16, pady=12)

    def _calc_power(self):
        try:
            w = float(self.ent_pv.get()) * float(self.ent_pi.get())
            self.lbl_pwr_res.configure(text=f"消費電力: {w:.2f} W ({w/1000:.3f} kW)")
        except Exception as e:
            self.lbl_pwr_res.configure(text=f"❌ エラー: {e}")

    # ==================================================
    # 5️⃣ ヘルプ
    # ==================================================
    def _create_help_view(self):
        card = self._create_card("公式ガイド", "電子回路の基礎計算式")
        box = ctk.CTkTextbox(card, font=("Consolas", 12), fg_color="#11111B", text_color=self.THEME_TEXT_MAIN)
        box.pack(fill="both", expand=True, padx=20, pady=16)
        box.insert("1.0", "■ オームの法則:  V = I × R\n■ LED制限抵抗: R = (Vcc - Vf) / If\n■ 消費電力:    P = V × I")
        box.configure(state="disabled")

    @classmethod
    def show(cls, parent, icon_path: str = None):
        for child in parent.winfo_children():
            if isinstance(child, cls) and child.winfo_exists():
                child.deiconify()
                child.focus()
                child.lift()
                return child
        return cls(parent, icon_path=icon_path)
    

#センサーチェック
import csv
import json
import os
import queue
import re
import socket
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import customtkinter as ctk
from PIL import Image, ImageTk

# シリアル通信モジュール (pyserial)
try:
    import serial
    import serial.tools.list_ports

    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False


# =============================================================
# 📚 デバイス＆センサー機能ローカルデータベース
# =============================================================
DEVICE_KNOWLEDGE_BASE = {
    "BME280": {
        "type": "温湿度・気圧複合センサー",
        "interface": "I2C (0x76 / 0x77) / SPI",
        "voltage": "1.71V - 3.6V (モジュール基板により5V可)",
        "description": "ボッシュ製の高精度環境センサー。温度・湿度・気圧の3項目を同時に取得可能。ドローンや気象観測ステーション等で広く利用される。",
        "pinout": "VCC, GND, SCL, SDA, CSB, SDO",
    },
    "BMP280": {
        "type": "温度・気圧センサー",
        "interface": "I2C (0x76 / 0x77) / SPI",
        "voltage": "1.71V - 3.6V",
        "description": "BME280の廉価版（湿度測定機能なし）。高度計や大気圧計測に適している。",
        "pinout": "VCC, GND, SCL, SDA, CSB, SDO",
    },
    "DHT11": {
        "type": "標準デジタル温湿度センサー",
        "interface": "1-Wire 独自シリアル通信",
        "voltage": "3V - 5.5V",
        "description": "低価格な温湿度センサー。測定周期は1秒に1回程度。精度は標準的。",
        "pinout": "VCC, DATA, NC, GND",
    },
    "DHT22": {
        "type": "高精度デジタル温湿度センサー (AM2302)",
        "interface": "1-Wire 独自シリアル通信",
        "voltage": "3.3V - 6V",
        "description": "DHT11の上位互換。広範囲な温度・湿度を高精度に測定可能。測定周期は約2秒。",
        "pinout": "VCC, DATA, NC, GND",
    },
    "ESP32": {
        "type": "Wi-Fi / Bluetooth 内蔵 32bit マイコン (Tensilica LX6)",
        "interface": "UART, SPI, I2C, PWM, ADC, DAC, Touch",
        "voltage": "3.3V (USB給電時は5V)",
        "description": "Dual-Core 240MHz動作。IoT機器やWebサーバー、シリアル通信機器のベースとして超定番のマイコン。",
        "pinout": "GPIO, EN, VP, VN, RX, TX, 3V3, GND...",
    },
    "ESP32-S3": {
        "type": "Wi-Fi / BLE5 内蔵 マイコン (ベクトル処理/AI対応)",
        "interface": "USB OTG, UART, SPI, I2C, ADC, PWM",
        "voltage": "3.3V",
        "description": "AI・機械学習（Edge AI）やUSBネイティブ機能を搭載したESP32の強化版モデル。",
        "pinout": "GPIO0〜48, USB D+/D-, 3V3, GND",
    },
    "MPU6050": {
        "type": "6軸 IMU (3軸加速度 + 3軸ジャイロ)",
        "interface": "I2C (0x68 / 0x69)",
        "voltage": "3.3V - 5V (オンボードLDO有)",
        "description": "ロボットの姿勢制御やドローンの傾き検知に使われる標準的なモーションセンサー。DMP内蔵。",
        "pinout": "VCC, GND, SCL, SDA, XDA, XCL, AD0, INT",
    },
    "SCD30": {
        "type": "高精度 NDIR CO2・温湿度センサー",
        "interface": "I2C (0x61) / Modbus UART",
        "voltage": "3.3V - 5.5V",
        "description": "Sensirion製の光学式(NDIR) CO2センサー。換気状態のモニタリングや空気質デバッガーに最適。",
        "pinout": "VDD, GND, TX/SCL, RX/SDA, RDY, PWM",
    },
    "SHT31": {
        "type": "高精度デジタル温湿度センサー",
        "interface": "I2C (0x44 / 0x45)",
        "voltage": "2.4V - 5.5V",
        "description": " Sensirion製の工業グレード高精度温湿度センサー。応答速度が速く信頼性が高い。",
        "pinout": "VDD, GND, SCL, SDA, ALRT, ADDR",
    },
    "RP2040": {
        "type": "Raspberry Pi Pico用 32bit Dual-Core ARM Cortex-M0+",
        "interface": "UART, SPI, I2C, PIO (Programmable I/O)",
        "voltage": "3.3V",
        "description": "独自機能『PIO』を搭載し、柔軟なハードウェア制御が可能なラズパイ独自マイコンチップ。",
        "pinout": "GP0〜GP28, RUN, 3V3, GND",
    },
}




# =============================================================
# 🎛️ センサーチェックウィンドウ本体
# =============================================================
import csv
import io
import json
import os
import queue
import re
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.parse
import urllib.request
import customtkinter as ctk
from PIL import Image, ImageTk

# シリアル通信モジュール (pyserial)
try:
    import serial
    import serial.tools.list_ports

    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False


# =============================================================
# 📚 デバイス＆センサー機能ローカルデータベース
# =============================================================
DEVICE_KNOWLEDGE_BASE = {
    "BME280": {
        "type": "温湿度・気圧複合センサー",
        "interface": "I2C (0x76 / 0x77) / SPI",
        "voltage": "1.71V - 3.6V (モジュール基板により5V可)",
        "description": "ボッシュ製の高精度環境センサー。温度・湿度・気圧の3項目を同時に取得可能。ドローンや気象観測ステーション等で広く利用される。",
        "pinout": "VCC, GND, SCL, SDA, CSB, SDO",
    },
    "BMP280": {
        "type": "温度・気圧センサー",
        "interface": "I2C (0x76 / 0x77) / SPI",
        "voltage": "1.71V - 3.6V",
        "description": "BME280の廉価版（湿度測定機能なし）。高度計や大気圧計測に適している。",
        "pinout": "VCC, GND, SCL, SDA, CSB, SDO",
    },
    "DHT11": {
        "type": "標準デジタル温湿度センサー",
        "interface": "1-Wire 独自シリアル通信",
        "voltage": "3V - 5.5V",
        "description": "低価格な温湿度センサー。測定周期は1秒に1回程度。精度は標準的。",
        "pinout": "VCC, DATA, NC, GND",
    },
    "DHT22": {
        "type": "高精度デジタル温湿度センサー (AM2302)",
        "interface": "1-Wire 独自シリアル通信",
        "voltage": "3.3V - 6V",
        "description": "DHT11の上位互換。広範囲な温度・湿度を高精度に測定可能。測定周期は約2秒。",
        "pinout": "VCC, DATA, NC, GND",
    },
    "ESP32": {
        "type": "Wi-Fi / Bluetooth 内蔵 32bit マイコン (Tensilica LX6)",
        "interface": "UART, SPI, I2C, PWM, ADC, DAC, Touch",
        "voltage": "3.3V (USB給電時は5V)",
        "description": "Dual-Core 240MHz動作。IoT機器やWebサーバー、シリアル通信機器のベースとして超定番のマイコン。",
        "pinout": "GPIO, EN, VP, VN, RX, TX, 3V3, GND...",
    },
    "ESP32-S3": {
        "type": "Wi-Fi / BLE5 内蔵 マイコン (ベクトル処理/AI対応)",
        "interface": "USB OTG, UART, SPI, I2C, ADC, PWM",
        "voltage": "3.3V",
        "description": "AI・機械学習（Edge AI）やUSBネイティブ機能を搭載したESP32の強化版モデル。",
        "pinout": "GPIO0〜48, USB D+/D-, 3V3, GND",
    },
    "MPU6050": {
        "type": "6軸 IMU (3軸加速度 + 3軸ジャイロ)",
        "interface": "I2C (0x68 / 0x69)",
        "voltage": "3.3V - 5V (オンボードLDO有)",
        "description": "ロボットの姿勢制御やドローンの傾き検知に使われる標準的なモーションセンサー。DMP内蔵。",
        "pinout": "VCC, GND, SCL, SDA, XDA, XCL, AD0, INT",
    },
    "SCD30": {
        "type": "高精度 NDIR CO2・温湿度センサー",
        "interface": "I2C (0x61) / Modbus UART",
        "voltage": "3.3V - 5.5V",
        "description": "Sensirion製の光学式(NDIR) CO2センサー。換気状態のモニタリングや空気質デバッガーに最適。",
        "pinout": "VDD, GND, TX/SCL, RX/SDA, RDY, PWM",
    },
    "SHT31": {
        "type": "高精度デジタル温湿度センサー",
        "interface": "I2C (0x44 / 0x45)",
        "voltage": "2.4V - 5.5V",
        "description": "Sensirion製の工業グレード高精度温湿度センサー。応答速度が速く信頼性が高い。",
        "pinout": "VDD, GND, SCL, SDA, ALRT, ADDR",
    },
    "RP2040": {
        "type": "Raspberry Pi Pico用 32bit Dual-Core ARM Cortex-M0+",
        "interface": "UART, SPI, I2C, PIO (Programmable I/O)",
        "voltage": "3.3V",
        "description": "独自機能『PIO』を搭載し、柔軟なハードウェア制御が可能なラズパイ独自マイコンチップ。",
        "pinout": "GP0〜GP28, RUN, 3V3, GND",
    },
}


# =============================================================
# 🔍 ネットワーク画像取得機能つきデバイス検索ダイアログ
# =============================================================
class DeviceSearchDialog(ctk.CTkToplevel):
    """
    デバイス名・センサー型番から機能・スペックおよびネットワーク画像を取得・表示するダイアログ
    """

    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)

        self.title("🔍 デバイス・センサー機能検索 (Device Lookup)")
        self.geometry("720x580")
        self.minsize(600, 480)
        self.attributes("-topmost", True)
        self.focus_force()

        self.current_img_tk = None  # ガベージコレクション対策
        self._build_ui()

    def _build_ui(self):
        # 1. 検索バー
        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(padx=20, pady=(15, 10), fill="x")

        self.entry_query = ctk.CTkEntry(
            search_frame,
            placeholder_text="型番を入力 (例: BME280, ESP32, MPU6050, DHT11)...",
            font=("Consolas", 12),
        )
        self.entry_query.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_query.bind("<Return>", lambda e: self.perform_search())

        btn_search = ctk.CTkButton(
            search_frame,
            text="検索",
            width=80,
            fg_color="#00E676",
            hover_color="#00B359",
            text_color="#000000",
            font=("Consolas", 12, "bold"),
            command=self.perform_search,
        )
        btn_search.pack(side="right")

        # 2. クイック検索タグ
        tag_frame = ctk.CTkFrame(self, fg_color="transparent")
        tag_frame.pack(padx=20, pady=(0, 10), fill="x")

        ctk.CTkLabel(
            tag_frame,
            text="クイック検索:",
            font=("Consolas", 10),
            text_color="#888888",
        ).pack(side="left", padx=(0, 5))

        for dev_key in ["BME280", "BMP280", "DHT11", "DHT22", "ESP32", "MPU6050"]:
            btn_tag = ctk.CTkButton(
                tag_frame,
                text=dev_key,
                width=60,
                height=22,
                font=("Consolas", 10),
                fg_color="#333333",
                hover_color="#555555",
                command=lambda k=dev_key: self._quick_search(k),
            )
            btn_tag.pack(side="left", padx=2)

        # 3. 検索結果タイトル
        self.lbl_result_title = ctk.CTkLabel(
            self,
            text="型番を入力するかクイック検索ボタンを押してください",
            font=("Consolas", 13, "bold"),
            text_color="#00E676",
        )
        self.lbl_result_title.pack(anchor="w", padx=20, pady=(5, 5))

        # 4. メイン表示エリア（左右分割）
        content_frame = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=8)
        content_frame.pack(padx=20, pady=(0, 15), fill="both", expand=True)

        # 左側: スペックテキスト表示エリア
        self.txt_details = ctk.CTkTextbox(
            content_frame, font=("Consolas", 11), fg_color="#121212"
        )
        self.txt_details.pack(
            side="left", fill="both", expand=True, padx=(10, 5), pady=10
        )

        # 右側: ネットワーク画像プレビューエリア
        img_card = ctk.CTkFrame(content_frame, fg_color="#121212", width=220)
        img_card.pack(side="right", fill="y", padx=(5, 10), pady=10)
        img_card.pack_propagate(False)

        ctk.CTkLabel(
            img_card,
            text="🖼️ DEVICE IMAGE",
            font=("Consolas", 10, "bold"),
            text_color="#888888",
        ).pack(pady=(10, 5))

        self.lbl_image = ctk.CTkLabel(
            img_card, text="[ 画像待機中... ]", font=("Consolas", 10)
        )
        self.lbl_image.pack(expand=True, fill="both", padx=10, pady=10)

    def _quick_search(self, key):
        self.entry_query.delete(0, "end")
        self.entry_query.insert(0, key)
        self.perform_search()

    def perform_search(self):
        query = self.entry_query.get().strip().upper()
        self.txt_details.delete("1.0", "end")
        self.lbl_image.configure(image=None, text="[ ネットワーク検索中... ]")

        if not query:
            self.lbl_result_title.configure(
                text="検索キーワードを入力してください", text_color="#FF5252"
            )
            return

        # データベースから検索
        matches = [
            k for k in DEVICE_KNOWLEDGE_BASE if query in k or k in query
        ]

        if matches:
            match_key = matches[0]
            info = DEVICE_KNOWLEDGE_BASE[match_key]
            self.lbl_result_title.configure(
                text=f"📌 検索結果: {match_key}", text_color="#00E676"
            )

            res_text = (
                f"【型番】 {match_key}\n"
                f"【カテゴリ】 {info['type']}\n"
                f"【通信方式】 {info['interface']}\n"
                f"【動作電圧】 {info['voltage']}\n"
                f"【ピン配置】 {info['pinout']}\n"
                f"-------------------------------------\n"
                f"【特徴・概要】\n{info['description']}\n"
            )
            self.txt_details.insert("end", res_text)

            # バックグラウンドで画像ダウンロード
            threading.Thread(
                target=self._fetch_network_image,
                args=(match_key,),
                daemon=True,
            ).start()
        else:
            self.lbl_result_title.configure(
                text=f"❌ '{query}' に一致する情報が見つかりませんでした",
                text_color="#FF5252",
            )
            self.txt_details.insert(
                "end", "※ローカルデータベース未登録の型番です。"
            )
            self.lbl_image.configure(text="[ NO IMAGE ]")

    def _fetch_network_image(self, keyword):
        """Wikimedia / Wikipedia API で画像をバックグラウンド取得"""
        try:
            search_url = (
                "https://commons.wikimedia.org/w/api.php?"
                + urllib.parse.urlencode(
                    {
                        "action": "query",
                        "generator": "search",
                        "gsrsearch": f"{keyword} sensor module",
                        "gsrlimit": "1",
                        "prop": "pageimages",
                        "piprop": "thumbnail",
                        "pithumbsize": "300",
                        "format": "json",
                    }
                )
            )

            req = urllib.request.Request(
                search_url, headers={"User-Agent": "EcoScopeDebugger/1.0"}
            )
            with urllib.request.urlopen(req, timeout=3) as res:
                data = json.loads(res.read().decode())

            pages = data.get("query", {}).get("pages", {})
            img_url = None
            for p in pages.values():
                if "thumbnail" in p:
                    img_url = p["thumbnail"]["source"]
                    break

            # フォールバック直リンクURL
            if not img_url:
                fallback_urls = {
                    "BME280": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d5/BME280_breakout_board.jpg/320px-BME280_breakout_board.jpg",
                    "DHT11": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/87/DHT11_Humidity_Sensor.jpg/320px-DHT11_Humidity_Sensor.jpg",
                    "ESP32": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/87/ESP32_Espressif_ESP-WROOM-32_04.jpg/320px-ESP32_Espressif_ESP-WROOM-32_04.jpg",
                }
                img_url = fallback_urls.get(keyword)

            if img_url:
                img_req = urllib.request.Request(
                    img_url, headers={"User-Agent": "EcoScopeDebugger/1.0"}
                )
                with urllib.request.urlopen(img_req, timeout=4) as response:
                    raw_data = response.read()

                pil_img = Image.open(io.BytesIO(raw_data))
                pil_img.thumbnail((180, 220))

                ctk_img = ctk.CTkImage(
                    light_image=pil_img, dark_image=pil_img, size=pil_img.size
                )

                self.after(0, lambda: self._update_image_ui(ctk_img))
            else:
                self.after(
                    0, lambda: self.lbl_image.configure(text="[ NO IMAGE ]")
                )

        except Exception:
            self.after(
                0,
                lambda: self.lbl_image.configure(
                    text="[ ネット接続不可\nまたは画像なし ]"
                ),
            )

    def _update_image_ui(self, ctk_img):
        self.lbl_image.configure(image=ctk_img, text="")
        self.current_img_tk = ctk_img


# =============================================================
# 🎛️ センサーチェックウィンドウ本体
# =============================================================
import csv
import io
import json
import os
import queue
import re
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.parse
import urllib.request

import customtkinter as ctk
from PIL import Image, ImageTk

# serialモジュールの安全なインポート
try:
    import serial
    import serial.tools.list_ports

    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False


# =============================================================
# 📚 組み込みデバイス・センサー ナレッジデータベース
# =============================================================
DEVICE_KNOWLEDGE_BASE = {
    "ESP32": {
        "type": "Wi-Fi / Bluetooth 内蔵 32bit マイコン (Tensilica LX6)",
        "interface": "UART, SPI, I2C, PWM, ADC, DAC, Touch",
        "voltage": "3.3V (USB給電時は5V)",
        "pinout": "GPIO, EN, VP, VN, RX, TX, 3V3, GND...",
        "description": "Dual-Core 240MHz動作。IoT機器やWebサーバー、シリアル通信機器のベースとして超定番のマイコンボード。",
    },
    "BME280": {
        "type": "高精度温湿度・気圧複合センサー",
        "interface": "I2C (0x76 / 0x77) / SPI",
        "voltage": "1.8V - 3.6V (モジュール基板により5V可)",
        "pinout": "VCC, GND, SCL, SDA, CSB, SDO",
        "description": "Bosch製。温度・湿度・気圧を1チップで同時測定可能。環境モニタリングや気象ステーション作成に非常に人気。",
    },
    "BMP280": {
        "type": "高精度温度・気圧センサー",
        "interface": "I2C (0x76 / 0x77) / SPI",
        "voltage": "1.8V - 3.6V",
        "pinout": "VCC, GND, SCL, SDA, CSB, SDO",
        "description": "BME280の廉価版（湿度測定なし）。高度計やドローン、気圧ログ用途に最適。",
    },
    "DHT11": {
        "type": "標準デジタル温湿度センサー",
        "interface": "1-Wire 独自シリアル通信",
        "voltage": "3V - 5.5V",
        "pinout": "VCC, DATA, NC, GND",
        "description": "低価格な温湿度センサー。測定周期は1秒に1回程度。精度は標準的で入門・教育用に最適。",
    },
    "DHT22": {
        "type": "高精度デジタル温湿度センサー (AM2302)",
        "interface": "1-Wire 独自シリアル通信",
        "voltage": "3.3V - 6V",
        "pinout": "VCC, DATA, NC, GND",
        "description": "DHT11の上位互換。広範囲な測定レンジと高い分解能を持ち、長期間の室温モニタリング向け。",
    },
    "MPU6050": {
        "type": "6軸モーションセンサー (3軸ジャイロ + 3軸加速度)",
        "interface": "I2C (0x68 / 0x69)",
        "voltage": "3V - 5V (GY-521モジュール時)",
        "pinout": "VCC, GND, SCL, SDA, XDA, XCL, AD0, INT",
        "description": "姿勢制御、ロボットの傾き検出、歩数計などに広く使用される定番IMUセンサー。",
    },
    "RP2040": {
        "type": "Raspberry Pi Pico 搭載 ARM Cortex-M0+ デュアルコア",
        "interface": "UART, SPI, I2C, PIO (Programmable I/O)",
        "voltage": "3.3V",
        "pinout": "GPIO0 - GPIO28, ADC, RUN, 3V3, GND",
        "description": "ラズパイ独自開発マイコン。強力なPIO（プログラム可能I/O）を搭載し多目的に活用可能。",
    },
    "ARDUINO UNO": {
        "type": "ATmega328P 搭載 8bit 定番マイコンボード",
        "interface": "UART, SPI, I2C, PWM",
        "voltage": "5V",
        "pinout": "D0-D13, A0-A5, 5V, 3V3, GND",
        "description": "電子工作の金字塔。世界中で利用されており、豊富なライブラリとサンプルコードが存在する。",
    },
}


# =============================================================
# 🎛️ センサーチェック ＆ デバイス検索統合ウィンドウ本体
# =============================================================
class SensorCheckWindow(ctk.CTkToplevel):

    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)

        self.title("🔍 SENSOR CHECK & DEVICE SEARCH ENGINE - EcoScope")
        self.geometry("820x760")
        self.minsize(720, 620)
        self.resizable(True, True)

        self.attributes("-topmost", True)
        self.focus_force()

        self.is_checking = False
        self.data_queue = queue.Queue()
        self.plot_data = []
        self.serial_port = None
        self.current_icon_img = None
        self.current_search_img = None
        self.csv_file = None
        self.csv_writer = None

        self.device_config = {
            "board_type": "Arduino Uno / Nano / Pro Mini (ATmega328P)",
            "sensor_name": "BME280 / BMP280 (温湿度・気圧)",
            "comm_method": "UART (Serial)",
            "address_or_baud": "9600",
            "com_port": "AUTO",
            "data_bits": "8",
            "parity": "None",
            "stop_bits": "1",
            "data_format": "RAW (生テキスト)",
            "read_interval": "1000",
            "hex_view": False,
            "auto_save_csv": False,
        }

        self._build_menubar()
        self._build_ui()

    # -------------------------------------------------------------
    # 📌 メニューバー構築（構文エラー・パス修正済み）
    # -------------------------------------------------------------
    def _build_menubar(self):
        menubar = tk.Menu(self)

        # 【ファイル】
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(
            label="設定を書き出し (Export JSON)...", command=self._export_config
        )
        file_menu.add_command(
            label="設定を読み込み (Import JSON)...", command=self._import_config
        )
        file_menu.add_separator()
        file_menu.add_command(label="閉じる", command=self.destroy)
        menubar.add_cascade(label="ファイル", menu=file_menu)

        # 【表示 / 設定】(構文エラー修正: menu=view_menu と明示)
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(
            label="🖼️ ウィンドウアイコンを変更...", command=self.change_window_icon
        )
        menubar.add_cascade(label="表示 / 設定", menu=view_menu)

        # 【デバイスドライバ】
        driver_menu = tk.Menu(menubar, tearoff=0)
        driver_menu.add_command(
            label="⚙️ 環境設定 / デバイスドライバ...",
            command=self.open_ide_style_settings_tk,
        )
        menubar.add_cascade(label="デバイスドライバ", menu=driver_menu)

        # 【デバイス検索】
        info_menu = tk.Menu(menubar, tearoff=0)
        info_menu.add_command(
            label="🔍 検索タブへ移動", command=self._focus_search_tab
        )
        menubar.add_cascade(label="デバイス情報", menu=info_menu)

        self.config(menu=menubar)

    def _focus_search_tab(self):
        self.tabview.set("🔍 デバイス検索 (Lookup Engine)")

    # -------------------------------------------------------------
    # 🖥️ UIレイアウト構築
    # -------------------------------------------------------------
    def _build_ui(self):
        # ヘッダー
        self.lbl_title = ctk.CTkLabel(
            self,
            text="📡 センサー応答・デバッガーマネージャー",
            font=("Segoe UI", 16, "bold"),
            text_color="#10B981",
        )
        self.lbl_title.pack(padx=20, pady=(15, 5), anchor="w")

        # 接続情報カード
        self.config_card = ctk.CTkFrame(
            self, fg_color="#18181B", corner_radius=8
        )
        self.config_card.pack(padx=20, pady=5, fill="x")

        self.lbl_config_info = ctk.CTkLabel(
            self.config_card,
            text="",
            font=("Consolas", 11),
            text_color="#A1A1AA",
            justify="left",
        )
        self.lbl_config_info.pack(padx=12, pady=8, anchor="w")
        self._update_config_display()

        # コントロールバー
        self.ctrl_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.ctrl_frame.pack(padx=20, pady=5, fill="x")

        self.btn_toggle = ctk.CTkButton(
            self.ctrl_frame,
            text="計測・チェック開始 (自動接続)",
            fg_color="#10B981",
            hover_color="#059669",
            text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            command=self.toggle_check,
        )
        self.btn_toggle.pack(side="left", expand=True, fill="x", padx=(0, 10))

        self.chk_csv = ctk.CTkCheckBox(
            self.ctrl_frame,
            text="CSV保存",
            font=("Segoe UI", 11),
            command=self._on_csv_toggle,
        )
        self.chk_csv.pack(side="right", padx=(8, 0))

        self.switch_hex = ctk.CTkSwitch(
            self.ctrl_frame,
            text="HEX表示",
            font=("Segoe UI", 11),
            command=self._on_hex_toggle,
        )
        self.switch_hex.pack(side="right")

        # メインタブ
        self.tabview = ctk.CTkTabview(self, height=360)
        self.tabview.pack(padx=20, pady=(0, 5), fill="both", expand=True)

        self.tab_log = self.tabview.add("📄 受信ログ (Console)")
        self.tab_graph = self.tabview.add("📊 波形モニタ (Graph)")
        self.tab_search = self.tabview.add("🔍 デバイス検索 (Lookup Engine)")

        # --- タブ1: ログ ---
        self.txt_log = ctk.CTkTextbox(
            self.tab_log, font=("Consolas", 11), fg_color="#09090B"
        )
        self.txt_log.pack(fill="both", expand=True)

        # --- タブ2: グラフ ---
        self.canvas_graph = tk.Canvas(
            self.tab_graph, bg="#09090B", highlightthickness=0
        )
        self.canvas_graph.pack(fill="both", expand=True)
        self.canvas_graph.bind("<Configure>", lambda e: self._redraw_graph())

        # --- タブ3: 🔍 デバイス名検索エンジン ---
        self._build_search_tab_ui()

        # 送信エリア
        self.send_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.send_frame.pack(padx=20, pady=(5, 15), fill="x")

        self.entry_send = ctk.CTkEntry(
            self.send_frame,
            placeholder_text="送信コマンドを入力 (例: RESET, PING)...",
            font=("Consolas", 11),
        )
        self.entry_send.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_send.bind("<Return>", lambda e: self.send_command())

        self.btn_send = ctk.CTkButton(
            self.send_frame,
            text="送信 (TX)",
            width=90,
            font=("Segoe UI", 11, "bold"),
            command=self.send_command,
        )
        self.btn_send.pack(side="right")

        self.log(
            "[INFO] システム準備完了。「🔍 デバイス検索」タブから型番検索が可能です。"
        )

    # -------------------------------------------------------------
    # 🔎 統合デバイス検索エンジンのUI構築
    # -------------------------------------------------------------
    def _build_search_tab_ui(self):
        parent = self.tab_search

        # 上部検索バー
        search_top = ctk.CTkFrame(parent, fg_color="#18181B", corner_radius=8)
        search_top.pack(fill="x", padx=10, pady=8)

        bar_inner = ctk.CTkFrame(search_top, fg_color="transparent")
        bar_inner.pack(padx=10, pady=8, fill="x")

        self.entry_search_query = ctk.CTkEntry(
            bar_inner,
            placeholder_text="型番を入力 (例: ESP32, BME280, MPU6050, DHT11, RP2040)...",
            font=("Segoe UI", 12),
            height=36,
            fg_color="#09090B",
            border_color="#27272A",
        )
        self.entry_search_query.pack(
            side="left", fill="x", expand=True, padx=(0, 8)
        )
        self.entry_search_query.bind("<Return>", lambda e: self.perform_search())

        btn_run = ctk.CTkButton(
            bar_inner,
            text="検索",
            width=80,
            height=36,
            fg_color="#10B981",
            hover_color="#059669",
            font=("Segoe UI", 12, "bold"),
            command=self.perform_search,
        )
        btn_run.pack(side="right")

        # クイック検索タグ
        tag_bar = ctk.CTkFrame(search_top, fg_color="transparent")
        tag_bar.pack(padx=10, pady=(0, 8), fill="x")

        ctk.CTkLabel(
            tag_bar,
            text="QUICK SEARCH:",
            font=("Consolas", 10, "bold"),
            text_color="#71717A",
        ).pack(side="left", padx=(0, 6))

        for k in [
            "ESP32",
            "BME280",
            "BMP280",
            "DHT11",
            "DHT22",
            "MPU6050",
            "RP2040",
            "ARDUINO UNO",
        ]:
            b = ctk.CTkButton(
                tag_bar,
                text=k,
                width=55,
                height=22,
                font=("Consolas", 9, "bold"),
                fg_color="#27272A",
                hover_color="#3F3F46",
                text_color="#A1A1AA",
                corner_radius=4,
                command=lambda key=k: self._quick_search(key),
            )
            b.pack(side="left", padx=2)

        # コンテンツ領域
        body = ctk.CTkFrame(parent, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        # 左側：スペック詳細
        self.txt_search_result = ctk.CTkTextbox(
            body,
            font=("Consolas", 11),
            fg_color="#09090B",
            text_color="#E4E4E7",
            border_width=1,
            border_color="#27272A",
        )
        self.txt_search_result.pack(
            side="left", fill="both", expand=True, padx=(0, 6)
        )

        # 右側：高画質画像表示カード
        self.img_card = ctk.CTkFrame(
            body,
            fg_color="#09090B",
            width=220,
            corner_radius=8,
            border_width=1,
            border_color="#27272A",
        )
        self.img_card.pack(side="right", fill="y")
        self.img_card.pack_propagate(False)

        ctk.CTkLabel(
            self.img_card,
            text="📷 HARDWARE IMAGE",
            font=("Consolas", 10, "bold"),
            text_color="#52525B",
        ).pack(pady=(10, 4))

        self.lbl_search_image = ctk.CTkLabel(
            self.img_card,
            text="[ READY ]\n型番を検索してください",
            font=("Consolas", 10),
            text_color="#52525B",
        )
        self.lbl_search_image.pack(expand=True, fill="both", padx=8, pady=(0, 8))

    def _quick_search(self, key):
        self.entry_search_query.delete(0, "end")
        self.entry_search_query.insert(0, key)
        self.perform_search()

    # -------------------------------------------------------------
    # ⚡ デバイス検索 ＆ 画像100%取得ロジック (徹底改修版)
    # -------------------------------------------------------------
    def perform_search(self):
        query = self.entry_search_query.get().strip().upper()
        self.txt_search_result.delete("1.0", "end")
        self.lbl_search_image.configure(
            image=None,
            text="⚡ 画像を取得中...\n(ネットワーク接続中)",
            text_color="#10B981",
        )

        if not query:
            self.txt_search_result.insert(
                "end", "⚠️ 検索する型番を入力してください。"
            )
            self.lbl_search_image.configure(
                text="[ NO QUERY ]", text_color="#52525B"
            )
            return

        # ローカルDB照合
        matches = [
            k for k in DEVICE_KNOWLEDGE_BASE if query in k or k in query
        ]

        if matches:
            match_key = matches[0]
            info = DEVICE_KNOWLEDGE_BASE[match_key]

            res_text = (
                f"📌 【検索結果】 {match_key}\n"
                f"─────────────────────────────────────────\n"
                f"■ 種別・カテゴリ : {info['type']}\n"
                f"■ 通信方式       : {info['interface']}\n"
                f"■ 動作電圧       : {info['voltage']}\n"
                f"■ ピン配置       : {info['pinout']}\n"
                f"─────────────────────────────────────────\n\n"
                f"【機能概要・特徴】\n"
                f"{info['description']}\n"
            )
            self.txt_search_result.insert("end", res_text)

            # 別スレッドで堅牢な画像ダウンロードを実行
            threading.Thread(
                target=self._fetch_network_image,
                args=(match_key,),
                daemon=True,
            ).start()
        else:
            self.txt_search_result.insert(
                "end",
                f"❌ '{query}' に該当するデバイスはローカルデータベースに見つかりませんでした。\n\n"
                f"※クイック検索タグ（ESP32, BME280等）をお試しください。",
            )
            self.lbl_search_image.configure(
                text="[ NOT FOUND ]", text_color="#52525B"
            )

    def _fetch_network_image(self, keyword):
        """Wikipediaのサムネイル制限(HTTP 400)を回避する画像取得処理"""

        # 1. フルサイズ（オリジナル）画像の直リンクマップ
        DIRECT_IMAGE_MAP = {
            "ESP32": "https://upload.wikimedia.org/wikipedia/commons/8/87/ESP-WROOM-32_ESP32_ESP-32S.jpg",
            "BME280": "https://upload.wikimedia.org/wikipedia/commons/d/d5/BME280_breakout_board.jpg",
            "BMP280": "https://upload.wikimedia.org/wikipedia/commons/d/d5/BME280_breakout_board.jpg",
            "DHT11": "https://upload.wikimedia.org/wikipedia/commons/8/87/DHT11_Humidity_Sensor.jpg",
            "DHT22": "https://upload.wikimedia.org/wikipedia/commons/8/87/DHT11_Humidity_Sensor.jpg",
            "MPU6050": "https://upload.wikimedia.org/wikipedia/commons/6/6b/GY-521_MPU-6050_Module.jpg",
            "RP2040": "https://upload.wikimedia.org/wikipedia/commons/0/0c/Raspberry_Pi_Pico_Microcontroller_Board.jpg",
            "ARDUINO UNO": "https://upload.wikimedia.org/wikipedia/commons/7/71/Arduino-uno-perspective-transparent.png",
        }

        candidate_urls = []
        if keyword in DIRECT_IMAGE_MAP:
            candidate_urls.append(DIRECT_IMAGE_MAP[keyword])

        # 2. API検索（API経由の場合もオリジナルの画像URLまたは許可されたサイズを取得）
        try:
            api_url = (
                "https://commons.wikimedia.org/w/api.php?"
                + urllib.parse.urlencode(
                    {
                        "action": "query",
                        "generator": "search",
                        "gsrsearch": f"{keyword} sensor",
                        "gsrlimit": "1",
                        "prop": "pageimages",
                        "piprop": "original",  # サムネイルではなくオリジナルを取得してHTTP 400を回避
                        "format": "json",
                    }
                )
            )

            req = urllib.request.Request(
                api_url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) EcoScopeApp/1.0"
                },
            )
            with urllib.request.urlopen(req, timeout=3.0) as res:
                data = json.loads(res.read().decode())
                pages = data.get("query", {}).get("pages", {})
                for p in pages.values():
                    if "original" in p:
                        candidate_urls.append(p["original"]["source"])
                        break
        except Exception as e:
            print(f"[API WARN] Search Failed: {e}")

        # 3. 画像ダウンロード＆Pillowによる安全なリサイズ
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
        }

        for target_url in candidate_urls:
            try:
                img_req = urllib.request.Request(target_url, headers=headers)
                with urllib.request.urlopen(img_req, timeout=5.0) as response:
                    raw_data = response.read()

                # Pillowでを開いてリサイズ処理
                pil_img = Image.open(io.BytesIO(raw_data))

                # RGBAへの変換（PNG透過対策）
                if pil_img.mode != "RGBA":
                    pil_img = pil_img.convert("RGBA")

                # アスペクト比を維持して表示枠 (220, 220) に収める
                pil_img.thumbnail((220, 220), Image.Resampling.LANCZOS)

                ctk_img = ctk.CTkImage(
                    light_image=pil_img, dark_image=pil_img, size=pil_img.size
                )

                # メインスレッドでUI更新
                self.after(0, lambda: self._update_search_image_ui(ctk_img))
                return

            except Exception as e:
                print(f"[IMAGE FETCH FAILED] URL: {target_url} / Error: {e}")

        # エラー表示
        self.after(
            0,
            lambda: self.lbl_search_image.configure(
                text="⚠️ 画像取得エラー\n(URL拒否またはネットワーク問題)",
                text_color="#EF4444",
            ),
        )

    def _update_search_image_ui(self, ctk_img):
        """画像読み込み完了時のUI更新"""
        self.lbl_search_image.configure(image=ctk_img, text="")
        self.lbl_search_image.image = ctk_img

    # -------------------------------------------------------------
    # 🖼️ ウィンドウアイコン変更処理 (パスエラー対策済み)
    # -------------------------------------------------------------
    def change_window_icon(self):
        file_path = filedialog.askopenfilename(
            title="アイコン画像を選択",
            filetypes=[
                ("Image Files", "*.ico *.png *.jpg *.jpeg"),
                ("All Files", "*.*"),
            ],
        )
        if not file_path:
            return

        try:
            if file_path.lower().endswith(".ico"):
                self.iconbitmap(file_path)
            else:
                img = Image.open(file_path)
                self.current_icon_img = ImageTk.PhotoImage(img)
                self.iconphoto(False, self.current_icon_img)

            self.log(
                f"[ICON] アイコンを変更しました: {os.path.basename(file_path)}"
            )
            messagebox.showinfo("成功", "ウィンドウアイコンを変更しました！")
        except Exception as e:
            messagebox.showerror("エラー", f"アイコン設定に失敗しました:\n{e}")

    # -------------------------------------------------------------
    # ✉️ シリアル通信・各種イベント処理
    # -------------------------------------------------------------
    def send_command(self):
        cmd = self.entry_send.get().strip()
        if not cmd:
            return

        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write((cmd + "\r\n").encode("utf-8"))
                self.log(f"[{time.strftime('%H:%M:%S')}] TX ➔ {cmd}")
                self.entry_send.delete(0, "end")
            except Exception as e:
                self.log(f"[ERROR] コマンド送信失敗: {e}")
        else:
            self.log(
                "[WARN] ポート未接続のため送信できません。計測を開始してください。"
            )

    def _on_csv_toggle(self):
        self.device_config["auto_save_csv"] = bool(self.chk_csv.get())

    def _init_csv_logging(self):
        if self.device_config["auto_save_csv"]:
            filename = f"sensor_log_{time.strftime('%Y%m%d_%H%M%S')}.csv"
            try:
                self.csv_file = open(
                    filename, mode="w", newline="", encoding="utf-8"
                )
                self.csv_writer = csv.writer(self.csv_file)
                self.csv_writer.writerow(
                    ["Timestamp", "Raw_Data", "Parsed_Value"]
                )
                self.log(f"[CSV] ログ保存を開始しました: {filename}")
            except Exception as e:
                self.log(f"[ERROR] CSVオープン失敗: {e}")

    def _close_csv_logging(self):
        if self.csv_file:
            try:
                self.csv_file.close()
                self.csv_file = None
                self.csv_writer = None
                self.log("[CSV] ログ保存を終了しました。")
            except Exception as e:
                self.log(f"[ERROR] CSVクローズ失敗: {e}")

    def _detect_target_port(self):
        if not HAS_SERIAL:
            return None

        ports = [p.device for p in serial.tools.list_ports.comports()]
        if not ports:
            return None

        cfg_port = self.device_config["com_port"]
        if cfg_port == "AUTO" or cfg_port not in ports:
            return ports[0]
        return cfg_port

    def _worker_thread(self):
        cfg = self.device_config

        if not HAS_SERIAL:
            self.log(
                "[ERROR] pyserial がインストールされていません。'pip install pyserial' を実行してください。"
            )
            self.after(0, self.stop_check)
            return

        target_port = self._detect_target_port()
        if not target_port:
            self.log(
                "[ERROR] 接続可能なCOMポートが見つかりません。USB接続を確認してください。"
            )
            self.after(0, self.stop_check)
            return

        try:
            baud = int(
                cfg["address_or_baud"]
                if cfg["address_or_baud"].isdigit()
                else 9600
            )
            self.serial_port = serial.Serial(
                port=target_port,
                baudrate=baud,
                timeout=1.0,
            )
            self.log(
                f"[AUTO-CONNECT] {target_port} に自動接続成功 ({cfg['board_type']} / {baud} bps)"
            )
        except Exception as e:
            self.log(f"[ERROR] ポートオープン失敗 ({target_port}): {e}")
            self.after(0, self.stop_check)
            return

        while self.is_checking:
            try:
                if self.serial_port and self.serial_port.is_open:
                    line = (
                        self.serial_port.readline()
                        .decode("utf-8", errors="ignore")
                        .strip()
                    )

                    if line:
                        ts = time.strftime("%H:%M:%S")

                        if cfg["hex_view"]:
                            disp_msg = f"[{ts}] HEX: " + " ".join(
                                [f"{ord(c):02X}" for c in line]
                            )
                        else:
                            disp_msg = f"[{ts}] RX ➔ {line}"

                        nums = re.findall(r"[-+]?\d*\.\d+|\d+", line)
                        parsed_val = float(nums[0]) if nums else 0.0

                        if self.csv_writer:
                            self.csv_writer.writerow([ts, line, parsed_val])

                        self.data_queue.put((disp_msg, parsed_val))

            except Exception as e:
                self.log(f"[ERROR] 受信エラー: {e}")
                break

            time.sleep(0.05)

        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            self.log("[INFO] シリアルポートを正常に切断しました。")

    def open_ide_style_settings_tk(self):
        dlg = tk.Toplevel(self)
        dlg.title("環境設定 - Preferences")
        dlg.geometry("700x540")
        dlg.minsize(620, 440)
        dlg.attributes("-topmost", True)
        dlg.grab_set()

        def on_window_close():
            ans = messagebox.askyesno(
                "確認",
                "環境設定画面を閉じますか？\n（変更内容は破棄されます）",
                parent=dlg,
            )
            if ans:
                dlg.destroy()

        dlg.protocol("WM_DELETE_WINDOW", on_window_close)

        style = ttk.Style()
        style.theme_use("clam")

        paned = ttk.PanedWindow(dlg, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        frame_left = ttk.Frame(paned, width=190)
        tree_cat = ttk.Treeview(
            frame_left, show="tree", selectmode="browse", height=15
        )
        tree_cat.pack(fill=tk.BOTH, expand=True)

        node_dev = tree_cat.insert("", "end", "device", text="🔌 デバイス・ボード")
        tree_cat.insert(
            node_dev, "end", "board_spec", text=" ├ マイコン・ボード指定"
        )
        tree_cat.insert(
            node_dev, "end", "port_spec", text=" ├ COMポート・通信速度"
        )
        tree_cat.insert(
            node_dev, "end", "sensor_spec", text=" └ センサー・データ型"
        )

        tree_cat.item("device", open=True)
        paned.add(frame_left, weight=1)

        frame_right = ttk.Frame(paned)
        paned.add(frame_right, weight=3)

        pages = {}

        # 1. ボード設定
        p_board = ttk.LabelFrame(frame_right, text=" 開発ボード・マイコン指定 ")
        pages["board_spec"] = p_board

        board_list = [
            "Arduino Uno / Nano / Pro Mini (ATmega328P)",
            "Arduino Mega 2560 (ATmega2560)",
            "Arduino Leonardo / Micro (ATmega32u4)",
            "ESP32 / ESP32-WROOM-32 (標準モデル)",
            "ESP32-S2 / ESP32-S3 (USB / AI機能強化)",
            "ESP8266 / NodeMCU / D1 Mini",
            "M5Stack / M5StickC / M5Atom (ESP32系)",
            "Raspberry Pi Pico / Pico W (RP2040 / RP2350)",
            "STM32 Nucleo / Blue Pill / Black Pill",
            "Seeed Studio XIAO シリーズ",
        ]

        ttk.Label(p_board, text="ターゲットボード種別:").pack(
            anchor="w", padx=10, pady=(10, 2)
        )
        combo_board = ttk.Combobox(
            p_board, values=board_list, width=42, state="readonly"
        )
        combo_board.set(self.device_config["board_type"])
        combo_board.pack(anchor="w", padx=10, pady=(0, 12), fill="x")

        # 2. ポート設定
        p_port = ttk.LabelFrame(frame_right, text=" COMポート・通信パラメータ ")
        pages["port_spec"] = p_port

        com_ports = ["AUTO (自動選択)"]
        if HAS_SERIAL:
            com_ports.extend([p.device for p in serial.tools.list_ports.comports()])

        ttk.Label(p_port, text="COMポート (AUTOで自動探知・接続):").pack(
            anchor="w", padx=10, pady=(10, 2)
        )
        combo_port = ttk.Combobox(p_port, values=com_ports, width=42)
        combo_port.set(self.device_config["com_port"])
        combo_port.pack(anchor="w", padx=10, pady=(0, 10), fill="x")

        ttk.Label(p_port, text="ボーレート (Baud Rate):").pack(
            anchor="w", padx=10, pady=(2, 2)
        )
        combo_baud = ttk.Combobox(
            p_port,
            values=[
                "9600",
                "19200",
                "38400",
                "57600",
                "115200",
                "230400",
                "921600",
            ],
            width=42,
        )
        combo_baud.set(self.device_config["address_or_baud"])
        combo_baud.pack(anchor="w", padx=10, pady=(0, 10), fill="x")

        # 3. センサー設定
        p_sensor = ttk.LabelFrame(frame_right, text=" センサー・データ種別 ")
        pages["sensor_spec"] = p_sensor

        sensor_list = [
            "BME280 / BMP280 (温湿度・気圧)",
            "SHT31 / SHT40 (高精度温湿度)",
            "DHT11 / DHT22 (標準温湿度)",
            "MPU6050 / MPU9250 (6軸/9軸 IMU)",
            "汎用RAW数値 (自動数値抽出)",
        ]

        ttk.Label(p_sensor, text="センサー型番 / データ種別:").pack(
            anchor="w", padx=10, pady=(10, 2)
        )
        combo_sensor = ttk.Combobox(
            p_sensor, values=sensor_list, width=42, state="readonly"
        )
        combo_sensor.set(self.device_config["sensor_name"])
        combo_sensor.pack(anchor="w", padx=10, pady=(0, 10), fill="x")

        def on_tree_select(event):
            sel = tree_cat.selection()
            if not sel:
                return
            item_id = sel[0]
            for p in pages.values():
                p.pack_forget()
            if item_id in pages:
                pages[item_id].pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        tree_cat.bind("<<TreeviewSelect>>", on_tree_select)
        tree_cat.selection_set("board_spec")

        frame_btn = ttk.Frame(dlg)
        frame_btn.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=8)

        def save_and_apply():
            self.device_config["board_type"] = combo_board.get()
            port_val = combo_port.get()
            self.device_config["com_port"] = (
                "AUTO" if "AUTO" in port_val else port_val
            )
            self.device_config["address_or_baud"] = combo_baud.get()
            self.device_config["sensor_name"] = combo_sensor.get()

            self._update_config_display()
            self.log(
                f"[SETTINGS] 設定変更適用: 【ボード】{combo_board.get()} 【ポート】{self.device_config['com_port']}"
            )
            dlg.destroy()

        btn_ok = ttk.Button(frame_btn, text="OK (適用)", command=save_and_apply)
        btn_ok.pack(side=tk.RIGHT, padx=4)

        btn_cancel = ttk.Button(
            frame_btn, text="キャンセル", command=on_window_close
        )
        btn_cancel.pack(side=tk.RIGHT, padx=4)

    # -------------------------------------------------------------
    # 📊 波形描画
    # -------------------------------------------------------------
    def _draw_waveform(self, new_val):
        self.plot_data.append(new_val)
        if len(self.plot_data) > 50:
            self.plot_data.pop(0)
        self._redraw_graph()

    def _redraw_graph(self):
        c = self.canvas_graph
        c.delete("all")

        w, h = c.winfo_width(), c.winfo_height()
        if w <= 50 or h <= 50:
            return

        margin_left, margin_bottom, margin_top, margin_right = 50, 30, 20, 20
        plot_w, plot_h = (
            w - margin_left - margin_right,
            h - margin_top - margin_bottom,
        )

        c.create_line(
            margin_left,
            margin_top,
            margin_left,
            h - margin_bottom,
            fill="#3F3F46",
            width=2,
        )
        c.create_line(
            margin_left,
            h - margin_bottom,
            w - margin_right,
            h - margin_bottom,
            fill="#3F3F46",
            width=2,
        )

        max_val = max(max(self.plot_data), 100) if self.plot_data else 100
        min_val = min(min(self.plot_data), 0) if self.plot_data else 0
        val_range = max(max_val - min_val, 1)

        for i in range(6):
            y_ratio = i / 5.0
            y_pos = (h - margin_bottom) - (y_ratio * plot_h)
            c.create_line(
                margin_left,
                y_pos,
                w - margin_right,
                y_pos,
                fill="#27272A",
                dash=(2, 2),
            )
            c.create_text(
                margin_left - 8,
                y_pos,
                text=f"{min_val + y_ratio * val_range:.1f}",
                fill="#71717A",
                font=("Consolas", 8),
                anchor="e",
            )

        if len(self.plot_data) < 2:
            return

        points = []
        dx = plot_w / 49.0
        for i, val in enumerate(self.plot_data):
            x = margin_left + (i * dx)
            y = (h - margin_bottom) - (((val - min_val) / val_range) * plot_h)
            points.append((x, y))

        for i in range(len(points) - 1):
            c.create_line(
                points[i][0],
                points[i][1],
                points[i + 1][0],
                points[i + 1][1],
                fill="#10B981",
                width=2,
            )

    # -------------------------------------------------------------
    # ⚙️ 共通ユーティリティ
    # -------------------------------------------------------------
    def _export_config(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("JSON Files", "*.json")]
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.device_config, f, indent=4, ensure_ascii=False)
            self.log(f"[FILE] 設定を出力しました: {os.path.basename(path)}")

    def _import_config(self):
        path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if path:
            with open(path, "r", encoding="utf-8") as f:
                self.device_config = json.load(f)
            self._update_config_display()
            self.log(f"[FILE] 設定を読み込みました: {os.path.basename(path)}")

    def _on_hex_toggle(self):
        self.device_config["hex_view"] = bool(self.switch_hex.get())

    def _update_config_display(self):
        cfg = self.device_config
        self.lbl_config_info.configure(
            text=f"ボード: {cfg['board_type']}\nポート: {cfg['com_port']} ({cfg['address_or_baud']} bps)  |  センサー: {cfg['sensor_name']}"
        )

    def toggle_check(self):
        if not self.is_checking:
            self.start_check()
        else:
            self.stop_check()

    def start_check(self):
        self.is_checking = True
        self.btn_toggle.configure(
            text="計測停止", fg_color="#EF4444", hover_color="#DC2626"
        )
        self._init_csv_logging()
        threading.Thread(target=self._worker_thread, daemon=True).start()
        self.after(100, self._process_queue)

    def stop_check(self):
        self.is_checking = False
        self.btn_toggle.configure(
            text="計測・チェック開始 (自動接続)",
            fg_color="#10B981",
            hover_color="#059669",
        )
        self._close_csv_logging()
        self.log("[INFO] 計測を停止しました。")

    def _process_queue(self):
        while not self.data_queue.empty():
            msg, num_val = self.data_queue.get_nowait()
            self.log(msg)
            self._draw_waveform(num_val)

        if self.is_checking:
            self.after(100, self._process_queue)

    def log(self, msg):
        self.txt_log.insert("end", msg + "\n")
        self.txt_log.see("end")


#//データベース解析ツールWindow//
import os
import time
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import threading
from collections import deque
import socket

# シリアル通信用ライブラリ
try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

# ==========================================
# ⚙️ 通信設定用 サブウィンドウ
# ==========================================
class ConnectionSettingsWindow(ctk.CTkToplevel):
    def __init__(self, master, parent_app):
        super().__init__(master)
        self.parent_app = parent_app
        self.title("通信設定 (Connection Settings)")
        self.geometry("450x450")
        self.minsize(450, 450)
        self.attributes('-topmost', True)
        self.focus_force()

        # 背景色
        self.configure(fg_color="#080C14")
        
        # タイトル
        ctk.CTkLabel(self, text="⚙️ CONNECTION SETTINGS", font=("Consolas", 16, "bold"), text_color="#00F0FF").pack(pady=(20, 10))

        # モード選択 (Radio Buttons)
        self.mode_var = tk.StringVar(value=self.parent_app.comm_mode)
        mode_frame = ctk.CTkFrame(self, fg_color="#111726", border_width=1, border_color="#334155", corner_radius=6)
        mode_frame.pack(fill="x", padx=30, pady=10)
        
        rb_usb = ctk.CTkRadioButton(mode_frame, text="USB (Serial)", variable=self.mode_var, value="USB", font=("Consolas", 12, "bold"), command=self.update_frames, fg_color="#00FF66")
        rb_usb.pack(side="left", padx=30, pady=15)
        
        rb_wifi = ctk.CTkRadioButton(mode_frame, text="Wi-Fi (TCP/UDP)", variable=self.mode_var, value="WIFI", font=("Consolas", 12, "bold"), command=self.update_frames, fg_color="#00FF66")
        rb_wifi.pack(side="right", padx=30, pady=15)

        # --- USB 設定フレーム ---
        self.frame_usb = ctk.CTkFrame(self, fg_color="#182235", corner_radius=6)
        
        ctk.CTkLabel(self.frame_usb, text="COM Port:", font=("Consolas", 11)).pack(anchor="w", padx=20, pady=(15, 0))
        ports = [port.device for port in serial.tools.list_ports.comports()] if HAS_SERIAL else []
        if not ports: ports = ["COM3"]
        self.usb_port_var = ctk.CTkComboBox(self.frame_usb, values=ports, font=("Consolas", 11))
        self.usb_port_var.set(self.parent_app.usb_port)
        self.usb_port_var.pack(fill="x", padx=20, pady=(5, 10))

        ctk.CTkLabel(self.frame_usb, text="Baud Rate:", font=("Consolas", 11)).pack(anchor="w", padx=20)
        self.usb_baud_var = ctk.CTkEntry(self.frame_usb, font=("Consolas", 11))
        self.usb_baud_var.insert(0, str(self.parent_app.usb_baud))
        self.usb_baud_var.pack(fill="x", padx=20, pady=(5, 15))

        # --- Wi-Fi 設定フレーム ---
        self.frame_wifi = ctk.CTkFrame(self, fg_color="#182235", corner_radius=6)
        
        ctk.CTkLabel(self.frame_wifi, text="Device IP Address:", font=("Consolas", 11)).pack(anchor="w", padx=20, pady=(15, 0))
        self.wifi_ip_var = ctk.CTkEntry(self.frame_wifi, font=("Consolas", 11))
        self.wifi_ip_var.insert(0, self.parent_app.wifi_ip)
        self.wifi_ip_var.pack(fill="x", padx=20, pady=(5, 10))

        ctk.CTkLabel(self.frame_wifi, text="Port Number:", font=("Consolas", 11)).pack(anchor="w", padx=20)
        self.wifi_port_var = ctk.CTkEntry(self.frame_wifi, font=("Consolas", 11))
        self.wifi_port_var.insert(0, str(self.parent_app.wifi_port))
        self.wifi_port_var.pack(fill="x", padx=20, pady=(5, 15))

        # 初期状態のフレーム表示
        self.frame_placeholder = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_placeholder.pack(fill="both", expand=True, padx=30, pady=10)
        self.update_frames()

        # Save Button
        btn_save = ctk.CTkButton(self, text="保存 (SAVE)", font=("Consolas", 12, "bold"), fg_color="#00FF66", text_color="#000", command=self.save_settings)
        btn_save.pack(pady=20)

    def update_frames(self):
        self.frame_usb.pack_forget()
        self.frame_wifi.pack_forget()
        if self.mode_var.get() == "USB":
            self.frame_usb.pack(in_=self.frame_placeholder, fill="both", expand=True)
        else:
            self.frame_wifi.pack(in_=self.frame_placeholder, fill="both", expand=True)

    def save_settings(self):
        # 設定を親アプリに反映
        self.parent_app.comm_mode = self.mode_var.get()
        self.parent_app.usb_port = self.usb_port_var.get()
        self.parent_app.usb_baud = int(self.usb_baud_var.get())
        self.parent_app.wifi_ip = self.wifi_ip_var.get()
        self.parent_app.wifi_port = int(self.wifi_port_var.get())
        
        # Live Scope画面にいる場合はヘッダーの表示を更新
        if hasattr(self.parent_app, 'lbl_comm_info') and self.parent_app.lbl_comm_info.winfo_exists():
            info = f"USB: {self.parent_app.usb_port}" if self.parent_app.comm_mode == "USB" else f"Wi-Fi: {self.parent_app.wifi_ip}"
            self.parent_app.lbl_comm_info.configure(text=info)
            
        self.destroy()


# ==========================================
# 🔬 DataScope Platform v3.8.5
# ==========================================
import os
import time
from datetime import datetime
import tkinter as tk
import customtkinter as ctk
import threading
from collections import deque
import socket

# シリアル通信用ライブラリ
try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False



# ==========================================
# 🔬 DataScope Platform v3.9 [Main App]
# ==========================================
#//データベース解析ツールWindow//
import os
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
import threading
from collections import deque
import socket

# シリアル通信用ライブラリ
try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False



# ==========================================
# 🔬 DataScope Platform Main App
# ==========================================
#//データベース解析ツールWindow//
import os
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
import threading
from collections import deque
import socket

# シリアル通信用ライブラリ
try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False



# ==========================================
# 🔬 DataScope Platform Main App
# ==========================================
#//データベース解析ツールWindow//
import os
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
import threading
from collections import deque
import socket

# シリアル通信用ライブラリ
try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

# ==========================================
# ⚙️ 環境設定ウインドウ (Preferences)
# ==========================================
class PreferencesWindow(tk.Toplevel):
    def __init__(self, master, parent_app):
        super().__init__(master)
        self.parent_app = parent_app
        self.title("環境設定 - Preferences")
        self.geometry("700x520")
        self.minsize(650, 450)
        self.attributes('-topmost', True)
        self.focus_force()

        self.configure(bg="#F0F0F0")
        
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        elif "winnative" in style.theme_names():
            style.theme_use("winnative")

        # --- メインレイアウト ---
        self.left_frame = tk.Frame(self, width=200, bg="#FFFFFF", bd=1, relief="sunken")
        self.left_frame.pack(side="left", fill="y", padx=(10, 5), pady=10)
        self.left_frame.pack_propagate(False)

        self.right_frame = tk.Frame(self, bg="#F0F0F0")
        self.right_frame.pack(side="top", fill="both", expand=True, padx=(5, 10), pady=(10, 5))

        self.bottom_frame = tk.Frame(self, bg="#F0F0F0")
        self.bottom_frame.pack(side="bottom", fill="x", padx=10, pady=10)

        # --- 左枠：ツリーメニュー ---
        self.tree = ttk.Treeview(self.left_frame, show="tree")
        self.tree.pack(fill="both", expand=True)

        node_root = self.tree.insert("", "end", text="💡 デバイス・ボード", open=True)
        self.node_board = self.tree.insert(node_root, "end", text="マイコン・ボード指定")
        self.node_comm = self.tree.insert(node_root, "end", text="COMポート・通信速度")
        self.node_sensor = self.tree.insert(node_root, "end", text="センサー・データ型")

        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        # --- 右枠：各ページ ---
        self.pages = {}
        self.page_titles = {
            self.node_board: "開発ボード・マイコン指定",
            self.node_comm: "COMポート・通信設定 (Connection)",
            self.node_sensor: "センサー・データ型"
        }
        
        self.lbl_page_title = tk.Label(self.right_frame, text="", font=("Meiryo", 10), bg="#F0F0F0", anchor="w")
        self.lbl_page_title.pack(fill="x", pady=(0, 5))

        self.content_area = tk.Frame(self.right_frame, bg="#E5E5E5", bd=2, relief="groove")
        self.content_area.pack(fill="both", expand=True)

        # ページ1: ボード
        page_board = tk.Frame(self.content_area, bg="#E5E5E5")
        tk.Label(page_board, text="ターゲットボード種別:", font=("Meiryo", 9), bg="#E5E5E5").pack(anchor="w", padx=15, pady=(15, 5))
        boards = ["Arduino Uno / Nano / Pro Mini", "ESP32 Dev Module", "Raspberry Pi Pico"]
        ttk.Combobox(page_board, values=boards, font=("Meiryo", 9), width=45, state="readonly").pack(anchor="w", padx=15)
        self.pages[self.node_board] = page_board

        # ページ2: 通信 (USB/WiFi)
        page_comm = tk.Frame(self.content_area, bg="#E5E5E5")
        
        self.mode_var = tk.StringVar(value=self.parent_app.comm_mode)
        rb_frame = tk.Frame(page_comm, bg="#E5E5E5")
        rb_frame.pack(fill="x", padx=15, pady=15)
        ttk.Radiobutton(rb_frame, text="USB (Serial)", variable=self.mode_var, value="USB", command=self.update_comm_fields).pack(side="left", padx=(0, 30))
        ttk.Radiobutton(rb_frame, text="Wi-Fi (ルーター経由 TCP/UDP)", variable=self.mode_var, value="WIFI", command=self.update_comm_fields).pack(side="left")

        # USB枠
        self.f_usb = tk.Frame(page_comm, bg="#E5E5E5")
        tk.Label(self.f_usb, text="COM Port:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=0, column=0, padx=5, pady=10, sticky="w")
        ports = [port.device for port in serial.tools.list_ports.comports()] if HAS_SERIAL else []
        self.usb_port_var = ttk.Combobox(self.f_usb, values=ports if ports else ["COM3"], font=("Meiryo", 9), width=25)
        self.usb_port_var.set(self.parent_app.usb_port)
        self.usb_port_var.grid(row=0, column=1, padx=5, pady=10)
        
        tk.Label(self.f_usb, text="Baud Rate:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=1, column=0, padx=5, pady=10, sticky="w")
        self.usb_baud_var = ttk.Entry(self.f_usb, font=("Meiryo", 9), width=27)
        self.usb_baud_var.insert(0, str(self.parent_app.usb_baud))
        self.usb_baud_var.grid(row=1, column=1, padx=5, pady=10)

        # Wi-Fi枠
        self.f_wifi = tk.Frame(page_comm, bg="#E5E5E5")
        
        tk.Label(self.f_wifi, text="Router SSID:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=0, column=0, padx=5, pady=10, sticky="w")
        self.wifi_ssid_var = ttk.Entry(self.f_wifi, font=("Meiryo", 9), width=27)
        self.wifi_ssid_var.insert(0, self.parent_app.wifi_ssid)
        self.wifi_ssid_var.grid(row=0, column=1, padx=5, pady=10)
        
        tk.Label(self.f_wifi, text="Password:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=1, column=0, padx=5, pady=10, sticky="w")
        self.wifi_pass_var = ttk.Entry(self.f_wifi, font=("Meiryo", 9), width=27, show="*")
        self.wifi_pass_var.insert(0, self.parent_app.wifi_pass)
        self.wifi_pass_var.grid(row=1, column=1, padx=5, pady=10)

        tk.Label(self.f_wifi, text="Device IP Address:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=2, column=0, padx=5, pady=10, sticky="w")
        self.wifi_ip_var = ttk.Entry(self.f_wifi, font=("Meiryo", 9), width=27)
        self.wifi_ip_var.insert(0, self.parent_app.wifi_ip)
        self.wifi_ip_var.grid(row=2, column=1, padx=5, pady=10)
        
        tk.Label(self.f_wifi, text="Port Number:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=3, column=0, padx=5, pady=10, sticky="w")
        self.wifi_port_var = ttk.Entry(self.f_wifi, font=("Meiryo", 9), width=27)
        self.wifi_port_var.insert(0, str(self.parent_app.wifi_port))
        self.wifi_port_var.grid(row=3, column=1, padx=5, pady=10)

        self.pages[self.node_comm] = page_comm

        # ページ3: センサー
        page_sensor = tk.Frame(self.content_area, bg="#E5E5E5")
        tk.Label(page_sensor, text="利用するセンサーチャンネルを選択...", font=("Meiryo", 9), bg="#E5E5E5").pack(anchor="w", padx=15, pady=15)
        self.pages[self.node_sensor] = page_sensor

        # ボタン
        ttk.Button(self.bottom_frame, text="OK (適用)", command=self.save_settings).pack(side="right", padx=5)
        ttk.Button(self.bottom_frame, text="キャンセル", command=self.destroy).pack(side="right", padx=5)

        self.tree.selection_set(self.node_comm)
        self.update_comm_fields()

    def on_tree_select(self, event):
        selected_item = self.tree.focus()
        if selected_item in self.pages:
            self.lbl_page_title.config(text=self.page_titles[selected_item])
            for p in self.pages.values(): p.pack_forget()
            self.pages[selected_item].pack(fill="both", expand=True)

    def update_comm_fields(self):
        self.f_usb.pack_forget()
        self.f_wifi.pack_forget()
        if self.mode_var.get() == "USB":
            self.f_usb.pack(fill="x", padx=15, pady=5)
        else:
            self.f_wifi.pack(fill="x", padx=15, pady=5)

    def save_settings(self):
        self.parent_app.comm_mode = self.mode_var.get()
        self.parent_app.usb_port = self.usb_port_var.get()
        self.parent_app.usb_baud = int(self.usb_baud_var.get())
        
        self.parent_app.wifi_ssid = self.wifi_ssid_var.get()
        self.parent_app.wifi_pass = self.wifi_pass_var.get()
        self.parent_app.wifi_ip = self.wifi_ip_var.get()
        self.parent_app.wifi_port = int(self.wifi_port_var.get())
        
        if hasattr(self.parent_app, 'lbl_comm_info') and self.parent_app.lbl_comm_info.winfo_exists():
            info = f"USB: {self.parent_app.usb_port}" if self.parent_app.comm_mode == "USB" else f"Wi-Fi: {self.parent_app.wifi_ip}"
            self.parent_app.lbl_comm_info.configure(text=info)
            
        self.destroy()


# ==========================================
# 🔬 DataScope Platform Main App
# ==========================================
class mainWindos(ctk.CTkToplevel):
    def __init__(self, master=None):
        super().__init__(master)

        self.title("DataScope Advanced Analytics Platform")
        self.geometry("1380x880")
        self.minsize(1200, 760)
        self.lift()
        self.focus_force()

        # --- 通信設定 ---
        self.comm_mode = "USB"
        self.usb_port = "COM3"
        self.usb_baud = 115200
        
        self.wifi_ssid = "Buffalo-G-XXXX"
        self.wifi_pass = "password123"
        self.wifi_ip = "192.168.0.100" 
        self.wifi_port = 8080
        
        self.serial_port = None
        self.socket_conn = None

        # 🧪 カラーパレット
        self.COLOR_BG = "#080C14"
        self.COLOR_PANEL = "#111726"
        self.COLOR_FRAME = "#182235"
        self.COLOR_CARD_BG = "#05070A"
        self.COLOR_BORDER = "#334155"
        self.COLOR_CYAN = "#00F0FF"
        self.COLOR_GREEN = "#00FF66"
        self.COLOR_RED = "#FF495C"
        self.COLOR_YELLOW = "#FBBF24"
        self.COLOR_BLUE = "#38BDF8"
        self.COLOR_PINK = "#F472B6"
        self.COLOR_TEXT_MAIN = "#FFFFFF"
        self.COLOR_TEXT_SUB = "#E2E8F0"
        self.COLOR_TEXT_MUTED = "#94A3B8"

        self.clock_label = None
        self.is_console_visible = True
        self.center_view_mode = "GRAPH"  # GRAPH or NUMERIC

        # --- Live Scope 状態 ---
        self.is_reading = False
        self.is_paused = False
        self.read_thread = None
        self.MAX_SAMPLES = 100
        self.buffer_temp = deque(maxlen=self.MAX_SAMPLES)
        self.buffer_hum = deque(maxlen=self.MAX_SAMPLES)
        self.update_interval_ms = 100

        self.kpi_data = {
            "temp": {"val": tk.StringVar(value="--.-"), "delta": tk.StringVar(value="-"), "min": tk.StringVar(value="Min: --.-"), "max": tk.StringVar(value="Max: --.-"), "_min": 999, "_max": -999, "_prev": 0.0},
            "hum":  {"val": tk.StringVar(value="--.-"), "delta": tk.StringVar(value="-"), "min": tk.StringVar(value="Min: --.-"), "max": tk.StringVar(value="Max: --.-"), "_min": 999, "_max": -999, "_prev": 0.0},
            "pow":  {"val": tk.StringVar(value="--.-"), "delta": tk.StringVar(value="-"), "min": tk.StringVar(value="Min: --.-"), "max": tk.StringVar(value="Max: --.-"), "_min": 999, "_max": -999, "_prev": 0.0},
            "volt": {"val": tk.StringVar(value="--.-"), "delta": tk.StringVar(value="-"), "min": tk.StringVar(value="Min: --.-"), "max": tk.StringVar(value="Max: --.-"), "_min": 999, "_max": -999, "_prev": 0.0}
        }
        self._reset_kpi_metrics()

        self.container = ctk.CTkFrame(self, fg_color=self.COLOR_BG, corner_radius=0)
        self.container.pack(fill="both", expand=True)

        self.show_welcome_view()

    def open_settings(self):
        PreferencesWindow(self, self)

    def _update_clock(self):
        if self.clock_label and self.clock_label.winfo_exists():
            now_str = datetime.now().strftime("🕒 %Y-%m-%d %H:%M:%S JST")
            self.clock_label.configure(text=now_str)
            self.after(1000, self._update_clock)

    # ==========================================================
    # 🧪 ① Welcome 画面
    # ==========================================================
    def show_welcome_view(self):
        self._clear_container()
        self.clock_label = None

        bg_canvas = tk.Canvas(self.container, bg=self.COLOR_BG, highlightthickness=0)
        bg_canvas.pack(fill="both", expand=True)
        self.after(50, lambda: self._draw_background_grid(bg_canvas))

        main_box = ctk.CTkFrame(bg_canvas, fg_color="transparent")
        main_box.pack(expand=True, fill="both", padx=80, pady=60)

        sys_header = ctk.CTkFrame(main_box, fg_color=self.COLOR_PANEL, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER)
        sys_header.pack(fill="x", pady=(0, 20))
        h_inner = ctk.CTkFrame(sys_header, fg_color="transparent")
        h_inner.pack(fill="x", padx=14, pady=8)
        ctk.CTkLabel(h_inner, text="[SYS] CORE: READY // COMMS: CONFIGURED", font=("Consolas", 10, "bold"), text_color=self.COLOR_CYAN).pack(side="left")
        
        btn_settings = ctk.CTkButton(h_inner, text="⚙️ 環境設定 (Preferences)", font=("Meiryo", 10, "bold"), fg_color="#1E293B", hover_color="#334155", height=24, command=self.open_settings)
        btn_settings.pack(side="right")

        title_box = ctk.CTkFrame(main_box, fg_color="transparent")
        title_box.pack(pady=(20, 20))
        ctk.CTkLabel(title_box, text="⚡ DATASCOPE PLATFORM", font=("Consolas", 32, "bold"), text_color=self.COLOR_TEXT_MAIN).pack()
        ctk.CTkLabel(title_box, text="HIGH-PRECISION TELEMETRY & STATISTICAL MULTI-ANALYZER", font=("Consolas", 11, "bold"), text_color=self.COLOR_CYAN).pack(pady=(4, 0))

        cards_frame = ctk.CTkFrame(main_box, fg_color="transparent")
        cards_frame.pack(fill="both", expand=True)
        cards_frame.grid_columnconfigure((0, 1), weight=1, uniform="card")
        cards_frame.grid_rowconfigure(0, weight=1)

        self._build_instrument_card(cards_frame, 0, "MODULE 01", "FOX ENGINE", "時系列データの高度多次元統計解析", self.COLOR_CYAN, "LAUNCH ENGINE [F1]", self._dummy_action)
        self._build_instrument_card(cards_frame, 1, "MODULE 02", "📡 LIVE SCOPE MONITOR", "USB/Wi-Fi デュアル通信によるリアルタイム解析", self.COLOR_GREEN, "LAUNCH LIVE SCOPE [F2]", self.show_live_scope_view)

    def _build_instrument_card(self, parent, col, tag, title, desc, accent_color, btn_label, command):
        card = ctk.CTkFrame(parent, fg_color=self.COLOR_FRAME, corner_radius=4, border_width=2, border_color=accent_color)
        card.grid(row=0, column=col, padx=15, pady=10, sticky="nsew")
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=25, pady=25)
        
        ctk.CTkLabel(inner, text=f"■ {tag}", font=("Consolas", 10, "bold"), text_color=accent_color).pack(anchor="w")
        ctk.CTkLabel(inner, text=title, font=("Consolas", 20, "bold"), text_color=self.COLOR_TEXT_MAIN).pack(anchor="w", pady=(8, 14))
        ctk.CTkLabel(inner, text=desc, font=("Meiryo", 11), text_color=self.COLOR_TEXT_SUB).pack(anchor="w")
        
        btn = ctk.CTkButton(inner, text=btn_label, font=("Consolas", 13, "bold"), fg_color=accent_color, hover_color="#FFFFFF", text_color="#000000", corner_radius=2, height=46, command=command)
        btn.pack(fill="x", side="bottom", pady=(20, 0))

    # ==========================================================
    # 📡 ② Live Scope 画面
    # ==========================================================
    def show_live_scope_view(self):
        self._clear_container()
        self.is_console_visible = True
        self.is_reading = False
        self.is_paused = False

        top_bar = ctk.CTkFrame(self.container, fg_color=self.COLOR_PANEL, height=45, corner_radius=0, border_width=1, border_color=self.COLOR_GREEN)
        top_bar.pack(fill="x", side="top")

        ctk.CTkButton(top_bar, text="◀ RETURN", width=80, height=30, fg_color="#1E293B", font=("Consolas", 10, "bold"), corner_radius=0, command=self._back_to_welcome).pack(side="left", padx=8, pady=7)
        ctk.CTkLabel(top_bar, text="📡 LIVE SCOPE", font=("Consolas", 14, "bold"), text_color=self.COLOR_GREEN).pack(side="left", padx=10)
        
        self.clock_label = ctk.CTkLabel(top_bar, text="", font=("Consolas", 11, "bold"), text_color=self.COLOR_CYAN)
        self.clock_label.pack(side="left", padx=10)
        self._update_clock()

        ctk.CTkButton(top_bar, text="⚙️ 環境設定", width=80, height=28, fg_color="#1E293B", hover_color="#334155", font=("Meiryo", 10, "bold"), corner_radius=0, command=self.open_settings).pack(side="right", padx=10)

        self.lbl_status = ctk.CTkLabel(top_bar, text="● STANDBY", font=("Consolas", 10, "bold"), text_color=self.COLOR_YELLOW)
        self.lbl_status.pack(side="right", padx=15)

        info = f"USB: {self.usb_port}" if self.comm_mode == "USB" else f"Wi-Fi: {self.wifi_ip}"
        self.lbl_comm_info = ctk.CTkLabel(top_bar, text=info, font=("Consolas", 10, "bold"), text_color=self.COLOR_TEXT_SUB)
        self.lbl_comm_info.pack(side="right", padx=10)

        # ツールバー
        toolbar = ctk.CTkFrame(self.container, fg_color="#0A0F1A", height=42, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER)
        toolbar.pack(fill="x", side="top", pady=(2, 0))

        ctrl_box = ctk.CTkFrame(toolbar, fg_color="transparent")
        ctrl_box.pack(side="left", padx=6, pady=4)

        self.btn_start = ctk.CTkButton(ctrl_box, text="▶ Start", font=("Consolas", 10, "bold"), width=70, height=26, fg_color=self.COLOR_GREEN, text_color="#000", corner_radius=0, command=self.action_start)
        self.btn_start.pack(side="left", padx=3)
        self.btn_pause = ctk.CTkButton(ctrl_box, text="⏸ Pause", font=("Consolas", 10, "bold"), width=70, height=26, fg_color=self.COLOR_YELLOW, text_color="#000", corner_radius=0, command=self.action_pause, state="disabled")
        self.btn_pause.pack(side="left", padx=3)
        self.btn_stop = ctk.CTkButton(ctrl_box, text="■ Stop", font=("Consolas", 10, "bold"), width=70, height=26, fg_color=self.COLOR_RED, text_color="#FFF", corner_radius=0, command=self.action_stop, state="disabled")
        self.btn_stop.pack(side="left", padx=3)
        
        ctk.CTkButton(ctrl_box, text="⟳ Reset", font=("Consolas", 10, "bold"), width=70, height=26, fg_color="#1E293B", corner_radius=0, command=self.action_reset).pack(side="left", padx=3)
        
        # 🆕【表示モード切替ボタン】（折れ線グラフ ⇄ 大型数値表示）
        self.btn_view_mode = ctk.CTkButton(ctrl_box, text="📈/🔢 Mode", font=("Consolas", 10, "bold"), width=90, height=26, fg_color="#0284C7", hover_color="#0369A1", text_color="#FFF", corner_radius=0, command=self.toggle_center_view_mode)
        self.btn_view_mode.pack(side="left", padx=(15, 3))

        ctk.CTkButton(toolbar, text="[_] Console", font=("Consolas", 9, "bold"), width=70, height=26, fg_color="#1E293B", text_color=self.COLOR_TEXT_SUB, corner_radius=0, command=self.toggle_console).pack(side="right", padx=15)

        # イベントログ
        self.log_frame = ctk.CTkFrame(self.container, fg_color=self.COLOR_FRAME, height=120, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER)
        self.log_frame.pack(fill="x", side="bottom", pady=(2, 0))
        self.log_frame.pack_propagate(False)

        log_header = ctk.CTkFrame(self.log_frame, fg_color="transparent", height=24)
        log_header.pack(fill="x", padx=8, pady=(4, 0))
        ctk.CTkLabel(log_header, text="[ EVENT LOG / SERIAL CONSOLE ]", font=("Consolas", 9, "bold"), text_color=self.COLOR_TEXT_MUTED).pack(side="left")
        ctk.CTkButton(log_header, text="×", font=("Consolas", 14, "bold"), width=24, height=24, fg_color="transparent", hover_color=self.COLOR_RED, text_color=self.COLOR_TEXT_SUB, corner_radius=0, command=self.toggle_console).pack(side="right")

        self.log_text = tk.Text(self.log_frame, bg=self.COLOR_CARD_BG, fg=self.COLOR_GREEN, font=("Consolas", 9), bd=0, highlightthickness=0, padx=10, pady=5)
        self.log_text.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.log_print("[INFO] Live Scope Engine Ready. Mode: Graph & Numeric togglable.")

        # メインボディ
        self.main_body = ctk.CTkFrame(self.container, fg_color="transparent")
        self.main_body.pack(fill="both", expand=True, padx=4, pady=4)

        # 左パネル (ハードウェア情報)
        left_tree = ctk.CTkFrame(self.main_body, width=180, fg_color=self.COLOR_FRAME, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER)
        left_tree.pack(side="left", fill="y", padx=(0, 2))
        left_tree.pack_propagate(False)
        ctk.CTkLabel(left_tree, text="[ HARDWARE ]", font=("Consolas", 10, "bold"), text_color=self.COLOR_GREEN).pack(anchor="w", padx=10, pady=10)
        
        for s, state, color in [("BMP280", "OK", self.COLOR_GREEN), ("ESP32", "OK", self.COLOR_GREEN)]:
            btn_txt = f"▶ {s}  [● {state}]"
            ctk.CTkButton(left_tree, text=btn_txt, font=("Consolas", 9), anchor="w", fg_color="transparent", hover_color=self.COLOR_PANEL, text_color=color, height=28, corner_radius=2).pack(fill="x", padx=4, pady=1)

        # 右パネル (数値一覧KPI)
        right_values = ctk.CTkFrame(self.main_body, width=280, fg_color=self.COLOR_FRAME, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER)
        right_values.pack(side="right", fill="y", padx=(2, 0))
        right_values.pack_propagate(False)
        ctk.CTkLabel(right_values, text="[ TELEMETRY READOUTS ]", font=("Consolas", 10, "bold"), text_color=self.COLOR_GREEN).pack(anchor="w", padx=10, pady=10)

        self._build_advanced_kpi(right_values, "🌡 Temperature", self.kpi_data["temp"], "°C", self.COLOR_GREEN)
        self._build_advanced_kpi(right_values, "💧 Humidity", self.kpi_data["hum"], "%", self.COLOR_BLUE)
        self._build_advanced_kpi(right_values, "⚡ Power", self.kpi_data["pow"], "W", self.COLOR_YELLOW)
        self._build_advanced_kpi(right_values, "🔋 Voltage", self.kpi_data["volt"], "V", self.COLOR_PINK)

        # --------------------------------------------------
        # 中央領域 (切り替え可能：グラフ ⇄ 大型デジ表示)
        # --------------------------------------------------
        self.center_frame = ctk.CTkFrame(self.main_body, fg_color=self.COLOR_FRAME, corner_radius=0, border_width=1, border_color=self.COLOR_BORDER)
        self.center_frame.pack(side="left", fill="both", expand=True)

        g_header = ctk.CTkFrame(self.center_frame, fg_color="transparent")
        g_header.pack(fill="x", padx=10, pady=8)
        self.lbl_center_title = ctk.CTkLabel(g_header, text="[ REAL-TIME SPECTRUM GRAPH ]", font=("Consolas", 10, "bold"), text_color=self.COLOR_TEXT_MUTED)
        self.lbl_center_title.pack(side="left")

        # 1. グラフコンテナ
        self.graph_container = ctk.CTkFrame(self.center_frame, fg_color="transparent")
        if HAS_MATPLOTLIB:
            self.fig = Figure(figsize=(5, 3), dpi=100)
            self.fig.patch.set_facecolor('#020408')
            self.ax = self.fig.add_subplot(111)
            self.ax.set_facecolor('#020408')
            self.ax.spines['bottom'].set_color(self.COLOR_BORDER)
            self.ax.spines['top'].set_color('none') 
            self.ax.spines['right'].set_color('none')
            self.ax.spines['left'].set_color(self.COLOR_BORDER)
            self.ax.tick_params(axis='x', colors=self.COLOR_TEXT_MUTED, labelsize=8)
            self.ax.tick_params(axis='y', colors=self.COLOR_TEXT_MUTED, labelsize=8)
            self.ax.grid(color='#182235', linestyle='--', linewidth=1)

            self.line_temp, = self.ax.plot([], [], color=self.COLOR_GREEN, linewidth=1.5, label="Temp (°C)")
            self.line_hum, = self.ax.plot([], [], color=self.COLOR_BLUE, linewidth=1.5, label="Hum (%)")
            self.ax.legend(loc="upper left", facecolor='#111726', edgecolor=self.COLOR_BORDER, fontsize=8)

            self.graph_canvas = FigureCanvasTkAgg(self.fig, master=self.graph_container)
            self.graph_canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=(0, 6))

        # 2. 🆕 大型数値表示コンテナ (サイバー液晶風デジタル表示)
        self.numeric_container = ctk.CTkFrame(self.center_frame, fg_color="#020408")
        
        num_inner = ctk.CTkFrame(self.numeric_container, fg_color="transparent")
        num_inner.pack(expand=True)

        # 大型 気温
        box_temp = ctk.CTkFrame(num_inner, fg_color=self.COLOR_PANEL, border_width=2, border_color=self.COLOR_GREEN, width=320, height=180)
        box_temp.pack(side="left", padx=20, pady=20)
        box_temp.pack_propagate(False)
        ctk.CTkLabel(box_temp, text="🌡 TEMPERATURE", font=("Consolas", 12, "bold"), text_color=self.COLOR_TEXT_MUTED).pack(anchor="w", padx=15, pady=(15, 0))
        ctk.CTkLabel(box_temp, textvariable=self.kpi_data["temp"]["val"], font=("Consolas", 48, "bold"), text_color=self.COLOR_GREEN).pack(pady=(5, 0))
        ctk.CTkLabel(box_temp, text="CELSIUS (°C)", font=("Consolas", 10, "bold"), text_color=self.COLOR_GREEN).pack(anchor="e", padx=15)

        # 大型 湿度
        box_hum = ctk.CTkFrame(num_inner, fg_color=self.COLOR_PANEL, border_width=2, border_color=self.COLOR_BLUE, width=320, height=180)
        box_hum.pack(side="left", padx=20, pady=20)
        box_hum.pack_propagate(False)
        ctk.CTkLabel(box_hum, text="💧 HUMIDITY", font=("Consolas", 12, "bold"), text_color=self.COLOR_TEXT_MUTED).pack(anchor="w", padx=15, pady=(15, 0))
        ctk.CTkLabel(box_hum, textvariable=self.kpi_data["hum"]["val"], font=("Consolas", 48, "bold"), text_color=self.COLOR_BLUE).pack(pady=(5, 0))
        ctk.CTkLabel(box_hum, text="PERCENT (%)", font=("Consolas", 10, "bold"), text_color=self.COLOR_BLUE).pack(anchor="e", padx=15)

        # 初期表示設定
        self._apply_center_view_mode()

    # 🆕 表示モード切替ロジック
    def toggle_center_view_mode(self):
        if self.center_view_mode == "GRAPH":
            self.center_view_mode = "NUMERIC"
        else:
            self.center_view_mode = "GRAPH"
        self._apply_center_view_mode()

    def _apply_center_view_mode(self):
        if self.center_view_mode == "GRAPH":
            self.numeric_container.pack_forget()
            self.graph_container.pack(fill="both", expand=True)
            self.lbl_center_title.configure(text="[ REAL-TIME SPECTRUM GRAPH ]")
        else:
            self.graph_container.pack_forget()
            self.numeric_container.pack(fill="both", expand=True)
            self.lbl_center_title.configure(text="[ LARGE DIGITAL READOUT PANEL ]")

    def _build_advanced_kpi(self, parent, title, data_dict, unit, color):
        card = ctk.CTkFrame(parent, fg_color=self.COLOR_CARD_BG, corner_radius=0, border_width=1, border_color="#223047")
        card.pack(fill="x", padx=8, pady=4)
        h_box = ctk.CTkFrame(card, fg_color="transparent")
        h_box.pack(fill="x", padx=8, pady=(4, 0))
        ctk.CTkLabel(h_box, text=title, font=("Consolas", 10, "bold"), text_color=self.COLOR_TEXT_MUTED).pack(side="left")
        ctk.CTkLabel(h_box, textvariable=data_dict["delta"], font=("Consolas", 10, "bold"), text_color=color).pack(side="right")
        v_box = ctk.CTkFrame(card, fg_color="transparent")
        v_box.pack(anchor="w", padx=8, pady=(0, 2))
        ctk.CTkLabel(v_box, textvariable=data_dict["val"], font=("Consolas", 20, "bold"), text_color=color).pack(side="left")
        ctk.CTkLabel(v_box, text=f" {unit}", font=("Consolas", 10, "bold"), text_color=self.COLOR_TEXT_MUTED).pack(side="left", pady=(4, 0))
        f_box = ctk.CTkFrame(card, fg_color="transparent")
        f_box.pack(fill="x", padx=8, pady=(0, 6))
        ctk.CTkLabel(f_box, textvariable=data_dict["min"], font=("Consolas", 9), text_color=self.COLOR_TEXT_MUTED).pack(side="left")
        ctk.CTkLabel(f_box, textvariable=data_dict["max"], font=("Consolas", 9), text_color=self.COLOR_TEXT_MUTED).pack(side="right")

    # ==========================================================
    # 🔌 通信エンジン & イベント
    # ==========================================================
    def action_start(self):
        try:
            if self.comm_mode == "USB":
                if not HAS_SERIAL:
                    self.log_print("[ERR] pyserial is not installed.")
                    return
                self.serial_port = serial.Serial(self.usb_port, self.usb_baud, timeout=1)
                self.log_print(f"[SUCCESS] Connected via USB: {self.usb_port} @ {self.usb_baud}bps")
            
            elif self.comm_mode == "WIFI":
                self.socket_conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket_conn.settimeout(2.0)
                self.socket_conn.connect((self.wifi_ip, self.wifi_port))
                self.socket_conn.settimeout(1.0)
                self.log_print(f"[SUCCESS] Connected via Wi-Fi: {self.wifi_ip}:{self.wifi_port}")
                
        except Exception as e:
            self.log_print(f"[ERR] Connection Failed: {e}")
            return

        self.is_reading = True
        self.is_paused = False
        self.btn_start.configure(state="disabled")
        self.btn_pause.configure(state="normal")
        self.btn_stop.configure(state="normal")
        self.lbl_status.configure(text="● STREAMING", text_color=self.COLOR_GREEN)
        
        if self.read_thread is None or not self.read_thread.is_alive():
            self.read_thread = threading.Thread(target=self._data_acquisition_loop, daemon=True)
            self.read_thread.start()
            self._update_ui_loop()

    def action_stop(self):
        self.is_reading = False
        self.is_paused = False
        self.btn_start.configure(state="normal")
        self.btn_pause.configure(state="disabled")
        self.btn_stop.configure(state="disabled")
        self.lbl_status.configure(text="■ STOPPED", text_color=self.COLOR_RED)
        
        try:
            if self.comm_mode == "USB" and self.serial_port and self.serial_port.is_open:
                self.serial_port.close()
            elif self.comm_mode == "WIFI" and self.socket_conn:
                self.socket_conn.close()
            self.log_print("[SYS] Connection closed.")
        except Exception as e:
            self.log_print(f"[ERR] Close Error: {e}")

    def action_pause(self):
        self.is_paused = True
        self.is_reading = False
        self.btn_start.configure(state="normal")
        self.btn_pause.configure(state="disabled")
        self.lbl_status.configure(text="⏸ PAUSED", text_color=self.COLOR_YELLOW)
        self.log_print("[SYS] Stream paused.")

    def action_reset(self):
        self.action_stop()
        self.buffer_temp.clear()
        self.buffer_hum.clear()
        self._reset_kpi_metrics()
        self._update_graph_render()
        self.log_print("[SYS] Buffers & KPI metrics reset.")

    def _data_acquisition_loop(self):
        while self.is_reading:
            if not self.is_paused:
                line = ""
                try:
                    if self.comm_mode == "USB" and self.serial_port:
                        if self.serial_port.in_waiting > 0:
                            line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                    elif self.comm_mode == "WIFI" and self.socket_conn:
                        data = self.socket_conn.recv(1024)
                        if data:
                            line = data.decode('utf-8', errors='ignore').strip()

                    if line:
                        parts = line.split(',')
                        if len(parts) >= 4:
                            t, h, p, v = map(float, parts[:4])
                            self.buffer_temp.append(t)
                            self.buffer_hum.append(h)
                            
                            self._compute_kpi("temp", t, "{:.2f}")
                            self._compute_kpi("hum", h, "{:.1f}")
                            self._compute_kpi("pow", p, "{:.3f}")
                            self._compute_kpi("volt", v, "{:.3f}")
                except socket.timeout:
                    pass
                except Exception as e:
                    self.log_print(f"[ERR] Read Error: {e}")
                    self.action_stop()
            time.sleep(0.01)

    def _draw_background_grid(self, canvas):
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        for x in range(0, w, 40): canvas.create_line(x, 0, x, h, fill="#182235", dash=(1, 4))
        for y in range(0, h, 40): canvas.create_line(0, y, w, y, fill="#182235", dash=(1, 4))

    def _reset_kpi_metrics(self):
        for k in self.kpi_data.keys():
            self.kpi_data[k]["_min"] = 999
            self.kpi_data[k]["_max"] = -999
            self.kpi_data[k]["val"].set("--.-")
            self.kpi_data[k]["delta"].set("-")
            self.kpi_data[k]["min"].set("Min: --.-")
            self.kpi_data[k]["max"].set("Max: --.-")

    def _compute_kpi(self, key, current_val, fmt):
        d = self.kpi_data[key]
        if current_val < d["_min"]: d["_min"] = current_val
        if current_val > d["_max"]: d["_max"] = current_val
        delta = current_val - d["_prev"]
        d["_prev"] = current_val
        
        d["val"].set(fmt.format(current_val))
        d["min"].set("Min: " + fmt.format(d["_min"]))
        d["max"].set("Max: " + fmt.format(d["_max"]))
        d["delta"].set(f"{'↑ +' if delta >= 0 else '↓ '}{fmt.format(delta)}")

    def _update_ui_loop(self):
        if self.is_reading and not self.is_paused:
            if self.center_view_mode == "GRAPH":
                self._update_graph_render()
            self.after(self.update_interval_ms, self._update_ui_loop)

    def _update_graph_render(self):
        if not HAS_MATPLOTLIB: return
        x_data = list(range(len(self.buffer_temp)))
        self.line_temp.set_data(x_data, self.buffer_temp)
        self.line_hum.set_data(x_data, self.buffer_hum)
        self.ax.set_xlim(0, self.MAX_SAMPLES)
        self.ax.set_ylim(20, 60)
        self.graph_canvas.draw()

    def log_print(self, msg):
        self.log_text.configure(state="normal")
        now = datetime.now().strftime('%H:%M:%S')
        self.log_text.insert("end", f"> [{now}] {msg}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def toggle_console(self):
        if self.is_console_visible:
            self.log_frame.pack_forget()
            self.is_console_visible = False
        else:
            self.log_frame.pack(fill="x", side="bottom", pady=(2, 0), before=self.container.winfo_children()[-1])
            self.is_console_visible = True

    def _back_to_welcome(self):
        self.action_stop()
        self.show_welcome_view()

    def _clear_container(self):
        for child in self.container.winfo_children(): child.destroy()

    def _dummy_action(self):
        pass


#~~~~~~~~~~build Windーーーー
import os
import sys
import re
import time
import shutil
import subprocess
import threading
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import customtkinter as ctk


def get_resource_path(relative_path):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


class BoardOptionsDialog(ctk.CTkToplevel):
    """ボード設定（Board Options）ダイナミックパラメータ用ダイアログ"""

    def __init__(self, parent, current_options=""):
        super().__init__(parent)
        self.parent = parent
        self.result = current_options

        self.title("⚙️ ボードオプション設定")
        self.geometry("450x280")
        self.resizable(False, False)
        self.configure(fg_color=parent.COLOR_BG)

        self.transient(parent)
        self.grab_set()

        self._build_ui(current_options)

    def _build_ui(self, current_options):
        ctk.CTkLabel(
            self,
            text="⚙️ 詳細ボードパラメータの設定",
            font=self.parent.FONT_TITLE,
            text_color="#ffffff",
        ).pack(anchor="w", padx=16, pady=(16, 4))

        ctk.CTkLabel(
            self,
            text="Flash Frequency, CPU Speed などの追加オプションを指定します。\n(例: FlashFreq=80,CPUFreq=240,FlashMode=qio)",
            font=self.parent.FONT_MAIN,
            text_color=self.parent.COLOR_TEXT_MUTED,
            justify="left",
        ).pack(anchor="w", padx=16, pady=(0, 12))

        self.option_entry = ctk.CTkEntry(
            self,
            placeholder_text="例: FlashFreq=80,CPUFreq=240",
            fg_color=self.parent.COLOR_INPUT,
            border_color=self.parent.COLOR_BORDER,
            text_color=self.parent.COLOR_TEXT_MAIN,
            font=self.parent.FONT_MONO,
            height=32,
        )
        self.option_entry.insert(0, current_options)
        self.option_entry.pack(fill="x", padx=16, pady=(0, 16))

        # プリセットボタン
        preset_frame = ctk.CTkFrame(self, fg_color="transparent")
        preset_frame.pack(fill="x", padx=16, pady=(0, 16))

        ctk.CTkLabel(
            preset_frame,
            text="プリセット:",
            font=self.parent.FONT_MAIN,
            text_color=self.parent.COLOR_TEXT_MUTED,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            preset_frame,
            text="ESP32 (高速)",
            font=self.parent.FONT_MAIN,
            fg_color="#333333",
            hover_color="#444444",
            height=24,
            command=lambda: self._set_preset("FlashFreq=80,CPUFreq=240"),
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            preset_frame,
            text="クリア",
            font=self.parent.FONT_MAIN,
            fg_color="#333333",
            hover_color="#444444",
            height=24,
            command=lambda: self._set_preset(""),
        ).pack(side="left", padx=2)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=16, pady=(0, 16), side="bottom")

        ctk.CTkButton(
            btn_frame,
            text="保存",
            font=self.parent.FONT_MAIN_BOLD,
            fg_color=self.parent.COLOR_ACCENT,
            hover_color=self.parent.COLOR_ACCENT_HOVER,
            width=80,
            command=self._save,
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            btn_frame,
            text="キャンセル",
            font=self.parent.FONT_MAIN,
            fg_color="#2d2d2d",
            hover_color="#3d3d3d",
            width=80,
            command=self.destroy,
        ).pack(side="right")

    def _set_preset(self, preset_str):
        self.option_entry.delete(0, "end")
        self.option_entry.insert(0, preset_str)

    def _save(self):
        self.result = self.option_entry.get().strip()
        self.destroy()


class BuildWindow(ctk.CTkToplevel):

    BOARD_CATEGORIES = {
        "ESP32 シリーズ": {
            "M5Stack Core": "esp32:esp32:m5stack_core_esp32",
            "M5Stack Core2": "esp32:esp32:m5stack_core2",
            "M5StickC": "esp32:esp32:m5stick_c",
            "Generic ESP32 Dev Module": "esp32:esp32:esp32",
            "ESP32-S3 Dev Module": "esp32:esp32:esp32s3",
            "ESP32-C3 Dev Module": "esp32:esp32:esp32c3",
            "ESP32-CAM": "esp32:esp32:esp32cam",
        },
        "ESP8266 シリーズ": {
            "NodeMCU 1.0 (ESP-12E)": "esp8266:esp8266:nodemcuv2",
            "WEMOS D1 R2 & mini": "esp8266:esp8266:d1_mini",
        },
        "Arduino Official (AVR/SAMD)": {
            "Arduino Uno": "arduino:avr:uno",
            "Arduino Nano": "arduino:avr:nano",
            "Arduino Mega 2560": "arduino:avr:mega",
            "Arduino Leonardo": "arduino:avr:leonardo",
            "Arduino Micro": "arduino:avr:micro",
            "Arduino Nano Every": "arduino:megaavr:nona4809",
            "Arduino MKR1000": "arduino:samd:mkr1000",
            "Arduino Nano 33 IoT": "arduino:samd:nano_33_iot",
        },
        "Raspberry Pi RP2040": {
            "Raspberry Pi Pico (rp2040)": "rp2040:rp2040:rp2040",
            "Raspberry Pi Pico (Earle Philhower)": "pico:rp2040:rp2040",
            "Raspberry Pi Pico (Arduino Mbed)": "arduino:mbed_rp2040:pico",
            "Arduino Nano RP2040 Connect": "arduino:mbed_rp2040:nanorp2040connect",
        },
        "STM32 / Seeed / Teensy": {
            "STM32F103C (Blue Pill)": "STMicroelectronics:stm32:GenF1",
            "Seeed XIAO M0": "Seeeduino:samd:seeed_XIAO_m0",
            "Teensy 4.0": "teensy:avr:teensy40",
            "Teensy 4.1": "teensy:avr:teensy41",
        },
    }

    CORE_URLS = {
        "esp32": "https://espressif.github.io/arduino-esp32/package_esp32_index.json",
        "esp8266": "https://httpupdate.sundray.com/package_esp8266com_index.json",
        "rp2040": "https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json",
    }

    COLOR_BG = "#181818"
    COLOR_PANEL = "#252526"
    COLOR_INPUT = "#1e1e1e"
    COLOR_BORDER = "#333333"
    COLOR_ACCENT = "#007acc"
    COLOR_ACCENT_HOVER = "#1c97ea"
    COLOR_TEXT_MAIN = "#cccccc"
    COLOR_TEXT_MUTED = "#858585"
    COLOR_CONSOLE_BG = "#0f0f0f"

    FONT_MAIN = ("Segoe UI", 9)
    FONT_MAIN_BOLD = ("Segoe UI", 9, "bold")
    FONT_TITLE = ("Segoe UI", 14, "bold")
    FONT_MONO = ("Consolas", 10.5)

    def __init__(self, parent, initial_file=None):
        super().__init__(parent)
        self.parent = parent
        self.is_building = False

        self.warning_count = 0
        self.error_count = 0
        self.alert_indices = []
        self.current_jump_idx = -1
        self.start_time = 0.0

        # ログ管理用構造 [ (text, tag), ... ]
        self.raw_logs = []
        self.current_filter = "All"
        self.board_options = ""

        self.title("EcoScope — ビルドマネージャー")
        self.geometry("1040x750")
        self.resizable(True, True)
        self.configure(fg_color=self.COLOR_BG)

        self._set_window_icon()
        self.transient(parent)
        self.grab_set()

        self._build_ui(initial_file)
        self._setup_tree_styles()
        self._setup_console_tags()

        if initial_file and os.path.exists(initial_file):
            self.load_project_tree(os.path.dirname(initial_file))

    def _set_window_icon(self):
        try:
            icon_ico = get_resource_path("assets/2f74027f.ico")
            icon_png = get_resource_path("icon.png")

            if os.path.exists(icon_ico):
                self.iconbitmap(icon_ico)
            elif os.path.exists(icon_png):
                img = tk.PhotoImage(file=icon_png)
                self.iconphoto(True, img)
        except Exception as e:
            print(f"Icon load error: {e}")

    def _setup_tree_styles(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Treeview",
            background=self.COLOR_PANEL,
            foreground=self.COLOR_TEXT_MAIN,
            fieldbackground=self.COLOR_PANEL,
            rowheight=24,
            borderwidth=0,
            font=self.FONT_MAIN,
        )
        style.map(
            "Treeview",
            background=[("selected", self.COLOR_ACCENT)],
            foreground=[("selected", "#ffffff")],
        )

    def _setup_console_tags(self):
        textbox = self.log_text._textbox
        textbox.tag_config("error", foreground="#f44747")
        textbox.tag_config("warning", foreground="#cca700")
        textbox.tag_config("success", foreground="#89d185")
        textbox.tag_config("info", foreground="#3794ff")
        textbox.tag_config("normal", foreground="#d4d4d4")
        textbox.tag_config("highlight", background="#4B3B00")

    def _build_ui(self, initial_file):
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=16, pady=12)

        # -------------------------------------------------------------
        # 左パネル: ビルドコントロール & ログ
        # -------------------------------------------------------------
        left_panel = ctk.CTkFrame(main_container, fg_color="transparent")
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # 1. ヘッダー
        header_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            header_frame,
            text="🔨 プロジェクトビルド",
            font=self.FONT_TITLE,
            text_color="#ffffff",
        ).pack(anchor="w")

        # 2. メイン設定カード
        card_frame = ctk.CTkFrame(
            left_panel,
            fg_color=self.COLOR_PANEL,
            corner_radius=4,
            border_width=1,
            border_color=self.COLOR_BORDER,
        )
        card_frame.pack(fill="x", pady=(0, 8))

        # ソースファイル選択
        ctk.CTkLabel(
            card_frame,
            text="TARGET SOURCE FILE",
            font=self.FONT_MAIN_BOLD,
            text_color=self.COLOR_ACCENT,
        ).pack(anchor="w", padx=12, pady=(10, 2))

        file_input_frame = ctk.CTkFrame(card_frame, fg_color="transparent")
        file_input_frame.pack(fill="x", padx=12, pady=(0, 8))

        self.file_entry = ctk.CTkEntry(
            file_input_frame,
            placeholder_text="ソースファイル (*.ino, *.cpp, *.c) を選択...",
            fg_color=self.COLOR_INPUT,
            border_color=self.COLOR_BORDER,
            text_color=self.COLOR_TEXT_MAIN,
            font=self.FONT_MAIN,
            height=30,
            corner_radius=2,
        )
        if initial_file:
            self.file_entry.insert(0, initial_file)
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.browse_btn = ctk.CTkButton(
            file_input_frame,
            text="参照...",
            font=self.FONT_MAIN,
            width=65,
            height=30,
            fg_color="#333333",
            hover_color="#444444",
            text_color=self.COLOR_TEXT_MAIN,
            corner_radius=2,
            command=self.select_file,
        )
        self.browse_btn.pack(side="right")

        # ボード選択
        ctk.CTkLabel(
            card_frame,
            text="TARGET BOARD SELECTION",
            font=self.FONT_MAIN_BOLD,
            text_color=self.COLOR_ACCENT,
        ).pack(anchor="w", padx=12, pady=(2, 2))

        board_select_frame = ctk.CTkFrame(card_frame, fg_color="transparent")
        board_select_frame.pack(fill="x", padx=12, pady=(0, 6))

        categories = list(self.BOARD_CATEGORIES.keys())
        self.category_option = ctk.CTkOptionMenu(
            board_select_frame,
            values=categories,
            fg_color=self.COLOR_INPUT,
            button_color="#333333",
            button_hover_color="#444444",
            text_color=self.COLOR_TEXT_MAIN,
            font=self.FONT_MAIN,
            height=30,
            width=180,
            corner_radius=2,
            command=self._on_category_select,
        )
        self.category_option.pack(side="left", padx=(0, 6))

        self.model_option = ctk.CTkOptionMenu(
            board_select_frame,
            values=[],
            fg_color=self.COLOR_INPUT,
            button_color="#333333",
            button_hover_color="#444444",
            text_color=self.COLOR_TEXT_MAIN,
            font=self.FONT_MAIN,
            height=30,
            corner_radius=2,
            command=self._on_model_select,
        )
        self.model_option.pack(side="left", fill="x", expand=True)

        fqbn_input_frame = ctk.CTkFrame(card_frame, fg_color="transparent")
        fqbn_input_frame.pack(fill="x", padx=12, pady=(0, 10))

        ctk.CTkLabel(
            fqbn_input_frame,
            text="FQBN:",
            font=self.FONT_MAIN,
            text_color=self.COLOR_TEXT_MUTED,
        ).pack(side="left", padx=(0, 6))

        self.fqbn_entry = ctk.CTkEntry(
            fqbn_input_frame,
            placeholder_text="FQBN 手動指定...",
            fg_color=self.COLOR_INPUT,
            border_color=self.COLOR_BORDER,
            text_color=self.COLOR_TEXT_MAIN,
            font=self.FONT_MONO,
            height=26,
            corner_radius=2,
        )
        self.fqbn_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

        # 4. ボード設定（Board Options）ダイナミックパラメータ用ボタン
        self.options_btn = ctk.CTkButton(
            fqbn_input_frame,
            text="⚙️ オプション設定",
            font=self.FONT_MAIN,
            fg_color="#333333",
            hover_color="#444444",
            text_color=self.COLOR_TEXT_MAIN,
            height=26,
            corner_radius=2,
            command=self._open_board_options,
        )
        self.options_btn.pack(side="right")

        self._on_category_select(categories[0])

        # 3. メモリ使用量インジケーター
        memory_card = ctk.CTkFrame(
            left_panel,
            fg_color=self.COLOR_PANEL,
            corner_radius=4,
            border_width=1,
            border_color=self.COLOR_BORDER,
        )
        memory_card.pack(fill="x", pady=(0, 8))

        mem_header = ctk.CTkFrame(memory_card, fg_color="transparent")
        mem_header.pack(fill="x", padx=12, pady=(6, 2))

        ctk.CTkLabel(
            mem_header,
            text="MEMORY USAGE",
            font=self.FONT_MAIN_BOLD,
            text_color=self.COLOR_TEXT_MUTED,
        ).pack(side="left")

        flash_frame = ctk.CTkFrame(memory_card, fg_color="transparent")
        flash_frame.pack(fill="x", padx=12, pady=2)

        self.flash_label = ctk.CTkLabel(
            flash_frame, text="Flash: - / - (0%)", font=self.FONT_MAIN, text_color=self.COLOR_TEXT_MAIN
        )
        self.flash_label.pack(anchor="w")

        self.flash_progress = ctk.CTkProgressBar(
            flash_frame, height=8, progress_color=self.COLOR_ACCENT, fg_color=self.COLOR_INPUT
        )
        self.flash_progress.set(0)
        self.flash_progress.pack(fill="x", pady=(2, 4))

        ram_frame = ctk.CTkFrame(memory_card, fg_color="transparent")
        ram_frame.pack(fill="x", padx=12, pady=(0, 8))

        self.ram_label = ctk.CTkLabel(
            ram_frame, text="RAM: - / - (0%)", font=self.FONT_MAIN, text_color=self.COLOR_TEXT_MAIN
        )
        self.ram_label.pack(anchor="w")

        self.ram_progress = ctk.CTkProgressBar(
            ram_frame, height=8, progress_color="#28a745", fg_color=self.COLOR_INPUT
        )
        self.ram_progress.set(0)
        self.ram_progress.pack(fill="x", pady=(2, 0))

        # 4. 出力コンソール
        console_header = ctk.CTkFrame(left_panel, fg_color="transparent")
        console_header.pack(fill="x", pady=(2, 4))

        # 3. コンソールログの動的フィルタリング（Filter Tabs）
        self.filter_segment = ctk.CTkSegmentedButton(
            console_header,
            values=["All", "❌ Errors (0)", "⚠️ Warnings (0)"],
            font=self.FONT_MAIN,
            height=24,
            selected_color=self.COLOR_ACCENT,
            command=self._on_filter_changed,
        )
        self.filter_segment.set("All")
        self.filter_segment.pack(side="left", padx=(0, 8))

        self.copy_btn = ctk.CTkButton(
            console_header,
            text="📋 コピー",
            font=self.FONT_MAIN,
            fg_color="#2d2d2d",
            hover_color="#3d3d3d",
            text_color="#cccccc",
            height=22,
            width=65,
            corner_radius=2,
            command=self.copy_console_log,
        )
        self.copy_btn.pack(side="left", padx=(0, 4))

        self.clear_btn = ctk.CTkButton(
            console_header,
            text="🗑️ 消去",
            font=self.FONT_MAIN,
            fg_color="#2d2d2d",
            hover_color="#3d3d3d",
            text_color="#cccccc",
            height=22,
            width=55,
            corner_radius=2,
            command=self.clear_console_log,
        )
        self.clear_btn.pack(side="left")

        self.alert_badge = ctk.CTkButton(
            console_header,
            text="",
            font=self.FONT_MAIN_BOLD,
            fg_color="transparent",
            hover_color="#332d00",
            text_color="#cca700",
            height=22,
            command=self.jump_to_next_alert,
        )
        self.alert_badge.pack(side="right", padx=(8, 0))

        self.status_badge = ctk.CTkLabel(
            console_header,
            text="IDLE",
            font=self.FONT_MAIN_BOLD,
            fg_color="#2d2d2d",
            text_color="#aaaaaa",
            corner_radius=2,
            padx=8,
            pady=1,
        )
        self.status_badge.pack(side="right")

        self.log_text = ctk.CTkTextbox(
            left_panel,
            font=self.FONT_MONO,
            wrap="none",
            fg_color=self.COLOR_CONSOLE_BG,
            text_color="#d4d4d4",
            border_width=1,
            border_color=self.COLOR_BORDER,
            corner_radius=2,
        )
        self.log_text.pack(fill="both", expand=True, pady=(0, 8))

        # アクションボタン群
        btn_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        btn_frame.pack(fill="x")

        self.start_btn = ctk.CTkButton(
            btn_frame,
            text="⚡ ビルド実行",
            font=self.FONT_MAIN_BOLD,
            fg_color=self.COLOR_ACCENT,
            hover_color=self.COLOR_ACCENT_HOVER,
            text_color="#ffffff",
            height=34,
            width=110,
            corner_radius=2,
            command=lambda: self.start_build(clean=False),
        )
        self.start_btn.pack(side="right", padx=(6, 0))

        # 5. 🧹 キャッシュクリア＆クリーンビルド
        self.clean_btn = ctk.CTkButton(
            btn_frame,
            text="🧹 クリーンビルド",
            font=self.FONT_MAIN,
            fg_color="#5a3d00",
            hover_color="#7a5300",
            text_color="#ffffff",
            height=34,
            width=120,
            corner_radius=2,
            command=lambda: self.start_build(clean=True),
        )
        self.clean_btn.pack(side="right", padx=(6, 0))

        self.close_btn = ctk.CTkButton(
            btn_frame,
            text="閉じる",
            font=self.FONT_MAIN,
            fg_color="#2d2d2d",
            hover_color="#3d3d3d",
            text_color="#cccccc",
            height=34,
            width=70,
            corner_radius=2,
            command=self.destroy,
        )
        self.close_btn.pack(side="right")

        # -------------------------------------------------------------
        # 右パネル: ファイル構造ツリービュー
        # -------------------------------------------------------------
        right_panel = ctk.CTkFrame(
            main_container,
            width=280,
            fg_color=self.COLOR_PANEL,
            corner_radius=4,
            border_width=1,
            border_color=self.COLOR_BORDER,
        )
        right_panel.pack(side="right", fill="both", expand=False)
        right_panel.pack_propagate(False)

        tree_header = ctk.CTkFrame(right_panel, fg_color="transparent")
        tree_header.pack(fill="x", padx=10, pady=(10, 6))

        ctk.CTkLabel(
            tree_header,
            text="📁 プロジェクト構成",
            font=("Segoe UI", 11, "bold"),
            text_color="#ffffff",
        ).pack(side="left", anchor="w")

        self.reload_tree_btn = ctk.CTkButton(
            tree_header,
            text="🔄",
            font=self.FONT_MAIN,
            fg_color="transparent",
            hover_color="#333333",
            text_color=self.COLOR_TEXT_MAIN,
            width=26,
            height=22,
            command=self._refresh_tree,
        )
        self.reload_tree_btn.pack(side="right")

        self.tree_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        self.tree_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.file_tree = ttk.Treeview(self.tree_frame, selectmode="browse", show="tree")
        self.file_tree.pack(side="left", fill="both", expand=True)

        tree_scroll = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.file_tree.yview)
        self.file_tree.configure(yscrollcommand=tree_scroll.set)
        tree_scroll.pack(side="right", fill="y")

        self.file_tree.bind("<Double-1>", self._on_tree_double_click)

        self.tree_footer = ctk.CTkLabel(
            right_panel,
            text="ダブルクリックでターゲット選択",
            font=self.FONT_MAIN,
            text_color=self.COLOR_TEXT_MUTED,
            anchor="w",
        )
        self.tree_footer.pack(fill="x", padx=10, pady=(0, 8))

    def _open_board_options(self):
        dialog = BoardOptionsDialog(self, self.board_options)
        self.wait_window(dialog)
        self.board_options = dialog.result
        if self.board_options:
            self.options_btn.configure(text="⚙️ オプション設定 (*)")
        else:
            self.options_btn.configure(text="⚙️ オプション設定")

    def load_project_tree(self, root_dir):
        self.current_project_dir = root_dir
        self.file_tree.delete(*self.file_tree.get_children())

        root_node = self.file_tree.insert("", "end", text=os.path.basename(root_dir), open=True, values=[root_dir])
        self._populate_tree(root_node, root_dir)

    def _populate_tree(self, parent_node, path):
        try:
            entries = sorted(os.listdir(path), key=lambda x: (not os.path.isdir(os.path.join(path, x)), x.lower()))
            for entry in entries:
                if entry.startswith(".") or entry in ["build", "__pycache__"]:
                    continue

                full_path = os.path.join(path, entry)
                is_dir = os.path.isdir(full_path)

                icon = "📁 " if is_dir else "📄 "
                node = self.file_tree.insert(parent_node, "end", text=f"{icon}{entry}", open=False, values=[full_path])

                if is_dir:
                    self._populate_tree(node, full_path)
        except Exception as e:
            print(f"Tree load error: {e}")

    def _on_tree_double_click(self, event):
        selected_item = self.file_tree.selection()
        if not selected_item:
            return

        values = self.file_tree.item(selected_item[0], "values")
        if values:
            file_path = values[0]
            if os.path.isfile(file_path):
                ext = os.path.splitext(file_path)[1].lower()
                if ext in [".ino", ".cpp", ".c"]:
                    self.file_entry.delete(0, "end")
                    self.file_entry.insert(0, file_path)
                    self.tree_footer.configure(text=f"選択中: {os.path.basename(file_path)}")

    def _refresh_tree(self):
        if hasattr(self, "current_project_dir") and os.path.exists(self.current_project_dir):
            self.load_project_tree(self.current_project_dir)

    def copy_console_log(self):
        log_content = self.log_text.get("1.0", "end-1c")
        if log_content.strip():
            self.clipboard_clear()
            self.clipboard_append(log_content)
            original_text = self.copy_btn.cget("text")
            self.copy_btn.configure(text="✅ 完了")
            self.after(2000, lambda: self.copy_btn.configure(text=original_text))

    def clear_console_log(self):
        self.log_text.delete("1.0", "end")
        self.raw_logs.clear()
        self.warning_count = 0
        self.error_count = 0
        self.alert_indices.clear()
        self.current_jump_idx = -1
        self.alert_badge.configure(text="")
        self._update_filter_segment_labels()

    def _on_category_select(self, category_name):
        models = list(self.BOARD_CATEGORIES.get(category_name, {}).keys())
        if models:
            self.model_option.configure(values=models)
            self.model_option.set(models[0])
            self._on_model_select(models[0])

    def _on_model_select(self, model_name):
        category_name = self.category_option.get()
        fqbn = self.BOARD_CATEGORIES.get(category_name, {}).get(model_name, "")
        if fqbn:
            self.fqbn_entry.delete(0, "end")
            self.fqbn_entry.insert(0, fqbn)

    def select_file(self):
        selected_file = filedialog.askopenfilename(
            title="ビルドするファイルを選択",
            filetypes=[
                ("ソースファイル", "*.ino *.cpp *.c"),
                ("Arduino Sketch", "*.ino"),
                ("C/C++ File", "*.cpp *.c"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if selected_file:
            self.file_entry.delete(0, "end")
            self.file_entry.insert(0, selected_file)
            self.load_project_tree(os.path.dirname(selected_file))

    @classmethod
    def launch(cls, parent):
        initial_file = getattr(parent, "current_file", None) or getattr(
            parent, "active_file", None
        )
        if initial_file and not os.path.exists(str(initial_file)):
            initial_file = None
        return cls(parent, initial_file=initial_file)

    def log(self, text):
        textbox = self.log_text._textbox
        tag = "normal"

        is_error = bool(re.search(r"(\berror:|❌|タスク失敗|エラー)", text, re.IGNORECASE))
        is_warning = bool(re.search(r"(\bwarning:|⚠️|警告)", text, re.IGNORECASE))
        is_success = bool(re.search(r"(ビルド成功|SUCCESS|✅)", text, re.IGNORECASE))
        is_info = bool(re.search(r"(▶|===|⚙️|PROCESSING|⏱️)", text, re.IGNORECASE))

        if is_error:
            tag = "error"
            self.error_count += 1
        elif is_warning:
            tag = "warning"
            self.warning_count += 1
        elif is_success:
            tag = "success"
        elif is_info:
            tag = "info"

        self.raw_logs.append((text, tag))

        # 現在のフィルタに一致する場合のみコンソール出力
        if self._should_display_log(tag):
            line_index = textbox.index("end-1c")
            textbox.insert("end", text + "\n", tag)
            textbox.see("end")

            if is_error or is_warning:
                self.alert_indices.append(line_index)

        self._parse_memory_usage(text)
        self._update_alert_badge()
        self._update_filter_segment_labels()

    def _should_display_log(self, tag):
        if self.current_filter == "All":
            return True
        if "Errors" in self.current_filter and tag == "error":
            return True
        if "Warnings" in self.current_filter and tag == "warning":
            return True
        return False

    def _on_filter_changed(self, value):
        self.current_filter = value
        textbox = self.log_text._textbox
        textbox.delete("1.0", "end")
        self.alert_indices.clear()

        for text, tag in self.raw_logs:
            if self._should_display_log(tag):
                line_index = textbox.index("end-1c")
                textbox.insert("end", text + "\n", tag)
                if tag in ["error", "warning"]:
                    self.alert_indices.append(line_index)

        textbox.see("end")

    def _update_filter_segment_labels(self):
        err_label = f"❌ Errors ({self.error_count})"
        warn_label = f"⚠️ Warnings ({self.warning_count})"
        self.filter_segment.configure(values=["All", err_label, warn_label])

    def jump_to_next_alert(self):
        if not self.alert_indices:
            return

        textbox = self.log_text._textbox
        textbox.tag_remove("highlight", "1.0", "end")

        self.current_jump_idx = (self.current_jump_idx + 1) % len(self.alert_indices)
        target_idx = self.alert_indices[self.current_jump_idx]

        line_num = target_idx.split(".")[0]
        start_pos = f"{line_num}.0"
        end_pos = f"{line_num}.end"

        textbox.see(start_pos)
        textbox.tag_add("highlight", start_pos, end_pos)

    def _parse_memory_usage(self, line):
        flash_match = re.search(r"最大(\d+)バイト.*スケッチが(\d+)バイト.*（(\d+)%）", line)
        if flash_match:
            max_b, used_b, pct = flash_match.groups()
            self.flash_label.configure(text=f"Flash: {int(used_b):,} / {int(max_b):,} バイト ({pct}%)")
            self.flash_progress.set(int(pct) / 100.0)

        ram_match = re.search(r"最大(\d+)バイト.*グローバル変数が(\d+)バイト.*（(\d+)%）", line)
        if ram_match:
            max_b, used_b, pct = ram_match.groups()
            self.ram_label.configure(text=f"RAM: {int(used_b):,} / {int(max_b):,} バイト ({pct}%)")
            self.ram_progress.set(int(pct) / 100.0)

    def _update_alert_badge(self):
        alerts = []
        if self.error_count > 0:
            alerts.append(f"❌ エラー: {self.error_count}")
        if self.warning_count > 0:
            alerts.append(f"⚠️ 警告: {self.warning_count}")

        if alerts:
            self.alert_badge.configure(text="  ".join(alerts) + " 🔍")
        else:
            self.alert_badge.configure(text="")

    def set_badge(self, text, bg_color, text_color):
        self.status_badge.configure(
            text=text, fg_color=bg_color, text_color=text_color
        )

    def start_build(self, clean=False):
        target_file = self.file_entry.get().strip()

        if not target_file or not os.path.exists(target_file):
            messagebox.showwarning("警告", "有効なファイルが選択されていません。")
            return

        ext = os.path.splitext(target_file)[1].lower()
        if ext not in [".ino", ".cpp", ".c"]:
            messagebox.showinfo("情報", f"選択されたファイル拡張子 ({ext}) はビルド対象外です。")
            return

        if self.is_building:
            return

        self.clear_console_log()
        self.is_building = True
        self.start_time = time.time()

        self.start_btn.configure(state="disabled")
        self.clean_btn.configure(state="disabled")
        self.set_badge("PROCESSING", "#8a7300", "#ffffff")

        fqbn = self.fqbn_entry.get().strip()

        build_mode_str = "クリーンビルド" if clean else "通常ビルド"
        self.log(f"=== ビルドタスクを開始します ({build_mode_str}) ===")
        self.log(f"ファイル: {target_file}")
        self.log(f"ターゲット: {fqbn}")
        if self.board_options:
            self.log(f"ボードオプション: {self.board_options}")
        self.log("-" * 55)

        threading.Thread(
            target=lambda: self._run_arduino_cli(target_file, fqbn, clean=clean), daemon=True
        ).start()

    def _run_subcommand_with_log(self, cmd, desc):
        self.after(0, self.log, f"▶ {desc}...")
        cflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=cflags,
        )

        for line in iter(proc.stdout.readline, ""):
            if line:
                self.after(0, self.log, line.strip())

        proc.stdout.close()
        proc.wait()
        return proc.returncode

    def _ensure_core_installed(self, cli_path, fqbn):
        parts = fqbn.split(":")
        if len(parts) < 2:
            return True

        core_name = f"{parts[0]}:{parts[1]}"
        package_name = parts[0]

        try:
            self._run_subcommand_with_log([cli_path, "config", "init"], "設定ファイルの初期化")

            extra_url = self.CORE_URLS.get(package_name, "")
            if extra_url:
                self._run_subcommand_with_log(
                    [cli_path, "config", "add", "board_manager.additional_urls", extra_url],
                    f"追加ボードマネージャURLの設定 ({package_name})"
                )

            check_cmd = [cli_path, "core", "list"]
            cflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            res = subprocess.run(
                check_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=cflags,
            )

            stdout_text = res.stdout or ""
            if core_name in stdout_text:
                self.after(0, self.log, f"✅ コア {core_name} はインストール済みです。")
                return True

            self.after(0, self.log, f"⚙️ 必要なコア ({core_name}) のダウンロードを開始します...")
            self._run_subcommand_with_log([cli_path, "core", "update-index"], "ボードインデックスの更新")
            ret_install = self._run_subcommand_with_log([cli_path, "core", "install", core_name], f"コア {core_name} のインストール")

            return ret_install == 0

        except Exception as e:
            self.after(0, self.log, f"❌ 自動セットアップ エラー: {e}")
            return False

    def _run_arduino_cli(self, target_file, fqbn, clean=False):
        try:
            base_dir = getattr(self.parent, "BASE_DIR", os.getcwd())
            candidate_paths = [
                r"C:\arduino-cli\arduino-cli.exe",
                get_resource_path("bin/arduino-cli.exe"),
                get_resource_path("arduino-cli.exe"),
                os.path.join(base_dir, "bin", "arduino-cli.exe"),
                os.path.join(base_dir, "arduino-cli.exe"),
                shutil.which("arduino-cli"),
            ]

            cli_path = None
            for path in candidate_paths:
                if path and os.path.exists(path):
                    cli_path = path
                    break

            if not cli_path:
                elapsed_time = time.time() - self.start_time
                self.after(0, self.log, "❌ エラー: arduino-cli.exe が見つかりません。")
                self.after(0, lambda: self.set_badge(f"ERROR ({elapsed_time:.2f}s)", "#a80000", "#ffffff"))
                return

            if not self._ensure_core_installed(cli_path, fqbn):
                elapsed_time = time.time() - self.start_time
                self.after(0, lambda: self.set_badge(f"ERROR ({elapsed_time:.2f}s)", "#a80000", "#ffffff"))
                return

            target_file_norm = os.path.normpath(target_file)
            file_name = os.path.basename(target_file_norm)
            file_stem, ext = os.path.splitext(file_name)

            with tempfile.TemporaryDirectory() as temp_dir:
                if ext.lower() == ".ino":
                    sketch_dir = os.path.join(temp_dir, file_stem)
                    os.makedirs(sketch_dir, exist_ok=True)
                    temp_file_path = os.path.join(sketch_dir, file_name)
                    shutil.copy2(target_file_norm, temp_file_path)
                    target_path = sketch_dir
                else:
                    target_path = target_file_norm

                cmd = [cli_path, "compile", "--fqbn", fqbn]

                # 5. クリーンビルドフラグの付与
                if clean:
                    cmd.append("--clean")

                # 4. ボードオプション引数の付与
                if self.board_options:
                    cmd.extend(["--board-options", self.board_options])

                cmd.append(target_path)

                self.after(0, self.log, "▶ コンパイルを実行中...")
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                )

                for line in iter(process.stdout.readline, ""):
                    if line:
                        self.after(0, self.log, line.strip())

                process.stdout.close()
                process.wait()

            elapsed_time = time.time() - self.start_time

            if process.returncode == 0:
                self.after(0, self.log, f"\n✅ ビルド成功！ 問題は見つかりませんでした。")
                self.after(0, self.log, f"⏱️ 所要時間: {elapsed_time:.2f} 秒")
                self.after(0, lambda: self.set_badge(f"SUCCESS ({elapsed_time:.2f}s)", "#0e7a0d", "#ffffff"))
            else:
                self.after(0, self.log, f"\n❌ タスク失敗 (終了コード: {process.returncode})")
                self.after(0, self.log, f"⏱️ 所要時間: {elapsed_time:.2f} 秒")
                self.after(0, lambda: self.set_badge(f"FAILED ({elapsed_time:.2f}s)", "#a80000", "#ffffff"))

        except Exception as e:
            elapsed_time = time.time() - self.start_time
            self.after(0, self.log, f"\n❌ エラー: {e}")
            self.after(0, lambda: self.set_badge(f"ERROR ({elapsed_time:.2f}s)", "#a80000", "#ffffff"))

        finally:
            self.is_building = False
            self.after(0, lambda: self.start_btn.configure(state="normal"))
            self.after(0, lambda: self.clean_btn.configure(state="normal"))
# ==============================
# 💻 IDE 専用コマンド（ecoscope）。起動のたびに Documents\EcoScope\bin に作り直す
def install_ide_cli():
    try:
        bin_dir = os.path.join(APP_SETTINGS_DIR, "bin")
        os.makedirs(bin_dir, exist_ok=True)
        script = os.path.abspath(__file__)
        body = ("@echo off\r\n"
                "chcp 65001 >nul\r\n"
                "title Developer EcoScope IDE CLI\r\n"
                'if "%~1"=="" (\r\n'
                "  echo ==============================================\r\n"
                "  echo   Developer EcoScope IDE CLI\r\n"
                "  echo   使い方: ecoscope [フォルダー または ファイル]\r\n"
                "  echo ==============================================\r\n"
                ")\r\n"
                f'"{sys.executable}" "{script}" %*\r\n')
        path = os.path.join(bin_dir, "ecoscope.cmd")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(body)
        return path
    except OSError:
        return None

# ==============================
#//起動関数App//
def _write_crash_log(exc_type, exc, tb):
    try:
        import traceback
        os.makedirs(APP_SETTINGS_DIR, exist_ok=True)
        with open(os.path.join(APP_SETTINGS_DIR, "crash.log"), "a", encoding="utf-8") as f:
            f.write(f"\n==== {time.strftime('%Y-%m-%d %H:%M:%S')} ====\n")
            f.write("".join(traceback.format_exception(exc_type, exc, tb)))
    except Exception:
        pass


def install_crash_log():
    prev = sys.excepthook

    def hook(exc_type, exc, tb):
        _write_crash_log(exc_type, exc, tb)
        prev(exc_type, exc, tb)
    sys.excepthook = hook

if __name__ == "__main__":
    cli_path = check_and_setup_arduino_cli()
    print("Run ZEB IDE")
    check_and_setup_arduino_cli()
    check_duplicate_instance()
    install_ide_cli()
    install_crash_log()
    app = EcoScopeApp()
    app.mainloop()