# Evaluacija udruživanja konekcija u PostgreSQL 16 (PgBouncer)

Prateći repozitorij eksperimentalnog dijela diplomskog rada autora **Meho Balić**.

Cilj eksperimenta je kvantitativno poređenje tri pristupa povezivanju klijenata na PostgreSQL 16 bazu podataka:
- **Direct** – direktan pristup PostgreSQL serveru (port `5432`),
- **Session** – sesijsko udruživanje putem PgBouncer posrednika (`pool_mode = session`, port `6432`),
- **Transaction** – transakcijsko udruživanje putem PgBouncer posrednika (`pool_mode = transaction`, port `6432`).

Testiranja su provedena pomoću alata `pgbench` (TPC-B profil, `Scale Factor 50`, baza veličine ~750 MB) na skali od `50` do `1500` konkurentnih klijenata za dva scenarija:
1. **Perzistentne konekcije** (trajno otvorene sesije tokom testa od 60 s),
2. **Kratkotrajne konekcije / Connection Churn (`-C`)** (nova TCP veza za svaku transakciju).

## Struktura repozitorija

```text
.
├── docker-compose.yml            # PostgreSQL 16 i PgBouncer okruženje sa cgroups limitima
├── config/
│   ├── pgbouncer.ini             # Konfiguracija PgBouncer posrednika (session i transaction alijasi)
│   └── userlist.txt              # Korisnički zapis za trust autentifikaciju
├── scripts/
│   ├── run_benchmarks.sh         # Scenarij 1: perzistentne konekcije + docker stats telemetrija
│   ├── run_churn_benchmarks.sh   # Scenarij 2: kratkotrajne konekcije (-C) + docker stats telemetrija
│   ├── generate_plots.py         # Generisanje TPS i latency grafikona
│   └── generate_resource_plots.py# Generisanje CPU i RAM grafikona
├── results/                      # Prikupljeni CSV rezultati i statistika resursa
├── plots/                        # Generisani grafikoni (300 DPI PNG)
├── requirements.txt              # Python zavisnosti za generisanje grafikona
└── LICENSE                       # MIT licenca
```

## Testno okruženje i preduslovi

Eksperiment je izveden na **Fedora Linux** sistemu uz Docker i `cgroups v2` ograničenja:
- **PostgreSQL 16** (`postgres:16-alpine`): limit `2.0` vCPU, `2048 MiB` RAM, `max_connections=2500`, `shared_buffers=512MB`, `work_mem=4MB`, `maintenance_work_mem=64MB`, `ulimits.nofile=65535`.
- **PgBouncer** (`edoburu/pgbouncer:latest`): `max_client_conn=2500`, `default_pool_size=25`, `min_pool_size=5`, `reserve_pool_size=5`, `reserve_pool_timeout=5`, `ulimits.nofile=65535`.

Potrebni alati na host mašini:
- Docker i Docker Compose (`docker compose`),
- `pgbench` i `psql` (PostgreSQL klijentski alati),
- Python 3 (za ponovno generisanje grafikona).

## Reprodukcija eksperimenta

### 1. Pokretanje kontejnera

```bash
docker compose up -d
```

> **Napomena (SELinux):** U `docker-compose.yml` koristi se oznaka `:ro,Z` za montiranje PgBouncer konfiguracije na Fedora Linuxu sa uključenim SELinux-om. Na distribucijama bez SELinux-a oznaku `,Z` možete ukloniti (ostaviti samo `:ro`).

### 2. Inicijalizacija testne baze (`Scale Factor 50`, ~750 MB)

```bash
pgbench -h 127.0.0.1 -p 5432 -U postgres -i -s 50 benchmark_db
```

### 3. Scenarij 1 – Perzistentne konekcije

```bash
./scripts/run_benchmarks.sh
```

Rezultati se zapisuju u `results/{direct,session,transaction}_benchmark.csv` i `results/{direct,session,transaction}_stats.csv`.

### 4. Podešavanje TCP parametara kernela za Scenarij 2

Pri velikoj brzini otvaranja kratkotrajnih konekcija (iznad ~470 konekcija/s) dolazi do iscrpljivanja efemernih portova u stanju `TIME_WAIT`. Prije pokretanja drugog scenarija primijenite optimizaciju Linux kernela na host sistemu:

```bash
sudo sysctl -w net.ipv4.tcp_tw_reuse=1
sudo sysctl -w net.ipv4.ip_local_port_range="10240 65535"
```

### 5. Scenarij 2 – Kratkotrajne konekcije (`-C`)

```bash
./scripts/run_churn_benchmarks.sh
```

Skripta uključuje pauzu od 65 sekundi između koraka (duže od `TCP_TIMEWAIT_LEN` od 60 s) i zapisuje rezultate u `results/churn_{direct,session,transaction}_benchmark.csv` i `results/churn_{direct,session,transaction}_stats.csv`.

### 6. Generisanje grafikona

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 scripts/generate_plots.py
python3 scripts/generate_resource_plots.py
```

Grafikoni u rezoluciji 300 DPI bit će sačuvani u folderu `plots/`.

## Ključni rezultati (1500 konkurentnih klijenata)

| Scenarij | Režim | Propusnost (TPS) | Prosječna latencija | Potrošnja RAM-a baze |
| :--- | :--- | :---: | :---: | :---: |
| Perzistentne veze | Direct | 490.91 | 3055.54 ms | udar u limit 2048 MiB |
| Perzistentne veze | Transaction | **2158.19** (4,4×) | **695.03 ms** | ~775 MiB |
| Kratkotrajne veze (`-C`) | Direct | 112.06 | 13.39 s | udar u limit 2048 MiB |
| Kratkotrajne veze (`-C`) | Transaction | **1768.61** (15,8×) | **848.12 ms** | < 1000 MiB |

Detaljni sirovi podaci za sve nivoe opterećenja (`50`, `100`, `250`, `500`, `1000`, `1500` klijenata) nalaze se u folderu `results/`, a svi grafikoni u folderu `plots/`.

## Sigurnosna napomena

U konfiguraciji je namjerno korištena `trust` autentifikacija (`POSTGRES_HOST_AUTH_METHOD: trust` i `auth_type = trust`) isključivo u izolovanom lokalnom okruženju, kako bi se eliminisao kriptografski trošak provjere lozinki (SCRAM-SHA-256 / TLS) i izolovao stvarni trošak kreiranja procesa (`fork()`). **Ovakva postavka nije namijenjena za produkcijsku upotrebu.**

