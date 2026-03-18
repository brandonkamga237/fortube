<div align="center">

# ForTube

**Téléchargeur YouTube haute performance — interface premium, streaming SSE, dashboard analytique.**

<a href="#english">
<img src="https://img.shields.io/badge/English-README-blue?style=for-the-badge" alt="English README" />
</a>
<a href="#french">
<img src="https://img.shields.io/badge/README-Fran%C3%A7ais-blue?style=for-the-badge" alt="README Français" />
</a>

![GitHub Stars](https://img.shields.io/github/stars/brandoniscoding/fortube?style=flat&color=ff4500)
![GitHub Forks](https://img.shields.io/github/forks/brandoniscoding/fortube?style=flat&color=2ed573)
![License](https://img.shields.io/badge/license-MIT-orange.svg)
![Python](https://img.shields.io/badge/python-3.13+-3776ab.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688.svg)
![React](https://img.shields.io/badge/React-19-61dafb.svg)

<sub>Designed and built by <a href="https://github.com/brandoniscoding">brandoniscoding</a></sub>

</div>

---

<a id="english"></a>

## Overview

ForTube is a self-hostable YouTube downloader with a premium dark-themed interface. Paste a link, select a quality tier, and your file downloads in seconds — with live speed, ETA, and progress streaming directly in the browser. A protected admin dashboard tracks every download with geolocation, charts, and activity logs.

---

## Features

### Downloader
- **6 quality tiers** — Best, 1080p, 720p, 480p, 360p, Audio-only — selectable before download
- **Format selector** — fetches available formats with file size estimates per video
- **Clipboard detection** — auto-pastes YouTube URLs from clipboard on page load
- **Accelerated downloads** — aria2c (8 parallel connections) + 4 concurrent HLS/DASH fragment downloads
- **Real-time progress** — live speed (MB/s), ETA, percentage, and status text via SSE
- **Polling fallback** — automatic switch to REST polling every 1s if SSE connection fails
- **Stop button** — cancels an in-progress download cleanly
- **In-browser preview** — embedded video player with HTTP Range / seek support after download
- **Auto-download** — browser file save triggers automatically on completion

### Backend
- **Metadata cache** — 30-minute TTL per URL, avoids double yt-dlp calls between `/formats` and `/download`
- **Rate limiter** — sliding-window, 5 requests per 60 seconds per IP
- **Geolocation** — ip-api.com lookup per download (private IPs return "Local")
- **Error categorization** — yt-dlp exceptions mapped to user-friendly messages (age-restricted, private, removed, copyright, live stream, login required, network error…)
- **Bounded thread pool** — max 4 workers (CPU-aware), prevents memory growth under load
- **SQLite analytics** — WAL mode, every download event recorded with status, duration, format, location

### Admin Dashboard (`/admin`)
- Password-protected (8-character `ADMIN_SECRET`)
- **Overview** — total downloads, success rate %, downloads today, unique IPs today
- **14-day chart** — area chart of daily download counts
- **Status breakdown** — pie chart (success / failed / cancelled / pending)
- **Countries** — top 10 countries by download count with bar chart
- **Activity log** — 20 most recent events with timestamp, URL, location, status badge

---

## Stack

| Layer | Technology | Version |
|---|---|---|
| Frontend framework | React | 19.2.0 |
| Language | TypeScript | 5.9.3 |
| Build tool | Vite | 7.3.1 |
| Styling | Tailwind CSS | 4.2.1 |
| Animations | Framer Motion | 12.34.5 |
| Charts | Recharts | 2.15.4 |
| UI components | shadcn/ui + Radix UI | latest |
| Icons | Lucide React + Phosphor | latest |
| Backend framework | FastAPI | ≥ 0.135.1 |
| Language | Python | ≥ 3.13 |
| Server | Uvicorn | bundled |
| Downloader | yt-dlp | ≥ 2026.2.21 |
| Database | SQLite (WAL) | stdlib |
| Env management | python-dotenv | ≥ 1.0.0 |
| Package manager (API) | uv | latest |
| Package manager (frontend) | pnpm | latest |

---

## Architecture

```
fortube/
├── api/
│   ├── src/
│   │   ├── main.py                  # FastAPI app factory
│   │   ├── core/
│   │   │   ├── config.py            # Settings + .env loader
│   │   │   ├── sse_manager.py       # Server-Sent Events broadcaster
│   │   │   ├── rate_limiter.py      # Sliding-window per-IP limiter
│   │   │   ├── metadata_cache.py    # TTL cache for VideoInfo
│   │   │   ├── error_categorizer.py # yt-dlp errors → user messages
│   │   │   ├── geolocation.py       # ip-api.com lookup
│   │   │   └── stats.py             # Global download counter
│   │   ├── controllers/
│   │   │   ├── download_controller.py
│   │   │   ├── video_controller.py
│   │   │   └── admin_controller.py
│   │   ├── services/
│   │   │   ├── download_service.py  # ThreadPoolExecutor, download orchestration
│   │   │   └── video_info_service.py
│   │   ├── infrastructure/
│   │   │   ├── youtube_client.py    # yt-dlp wrapper + aria2c
│   │   │   ├── database.py          # SQLite wrapper, schema migrations
│   │   │   ├── analytics_repository.py
│   │   │   ├── storage_manager.py   # File I/O
│   │   │   └── task_repository.py   # In-memory task store
│   │   └── models/                  # Pydantic request/response types
│   └── tests/
│       ├── unit/                    # 59 unit tests
│       └── integration/             # 21 integration tests (TestClient)
│
└── frontend/
    └── src/
        ├── App.tsx                  # State machine (idle/loading/stopping/success/error)
        ├── components/
        │   ├── features/
        │   │   ├── hero.tsx         # Main UI, progress card, format selector
        │   │   ├── format-selector.tsx
        │   │   ├── preview-dialog.tsx
        │   │   └── error-state.tsx
        │   ├── admin/
        │   │   ├── AdminApp.tsx
        │   │   ├── Dashboard.tsx
        │   │   └── LoginGate.tsx
        │   └── layout/
        │       ├── header.tsx
        │       └── footer.tsx
        ├── hooks/
        │   └── useSSE.ts            # EventSource with dev-mode direct connection
        └── types/
            └── index.ts
```

---

## API Reference

### Download

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/download` | Start download — body: `{url, format_id?}` — returns `{taskId, status}` |
| `GET` | `/api/download/stream/{task_id}` | SSE stream — emits `{progress, status, speed, eta, title, fileSize, …}` |
| `GET` | `/api/download/progress/{task_id}` | Polling fallback — same fields as SSE payload |
| `GET` | `/api/download/result/{task_id}` | Final metadata after completion |
| `DELETE` | `/api/download/{task_id}` | Cancel + delete task and file |

### Video

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/formats?url=…` | Available quality tiers with file sizes (cached 30 min) |
| `GET` | `/api/info?url=…` | Video metadata (title, thumbnail, duration, uploader) |
| `GET` | `/api/stream/{file_id}` | Download file as attachment |
| `GET` | `/api/preview/{file_id}` | Serve file inline with HTTP Range / 206 support |
| `DELETE` | `/api/file/{file_id}` | Delete stored file |

### Admin (requires `X-Admin-Key` header)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/admin/overview` | KPI stats (total, rate, today, unique IPs, status breakdown) |
| `GET` | `/api/admin/daily?days=14` | Daily counts for last N days |
| `GET` | `/api/admin/countries` | Top 10 countries by download count |
| `GET` | `/api/admin/recent` | 20 most recent events |

### Utility

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/stats` | `{totalDownloads: int}` — live platform counter |
| `GET` | `/health` | `{status: "healthy"}` — health check |

---

## Quick Start

### Prerequisites

- Python 3.13+ and [uv](https://docs.astral.sh/uv/)
- Node.js 18+ and [pnpm](https://pnpm.io/)
- aria2c *(optional — improves download speed)*

```bash
# Install aria2c on Ubuntu/Debian
sudo apt install aria2
```

### Installation

```bash
git clone https://github.com/brandoniscoding/fortube.git
cd fortube
```

**Backend**

```bash
cd api
uv sync
cp .env.example .env
# Open .env and set ADMIN_SECRET to an 8-character code of your choice
uv run uvicorn src.main:app --reload --port 8000
```

**Frontend**

```bash
cd frontend
pnpm install
pnpm dev
```

| | URL |
|---|---|
| App | http://localhost:5173 |
| API docs (Swagger) | http://localhost:8000/docs |
| Admin dashboard | http://localhost:5173/admin |

---

## Configuration

All variables are optional — defaults work out of the box.

```env
# api/.env

ADMIN_SECRET=FT2024AB        # 8-char key for /admin endpoints (X-Admin-Key header)
DOWNLOAD_FOLDER=storage/downloads   # Where video files are saved
DB_PATH=storage/analytics.db        # SQLite database path
HOST=0.0.0.0                         # Bind address
PORT=8000                            # Bind port
DEBUG=false                          # Uvicorn reload mode
```

---

## Database Schema

All download activity is stored in a single SQLite table:

| Column | Type | Description |
|---|---|---|
| `task_id` | TEXT | UUID per download |
| `video_url` | TEXT | YouTube URL |
| `ip_address` | TEXT | Visitor IP |
| `country` / `city` | TEXT | From ip-api.com (or "Local" / "Unknown") |
| `status` | TEXT | `pending \| success \| failed \| cancelled` |
| `format_id` | TEXT | Selected quality tier |
| `video_duration` | INTEGER | Seconds |
| `download_duration_ms` | INTEGER | Time to complete |
| `error_message` | TEXT | User-friendly error description |
| `error_type` | TEXT | `age_restricted \| private \| removed \| copyright \| live_stream \| network \| …` |
| `created_at` | DATETIME | Event timestamp |
| `completed_at` | DATETIME | Terminal timestamp |

---

## Tests

```bash
cd api

# Full suite (80 tests)
uv run pytest tests/ -v

# Unit tests only (59 tests)
uv run pytest tests/unit/ -v

# Integration tests only (21 tests)
uv run pytest tests/integration/ -v
```

**Unit tests cover:** rate limiter, metadata cache, error categorizer, geolocation, analytics repository, download service.

**Integration tests cover:** all HTTP endpoints via FastAPI `TestClient` with mocked yt-dlp — download start/cancel/delete, rate limiting (429), admin auth (401/200), format fetch, HTTP 206 Range response.

---

## Contributing

Contributions are welcome. Open an issue first for any significant change.

```bash
git checkout -b feature/your-feature
git commit -m "feat: describe your change"
git push origin feature/your-feature
# Then open a pull request
```

---

## License

MIT License — Copyright © 2025 [brandoniscoding](https://github.com/brandoniscoding). All rights reserved.

---

## Acknowledgments

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — the engine powering all downloads
- [FastAPI](https://fastapi.tiangolo.com/) — modern async Python web framework
- [ip-api.com](https://ip-api.com/) — IP geolocation service

---

<div align="center">

**[Français](#french) · [English](#english)**

<sub>Designed and built by <a href="https://github.com/brandoniscoding">brandoniscoding</a></sub>

</div>

---
---

<a id="french"></a>

## Vue d'ensemble

ForTube est un téléchargeur YouTube auto-hébergeable avec une interface premium en thème sombre. Collez un lien, sélectionnez une qualité, et votre fichier se télécharge en quelques secondes — avec la vitesse, l'ETA et la progression en direct dans le navigateur. Un tableau de bord admin protégé enregistre chaque téléchargement avec géolocalisation, graphiques et journal d'activité.

---

## Fonctionnalités

### Téléchargeur
- **6 niveaux de qualité** — Meilleur, 1080p, 720p, 480p, 360p, Audio seul — sélectionnables avant le téléchargement
- **Sélecteur de format** — récupère les formats disponibles avec les tailles de fichier par vidéo
- **Détection presse-papiers** — colle automatiquement les URLs YouTube au chargement de la page
- **Téléchargements accélérés** — aria2c (8 connexions parallèles) + 4 fragments HLS/DASH simultanés
- **Progression en temps réel** — vitesse (MB/s), ETA, pourcentage, et statut via SSE
- **Repli polling** — bascule automatiquement vers le polling REST toutes les 1s si SSE échoue
- **Bouton Stop** — annule proprement un téléchargement en cours
- **Aperçu intégré** — lecteur vidéo navigateur avec support HTTP Range / seek après téléchargement
- **Téléchargement automatique** — la sauvegarde fichier se déclenche automatiquement à la fin

### Backend
- **Cache de métadonnées** — TTL 30 minutes par URL, évite les double appels yt-dlp entre `/formats` et `/download`
- **Limiteur de débit** — fenêtre glissante, 5 requêtes par 60 secondes par IP
- **Géolocalisation** — lookup ip-api.com par téléchargement (IPs privées retournent "Local")
- **Catégorisation des erreurs** — exceptions yt-dlp mappées en messages lisibles (restreint à l'âge, privé, supprimé, copyright, stream live, connexion requise, erreur réseau…)
- **Pool de threads borné** — max 4 workers (adaptatif CPU), évite la croissance mémoire sous charge
- **Analytiques SQLite** — mode WAL, chaque événement de téléchargement enregistré avec statut, durée, format, localisation

### Tableau de Bord Admin (`/admin`)
- Protégé par mot de passe (8 caractères — `ADMIN_SECRET`)
- **Vue d'ensemble** — total des téléchargements, taux de succès %, téléchargements aujourd'hui, IPs uniques aujourd'hui
- **Graphique 14 jours** — courbe des téléchargements quotidiens
- **Répartition des statuts** — camembert (succès / échecs / annulés / en attente)
- **Pays** — top 10 pays par téléchargements avec graphique à barres
- **Journal d'activité** — 20 événements récents avec horodatage, URL, localisation, badge de statut

---

## Stack

| Couche | Technologie | Version |
|---|---|---|
| Framework frontend | React | 19.2.0 |
| Langage | TypeScript | 5.9.3 |
| Build | Vite | 7.3.1 |
| Styles | Tailwind CSS | 4.2.1 |
| Animations | Framer Motion | 12.34.5 |
| Graphiques | Recharts | 2.15.4 |
| Composants UI | shadcn/ui + Radix UI | latest |
| Icônes | Lucide React + Phosphor | latest |
| Framework backend | FastAPI | ≥ 0.135.1 |
| Langage | Python | ≥ 3.13 |
| Serveur | Uvicorn | bundled |
| Téléchargeur | yt-dlp | ≥ 2026.2.21 |
| Base de données | SQLite (WAL) | stdlib |
| Env | python-dotenv | ≥ 1.0.0 |
| Gestionnaire de paquets API | uv | latest |
| Gestionnaire de paquets frontend | pnpm | latest |

---

## Démarrage Rapide

### Prérequis

- Python 3.13+ et [uv](https://docs.astral.sh/uv/)
- Node.js 18+ et [pnpm](https://pnpm.io/)
- aria2c *(optionnel — améliore la vitesse de téléchargement)*

```bash
# Installer aria2c sur Ubuntu/Debian
sudo apt install aria2
```

### Installation

```bash
git clone https://github.com/brandoniscoding/fortube.git
cd fortube
```

**Backend**

```bash
cd api
uv sync
cp .env.example .env
# Ouvrez .env et définissez ADMIN_SECRET avec un code de 8 caractères
uv run uvicorn src.main:app --reload --port 8000
```

**Frontend**

```bash
cd frontend
pnpm install
pnpm dev
```

| | URL |
|---|---|
| Application | http://localhost:5173 |
| Docs API (Swagger) | http://localhost:8000/docs |
| Tableau de bord admin | http://localhost:5173/admin |

---

## Configuration

Toutes les variables sont optionnelles — les valeurs par défaut fonctionnent sans configuration.

```env
# api/.env

ADMIN_SECRET=FT2024AB               # Clé 8 chars pour /admin (header X-Admin-Key)
DOWNLOAD_FOLDER=storage/downloads   # Répertoire de stockage des vidéos
DB_PATH=storage/analytics.db        # Chemin de la base SQLite
HOST=0.0.0.0                         # Adresse d'écoute
PORT=8000                            # Port d'écoute
DEBUG=false                          # Mode rechargement Uvicorn
```

---

## Tests

```bash
cd api

# Suite complète (80 tests)
uv run pytest tests/ -v

# Tests unitaires (59 tests)
uv run pytest tests/unit/ -v

# Tests d'intégration (21 tests)
uv run pytest tests/integration/ -v
```

---

## Contribuer

Les contributions sont les bienvenues. Ouvrez une issue avant tout changement significatif.

```bash
git checkout -b feature/votre-fonctionnalite
git commit -m "feat: description du changement"
git push origin feature/votre-fonctionnalite
# Puis ouvrez une pull request
```

---

## Licence

Licence MIT — Copyright © 2025 [brandoniscoding](https://github.com/brandoniscoding). Tous droits réservés.

---

## Remerciements

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — le moteur derrière tous les téléchargements
- [FastAPI](https://fastapi.tiangolo.com/) — framework web Python moderne et asynchrone
- [ip-api.com](https://ip-api.com/) — service de géolocalisation IP

---

<div align="center">

**[English](#english) · [Français](#french)**

<sub>Conçu et développé par <a href="https://github.com/brandoniscoding">brandoniscoding</a></sub>

</div>
