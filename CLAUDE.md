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
- Backend: Django 5.2 LTS (server-rendered templates), gunicorn, WhiteNoise kwa static
- Frontend: Django templates + Tailwind CSS (imecompiliwa, ndogo) + HTMX/Alpine.js kwa portal tu. Hakuna SPA framework.
- Database: Supabase (Postgres)
- Media/picha: Supabase Storage (bucket) kupitia django-storages (S3-compatible)
- Auth: Django auth (admin wa mteja)
- QR: segno (SVG/PNG/PDF za kuchapisha)
- Excel export: openpyxl
- Hosting / Deploy: Render free (web service, Frankfurt) kupitia `render.yaml`; Supabase Free eu-central-1
- Huduma za nje: WhatsApp (link za wa.me), Supabase. Malipo (Tunzaa/M-Pesa) ni awamu tofauti ya baadaye.

## 📁 Muundo wa project
```
config/          # settings.py (zote kutoka env), urls.py, wsgi/asgi
apps/core/       # SiteSettings (singleton), Theme, picha->WebP, kinga ya RLS ya Supabase, /healthz, ensure_admin
apps/hotels/     # Hotel: qr_token (URL ya QR) + ref_code (ZAD-H001) visivyobadilika, asilimia ya gawio; migration 0002 = hoteli 2 za mfano (SAMPLE_HOTELS)
apps/catalog/    # Category (huduma 8) + Experience (huduma ndogo; badge, route) + PriceLevel (ngazi 3 za malazi) + Price (bei kwa ngazi/watu, high/low); fields za DetailPage; migration 0003 maudhui, 0005 packages za safari
apps/catalog/packages.py # packages 5 za Northern Circuit (brochure ya mteja): ngazi, bei, ratiba; inatumiwa na migration 0005 na seed_demo
apps/catalog/tours.py    # tours 9 za juu (orodha ya mteja: bei, muda, badge, included, Pickup kwenye facts); migration 0009 + seed_demo
apps/analytics/  # ScanEvent, BookClick (visitor_hash ya kila siku, is_bot)
apps/bookings/   # Booking iliyothibitishwa + gawio (asilimia inanakiliwa wakati wa kuhifadhi)
apps/guest/      # kurasa za wageni: / = ukurasa wa services (umma), /admin = redirect kwenda /portal/ (dashboard), /h/<token> (scan; /h/direct = bila hoteli), /h/<token>/<kundi>/[<huduma>/] (maelezo), /go/<token>/<kundi>/<huduma>/ (click -> WhatsApp)
apps/guest/routes.py  # live route: maeneo (lon/lat), njia ya kila siku, km za makadirio, link za Google Maps
apps/guest/stories.py # maudhui ya MWANZO ya kurasa za huduma (seed/migration), kusoma fields (story_for)
apps/guest/booking.py # fomu ya booking: mataifa, uthibitisho (parse_booking), mistari ya ujumbe; content.booking_message = template ya WhatsApp
apps/guest/i18n.py    # lugha ya mgeni (?lang > cookie zad_lang > simu > en) + switcher; apps/catalog/translation.py = localize + tafsiri za mwanzo (content_i18n/<lang>.json)
locale/          # .po/.mo za maneno ya mfumo (de/it/fr/es/ru); .mo ziko kwenye git
apps/catalog/management/commands/seed_demo.py  # maudhui ya mwanzo (huduma 8 za mteja) + hoteli 3 za mfano
apps/catalog/demo_images/  # picha za mfano (Unsplash, leseni huru) mpaka mteja atume zake
apps/portal/     # portal ya mteja (/portal/): views.py, forms.py, stats.py (takwimu), charts.py, qr.py (QR, poster ya ukutani A4 + kadi ya meza A6), exports.py (Excel), pdf.py (ripoti PDF bila library), auth.py (login yenye lockout)
templates/portal/ # kurasa za portal; templates/django/forms/ = widgets zilizobadilishwa (picha)
static/js/portal.js # hover ya chart, copy link, preview ya theme, kuona password, Caps Lock (vanilla JS)
templates/guest/ # base.html + scan.html (ukurasa wa QR: kadi tu, simu+kompyuta) + detail.html (ukurasa wa huduma) + route.html (live route) + includes/ (book_form, service_card, route_card, route_mini, tz_relief, day_list); templates/icons/ = SVG za inline
assets/css/      # chanzo cha Tailwind (guest-scan/detail/route/book.css, portal.css; _route-map.css inaingizwa kwenye scan/detail)
static/          # CSS iliyocompiliwa (static/css/, iko kwenye git), fonts (OFL), brand/ (logo, icons), maps/tz-relief.webp (ramani halisi ya miinuko)
tools/           # terrain_fetch.py + terrain_render.py: kutengeneza upya ramani ya miinuko (numpy+Pillow, nje ya production)
package.json     # Tailwind CLI tu (dev). Production haihitaji Node.
.env.example     # orodha ya env vars; nakili kuwa .env
requirements.txt # dependencies zilizofungwa (pinned)
render.yaml      # Render Blueprint (build = collectstatic+migrate+seed --once+ensure_admin, gunicorn, /healthz)
.python-version  # 3.13 (Render inaisoma)
docs/DEPLOY.md   # mwongozo wa production: Supabase + Render (VPS ni mbadala)
```
Django admin iko `/dj-admin/` (kwa developer tu). Apps mpya ziwekwe ndani ya `apps/` na `name = "apps.<jina>"`.

