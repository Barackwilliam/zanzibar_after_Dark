# CLAUDE.md — Zanzibar After Dark (QR Guest Help Center)

Faili hili ni "kumbukumbu" ya project. Linasomwa kiotomatiki mwanzoni mwa kila session. Ni chanzo kikuu cha ukweli kuhusu project hii: lisome kwanza, liamini, na liweke likiwa sahihi.

## 🔒 SHERIA ZA KUDUMU (Claude: soma na fuata hizi kila session)

### A. Mwanzo wa session
- Soma faili hili lote kabla ya kufanya kitu chochote.
- Kama sehemu zilizo chini bado zina [placeholders]: chunguza code, jaza kila sehemu, commit na push, kisha nieleze kwa ufupi ulichojaza.
- Kama faili tayari limejazwa: nieleze kwa mistari 3-5 hali ilivyo sasa na hatua inayofuata, kisha niulize tuanze na nini. Usianze kazi kabla sijajibu.
- Usisome files nyingi bila sababu. Soma tu zinazohitajika kwa kazi iliyopo, ili kuokoa token.

### B. Wakati wa kazi
- Fuata Maamuzi muhimu na Conventions zilizo hapa chini. Usizijadili upya bila sababu.
- Ukitaka kufanya kitu kinachopingana na faili hili, niulize kwanza.
- Kabla ya mabadiliko makubwa (kufuta files, kubadilisha database schema, kubadilisha stack, ku-install dependencies mpya), nieleze mpango kwa ufupi na usubiri nikubali.
- Kazi ikiwa na hatua nyingi, fanya hatua moja baada ya nyingine na uthibitishe kila moja inafanya kazi.
- Majibu yawe mafupi na ya moja kwa moja. Usirudie code nzima kama umebadilisha mistari michache tu.

### C. Ku-update faili hili (kiotomatiki)
- Kila unapokamilisha kazi kamili (feature, bug fix, refactor, au badiliko la muundo), update faili hili KABLA ya ku-commit, na mabadiliko yake yaingie kwenye commit ile ile.
- Sehemu za ku-update: Hali ilivyo sasa, Hatua zinazofuata, Maamuzi muhimu, Bugs zinazojulikana, na Stack / Muundo / Commands / Env vars ikiwa zimebadilika.
- Usi-update kwa kila badiliko dogo (typo, mstari mmoja). Ni kwa kila kazi iliyokamilika tu.
- Nikisema "tumemaliza", fanya update ya mwisho, commit, push, kisha nionyeshe kwa ufupi ulichobadilisha.

### D. Ubora wa faili hili
- Andika hali ya sasa tu, sio historia.
- Lisizidi mistari ~200. Likikaribia, fupisha na ondoa maelezo yaliyopitwa na wakati.
- Usiguse sehemu ambazo hazijabadilika.
- KAMWE usiweke password, API keys, tokens, au data binafsi (simu, email za watu) humu.

### E. Git
- Commit messages ziwe wazi, mfano: `feat: ongeza login ya Google`, `fix: rekebisha hesabu ya bei`.
- Usi-push kwenye main moja kwa moja. Angalia Conventions.
- Usi-commit `.env` au files zenye siri.

## 📌 Project ni nini
Mfumo wa QR kwa hoteli za Zanzibar, unaojengwa na JamiiTek kwa mteja Zanzibar After Dark. Kila hoteli ina QR yake ya kipekee; mgeni akiscan anaona landing page yenye huduma 8 (Excursions, Safari, Mountain Climbing, Bus Tickets, Culture Tourism, Transfers, Place to Eat, Curio Shops), na kubonyeza "Book" kunampeleka WhatsApp. Mteja ana portal ya kuongeza hoteli (20 mwanzo, hadi 100+), kutengeneza QR, kubadilisha muonekano na kuona takwimu.
Lengo: mfumo wa daraja la juu (premium), mobile-first, ukurasa wa mgeni ufunguke ndani ya ~1s.

