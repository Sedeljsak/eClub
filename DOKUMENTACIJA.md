# eClub – Kratka dokumentacija izvedenega dela

Backend in integracija s frontendom sta bila izdelana v ogrodju **Django 6.1.3** (SQLite) na podlagi predlog iz datoteke `Koda_novodila.txt` ter fizičnega modela baze iz `dbdiagram.io`.

---

## Pregled spremenjenih in ustvarjenih datotek

### 1. Nastavitve in usmerjanje (`config/`)
- **`config/settings.py`**
  - Dodana mapa `templates/` v `TEMPLATES['DIRS']`.
  - Nastavljen slovenski jezik (`LANGUAGE_CODE = 'sl'`) in časovni pas (`TIME_ZONE = 'Europe/Ljubljana'`).
  - Nastavljene poti za prijavo/odjavo (`LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`).
- **`config/urls.py`**
  - Povezane poti iz aplikacij `accounts` in `clubs` ter Django administracija (`/admin/`).

### 2. Uporabniki in avtentikacija (`accounts/`)
- **`accounts/models.py`**
  - Model `User` (tabela `uporabnik`), ki razširja `AbstractUser` s polji `vloga` (`GLAVNI_ADMIN`, `ADMIN_NK`, `TRENER`, `IGRALEC`) in `klub` (FK na `Klub`, lahko `NULL` za glavnega admina).
  - Dodani pomožni lastnosti `polno_ime` in `inicialke`.
- **`accounts/views.py`** in **`accounts/urls.py`**
  - `domov` (`/`): samodejno preusmeri uporabnika glede na vlogo na `/igralec/`, `/trener/`, `/admin-nk/` ali `/admin/`.
  - `prijava` (`/prijava/`): prijava uporabnikov z jasnim sporočilom ob napačnem geslu ali deaktiviranem računu (`is_active = False`).
  - `odjava` (`/odjava/`): odjava in preusmeritev na prijavo.
- **`accounts/admin.py`**
  - Registracija modela `User` v Django Adminu s polji `vloga` in `klub`.

### 3. Klubski modeli, pogledi in JSON API-ji (`clubs/`)
- **`clubs/models.py`** (usklajeno z `dbdiagram.io`)
  - `Klub` (`klub`): ime, mesto, čas nastanka.
  - `IgralecProfil` (`igralec_profil`): 1-na-1 povezan z `User` (pozicija, številka dresa, datum rojstva, višina, teža, močna noga, status).
  - `Jedilnik` (`jedilnik`): klubski obroki (naziv, opis za hover prikaz, kalorije).
  - `Urnik` (`urnik`): dogodki kluba (`trening`, `tekma`, `obrok`, `ostalo`) z opcijsko povezavo na `Jedilnik`.
  - `Komentar` (`komentar`): zasebni komentarji trenerja posameznemu igralcu (`trening` ali `tekma`, opcijski dogodek).
  - `Postavitev` (`postavitev`) in `PostavitevIgralec` (`postavitev_igralec`): taktične postavitve (`4-3-3`, `4-4-2`, `3-5-2`) z omejitvami unikatnosti igralca in pozicije v postavitvi.
- **`clubs/views.py`** in **`clubs/urls.py`**
  - Nadzor dostopa po vlogah (`vloga_zahtevana`) za HTML poglede in API končne točke:
    - **Igralec (`/igralec/`)**:
      - `GET /api/igralec/urnik/?week_start=YYYY-MM-DD` – tedenski urnik kluba (vključno s podatki jedilnika ob hoverju).
      - `GET /api/igralec/komentarji/` – izključno zasebni komentarji prijavljenega igralca.
    - **Trener (`/trener/`)**:
      - `GET /api/trener/dashboard/` – pregled igralcev, postavitev, urnika in komentarjev kluba.
      - `POST /api/trener/postavitve/`, `PUT/DELETE /api/trener/postavitve/<id>/` – ustvarjanje, urejanje in shranjevanje taktične table (transakcijsko z validacijo unikatnosti).
      - `POST /api/trener/urnik/`, `DELETE /api/trener/urnik/<id>/` – dodajanje in brisanje treningov ter tekem.
      - `POST /api/trener/komentarji/` – dodajanje zasebnih komentarjev igralcem.
    - **Admin NK (`/admin-nk/`)**:
      - `GET /api/admin-nk/dashboard/` – pregled članov kluba, jedilnikov in načrtovanih obrokov.
      - `POST /api/admin-nk/clani/`, `PUT /api/admin-nk/clani/<id>/`, `POST /api/admin-nk/clani/<id>/toggle-active/` – dodajanje, urejanje ter omogočanje/onemogočanje računov (`is_active`).
      - `POST /api/admin-nk/jedilniki/`, `PUT/DELETE /api/admin-nk/jedilniki/<id>/` – upravljanje klubske knjižnice jedilnikov.
      - `POST /api/admin-nk/urnik-obrok/`, `DELETE /api/admin-nk/urnik-obrok/<id>/` – dodajanje in odstranjevanje obrokov na klubskem urniku.
- **`clubs/admin.py`**
  - Registracija vseh modelov v Django Adminu (vključno z inline urejanjem igralcev v postavitvi).
- **`clubs/management/commands/seed_eclub.py`**
  - Ukaz `python manage.py seed_eclub`, ki ustvari demo klub **NK eClub**, uporabnike, 12 igralcev, jedilnike, tedenski urnik, postavitve in komentarje.
- **`clubs/tests.py`**
  - 5 avtomatskih testov za preusmeritve po vlogah, dovoljenja, zasebnost komentarjev, taktične postavitve, urnik in upravljanje članov/jedilnikov.

### 4. Frontend predloge povezane z backendom (`templates/`)
- **`templates/accounts/login.html`** – prijavna stran v stilu eClub.
- **`templates/clubs/igralec.html`** – pogled za igralca (tedenski urnik s hover jedilnikom, zasebni komentarji, profil igralca) povezan na `/api/igralec/...`.
- **`templates/clubs/trener.html`** – pogled za trenerja (taktična tabla z drag-and-drop, seznam igralcev, urnik, komentarji) povezan na `/api/trener/...`.
- **`templates/clubs/admin_nk.html`** – pogled za Admina NK (upravljanje članov in `is_active`, jedilniki, dodajanje obrokov na urnik) povezan na `/api/admin-nk/...`.

---

## Zagon projekta

```bash
source .venv/bin/activate
python manage.py migrate
python manage.py seed_eclub
python manage.py runserver
```

Odpri brskalnik na: `http://127.0.0.1:8000/`

### Demo uporabniški računi
- **Admin NK**: `jstrbelj_admin` / `eclub1234`
- **Trener**: `osedeljsak` / `eclub1234`
- **Igralec**: `npurgar` / `eclub1234` (tudi ostali igralci, npr. `lhorvat`, `lnovak`)
- **Glavni admin (Django Admin)**: `admin` / `admin1234`
