# 🔭 EcoScope IDE

<img width="500" height="302" alt="image" src="https://github.com/user-attachments/assets/f0889efe-85dd-4b2c-b671-d803c2f4bfa3" />

**マイコン開発 ✕ 建物エネルギーシミュレーション**
*1 本のアプリで、書いて・書き込んで・見て・シミュレートする。*

![version](https://img.shields.io/badge/%F0%9F%94%96%20VERSION-v3.00--Ultimate-00FFCC?style=flat-square&labelColor=101012)
![status](https://img.shields.io/badge/%F0%9F%8F%81%20STATUS-正式版-4CAF50?style=flat-square&labelColor=101012)
![platform](https://img.shields.io/badge/%F0%9F%92%BB%20PLATFORM-Windows-0078D6?style=flat-square&labelColor=101012)
![python](https://img.shields.io/badge/%F0%9F%90%8D%20PYTHON-3.15-3776AB?style=flat-square&labelColor=101012)
![ui](https://img.shields.io/badge/%F0%9F%8E%A8%20UI-CustomTkinter-FF8A65?style=flat-square&labelColor=101012)
![boards](https://img.shields.io/badge/%F0%9F%94%8C%20BOARDS-ESP32%20%7C%20Arduino%20%7C%20Pico-66BB6A?style=flat-square&labelColor=101012)
![lang](https://img.shields.io/badge/%F0%9F%8C%90%20LANG-日本語%20%2F%20EN-FFB300?style=flat-square&labelColor=101012)

![arduino](https://img.shields.io/badge/%F0%9F%9B%A0%20ARDUINO%20CLI-Auto%20Setup-00979D?style=flat-square&labelColor=101012)
![serial](https://img.shields.io/badge/%F0%9F%93%A1%20SERIAL-9600%20~%20921600-66BB6A?style=flat-square&labelColor=101012)
![weather](https://img.shields.io/badge/%F0%9F%8C%A6%20WEATHER-Open--Meteo-03A9F4?style=flat-square&labelColor=101012)
![zeb](https://img.shields.io/badge/%F0%9F%8F%A2%20SIM-ZEB%20%26%20Energy-FFB300?style=flat-square&labelColor=101012)
![excel](https://img.shields.io/badge/%F0%9F%93%8A%20EXPORT-Excel%20%28.xlsx%29-217346?style=flat-square&labelColor=101012)
![resolution](https://img.shields.io/badge/%E2%8F%B1%20RESOLUTION-1%20hour-9575CD?style=flat-square&labelColor=101012)

```text
 📝 書く   ➜   🔌 書き込む   ➜   📡 見る   ➜   🏢 シミュレート
 Editor        Upload/Debug      Monitor       Building Sim
                  一つの統合IDE化へ
```

> **マイコンの開発から、建物の省エネ・ZEB 検討まで。**
> EcoScope IDE 1 本で、つながります。

---

## 🌟 Features

| | 機能 | 何ができる？ |
|:-:|---|---|
| 📝 | **コードエディタ** | Arduino / C++ / Python を、複数タブで同時に編集 |
| 🔌 | **書き込みウィザード** | ボードを選んで、ESP32・Arduino・Pico へ書き込み |
| 📡 | **シリアルモニター** | 通信内容の表示と送信をその場で確認 |
| 📶 | **Wi-Fi 設定 & テスト** | マイコンの Wi-Fi 接続を設定して、すぐ確かめる |
| 📈 | **リアルタイム監視** | センサーの値をライブグラフで表示 |
| 🧮 | **計算機** | 科学計算・電気計算をアプリの中で |
| 🏢 | **建物シミュレーター** | 断熱・空調・太陽光・風力・蓄電池を 1 時間刻みで試算 |
| 🧩 | **拡張機能 API** | 機能を後から足せる仕組み（API v1） |

---

## 📝 コードエディタ
<img width="300" height="120" alt="image" src="https://github.com/user-attachments/assets/4e3ac0a6-21ae-4cbb-b733-5e2bed92d2bf" />

- **対応ファイル**: `.ino` ・ `.cpp` / `.h` ・ `.py`
- **複数タブ**で、同時に開いて編集
- **コードの折りたたみ**、行の操作、**シンボル一覧**で素早く移動

---

## 🔌 書き込み & デバッグ

**ESP32 書き込み & デバッグウィザード** で、ボードを選んで書き込みます。

<details>
<summary><b>🧲 対応ボード（クリックで開く）</b></summary>

| シリーズ | ボード |
|---|---|
| **ESP32** | Dev Module（汎用）・ S2 DevKit ・ S3 DevKit ・ C3 DevKit ・ ESP32-CAM |
| **Arduino** | Uno (R3) ・ Nano ・ Mega 2560 ・ Leonardo ・ Uno R4 Minima / WiFi ・ Nano ESP32 |
| **Raspberry Pi** | Pico（RP2040）・ Pico W |

</details>

- 書き込みは **Arduino CLI** で行います。見つからなければ **自動で取得・配置** します。

---

## 📡 監視 & 通信

| ツール | 内容 |
|---|---|
| **シリアルモニター** | ボーレート（9600 / 115200 / 921600）・文字コード（UTF-8 / Shift-JIS / ASCII）・改行を選択 |
| **Wi-Fi 接続設定 & テスト** | マイコンの接続を設定して、確認 |
| **リアルタイム監視** | センサーの値をライブグラフで表示 |
| **ログ監視** | ログファイルの新しい行を、リアルタイムに表示 |
| **デバイス管理** | 接続中の機器の一覧と、センサーの動作確認 |

---

## 🏢 建物エネルギーシミュレーター
<img width="1100" height="763" alt="image" src="https://github.com/user-attachments/assets/1e42c007-a8cb-414f-a9b9-cc63bd4ddbaa" />

建物の条件を入れると、**1 時間ごとの室温と電力収支**を計算します。

| 入力 | 例 |
|---|---|
| 🧱 建物 | 断熱（U 値）・窓・向き・熱容量・換気 |
| ❄️ 空調 | 暖房・冷房の設定温度、運転時間、COP |
| 👥 利用 | 在室人数、在室時間、機器発熱、照明 |
| ☀️ 発電 | 太陽光パネル・変換効率・風車 |
| 🔋 蓄電 | 蓄電池の容量・効率・使い方（自家消費 / 売電） |
| 💴 料金 | 買電単価・売電単価 |

- 🌦 **気象データ**: Open-Meteo から取得（**APIキー不要**）
- 🗓 **期間**: 「過去日数」で指定、または **「おすすめ：12/11〜12/18（192 時間）」** のように日付範囲で指定
- 📊 **実測との比較**: 観測 CSV を読み込むと、実測の室温と照らし合わせられます
- 📑 **結果**: ダッシュボード・グラフ・表・レポート。**Excel 出力**にも対応

> ⚠️ 結果は、入力した条件と気象データに基づく**試算値**です。実際の値とは異なることがあります。

---

## 🧩 拡張機能

- 拡張機能の仕組みを用意しています（**Extension API バージョン 1**）
- アプリの版（`api.app_version`）などの情報を、拡張機能から参照できます

---

## 🚀 はじめかた

```powershell
pip install customtkinter pygame-ce openpyxl
python EcoScopev3IDE.py
```

| 項目 | 内容 |
|---|---|
| 🖥 OS | Windows 10 / 11 |
| 🐍 Python | 3.15 以降（開発時の確認は 3.15.2） |
| 📦 主なパッケージ | customtkinter、pygame-ce、openpyxl（Excel 出力用） |
| 🌐 ネット接続 | 建物シミュレーションの気象データ取得に必要 |

---

## 🗂️ ファイル構成

| ファイル / フォルダ | 内容 |
|---|---|
| `EcoScopev3IDE.py` | アプリ本体（v3） |
| `EcoScopev2IDE.py` | 旧バージョン（v2） |
| `assets/` | アイコン・画像・効果音 |
| `解析結果/` | 建物シミュレーションの解析結果 |

---

## 📌 注意事項

- 建物シミュレーションは **試算** です。条件によって結果は変わります。
- 電気代の年換算は、期間の値を単純に 365 日分へ換算したもので、**季節差は含みません**。
- `.env` や `api_config.json` には秘密情報が入ることがあります。**公開リポジトリには含めないでください。**

---

## 🕒 更新履歴

**v3.00-Ultimate**
- 🗓 建物シミュレーターに期間指定（日付範囲・おすすめ期間）を追加
- 📈 過去と予測をつないだ、途切れのない時間軸表示を追加

---

<div align="center">

**⚡ EcoScope IDE ⚡**
*つくる · つなぐ · ゼロエネルギーへ*

</div>
