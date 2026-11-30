# ANNEXES

## Annex A: IoT va SI asosidagi haydovchilar xavfsizligini intellektual monitoring qilish tizimi

**ANNOTATSIYA**

Dissertatsiya {{N_PAGES}} sahifa, {{N_FIGURES}} ta rasm, {{N_TABLES}} ta jadval va {{N_ANNEXES}} ta ilovadan iborat; {{N_SOURCES}} ta manba tahlil qilingan va iqtibos keltirilgan.

**Kalit so'zlar:** buyumlar interneti, haydovchi uyquchanligini aniqlash, konvolyutsion neyron tarmoq, MQTT, sun'iy intellekt, yo'l harakati xavfsizligi, chekka hisoblash (edge computing).

Tadqiqot **obyekti** – transport vositasi haydovchisining fiziologik va xulq-atvor holatini kuzatish jarayoni. Ishning **maqsadi** – sun'iy intellekt yordamida haydovchining uyquchanligi va chalg'ishini real vaqtda aniqlaydigan hamda buyumlar interneti (IoT) texnologiyalari orqali sensor ma'lumotlarini yig'ib, monitoring platformasiga uzatadigan va xavfli vaziyatlarda ogohlantirish yuboradigan arzon intellektual xavfsizlik monitoringi tizimini yaratish. Vazifalar mavjud tizimlar va so'nggi tadqiqotlarni tahlil qilish, tizim arxitekturasini loyihalash, ko'z holati klassifikatorini o'qitish, dasturiy prototipni yaratish va uni tajriba yo'li bilan baholashni o'z ichiga oladi.

Ish dizayn-tadqiqot (design science) metodologiyasiga asoslangan. Quyidagi **usul va vositalardan** foydalanildi: kompyuter ko'rish (MediaPipe yuz nuqtalari, Eye Aspect Ratio, PERCLOS, Mouth Aspect Ratio, bosh holatini baholash), transfer learning asosidagi chuqur o'qitish (MobileNetV2, TensorFlow/Keras), MQTT protokoli (Eclipse Mosquitto), Python, SQLite, FastAPI, veb-dashboard (ECharts, Leaflet) va Telegram Bot API.

**Natijalar va ilmiy yangilik.** Haydovchi yuzini kamera orqali tahlil qilishni arzon IoT sensorlari (yurak urishi, alkogol, tezlanish, joylashuv) ma'lumotlari bilan bitta qaror qabul qilish modulida birlashtiruvchi, chekka hisoblashga asoslangan arxitektura taklif qilindi. Ko'z yumilishini aniqlash usuli individual kalibrlangan EAR chegarasini yengil konvolyutsion neyron tarmoq bilan birlashtirish va shovqinga chidamli vaqt tahlili orqali takomillashtirildi. Mahalliy ogohlantirishdan GPS koordinatalari bilan Telegram xabarigacha bo'lgan to'rt darajali ogohlantirish sxemasi ishlab chiqildi. Neyron tarmoq (411 ming parametr, 3,1 ms) o'qitishda ishtirok etmagan odamlarda 89,2% aniqlik, 90,6% F1-ko'rsatkich va 0,951 ROC AUC natijasini ko'rsatdi. Real vaqtdagi boshqariladigan tajribada ko'z yumishning barcha 10 ta holati chegara vaqtidan keyin bitta kadr ichida, sekundiga 25,6 kadr tezlikda aniqlandi; oddiy haydash davomida noto'g'ri ogohlantirish bo'lmadi. Ssenariy testlari alkogol, avariya va xavfli yurak urishiga to'g'ri reaksiyani tasdiqladi; xabarlarni yetkazish kechikishi 19–30 ms ni tashkil etdi.

Tizimning **asosiy ko'rsatkichlari**: bitta avtomobil uchun apparat qismi narxi taxminan 184 AQSh dollari, uzatiladigan ma'lumotlar hajmi soatiga taxminan 4,4 MB, chunki video avtomobildan tashqariga uzatilmaydi. Tizim laboratoriya prototipi bo'lib, ishlab chiqarishga **joriy etilmagan**. Undan alohida haydovchilar, taksi va logistika kompaniyalari hamda jamoat transporti operatorlari foydalanishi mumkin. **Iqtisodiy baholash** 20 ta avtomobildan iborat avtopark uchun tizim ikki yilda zarari 5 000 AQSh dollari bo'lgan bitta avariyaning oldini olsa, o'zini oqlashini ko'rsatdi. Keyingi tadqiqotlar real sensorlar bilan harakatlanayotgan avtomobilda sinovni va haydovchilar guruhi bilan tajribani o'z ichiga olishi kerak.

## Annex B: Final project plan

The work on the master's qualification project was carried out according to the plan in Table 29.

**Table 29. Plan of the master's qualification project. Data was obtained by the author – A.K.**

| No. | Stage | Result | Period |
|---|---|---|---|
| 1 | Choice and approval of the topic, analysis of the problem and existing systems | Topic, aim and objectives | [dates] |
| 2 | Analysis of recent publications, formulation of the hypothesis and research questions | Chapter 1 | [dates] |
| 3 | Design of the architecture, hardware configuration and algorithms | Chapter 2 | [dates] |
| 4 | Training and evaluation of the CNN eye state classifier | Trained model, Section 3.4.1 | [dates] |
| 5 | Implementation of the prototype: in-vehicle unit, simulator, server, dashboard | Working prototype, unit tests | [dates] |
| 6 | Pilot and main experiments, scenario testing, analysis of results | Sections 3.4–3.6 | [dates] |
| 7 | Writing the MS qualification work | First version | 26.10.2026 – 20.11.2026 |
| 8 | Uploading the first version | First version submitted | 23.11.2026 |
| 9 | Supervisor's feedback, anti-plagiarism and standards check | Corrected version | 26.11.2026 – 30.11.2026 |
| 10 | Final improvements | Final version | 04.12.2026 |
| 11 | Reviews and pre-defence | Reviews, admission to defence | 07.12.2026 – 12.12.2026 |
| 12 | Presentation and public defence | Defence | 12.12.2026 – 19.12.2026 |

## Annex C: Presentation slides

The 23 slides of the presentation for the public defence are given below, two slides per page.

![](figures/slides/slide-01.png)

![](figures/slides/slide-02.png)

![](figures/slides/slide-03.png)

![](figures/slides/slide-04.png)

![](figures/slides/slide-05.png)

![](figures/slides/slide-06.png)

![](figures/slides/slide-07.png)

![](figures/slides/slide-08.png)

![](figures/slides/slide-09.png)

![](figures/slides/slide-10.png)

![](figures/slides/slide-11.png)

![](figures/slides/slide-12.png)

![](figures/slides/slide-13.png)

![](figures/slides/slide-14.png)

![](figures/slides/slide-15.png)

![](figures/slides/slide-16.png)

![](figures/slides/slide-17.png)

![](figures/slides/slide-18.png)

![](figures/slides/slide-19.png)

![](figures/slides/slide-20.png)

![](figures/slides/slide-21.png)

![](figures/slides/slide-22.png)

![](figures/slides/slide-23.png)

## Annex D: Supervisor's review

The review of the scientific supervisor, Yevheniia Yakovenko, PhD, dated 26 November 2026, is reproduced below.

![](figures/annex_d_supervisor_review-1.png)

![](figures/annex_d_supervisor_review-2.png)
