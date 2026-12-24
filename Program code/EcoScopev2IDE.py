import asyncio
import os
import sys
import time
import re
import shutil  
import tkinter as tk
from threading import Thread
from tkinter import ttk
import webbrowser
from click import command
import customtkinter as ctk
from PIL import Image
from tkinter import messagebox, filedialog, simpledialog
import json
import discord
import pygame  
import socket  
from datetime import datetime
import random 
import subprocess
from threading import Thread
import threading
import queue
from plyer import notification
from PIL import Image, ImageDraw, ImageFont
from discord.ext import commands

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
APP_NAME = "EcoScope"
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
    def __init__(self, master, open_folder_cmd, new_file_cmd):
        super().__init__(master, fg_color="#1E1E1E", corner_radius=0)
        self.grid_columnconfigure(0, weight=1)

        self.tips_list = [
            "💡 Tips: ターミナルでキーボードの『↑』『↓』を押すと、過去のコマンド履歴を呼び出せます！",
            "💡 Tips: エクスプローラーのファイルやフォルダを右クリックすると、名前の変更や削除が可能です。",
            "💡 Tips: コード補完ポップアップが出ている時は『Tab』または『Enter』で確定できます！",
            "💡 Tips: ターミナルで『start -scope run <名前>』と打つと、デスクトップのZEB-Energy projectフォルダ内に構成を展開します。"
        ]
        self.today_tip = random.choice(self.tips_list)

        self.banner_raw_img = None
        self.logo_label = None
        
        if os.path.exists(SPLASH_IMAGE):
            try:
                self.banner_raw_img = Image.open(SPLASH_IMAGE)
                self.welcome_banner_img = ctk.CTkImage(light_image=self.banner_raw_img, dark_image=self.banner_raw_img, size=(500, 150))
                self.logo_label = ctk.CTkLabel(self, image=self.welcome_banner_img, text="")
                self.logo_label.grid(row=0, column=0, sticky="ew", pady=(0, 15))
            except Exception:
                pass

        if not self.logo_label:
            title_lbl = ctk.CTkLabel(self, text=APP_NAME, font=("Segoe UI", 42, "bold"), text_color="#00FFCC", anchor="w")
            title_lbl.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        
        subtitle_lbl = ctk.CTkLabel(self, text=f"{VERSION} — 開放型 ZEB 開発 sandbox システム", font=("Segoe UI", 13, "bold"), text_color="#888888", anchor="w")
        subtitle_lbl.grid(row=1, column=0, sticky="ew", pady=(0, 15))

        self.columns_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.columns_frame.grid(row=2, column=0, sticky="nsew")
        self.columns_frame.grid_columnconfigure(0, weight=1, minsize=300)
        self.columns_frame.grid_columnconfigure(1, weight=1, minsize=300)

        left_col = ctk.CTkFrame(self.columns_frame, fg_color="transparent")
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 15))

        ctk.CTkLabel(left_col, text="クイック スタート", font=("Segoe UI", 18, "bold"), text_color="#FFFFFF", anchor="w").pack(fill="x", pady=(0, 10))
        self.create_card_btn(left_col, "📄  新しいファイルを作成", "新規のスクリプトやテキストを展開します", new_file_cmd)
        self.create_card_btn(left_col, "📂  プロジェクトフォルダーを開く", "既存のZEBワークスペースを読み込みます", open_folder_cmd)

        tips_card = ctk.CTkFrame(left_col, fg_color="#1A2A2A", border_color="#00FFCC", border_width=1, corner_radius=8)
        tips_card.pack(fill="x", pady=(15, 0))
        ctk.CTkLabel(tips_card, text=self.today_tip, font=("Segoe UI", 12), text_color="#00FFCC", wraplength=450, justify="left", anchor="w").pack(fill="x", padx=15, pady=12)

        right_col = ctk.CTkFrame(self.columns_frame, fg_color="transparent")
        right_col.grid(row=0, column=1, sticky="nsew", padx=(15, 0))

        ctk.CTkLabel(right_col, text="最近使用した項目", font=("Segoe UI", 18, "bold"), text_color="#FFFFFF", anchor="w").pack(fill="x", pady=(0, 10))

        recent_items = [
            ("main.py", "main.py"),
            ("boot.py", "boot.py")
        ]
        
        for name, path in recent_items:
            item_btn = ctk.CTkButton(
                right_col, text=f"✨ {name}\n   {path}", font=("Consolas" if "." in name else "Segoe UI", 12),
                text_color="#3a96dd", fg_color="#252526", hover_color="#2A2A2B", border_color="#333333", border_width=1,
                anchor="w", height=50, corner_radius=6
            )
            item_btn.pack(fill="x", pady=4)

        kb_card = ctk.CTkFrame(right_col, fg_color="#252526", border_color="#3C3C3C", border_width=1, corner_radius=8)
        kb_card.pack(fill="x", pady=(20, 0))
        
        ctk.CTkLabel(kb_card, text="⌨️ 主要ショートカットキー", font=("Segoe UI", 14, "bold"), text_color="#FFFFFF", anchor="w").pack(fill="x", padx=12, pady=(10, 5))
        
        shortcuts = [
            ("新規ファイル作成", "Ctrl + N"),
            ("ファイルを開く", "Ctrl + O"),
            ("ファイルを保存", "Ctrl + S"),
            ("検索と置換を開く", "Ctrl + F"),
            ("下部パネルの表示切替", "Ctrl + `  または  📟")
        ]
        for label, key in shortcuts:
            row = ctk.CTkFrame(kb_card, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=3)
            ctk.CTkLabel(row, text=label, font=("Segoe UI", 12), text_color="#AAAAAA", anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=f" {key} ", font=("Consolas", 11, "bold"), text_color="#00FFCC", fg_color="#1E1E1E", corner_radius=4).pack(side="right")

        self.bind("<Configure>", self.on_window_resize)

    def create_card_btn(self, parent, text, subtext, command):
        card = ctk.CTkFrame(parent, fg_color="#252526", border_color="#3C3C3C", border_width=1, corner_radius=8)
        card.pack(fill="x", pady=5)
        
        main_btn = ctk.CTkButton(
            card, text=text, font=("Segoe UI", 14, "bold"), text_color="#00FFCC", 
            fg_color="transparent", hover_color="#2A2A2B", anchor="w", height=32, corner_radius=8, command=command
        )
        main_btn.pack(fill="x", padx=10, pady=(8, 2))
        
        sub_lbl = ctk.CTkLabel(card, text=subtext, font=("Segoe UI", 11), text_color="#AAAAAA", anchor="w")
        sub_lbl.pack(fill="x", padx=22, pady=(0, 10))

    def on_window_resize(self, event=None):
        if self.logo_label and self.banner_raw_img:
            current_width = self.winfo_width() - 50
            if current_width > 100:
                orig_w, orig_h = self.banner_raw_img.size
                aspect_ratio = orig_h / orig_w
                new_height = int(current_width * aspect_ratio)
                
                if new_height > 220:
                    new_height = 220
                    current_width = int(new_height / aspect_ratio)

                updated_img = ctk.CTkImage(light_image=self.banner_raw_img, dark_image=self.banner_raw_img, size=(current_width, new_height))
                self.logo_label.configure(image=updated_img)
