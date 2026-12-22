# playlisty-bpm

Dzieli wskazaną playlistę Spotify na dwie według tempa: przedtreningową i treningową.
Utwory pobiera ze Spotify Web API, a BPM i energię z ReccoBeats (bez klucza).

## Konfiguracja

1. Załóż aplikację na https://developer.spotify.com (wymaga konta Premium) i dodaj
   redirect URI `http://127.0.0.1:8888/callback`.
2. Zainstaluj zależności: `pip install -r requirements.txt`
3. Ustaw zmienne środowiskowe (nie zapisuj ich w repo):

```bash
export SPOTIPY_CLIENT_ID=...
export SPOTIPY_CLIENT_SECRET=...
export SPOTIPY_REDIRECT_URI=http://127.0.0.1:8888/callback
```

## Użycie

```bash
python playlisty_bpm.py LINK            # podgląd i zapis do bpm.csv
python playlisty_bpm.py LINK --create   # tworzy dwie prywatne playlisty
```

## Podział

| Grupa | Warunek |
|---|---|
| przed treningiem | 105-145 BPM i energia od 0,6 |
| trening | 150-185 BPM albo 75-92,5 BPM (dwa kroki na uderzenie) |

Progi zmienisz na górze `playlisty_bpm.py`. Część utworów może nie mieć danych,
a BPM bywa zawyżone lub zaniżone dwukrotnie, więc przed `--create` przejrzyj CSV.
