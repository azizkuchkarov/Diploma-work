# Diplom ishi: Intelligent safety monitoring system for drivers using IoT and AI

📘 **To'liq qo'llanma (English): [docs/USER_MANUAL.md](docs/USER_MANUAL.md)** — arxitektura, ma'lumotlar bazasi, API, konfiguratsiya, muammolarni hal qilish.

## Papka tuzilishi

| Papka / fayl | Nima bor |
|---|---|
| `thesis/Diploma_Thesis.docx` | **Diplom ishining Word varianti** (sarlavha sahifasi, mundarija, 3 bob, xulosa, adabiyotlar) |
| `thesis/*.md` | Ishning matni bo'limlar bo'yicha (asl manba, shu fayllar tahrirlanadi) |
| `thesis/figures/` | Ishdagi barcha rasmlar (300 dpi) |
| `thesis/build_docx.py` | Matndan Word hujjatini qayta yig'adigan skript |
| `code/` | Dastur (prototip): kamera, sun'iy intellekt, IoT simulyatori, server, dashboard |
| `code/results/` | Model o'qitish va tajriba natijalari (grafiklar, jadvallar) |
| `code/models/` | O'qitilgan CNN modeli va MediaPipe yuz modeli |
| `code/data/` | MRL Eye dataset va ma'lumotlar bazasi |

## Birinchi marta o'rnatish

Terminal'ni oching va quyidagilarni bajaring (bir marta, taxminan 3–5 daqiqa):

```bash
cd ~/"Diplom Work/code"
./setup.sh
```

Skript Python 3.11, Mosquitto (MQTT broker), barcha kutubxonalarni o'rnatadi va testlarni ishga tushiradi. Oxirida `Unit tests: OK` chiqishi kerak.

## Dataset (faqat modelni qayta o'qitish uchun)

O'qitilgan model `code/models/eye_cnn.keras` repozitoriyada bor, tizimni ishga tushirish uchun dataset kerak emas.
CNN'ni qayta o'qitish kerak bo'lsa, MRL Eye Dataset'ni (≈ 340 MB) yuklab oling:

```bash
cd ~/"Diplom Work/code" && mkdir -p data/mrl_download && cd data/mrl_download
curl -L -o mrl.zip https://mrl.cs.vsb.cz/data/eyedataset/mrlEyes_2018_01.zip && unzip -q mrl.zip && rm mrl.zip
```

## Tizimni ishga tushirish

```bash
cd ~/"Diplom Work/code"
./run_demo.sh
```

- Brauzerda dashboard ochiladi: **http://localhost:8080** (DriverGuard)
- O'rnatishdan keyingi **birinchi** ishga tushirish sekinroq (≈ 30 s): TensorFlow yuklanadi. Keyingilari tezroq.
- Kamera oynasi ochiladi. Birinchi 5 soniya ko'zingizni ochib kameraga qarang (kalibrovka).
- Dashboard'dagi "Sensor simulator" tugmalari bilan ssenariylarni almashtirish mumkin: Fatigue, Alcohol, Heart, Crash.
- Dashboard'ni faqat o'zini ishga tushirish (kamerasiz): `.venv/bin/python web_server.py`
- Kamera oynasida `q` – chiqish, `c` – qayta kalibrovka. Hammasini to'xtatish: terminalda `Ctrl+C`.

Telegram xabarlari (ixtiyoriy): @BotFather orqali bot yarating, keyin

```bash
export TELEGRAM_BOT_TOKEN=...  TELEGRAM_CHAT_ID=...
./run_demo.sh
```

## Boshqa buyruqlar

| Vazifa | Buyruq (`code/` papkasida) |
|---|---|
| Testlar | `.venv/bin/python tests/test_logic.py` |
| Boshqariladigan tajriba (5 daqiqa) | `.venv/bin/python experiment.py` |
| Tajriba natijalarini tahlil qilish | `.venv/bin/python analyze_experiment.py results/experiment_...` |
| CNN modelini qayta o'qitish | `.venv/bin/python train_eye_model.py --tag baseline` |
| Diagrammalarni qayta chizish | `.venv/bin/python make_figures.py` |

## Word hujjatini qayta yig'ish

Matnni (`thesis/*.md`) o'zgartirgandan yoki universitet talablari kelgandan keyin:

```bash
cd ~/"Diplom Work/thesis"
../code/.venv/bin/python build_docx.py
```

Shrift, interval va chegaralar `build_docx.py` faylining boshidagi `FORMAT` qismida, sarlavha sahifasi esa `TITLE_PAGE` qismida. Buning uchun pandoc kerak: `brew install pandoc`.

**Word'da ochganda:** mundarijani yangilash so'ralsa, **Yes** ni bosing, shunda mundarija to'ldiriladi.

## Hali qilinishi kerak

Ish ITPU Nizomi va shabloniga moslashtirilgan (`thesis/build_docx.py`, `Diploma_Thesis_preview.pdf` — tekshirish uchun PDF). Qolgan joylar:

- `00_introduction.md` → **Publications**: maqola, tezis yoki konferensiyadagi chiqishlar ro'yxati (approbatsiya 15 ball).
- `references.md` → ilmiy rahbar Roman Nemuchynskyi maqolalari (Nizom 3.8.6 bo'yicha majburiy; internetda topilmadi, rahbardan so'rash kerak).
- `03_chapter3.md` → Figure 9 (kamera oynasi) skrinshoti: `thesis/figures/fig3_1_video.png`.
- `05_annexes.md` → Annex B'dagi `[dates]`, Annex C (taqdimot slaydlari), Annex D (rahbar fikri).