## ▶️ Jinsi ya ku-run
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env            # jaza SECRET_KEY; DATABASE_URL ya Postgres ya local
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo --whatsapp 2557XXXXXXXX   # maudhui ya mwanzo
npm install && npm run build    # baada ya kubadilisha templates/CSS (Tailwind)
.venv/bin/python manage.py createsuperuser   # akaunti ya admin wa portal (lazima is_staff)
.venv/bin/python manage.py runserver
.venv/bin/python manage.py test
.venv/bin/python manage.py collectstatic --noinput   # production
# maneno mapya ya mgeni: makemessages -l de -l it -l fr -l es -l ru (ignore .venv, node_modules, portal), jaza .po, kisha compilemessages (gettext ya dev tu)
.venv/bin/gunicorn config.wsgi -w 3                  # production
```
Dev inatumia Postgres ya local (sio SQLite) ili ilingane na Supabase.

## 🔑 Environment variables
Majina tu, bila values. Values zinakaa kwenye `.env` (ambayo haiko kwenye git).
- `DEBUG`: true kwenye dev tu.
- `SECRET_KEY`: lazima kwenye production.
- `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`: domains, zimetenganishwa kwa koma.
- `DATABASE_URL`: Postgres (dev local; production Supabase). Port 6543 (transaction pooler) inazima prepared statements kiotomatiki.
- `SUPABASE_PROJECT_REF`, `SUPABASE_STORAGE_BUCKET`, `SUPABASE_STORAGE_REGION`, `SUPABASE_S3_ACCESS_KEY_ID`, `SUPABASE_S3_SECRET_ACCESS_KEY`: picha kwenye Supabase Storage. Zikiachwa wazi, picha zinakaa `media/` ya local.
- `PUBLIC_BASE_URL`: domain ya umma ambayo QR zinaelekeza (mfano https://zanzibarafterdark.com). LAZIMA iwe sahihi kabla ya kuchapisha QR.
- `NUM_PROXIES`: idadi ya reverse proxies (nginx = 1) ili IP halisi ya mgeni itumike kwenye visitor_hash.
- `CLIENT_IP_HEADER`: header ya IP halisi inayotumika kwanza (Render: `True-Client-IP`).
- `RENDER`, `RENDER_EXTERNAL_HOSTNAME`: zinawekwa na Render yenyewe; hostname inaongezwa kwenye ALLOWED_HOSTS/CSRF na ndiyo PUBLIC_BASE_URL ya muda.
- `WEB_CONCURRENCY`: idadi ya gunicorn workers.
- `WHATSAPP_NUMBER`: hiari, inatumiwa na `seed_demo` tu (namba halisi inakaa kwenye SiteSettings, sio git).
- `ADMIN_EMAIL`, `ADMIN_PASSWORD`: `ensure_admin` inatengeneza admin wa kwanza tu (hosts bila shell); futa password baada ya deploy ya kwanza.
- `SAMPLE_HOTELS`: idadi ya hoteli za mfano (max 2) zinazoundwa na migration ya hotels 0002, mara moja tu kwa database (Render: 2).
- `SERVE_LOCAL_MEDIA`: majaribio tu (Django inatoa media/ hata DEBUG ikiwa off). Production: off.
- `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `LOG_LEVEL`: hiari.