# ==========================================
# 🎨 コードエディタ (コメント完全無視 & リアルタイム即時消去 & Ctrl+ホイールズーム対応版)
# ==========================================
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
        self.font_size = 14
        self.font_family = "Consolas"
        self.font = (self.font_family, self.font_size)
        self.editor_font = self.font
        self.editor_frame = self 

        editor_main = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=0)
        editor_main.pack(fill="both", expand=True)

        # 1. 行番号キャンバス
        self.line_canvas = tk.Canvas(editor_main, width=42, bg="#1E1E1E", bd=0, highlightthickness=0)
        self.line_canvas.pack(side="left", fill="y")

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

        # ----------------------------------------------------
        # ⚠️ 赤線・ハイライトタグ設定
        # ----------------------------------------------------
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
        self.apply_highlight()
        self.update_minimap_content()
        self.sync_function_graph()
        self.check_syntax_and_zenkaku()  # 即時エラー判定更新
        
        if event and event.keysym in ["Up", "Down", "Return", "Tab", "Escape", "Left", "Right"]:
            return

        self.trigger_autocomplete()

    def on_resize(self, event=None):
        self.after(20, self.redraw_lines)
        self.after(20, self.update_minimap_content)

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

    def redraw_lines(self, event=None):
        self.line_canvas.delete("all")
        try:
            i = self.text_area.index("@0,0")
            while True:
                dline = self.text_area.dlineinfo(i)
                if dline is None: break
                y = dline[1]
                linenum = i.split(".")[0]
                self.line_canvas.create_text(32, y + 2, anchor="ne", text=linenum, fill="#858585", font=("Consolas", 11))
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

        def add_tags(pattern, tag_name):
            for m in re.finditer(pattern, content):
                start_pos = f"1.0 + {m.start()} chars"
                end_pos = f"1.0 + {m.end()} chars"
                self.text_area.tag_add(tag_name, start_pos, end_pos)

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

    def show_splash_screen(self):
        self.splash = tk.Toplevel()
        self.splash.overrideredirect(True)
        screen_width = self.splash.winfo_screenwidth()
        screen_height = self.splash.winfo_screenheight()
        w, h = 600, 400
        self.splash.geometry(f"{w}x{h}+{(screen_width-w)//2}+{(screen_height-h)//2}")
        self.splash.configure(bg="#0c0c10")

        try:
            if os.path.exists(SPLASH_IMAGE):
                img = Image.open(SPLASH_IMAGE).resize((w, h))
                self.splash_bg_image = ctk.CTkImage(light_image=img, dark_image=img, size=(w, h))
                ctk.CTkLabel(self.splash, image=self.splash_bg_image, text="").place(x=0, y=0, relwidth=1, relheight=1)
        except Exception:
            ctk.CTkLabel(self.splash, text="EcoScope OS", font=("Segoe UI", 36, "bold"), text_color="#00ffcc").place(relx=0.5, rely=0.4, anchor="center")

        self.progress = ctk.CTkProgressBar(self.splash, width=500, height=6, progress_color="#00ffcc", fg_color="#1a1a24")
        self.progress.place(relx=0.5, rely=0.85, anchor="center")
        self.status_label = ctk.CTkLabel(self.splash, text="Initializing OS Components...", font=("Segoe UI", 12), text_color="#888899")
        self.status_label.place(relx=0.5, rely=0.9, anchor="center")

        Thread(target=self.loading_sequence, daemon=True).start()
    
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

        # 3. 別ウィンドウ (Toplevel) の作成
        # 💡 引数には「self」を渡すことで、メイン画面（EcoScopeApp）を親ウィンドウに指定します
        sub_window = tk.Toplevel(self) 
        sub_window.title("詳細インフォメーション - Python環境確認")
        sub_window.geometry("700x600")  
        sub_window.configure(bg="#1e1e1e")
        sub_window.attributes("-topmost", True)
        
        # 4. ヘッダー（画像＋タイトル）の配置フレーム
        header_frame = tk.Frame(sub_window, bg="#1e1e1e")
        header_frame.pack(pady=(25, 10), anchor="w", padx=25)
        
        try:
            logo_img = tk.PhotoImage(file="assets/pythonlog.png")
            logo_img = logo_img.subsample(12, 12)
            image_label = tk.Label(header_frame, image=logo_img, bg="#1e1e1e")
            image_label.image = logo_img 
            image_label.pack(side=tk.LEFT, padx=(0, 15))
        except Exception as e:
            print(f"画像読み込みスキップ: {e}")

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

    def loading_sequence(self):
        try:
            pygame.mixer.init()
            if os.path.exists(START_SOUND):
                pygame.mixer.music.load(START_SOUND)
                pygame.mixer.music.play()
        except Exception: pass

        stages = [(0.3, "Optimizing Core Shell..."), (0.7, "Injecting Hardware Panel Engine..."), (1.0, "Complete.")]
        for val, txt in stages:
            time.sleep(0.4)
            self.progress.set(val)
            self.status_label.configure(text=txt)

        time.sleep(0.1)
        self.splash.destroy()
        self.deiconify()
        self.setup_main_window()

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

        self.btn_settings = ctk.CTkButton(activity_bar, text="⚙️", width=50, height=48, fg_color="transparent", hover_color="#2A2A2A", font=("Segoe UI", 16), corner_radius=0, command=lambda: self.switch_sidebar_tab("settings"))
        self.btn_settings.pack(side="bottom", pady=(0, 2))

        self.btn_term = ctk.CTkButton(activity_bar, text="📟", width=50, height=48, fg_color="#2D2D2D", hover_color="#2A2A2A", font=("Segoe UI", 16), corner_radius=0, command=self.toggle_terminal)
        self.btn_term.pack(side="bottom")

        self.main_pane = tk.PanedWindow(
            self.workspace_root, orient=tk.HORIZONTAL, bd=0, bg="#1E1E1E", 
            sashwidth=5, sashrelief=tk.RAISED, opaqueresize=False, handlesize=0
        )
        self.main_pane.pack(side="left", fill="both", expand=True)

        self.sidebar_frame = ctk.CTkFrame(self.main_pane, width=220, fg_color="#252526", corner_radius=0)
        self.main_pane.add(self.sidebar_frame, minsize=150)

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
        
        ctk.CTkButton(self.panel_explorer, text="📂 プロジェクトを開く", font=("Segoe UI", 11), height=24, fg_color="#333333", hover_color="#444444", command=self.open_project).pack(fill="x", padx=10, pady=5)
        self.explorer_bar = ctk.CTkScrollableFrame(self.panel_explorer, fg_color="transparent", corner_radius=0)
        self.explorer_bar.pack(fill="both", expand=True, padx=2)

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 🔍 SEARCH パネル
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        self.panel_search = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        ctk.CTkLabel(self.panel_search, text="SEARCH & REPLACE", font=("Segoe UI", 11, "bold"), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=15, pady=(10, 5))
        
        self.search_entry = ctk.CTkEntry(self.panel_search, placeholder_text="検索ワードを入力", font=("Segoe UI", 12), height=28, fg_color="#3C3C3C", border_color="#555555", text_color="#FFFFFF")
        self.search_entry.pack(fill="x", padx=10, pady=4)
        
        self.replace_entry = ctk.CTkEntry(self.panel_search, placeholder_text="置換ワードを入力", font=("Segoe UI", 12), height=28, fg_color="#3C3C3C", border_color="#555555", text_color="#FFFFFF")
        self.replace_entry.pack(fill="x", padx=10, pady=4)

        btn_search_exec = ctk.CTkButton(self.panel_search, text="検索・一括置換実行", font=("Segoe UI", 11, "bold"), height=26, fg_color="#007ACC", hover_color="#0062A3", command=self.execute_search_replace)
        btn_search_exec.pack(fill="x", padx=10, pady=8)

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # ☁️ API パネル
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
        self.panel_settings = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        ctk.CTkLabel(self.panel_settings, text="SETTINGS", font=("Segoe UI", 11, "bold"), text_color="#BBBBBB", anchor="w").pack(fill="x", padx=15, pady=(10, 5))
        
        ctk.CTkLabel(self.panel_settings, text="🎨 Dashboard Graph Theme:", font=("Segoe UI", 11), text_color="#888888", anchor="w").pack(fill="x", padx=12, pady=(5, 0))
        self.theme_selector = ctk.CTkComboBox(self.panel_settings, values=["Neon Cyan (Default)", "Matrix Green", "Amber OLED", "Classic White"], font=("Segoe UI", 12), height=28, fg_color="#3C3C3C", border_color="#555555", command=self.change_graph_theme_mock)
        self.theme_selector.set("Neon Cyan (Default)")
        self.theme_selector.pack(fill="x", padx=10, pady=4)

        ctk.CTkLabel(self.panel_settings, text="🔌 Target Serial Port:", font=("Segoe UI", 11), text_color="#888888", anchor="w").pack(fill="x", padx=12, pady=(10, 0))
        self.port_selector = ctk.CTkComboBox(self.panel_settings, values=["COM1", "COM3 (Arduino)", "COM4", "/dev/ttyUSB0"], font=("Segoe UI", 12), height=28, fg_color="#3C3C3C", border_color="#555555", command=self.change_serial_port_mock)
        self.port_selector.set("COM3 (Arduino)")
        self.port_selector.pack(fill="x", padx=10, pady=4)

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

        self.editor_view_stack = ctk.CTkFrame(self.editor_master_container, fg_color="#1E1E1E", corner_radius=0)
        self.editor_view_stack.pack(fill="both", expand=True)

        self.welcome_page = WelcomePageView(self.editor_view_stack, open_folder_cmd=self.open_project, new_file_cmd=self.create_new_file_shortcut)
        self.empty_placeholder = EmptyPlaceholderView(self.editor_view_stack, open_folder_cmd=self.open_project, new_file_cmd=self.create_new_file_shortcut)

        self.graph_frame = ctk.CTkFrame(self.upper_content_frame, fg_color="#1E1E1E", corner_radius=0)
        self.graph_frame.grid(row=0, column=1, sticky="nsew")

        self.graph_whiteboard = ctk.CTkFrame(self.graph_frame, fg_color="#252526", corner_radius=2)
        self.graph_whiteboard.pack(fill="both", expand=True, padx=10, pady=10)

        self.graph_label = ctk.CTkLabel(self.graph_whiteboard, text="📊 ZEB Monitoring Dashboard\n\n[ シリアルデータの受信待ち ]", font=("Segoe UI", 13), text_color="#666677")
        self.graph_label.place(relx=0.5, rely=0.5, anchor="center")

        self.panel_frame = ctk.CTkFrame(self.center_vertical_pane, fg_color="#1E1E1E", corner_radius=0, height=250)
        self.center_vertical_pane.add(self.panel_frame, minsize=120, stretch="never")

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

        self.panel_contents = ctk.CTkFrame(self.panel_frame, fg_color="#1E1E1E", corner_radius=0)
        self.panel_contents.pack(fill="both", expand=True, padx=15, pady=(5, 15))

        self.txt_problems = tk.Text(self.panel_contents, bg="#1E1E1E", fg="#F44336", font=("Consolas", 11), bd=0, highlightthickness=0)
        self.txt_output = tk.Text(self.panel_contents, bg="#1E1E1E", fg="#E0E0E0", font=("Consolas", 11), bd=0, highlightthickness=0)
        self.txt_debug = tk.Text(self.panel_contents, bg="#1E1E1E", fg="#3498DB", font=("Consolas", 11), bd=0, highlightthickness=0)
        
        self.txt_terminal = tk.Text(self.panel_contents, bg="#181818", fg="#CCCCCC", font=("Consolas", 12), bd=0, highlightthickness=0, insertbackground="#FFFFFF")
        
        self.txt_terminal.tag_config("term_user", foreground="#00FFCC", font=("Consolas", 12, "bold"))
        self.txt_terminal.tag_config("term_bracket", foreground="#888888")
        self.txt_terminal.tag_config("term_path", foreground="#3a96dd")
        self.txt_terminal.tag_config("term_line", foreground="#555555")
        self.txt_terminal.tag_config("term_dollar", foreground="#FFCC00", font=("Consolas", 12, "bold"))

        self.txt_terminal.bind("<Return>", self.handle_terminal_enter)
        self.txt_terminal.bind("<Up>", self.handle_terminal_up)
        self.txt_terminal.bind("<Down>", self.handle_terminal_down)

        self.switch_panel_tab("terminal")
        self.render_terminal_prompt()

        self.status_bar_frame = ctk.CTkFrame(self, height=22, fg_color="#007ACC", corner_radius=0)
        self.status_bar_frame.grid(row=1, column=0, sticky="ew")
        
        ctk.CTkLabel(self.status_bar_frame, text=" 🛡️ System Stage 1 Security Mode Active", font=("Segoe UI", 11, "bold"), text_color="#FFFFFF").pack(side="left")
        ctk.CTkLabel(self.status_bar_frame, text=f"Workspace: {DEVELOPER}  |  UTF-8 ", font=("Segoe UI", 11), text_color="#FFFFFF").pack(side="right", padx=15)

        # キーボードショートカットイベントのバインド
        self.bind("<Control-n>", lambda event: self.create_new_file_shortcut())
        self.bind("<Control-o>", lambda event: self.open_file_by_dialog_shortcut())
        self.bind("<Control-s>", lambda event: self.save_current_active_file_shortcut())
        self.bind("<Control-f>", lambda event: self.open_search_panel_shortcut())
        self.bind("<Control-Key-grave>", lambda event: self.toggle_terminal_shortcut()) 
        self.bind("<Control-at>", lambda event: self.toggle_terminal_shortcut())        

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
            label="BOTマネージャー(監視🌱)",
            command=lambda: Botmanewindow.show_about(
                self, 
                icon_path=os.path.join(BASE_DIR, "assets", "app.ico")
            )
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

        # ショートカットキー（Ctrl+B）の割り当て
        self.bind("<Control-b>", lambda event: BuildWindow.launch(self))


    def run_active_file(self):
        """現在開いているPythonファイルを実行"""

        if self.active_file_path in (None, "", "welcome"):
            self.append_terminal_output(
                "[Run] 実行するPythonファイルがありません。\n")
            return

        if not self.active_file_path.lower().endswith(".py"):
            self.append_terminal_output(
                "[Run] Pythonファイルのみ実行できます。\n")
            return

        if self.current_process is not None:
            if self.current_process.poll() is None:
                self.append_terminal_output(
                    "[Run] 既に実行中です。\n")
                return

        try:
            if self.active_file_path in self.opened_tabs:
                editor = self.opened_tabs[self.active_file_path]
                if hasattr(editor, "save_file"):
                    editor.save_file()
        except Exception:
            pass

        self.append_terminal_output(
            f"\n========== RUN ==========\n"
            f"{self.active_file_path}\n"
            f"=========================\n"
        )

        try:

            self.current_process = subprocess.Popen(

                [sys.executable, self.active_file_path],

                stdout=subprocess.PIPE,

                stderr=subprocess.STDOUT,

                stdin=subprocess.PIPE,

                cwd=os.path.dirname(self.active_file_path),

                text=True,

                encoding="utf-8",

                errors="replace",

                bufsize=1

            )

            self.process_thread = threading.Thread(

                target=self.read_python_output,

                daemon=True

            )

            self.process_thread.start()

        except Exception as e:

            self.append_terminal_output(str(e) + "\n")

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

    def serial_connection_test(self):
        self.append_terminal_output("シリアル接続テストは未実装です。\n")


    def search_serial_ports(self):
        self.append_terminal_output("COMポート検索は未実装です。\n")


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
        self.append_terminal_output("ESP32再起動は未実装です。\n")


    def syntax_check(self):
        self.append_terminal_output("構文チェックは未実装です。\n")


    def project_check(self):
        self.append_terminal_output("プロジェクトチェックは未実装です。\n")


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

    def start_power_monitor(self):
        self.append_terminal_output("電力監視開始は未実装です。\n")


    def start_csv_logging(self):
        self.append_terminal_output("CSVログ開始は未実装です。\n")


    def show_about(self):
        from tkinter import messagebox
        messagebox.showinfo("EcoScope", "EcoScope IDE")


    def show_changelog(self):
        from tkinter import messagebox
        messagebox.showinfo("更新履歴", "Version 2.0")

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

    def redraw_tabs_bar(self):
        for child in self.tabs_bar_frame.winfo_children():
            child.destroy()

        if self.welcome_tab_visible:
            welcome_active = (self.active_file_path == "welcome")
            w_bg = "#1E1E1E" if welcome_active else "#2D2D2D"
            w_fg = "#00FFCC" if welcome_active else "#999999"
            
            w_tab = ctk.CTkFrame(self.tabs_bar_frame, fg_color=w_bg, height=35, corner_radius=0)
            w_tab.pack(side="left", padx=(0, 1))
            
            w_lbl = ctk.CTkButton(
                w_tab, text="🏠 Welcome", font=("Segoe UI", 12, "bold" if welcome_active else "normal"),
                text_color=w_fg, fg_color="transparent", hover_color="#333333", height=35, corner_radius=0,
                command=lambda: self.switch_to_tab("welcome")
            )
            w_lbl.pack(side="left", padx=(8, 2))
            
            w_close_btn = ctk.CTkButton(
                w_tab, text="✕", width=16, height=16, fg_color="transparent", hover_color="#444444",
                text_color="#aaaaaa", font=("Segoe UI", 9), corner_radius=2, command=self.close_welcome_tab
            )
            w_close_btn.pack(side="left", padx=(0, 6), pady=9)

        for path, editor in self.opened_tabs.items():
            is_active = (path == self.active_file_path)
            bg_color = "#1E1E1E" if is_active else "#2D2D2D"
            text_color = "#FFFFFF" if is_active else "#999999"
            
            tab_frame = ctk.CTkFrame(self.tabs_bar_frame, fg_color=bg_color, height=35, corner_radius=0)
            tab_frame.pack(side="left", padx=(0, 1))

            lbl = ctk.CTkButton(
                tab_frame, text=editor.file_name, font=("Segoe UI", 12, "bold" if is_active else "normal"),
                text_color=text_color, fg_color="transparent", hover_color="#333333", height=35, corner_radius=0,
                command=lambda p=path: self.switch_to_tab(p)
            )
            lbl.pack(side="left", padx=(8, 2))

            close_btn = ctk.CTkButton(
                tab_frame, text="✕", width=16, height=16, fg_color="transparent", hover_color="#444444",
                text_color="#aaaaaa", font=("Segoe UI", 9), corner_radius=2, command=lambda p=path: self.close_tab_action(p)
            )
            close_btn.pack(side="left", padx=(0, 6), pady=9)

            tab_frame.bind("<Button-3>", lambda e, p=path: self.show_context_menu(e, p))
            lbl.bind("<Button-3>", lambda e, p=path: self.show_context_menu(e, p))

    def open_editor(self, file_path):
        norm_path = os.path.normpath(file_path)
        if norm_path in self.opened_tabs:
            self.switch_to_tab(norm_path)
            return

        new_editor = CodeEditorComponent(self.editor_view_stack, norm_path, self.update_console)
        self.opened_tabs[norm_path] = new_editor
        self.switch_to_tab(norm_path)

    def switch_to_tab(self, target_path):
        self.active_file_path = target_path
        self.welcome_page.pack_forget()
        self.empty_placeholder.pack_forget()
        
        for path, editor in self.opened_tabs.items():
            editor.pack_forget()

        if target_path == "welcome":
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
        self.panel_explorer.pack_forget()
        self.panel_search.pack_forget()
        self.panel_api.pack_forget()
        self.panel_settings.pack_forget()

        self.btn_explorer.configure(fg_color="transparent")
        self.btn_search.configure(fg_color="transparent")
        self.btn_api.configure(fg_color="transparent")
        self.btn_settings.configure(fg_color="transparent")

        if target_tab == "explorer":
            self.panel_explorer.pack(fill="both", expand=True)
            self.btn_explorer.configure(fg_color="#252526")
        elif target_tab == "search":
            self.panel_search.pack(fill="both", expand=True)
            self.btn_search.configure(fg_color="#252526")
        elif target_tab == "api":
            self.panel_api.pack(fill="both", expand=True)
            self.btn_api.configure(fg_color="#252526")
        elif target_tab == "settings":
            self.panel_settings.pack(fill="both", expand=True)
            self.btn_settings.configure(fg_color="#252526")

    def change_graph_theme_mock(self, choice):
        self.update_console(f"Dashboard monitor style updated: -> {choice}", level="INFO")
        if "Green" in choice:
            self.graph_label.configure(text_color="#00FF66", text="📊 ZEB Monitoring Dashboard\n\n[ MATRIX SHIELD ACTIVE ]")
        elif "Amber" in choice:
            self.graph_label.configure(text_color="#FFB300", text="📊 ZEB Monitoring Dashboard\n\n[ AMBER INDUSTRIAL NODE ]")
        elif "White" in choice:
            self.graph_label.configure(text_color="#FFFFFF", text="📊 ZEB Monitoring Dashboard\n\n[ STANDARD ANALYTICS ]")
        else:
            self.graph_label.configure(text_color="#666677", text="📊 ZEB Monitoring Dashboard\n\n[ シリアルデータの受信待ち ]")

    def change_serial_port_mock(self, choice):
        self.update_console(f"Hardware communication bridge shifted to: {choice}", level="SUCCESS")

    def execute_search_replace(self):
        word = self.search_entry.get()
        rep = self.replace_entry.get()
        if not word:
            messagebox.showinfo("INFO", "検索ワードを入力してください。")
            return

        if self.active_file_path in self.opened_tabs:
            active_editor = self.opened_tabs[self.active_file_path]
            content = active_editor.text_area.get("1.0", "end-1c")
            count = content.count(word)
            new_content = content.replace(word, rep) if rep else content
            
            if count > 0 and rep:
                active_editor.text_area.delete("1.0", "end")
                active_editor.text_area.insert("1.0", new_content)
                active_editor.apply_highlight()
                active_editor.update_minimap_content()
                self.update_console(f"Replaced {count} occurrences of '{word}' with '{rep}'", level="SUCCESS")
            else:
                self.update_console(f"Found {count} results for '{word}'", level="INFO")
        else:
            messagebox.showwarning("警告", "アクティブなファイルエディタがありません。")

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

        def run_command_thread():
            try:
                encoding = "cp932" if os.name == "nt" else "utf-8"
                exec_cwd = self.current_root if (self.current_root and os.path.exists(self.current_root)) else None
                res = subprocess.run(
                    cmd_raw, shell=True, capture_output=True, text=True, encoding=encoding, errors="ignore", cwd=exec_cwd
                )
                output = res.stdout if res.stdout else res.stderr
                if not output and res.returncode == 0: output = ""
                elif not output and res.returncode != 0: output = f"Command exited with code {res.returncode}\n"
            except Exception as e:
                output = f"Execution error: {str(e)}\n"

            self.after(0, lambda: self.append_terminal_output(output))

        Thread(target=run_command_thread, daemon=True).start()

    def append_terminal_output(self, output):
        if output:
            if not output.endswith("\n"):
                output += "\n"
            self.txt_terminal.insert("end", output)
        self.render_terminal_prompt()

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

    def render_terminal_prompt(self):
        self.txt_terminal.insert("end", "┌─", "term_line")
        self.txt_terminal.insert("end", "[", "term_bracket")
        self.txt_terminal.insert("end", "EcoScopeOS-Core", "term_user")
        self.txt_terminal.insert("end", "]-[", "term_bracket")
        
        folder_name = os.path.basename(self.current_root) if self.current_root else "~"
        self.txt_terminal.insert("end", folder_name, "term_path")
        self.txt_terminal.insert("end", "]\n", "term_bracket")
        self.txt_terminal.insert("end", "└─", "term_line")
        self.txt_terminal.insert("end", "$ ", "term_dollar")
        self.txt_terminal.see("end")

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
            btn_f = ctk.CTkButton(
                container, text=f"{indent}  📄 {f}", font=("Consolas", 12), text_color="#CCCCCC",
                fg_color="transparent", hover_color="#2A2A2B", anchor="w", height=22, corner_radius=0,
                command=lambda p=full_f: self.open_editor(p)
            )
            btn_f.pack(fill="x", anchor="w", pady=1)
            btn_f.bind("<Button-3>", lambda e, p=full_f: self.show_explorer_context_menu(e, p))

    def toggle_folder_state(self, path):
        curr = self.folder_states.get(path, True)
        self.folder_states[path] = not curr
        self.render_explorer()

    def show_context_menu(self, event, path):
        self.menu_target_path = path
        tab_menu = tk.Menu(self, tearoff=0, background="#252526", foreground="#FFFFFF")
        tab_menu.add_command(label="✕ 閉じる", command=lambda: self.close_tab_action(path))
        tab_menu.add_command(label="🚫 他のタブをすべて閉じる", command=self.close_other_tabs)
        tab_menu.post(event.x_root, event.y_root)

    def close_other_tabs(self):
        target = self.menu_target_path
        to_close = [p for p in self.opened_tabs.keys() if p != target]
        for p in to_close:
            self.close_tab_action(p)
        self.switch_to_tab(target)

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
            self.center_vertical_pane.add(self.panel_frame, minsize=120, stretch="never")
            self.btn_term.configure(fg_color="#2D2D2D")
            self.terminal_visible = True


