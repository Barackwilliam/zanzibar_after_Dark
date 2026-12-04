# Kuweka mfumo hewani (Supabase + VPS)

Mwongozo huu unaeleza jinsi ya kuweka Zanzibar After Dark kwenye production: database na picha
kwenye Supabase, app ya Django kwenye VPS ndogo (Ubuntu) nyuma ya nginx.

> Kabla ya kuchapisha QR yoyote: `PUBLIC_BASE_URL` lazima iwe domain halisi
> (`https://zanzibarafterdark.com`). QR zinachapisha link hii milele.

## 1. Supabase

1. Tengeneza project. Chagua region moja na VPS (mfano Frankfurt `eu-central-1`), ili kila query isichelewe.
2. **Database → Connect → Session pooler**: nakili connection string (port 5432). Hiyo ndiyo `DATABASE_URL`.
   (Direct connection ya Supabase ni IPv6 tu; session pooler inafanya kazi kwenye VPS yoyote.)
3. **Storage → New bucket**: jina `media`, weka **Public**.
4. **Storage → Settings → S3 Connection → New access key**: unapata Access key ID na Secret.
   Region inaonekana hapo hapo (`SUPABASE_STORAGE_REGION`).
5. Project ref ni sehemu ya URL ya project: `https://<project-ref>.supabase.co`.

Kinga: kila `migrate` inawasha RLS na kuondoa ruhusa za `anon`/`authenticated` kwenye tables zote,
kwa hiyo anon key ya Supabase haiwezi kusoma data ya mfumo (apps/core/supabase.py).

## 2. VPS (Ubuntu 24.04)

```bash
sudo apt update && sudo apt install -y python3-venv python3-dev nginx certbot python3-certbot-nginx git
sudo adduser --system --group --home /srv/zad zad
sudo -u zad git clone <repo-url> /srv/zad/app
cd /srv/zad/app
sudo -u zad python3 -m venv .venv
sudo -u zad .venv/bin/pip install -r requirements.txt
sudo -u zad cp .env.example .env   # kisha jaza values (angalia hapa chini)
sudo -u zad .venv/bin/python manage.py migrate
sudo -u zad .venv/bin/python manage.py collectstatic --noinput
sudo -u zad .venv/bin/python manage.py seed_demo --whatsapp 2557XXXXXXXX --no-hotels
sudo -u zad .venv/bin/python manage.py createsuperuser
```

`.env` ya production:

```
DEBUG=false
SECRET_KEY=<python -c "import secrets;print(secrets.token_urlsafe(50))">
ALLOWED_HOSTS=zanzibarafterdark.com,www.zanzibarafterdark.com
CSRF_TRUSTED_ORIGINS=https://zanzibarafterdark.com,https://www.zanzibarafterdark.com
PUBLIC_BASE_URL=https://zanzibarafterdark.com
DATABASE_URL=<session pooler string kutoka Supabase>
SUPABASE_PROJECT_REF=<project-ref>
SUPABASE_STORAGE_BUCKET=media
SUPABASE_STORAGE_REGION=<region>
SUPABASE_S3_ACCESS_KEY_ID=<key id>
SUPABASE_S3_SECRET_ACCESS_KEY=<secret>
NUM_PROXIES=1
```

`chmod 600 .env`. Faili hili lisiingie git kamwe.

## 3. gunicorn (systemd)

`/etc/systemd/system/zad.service`:

```ini
[Unit]
Description=Zanzibar After Dark
After=network.target

[Service]
User=zad
Group=www-data
WorkingDirectory=/srv/zad/app
ExecStart=/srv/zad/app/.venv/bin/gunicorn config.wsgi --workers 3 --bind unix:/run/zad/zad.sock --access-logfile -
RuntimeDirectory=zad
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now zad
```

## 4. nginx + HTTPS

`/etc/nginx/sites-available/zad`:

```nginx
server {
    server_name zanzibarafterdark.com www.zanzibarafterdark.com;
    client_max_body_size 15M;   # upload ya picha

    gzip on;
    gzip_types text/css application/javascript image/svg+xml application/json;

    location /static/ {
        alias /srv/zad/app/staticfiles/;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    location / {
        proxy_pass http://unix:/run/zad/zad.sock;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/zad /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d zanzibarafterdark.com -d www.zanzibarafterdark.com
```

Kagua: `https://zanzibarafterdark.com/healthz` irudishe `{"status": "ok", "database": true}`.

## 5. Kusasisha (update)

```bash
cd /srv/zad/app && sudo -u zad git pull
sudo -u zad .venv/bin/pip install -r requirements.txt
sudo -u zad .venv/bin/python manage.py migrate
sudo -u zad .venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart zad
```

## 6. Backups

Supabase Free haina backups za kila siku. Kwenye Free, weka cron ya `pg_dump` kila usiku:

```bash
0 2 * * * pg_dump "$DATABASE_URL" | gzip > /srv/zad/backups/zad-$(date +\%F).sql.gz
```

(Supabase Pro ina backups za kila siku zenyewe.) Picha ziko kwenye bucket ya Supabase.

## Makabidhiano kwa mteja

- Akaunti ya portal: `/portal/` (mteja abadilishe password mara ya kwanza: Change password).
- Funguo zote ziko kwenye `.env` ya VPS na Supabase dashboard ya mteja.
- QR zinaelekeza `PUBLIC_BASE_URL/h/<token>`: zitaendelea kufanya kazi madamu domain inaelekeza kwenye mfumo huu.