## 🧭 Maamuzi muhimu
- Django + Supabase Postgres + Supabase Storage, kwa sababu ndiyo stack ambayo mmiliki wa project amechagua.
- Booking inaenda WhatsApp (sio malipo), kwa sababu mteja amechagua hivyo. Link ni `api.whatsapp.com/send` (sio wa.me, redirect yake inaharibu emoji/&). Ujumbe (apps/guest/content.py) una *bold*/_italic_ ya WhatsApp na emoji: huduma, kundi, "My booking details" (jina, ngazi, watu, tarehe, bei kamili ya jedwali), hoteli + chumba, Ref. Maandishi ya mgeni yanasafishwa (`_clean`) ili yasivunje ujumbe.
- QR inaelekeza kwenye link ya kudumu (`/h/<code>`) isiyobadilika kamwe, kwa sababu QR zilizochapishwa lazima ziishi hata mfumo ukibadilishwa.
- Scan na click za "Book" zinahesabiwa upande wa server, kwa sababu dashboard inahitaji takwimu kwa hoteli/huduma bila JS nzito.
- Kila ujumbe wa WhatsApp wa booking unabeba code ya hoteli (mfano `Ref: ZAD-H07`), kwa sababu mteja anagawana faida na hoteli na lazima kusiwe na utata booking imetoka wapi.
- Booking zilizothibitishwa na kiasi cha pesa zinaingizwa na admin kwa mkono, kwa sababu WhatsApp haiwezi kuripoti booking/malipo kiotomatiki.
- Kila hoteli ina asilimia yake ya gawio; mfumo unatoa ripoti ya mwezi (booking, mauzo, gawio) kwa Excel/PDF, kwa sababu ya mikataba ya kugawana faida.
- Takwimu zinaonyesha scan zote na wageni halisi (unique kwa siku) na zinachuja bots, kwa sababu takwimu zinatumika kugawa pesa.
- Link ya siri ya ripoti kwa kila hoteli ni hiari (haijaamuliwa kama ni ya ziada au ndani ya invoice).
- Homepage ya umma: `/` ni ukurasa wa services (ule wa QR bila hoteli, Ref WEB, hauhesabu scan, unaweza ku-indexiwa); `/admin` inaelekeza kwenye dashboard (`/portal/`, login), kwa sababu mmiliki ameomba hivyo. Mgeni wa hoteli anaingia kwa QR moja kwa moja bila signup.
- QR inatumia `qr_token` ya nasibu (herufi 8) na WhatsApp inatumia `ref_code` (ZAD-H001); vyote haviwezi kubadilishwa, kwa sababu QR zilizochapishwa na ripoti za gawio lazima zibaki sahihi.
- Baada ya kila migrate, RLS inawashwa na ruhusa za `anon`/`authenticated` zinaondolewa kwenye tables zote za `public` (apps/core/supabase.py), kwa sababu Supabase inafungua public schema kupitia Data API.
- Kurasa za wageni zinawekwa kwenye cache; `SiteSettings.content_version` inaongezwa kila maudhui yakibadilika, ili cache ibatilike bila Redis.
- Picha zote zinabadilishwa kuwa WebP wakati wa kupakia: kubwa 1600px (mlalo, q74) na ndogo 720px iliyokatwa wima 4:5 (q70) kwa kadi; hero ndogo ni wima 3:5 na inatumika kwenye simu kupitia `<picture>` (orientation). Kwa sababu kadi na hero ya simu ni za wima, na kupanua picha ya mlalo kungezifanya ziwe na ukungu.
- gzip ni kwa kurasa za wageni tu (gzip_page); portal haina gzip kwa sababu ya CSRF tokens (BREACH).
- Ukurasa wa mgeni: CSS yote inline (~10KB), fonts za ndani zenye preload (Plus Jakarta Sans + Instrument Serif kwa vichwa vya kompyuta; OFL), hakuna JS; animations ni CSS tu. Kwa sababu ya lengo la kufunguka <1s.
- Ukurasa wa QR (`scan.html`) ni KADI TU, template moja kwa simu na kompyuta (gridi 1/2/3): kichwa kidogo (logo, hoteli, Ref), vitufe vya makundi, Top tours 9, packages, makundi yenye huduma ndogo, kisha "More services" (makundi yasiyo na huduma ndogo). Hakuna hero, spotlight, mwongozo wa kisiwa, why us, FAQ wala CTA, kwa sababu mteja haonyeshi matangazo bali huduma kwa mtindo wa kipekee. Kadi ya huduma: Details + Book (WhatsApp); kadi ya package: Prices & booking (fomu iko kwenye ukurasa wake). Kadi ya karibu (hatua 3) ina picha 5 za tours zinazobadilika nyuma yake (fade + zoom ya CSS, 6s kila moja, jina la tour kwenye kidonge; simu = picha ndogo, kompyuta = kubwa). Simu: vitufe vinavyonata juu, packages zinapangwa juu-chini (mmiliki hakutaka kuswipe), makundi mengine ni rails za kuswipe (`.grid.rail`), "More services" ni tiles 2 (`.grid.tiles`, simu: picha kamili 3:4 yenye bei/"Price on request" na Book nyeupe juu ya picha, picha inafungua maelezo), upau wa juu + chips ni imara (sio uwazi, vilionyesha maandishi ya nyuma) na vinajali notch (`--top-h` + safe-area), kila sehemu ina namba ya dhahabu (CSS counter 01, 02…), kitufe kidogo cha WhatsApp kiko kwenye upau wa juu (sio kinachoelea, kwa sababu kilifunika vitufe vya Book). Simu ndiyo kipaumbele: kila kurasa (mgeni + portal) inakaguliwa kwa upana 320/360/390/430 bila kitu kutoka nje ya skrini.
- Kila huduma na kundi lina ukurasa wake wa maelezo (`/h/<token>/<kundi>/[<huduma>/]`): hakuna kichwa/hero kabisa: upau mdogo wa juu (All experiences + Ref), kisha jina dogo + mstari wa kundi/siku/bei, sentensi ya utangulizi (aya ndefu ziko nyuma ya "Read more"), facts, safari kama safu zenye picha ndogo, Day by day, bei + fomu + "Payment & cancellation" iliyofungwa (kutoka FAQ ya package), kilichojumuishwa/cha kuleta, kadi ya booking inayonata (kompyuta); simu/tablet: kisanduku cha bei kubwa + Pickup + kitufe cha WhatsApp chini ya jina (HAKUNA upau unaoelea chini, kwa sababu ulifunika bei). Hakuna hero, highlights, sehemu ya Questions, "More ..." wala CTA ya mwisho, na vichwa ni rahisi, kwa sababu mmiliki hataki mgeni ascroll sana wala maneno yasiyo na maana. Kadi za landing zinafungua ukurasa huu badala ya WhatsApp moja kwa moja, kwa sababu mmiliki aliomba maelezo zaidi na muonekano wa kifahari. Kurasa hizi hazihesabu scan; Book bado inabeba Ref ya hoteli.
- Maelezo ya kurasa za huduma yanakaa kwenye database (fields za `DetailPage`: tagline, story, itinerary, included, bring, facts, faq) na mteja anayahariri kwenye portal (sehemu "Guest detail page" ya fomu ya huduma). Ni maandishi rahisi: kitu kimoja kwa mstari, `Label | maelezo` kwa ratiba/facts/FAQ, aya zinatenganishwa na mstari mtupu; sehemu tupu inafichwa. Kwa sababu mteja si developer, na hakutakiwi editor nzito. `description`/`summary` ndiyo utangulizi.
- Maudhui ya mwanzo yako kwenye apps/guest/stories.py (STORIES) na yanajazwa na `seed_demo` (DB mpya) na migration ya catalog 0003 (DB iliyopo, fields tupu tu). Hakuna bei wala maoni ya kubuni; inclusions zinasemwa "usually included" na kuthibitishwa WhatsApp.
- HTML ya ukurasa wa mgeni inawekwa cache (LocMem, dakika 10) lakini scan inarekodiwa kila mara; DEBUG=true inazima cache hiyo.
- Hoteli iliyozimwa: QR inaonyesha ukurasa wa kawaida (Ref WEB) na scan hazihesabiwi.
- QR: error correction H, navy juu ya nyeupe, logo katikati ~20%. Moduli zina pembe za mviringo lakini "macho" (finder patterns) ni ya mraba, kwa sababu macho ya mviringo yalishindwa kusomwa na OpenCV; imethibitishwa kwa ZXing + OpenCV (kupunguzwa, ukungu, kuzungushwa). Rangi za kinyume hazitumiki kwa sababu baadhi ya kamera haziwezi kuzisoma.
- Poster ya ukutani (A4, 300dpi, PDF/PNG) na kadi ya meza (A6) zinatumia design moja ya mmiliki: bluu angavu juu ya picha ya hero ya theme, logo + ZANZIBAR / AFTER DARK, "Welcome to the Spice Island", Discover / Zanzibar / & Beyond (kutoka tagline), QR KUBWA kwenye kadi nyeupe yenye mpaka wa njano, hatua 3 (duara la navy + kidonge cha njano), upau wa navy chini wenye jina la hoteli + Ref. Pillow tu; QR imepimwa kusomeka (OpenCV + ZXing) kwa A4, A6 na nakala ndogo. Preview ya WebP iko kwenye ukurasa wa hoteli NA kwenye dashboard (kadi "QR poster preview": chagua hoteli, link ya QR, onyo kama bado ni onrender/localhost, downloads).
- Files za QR (poster A4/A6, PNG, preview) zinatengenezwa mara moja tu na kuhifadhiwa kwenye storage (`qr-cache/`, Supabase kwenye production) kwa alama (fingerprint: jina/link/tagline/theme + `qr.DESIGN_VERSION`); ukibadilisha design ya poster ongeza `DESIGN_VERSION`. Kwa sababu Render free ni polepole na ZIP ya hoteli zote ilizidi muda wa server (500). "All QR codes" ni ukurasa wa maandalizi (`/portal/hotels/qr-pack/`) unaotayarisha hoteli moja moja (`qr-warm/`) kwa progress, kisha unapakua ZIP. gunicorn `--timeout 90`.
- Portal: kila link/fomu inaonyesha "inapakia" papo hapo (upau juu + spinner kwenye kitufe) na kubonyeza mara ya pili kunazuiwa (static/js/portal.js), kwa sababu watu walibonyeza mara nyingi.
- Portal ni ya Kiingereza (UI, help texts, messages); comments za code zinaweza kuwa Kiswahili.
- Kurasa za mgeni zina lugha 6 (EN, DE, IT, FR, ES, RU), portal haitafsiriwi. Lugha: `?lang=` > cookie > Accept-Language ya simu > en; switcher ni `<details>` bila JS; URL za QR hazibadiliki; `?lang` haihesabu scan mpya; cache ya HTML ni kwa kila lugha. Maneno ya mfumo = Django gettext (.po/.mo, hakuna dependency mpya). Maudhui = `translations` JSON (Category, Experience, PriceLevel, SiteSettings), mteja anayahariri kwenye sehemu "Translations" ya kila fomu; kisanduku kitupu = Kiingereza. Object iliyotafsiriwa haihifadhiwi kamwe (`_localized`). Tafsiri za mwanzo ni zangu (migration 0008 + seed, zinajaza tu Kiingereza ambacho mteja hajakibadilisha) na mteja azipitie. Ratiba iliyotafsiriwa lazima itumie maneno ya `NIGHT` (Übernachtung in / Pernottamento a / Nuit à / Noche en / Ночлег в). Ujumbe wa WhatsApp unabaki Kiingereza (timu inausoma) + `🌐 Language: Deutsch`. Kwa sababu wageni wengi ni wa Ulaya na mmiliki aliomba lugha hizi.
- Muonekano wa portal: dark premium (Plus Jakarta Sans), kadi zenye mpaka wa gradient, sidebar yenye makundi; simu = upau wa juu wenye menu + upau wa chini unaoelea, majedwali (`.table.stack` + `data-label`) yanakuwa kadi. Inputs ni 16px kwenye simu ili iOS isi-zoom. Login = picha ya machweo ya safari skrini nzima (brand/login.webp; simu: login-m.webp wima), simu = fomu kama sheet inayopanda kutoka chini, kompyuta = kadi ya kioo yenye mpaka wa gradient + kadi ya QR inayoskani; hatua 3 za mfumo (hakuna data halisi kwenye ukurasa wa umma), kuona password na onyo la Caps Lock. Dashboard ni ya lugha rahisi: sentensi ya muhtasari, vitufe 4 vya haraka, KPIs zenye ↑/↓ dhidi ya kipindi kilichopita na sparkline, chart, safari ya mgeni (funnel), hoteli bora, shughuli za karibuni, huduma zinazoombwa, mauzo na gawio.
- Ripoti ya PDF imeandikwa kwa mkono (apps/portal/pdf.py, fonts za ndani za PDF, logo kama JPEG) badala ya kuongeza dependency; ripoti ya mwezi + taarifa ya kila hoteli (`?hotel=`).
- Charts ni SVG za server + JS ndogo ya hover; palette ya series (#10AFD6 wageni, #D4842A clicks) imepita validator ya dataviz (dark).
- Login ya portal: akaunti lazima iwe is_staff; majaribio 5 mabaya kwa IP = kufungiwa dakika 15.
- Hoteli yenye bookings haifutwi (PROTECT); njia sahihi ya kusitisha ni kuizima.
- Hosting ni Render free + Supabase Free, kwa sababu mmiliki ameamua kutumia free plans. Free inalala baada ya dk 15, kwa hiyo pinger ya nje (UptimeRobot) inagonga /healthz kila dk 5 ili cold start (~1 dakika) isimkute mgeni.
- Free haina Shell: `seed_demo --once` na `ensure_admin` zinaendeshwa kwenye build; `--once` ipo ili deploy isirudishe huduma ambazo mteja amebadilisha/kufuta.
- Kwenye Render, settings zinakataa kuanza bila Supabase Storage, kwa sababu disk ya Render inafutwa kila deploy.
- IP ya mgeni inasomwa kutoka `True-Client-IP` kwanza, kwa sababu X-Forwarded-For ya Render inaweza kughushiwa na kuharibu takwimu/lockout.
- Django 5.2 LTS badala ya 6.x, kwa sababu ina support ndefu (hadi 2028) kwa mfumo utakaokabidhiwa mteja.
- Mgeni akiscan anaona TOP TOURS 9 kwanza (orodha ya mteja, mpangilio na bei hazibadilishwi: Mikumi $445, Mnemba $50, Stone Town+Spice+Prison $120, Jozani+Salaam $55, Safari Blue $110, Sunset Dhow $35, Quad Bike $110, Jet Ski+Drone $90, Kite Paje $400/kozi ya siku 3), kisha packages 5, kisha huduma nyingine chini ("More"). Tour = Experience yenye `price_from` bila jedwali la bei (hakuna schema mpya), mpangilio = `sort_order`; Mikumi iko kundi la Safari, nyingine kundi `zanzibar-tours`; Safari Blue na Sunset zilihamishwa kutoka Excursions (maelezo yamebaki). Kadi moja kwa zote: picha kubwa 4:3, namba, badge, jina kubwa, bei kubwa, muda + Pickup, kitufe kijani "Book on WhatsApp". Pickup na kipimo cha bei vinasomwa kutoka "Quick facts" (`Pickup | ...`, `Price | per 3-day course`; lebo za lugha zote ziko `FACT_LABELS`), bila hiyo = "Pickup included" / "per person". Package = Experience yenye jedwali la bei; tours na packages hazirudiwi chini.
- Bei ziko kwenye database (PriceLevel + Price: ngazi x watu, high/low season) na zinaonekana kwa mgeni (majedwali kwenye ukurasa wa package); mteja anazihariri kama gridi kwenye portal (Services > Edit prices) na ngazi kwenye "Accommodation levels". Kwa sababu mteja aliomba bei zionekane.
- Kadi za packages ni "Day by day": picha yenye jina, kisanduku cha ramani ndogo + "View live route", ratiba ya siku (kichwa, maelezo, Night) kutoka `itinerary`, From + Book. Mmiliki alichagua design hii kati ya 6.
- Live route (`/h/<token>/<kundi>/<huduma>/route/`): msingi ni picha moja ya WebP (~66KB) ya miinuko halisi (Mapzen Terrain Tiles, AWS Open Data; credit iko chini ya ramani) yenye hillshade, maziwa na Kilimanjaro, ndani ya fremu ya atlas (mraba; mstari wa dhahabu, dira, kipimo cha km, gridi ya lon/lat, cartouche) kwa sababu mmiliki alitaka iwe premium; njia ni SVG (sio Google/GPS), alama na majina ni HTML kwa asilimia (ukubwa sawa simu/kompyuta); njia inajichora kwa CSS, gari linaendesha kwa SVG animateMotion, kuchagua siku = radio + :checked; hakuna JS wala huduma ya nje, kwa sababu ya lengo la <1s. Google Maps inafunguka kwa kubonyeza tu (siku moja au safari nzima). Njia inaandikwa na mteja kwenye `Experience.route` (mstari kwa siku, "Arusha > Tarangire > Karatu"); km ni makadirio (mstari ulionyooka x1.3).
- Ngazi zinaitwa Budget / Middle / Luxury (brochure mpya); bei zimethibitishwa na mteja na zinaonekana kwa mgeni (Flow V3 ilisema "no prices", mmiliki ameamua bei zionekane).
- Booking: kila kitufe cha Book (tours, packages, huduma, kurasa za maelezo) kinafungua FOMU (`/h/<token>/<kundi>/[<huduma>/]book/`, bila JS, haiwekwi cache) yenye sehemu 4: safari (tour/package ya kuchagua, tarehe*, ngazi kwa package au muda wa pickup, watu wazima*, watoto + umri), mgeni (jina*, taifa* + "Other", WhatsApp, email), pickup (hoteli kutoka QR au kuandika, chumba), maombi (chakula, maswali). Inatumwa GET kwenda `/go/<token>/?f=1&t=kundi/huduma`; server inathibitisha (`parse_booking`), sehemu ya lazima ikikosekana mgeni anarudishwa kwenye fomu (`err`, majibu yamebaki) na click haihesabiwi. Hakuna kinachohifadhiwa kwenye DB. Ujumbe wa WhatsApp (`booking_message`, Kiingereza) una kichwa "NEW BOOKING REQUEST", safari, bei + "Estimated total" (tour: price_from x watu wazima, watoto = "price confirmed on WhatsApp"; package: bei ya jedwali ya ngazi/watu), mgeni, pickup, maombi, Ref + lugha. Kwa sababu mmiliki alitaka fomu ya kitaalamu yenye taarifa zote za msingi za watalii. Kitufe cha WhatsApp cha juu (maswali) bado kinaenda WhatsApp moja kwa moja. Fomu inaonekana kama POPUP (bottom sheet; kompyuta = modal katikati, `guest-book.css`): picha ya huduma yenye ukungu nyuma, sheet inapanda kutoka chini (CSS), picha + jina + bei nyekundu juu, inputs zenye icons, kitufe kijani kinachonata chini, × inarudi nyuma. Kasi bila JS: `<script type="speculationrules">` (JSON tu, base.html) inapakia `/h/*/book/` mapema + `@view-transition` kwa mpito laini; ndiyo maana fomu tupu ina `private, max-age=0` (yenye `err` = no-store). Kwa sababu mmiliki alitaka fomu ivutie na ifunguke kama popup haraka.
- Kadi ya tour ina picha MBILI pembeni kwa pembeni (`Experience.image_2`; migrations 0010/0011 zinaweka picha za mteja kwenye tours zisizo nazo, kupitia `install_second_photos`), kama mfano wa mmiliki; bila picha ya pili = picha moja pana.
- Migrations 0005/0006 zinaweka packages, njia, majina mapya ya ngazi, ratiba na masharti kwenye DB iliyopo, lakini zinabadilisha maandishi tu kama bado ni ya seed ya zamani (haziharibu ya mteja).
- Picha: za mteja kwanza (hero, tours zote 9 (picha 2 kwa tours 7; Jet Ski na Kite moja), excursions zote 8, kundi la Excursions, Place to Eat; `CLIENT_PHOTOS` kwenye seed), zilizobaki (Safari, Mountain Climbing, Bus Tickets, Culture Tourism, Transfers, Curio Shops) ni Unsplash/Pexels (leseni huru) hadi mteja atume zake.
- Hoteli zote zinaanza na theme moja, lakini kila hoteli inaweza kupewa theme yake baadaye.

## 📐 Conventions
- Naming: snake_case (Python), PascalCase kwa models, kebab-case kwa URLs/slugs.
- Mtindo wa code: server-rendered kwanza; JS kidogo iwezekanavyo kwenye ukurasa wa mgeni.
- Lugha ya UI: kurasa za mgeni lugha 6 (chanzo ni Kiingereza); portal ya admin Kiingereza.
- Rangi (kutoka logo): navy iliyokolea (~#0B1426) + cyan (~#22C4F0). Kurasa za mgeni zina rangi RASMI za mteja: beach/kawaida = nyeupe + vichwa vya turquoise #0A8AA1; Safari (kundi `safari`: bendi ya packages, kadi ya Mikumi, kurasa za maelezo `.light.safari`) = beige #F4EBDA + kahawia #4A2E17; bei = nyekundu/orange #D9480F kubwa; kitufe cha booking = kijani cha WhatsApp #1A9E50 (usibadilishe). Portal inabaki dark.
- Git workflow: kazi kwenye branch ya `claude/...`, kisha PR kwenda main.
- Epuka: picha zisizo na leseni, data binafsi kwenye repo, JS frameworks nzito kwenye ukurasa wa mgeni.

## ✅ Hali ilivyo sasa
Imekamilika:
- Mfumo wote: scaffold (settings kutoka env, Supabase DB + Storage, WhiteNoise, security, /healthz), models + migrations + kinga ya RLS, maandalizi ya Render free (render.yaml, True-Client-IP, `ensure_admin`, `seed_demo --once`; imejaribiwa kwa gunicorn).
- Kurasa za mgeni: `/` = services, ukurasa wa QR wa kadi tu, packages 5 (bei 75, ngazi 3, Day by day, live route ya atlas), kurasa 16 za maelezo; simu + kompyuta zimekaguliwa kwa screenshots.
- Portal kamili (premium, simu kwanza): dashboard, hoteli + QR (poster A4/A6, ZIP kwa maandalizi + cache), huduma + gridi ya bei, muonekano, bookings + gawio, ripoti PDF/Excel, loading kwenye kila kitufe; `/admin` = dashboard.
- Lugha 6 kwa kurasa za mgeni (maneno ya mfumo + maudhui yote + sehemu za tafsiri kwenye portal); imekaguliwa 320/390 kwa kila lugha.
- Marekebisho ya mteja: Top tours 9 (kadi moja, picha za mteja), rangi rasmi, bei juu bila upau unaoelea kwenye ukurasa wa maelezo; picha mbili kwa kila tour; fomu ya booking (popup) + ujumbe wa kitaalamu wa WhatsApp. Tests 79 zinapita.

Inaendelea:
- Hakuna.

## 🐛 Bugs zinazojulikana
- Hakuna bado.

## 🎯 Hatua zinazofuata (kwa kipaumbele)
1. Kufungua project ya Supabase (eu-central-1) na Blueprint ya Render kutoka branch `main`, kwa docs/DEPLOY.md (sehemu R); kisha kufuta ADMIN_PASSWORD na kuweka pinger ya /healthz.
   Baada ya deploy: thibitisha True-Client-IP inafika (wageni wawili tofauti = hash mbili).
2. Kuweka `PUBLIC_BASE_URL=https://zanzibarafterdark.com` kwenye Render (Environment), bila hiyo QR zinatumia link ya onrender.com; kisha kupakua QR upya KABLA ya kuchapisha.
3. Kilimanjaro: njia 4 (Marangu 5, Machame 6, Lemosho 7, Rongai 7) zenye ratiba, tips/crew, malipo kwa hatua 3 ($300 deposit) na ramani ya mlima (camps + urefu; mmiliki amekubali). Bei za Kili hazijatumwa (mfano mmoja tu: Lemosho watu 2 $1,905): zinahitajika kutoka kwa mteja.
   Flow V3 ya mteja (programs 8 juu, ukurasa wa excursions 20, fomu yenye hoteli/chumba, USD/EUR, malipo ya kadi, CRM) haijaamuliwa: muulize mmiliki kipi kifanyike.
4. Kutoka kwa mteja: picha ya pili ya Jet Ski na Kite, Jet Ski kubwa zaidi (ya sasa 402px), picha halisi za safari 5 (za sasa ni za muda), athibitishe bei/ratiba kwenye portal; orodha ya hoteli 20 (jina, eneo, asilimia ya gawio), picha halisi zilizobaki (kama files, upande mrefu >=1600px; za sasa nyingi ni 570-900px tu, hasa Prison Island), bei (hiari) na maoni halisi ya wateja.
5. Mteja apitie maneno ya kurasa za huduma kwenye portal (Services > huduma > Guest detail page), hasa "Usually included", na tafsiri (sehemu "Translations"; mzungumzaji wa kila lugha akiwezekana).
6. Kupunguza uzito wa simu: picha ndogo (thumbnail ~200px) kwa duara/orodha; inahitaji field mpya kwenye Category (ruhusa ya schema kwanza).
7. Hiari (haijaamuliwa kama ni ya ziada): link ya siri ya ripoti kwa kila hoteli.

Ilisasishwa mwisho: 2026-12-20 (fomu ya booking kama popup)