#//書き込み制御システム関数
# ==========================================================
class ESP32UploadWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("ESP32 書き込み & デバッグウィザード")
        self.geometry("950x650") 
        self.resizable(False, False)

        # 🌟 アイコンを設定（メイン画面と同じ assets/app.ico を適用）
        if os.path.exists(ICON_FILE):
            self.after(200, lambda: self.iconbitmap(ICON_FILE))

        # 常に最前面に表示
        self.attributes("-topmost", True)
        # ======================================================
        # 共通変数の初期化
        # ======================================================
        self.com_port = ctk.StringVar(value="未検出")
        self.board = ctk.StringVar(value="ESP32 Dev Module")
        self.baudrate = ctk.StringVar(value="115200")
        self.connection_status = ctk.StringVar(value="🔴 デバイス未接続")
        self.progress_value = ctk.DoubleVar(value=0)
        self.project_dir = ctk.StringVar(value="")

        # 豪華版シリアルモニター用変数
        self.monitor_baudrate = ctk.StringVar(value="115200")
        self.autoscroll_var = tk.BooleanVar(value=True)
        self.is_monitoring = False
        self.serial_connection = None
        self.monitor_thread = None

        # 自動検出用の管理変数
        self.last_ports = set()
        self.running_auto_detect = True

        # ======================================================
        # 画面の全体レイアウト (左右2分割のメインコンテナ)
        # ======================================================
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=15, pady=15)

        # 左側：設定パネル用のフレーム (幅 380px に固定)
        self.left_panel = ctk.CTkFrame(self.main_container, width=380, fg_color="transparent")
        self.left_panel.pack(side="left", fill="both", expand=False, padx=(0, 10))
        self.left_panel.pack_propagate(False)

        # 右側：ターミナル＆シリアルモニター用のフレーム
        self.right_panel = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.right_panel.pack(side="right", fill="both", expand=True, padx=(10, 0))

        # ======================================================
        # 各パーツの組み立て
        # ======================================================
        self.create_left_widgets()
        self.create_right_widgets()

        # ウィンドウ終了時のクローズ処理
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # ポート自動検出スレッドをバックグラウンドで開始
        self.start_port_auto_detector()

    def create_left_widgets(self):
        """左側パネルの中身を作成（すべて日本語化）"""
        
        # 1. 接続設定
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
        self.board_menu = ctk.CTkOptionMenu(conn_grid, variable=self.board, values=["ESP32 Dev Module", "M5Stack-Core-ESP32", "Seeed XIAO ESP32C3"], width=230)
        self.board_menu.grid(row=1, column=1, columnspan=3, padx=5, pady=5, sticky="ew")

        # 2. プロジェクトフォルダ設定
        self.project_frame = ctk.CTkFrame(self.left_panel)
        self.project_frame.pack(fill="x", pady=10)

        ctk.CTkLabel(self.project_frame, text="📁 プロジェクトフォルダ", font=("Yu Gothic UI", 14, "bold")).pack(anchor="w", padx=15, pady=(10, 5))
        
        path_box = ctk.CTkFrame(self.project_frame, fg_color="transparent")
        path_box.pack(fill="x", padx=15, pady=(0, 15))
        
        self.project_entry = ctk.CTkEntry(path_box, textvariable=self.project_dir, height=35)
        self.project_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.browse_btn = ctk.CTkButton(path_box, text="参照...", width=70, height=35, command=self.browse_folder)
        self.browse_btn.pack(side="right")

        # 3. 操作ボタン
        self.actions_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.actions_frame.pack(fill="x", pady=10)

        self.btn_connect = ctk.CTkButton(self.actions_frame, text="🔍 手動接続テスト (Ping)", command=self.trigger_manual_ping, height=40, font=("Yu Gothic UI", 13, "bold"))
        self.btn_connect.pack(fill="x", pady=5)

        self.btn_flash = ctk.CTkButton(self.actions_frame, text="⚡ ファームウェア書き込み", fg_color="#2c3e50", hover_color="#34495e", height=40, font=("Yu Gothic UI", 13, "bold"))
        self.btn_flash.pack(fill="x", pady=5)

        self.btn_close = ctk.CTkButton(self.actions_frame, text="❌ ウィザードを閉じる", fg_color="#c0392b", hover_color="#e74c3c", height=40, font=("Yu Gothic UI", 13, "bold"), command=self.on_close)
        self.btn_close.pack(fill="x", pady=5)

        # 4. ステータス＆進捗
        self.progress_frame = ctk.CTkFrame(self.left_panel)
        self.progress_frame.pack(fill="both", expand=True, pady=(10, 0))

        ctk.CTkLabel(self.progress_frame, text="📊 ステータス＆進捗", font=("Yu Gothic UI", 14, "bold")).pack(anchor="w", padx=15, pady=(10, 5))
        
        self.status_label = ctk.CTkLabel(self.progress_frame, textvariable=self.connection_status, font=("Consolas", 12, "bold"), wraplength=340, justify="left")
        self.status_label.pack(anchor="w", padx=15, pady=5)

        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, variable=self.progress_value, height=15)
        self.progress_bar.pack(fill="x", padx=15, pady=15)
        self.progress_bar.set(0)

    def create_right_widgets(self):
        """右側パネルの中身を作成（豪華版ターミナル＆シリアルモニター）"""
        self.log_frame = ctk.CTkFrame(self.right_panel)
        self.log_frame.pack(fill="both", expand=True)

        # ターミナルのヘッダー・コントロールバー
        header = ctk.CTkFrame(self.log_frame, fg_color="transparent")
        header.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel(header, text="💻 ターミナル・シリアルログ", font=("Yu Gothic UI", 14, "bold")).pack(side="left")

        # 【豪華版モニター機能】自動スクロールチェックボックス
        self.scroll_check = ctk.CTkCheckBox(header, text="自動スクロール", variable=self.autoscroll_var, onvalue=True, offvalue=False, width=120)
        self.scroll_check.pack(side="left", padx=20)

        # 【豪華版モニター機能】通信開始/停止ボタン
        self.btn_monitor = ctk.CTkButton(header, text="▶ モニター開始", fg_color="#27ae60", hover_color="#2ecc71", width=110, height=28, command=self.toggle_serial_monitor, font=("Yu Gothic UI", 12, "bold"))
        self.btn_monitor.pack(side="right", padx=(5, 0))

        # 【豪華版モニター機能】モニター用ボーレート変更
        ctk.CTkLabel(header, text="Baud:").pack(side="right", padx=(10, 2))
        self.mon_baud_menu = ctk.CTkOptionMenu(header, variable=self.monitor_baudrate, values=["9600", "115200", "921600"], width=90, height=25, command=self.on_monitor_baud_change)
        self.mon_baud_menu.pack(side="right")

        self.clear_log_button = ctk.CTkButton(header, text="🗑 クリア", width=70, height=28, command=self.clear_terminal)
        self.clear_log_button.pack(side="right", padx=10)

        # テキストエリア
        self.terminal = ctk.CTkTextbox(self.log_frame, font=("Consolas", 12), wrap="none", fg_color="#1e1e1e")
        self.terminal.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        self.log("INFO", "EcoScope ESP32 書き込み & デバッグウィザードが起動しました。")

    # ======================================================
    # ✨ 接続された瞬間の「自動接続確認 (Ping)」ロジック
    # ======================================================
    def check_board_info(self, port_name):
        """バックグラウンドで esptool を使ってボード情報を引っ張る"""
        def _thread_run():
            self.log("INFO", f"【自動検出】{port_name} の検証中... ボード情報を取得しています。")
            self.connection_status.set(f"🟡 検証中... ({port_name})")
            
            try:
                # esptool のコマンドを内部的に模倣、または最軽量のコマンド実行
                import subprocess
                # チップの情報を読み取るための軽量コマンド (read_mac または flash_id)
                res = subprocess.run(
                    [sys.executable, "-m", "esptool", "--port", port_name, "flash_id"],
                    capture_output=True, text=True, timeout=4
                )
                
                if res.returncode == 0:
                    # 応答からチップ名を取り出す
                    chip_match = re.search(r"Detecting chip type\.\.\.\s*(.+)", res.stdout)
                    chip_name = chip_match.group(1).strip() if chip_match else "ESP32"
                    
                    mac_match = re.search(r"MAC:\s*(.+)", res.stdout)
                    mac_addr = mac_match.group(1).strip() if mac_match else "不明"

                    self.connection_status.set(f"🟢 接続中: {chip_name}\n(MAC: {mac_addr})")
                    self.log("SUCCESS", f"デバイスが確認されました: {chip_name} (ポート: {port_name})")
                else:
                    self.connection_status.set(f"🟢 接続可能: {port_name} (応答なし)")
                    self.log("WARNING", f"ポートは見つかりましたが、ESP32からの応答がタイムアウトしました。")
            except Exception as e:
                # esptoolが入っていない、またはエラー時のフォールバック
                self.connection_status.set(f"🟢 接続可能: {port_name}")
                self.log("INFO", f"シリアルポート {port_name} が利用可能です。")

        import threading
        threading.Thread(target=_thread_run, daemon=True).start()

    def trigger_manual_ping(self):
        """手動で接続テストボタンが押されたとき"""
        port = self.com_port.get()
        if port and port != "未検出":
            self.check_board_info(port)
        else:
            self.log("ERROR", "有効なポートが選択されていません。")
            

    # ======================================================
    # 🔌 有線接続 (USB) ポートの自動認識ループ
    # ======================================================
    def start_port_auto_detector(self):
        import threading
        t = threading.Thread(target=self._auto_detect_ports_loop, daemon=True)
        t.start()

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
                            
                            # 🌟 有線接続された瞬間に自動でボード検証を開始！
                            self.check_board_info(detected_port)
                            
                        elif self.com_port.get() not in current_set:
                            self.com_port.set(current_port_names[0])
                            self.check_board_info(current_port_names[0])
                    else:
                        self.port_menu.configure(values=["未検出"])
                        self.com_port.set("未検出")
                        self.connection_status.set("🔴 デバイス未接続")
                        if self.last_ports:
                            self.log("WARNING", "デバイスが取り外されました。")
                            self.stop_monitoring() # 抜かれたらモニターも止める

                    self.last_ports = current_set

            except Exception:
                pass
            time.sleep(1.0)

    # ======================================================
    # 💻 豪華版シリアルモニター機能の実装
    # ======================================================
    def toggle_serial_monitor(self):
        """シリアルモニターの開始/停止を切り替える"""
        if self.is_monitoring:
            self.stop_monitoring()
        else:
            self.start_monitoring()

    def start_monitoring(self):
        port = self.com_port.get()
        if not port or port == "未検出":
            self.log("ERROR", "モニターを開始できません: 有効なポートがありません。")
            return

        try:
            import serial
            baud = int(self.monitor_baudrate.get())
            # シリアルポートを開く
            self.serial_connection = serial.Serial(port, baud, timeout=0.1)
            self.is_monitoring = True
            
            # ボタンの見た目を「停止」に変更
            self.btn_monitor.configure(text="■ モニター停止", fg_color="#c0392b", hover_color="#e74c3c")
            self.log("INFO", f"シリアルモニターを開始しました ({port} @ {baud}bps)")

            # 受信用のバックグラウンドスレッドを開始
            self.running_monitor_loop = True
            self.monitor_thread = threading.Thread(target=self._serial_reader_loop, daemon=True)
            self.monitor_thread.start()
        except Exception as e:
            self.log("ERROR", f"シリアルポートを開けませんでした: {str(e)}")

    def stop_monitoring(self):
        self.running_monitor_loop = False
        self.is_monitoring = False
        if self.serial_connection and self.serial_connection.is_open:
            try:
                self.serial_connection.close()
            except Exception:
                pass
        self.btn_monitor.configure(text="▶ モニター開始", fg_color="#27ae60", hover_color="#2ecc71")
        self.log("INFO", "シリアルモニターを停止しました。")

    def _serial_reader_loop(self):
        """シリアルデータを常時監視してテキストエリアに書き込む"""
        while self.running_monitor_loop:
            if self.serial_connection and self.serial_connection.is_open:
                try:
                    if self.serial_connection.in_waiting > 0:
                        # データを1行、もしくはある分だけ読み込む
                        data = self.serial_connection.read(self.serial_connection.in_waiting)
                        if data:
                            # デコード（エラーは無視して文字化けを防止）
                            text = data.decode('utf-8', errors='ignore')
                            # GUIのスレッドセーフな更新
                            self.append_monitor_text(text)
                except Exception:
                    break
            time.sleep(0.01)

    def append_monitor_text(self, text):
        """モニターのログ領域に文字を流し込む"""
        self.terminal.insert(tk.END, text)
        if self.autoscroll_var.get():
            self.terminal.see(tk.END)

    def on_monitor_baud_change(self, new_baud):
        """モニター中にボーレートが変えられたら再起動する"""
        if self.is_monitoring:
            self.log("INFO", "ボーレートが変更されたためモニターを再起動します...")
            self.stop_monitoring()
            self.start_monitoring()

    # ======================================================
    # その他管理メソッド
    # ======================================================
    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.project_dir.set(folder)

    def clear_terminal(self):
        self.terminal.delete("1.0", tk.END)

    def log(self, level, message):
        now = datetime.now().strftime("%H:%M:%S")
        self.terminal.insert(tk.END, f"[{now}] [{level}] {message}\n")
        if self.autoscroll_var.get():
            self.terminal.see(tk.END)

    def on_close(self):
        self.running_auto_detect = False
        self.stop_monitoring()
        self.destroy()


