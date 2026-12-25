# API

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/documents` | Liste les documents, du plus récent au plus ancien |
| `POST` | `/documents/upload` | Dépose un PDF ou un `.pptx` (20 Mo au maximum) |
| `GET` | `/documents/{id}` | Informations du document |
| `GET` | `/documents/{id}/file` | Fichier d'origine |
| `GET` | `/documents/{id}/pages` | Texte, page par page |
| `GET` | `/documents/{id}/course?language=fr` | Cours déjà généré, 404 sinon |
| `POST` | `/documents/{id}/course?language=fr` | Génère le cours, ou renvoie celui qui existe |
| `POST` | `/documents/{id}/quiz?language=fr` | Quiz, écrit à la première ouverture |
| `POST` | `/documents/{id}/speech?target=section-0` | Enregistre la lecture à voix haute : `summary`, `section-0` ou `help-1` |
| `GET` | `/documents/{id}/speech?target=section-0` | Enregistrement MP3 |
| `POST` | `/documents/{id}/explanation` | Corrige l'explication de l'étudiant (formulaire : `section_index`, `language`, `text` ou `recording`) |
| `POST` | `/documents/{id}/ask` | Question sur le document |
| `POST` | `/documents/{id}/selection` | Action sur un passage |
| `GET` | `/documents/{id}/help?language=fr` | Réexplications déjà données |
| `POST` | `/documents/{id}/help` | Réexplique une partie : `simpler`, `example` ou `calculation` |
| `POST` | `/documents/{id}/video?language=fr&target=course` | Lance la vidéo : `course`, `section-0` ou `help-1` |
| `GET` | `/documents/{id}/video` | État, progression et chapitres (mêmes paramètres) |
| `GET` | `/documents/{id}/video/file` | Vidéo MP4 |
| `GET` | `/documents/{id}/video/subtitles` | Sous-titres WebVTT |

Langues : `fr`, `en`, `tn` (derja tunisienne).

Actions sur un passage : `summarize`, `explain`, `example`, `expand`, `shorten`, `rewrite`.
