# tobiasheck.de

Persönliche Homepage mit Blog. Die Artikel sind einfache Textdateien (Markdown), daraus baut ein kleines Skript die fertige Website. Kein CMS, keine Datenbank, keine Cookies, kein Tracking.

## Aufbau

| Ordner / Datei | Was drin ist |
|---|---|
| `content/posts/` | Die Artikel, eine Datei pro Artikel |
| `content/posts/_vorlage.md` | Vorlage für neue Artikel (wird nicht veröffentlicht) |
| `content/pages/` | Impressum und Datenschutz |
| `data/site.yml` | Texte der Startseite, Themen/Tags, E-Mail, LinkedIn |
| `data/work.yml` | Inhalte der Seite „Work“ (Werdegang, Schwerpunkte) |
| `templates/` | HTML-Vorlagen (Layout) |
| `static/` | CSS, Schriften, Foto, Favicon |
| `build.py` | Baut die Seite nach `dist/` |

## Einen Artikel schreiben

1. `content/posts/_vorlage.md` kopieren und umbenennen, z. B. `2026-12-10-why-transition-plans-fail.md`.
   Der Teil nach dem Datum wird die Adresse: `tobiasheck.de/writing/why-transition-plans-fail/`.
2. Oben ausfüllen:
   - `title:` Titel
   - `date:` Datum (JJJJ-MM-TT)
   - `tags:` z. B. `[Climate, Politics]` – neue Tags sind erlaubt und bekommen automatisch eine eigene Seite
   - `kind:` `note` (kurz) oder `essay` (länger)
   - `draft: true` solange es ein Entwurf ist
3. Darunter den Text schreiben. Der erste Absatz wird größer gesetzt und als Teaser genutzt.
4. Zum Veröffentlichen die Zeile `draft: true` löschen.

Lesezeit, Tag-Seiten, RSS-Feed und Sitemap entstehen automatisch.

**Formatierung (Markdown):** `**fett**`, `*kursiv*`, `[Link](https://…)`, `## Zwischenüberschrift`, `> Zitat`, `- Liste`, Bilder mit `![Beschreibung](/img/datei.jpg)` (Bild nach `static/img/` legen).

## Vorschau auf dem eigenen Rechner

```bash
pip install -r requirements.txt   # einmalig
python3 build.py --serve          # baut inkl. Entwürfen, dann http://localhost:8000 öffnen
```

## Veröffentlichen (GitHub Pages)

Die Seite liegt in einem GitHub-Repository. Bei jedem Push auf `main` baut GitHub sie automatisch und stellt sie online (`.github/workflows/deploy.yml`). Entwürfe gehen dabei nie online.

Einmalig einrichten:

1. Repository auf GitHub anlegen und diesen Ordner hochladen.
2. Im Repository: **Settings → Pages → Source: GitHub Actions**.
3. **Settings → Pages → Custom domain:** `tobiasheck.de` eintragen, danach „Enforce HTTPS“ aktivieren.
4. Beim Domain-Anbieter die DNS-Einträge setzen, die GitHub in der Anleitung „Managing a custom domain for your GitHub Pages site“ nennt (A-Einträge für `tobiasheck.de`, CNAME für `www`).

Neue Artikel danach: Datei anlegen, committen, pushen – fertig. Geht auch direkt im Browser auf github.com („Add file → Create new file“).

## Vor dem Livegang

- [ ] Impressum: Anschrift eintragen (`content/pages/impressum.md`)
- [ ] Datenschutz: Hoster eintragen (`content/pages/datenschutz.md`)
- [ ] Beispiel-Artikel löschen (`content/posts/2026-12-0*-example-*.md`)
- [ ] Neues Foto nach `static/img/portrait.jpg` legen (Hochformat, ca. 800 × 1000 px)

Schriften: Inter und Lora (SIL Open Font License), lokal eingebunden – es werden keine Google-Fonts-Server aufgerufen.
