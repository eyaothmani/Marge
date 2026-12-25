# Marge

Dépose ton cours, Marge te le réexplique : partie par partie, en français, en anglais ou en derja, avec un schéma, un exemple, un quiz et une vidéo où une prof dessine dans ton cahier.

[![Voir la démo](docs/cours.jpg)](docs/demo.mp4)

[Voir la démo (1 min 25)](docs/demo.mp4). Son contenu a été préparé à l'avance, et sa voix diffère de celle de l'application.

| Réexplication avec un calcul | Vidéo |
|---|---|
| ![Réexplication](docs/reexplication.jpg) | ![Vidéo](docs/video.jpg) |

## Fonctionnalités

| Statut | Fonctionnalité |
|---|---|
| Fait | Dépôt d'un PDF ou d'un `.pptx` (20 Mo au maximum) |
| Fait | Cours visuel : carte du cours, points à retenir, un schéma par partie, exemples, définitions |
| Fait | « Je n'ai pas compris » : une partie réexpliquée autrement, avec un exemple ou un calcul pas à pas |
| Fait | Schémas de calcul recomptés par le serveur : une égalité fausse n'est pas montrée |
| Fait | Questions sur le document : lu en entier s'il est court, par recherche (embeddings, FAISS) s'il est long |
| Fait | Sélection d'un passage : expliquer, donner un exemple, résumer |
| Fait | Lecture à voix haute du résumé et de chaque partie, en français, en anglais ou en derja tunisienne |
| Fait | « Explique avec tes mots » : l'étudiant écrit ou parle, la prof dit ce qui est juste, oublié ou faux |
| Fait | Quiz corrigé |
| Fait | Vidéo dans un cahier : une prof animée, un dessin par idée, récapitulatif, question, sous-titres et chapitres |
| Prévu | PDF scannés (OCR) |

## Services gratuits utilisés

| Besoin | Outil | Limite |
|---|---|---|
| Explications, réponses, quiz | API Gemini, offre gratuite | Quota par minute et par jour ; Google peut utiliser les textes envoyés |
| Voix | `edge-tts` | Service en ligne non officiel, sans garantie |
| Recherche dans le cours | `intfloat/multilingual-e5-small` | Tourne en local |
| Vidéo | PyMuPDF et ffmpeg (`imageio-ffmpeg`) | Tourne en local |

Chaque cours et chaque vidéo sont enregistrés dans `backend/storage/`, pour ne pas dépenser le quota deux fois.

Icônes, polices et voix de la démo : voir [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Architecture

```
PDF / PPTX → texte par page ─┬→ Gemini → cours ─┬→ quiz (en arrière-plan)
                             │                   └→ script (à la demande) → cahier animé + voix → vidéo
                             ├→ document court : Gemini → réponse + pages
                             └→ document long : chunks → embeddings → FAISS → Gemini → réponse + pages
```

Le backend suit une architecture hexagonale :

- `domain/` : entités et règles métier, sans framework
- `application/` : cas d'utilisation et ports (interfaces)
- `infrastructure/` : adaptateurs PDF, PPTX, Gemini, voix, vidéo, embeddings, FAISS, persistance
- `presentation/` : API FastAPI

## Stack

Python 3.12 · FastAPI · PyMuPDF · Gemini · edge-tts · ffmpeg · sentence-transformers · FAISS · pytest · React 19 + TypeScript + Vite · Vitest · Docker · GitHub Actions

## Clé Gemini

1. Crée une clé gratuite sur <https://aistudio.google.com/apikey>.
2. Copie `.env.example` sous le nom `.env`, à la racine du dépôt.
3. Colle la clé après `GEMINI_API_KEY=`. Le fichier `.env` n'est jamais commité.

## Lancer en local

**Backend** (Python 3.12) :

```bash
cd backend
python -m venv .venv
# Windows : .venv\Scripts\activate   ·   Linux/macOS : source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[dev,rag]"
uvicorn apps.api.main:app --reload
```

API : http://localhost:8000 · Swagger : http://localhost:8000/docs

**Frontend** (Node 22) :

```bash
cd frontend
npm ci
npm run dev
```

Interface : http://localhost:5173

Le modèle de recherche (quelques centaines de Mo) n'est téléchargé que pour un long document, au-delà de 80 000 caractères.

## Lancer avec Docker

```bash
docker compose up --build
```

- API : http://localhost:8000/docs
- Interface : http://localhost:5173

## API

Voir [`backend/docs/api.md`](backend/docs/api.md), ou Swagger une fois le serveur lancé.

## Essayer

Le dossier [`exemples-cours`](exemples-cours) contient quatre cours prêts à déposer.

## Tests

```bash
cd backend && pytest
cd frontend && npm run test
```

La CI GitHub Actions lance le lint et les tests du backend, puis le lint, les tests et le build du frontend à chaque push.