## 🛠️ Tech stack
- Lugha: Python 3.12+
- Backend: Django 5.x (server-rendered templates)
- Frontend: Django templates + Tailwind CSS (imecompiliwa, ndogo) + HTMX/Alpine.js kwa portal tu. Hakuna SPA framework.
- Database: Supabase (Postgres)
- Media/picha: Supabase Storage (bucket) kupitia django-storages (S3-compatible)
- Auth: Django auth (admin wa mteja)
- QR: segno (SVG/PNG/PDF za kuchapisha)
- Excel export: openpyxl
- Hosting / Deploy: [haijaamuliwa: VPS au Render/Fly, region iwe karibu na Supabase]
- Huduma za nje: WhatsApp (link za wa.me), Supabase. Malipo (Tunzaa/M-Pesa) ni awamu tofauti ya baadaye.

## 📁 Muundo wa project
[Bado haujaundwa. Itajazwa baada ya scaffold ya Django.]

## ▶️ Jinsi ya ku-run
[Itajazwa baada ya scaffold.]

## 🔑 Environment variables
Majina tu, bila values. Values zinakaa kwenye `.env` (ambayo haiko kwenye git).
[Itajazwa baada ya scaffold: DATABASE_URL, SECRET_KEY, Supabase storage keys, n.k.]

## 🧭 Maamuzi muhimu
- Django + Supabase Postgres + Supabase Storage, kwa sababu ndiyo stack ambayo mmiliki wa project amechagua.
- Booking inaenda WhatsApp (sio malipo), kwa sababu mteja amechagua hivyo; ujumbe uje umejazwa jina la hoteli na huduma.
- QR inaelekeza kwenye link ya kudumu (`/h/<code>`) isiyobadilika kamwe, kwa sababu QR zilizochapishwa lazima ziishi hata mfumo ukibadilishwa.
- Scan na click za "Book" zinahesabiwa upande wa server, kwa sababu dashboard inahitaji takwimu kwa hoteli/huduma bila JS nzito.
- Booking zilizothibitishwa na kiasi cha pesa zinaingizwa na admin kwa mkono, kwa sababu WhatsApp haiwezi kuripoti booking/malipo kiotomatiki.
- Picha: Unsplash/Pexels tu (leseni huru) hadi mteja atume zake.
- Hoteli zote zinaanza na theme moja, lakini kila hoteli inaweza kupewa theme yake baadaye.

## 📐 Conventions
- Naming: snake_case (Python), PascalCase kwa models, kebab-case kwa URLs/slugs.
- Mtindo wa code: server-rendered kwanza; JS kidogo iwezekanavyo kwenye ukurasa wa mgeni.
- Lugha ya UI: Kiingereza kwa ukurasa wa mgeni; portal ya admin Kiingereza.
- Rangi (kutoka logo): navy iliyokolea (~#0B1426) + cyan inayong'aa (~#22C4F0), dark theme.
- Git workflow: kazi kwenye branch ya `claude/...`, kisha PR kwenda main.
- Epuka: picha zisizo na leseni, data binafsi kwenye repo, JS frameworks nzito kwenye ukurasa wa mgeni.

## ✅ Hali ilivyo sasa
Imekamilika:
- Mahitaji, invoice na majibu ya maswali 12 ya mteja yamekubaliwa.
- Stack imeamuliwa (angalia hapo juu).

Inaendelea:
- Mpango wa ujenzi (unasubiri maelezo ya voice note ya mmiliki).

## 🐛 Bugs zinazojulikana
- Hakuna bado.

## 🎯 Hatua zinazofuata (kwa kipaumbele)
1. Scaffold ya Django + settings (Supabase DB, Storage, env vars).
2. Models: Hotel, Theme, ServiceCategory, Service, ScanEvent, BookClick, ConfirmedBooking.
3. Landing page ya mgeni (premium, <1s) na hoteli za mfano.
4. Portal: hoteli + QR (kutengeneza/kupakua), huduma, theme, picha.
5. Dashboard ya takwimu + Excel export.
6. Ukaguzi wa kasi (Lighthouse) na deploy.
7. Bado zinasubiriwa kutoka kwa mteja: orodha ya hoteli 20, picha halisi.

Ilisasishwa mwisho: 2026-12-04