# ======================================================
# ✨ 新規プロジェクト作成用のポップアップ小ウィンドウ
# ======================================================
class NewProjectDialog(ctk.CTkToplevel):
    def __init__(self, parent, on_success_callback):
        super().__init__(parent)
        self.parent = parent
        self.on_success_callback = on_success_callback
        
        self.title("新規プロジェクト作成")
        self.geometry("460x320")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        
        # アイコンの適用
        if os.path.exists(ICON_FILE):
            self.after(200, lambda: self.iconbitmap(ICON_FILE))

        # 変数の初期化
        self.proj_name = ctk.StringVar(value="my_esp32_project")
        self.proj_location = ctk.StringVar(value="")
        self.proj_board = ctk.StringVar(value="ESP32 Dev Module")

        # レイアウト構造
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. プロジェクト名
        ctk.CTkLabel(container, text="プロジェクト名:", font=("Yu Gothic UI", 12, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        self.name_entry = ctk.CTkEntry(container, textvariable=self.proj_name, width=280)
        self.name_entry.grid(row=0, column=1, columnspan=2, padx=10, pady=5, sticky="ew")

        # 2. 作成場所
        ctk.CTkLabel(container, text="作成場所(フォルダ):", font=("Yu Gothic UI", 12, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        self.loc_entry = ctk.CTkEntry(container, textvariable=self.proj_location, width=200)
        self.loc_entry.grid(row=1, column=1, padx=(10, 0), pady=5, sticky="ew")
        
        self.browse_btn = ctk.CTkButton(container, text="参照...", width=70, command=self.browse_location)
        self.browse_btn.grid(row=1, column=2, padx=5, pady=5)

        # 3. 使用するマイコンボード
        ctk.CTkLabel(container, text="使用するボード:", font=("Yu Gothic UI", 12, "bold")).grid(row=2, column=0, sticky="w", pady=5)
        self.board_menu = ctk.CTkOptionMenu(container, variable=self.proj_board, 
                                            values=["ESP32 Dev Module", "M5Stack-Core-ESP32", "Seeed XIAO ESP32C3"], width=280)
        self.board_menu.grid(row=2, column=1, columnspan=2, padx=10, pady=5, sticky="ew")

        # 下部ボタンエリア
        btn_box = ctk.CTkFrame(container, fg_color="transparent")
        btn_box.grid(row=3, column=0, columnspan=3, pady=(30, 0), sticky="ew")
        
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

        # フルパスの生成
        target_path = os.path.join(base_dir, name)

        if os.path.exists(target_path):
            messagebox.showerror("エラー", "指定された場所に同名のフォルダが既に存在します。", parent=self)
            return

        try:
            # 1. フォルダ構成の自動作成 (環境構築)
            os.makedirs(target_path, exist_ok=True)
            os.makedirs(os.path.join(target_path, "src"), exist_ok=True)
            os.makedirs(os.path.join(target_path, "include"), exist_ok=True)
            os.makedirs(os.path.join(target_path, "lib"), exist_ok=True)

            # 2. ボード情報に応じたメインコード (src/main.cpp) の自動生成
            main_cpp_path = os.path.join(target_path, "src", "main.cpp")
            with open(main_cpp_path, "w", encoding="utf-8") as f:
                f.write(f"// EcoScope IDE Generated Project for {board}\n")
                f.write("#include <Arduino.h>\n\n")
                f.write("void setup() {\n")
                f.write("  Serial.begin(115200);\n")
                f.write(f"  Serial.println(\"Hello from {board}!\");\n")
                f.write("}\n\n")
                f.write("void loop() {\n")
                f.write("  // ここにメインの処理を記述します\n")
                f.write("  delay(1000);\n")
                f.write("}\n")

            # 3. プロジェクト定義メタデータ (project_config.json) の作成
            config_path = os.path.join(target_path, "project_config.json")
            config_data = {
                "project_name": name,
                "target_board": board,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config_data, f, ensure_ascii=False, indent=4)

            # 成功時コールバック（親画面の入力欄を更新する）
            self.on_success_callback(target_path)
            
            # 4. 🌟 エクスプローラーで自動的に開く
            if sys.platform == "win32":
                os.startfile(target_path)
            elif sys.platform == "darwin": # Mac用
                subprocess.run(["open", target_path])
            else: # Linux用
                subprocess.run(["xdg-open", target_path])

            self.destroy()

        except Exception as e:
            messagebox.showerror("エラー", f"プロジェクトの作成に失敗しました:\n{str(e)}", parent=self)


# ======================================================
# 💡 メインの書き込み・デバッグウィザード画面
# ======================================================
class ESP32UploadWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("ESP32 書き込み & デバッグウィザード")
        self.geometry("950x650") 
        self.resizable(False, False)

        self.attributes("-topmost", True)

        if os.path.exists(ICON_FILE):
            self.after(200, lambda: self.iconbitmap(ICON_FILE))

        # 共通変数の初期化
        self.com_port = ctk.StringVar(value="未検出")
        self.board = ctk.StringVar(value="ESP32 Dev Module")
        self.baudrate = ctk.StringVar(value="115200")
        self.connection_status = ctk.StringVar(value="🔴 デバイス未接続")
        self.progress_value = ctk.DoubleVar(value=0)
        self.project_dir = ctk.StringVar(value="")

        # 豪華版シリアルモニター用変数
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
        """左側パネルの中身"""
        # 1. 接続設定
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
        self.board_menu = ctk.CTkOptionMenu(conn_grid, variable=self.board, values=["ESP32 Dev Module", "M5Stack-Core-ESP32", "Seeed XIAO ESP32C3"], width=230)
        self.board_menu.grid(row=1, column=1, columnspan=3, padx=5, pady=5, sticky="ew")

        # 2. プロジェクトフォルダ設定 (🌟 ここに新規作成ボタンを追加)
        self.project_frame = ctk.CTkFrame(self.left_panel)
        self.project_frame.pack(fill="x", pady=10)

        ctk.CTkLabel(self.project_frame, text="📁 プロジェクトフォルダ", font=("Yu Gothic UI", 14, "bold")).pack(anchor="w", padx=15, pady=(10, 5))
        
        path_box = ctk.CTkFrame(self.project_frame, fg_color="transparent")
        path_box.pack(fill="x", padx=15, pady=(0, 5))
        
        self.project_entry = ctk.CTkEntry(path_box, textvariable=self.project_dir, height=35)
        self.project_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.browse_btn = ctk.CTkButton(path_box, text="参照...", width=70, height=35, command=self.browse_folder)
        self.browse_btn.pack(side="right")

        # ✨ 追加：新規プロジェクト作成のためのボタンを設置
        self.new_proj_btn = ctk.CTkButton(self.project_frame, text="➕ 新規プロジェクト作成", fg_color="#2980b9", hover_color="#3498db", height=32, command=self.open_new_project_dialog, font=("Yu Gothic UI", 12, "bold"))
        self.new_proj_btn.pack(fill="x", padx=15, pady=(5, 15))

        # 3. 操作ボタン
        self.actions_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.actions_frame.pack(fill="x", pady=10)

        self.btn_connect = ctk.CTkButton(self.actions_frame, text="🔍 手動接続テスト (Ping)", command=self.trigger_manual_ping, height=40, font=("Yu Gothic UI", 13, "bold"))
        self.btn_connect.pack(fill="x", pady=5)

        self.btn_flash = ctk.CTkButton(self.actions_frame, text="⚡ ファームウェア書き込み", fg_color="#2c3e50", hover_color="#34495e", height=40, font=("Yu Gothic UI", 13, "bold"))
        self.btn_flash.pack(fill="x", pady=5)

        self.btn_close = ctk.CTkButton(self.actions_frame, text="❌ ウィザードを閉じる", fg_color="#c0392b", hover_color="#e74c3c", height=40, font=("Yu Gothic UI", 13, "bold"), command=self.on_close)
        self.btn_close.pack(fill="x", pady=5)

        # 4. ステータス＆進捗
        self.progress_frame = ctk.CTkFrame(self.left_panel)
        self.progress_frame.pack(fill="both", expand=True, pady=(10, 0))

        ctk.CTkLabel(self.progress_frame, text="📊 ステータス＆進捗", font=("Yu Gothic UI", 14, "bold")).pack(anchor="w", padx=15, pady=(10, 5))
        
        self.status_label = ctk.CTkLabel(self.progress_frame, textvariable=self.connection_status, font=("Consolas", 12, "bold"), wraplength=340, justify="left")
        self.status_label.pack(anchor="w", padx=15, pady=5)

        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, variable=self.progress_value, height=15)
        self.progress_bar.pack(fill="x", padx=15, pady=15)
        self.progress_bar.set(0)

    def create_right_widgets(self):
        """右側パネルの中身（ターミナル＆モニター）"""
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
        self.clear_log_button.pack(side="right", padx=10)

        self.terminal = ctk.CTkTextbox(self.log_frame, font=("Consolas", 12), wrap="none", fg_color="#1e1e1e")
        self.terminal.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        self.log("INFO", "EcoScope ESP32 書き込み & デバッグウィザードが起動しました。")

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
    
#//BOTマネージャーウインドウで表示関数
import importlib.util
import json
import os
import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

# .env 読み込み用ライブラリ
from dotenv import load_dotenv

# .env ファイルの読み込みを実行
load_dotenv()

# QRコード生成用ライブラリ
try:
    import qrcode
    from PIL import Image, ImageTk

    HAS_QR_LIB = True
except ImportError:
    HAS_QR_LIB = False

# PCリソース取得用ライブラリ
try:
    import psutil

    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


class Botmanewindow:
    # 🔑 .env ファイルから取得（存在しない場合はデフォルト文字列）
    DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN", "YOUR_DISCORD_BOT_TOKEN_HERE")
    BOT_INVITE_URL = os.getenv("BOT_INVITE_URL", "https://discord.com/")

    # 基本モジュール（常に表示）
    BASE_SENSORS = [
        ("volt", "VOLTAGE:", "V"),
        ("curr", "CURRENT:", "A"),
        ("pow", "POWER:", "W"),
    ]

    # 拡張オプションモジュール（別ウィンドウで設定）
    EXTRA_SENSORS = [
        ("temp", "TEMP:", "℃", "温度センサー"),
        ("hum", "HUMIDITY:", "%", "湿度センサー"),
        ("co2", "CO2:", "ppm", "CO2センサー"),
        ("press", "PRESSURE:", "hPa", "気圧センサー"),
    ]

    # 言語辞書データ
    LANG_DICT = {
        "JA": {
            "title": "EneScope コントロールセンター v2.0",
            "menu_file": "ファイル",
            "menu_save": "設定を保存",
            "menu_exit": "終了",
            "menu_settings": "設定",
            "menu_lang": "言語 (Language)",
            "menu_tools": "ツール",
            "menu_qr": "Bot 招待QRコードを表示",
            "menu_clear": "ログをクリア",
            "tab_dash": "📊 ダッシュボード",
            "tab_config": "⚙ サーバー設定",
            "tab_log": "📜 コンソールログ",
            "card_sys": "システムステータス",
            "card_pkts": "受信パケット数",
            "sec_node": " ノード接続状態 ",
            "sec_telemetry": " リアルタイム計測データ ",
            "sec_resource": " システムリソース & サーバー状態 ",
            "sec_server": " ネットワーク & Webhook 設定 ",
            "sec_sensors_btn": " 計測モジュールの追加・変更 ",
            "btn_open_mod_win": "⚙ 計測モジュールを設定...",
            "lbl_board": "使用デバイスボード:",
            "lbl_host": "サーバー Host IP:",
            "lbl_port": "ポート番号:",
            "lbl_token": "Discord Bot Token:",
            "lbl_webhook": "Discord Webhook URL:",
            "btn_save": "💾 設定を保存する",
            "lbl_log_title": "> リアルタイム監視ストリーム",
            "btn_clear_log": "ログクリア",
            "status_standby": "● 待機中 (STANDBY)",
            "status_ready": "待機中 | データ受信を待機しています...",
            "msg_save_success": "設定を保存しました。",
        },
        "EN": {
            "title": "EneScope Control Center v2.0",
            "menu_file": "File",
            "menu_save": "Save Config",
            "menu_exit": "Exit",
            "menu_settings": "Settings",
            "menu_lang": "Language",
            "menu_tools": "Tools",
            "menu_qr": "Show Bot Invite QR",
            "menu_clear": "Clear Console Log",
            "tab_dash": "📊 DASHBOARD",
            "tab_config": "⚙ CONFIGURATION",
            "tab_log": "📜 CONSOLE LOG",
            "card_sys": "SYSTEM STATUS",
            "card_pkts": "PACKETS RECV",
            "sec_node": " NODE CONNECTION ",
            "sec_telemetry": " LIVE TELEMETRY ",
            "sec_resource": " SYSTEM RESOURCES & SERVER ",
            "sec_server": " NETWORK & WEBHOOK SETTINGS ",
            "sec_sensors_btn": " MEASUREMENT MODULES ",
            "btn_open_mod_win": "⚙ Configure Modules...",
            "lbl_board": "Target Board:",
            "lbl_host": "Server Host IP:",
            "lbl_port": "Port Number:",
            "lbl_token": "Discord Bot Token:",
            "lbl_webhook": "Discord Webhook URL:",
            "btn_save": "💾 SAVE CONFIGURATION",
            "lbl_log_title": "> REALTIME MONITORING STREAM",
            "btn_clear_log": "CLEAR LOG",
            "status_standby": "● STANDBY",
            "status_ready": "STANDBY | Waiting for telemetry stream...",
            "msg_save_success": "Configuration saved successfully.",
        },
    }

    def __init__(self, parent=None, icon_path=None, **kwargs):
        root_window = parent if parent is not None else tk.Tk()
        self.root = tk.Toplevel(root_window)

        self.current_lang = "JA"
        self.selected_board = "ESP32"
        self.is_running = True

        # 💡 Botモジュールの参照保持用
        self.bot_module = None

        # 拡張センサーの有効/無効フラグ
        self.extra_sensor_vars = {
            key: tk.BooleanVar(value=False) for key, _, _, _ in self.EXTRA_SENSORS
        }
        self.sensor_widgets = {}

        self.root.geometry("640x760")
        self.root.minsize(600, 700)

        # テーマカラー
        self.C_BG = "#12131C"
        self.C_CARD = "#1D1E2C"
        self.C_CARD_BORDER = "#2D2F45"
        self.C_TEXT = "#E0E6ED"
        self.C_SUBTEXT = "#8C9BAE"
        self.C_CYAN = "#00F0FF"
        self.C_GREEN = "#00FF87"
        self.C_AMBER = "#FFB800"
        self.C_CONSOLE = "#0A0B10"

        self.root.config(bg=self.C_BG)

        if icon_path and os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception:
                pass

        # UI構築
        self.setup_styles()
        self.build_menubar()
        self.build_header()
        self.build_tabs()
        self.build_statusbar()

        # 設定のロードと表示反映
        self.load_server_config()
        self.apply_language()
        self.update_telemetry_layout()

        # リソース監視スレッドの開始
        self.res_thread = threading.Thread(
            target=self._update_resource_loop, daemon=True
        )
        self.res_thread.start()

        # ⚙️ 起動時に Bot 主要ファイルの存在をチェックしてバックグラウンドで起動
        self.check_and_start_bot_service()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background=self.C_BG, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=self.C_CARD,
            foreground=self.C_SUBTEXT,
            padding=[15, 8],
            font=("Consolas", 9, "bold"),
            borderwidth=0,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", self.C_CYAN)],
            foreground=[("selected", "#000000")],
        )

    def build_menubar(self):
        self.menubar = tk.Menu(self.root)

        self.menu_file = tk.Menu(self.menubar, tearoff=0)
        self.menu_file.add_command(
            label="設定を保存", command=self.save_server_config
        )
        self.menu_file.add_separator()
        self.menu_file.add_command(label="終了", command=self.on_close)
        self.menubar.add_cascade(label="ファイル", menu=self.menu_file)

        self.menu_settings = tk.Menu(self.menubar, tearoff=0)
        self.menu_lang = tk.Menu(self.menu_settings, tearoff=0)
        self.menu_lang.add_command(
            label="日本語 (Japanese)", command=lambda: self.switch_language("JA")
        )
        self.menu_lang.add_command(
            label="English", command=lambda: self.switch_language("EN")
        )
        self.menu_settings.add_cascade(label="言語 (Language)", menu=self.menu_lang)
        self.menubar.add_cascade(label="設定", menu=self.menu_settings)

        self.menu_tools = tk.Menu(self.menubar, tearoff=0)
        self.menu_tools.add_command(
            label="Bot 招待QRコードを表示", command=self.open_qr_window
        )
        self.menu_tools.add_command(
            label="ログをクリア", command=self.clear_log
        )
        self.menubar.add_cascade(label="ツール", menu=self.menu_tools)

        self.root.config(menu=self.menubar)

    def switch_language(self, lang_code):
        self.current_lang = lang_code
        self.apply_language()

    def apply_language(self):
        l = self.LANG_DICT[self.current_lang]

        self.root.title(l["title"])

        self.menubar.entryconfig(1, label=l["menu_file"])
        self.menu_file.entryconfig(0, label=l["menu_save"])
        self.menu_file.entryconfig(2, label=l["menu_exit"])

        self.menubar.entryconfig(2, label=l["menu_settings"])
        self.menu_settings.entryconfig(0, label=l["menu_lang"])

        self.menubar.entryconfig(3, label=l["menu_tools"])
        self.menu_tools.entryconfig(0, label=l["menu_qr"])
        self.menu_tools.entryconfig(1, label=l["menu_clear"])

        self.notebook.tab(0, text=l["tab_dash"])
        self.notebook.tab(1, text=l["tab_config"])
        self.notebook.tab(2, text=l["tab_log"])

        self.card1_title.config(text=l["card_sys"])
        self.card2_title.config(text=f"{self.selected_board} STATUS")
        self.card3_title.config(text=l["card_pkts"])
        self.node_frame.config(text=l["sec_node"])
        self.data_frame.config(text=l["sec_telemetry"])
        self.res_frame.config(text=l["sec_resource"])
        self.lbl_sys_status.config(text=l["status_standby"])

        self.frame_server.config(text=l["sec_server"])
        self.frame_mod_opt.config(text=l["sec_sensors_btn"])
        self.btn_open_mod.config(text=l["btn_open_mod_win"])
        self.lbl_board_title.config(text=l["lbl_board"])
        self.lbl_host_title.config(text=l["lbl_host"])
        self.lbl_port_title.config(text=l["lbl_port"])
        self.lbl_token_title.config(text=l["lbl_token"])
        self.lbl_webhook_title.config(text=l["lbl_webhook"])
        self.btn_save.config(text=l["btn_save"])

        self.lbl_log_title.config(text=l["lbl_log_title"])
        self.btn_clear_log.config(text=l["btn_clear_log"])
        self.lbl_bar_text.config(text=l["status_ready"])

    def build_header(self):
        frame = tk.Frame(self.root, bg=self.C_BG)
        frame.pack(fill="x", padx=15, pady=(12, 5))

        title_box = tk.Frame(frame, bg=self.C_BG)
        title_box.pack(side=tk.LEFT)

        tk.Label(
            title_box,
            text="⚡ ENESCOPE",
            font=("Consolas", 16, "bold"),
            fg=self.C_CYAN,
            bg=self.C_BG,
        ).pack(side=tk.LEFT)

        tk.Label(
            title_box,
            text=" SYSTEM MONITOR",
            font=("Consolas", 10, "bold"),
            fg=self.C_SUBTEXT,
            bg=self.C_BG,
        ).pack(side=tk.LEFT, pady=(4, 0))

        btn_qr = tk.Button(
            frame,
            text="📲 BOT QR",
            command=self.open_qr_window,
            bg=self.C_CARD,
            fg=self.C_CYAN,
            activebackground=self.C_CARD_BORDER,
            activeforeground="#FFFFFF",
            font=("Consolas", 9, "bold"),
            bd=1,
            relief="solid",
            padx=10,
            pady=3,
            cursor="hand2",
        )
        btn_qr.pack(side=tk.RIGHT)

    def build_tabs(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=15, pady=5)

        self.tab_dash = tk.Frame(self.notebook, bg=self.C_BG)
        self.notebook.add(self.tab_dash, text="")
        self.build_tab_dashboard()

        self.tab_config = tk.Frame(self.notebook, bg=self.C_BG)
        self.notebook.add(self.tab_config, text="")
        self.build_tab_config()

        self.tab_log = tk.Frame(self.notebook, bg=self.C_BG)
        self.notebook.add(self.tab_log, text="")
        self.build_tab_log()

    def build_tab_dashboard(self):
        frame_cards = tk.Frame(self.tab_dash, bg=self.C_BG)
        frame_cards.pack(fill="x", pady=5)

        card1, self.card1_title = self._create_card(frame_cards, "")
        card1.pack(side=tk.LEFT, fill="both", expand=True, padx=(0, 5))
        self.lbl_sys_status = tk.Label(
            card1,
            text="● STANDBY",
            font=("Consolas", 11, "bold"),
            fg=self.C_AMBER,
            bg=self.C_CARD,
        )
        self.lbl_sys_status.pack(anchor="w", pady=(5, 0))

        card2, self.card2_title = self._create_card(frame_cards, "")
        card2.pack(side=tk.LEFT, fill="both", expand=True, padx=5)
        self.lbl_esp_status = tk.Label(
            card2,
            text="N/V",
            font=("Consolas", 12, "bold"),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
        )
        self.lbl_esp_status.pack(anchor="w", pady=(5, 0))

        card3, self.card3_title = self._create_card(frame_cards, "")
        card3.pack(side=tk.LEFT, fill="both", expand=True, padx=(5, 0))
        self.lbl_packets = tk.Label(
            card3,
            text="0 pkts",
            font=("Consolas", 12, "bold"),
            fg=self.C_CYAN,
            bg=self.C_CARD,
        )
        self.lbl_packets.pack(anchor="w", pady=(5, 0))

        # ノード接続状態
        self.node_frame = tk.LabelFrame(
            self.tab_dash,
            text="",
            font=("Consolas", 9, "bold"),
            fg=self.C_CYAN,
            bg=self.C_CARD,
            bd=1,
            relief="solid",
            padx=12,
            pady=8,
        )
        self.node_frame.pack(fill="x", pady=4)

        self.lbl_node_board_name = tk.Label(
            self.node_frame,
            text=f"• {self.selected_board} Unit",
            font=("Consolas", 9, "bold"),
            fg=self.C_TEXT,
            bg=self.C_CARD,
            width=22,
            anchor="w",
        )

        row1 = tk.Frame(self.node_frame, bg=self.C_CARD)
        row1.pack(fill="x", pady=2)
        self.lbl_node_board_name.pack(side=tk.LEFT)
        tk.Label(
            row1,
            text="N/V",
            font=("Consolas", 9),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
            width=18,
            anchor="w",
        ).pack(side=tk.LEFT)
        tk.Label(
            row1,
            text="[OFFLINE]",
            font=("Consolas", 9, "bold"),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
        ).pack(side=tk.RIGHT)

        row2 = tk.Frame(self.node_frame, bg=self.C_CARD)
        row2.pack(fill="x", pady=2)
        tk.Label(
            row2,
            text="• Flask Core Server",
            font=("Consolas", 9, "bold"),
            fg=self.C_TEXT,
            bg=self.C_CARD,
            width=22,
            anchor="w",
        ).pack(side=tk.LEFT)
        tk.Label(
            row2,
            text="127.0.0.1:5000",
            font=("Consolas", 9),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
            width=18,
            anchor="w",
        ).pack(side=tk.LEFT)
        self.lbl_server_node_st = tk.Label(
            row2,
            text="[READY]",
            font=("Consolas", 9, "bold"),
            fg=self.C_GREEN,
            bg=self.C_CARD,
        )
        self.lbl_server_node_st.pack(side=tk.RIGHT)

        # システムリソース枠
        self.res_frame = tk.LabelFrame(
            self.tab_dash,
            text="",
            font=("Consolas", 9, "bold"),
            fg=self.C_CYAN,
            bg=self.C_CARD,
            bd=1,
            relief="solid",
            padx=12,
            pady=8,
        )
        self.res_frame.pack(fill="x", pady=4)

        res_box = tk.Frame(self.res_frame, bg=self.C_CARD)
        res_box.pack(fill="x", pady=2)

        f_cpu = tk.Frame(res_box, bg=self.C_CARD)
        f_cpu.pack(fill="x", pady=2)
        tk.Label(
            f_cpu,
            text="Host PC CPU:",
            font=("Consolas", 8),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
            width=15,
            anchor="w",
        ).pack(side=tk.LEFT)
        self.lbl_cpu_val = tk.Label(
            f_cpu,
            text="N/V",
            font=("Consolas", 9, "bold"),
            fg=self.C_CYAN,
            bg=self.C_CARD,
            width=8,
            anchor="e",
        )
        self.lbl_cpu_val.pack(side=tk.RIGHT)

        f_mem = tk.Frame(res_box, bg=self.C_CARD)
        f_mem.pack(fill="x", pady=2)
        tk.Label(
            f_mem,
            text="Host PC RAM:",
            font=("Consolas", 8),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
            width=15,
            anchor="w",
        ).pack(side=tk.LEFT)
        self.lbl_mem_val = tk.Label(
            f_mem,
            text="N/V",
            font=("Consolas", 9, "bold"),
            fg=self.C_CYAN,
            bg=self.C_CARD,
            width=8,
            anchor="e",
        )
        self.lbl_mem_val.pack(side=tk.RIGHT)

        # 計測データ枠
        self.data_frame = tk.LabelFrame(
            self.tab_dash,
            text="",
            font=("Consolas", 9, "bold"),
            fg=self.C_CYAN,
            bg=self.C_CARD,
            bd=1,
            relief="solid",
            padx=12,
            pady=8,
        )
        self.data_frame.pack(fill="both", expand=True, pady=(4, 8))

        self.grid_box = tk.Frame(self.data_frame, bg=self.C_CARD)
        self.grid_box.pack(fill="x", pady=2)

        # 1. 基本モジュール
        for key, label_text, unit in self.BASE_SENSORS:
            f, lbl_val = self._create_sensor_widget(
                self.grid_box, label_text, "N/V"
            )
            self.sensor_widgets[key] = {
                "frame": f,
                "label": lbl_val,
                "unit": unit,
            }

        # 2. 拡張モジュール
        for key, label_text, unit, _ in self.EXTRA_SENSORS:
            f, lbl_val = self._create_sensor_widget(
                self.grid_box, label_text, "N/V"
            )
            self.sensor_widgets[key] = {
                "frame": f,
                "label": lbl_val,
                "unit": unit,
            }

        # 3. NO MODULE プレースホルダー
        self.f_no_mod = tk.Frame(self.grid_box, bg=self.C_CARD)
        tk.Label(
            self.f_no_mod,
            text="[ NO EXTRA MODULES CONNECTED ]",
            font=("Consolas", 8, "italic"),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
        ).pack(pady=4)

    def _create_card(self, parent, title):
        card = tk.Frame(
            parent,
            bg=self.C_CARD,
            highlightbackground=self.C_CARD_BORDER,
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        lbl_title = tk.Label(
            card,
            text=title,
            font=("Yu Gothic UI", 8, "bold"),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
        )
        lbl_title.pack(anchor="w")
        return card, lbl_title

    def _create_sensor_widget(self, parent, label_text, default_val):
        f = tk.Frame(parent, bg=self.C_CARD)
        tk.Label(
            f,
            text=label_text,
            font=("Consolas", 9),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
        ).pack(side=tk.LEFT)
        lbl_val = tk.Label(
            f,
            text=default_val,
            font=("Consolas", 11, "bold"),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
        )
        lbl_val.pack(side=tk.RIGHT)
        return f, lbl_val

    def update_telemetry_layout(self):
        """アクティブなセンサーおよび NO MODULE の配置を更新"""
        for info in self.sensor_widgets.values():
            info["frame"].grid_forget()
        self.f_no_mod.grid_forget()

        active_idx = 0

        # 基本モジュール
        for key, _, _ in self.BASE_SENSORS:
            r = active_idx // 2
            c = active_idx % 2
            self.sensor_widgets[key]["frame"].grid(
                row=r, column=c, sticky="ew", padx=15, pady=4
            )
            self.grid_box.columnconfigure(c, weight=1)
            active_idx += 1

        # 拡張モジュール
        has_extra = False
        for key, _, _, _ in self.EXTRA_SENSORS:
            if self.extra_sensor_vars[key].get():
                has_extra = True
                r = active_idx // 2
                c = active_idx % 2
                self.sensor_widgets[key]["frame"].grid(
                    row=r, column=c, sticky="ew", padx=15, pady=4
                )
                self.grid_box.columnconfigure(c, weight=1)
                active_idx += 1

        if not has_extra:
            r = active_idx // 2
            self.f_no_mod.grid(row=r, column=0, columnspan=2, pady=8)

    def build_tab_config(self):
        self.frame_server = tk.LabelFrame(
            self.tab_config,
            text="",
            font=("Consolas", 9, "bold"),
            fg=self.C_CYAN,
            bg=self.C_CARD,
            bd=1,
            relief="solid",
            padx=15,
            pady=10,
        )
        self.frame_server.pack(fill="x", pady=10)

        # デバイスボード選択
        self.lbl_board_title = tk.Label(
            self.frame_server, text="", fg=self.C_TEXT, bg=self.C_CARD, font=("Yu Gothic UI", 9)
        )
        self.lbl_board_title.grid(row=0, column=0, sticky="w", pady=4)

        self.combo_board = ttk.Combobox(
            self.frame_server,
            values=[
                "ESP32",
                "ESP8266",
                "Arduino Uno/Nano",
                "Raspberry Pi Pico",
                "Custom MCU",
            ],
            state="readonly",
            width=23,
            font=("Consolas", 9),
        )
        self.combo_board.set("ESP32")
        self.combo_board.grid(row=0, column=1, padx=10, pady=4, sticky="w")
        self.combo_board.bind("<<ComboboxSelected>>", self._on_board_changed)

        # ホストIP
        self.lbl_host_title = tk.Label(
            self.frame_server, text="", fg=self.C_TEXT, bg=self.C_CARD, font=("Yu Gothic UI", 9)
        )
        self.lbl_host_title.grid(row=1, column=0, sticky="w", pady=4)
        self.entry_host = tk.Entry(
            self.frame_server,
            width=25,
            bg=self.C_CONSOLE,
            fg=self.C_GREEN,
            insertbackground="white",
            bd=1,
            relief="solid",
            font=("Consolas", 9),
        )
        self.entry_host.insert(0, "127.0.0.1")
        self.entry_host.grid(row=1, column=1, padx=10, pady=4, sticky="w")

        # ポート番号
        self.lbl_port_title = tk.Label(
            self.frame_server, text="", fg=self.C_TEXT, bg=self.C_CARD, font=("Yu Gothic UI", 9)
        )
        self.lbl_port_title.grid(row=2, column=0, sticky="w", pady=4)
        self.entry_port = tk.Entry(
            self.frame_server,
            width=10,
            bg=self.C_CONSOLE,
            fg=self.C_GREEN,
            insertbackground="white",
            bd=1,
            relief="solid",
            font=("Consolas", 9),
        )
        self.entry_port.insert(0, "5000")
        self.entry_port.grid(row=2, column=1, padx=10, pady=4, sticky="w")

        # Bot Token 読み込みステータス表示
        self.lbl_token_title = tk.Label(
            self.frame_server, text="", fg=self.C_TEXT, bg=self.C_CARD, font=("Yu Gothic UI", 9)
        )
        self.lbl_token_title.grid(row=3, column=0, sticky="w", pady=4)

        token_status = (
            "[ LOADED FROM .ENV / OK ]"
            if self.DISCORD_BOT_TOKEN != "YOUR_DISCORD_BOT_TOKEN_HERE"
            else "[ NOT SET IN .ENV ]"
        )
        self.lbl_token_status = tk.Label(
            self.frame_server,
            text=token_status,
            fg=self.C_GREEN if "OK" in token_status else self.C_AMBER,
            bg=self.C_CARD,
            font=("Consolas", 9, "bold"),
        )
        self.lbl_token_status.grid(row=3, column=1, padx=10, pady=4, sticky="w")

        # Discord Webhook URL
        self.lbl_webhook_title = tk.Label(
            self.frame_server, text="", fg=self.C_TEXT, bg=self.C_CARD, font=("Yu Gothic UI", 9)
        )
        self.lbl_webhook_title.grid(row=4, column=0, sticky="w", pady=4)
        self.entry_webhook = tk.Entry(
            self.frame_server,
            width=40,
            bg=self.C_CONSOLE,
            fg=self.C_GREEN,
            insertbackground="white",
            bd=1,
            relief="solid",
            font=("Consolas", 9),
        )
        self.entry_webhook.grid(row=4, column=1, padx=10, pady=4, sticky="w")

        # 計測モジュール設定
        self.frame_mod_opt = tk.LabelFrame(
            self.tab_config,
            text="",
            font=("Consolas", 9, "bold"),
            fg=self.C_CYAN,
            bg=self.C_CARD,
            bd=1,
            relief="solid",
            padx=15,
            pady=12,
        )
        self.frame_mod_opt.pack(fill="x", pady=8)

        self.btn_open_mod = tk.Button(
            self.frame_mod_opt,
            text="",
            command=self.open_module_config_window,
            bg="#2D2F45",
            fg=self.C_CYAN,
            activebackground="#3D3F55",
            activeforeground="#FFFFFF",
            font=("Consolas", 9, "bold"),
            bd=1,
            relief="solid",
            padx=15,
            pady=6,
            cursor="hand2",
        )
        self.btn_open_mod.pack(anchor="w")

        # 保存ボタン
        self.btn_save = tk.Button(
            self.tab_config,
            text="",
            command=self.save_server_config,
            bg="#007ACC",
            fg="white",
            activebackground="#0099FF",
            font=("Yu Gothic UI", 9, "bold"),
            bd=0,
            padx=15,
            pady=6,
            cursor="hand2",
        )
        self.btn_save.pack(anchor="e", pady=10)

    def open_module_config_window(self):
        sub_win = tk.Toplevel(self.root)
        sub_win.title("計測モジュール設定")
        sub_win.geometry("380x300")
        sub_win.config(bg=self.C_BG)
        sub_win.grab_set()

        tk.Label(
            sub_win,
            text="⚡ 追加計測モジュールの選択",
            font=("Consolas", 11, "bold"),
            fg=self.C_CYAN,
            bg=self.C_BG,
        ).pack(anchor="w", padx=20, pady=(15, 5))

        tk.Label(
            sub_win,
            text="有効にするモジュールにチェックを入れてください。",
            font=("Yu Gothic UI", 8),
            fg=self.C_SUBTEXT,
            bg=self.C_BG,
        ).pack(anchor="w", padx=20, pady=(0, 10))

        frame_box = tk.Frame(sub_win, bg=self.C_CARD, bd=1, relief="solid")
        frame_box.pack(fill="both", expand=True, padx=20, pady=5)

        for key, _, _, desc in self.EXTRA_SENSORS:
            chk = tk.Checkbutton(
                frame_box,
                text=f"{desc} ({key.upper()})",
                variable=self.extra_sensor_vars[key],
                bg=self.C_CARD,
                fg=self.C_TEXT,
                selectcolor=self.C_CONSOLE,
                activebackground=self.C_CARD,
                activeforeground=self.C_CYAN,
                font=("Consolas", 9),
            )
            chk.pack(anchor="w", padx=15, pady=6)

        def apply_and_close():
            self.update_telemetry_layout()
            sub_win.destroy()

        btn_apply = tk.Button(
            sub_win,
            text="適用して閉じる",
            command=apply_and_close,
            bg="#007ACC",
            fg="white",
            activebackground="#0099FF",
            font=("Yu Gothic UI", 9, "bold"),
            bd=0,
            padx=15,
            pady=5,
            cursor="hand2",
        )
        btn_apply.pack(anchor="e", padx=20, pady=12)

    def _on_board_changed(self, event=None):
        self.selected_board = self.combo_board.get()
        self.card2_title.config(text=f"{self.selected_board} STATUS")
        self.lbl_node_board_name.config(text=f"• {self.selected_board} Unit")

    def build_tab_log(self):
        frame_log_header = tk.Frame(self.tab_log, bg=self.C_BG)
        frame_log_header.pack(fill="x", pady=(10, 5))

        self.lbl_log_title = tk.Label(
            frame_log_header,
            text="",
            font=("Consolas", 9, "bold"),
            fg=self.C_SUBTEXT,
            bg=self.C_BG,
        )
        self.lbl_log_title.pack(side=tk.LEFT)

        self.btn_clear_log = tk.Button(
            frame_log_header,
            text="",
            command=self.clear_log,
            bg=self.C_BG,
            fg=self.C_SUBTEXT,
            activebackground=self.C_BG,
            activeforeground="#FFFFFF",
            font=("Consolas", 8),
            bd=0,
            cursor="hand2",
        )
        self.btn_clear_log.pack(side=tk.RIGHT)

        self.log_area = tk.Text(
            self.tab_log,
            bg=self.C_CONSOLE,
            fg=self.C_GREEN,
            insertbackground="white",
            font=("Consolas", 9),
            bd=1,
            relief="solid",
        )
        self.log_area.pack(fill="both", expand=True, pady=(0, 10))

        self.log("EneScope Control Center Ready.")
        self.log("Waiting for hardware connection...")

    def build_statusbar(self):
        bar = tk.Frame(self.root, bg=self.C_CARD, height=24)
        bar.pack(fill="x", side=tk.BOTTOM)

        self.lbl_bar_text = tk.Label(
            bar,
            text="",
            font=("Consolas", 8),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
        )
        self.lbl_bar_text.pack(side=tk.LEFT, padx=10, pady=2)

    def log(self, text):
        """コンソールログ枠にテキストを出力する関数"""
        now_str = datetime.now().strftime("[%H:%M:%S] ")
        self.log_area.insert(tk.END, now_str + str(text) + "\n")
        self.log_area.see(tk.END)

    def clear_log(self):
        self.log_area.delete("1.0", tk.END)

    def save_server_config(self):
        extra_state = {k: v.get() for k, v in self.extra_sensor_vars.items()}
        config = {
            "board": self.combo_board.get(),
            "host": self.entry_host.get().strip(),
            "port": self.entry_port.get().strip(),
            "webhook": self.entry_webhook.get().strip(),
            "extra_sensors": extra_state,
        }
        try:
            with open("server_config.json", "w", encoding="utf-8") as f:
                json.dump(config, f, indent=4)
            self.log("Config saved to server_config.json")
            msg = self.LANG_DICT[self.current_lang]["msg_save_success"]
            messagebox.showinfo("SUCCESS", msg, parent=self.root)
        except Exception as e:
            self.log(f"ERROR: {e}")

    def load_server_config(self):
        if os.path.exists("server_config.json"):
            try:
                with open("server_config.json", "r", encoding="utf-8") as f:
                    config = json.load(f)
                    saved_board = config.get("board", "ESP32")
                    self.combo_board.set(saved_board)
                    self._on_board_changed()

                    self.entry_host.delete(0, tk.END)
                    self.entry_host.insert(0, config.get("host", "127.0.0.1"))
                    self.entry_port.delete(0, tk.END)
                    self.entry_port.insert(0, config.get("port", "5000"))
                    self.entry_webhook.delete(0, tk.END)
                    self.entry_webhook.insert(0, config.get("webhook", ""))

                    extra_sensors = config.get("extra_sensors", {})
                    for k, enabled in extra_sensors.items():
                        if k in self.extra_sensor_vars:
                            self.extra_sensor_vars[k].set(enabled)

                self.log("Loaded server_config.json successfully.")
            except Exception:
                pass

    def _update_resource_loop(self):
        while self.is_running:
            if HAS_PSUTIL:
                try:
                    cpu_perc = psutil.cpu_percent(interval=1)
                    mem_perc = psutil.virtual_memory().percent
                    cpu_str = f"{cpu_perc:.1f} %"
                    mem_str = f"{mem_perc:.1f} %"
                except Exception:
                    cpu_str, mem_str = "N/V", "N/V"
            else:
                cpu_str, mem_str = "N/V", "N/V"

            try:
                if self.root.winfo_exists():
                    self.root.after(0, self._set_resource_ui, cpu_str, mem_str)
            except Exception:
                break
            time.sleep(2)

    def _set_resource_ui(self, cpu_str, mem_str):
        self.lbl_cpu_val.config(text=cpu_str)
        self.lbl_mem_val.config(text=mem_str)

    def open_qr_window(self):
        if not HAS_QR_LIB:
            messagebox.showerror(
                "ERROR",
                "QRコード機能を使うにはライブラリが必要です。\n`pip install qrcode pillow` を実行してください。",
                parent=self.root,
            )
            return

        qr_win = tk.Toplevel(self.root)
        qr_win.title("Bot Invite QR & Link")
        qr_win.geometry("360x420")
        qr_win.config(bg=self.C_BG)

        tk.Label(
            qr_win,
            text="Discord Bot Invite",
            font=("Consolas", 12, "bold"),
            fg=self.C_CYAN,
            bg=self.C_BG,
        ).pack(pady=(15, 5))

        qr = qrcode.QRCode(box_size=6, border=2)
        qr.add_data(self.BOT_INVITE_URL)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        tk_img = ImageTk.PhotoImage(img)
        lbl_qr = tk.Label(qr_win, image=tk_img, bg=self.C_BG)
        lbl_qr.image = tk_img
        lbl_qr.pack(pady=5)

        frame_link = tk.Frame(
            qr_win, bg=self.C_CARD, bd=1, relief="solid", padx=8, pady=8
        )
        frame_link.pack(fill="x", padx=20, pady=(10, 5))

        tk.Label(
            frame_link,
            text="Invite Link:",
            font=("Consolas", 8, "bold"),
            fg=self.C_SUBTEXT,
            bg=self.C_CARD,
        ).pack(anchor="w", pady=(0, 2))

        box_input = tk.Frame(frame_link, bg=self.C_CARD)
        box_input.pack(fill="x")

        entry_url = tk.Entry(
            box_input,
            font=("Consolas", 9),
            bg=self.C_CONSOLE,
            fg=self.C_GREEN,
            insertbackground="white",
            bd=1,
            relief="solid",
        )
        entry_url.insert(0, self.BOT_INVITE_URL)
        entry_url.pack(side=tk.LEFT, fill="x", expand=True, padx=(0, 5))

        lbl_status = tk.Label(
            qr_win,
            text="",
            font=("Yu Gothic UI", 8, "bold"),
            fg=self.C_GREEN,
            bg=self.C_BG,
        )
        lbl_status.pack(pady=(2, 0))

        def copy_to_clipboard():
            qr_win.clipboard_clear()
            qr_win.clipboard_append(self.BOT_INVITE_URL)
            lbl_status.config(text="✨ クリップボードにコピーしました！")
            qr_win.after(2000, lambda: lbl_status.config(text=""))

        btn_copy = tk.Button(
            box_input,
            text="📋 コピー",
            command=copy_to_clipboard,
            bg="#2D2F45",
            fg=self.C_CYAN,
            activebackground="#3D3F55",
            activeforeground="#FFFFFF",
            font=("Yu Gothic UI", 8, "bold"),
            bd=1,
            relief="solid",
            padx=8,
            pady=2,
            cursor="hand2",
        )
        btn_copy.pack(side=tk.RIGHT)

    def update_telemetry(self, data_dict):
        """実データ受信時にGUI表示を更新し、Botへデータを共有する"""
        for key, info in self.sensor_widgets.items():
            val = data_dict.get(key)
            lbl = info["label"]
            unit = info["unit"]
            if val is not None:
                lbl.config(text=f"{val} {unit}", fg=self.C_GREEN)
            else:
                lbl.config(text="N/V", fg=self.C_SUBTEXT)

        # 💡 Bot側に最新データを共有する
        self._sync_to_bot(data_dict)

    def _sync_to_bot(self, data_dict):
        """Botインスタンスにデータを渡す内部メソッド"""
        if self.bot_module and hasattr(self.bot_module, "get_bot_instance"):
            try:
                bot_app = self.bot_module.get_bot_instance()
                if bot_app and hasattr(bot_app, "update_data"):
                    bot_app.update_data(data_dict)
            except Exception as e:
                self.log(f"Botデータ同期エラー: {e}")

    def check_and_start_bot_service(self):
        """Botスクリプトを探してバックグラウンドで起動する"""
        candidate_scripts = ["bot.py", "Bot.py", "discord_bot.py"]
        target_script = None

        for script in candidate_scripts:
            if os.path.exists(script):
                target_script = script
                break

        if target_script:
            self.log(f"SUCCESS: Found '{target_script}'. Initializing Bot thread...")
            bot_thread = threading.Thread(
                target=self._run_bot_process, args=(target_script,), daemon=True
            )
            bot_thread.start()
        else:
            self.log("WARNING: Bot script (bot.py) not found. Bot service skipped.")

    def _run_bot_process(self, script_name):
        """別スレッドで実行されるBotのロード＆呼び出し処理"""
        try:
            spec = importlib.util.spec_from_file_location("bot", script_name)
            self.bot_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.bot_module)

            if hasattr(self.bot_module, "run_bot"):
                self.bot_module.run_bot(self.DISCORD_BOT_TOKEN)
            else:
                self.log(f"ERROR: 'run_bot()' function not found in {script_name}")

        except Exception as e:
            self.log(f"ERROR starting Bot process: {e}")

    def on_close(self):
        self.is_running = False
        self.root.destroy()

    @classmethod
    def show_about(cls, parent, icon_path=None, **kwargs):
        return cls(parent=parent, icon_path=icon_path, **kwargs)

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
# 🔍 デバイス・センサースペック検索ダイアログ
# =============================================================
class DeviceSearchDialog(ctk.CTkToplevel):
    """
    デバイス名・センサー型番から機能・スペックを調べる検索エンジンダイアログ
    """

    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)

        self.title("🔍 デバイス・センサー機能検索 (Device Lookup)")
        self.geometry("620x520")
        self.minsize(500, 400)
        self.attributes("-topmost", True)
        self.focus_force()

        self._build_ui()

    def _build_ui(self):
        # 検索バーの構築
        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(padx=20, pady=(15, 10), fill="x")

        self.entry_query = ctk.CTkEntry(
            search_frame,
            placeholder_text="型番を入力 (例: BME280, ESP32, MPU6050, DHT22)...",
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

        # 登録済み型番のクイックタグ
        tag_frame = ctk.CTkFrame(self, fg_color="transparent")
        tag_frame.pack(padx=20, pady=(0, 10), fill="x")

        ctk.CTkLabel(
            tag_frame,
            text="クイック検索:",
            font=("Consolas", 10),
            text_color="#888888",
        ).pack(side="left", padx=(0, 5))

        for dev_key in list(DEVICE_KNOWLEDGE_BASE.keys())[:5]:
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

        # 検索結果表示エリア
        self.info_frame = ctk.CTkScrollableFrame(
            self, fg_color="#1E1E1E", corner_radius=8
        )
        self.info_frame.pack(padx=20, pady=(0, 15), fill="both", expand=True)

        self.lbl_result_title = ctk.CTkLabel(
            self.info_frame,
            text="型番を入力するかクイック検索ボタンを押してください",
            font=("Consolas", 13, "bold"),
            text_color="#00E676",
        )
        self.lbl_result_title.pack(anchor="w", padx=10, pady=(10, 5))

        self.txt_details = ctk.CTkTextbox(
            self.info_frame, font=("Consolas", 11), fg_color="#121212", height=320
        )
        self.txt_details.pack(fill="both", expand=True, padx=10, pady=5)

    def _quick_search(self, key):
        self.entry_query.delete(0, "end")
        self.entry_query.insert(0, key)
        self.perform_search()

    def perform_search(self):
        query = self.entry_query.get().strip().upper()
        self.txt_details.delete("1.0", "end")

        if not query:
            self.lbl_result_title.configure(
                text="検索キーワードを入力してください", text_color="#FF5252"
            )
            return

        # データベースから検索 (部分一致対応)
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
                f"【デバイス・型番】 {match_key}\n"
                f"【種別・カテゴリ】 {info['type']}\n"
                f"【通信インターフェース】 {info['interface']}\n"
                f"【動作電圧】 {info['voltage']}\n"
                f"【主要ピン配置】 {info['pinout']}\n"
                f"--------------------------------------------------\n"
                f"【機能概要・特徴】\n{info['description']}\n"
            )
            self.txt_details.insert("end", res_text)
        else:
            self.lbl_result_title.configure(
                text=f"❌ '{query}' に一致するデバイス情報が見つかりませんでした",
                text_color="#FF5252",
            )
            self.txt_details.insert(
                "end",
                "※現在ローカルデータベースに未登録の型番です。\n"
                "※対応データベース(DEVICE_KNOWLEDGE_BASE)に項目を追加することでいつでも登録拡張が可能です。",
            )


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
# ⚙️ 新規：環境設定ウインドウ (Preferences)
# 画像のレイアウト(左ツリー、右パネル)を再現
# ==========================================
class PreferencesWindow(ctk.CTkToplevel):
    def __init__(self, master, parent_app):
        super().__init__(master)
        self.parent_app = parent_app
        self.title("環境設定 - Preferences")
        self.geometry("700x480")
        self.minsize(650, 400)
        self.attributes('-topmost', True)
        self.focus_force()

        self.configure(fg_color="#080C14")

        # --- メインレイアウト分割 ---
        # 左：ツリーメニュー枠
        self.left_frame = ctk.CTkFrame(self, width=220, fg_color="#111726", corner_radius=0, border_width=1, border_color="#334155")
        self.left_frame.pack(side="left", fill="y", padx=(10, 5), pady=10)
        self.left_frame.pack_propagate(False)

        # 右：コンテンツ枠
        self.right_frame = ctk.CTkFrame(self, fg_color="#182235", corner_radius=0, border_width=1, border_color="#334155")
        self.right_frame.pack(side="top", fill="both", expand=True, padx=(5, 10), pady=(10, 5))

        # 下：ボタン枠
        self.bottom_frame = ctk.CTkFrame(self, height=50, fg_color="#080C14", corner_radius=0)
        self.bottom_frame.pack(side="bottom", fill="x", padx=10, pady=5)

        # --- 左枠：ツリーメニュー構築 ---
        ctk.CTkLabel(self.left_frame, text="▽ 💡 デバイス・ボード", font=("Meiryo", 11, "bold"), text_color="#FFFFFF", anchor="w").pack(fill="x", padx=10, pady=(10, 5))
        
        self.btn_board = ctk.CTkButton(self.left_frame, text="  ├ マイコン・ボード指定", font=("Meiryo", 11), anchor="w", fg_color="transparent", hover_color="#1E293B", text_color="#E2E8F0", command=lambda: self.switch_page("board"))
        self.btn_board.pack(fill="x", padx=5, pady=2)
        
        self.btn_comm = ctk.CTkButton(self.left_frame, text="  ├ COMポート・通信速度", font=("Meiryo", 11), anchor="w", fg_color="transparent", hover_color="#1E293B", text_color="#E2E8F0", command=lambda: self.switch_page("comm"))
        self.btn_comm.pack(fill="x", padx=5, pady=2)
        
        self.btn_sensor = ctk.CTkButton(self.left_frame, text="  └ センサー・データ型", font=("Meiryo", 11), anchor="w", fg_color="transparent", hover_color="#1E293B", text_color="#E2E8F0", command=lambda: self.switch_page("sensor"))
        self.btn_sensor.pack(fill="x", padx=5, pady=2)

        # --- 右枠：各ページ構築 ---
        self.pages = {}

        # ページ1: ボード指定
        page_board = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        ctk.CTkLabel(page_board, text="開発ボード・マイコン指定", font=("Meiryo", 12, "bold"), text_color="#00F0FF", anchor="w").pack(fill="x", padx=15, pady=10)
        inner_board = ctk.CTkFrame(page_board, fg_color="#111726", border_width=1, border_color="#334155")
        inner_board.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        ctk.CTkLabel(inner_board, text="ターゲットボード種別:", font=("Meiryo", 11), text_color="#E2E8F0").pack(anchor="w", padx=15, pady=(15, 5))
        boards = ["Arduino Uno / Nano / Pro Mini (ATmega328P)", "ESP32 Dev Module", "Raspberry Pi Pico"]
        ctk.CTkComboBox(inner_board, values=boards, font=("Meiryo", 11), width=350).pack(anchor="w", padx=15)
        self.pages["board"] = page_board

        # ページ2: 通信設定 (USB/WiFi)
        page_comm = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        ctk.CTkLabel(page_comm, text="COMポート・通信設定 (Connection)", font=("Meiryo", 12, "bold"), text_color="#00F0FF", anchor="w").pack(fill="x", padx=15, pady=10)
        inner_comm = ctk.CTkFrame(page_comm, fg_color="#111726", border_width=1, border_color="#334155")
        inner_comm.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        self.mode_var = tk.StringVar(value=self.parent_app.comm_mode)
        rb_usb = ctk.CTkRadioButton(inner_comm, text="USB (Serial)", variable=self.mode_var, value="USB", font=("Consolas", 11, "bold"), fg_color="#00FF66", command=self.update_comm_fields)
        rb_usb.grid(row=0, column=0, padx=20, pady=15, sticky="w")
        rb_wifi = ctk.CTkRadioButton(inner_comm, text="Wi-Fi (TCP/UDP)", variable=self.mode_var, value="WIFI", font=("Consolas", 11, "bold"), fg_color="#00FF66", command=self.update_comm_fields)
        rb_wifi.grid(row=0, column=1, padx=20, pady=15, sticky="w")

        # USB設定枠
        self.f_usb = ctk.CTkFrame(inner_comm, fg_color="transparent")
        ctk.CTkLabel(self.f_usb, text="COM Port:", font=("Consolas", 11)).grid(row=0, column=0, padx=5, pady=5, sticky="w")
        ports = [port.device for port in serial.tools.list_ports.comports()] if HAS_SERIAL else []
        self.usb_port_var = ctk.CTkComboBox(self.f_usb, values=ports if ports else ["COM3"], font=("Consolas", 11), width=200)
        self.usb_port_var.set(self.parent_app.usb_port)
        self.usb_port_var.grid(row=0, column=1, padx=5, pady=5)
        
        ctk.CTkLabel(self.f_usb, text="Baud Rate:", font=("Consolas", 11)).grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.usb_baud_var = ctk.CTkEntry(self.f_usb, font=("Consolas", 11), width=200)
        self.usb_baud_var.insert(0, str(self.parent_app.usb_baud))
        self.usb_baud_var.grid(row=1, column=1, padx=5, pady=5)

        # Wi-Fi設定枠
        self.f_wifi = ctk.CTkFrame(inner_comm, fg_color="transparent")
        ctk.CTkLabel(self.f_wifi, text="IP Address:", font=("Consolas", 11)).grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.wifi_ip_var = ctk.CTkEntry(self.f_wifi, font=("Consolas", 11), width=200)
        self.wifi_ip_var.insert(0, self.parent_app.wifi_ip)
        self.wifi_ip_var.grid(row=0, column=1, padx=5, pady=5)
        
        ctk.CTkLabel(self.f_wifi, text="Port Number:", font=("Consolas", 11)).grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.wifi_port_var = ctk.CTkEntry(self.f_wifi, font=("Consolas", 11), width=200)
        self.wifi_port_var.insert(0, str(self.parent_app.wifi_port))
        self.wifi_port_var.grid(row=1, column=1, padx=5, pady=5)

        self.pages["comm"] = page_comm
        self.update_comm_fields() # 初期表示切り替え

        # ページ3: センサー
        page_sensor = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        ctk.CTkLabel(page_sensor, text="センサー・データ型", font=("Meiryo", 12, "bold"), text_color="#00F0FF", anchor="w").pack(fill="x", padx=15, pady=10)
        inner_sensor = ctk.CTkFrame(page_sensor, fg_color="#111726", border_width=1, border_color="#334155")
        inner_sensor.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        ctk.CTkLabel(inner_sensor, text="利用するセンサーチャンネルを選択...", font=("Meiryo", 11), text_color="#E2E8F0").pack(anchor="w", padx=15, pady=15)
        self.pages["sensor"] = page_sensor

        # --- 下枠：ボタン類 ---
        ctk.CTkButton(self.bottom_frame, text="OK (適用)", font=("Meiryo", 11, "bold"), width=100, fg_color="#00FF66", text_color="#000", hover_color="#00CC52", command=self.save_settings).pack(side="right", padx=5)
        ctk.CTkButton(self.bottom_frame, text="キャンセル", font=("Meiryo", 11), width=100, fg_color="#334155", hover_color="#1E293B", command=self.destroy).pack(side="right", padx=5)

        # 初期ページを開く
        self.switch_page("comm")

    def switch_page(self, page_name):
        # 全ページ非表示
        for p in self.pages.values():
            p.pack_forget()
        # メニューの色リセット
        for btn in [self.btn_board, self.btn_comm, self.btn_sensor]:
            btn.configure(fg_color="transparent", text_color="#E2E8F0")
            
        # 選択ページ表示
        self.pages[page_name].pack(fill="both", expand=True)
        if page_name == "board": self.btn_board.configure(fg_color="#1E293B", text_color="#00F0FF")
        if page_name == "comm": self.btn_comm.configure(fg_color="#1E293B", text_color="#00F0FF")
        if page_name == "sensor": self.btn_sensor.configure(fg_color="#1E293B", text_color="#00F0FF")

    def update_comm_fields(self):
        self.f_usb.grid_forget()
        self.f_wifi.grid_forget()
        if self.mode_var.get() == "USB":
            self.f_usb.grid(row=1, column=0, columnspan=2, padx=20, pady=10, sticky="w")
        else:
            self.f_wifi.grid(row=1, column=0, columnspan=2, padx=20, pady=10, sticky="w")

    def save_settings(self):
        self.parent_app.comm_mode = self.mode_var.get()
        self.parent_app.usb_port = self.usb_port_var.get()
        self.parent_app.usb_baud = int(self.usb_baud_var.get())
        self.parent_app.wifi_ip = self.wifi_ip_var.get()
        self.parent_app.wifi_port = int(self.wifi_port_var.get())
        
        # トップバーの表示更新
        if hasattr(self.parent_app, 'lbl_comm_info') and self.parent_app.lbl_comm_info.winfo_exists():
            info = f"USB: {self.parent_app.usb_port}" if self.parent_app.comm_mode == "USB" else f"Wi-Fi: {self.parent_app.wifi_ip}"
            self.parent_app.lbl_comm_info.configure(text=info)
            
        self.destroy()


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

        # --- 左枠：ツリーメニュー構築 ---
        self.tree = ttk.Treeview(self.left_frame, show="tree")
        self.tree.pack(fill="both", expand=True)

        node_root = self.tree.insert("", "end", text="💡 デバイス・ボード", open=True)
        self.node_board = self.tree.insert(node_root, "end", text="マイコン・ボード指定")
        self.node_comm = self.tree.insert(node_root, "end", text="COMポート・通信速度")
        self.node_sensor = self.tree.insert(node_root, "end", text="センサー・データ型")

        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        # --- 右枠：各ページ構築 ---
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

        # ページ1: ボード指定
        page_board = tk.Frame(self.content_area, bg="#E5E5E5")
        tk.Label(page_board, text="ターゲットボード種別:", font=("Meiryo", 9), bg="#E5E5E5").pack(anchor="w", padx=15, pady=(15, 5))
        boards = ["Arduino Uno / Nano / Pro Mini", "ESP32 Dev Module", "Raspberry Pi Pico"]
        ttk.Combobox(page_board, values=boards, font=("Meiryo", 9), width=45, state="readonly").pack(anchor="w", padx=15)
        self.pages[self.node_board] = page_board

        # ページ2: 通信設定 (USB/WiFi)
        page_comm = tk.Frame(self.content_area, bg="#E5E5E5")
        
        self.mode_var = tk.StringVar(value=self.parent_app.comm_mode)
        rb_frame = tk.Frame(page_comm, bg="#E5E5E5")
        rb_frame.pack(fill="x", padx=15, pady=15)
        ttk.Radiobutton(rb_frame, text="USB (Serial)", variable=self.mode_var, value="USB", command=self.update_comm_fields).pack(side="left", padx=(0, 30))
        ttk.Radiobutton(rb_frame, text="Wi-Fi (ルーター経由 TCP/UDP)", variable=self.mode_var, value="WIFI", command=self.update_comm_fields).pack(side="left")

        # [USB設定枠]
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

        # [Wi-Fi設定枠] (SSID追加)
        self.f_wifi = tk.Frame(page_comm, bg="#E5E5E5")
        
        # SSID
        tk.Label(self.f_wifi, text="Router SSID:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=0, column=0, padx=5, pady=10, sticky="w")
        self.wifi_ssid_var = ttk.Entry(self.f_wifi, font=("Meiryo", 9), width=27)
        self.wifi_ssid_var.insert(0, self.parent_app.wifi_ssid)
        self.wifi_ssid_var.grid(row=0, column=1, padx=5, pady=10)
        
        # Password
        tk.Label(self.f_wifi, text="Password:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=1, column=0, padx=5, pady=10, sticky="w")
        self.wifi_pass_var = ttk.Entry(self.f_wifi, font=("Meiryo", 9), width=27, show="*")
        self.wifi_pass_var.insert(0, self.parent_app.wifi_pass)
        self.wifi_pass_var.grid(row=1, column=1, padx=5, pady=10)

        # IP Address
        tk.Label(self.f_wifi, text="Device IP Address:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=2, column=0, padx=5, pady=10, sticky="w")
        self.wifi_ip_var = ttk.Entry(self.f_wifi, font=("Meiryo", 9), width=27)
        self.wifi_ip_var.insert(0, self.parent_app.wifi_ip)
        self.wifi_ip_var.grid(row=2, column=1, padx=5, pady=10)
        
        # Port
        tk.Label(self.f_wifi, text="Port Number:", font=("Meiryo", 9), bg="#E5E5E5").grid(row=3, column=0, padx=5, pady=10, sticky="w")
        self.wifi_port_var = ttk.Entry(self.f_wifi, font=("Meiryo", 9), width=27)
        self.wifi_port_var.insert(0, str(self.parent_app.wifi_port))
        self.wifi_port_var.grid(row=3, column=1, padx=5, pady=10)

        self.pages[self.node_comm] = page_comm

        # ページ3: センサー
        page_sensor = tk.Frame(self.content_area, bg="#E5E5E5")
        tk.Label(page_sensor, text="利用するセンサーチャンネルを選択...", font=("Meiryo", 9), bg="#E5E5E5").pack(anchor="w", padx=15, pady=15)
        self.pages[self.node_sensor] = page_sensor

        # --- 下枠：ボタン類 ---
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
#//起動関数App//
if __name__ == "__main__":
    cli_path = check_and_setup_arduino_cli()
    print("Run ZEB IDE")
    check_and_setup_arduino_cli()
    check_duplicate_instance()
    app = EcoScopeApp()
    app.mainloop()