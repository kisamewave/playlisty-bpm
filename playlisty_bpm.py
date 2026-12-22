"""Dzieli playlistę Spotify na dwie według BPM: przedtreningową i treningową.

Instalacja:  pip install spotipy requests
Zmienne:     SPOTIPY_CLIENT_ID, SPOTIPY_CLIENT_SECRET,
             SPOTIPY_REDIRECT_URI=http://127.0.0.1:8888/callback

Podgląd + CSV:       python playlisty_bpm.py LINK_DO_PLAYLISTY
Utworzenie playlist: python playlisty_bpm.py LINK_DO_PLAYLISTY --create
"""
import argparse
import csv
import re
import time

import requests

SPOTIFY = "https://api.spotify.com/v1"
RECCO = "https://api.reccobeats.com/v1"

# --- progi do dostrojenia ---
PRE_BPM = (105, 145)     # przed treningiem
PRE_MIN_ENERGY = 0.6     # 0-1, odsiewa spokojne kawałki
RUN_BPM = (150, 185)     # trening / bieganie


def call(method, url, **kwargs):
    """Żądanie HTTP z ponawianiem po przekroczeniu limitu (429)."""
    for _ in range(5):
        r = requests.request(method, url, timeout=30, **kwargs)
        if r.status_code != 429:
            r.raise_for_status()
            return r.json()
        time.sleep(int(r.headers.get("Retry-After", 5)) + 1)
    raise RuntimeError(f"Limit zapytań wciąż przekroczony: {url}")


def spotify_headers():
    from spotipy.oauth2 import SpotifyOAuth
    auth = SpotifyOAuth(scope="playlist-read-private playlist-read-collaborative "
                              "playlist-modify-private")
    return {"Authorization": f"Bearer {auth.get_access_token(as_dict=False)}"}


def playlist_id(link):
    m = re.search(r"playlist[/:]([A-Za-z0-9]+)", link)
    return m.group(1) if m else link


def get_tracks(pid, headers):
    tracks = {}
    url = f"{SPOTIFY}/playlists/{pid}/items?limit=50"
    while url:
        page = call("GET", url, headers=headers)
        for row in page["items"]:
            t = row.get("item") or row.get("track")
            # pomija pliki lokalne, podcasty i usunięte utwory
            if isinstance(t, dict) and t.get("id") and t.get("type") == "track":
                artists = ", ".join(a["name"] for a in t["artists"])
                tracks[t["id"]] = {"id": t["id"], "artist": artists,
                                   "title": t["name"], "bpm": None, "energy": None}
        url = page.get("next")
    return tracks


def add_features(tracks):
    ids = list(tracks)
    for i in range(0, len(ids), 40):
        found = call("GET", f"{RECCO}/track",
                     params={"ids": ",".join(ids[i:i + 40])})["content"]
        for t in found:
            # href prowadzi do utworu w Spotify, stąd dopasowanie ID
            sid = t["href"].rstrip("/").split("/")[-1]
            if sid not in tracks:
                continue
            try:
                f = call("GET", f"{RECCO}/track/{t['id']}/audio-features")
            except requests.HTTPError:
                continue
            tracks[sid].update(bpm=f.get("tempo"), energy=f.get("energy"))


def classify(t):
    bpm, energy = t["bpm"], t["energy"] or 0
    if not bpm:
        return "brak danych"
    # 75-92 BPM to dwa kroki na uderzenie, czyli to samo co 150-185
    if any(RUN_BPM[0] <= b <= RUN_BPM[1] for b in (bpm, bpm * 2)):
        return "trening"
    if PRE_BPM[0] <= bpm <= PRE_BPM[1] and energy >= PRE_MIN_ENERGY:
        return "przed treningiem"
    return "pominięty"


def create_playlist(name, ids, headers):
    p = call("POST", f"{SPOTIFY}/me/playlists", headers=headers,
             json={"name": name, "public": False})
    for i in range(0, len(ids), 100):
        call("POST", f"{SPOTIFY}/playlists/{p['id']}/items", headers=headers,
             json={"uris": [f"spotify:track:{x}" for x in ids[i:i + 100]]})
    print(f"Utworzono: {name} ({len(ids)} utworów)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("playlist")
    ap.add_argument("--create", action="store_true", help="utwórz playlisty w Spotify")
    args = ap.parse_args()

    headers = spotify_headers()
    tracks = get_tracks(playlist_id(args.playlist), headers)
    add_features(tracks)

    rows = sorted(tracks.values(), key=lambda t: t["bpm"] or 0)
    for t in rows:
        t["group"] = classify(t)
        print(f"{t['bpm'] or 0:6.1f}  {t['group']:<17} {t['artist']} - {t['title']}")

    with open("bpm.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, ["id", "artist", "title", "bpm", "energy", "group"])
        w.writeheader()
        w.writerows(rows)

    for group, name in (("przed treningiem", "Rock: przed treningiem"),
                        ("trening", "Rock: trening")):
        ids = [t["id"] for t in rows if t["group"] == group]
        print(f"{name}: {len(ids)}")
        if args.create and ids:
            create_playlist(name, ids, headers)


if __name__ == "__main__":
    main()
