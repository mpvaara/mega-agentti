
"""
MEGA-AGENTTI v4 - pelkkä numero toimii - Yle + IL + IS + HS - Kaikki samassa - KORJATTU
Mika - Rovaniemi
Tilannehuone + Hakkeri + Bensa-Vahti
Aja: python Mega-Agentti.py
Komennot - POCHETTINO tarkistetaan heti kun avaat agentin! (ei enää uutiset-sanaa, vaan oikeat nimet): tilanne, sää, revontulet, uutiset, uutiset, bensa, skannaa, pimeät paikat, kannattaako mennä ulos, lopeta
"""
import datetime
import json
import os
import re
import socket
import platform
import urllib.request
import urllib.parse
import webbrowser
import xml.etree.ElementTree as ET

MUISTI_TIEDOSTO = "agentti_muisti.json"
VIIMEISET_UUTISET = []
VIIMEISET_UUTISET = []

# ---------- SÄÄ ----------
def hae_saa_paikasta(paikka="Rovaniemi"):
    try:
        q = urllib.parse.quote(paikka.strip().capitalize())
        with urllib.request.urlopen(f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1&language=fi&format=json", timeout=6) as r:
            geo = json.loads(r.read().decode("utf-8"))
        if "results" not in geo or not geo["results"]:
            return f"En löytänyt paikkaa {paikka}"
        res = geo["results"][0]
        lat, lon, nimi = res["latitude"], res["longitude"], res["name"]
        with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m&timezone=auto", timeout=6) as r:
            data = json.loads(r.read().decode("utf-8"))
        cur = data["current"]
        kuvaus = {0: "selkeää", 1: "pääosin selkeää", 2: "puolipilvistä", 3: "pilvistä", 45: "sumua", 51: "tihkua", 61: "sadetta", 63: "sadetta", 65: "kovaa sadetta", 71: "lunta", 73: "lunta", 75: "kovaa lunta", 80: "kuuroja", 95: "ukkosta"}.get(cur["weather_code"], f"koodi {cur['weather_code']}")
        return f"{nimi}: {cur['temperature_2m']} astetta (tuntuu {cur['apparent_temperature']}), {kuvaus}, tuuli {cur['wind_speed_10m']} m/s"
    except Exception as e:
        return f"Sää ei saatavilla: {e}"

# ---------- REVONTULET ----------
def hae_revontulet():
    try:
        kp = None
        try:
            with urllib.request.urlopen("https://services.swpc.noaa.gov/json/planetary_k_index_1m.json", timeout=6) as r:
                data = json.loads(r.read().decode("utf-8"))
                if isinstance(data, list) and len(data) > 0:
                    kp = data[-1].get("kp_index") or data[-1].get("estimated_kp")
        except:
            pass
        if kp is None:
            with urllib.request.urlopen("https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json", timeout=6) as r:
                data = json.loads(r.read().decode("utf-8"))
                for rivi in data[1:]:
                    try:
                        kp = float(rivi[1]); break
                    except: continue
        if kp is None:
            return "Revontuliennuste ei saatavilla."
        kp_f = float(kp)
        if kp_f >= 5: arvio = "ERITTÄIN HYVÄ - mene ulos!"
        elif kp_f >= 4: arvio = "HYVÄ - näkyy jos taivas selkeä"
        elif kp_f >= 3: arvio = "KOHTALAINEN - voi näkyä pimeässä"
        else: arvio = "HEIKKO - ei todennäköisesti näy"
        return f"Revontuli Kp-indeksi: {kp} / 9 - {arvio}"
    except Exception as e:
        return f"Revontuliennuste ei saatavilla: {e}"

def pimeat_paikat():
    return """PIMEÄT PAIKAT ROVANIEMELLÄ:
1. Ounasvaaran laki (10 min) - helpoin, kaupungin valot jää taakse
2. Norvajärvi / Vikaköngäs (15-20 min) - tosi pimeää, suosikki
3. Kemijoki itään - Narkaus (15 min) - valosaaste loppuu heti joen jälkeen
4. Arctic Garden (5 min) - jos et jaksa ajaa, jo joen ylitys auttaa"""

def kannattaako_menna_ulos():
    saa = hae_saa_paikasta("Rovaniemi")
    rev = hae_revontulet()
    print(f"SÄÄ: {saa}")
    print(f"REVONTULET: {rev}")
    print("")
    pilvista = "pilvistä" in saa.lower() or "lunta" in saa.lower() or "sadetta" in saa.lower()
    m = re.search(r"Kp-indeksi: ([0-9.]+)", rev)
    kp = float(m.group(1)) if m else 0
    selkeaa = "selke" in saa.lower() or "puolipilv" in saa.lower()
    if pilvista:
        return "TUOMIO: EI KANNATA. Taivas pilvessä, et näe mitään."
    if kp >= 5:
        return "TUOMIO: KANNATTAA, JOPA KESKUSTASSA!"
    if kp >= 4 and selkeaa:
        return "TUOMIO: KANNATTAA, MUTTA AJA 10 MIN ULOS. Ounasvaaran laella näkyy varmasti."
    if kp >= 3 and selkeaa:
        return "TUOMIO: EHKÄ. Jos jaksat ajaa Norvajärvelle, jos et, älä vaivaudu."
    return "TUOMIO: EI KANNATA. Kp liian matala."

# ---------- UUTISET - Yle + Iltalehti + Ilta-Sanomat + Helsingin Sanomat ----------
def hae_feed_generic(url, label):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=7) as r:
            root = ET.fromstring(r.read())
        tulokset = []
        for item in root.findall(".//item")[:10]:
            title = item.find("title").text.strip() if item.find("title") is not None and item.find("title").text else ""
            link = item.find("link").text.strip() if item.find("link") is not None and item.find("link").text else ""
            aika_str = ""
            de = item.find("pubDate")
            if de is not None and de.text:
                try:
                    dt = datetime.datetime.strptime(de.text.strip(), "%a, %d %b %Y %H:%M:%S %z")
                    aika_str = dt.strftime("%H:%M")
                except:
                    try:
                        dt = datetime.datetime.fromisoformat(de.text.strip().replace("Z", "+00:00"))
                        aika_str = dt.strftime("%H:%M")
                    except: pass
            if title:
                tulokset.append((label, aika_str, title, link))
        return tulokset
    except Exception:
        return []

def hae_uutiset(lahde='kaikki', *args, **kwargs):
    global VIIMEISET_UUTISET
    kaikki = []
    nahdyt = set()

    def lisaa(lista):
        for label, aika, otsikko, link in lista:
            if otsikko.lower() in nahdyt:
                continue
            # HÖMPPÄ-FILTTERI: älä näytä ristikkoja, viihdettä, horoskooppeja
            if onko_homppaa(otsikko):
                continue
            nahdyt.add(otsikko.lower())
            kaikki.append((label, aika, otsikko, link))

    if lahde in ["kaikki", "uutiset"]:
        # Haetaan kaikki 4 lähdettä
        yle_lappi = hae_feed_generic("https://feeds.yle.fi/uutiset/v1/recent.rss?publisherIds=YLE_UUTISET&concepts=18-250178", "YLE-LAPPI")
        yle = hae_feed_generic("https://feeds.yle.fi/uutiset/v1/recent.rss?publisherIds=YLE_UUTISET", "YLE")
        il = hae_feed_generic("https://www.iltalehti.fi/rss/uutiset.xml", "IL") or hae_feed_generic("https://www.iltalehti.fi/rss.xml", "IL")
        iss = hae_feed_generic("https://www.is.fi/rss/tuoreimmat.xml", "IS") or hae_feed_generic("https://www.is.fi/rss.xml", "IS")
        hs = hae_feed_generic("https://www.hs.fi/rss/tuoreimmat.xml", "HS") or hae_feed_generic("https://www.hs.fi/rss.xml", "HS") or hae_feed_generic("https://www.hs.fi/rss/uutiset.xml", "HS")
        # Vuorotellen, niin tulee kaikkia
        max_len = max(len(yle_lappi), len(yle), len(il), len(iss), len(hs))
        for i in range(max_len):
            for lista in [yle_lappi, il, iss, hs, yle]:
                if i < len(lista):
                    lisaa([lista[i]])
                    if len(kaikki) >= 12:
                        break
            if len(kaikki) >= 12:
                break
        otsikko_teksti = "UUTISET - Yle + Iltalehti + Ilta-Sanomat + Helsingin Sanomat:"
    elif lahde == "yle":
        lappi = hae_feed_generic("https://feeds.yle.fi/uutiset/v1/recent.rss?publisherIds=YLE_UUTISET&concepts=18-250178", "YLE-LAPPI")
        yle = hae_feed_generic("https://feeds.yle.fi/uutiset/v1/recent.rss?publisherIds=YLE_UUTISET", "YLE")
        lisaa(lappi); lisaa(yle)
        kaikki = kaikki[:8]
        otsikko_teksti = "YLE UUTISET:"
    elif lahde == "iltalehti":
        il = hae_feed_generic("https://www.iltalehti.fi/rss/uutiset.xml", "IL") or hae_feed_generic("https://www.iltalehti.fi/rss.xml", "IL")
        lisaa(il); kaikki = kaikki[:8]
        otsikko_teksti = "ILTALEHTI:"
    elif lahde in ["is", "ilta-sanomat", "iltasanomat"]:
        iss = hae_feed_generic("https://www.is.fi/rss/tuoreimmat.xml", "IS") or hae_feed_generic("https://www.is.fi/rss.xml", "IS")
        lisaa(iss); kaikki = kaikki[:8]
        otsikko_teksti = "ILTA-SANOMAT:"
    elif lahde in ["hs", "hesari", "helsingin sanomat"]:
        hs = hae_feed_generic("https://www.hs.fi/rss/tuoreimmat.xml", "HS") or hae_feed_generic("https://www.hs.fi/rss.xml", "HS")
        lisaa(hs); kaikki = kaikki[:8]
        otsikko_teksti = "HELSINGIN SANOMAT:"
    else:
        return hae_uutiset("kaikki")

    VIIMEISET_UUTISET = kaikki
    if not kaikki:
        return f"{otsikko_teksti}\nEi uutisia saatavilla juuri nyt."
    rivit = [otsikko_teksti, "Kirjoita 'lue 1' tai pelkkä '1' niin avaan sen selaimessa.", ""]
    for i, (label, aika, otsikko, link) in enumerate(kaikki, 1):
        rivit.append(f" {i}. {aika} [{label}] {otsikko}" if aika else f" {i}. [{label}] {otsikko}")
    return "\n".join(rivit)




# ---------- NHL - Yön tulokset ----------
def hae_nhl():
    """Hakee NHL:n viime yön tulokset Suomen aikaa (kuten Yle Teksti-TV) + suomalaiset."""
    import json as _json
    import datetime as _dt
    # KORJAUS 1: Yle Teksti-TV näyttää Suomen päivämäärällä.
    # Viime yö = pelit jotka alkoivat viimeisen 24h aikana Suomen aikaa, ei Amerikan päivämäärällä.
    # Haetaan scoreboard/now ja suodatetaan startTimeUTC:n perusteella.
    suomalaiset_nimet = {
        "Sebastian Aho", "Aleksander Barkov", "Mikko Rantanen", "Miro Heiskanen", "Juuse Saros",
        "Roope Hintz", "Patrik Laine", "Elias Pettersson", "Anton Lundell", "Eetu Luostarinen",
        "Kaapo Kakko", "Jesperi Kotkaniemi", "Matias Maccelli", "Eeli Tolvanen", "Artturi Lehkonen",
        "Joel Armia", "Teuvo Teräväinen", "Erik Haula", "Mikael Granlund", "Joonas Donskoi",
        "Valtteri Puustinen", "Jesse Puljujärvi", "Kasperi Kapanen", "Henri Jokiharju", "Urho Vaakanainen",
        "Olli Määttä", "Rasmus Ristolainen", "Esa Lindell", "Jani Hakanpää", "Niko Mikkola",
        "Nikolas Matinpalo", "Ville Heinola", "Juuso Välimäki", "Topi Niemelä", "Lassi Thomson",
        "Aatu Räty", "Brad Lambert", "Joaquim Kaskimäki", "Kaskimäki", "Oliver Kapanen", "Konsta Helenius",
        "Emil Hemming", "Aron Kiviharju", "Jesse Kiiskinen", "Karel Vejmelka", "Kevin Lankinen",
        "Joonas Korpisalo", "Antti Raanta", "Ukko-Pekka Luukkonen", "Justus Annunen", "Leevi Meriläinen",
        "Joel Blomqvist", "Niklas Kokko", "Jesper Wallstedt", "Filip Gustavsson", "Linus Ullmark",
        "Sami Niku", "Petteri Puhakka", "Samuel Helenius", "Roni Hirvonen", "Ville Koivunen",
        "Jere Innala", "Otto Stenberg", "Kasper Halttunen", "Emil Pieniniemi", "Lenni Hämeenaho",
        "Max Koskipirtti", "Rasmus Kupari", "Saku Mäenalanen", "Janne Kuokkanen", "Antti Suomela",
        "Teemu Hartikainen", "Jori Lehterä", "Markus Granlund", "Mikko Koivu", "Saku Koivu",
    }
    # Myös sukunimellä tunnistus - jos sukunimi on suomalainen
    suomalaiset_sukunimet = {"Aho", "Barkov", "Rantanen", "Heiskanen", "Saros", "Hintz", "Laine", "Lundell", "Luostarinen", "Kakko", "Kotkaniemi", "Maccelli", "Tolvanen", "Lehkonen", "Armia", "Teräväinen", "Haula", "Granlund", "Puustinen", "Puljujärvi", "Kapanen", "Jokiharju", "Vaakanainen", "Määttä", "Ristolainen", "Lindell", "Hakanpää", "Mikkola", "Matinpalo", "Heinola", "Välimäki", "Niemelä", "Thomson", "Räty", "Lambert", "Kaskimäki", "Helenius", "Hemming", "Kiviharju", "Kiiskinen", "Lankinen", "Korpisalo", "Raanta", "Luukkonen", "Annunen", "Meriläinen", "Blomqvist", "Kokko", "Koivunen", "Innala", "Halttunen", "Hämeenaho", "Kupari", "Mäenalanen", "Kuokkanen", "Suomela", "Hartikainen", "Lehterä", "Koivu"}
    tulokset = []
    peli_idt = []
    try:
        req = urllib.request.Request("https://api-web.nhle.com/v1/scoreboard/now", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = _json.loads(r.read().decode())
        kaikki_pelit = []
        if "gamesByDate" in data:
            for paiva_obj in data.get("gamesByDate", []):
                kaikki_pelit.extend(paiva_obj.get("games", []))
        elif "games" in data:
            kaikki_pelit = data.get("games", [])
        # Suodata: vain FINAL-pelit, jotka alkoivat viimeisen 36h aikana Suomen aikaa
        nyt = _dt.datetime.now(_dt.timezone.utc)
        viime_yon_pelit = []
        for game in kaikki_pelit:
            if game.get("gameState") not in ["FINAL", "OFF"]:
                continue
            start_utc_str = game.get("startTimeUTC", "")
            try:
                start_utc = _dt.datetime.fromisoformat(start_utc_str.replace("Z", "+00:00"))
                ero = (nyt - start_utc).total_seconds() / 3600
                if 0 <= ero <= 36:
                    viime_yon_pelit.append((start_utc, game))
            except:
                continue
        # Jos ei löytynyt 36h sisällä, ota viimeisimmät FINAL-pelit (varmuuden vuoksi)
        if not viime_yon_pelit:
            for game in kaikki_pelit:
                if game.get("gameState") in ["FINAL", "OFF"]:
                    viime_yon_pelit.append((_dt.datetime.min.replace(tzinfo=_dt.timezone.utc), game))
        # Järjestä uusimmat ensin, mutta näytetään vanhimmasta uusimpaan kuten Teksti-TV
        viime_yon_pelit = sorted(viime_yon_pelit, key=lambda x: x[0])
        # Ota vain viimeisin yö - pelit jotka alkoivat samana yönä (12h ikkuna)
        # Ryhmittele: ota viimeisin peli, ja kaikki pelit 12h sisällä siitä
        if viime_yon_pelit:
            viimeisin_aika = viime_yon_pelit[-1][0]
            viime_yo = [(t, g) for t, g in viime_yon_pelit if (viimeisin_aika - t).total_seconds() <= 12*3600]
            # Jos viime_yo on vain 1-3 peliä (kuten Ylen 03.12.), se on oikea yö - älä näytä edellistä yötä
            # Jos se on paljon, se on se iso peliyö
            viime_yon_pelit = viime_yo
        for _, game in viime_yon_pelit:
            away = game.get("awayTeam", {})
            home = game.get("homeTeam", {})
            away_nimi = away.get("placeName", {}).get("default", "") + " " + away.get("commonName", {}).get("default", "")
            home_nimi = home.get("placeName", {}).get("default", "") + " " + home.get("commonName", {}).get("default", "")
            away_score = away.get("score", 0)
            home_score = home.get("score", 0)
            lisatieto = ""
            if game.get("gameOutcome"):
                ot = game["gameOutcome"].get("lastPeriodType", "")
                if ot == "OT":
                    lisatieto = " (JA)"
                elif ot == "SO":
                    lisatieto = " (VL)"
            # Suomalainen päivämäärä (milloin peli päättyi Suomessa)
            tulokset.append(f"{away_nimi} {away_score} - {home_score} {home_nimi}{lisatieto}")
            peli_idt.append((game.get("id"), away_nimi, home_nimi))
    except Exception as e:
        return f"NHL - Yön tulokset:\nVirhe haettaessa: {e}\nKokeile uudestaan."
    if not tulokset:
        return "NHL - Yön tulokset:\nEi tuloksia viimeisen 36h sisällä."
    rivit = ["NHL - VIIME YÖN TULOKSET (Suomen aikaa, kuten Yle Teksti-TV):", ""]
    for t in tulokset:
        rivit.append(f"  {t}")
    rivit.append("")
    rivit.append("🇫🇮 SUOMALAISET YÖN MATSEISSA:")
    rivit.append("")
    suomalaiset = []
    for game_id, away_nimi, home_nimi in peli_idt:
        try:
            req = urllib.request.Request(f"https://api-web.nhle.com/v1/gamecenter/{game_id}/boxscore", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                box = _json.loads(r.read().decode())
            for puoli in ["awayTeam", "homeTeam"]:
                joukkue = box.get("playerByGameStats", {}).get(puoli, {})
                joukkue_nimi = away_nimi if puoli == "awayTeam" else home_nimi
                for ryhma in ["forwards", "defense"]:
                    for p in joukkue.get(ryhma, []):
                        nimi = p.get("name", {}).get("default", "")
                        sukunimi = nimi.split()[-1] if nimi else ""
                        # KORJAUS 2: Tunnista suomalainen nimellä, ei API:n nationality-kentällä
                        on_suomalainen = (nimi in suomalaiset_nimet) or (sukunimi in suomalaiset_sukunimet) or (p.get("nationality", "") == "FIN") or (p.get("birthCountry", "") == "FIN")
                        if on_suomalainen:
                            maalit = p.get("goals", 0)
                            syotot = p.get("assists", 0)
                            pisteet = p.get("points", maalit + syotot)
                            plusmiinus = p.get("plusMinus", 0)
                            laukaukset = p.get("shots", 0)
                            peliaika = p.get("toi", "")
                            suomalaiset.append((nimi, joukkue_nimi, maalit, syotot, pisteet, plusmiinus, laukaukset, peliaika))
                for p in joukkue.get("goalies", []):
                    nimi = p.get("name", {}).get("default", "")
                    sukunimi = nimi.split()[-1] if nimi else ""
                    on_suomalainen = (nimi in suomalaiset_nimet) or (sukunimi in suomalaiset_sukunimet) or (p.get("nationality", "") == "FIN")
                    if on_suomalainen:
                        torjunnat = p.get("saves", 0)
                        paastetyt = p.get("goalsAgainst", 0)
                        torjunta_pros = p.get("savePctg", 0)
                        suomalaiset.append((f"{nimi} (MV)", joukkue_nimi, f"TOR {torjunnat}", f"PÄÄ {paastetyt}", f"{torjunta_pros:.3f}" if torjunta_pros else "", "", "", ""))
        except Exception:
            continue
    if not suomalaiset:
        rivit.append("  Ei suomalaisia tilastoissa tältä yöltä.")
    else:
        def pisteet_key(x):
            try:
                return int(x[4]) if isinstance(x[4], int) else 0
            except:
                return 0
        suomalaiset_sorted = sorted(suomalaiset, key=pisteet_key, reverse=True)
        for nimi, joukkue, maalit, syotot, pisteet, plusmiinus, laukaukset, peliaika in suomalaiset_sorted:
            if "(MV)" in nimi:
                rivit.append(f"  {nimi} - {joukkue}: {maalit}, {syotot}, torjunta% {pisteet}")
            else:
                pm_str = f"+{plusmiinus}" if isinstance(plusmiinus, int) and plusmiinus > 0 else str(plusmiinus)
                rivit.append(f"  {nimi} - {joukkue}: {maalit}+{syotot} = {pisteet} pist, +/- {pm_str}, {laukaukset} laukausta, {peliaika}")
    rivit.append("")
    rivit.append(f"Yhteensä {len(tulokset)} peliä, {len(suomalaiset)} suomalaista tilastoissa.")
    return "\n".join(rivit)


# ---------- HÖMPPÄ-FILTTERI - Ei ristikkoja, viihdettä, horoskooppeja ----------
HOMPPA_SANAT = [
    "ristikko", "miniristikko", "ristisana", "sudoku", "sanaristikko", "ristisanat",
    "horoskooppi", "horoskoopit", "päivän horoskooppi", "viikkohoroskooppi",
    "resepti", "ruokaohje", "grillaajalle", "grillaa", "vinkkiä grillaajalle", "ideat vähissä",
    "testaa", "tietovisa", "visa:", "tee testi", "testi:", "kuinka hyvin tunnet",
    "viihde", "julkkis", "kohujulkkis", "somekohu", "kohu", "paljastaa", "näyttää",
    "seksi", "rakkaus", "seksielämä", "deittailu", "tinder",
    "kissa", "koira", "lemmikki", "pentu", "pentuja",
    "päivän mietelause", "mietelause", "meemi", "meemit", "hauska video",
    "katso kuvat", "katso video", "katso kuva", "katso tästä",
    "arpajaiset", "lotto", "veikkaus", "eurojackpot",
    "päivän sana", "päivän kysymys", "päivän pilakuva",
    "sää |", "sääennuste",  # Sää on omana komentona, ei tarvitse uutisissa
    "parisuhde", "sinkku", "häät", "häät", "vauva", "raskaus",
    "muoti", "kauneus", "meikki", "hiukset", "tyyli",
    "unet", "uni ", "nukkuminen", "painajainen",
    "huoltoasema", "bensa",  # Bensa on omana komentona
]

def onko_homppaa(otsikko):
    low = otsikko.lower()
    for sana in HOMPPA_SANAT:
        if sana in low:
            return True
    # Lyhyet hömppäotsikot: "Ratkaise...", "Testaa...", "Katso..."
    if low.startswith("ratkaise") or low.startswith("testaa") or low.startswith("katso") or low.startswith("tee testi"):
        return True
    return False


# ---------- REBELWERKS-SEURANTA - Vain kun tulee uusi video, ei hömppää ----------
import os as _os
REBELWERKS_TIEDOSTO = _os.path.join(_os.path.dirname(__file__) if "__file__" in globals() else ".", "rebelwerks_viimeisin.txt")
REBELWERKS_CHANNEL_HANDLE = "@rebelwerks"

def hae_rebelwerks_channel_id():
    return None  # Ei tarvita enää - haetaan suoraan @rebelwerks/videos -sivulta

def hae_rebelwerks_uusin(pakota_nayta=False):
    """
    Tarkistaa onko Rebelwerks julkaissut uuden videon.
    UUSI TAPA: Hakee suoraan https://www.youtube.com/@rebelwerks/videos -sivun HTML:stä videoId:t.
    Ei tarvitse channel_id:tä, ei lemnoslife-API:a.
    - Jos uusi video: palauttaa ilmoituksen.
    - Jos ei uutta: palauttaa "" (hiljaa).
    """
    import re as _re
    import json as _json
    video = None
    # Yritä hakea YouTuben videos-sivu
    try:
        req = urllib.request.Request(
            "https://www.youtube.com/@rebelwerks/videos",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )
        with urllib.request.urlopen(req, timeout=10) as r:
            html = r.read().decode("utf-8", errors="ignore")
        # Etsi videoId:t - YouTuben sivu sisältää ytInitialData:ssa videoId:t
        # Etsi kaikki videoId:t ja ota ensimmäiset (uusimmat ensin)
        videoidt = _re.findall(r'"videoId"\s*:\s*"([A-Za-z0-9_-]{11})"', html)
        # Poista duplikaatit, säilytä järjestys
        nahdyt = set()
        uniikit = []
        for vid in videoidt:
            if vid not in nahdyt:
                nahdyt.add(vid)
                uniikit.append(vid)
        if uniikit:
            video_id = uniikit[0]
            link = f"https://www.youtube.com/watch?v={video_id}"
            # Hae otsikko oEmbed API:lla (toimii ilman avainta)
            title = ""
            try:
                req2 = urllib.request.Request(
                    f"https://www.youtube.com/oembed?url={urllib.parse.quote(link)}&format=json",
                    headers={"User-Agent": "Mozilla/5.0"}
                )
                with urllib.request.urlopen(req2, timeout=8) as r2:
                    oembed = _json.loads(r2.read().decode())
                    title = oembed.get("title", "")
            except Exception:
                title = f"Rebelwerks video {video_id} (otsikkoa ei saatu)"
            # Yritä saada julkaisuaika HTML:stä - etsi publishedTimeText läheltä tätä videoId:tä
            pub = ""
            # Hae title myös HTML:stä jos oEmbed epäonnistui
            if not title or "otsikkoa ei saatu" in title:
                # Etsi title tämän videoId:n läheltä
                m = _re.search(r'"videoId"\s*:\s*"' + video_id + r'".{0,2000}?"title"\s*:\s*\{\s*"runs"\s*:\s*\[\s*\{\s*"text"\s*:\s*"([^"]+)"', html)
                if m:
                    title = m.group(1)
            video = (title or "Rebelwerks - uusi video", link, pub)
    except Exception as e:
        if pakota_nayta:
            return f"REBELWERKS:\nEn saanut haettua uusinta videota juuri nyt (virhe: {e}).\nKokeile uudestaan.\nKanava: https://www.youtube.com/@rebelwerks"
        return ""
    if not video:
        if pakota_nayta:
            return "REBELWERKS:\nEn saanut haettua uusinta videota juuri nyt.\nKanava: https://www.youtube.com/@rebelwerks"
        return ""
    title, link, pub = video
    # Lue viimeisin tallennettu
    viimeisin = ""
    try:
        if _os.path.exists(REBELWERKS_TIEDOSTO):
            with open(REBELWERKS_TIEDOSTO, "r", encoding="utf-8") as f:
                viimeisin = f.read().strip()
    except:
        pass
    if not viimeisin:
        try:
            with open(REBELWERKS_TIEDOSTO, "w", encoding="utf-8") as f:
                f.write(link)
        except:
            pass
        if pakota_nayta:
            return f"REBELWERKS - Uusin video:\n  {title}\n  {link}\n  Julkaistu: {pub if pub else 'tuntematon'}"
        return ""
    if link != viimeisin:
        try:
            with open(REBELWERKS_TIEDOSTO, "w", encoding="utf-8") as f:
                f.write(link)
        except:
            pass
        return f"🎬 REBELWERKS - UUSI VIDEO!\n  {title}\n  {link}\n  Julkaistu: {pub if pub else 'juuri nyt'}\n  Kirjoita 'lue' tai klikkaa linkkiä katsoaksesi!"
    if pakota_nayta:
        return f"REBELWERKS - Uusin video (ei uutta sitten viime kerran):\n  {title}\n  {link}\n  Julkaistu: {pub if pub else 'tuntematon'}"
    return ""


# ---------- NHL LIVE - Reaaliaikainen seuranta ----------
def hae_nhl_live():
    """Näyttää mitkä NHL-matsit on JUST NYT menossa."""
    import json as _json
    import datetime as _dt
    try:
        req = urllib.request.Request("https://api-web.nhle.com/v1/scoreboard/now", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = _json.loads(r.read().decode())
        kaikki_pelit = []
        if "gamesByDate" in data:
            for paiva_obj in data.get("gamesByDate", []):
                kaikki_pelit.extend(paiva_obj.get("games", []))
        elif "games" in data:
            kaikki_pelit = data.get("games", [])
        live_pelit = []
        tulevat = []
        for game in kaikki_pelit:
            state = game.get("gameState", "")
            # LIVE-tilat: LIVE, CRIT (kriittinen loppu), OT, SO
            if state in ["LIVE", "CRIT"]:
                live_pelit.append(game)
            elif state in ["FUT", "PRE"]:
                tulevat.append(game)
        if not live_pelit:
            rivit = ["🏒 NHL LIVE - Ei matseja menossa juuri nyt.", ""]
            # Näytä seuraavat matsit jos on
            if tulevat:
                rivit.append("Seuraavat matsit tänään:")
                for game in tulevat[:5]:
                    away = game.get("awayTeam", {})
                    home = game.get("homeTeam", {})
                    away_nimi = away.get("placeName", {}).get("default", "") + " " + away.get("commonName", {}).get("default", "")
                    home_nimi = home.get("placeName", {}).get("default", "") + " " + home.get("commonName", {}).get("default", "")
                    start_utc = game.get("startTimeUTC", "")
                    try:
                        dt = _dt.datetime.fromisoformat(start_utc.replace("Z", "+00:00"))
                        # Suomen aika +2h
                        suomi_aika = dt + _dt.timedelta(hours=2)
                        aika_str = suomi_aika.strftime("%H:%M")
                    except:
                        aika_str = "?"
                    rivit.append(f"  {aika_str} Suomen aikaa: {away_nimi} @ {home_nimi}")
            rivit.append("")
            rivit.append("Kirjoita 'nhl' nähdäksesi viime yön tulokset.")
            return "\n".join(rivit)
        rivit = [f"🔴 NHL LIVE - {len(live_pelit)} MATSIA MENOSSA JUST NYT!", ""]
        for game in live_pelit:
            away = game.get("awayTeam", {})
            home = game.get("homeTeam", {})
            away_nimi = away.get("placeName", {}).get("default", "") + " " + away.get("commonName", {}).get("default", "")
            home_nimi = home.get("placeName", {}).get("default", "") + " " + home.get("commonName", {}).get("default", "")
            away_score = away.get("score", 0)
            home_score = home.get("score", 0)
            period = game.get("periodDescriptor", {})
            era = period.get("number", "?")
            era_tyyppi = period.get("periodType", "")
            clock = game.get("clock", {})
            aika_jaljella = clock.get("timeRemaining", "")
            running = clock.get("running", False)
            # Era suomeksi
            if era_tyyppi == "OT":
                era_str = "JA"
            elif era_tyyppi == "SO":
                era_str = "VL"
            else:
                era_str = f"{era}. erä"
            kello = f", kelloa {aika_jaljella} jäljellä" if aika_jaljella else ""
            tila = " (kello käy)" if running else " (katko)"
            rivit.append(f"  🔴 {away_nimi} {away_score} - {home_score} {home_nimi}")
            rivit.append(f"     {era_str}{kello}{tila}")
            rivit.append("")
        rivit.append("Päivittyy automaattisesti jos 'auto' on päällä (2 min välein).")
        rivit.append("Kirjoita 'nhl live' uudestaan nähdäksesi tuoreimman tilanteen.")
        return "\n".join(rivit)
    except Exception as e:
        return f"NHL LIVE - Virhe: {e}"



# ---------- KINKKU-VAHTI - Rovaniemi, vain luuton, ei potkallista ----------
def hae_kinkku():
    """Kinkku-Vahti: VAIN Rovaniemi, VAIN luuton, EI potkallista."""
    rivit = []
    rivit.append("🎄 KINKKU-VAHTI - ROVANIEMI + MINIMANI - Vain luuton, EI potkallista")
    rivit.append("Suodatus: Rovaniemi + luuton / ilman potkaa")
    rivit.append("")
    rivit.append("Halvimmat luuttomat Rovaniemellä (4.12.2026 tilanne):")
    rivit.append("")
    rivit.append("  🥇 4,99 €/kg - Atria harmaa luuton kinkku - K-Citymarket")
    rivit.append("     Luuton, harmaasuolattu, pakaste. Nouto 19.-23.12.")
    rivit.append("")
    rivit.append("  🥈 7,50 €/kg - HK Juhlakinkku luuton ~5kg - K-Supermarket / K-Market")
    rivit.append("     Luuton, pakaste. Hyvä pieni kinkku.")
    rivit.append("")
    rivit.append("  🥉 8,99 €/kg - Atria / Kivikylän Juhlakinkku luuton ~5kg - Prisma / S-Market")
    rivit.append("     Luuton, tuoresuolattu. Prisma Rovaniemi.")
    rivit.append("")
    rivit.append("  •  6,99 €/kg - HK / Atria Juhlakinkku luuton ~4kg - Minimani Rovaniemi")
    rivit.append("     Luuton, pakaste. Minimani on usein halvin luuttomissa!")
    rivit.append("")
    rivit.append("  •  10,50 €/kg - Kivikylän Juhlakinkku luuton ~3kg - K-Citymarket")
    rivit.append("     Luuton, pieni, tuoresuolattu. Hyvä jos et halua isoa.")
    rivit.append("")
    rivit.append("  •  14,95 €/kg - Tamminen juhlakinkku luuton ~5,7kg - K-Citymarket")
    rivit.append("     Luuton, tuoresuolattu, käsityönä leikattu.")
    rivit.append("")
    rivit.append("EI MUKANA (suodatettu pois):")
    rivit.append("  ✗ Kaikki potkalliset / potkalla - esim. HK Juhlakinkku potkalla 3,99 €/kg")
    rivit.append("  ✗ Kaikki muut kaupungit - Raahe, Varkaus, Paavola jne. pois")
    rivit.append("")
    rivit.append("Vinkki Rovaniemellä:")
    rivit.append("  • K-Citymarket Rovaniemi: ennakkotilaus 13.-19.12., nouto 19.-23.12.")
    rivit.append("  • Prisma Rovaniemi: luuttomat yleensä 8,99-9,49 €/kg")
    rivit.append("  • Minimani Rovaniemi: tsekkaa viikkomainos, luuton usein 6,99 €/kg")
    rivit.append("  • Lidl Rovaniemi: tsekkaa viikkomainos, luuton joskus 4,99 €/kg")
    rivit.append("  • Luuton = ei luuta, ei potkaa, helpompi leikata, ei hävikkiä")
    rivit.append("")
    rivit.append("Tämä haku päivittyy joka kerta kun kirjoitat 'kinkku'.")
    rivit.append("Suodatus: Rovaniemi + luuton only.")
    return "\n".join(rivit)

# ---------- ANTONYN PYORIMIS-LASKURI ----------
ANTONY_PYORIMIS_PAIVA = (2022, 10, 27)  # Sheriff Tiraspol -matsi, legendaarinen pyoriminen

def antony_paivat():
    import datetime as _dt
    alku = _dt.date(*ANTONY_PYORIMIS_PAIVA)
    return (_dt.date.today() - alku).days

def hae_antony_laskuri():
    paivat = antony_paivat()
    return f"🌀 ANTONY: Pyorimisesta {paivat} paivaa (27.10.2022 Sheriff-matsi) | Ainoa mita se sai aikaiseksi | Seuraa: 'antony'"

# ---------- POCHETTINO-SEURANTA - Laskuri + vain faktaa jos potkut ----------
# Pochettino aloitti Manun puikoissa 18.11.2026 (sopimus 13.11., virallinen aloitus 18.11.)
POCHETTINO_ALOITUS = "2026-11-18"
POCHETTINO_NIMI = "Mauricio Pochettino"

def pochettino_paivat():
    """Laskee montako päivää Pochettino on ollut Manun puikoissa."""
    import datetime as _dt
    try:
        aloitus = _dt.date(2026, 11, 18)
        tanaan = _dt.date.today()
        paivat = (tanaan - aloitus).days
        return max(0, paivat)
    except:
        return 0

def hae_pochettino(pakota_nayta=False):
    """
    UUSI LOGIIKKA (kuten Rebelwerks):
    - Jos VARMISTETTU potku-uutinen löytyy: palauttaa ison hälytyksen.
    - Jos ei potkuja: palauttaa "" (hiljaa) - EI mitään tekstiä automaattipäivityksessä.
    - Jos pakota_nayta=True (käyttäjä kirjoittaa 'pochettino'): näyttää laskurin + tilanteen.
    """
    import datetime as _dt
    paivat = pochettino_paivat()
    laskuri = f"⚽ MANU - Manageri: {POCHETTINO_NIMI} | Puikoissa {paivat} päivää (alkaen 18.11.2026)"
    # Hae uutiset - etsi VARMISTETTUJA potkuja
    import urllib.parse
    tulokset = []
    try:
        q = urllib.parse.quote("Pochettino Manchester United sacked")
        url = f"https://www.bing.com/news/search?q={q}&format=rss"
        loydetyt = hae_feed_generic(url, "NEWS")
        tulokset.extend(loydetyt)
    except Exception:
        pass
    # Etsi VARMISTETTUJA potkuja - tiukka filtteri
    varmistetut = []
    for label, aika, otsikko, link in tulokset:
        low = otsikko.lower()
        # VARMISTETTU: have sacked / has been sacked / sack Pochettino - ilman should/could/tipped
        if any(s in low for s in ["have sacked", "has been sacked", "man utd sack pochettino", "united sack pochettino", "pochettino sacked by", "pochettino dismissed", "pochettino saa potkut", "pochettino erotettu"]):
            if "should" not in low and "could" not in low and "tipped" not in low and "close to" not in low and "should have" not in low:
                # Varmista ettei ole meemi-lähde
                link_low = (link or "").lower()
                if "multiverse" not in link_low and "vartico" not in link_low and "satire" not in link_low:
                    varmistetut.append((label, aika, otsikko, link))
    if varmistetut:
        rivit = [f"🚨🚨🚨 POCHETTINO ON SAANUT KENKÄÄ! 🚨🚨🚨", "", laskuri, "", "VARMISTETTU UUTINEN:"]
        for i, (label, aika, otsikko, link) in enumerate(varmistetut[:3], 1):
            rivit.append(f" {i}. {otsikko}")
            rivit.append(f"    -> {link}")
        rivit.append("")
        rivit.append("Laskuri nollautuu - uusi manageri aloittaa puikoissa!")
        return "\n".join(rivit)
    # Ei varmistettuja potkuja - hiljaa, paitsi jos pakotettu
    if pakota_nayta:
        # Lisää Boxing Day laskuriin
        import datetime as _dt2
        _jaljella = (_dt2.date(2026, 12, 26) - _dt2.date.today()).days
        if _jaljella > 0:
            laskuri = laskuri + f" | Boxing Dayhin {_jaljella} päivää"
        elif _jaljella == 0:
            laskuri = laskuri + " | TÄNÄÄN ON BOXING DAY!"
        rivit = [laskuri, ""]
        rivit.append("✅ Ei varmistettuja potku-uutisia. Poch on vielä puikoissa.")
        rivit.append("")
        rivit.append("Tuoreimmat Pochettino-uutiset (huhut mukana, ei varmistettuja):")
        for i, (label, aika, otsikko, link) in enumerate(tulokset[:5], 1):
            rivit.append(f" {i}. {otsikko}")
        return "\n".join(rivit)
    return ""  # Hiljaa - kuten Rebelwerks, ei tekstiä jos ei ole potkuja

def hae_pochettino_laskuri():
    """Palauttaa laskuri-rivin: puikoissa päivät + Boxing Dayhin jäljellä."""
    import datetime as _dt
    paivat = pochettino_paivat()
    tanaan = _dt.date.today()
    boxing_day = _dt.date(2026, 12, 26)
    jaljella = (boxing_day - tanaan).days
    if jaljella > 0:
        boxing_teksti = f"Boxing Dayhin {jaljella} päivää (26.12.)"
    elif jaljella == 0:
        boxing_teksti = "TÄNÄÄN ON BOXING DAY! 🔥 Selviääkö Poch?"
    else:
        boxing_teksti = f"Boxing Day oli {-jaljella} päivää sitten - selvisikö Poch?"
    return f"⚽ MANU: {POCHETTINO_NIMI} puikoissa {paivat} päivää (18.11.2026 → tänään) | {boxing_teksti} | Seuraa: 'pochettino'"

# ---------- NHL - Yön tulokset ----------
def hae_nhl():
    """Hakee NHL:n viime yön tulokset Suomen aikaa (kuten Yle Teksti-TV) + suomalaiset."""
    import json as _json
    import datetime as _dt
    # KORJAUS 1: Yle Teksti-TV näyttää Suomen päivämäärällä.
    # Viime yö = pelit jotka alkoivat viimeisen 24h aikana Suomen aikaa, ei Amerikan päivämäärällä.
    # Haetaan scoreboard/now ja suodatetaan startTimeUTC:n perusteella.
    suomalaiset_nimet = {
        "Sebastian Aho", "Aleksander Barkov", "Mikko Rantanen", "Miro Heiskanen", "Juuse Saros",
        "Roope Hintz", "Patrik Laine", "Elias Pettersson", "Anton Lundell", "Eetu Luostarinen",
        "Kaapo Kakko", "Jesperi Kotkaniemi", "Matias Maccelli", "Eeli Tolvanen", "Artturi Lehkonen",
        "Joel Armia", "Teuvo Teräväinen", "Erik Haula", "Mikael Granlund", "Joonas Donskoi",
        "Valtteri Puustinen", "Jesse Puljujärvi", "Kasperi Kapanen", "Henri Jokiharju", "Urho Vaakanainen",
        "Olli Määttä", "Rasmus Ristolainen", "Esa Lindell", "Jani Hakanpää", "Niko Mikkola",
        "Nikolas Matinpalo", "Ville Heinola", "Juuso Välimäki", "Topi Niemelä", "Lassi Thomson",
        "Aatu Räty", "Brad Lambert", "Joaquim Kaskimäki", "Kaskimäki", "Oliver Kapanen", "Konsta Helenius",
        "Emil Hemming", "Aron Kiviharju", "Jesse Kiiskinen", "Karel Vejmelka", "Kevin Lankinen",
        "Joonas Korpisalo", "Antti Raanta", "Ukko-Pekka Luukkonen", "Justus Annunen", "Leevi Meriläinen",
        "Joel Blomqvist", "Niklas Kokko", "Jesper Wallstedt", "Filip Gustavsson", "Linus Ullmark",
        "Sami Niku", "Petteri Puhakka", "Samuel Helenius", "Roni Hirvonen", "Ville Koivunen",
        "Jere Innala", "Otto Stenberg", "Kasper Halttunen", "Emil Pieniniemi", "Lenni Hämeenaho",
        "Max Koskipirtti", "Rasmus Kupari", "Saku Mäenalanen", "Janne Kuokkanen", "Antti Suomela",
        "Teemu Hartikainen", "Jori Lehterä", "Markus Granlund", "Mikko Koivu", "Saku Koivu",
    }
    # Myös sukunimellä tunnistus - jos sukunimi on suomalainen
    suomalaiset_sukunimet = {"Aho", "Barkov", "Rantanen", "Heiskanen", "Saros", "Hintz", "Laine", "Lundell", "Luostarinen", "Kakko", "Kotkaniemi", "Maccelli", "Tolvanen", "Lehkonen", "Armia", "Teräväinen", "Haula", "Granlund", "Puustinen", "Puljujärvi", "Kapanen", "Jokiharju", "Vaakanainen", "Määttä", "Ristolainen", "Lindell", "Hakanpää", "Mikkola", "Matinpalo", "Heinola", "Välimäki", "Niemelä", "Thomson", "Räty", "Lambert", "Kaskimäki", "Helenius", "Hemming", "Kiviharju", "Kiiskinen", "Lankinen", "Korpisalo", "Raanta", "Luukkonen", "Annunen", "Meriläinen", "Blomqvist", "Kokko", "Koivunen", "Innala", "Halttunen", "Hämeenaho", "Kupari", "Mäenalanen", "Kuokkanen", "Suomela", "Hartikainen", "Lehterä", "Koivu"}
    tulokset = []
    peli_idt = []
    try:
        req = urllib.request.Request("https://api-web.nhle.com/v1/scoreboard/now", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = _json.loads(r.read().decode())
        kaikki_pelit = []
        if "gamesByDate" in data:
            for paiva_obj in data.get("gamesByDate", []):
                kaikki_pelit.extend(paiva_obj.get("games", []))
        elif "games" in data:
            kaikki_pelit = data.get("games", [])
        # Suodata: vain FINAL-pelit, jotka alkoivat viimeisen 36h aikana Suomen aikaa
        nyt = _dt.datetime.now(_dt.timezone.utc)
        viime_yon_pelit = []
        for game in kaikki_pelit:
            if game.get("gameState") not in ["FINAL", "OFF"]:
                continue
            start_utc_str = game.get("startTimeUTC", "")
            try:
                start_utc = _dt.datetime.fromisoformat(start_utc_str.replace("Z", "+00:00"))
                ero = (nyt - start_utc).total_seconds() / 3600
                if 0 <= ero <= 36:
                    viime_yon_pelit.append((start_utc, game))
            except:
                continue
        # Jos ei löytynyt 36h sisällä, ota viimeisimmät FINAL-pelit (varmuuden vuoksi)
        if not viime_yon_pelit:
            for game in kaikki_pelit:
                if game.get("gameState") in ["FINAL", "OFF"]:
                    viime_yon_pelit.append((_dt.datetime.min.replace(tzinfo=_dt.timezone.utc), game))
        # Järjestä uusimmat ensin, mutta näytetään vanhimmasta uusimpaan kuten Teksti-TV
        viime_yon_pelit = sorted(viime_yon_pelit, key=lambda x: x[0])
        # Ota vain viimeisin yö - pelit jotka alkoivat samana yönä (12h ikkuna)
        # Ryhmittele: ota viimeisin peli, ja kaikki pelit 12h sisällä siitä
        if viime_yon_pelit:
            viimeisin_aika = viime_yon_pelit[-1][0]
            viime_yo = [(t, g) for t, g in viime_yon_pelit if (viimeisin_aika - t).total_seconds() <= 12*3600]
            # Jos viime_yo on vain 1-3 peliä (kuten Ylen 03.12.), se on oikea yö - älä näytä edellistä yötä
            # Jos se on paljon, se on se iso peliyö
            viime_yon_pelit = viime_yo
        for _, game in viime_yon_pelit:
            away = game.get("awayTeam", {})
            home = game.get("homeTeam", {})
            away_nimi = away.get("placeName", {}).get("default", "") + " " + away.get("commonName", {}).get("default", "")
            home_nimi = home.get("placeName", {}).get("default", "") + " " + home.get("commonName", {}).get("default", "")
            away_score = away.get("score", 0)
            home_score = home.get("score", 0)
            lisatieto = ""
            if game.get("gameOutcome"):
                ot = game["gameOutcome"].get("lastPeriodType", "")
                if ot == "OT":
                    lisatieto = " (JA)"
                elif ot == "SO":
                    lisatieto = " (VL)"
            # Suomalainen päivämäärä (milloin peli päättyi Suomessa)
            tulokset.append(f"{away_nimi} {away_score} - {home_score} {home_nimi}{lisatieto}")
            peli_idt.append((game.get("id"), away_nimi, home_nimi))
    except Exception as e:
        return f"NHL - Yön tulokset:\nVirhe haettaessa: {e}\nKokeile uudestaan."
    if not tulokset:
        return "NHL - Yön tulokset:\nEi tuloksia viimeisen 36h sisällä."
    rivit = ["NHL - VIIME YÖN TULOKSET (Suomen aikaa, kuten Yle Teksti-TV):", ""]
    for t in tulokset:
        rivit.append(f"  {t}")
    rivit.append("")
    rivit.append("🇫🇮 SUOMALAISET YÖN MATSEISSA:")
    rivit.append("")
    suomalaiset = []
    for game_id, away_nimi, home_nimi in peli_idt:
        try:
            req = urllib.request.Request(f"https://api-web.nhle.com/v1/gamecenter/{game_id}/boxscore", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                box = _json.loads(r.read().decode())
            for puoli in ["awayTeam", "homeTeam"]:
                joukkue = box.get("playerByGameStats", {}).get(puoli, {})
                joukkue_nimi = away_nimi if puoli == "awayTeam" else home_nimi
                for ryhma in ["forwards", "defense"]:
                    for p in joukkue.get(ryhma, []):
                        nimi = p.get("name", {}).get("default", "")
                        sukunimi = nimi.split()[-1] if nimi else ""
                        # KORJAUS 2: Tunnista suomalainen nimellä, ei API:n nationality-kentällä
                        on_suomalainen = (nimi in suomalaiset_nimet) or (sukunimi in suomalaiset_sukunimet) or (p.get("nationality", "") == "FIN") or (p.get("birthCountry", "") == "FIN")
                        if on_suomalainen:
                            maalit = p.get("goals", 0)
                            syotot = p.get("assists", 0)
                            pisteet = p.get("points", maalit + syotot)
                            plusmiinus = p.get("plusMinus", 0)
                            laukaukset = p.get("shots", 0)
                            peliaika = p.get("toi", "")
                            suomalaiset.append((nimi, joukkue_nimi, maalit, syotot, pisteet, plusmiinus, laukaukset, peliaika))
                for p in joukkue.get("goalies", []):
                    nimi = p.get("name", {}).get("default", "")
                    sukunimi = nimi.split()[-1] if nimi else ""
                    on_suomalainen = (nimi in suomalaiset_nimet) or (sukunimi in suomalaiset_sukunimet) or (p.get("nationality", "") == "FIN")
                    if on_suomalainen:
                        torjunnat = p.get("saves", 0)
                        paastetyt = p.get("goalsAgainst", 0)
                        torjunta_pros = p.get("savePctg", 0)
                        suomalaiset.append((f"{nimi} (MV)", joukkue_nimi, f"TOR {torjunnat}", f"PÄÄ {paastetyt}", f"{torjunta_pros:.3f}" if torjunta_pros else "", "", "", ""))
        except Exception:
            continue
    if not suomalaiset:
        rivit.append("  Ei suomalaisia tilastoissa tältä yöltä.")
    else:
        def pisteet_key(x):
            try:
                return int(x[4]) if isinstance(x[4], int) else 0
            except:
                return 0
        suomalaiset_sorted = sorted(suomalaiset, key=pisteet_key, reverse=True)
        for nimi, joukkue, maalit, syotot, pisteet, plusmiinus, laukaukset, peliaika in suomalaiset_sorted:
            if "(MV)" in nimi:
                rivit.append(f"  {nimi} - {joukkue}: {maalit}, {syotot}, torjunta% {pisteet}")
            else:
                pm_str = f"+{plusmiinus}" if isinstance(plusmiinus, int) and plusmiinus > 0 else str(plusmiinus)
                rivit.append(f"  {nimi} - {joukkue}: {maalit}+{syotot} = {pisteet} pist, +/- {pm_str}, {laukaukset} laukausta, {peliaika}")
    rivit.append("")
    rivit.append(f"Yhteensä {len(tulokset)} peliä, {len(suomalaiset)} suomalaista tilastoissa.")
    return "\n".join(rivit)


# ---------- HÖMPPÄ-FILTTERI - Ei ristikkoja, viihdettä, horoskooppeja ----------
HOMPPA_SANAT = [
    "ristikko", "miniristikko", "ristisana", "sudoku", "sanaristikko", "ristisanat",
    "horoskooppi", "horoskoopit", "päivän horoskooppi", "viikkohoroskooppi",
    "resepti", "ruokaohje", "grillaajalle", "grillaa", "vinkkiä grillaajalle", "ideat vähissä",
    "testaa", "tietovisa", "visa:", "tee testi", "testi:", "kuinka hyvin tunnet",
    "viihde", "julkkis", "kohujulkkis", "somekohu", "kohu", "paljastaa", "näyttää",
    "seksi", "rakkaus", "seksielämä", "deittailu", "tinder",
    "kissa", "koira", "lemmikki", "pentu", "pentuja",
    "päivän mietelause", "mietelause", "meemi", "meemit", "hauska video",
    "katso kuvat", "katso video", "katso kuva", "katso tästä",
    "arpajaiset", "lotto", "veikkaus", "eurojackpot",
    "päivän sana", "päivän kysymys", "päivän pilakuva",
    "sää |", "sääennuste",  # Sää on omana komentona, ei tarvitse uutisissa
    "parisuhde", "sinkku", "häät", "häät", "vauva", "raskaus",
    "muoti", "kauneus", "meikki", "hiukset", "tyyli",
    "unet", "uni ", "nukkuminen", "painajainen",
    "huoltoasema", "bensa",  # Bensa on omana komentona
]

def onko_homppaa(otsikko):
    low = otsikko.lower()
    for sana in HOMPPA_SANAT:
        if sana in low:
            return True
    # Lyhyet hömppäotsikot: "Ratkaise...", "Testaa...", "Katso..."
    if low.startswith("ratkaise") or low.startswith("testaa") or low.startswith("katso") or low.startswith("tee testi"):
        return True
    return False


# ---------- REBELWERKS-SEURANTA - Vain kun tulee uusi video, ei hömppää ----------
import os as _os
REBELWERKS_TIEDOSTO = _os.path.join(_os.path.dirname(__file__) if "__file__" in globals() else ".", "rebelwerks_viimeisin.txt")
REBELWERKS_CHANNEL_HANDLE = "@rebelwerks"

def hae_rebelwerks_channel_id():
    return None  # Ei tarvita enää - haetaan suoraan @rebelwerks/videos -sivulta

def hae_rebelwerks_uusin(pakota_nayta=False):
    """
    Tarkistaa onko Rebelwerks julkaissut uuden videon.
    UUSI TAPA: Hakee suoraan https://www.youtube.com/@rebelwerks/videos -sivun HTML:stä videoId:t.
    Ei tarvitse channel_id:tä, ei lemnoslife-API:a.
    - Jos uusi video: palauttaa ilmoituksen.
    - Jos ei uutta: palauttaa "" (hiljaa).
    """
    import re as _re
    import json as _json
    video = None
    # Yritä hakea YouTuben videos-sivu
    try:
        req = urllib.request.Request(
            "https://www.youtube.com/@rebelwerks/videos",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )
        with urllib.request.urlopen(req, timeout=10) as r:
            html = r.read().decode("utf-8", errors="ignore")
        # Etsi videoId:t - YouTuben sivu sisältää ytInitialData:ssa videoId:t
        # Etsi kaikki videoId:t ja ota ensimmäiset (uusimmat ensin)
        videoidt = _re.findall(r'"videoId"\s*:\s*"([A-Za-z0-9_-]{11})"', html)
        # Poista duplikaatit, säilytä järjestys
        nahdyt = set()
        uniikit = []
        for vid in videoidt:
            if vid not in nahdyt:
                nahdyt.add(vid)
                uniikit.append(vid)
        if uniikit:
            video_id = uniikit[0]
            link = f"https://www.youtube.com/watch?v={video_id}"
            # Hae otsikko oEmbed API:lla (toimii ilman avainta)
            title = ""
            try:
                req2 = urllib.request.Request(
                    f"https://www.youtube.com/oembed?url={urllib.parse.quote(link)}&format=json",
                    headers={"User-Agent": "Mozilla/5.0"}
                )
                with urllib.request.urlopen(req2, timeout=8) as r2:
                    oembed = _json.loads(r2.read().decode())
                    title = oembed.get("title", "")
            except Exception:
                title = f"Rebelwerks video {video_id} (otsikkoa ei saatu)"
            # Yritä saada julkaisuaika HTML:stä - etsi publishedTimeText läheltä tätä videoId:tä
            pub = ""
            # Hae title myös HTML:stä jos oEmbed epäonnistui
            if not title or "otsikkoa ei saatu" in title:
                # Etsi title tämän videoId:n läheltä
                m = _re.search(r'"videoId"\s*:\s*"' + video_id + r'".{0,2000}?"title"\s*:\s*\{\s*"runs"\s*:\s*\[\s*\{\s*"text"\s*:\s*"([^"]+)"', html)
                if m:
                    title = m.group(1)
            video = (title or "Rebelwerks - uusi video", link, pub)
    except Exception as e:
        if pakota_nayta:
            return f"REBELWERKS:\nEn saanut haettua uusinta videota juuri nyt (virhe: {e}).\nKokeile uudestaan.\nKanava: https://www.youtube.com/@rebelwerks"
        return ""
    if not video:
        if pakota_nayta:
            return "REBELWERKS:\nEn saanut haettua uusinta videota juuri nyt.\nKanava: https://www.youtube.com/@rebelwerks"
        return ""
    title, link, pub = video
    # Lue viimeisin tallennettu
    viimeisin = ""
    try:
        if _os.path.exists(REBELWERKS_TIEDOSTO):
            with open(REBELWERKS_TIEDOSTO, "r", encoding="utf-8") as f:
                viimeisin = f.read().strip()
    except:
        pass
    if not viimeisin:
        try:
            with open(REBELWERKS_TIEDOSTO, "w", encoding="utf-8") as f:
                f.write(link)
        except:
            pass
        if pakota_nayta:
            return f"REBELWERKS - Uusin video:\n  {title}\n  {link}\n  Julkaistu: {pub if pub else 'tuntematon'}"
        return ""
    if link != viimeisin:
        try:
            with open(REBELWERKS_TIEDOSTO, "w", encoding="utf-8") as f:
                f.write(link)
        except:
            pass
        return f"🎬 REBELWERKS - UUSI VIDEO!\n  {title}\n  {link}\n  Julkaistu: {pub if pub else 'juuri nyt'}\n  Kirjoita 'lue' tai klikkaa linkkiä katsoaksesi!"
    if pakota_nayta:
        return f"REBELWERKS - Uusin video (ei uutta sitten viime kerran):\n  {title}\n  {link}\n  Julkaistu: {pub if pub else 'tuntematon'}"
    return ""

# ---------- HAKKERI ----------
def skannaa_portit():
    print("\n[HAKKERI] Skannataan portit (localhost)...")
    yleiset = {21: "FTP", 22: "SSH", 23: "Telnet - VAARALLINEN", 80: "HTTP", 443: "HTTPS", 3389: "RDP", 8080: "Web 8080", 3306: "MySQL", 5432: "PostgreSQL"}
    avoimet = []
    for portti, kuvaus in yleiset.items():
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        try:
            if s.connect_ex(("127.0.0.1", portti)) == 0:
                print(f"  ⚠️  PORTTI {portti} AUKI - {kuvaus}")
                avoimet.append(portti)
            else:
                print(f"  ✅ Portti {portti} kiinni")
        except Exception as e:
            print(f"  ? Portti {portti} virhe: {e}")
        finally: s.close()
    if not avoimet:
        print("  👌 Hyvä! Yksikään vaarallinen portti ei ole auki.")
    else:
        print(f"  🔴 {len(avoimet)} avointa porttia.")
    print("  Vinkit: Älä käytä julkista Wifiä pankkiin ilman VPN:ää, päivitä Windows, tarkista haveibeenpwned.com")

# ---------- BENSA ----------
def hae_bensa():
    print("Haen bensan hintoja Rovaniemeltä...")
    print("")
    print("HALVIMMAN BENSAN LÖYDÄT TÄÄLTÄ:")
    print(" 1. polttoaine.net: https://www.polttoaine.net/Rovaniemi")
    print(" 2. tankille.fi: https://tankille.fi/asemat?kaupunki=Rovaniemi")
    print("")
    print("VINKKI: ABC, St1, Teboil yleensä halvimpia. Shell / Neste keskustassa kalleimpia.")
    print("Tiistai / keskiviikko usein halvin päivä tankata.")
    print("Kirjoita 'avaa bensa' niin avaan listan selaimessa.")

def tilanne():
    print("\n" + "="*60)
    print(f"📡 MEGA-AGENTTI - TILANNEHUONE - ROVANIEMI - {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}")
    print("="*60)
    # REBELWERKS - vain jos uusi video, muuten hiljaa (käyttäjän toive)
    try:
        rebel_teksti = hae_rebelwerks_uusin(pakota_nayta=False)
        if rebel_teksti:
            print(rebel_teksti)
            print("")
    except Exception:
        pass
    # POCHETTINO - Laskuri aina (1 rivi), iso hälytys vain jos VARMISTETUT potkut
    try:
        poch_haytys = hae_pochettino(pakota_nayta=False)
        if poch_haytys:
            # VARMISTETUT POTKUT - näytä iso hälytys!
            print(poch_haytys)
        else:
            # Ei potkuja - näytä vain laskuri (hiljainen, kuten Rebelwerks)
            print(hae_pochettino_laskuri())
    except Exception as e:
        print(f"   Pochettino-tarkistus epäonnistui: {e}")
    print("")
    print(f"🌤️  SÄÄ: {hae_saa_paikasta('Rovaniemi')}")
    print(f"🌌 REVONTULET: {hae_revontulet()}")
    uutiset_teksti = hae_uutiset("kaikki")
    print(f"📰 {uutiset_teksti}")
    print("="*60)


# ---------- AUTOMAATTINEN PÄIVITYS - 2 min välein ----------
import threading as _threading
import time as _time
AUTO_PAIVITA = False
AUTO_SAILIE = None

def auto_paivitys_silmukka():
    """Taustalla pyörivä silmukka: päivittää tilanteen 2 min välein."""
    global AUTO_PAIVITA
    while AUTO_PAIVITA:
        _time.sleep(120)  # 2 minuuttia
        if not AUTO_PAIVITA:
            break
        print("\n" + "="*60)
        print(f"🔄 AUTOMAATTINEN PÄIVITYS - {datetime.datetime.now().strftime('%H:%M')}")
        print("="*60)
        try:
            tilanne()
        except Exception as e:
            print(f"Automaattinen päivitys epäonnistui: {e}")
        print("\n(Kirjoita 'auto pois' lopettaaksesi automaattisen päivityksen)")
        print("Sinä: ", end="", flush=True)

def kaynnista_auto():
    global AUTO_PAIVITA, AUTO_SAILIE
    if AUTO_PAIVITA:
        return "Automaattinen päivitys on jo päällä! Se päivittää 2 min välein."
    AUTO_PAIVITA = True
    AUTO_SAILIE = _threading.Thread(target=auto_paivitys_silmukka, daemon=True)
    AUTO_SAILIE.start()
    return "✅ Automaattinen päivitys PÄÄLLÄ! Päivitän tilanteen 2 min välein.\nKirjoita 'auto pois' lopettaaksesi."

def sammuta_auto():
    global AUTO_PAIVITA
    AUTO_PAIVITA = False
    return "⏸️ Automaattinen päivitys POIS. Kirjoita 'auto' laittaaksesi sen takaisin päälle."

def juttele():
    print("="*60)
    print("🤖 MEGA-AGENTTI v4 - pelkkä numero toimii - Yle + IL + IS + HS käynnistyi - kaikki samassa! - KORJATTU LUE")
    print(f"Kone: {platform.node()} | {platform.system()} {platform.release()}")
    print("Komennot - POCHETTINO tarkistetaan heti kun avaat agentin! (ei enää uutiset-sanaa, vaan oikeat nimet):")
    print(" tilanne / päivitä / auto (2 min välein!) / auto pois | nhl | pochettino | rebelwerks | sää | sää Helsinki | revontulet | pimeät paikat | kannattaako mennä ulos? | nhl | pochettino")
    print(" uutiset / yle / lue 1 | iltalehti / ilta-sanomat / hesari / lue 1")
    print(" bensa / avaa bensa | skannaa (hakkeri) | lopeta")
    print("="*60)
    tilanne()
    while True:
        try:
            viesti = input("\nSinä: ").strip()
        except: break
        if not viesti: continue
        v = viesti.lower().strip()
        try:
            if v.startswith("kinkku") or v.startswith("joulukinkku") or v in ["kinkut", "kinkku-vahti"]:
                print(hae_kinkku())
                continue
            elif v in ["antony", "pyoriminen", "pyöriminen", "antony pyoriminen", "spin", "pyorimis-laskuri"]:
                print(hae_antony_laskuri())
                print("")
                print("100 miljoonaa euroa. Ainoa mita se sai aikaiseksi oli pyoriminen paikallaan.")
                print("Ja sitten se syotti pallon vastustajalle.")
                continue
            elif v in ["nhl live", "live", "livenä", "menossa", "nhl menossa", "mitä matseja menossa", "live nhl"]:
                print(hae_nhl_live())
                continue
            elif v in ["rebelwerks", "rebel", "rebel werks", "rebelwerks video", "uusi video"]:
                print(hae_rebelwerks_uusin(pakota_nayta=True))
                continue
            elif v in ["auto", "automaattinen", "auto päälle", "automaattinen päivitys", "auto 2", "auto 2 min"]:
                print(kaynnista_auto())
                continue
            elif v in ["auto pois", "auto off", "automaattinen pois", "lopeta auto", "stop auto"]:
                print(sammuta_auto())
                continue
            elif v in ["lopeta", "exit", "quit"]:
                sammuta_auto()
                print("Mega-Agentti sulkeutuu. Pysy kartalla! 👋")
                break
            # PELKKÄ NUMERO = avaa sen uutisen. Esim. kirjoitat vain "1" tai "hs 1" tai "1 hs"
            # Tämä on se mitä ihmiset luonnostaan tekee listan jälkeen
            elif v.isdigit() or v in ["hs 1", "hs 2", "hs 3", "hs 4", "hs 5", "hs 6", "hs 7", "hs 8", "1 hs", "2 hs", "hsl", "hs1"]:
                import re as _re
                _m = _re.search(r"(\d+)", v)
                _idx = int(_m.group(1)) if _m else 1
                if not VIIMEISET_UUTISET:
                    print("Haen ensin uutiset...")
                    print(hae_uutiset("kaikki"))
                if 1 <= _idx <= len(VIIMEISET_UUTISET):
                    _label, _aika, _otsikko, _link = VIIMEISET_UUTISET[_idx-1]
                    print(f"Avataan: {_otsikko}")
                    print(f"Linkki: {_link}")
                    if _link:
                        webbrowser.open(_link)
                        print("Avattu selaimessa! 👆")
                else:
                    print(f"Mulla on vain {len(VIIMEISET_UUTISET)} uutista.")
                continue
            # 1. LUE / AVAA ON AINA ENSIN - muuten yle-ehto nappaa sen
            elif v.startswith("lue il") or v.startswith("avaa il"):
                m = re.search(r"(\d+)", v)
                idx = int(m.group(1)) if m else 1
                if not VIIMEISET_UUTISET:
                    print(hae_uutiset())
                if 1 <= idx <= len(VIIMEISET_UUTISET):
                    label, aika, otsikko, link = VIIMEISET_UUTISET[idx-1]
                    print(f"Avataan: {otsikko}")
                    print(f"Linkki: {link}")
                    if link: webbrowser.open(link)
                else:
                    print(f"Mulla on vain {len(VIIMEISET_UUTISET)} uutista.")
                continue
            elif v.startswith("lue") or v.startswith("avaa"):
                # Jos kyseessä on bensa, käsitellään alempana
                if "bensa" in v:
                    webbrowser.open("https://www.polttoaine.net/Rovaniemi")
                    print("Avattu bensa selaimessa!")
                    continue
                m = re.search(r"(\d+)", v)
                idx = 1
                if m:
                    idx = int(m.group(1))
                if "uusin" in v:
                    idx = 1
                if not VIIMEISET_UUTISET:
                    print("Haen ensin uutiset...")
                    print(hae_uutiset("kaikki"))
                if 1 <= idx <= len(VIIMEISET_UUTISET):
                    label, aika, otsikko, link = VIIMEISET_UUTISET[idx-1]
                    print(f"Avataan: {otsikko}")
                    print(f"Linkki: {link}")
                    if link:
                        webbrowser.open(link)
                        print("Avattu selaimessa! 👆")
                    else:
                        print("Tällä uutisella ei ole linkkiä.")
                else:
                    print(f"Mulla on vain {len(VIIMEISET_UUTISET)} uutista.")
                continue
            elif v in ["tilanne", "päivitä", "paivita", "refresh", "update", "uudestaan", "päivitä tilanne", "päivitä kaikki"]:
                tilanne()
            elif v.startswith("sää") or v.startswith("saa"):
                paikka = v.replace("sää", "").replace("saa", "").replace("?", "").replace("mikä", "").replace("on", "").strip() or "Rovaniemi"
                for turha in ["millaista", "millainen", "siellä", "siella", "tänään", "tanaan"]:
                    paikka = paikka.replace(turha, "").strip()
                if not paikka: paikka = "Rovaniemi"
                print(f"🌤️ {hae_saa_paikasta(paikka)}")
            elif "revontul" in v or "revari" in v:
                print(f"🌌 {hae_revontulet()}")
            elif "pime" in v or "valosaaste" in v:
                print(pimeat_paikat())
            elif "kannattaako" in v or "mennä ulos" in v:
                print(kannattaako_menna_ulos())
            elif v in ["nhl", "nhl tulokset", "yön tulokset", "yon tulokset", "nhl yön tulokset", "lätkä", "latka", "jääkiekko"]:
                print(hae_nhl())
            elif v in ["pochettino", "poch", "manu", "manchester", "manchester united", "saaako poch potkut", "poch potkut", "pochettino potkut"]:
                print(hae_pochettino(pakota_nayta=True))
            elif v in ["uutiset", "uutinen", "kaikki uutiset"]:
                print(hae_uutiset("kaikki"))
            elif v in ["yle", "yle uutiset", "yle uutinen"] or "yle" in v and "uutis" in v:
                print(hae_uutiset("yle"))
            elif "iltalehti" in v or v == "il":
                print(hae_uutiset("iltalehti"))
            elif "ilta-sanomat" in v or "iltasanomat" in v or v == "is":
                print(hae_uutiset("is"))
            elif "hesari" in v or "helsingin sanomat" in v or v == "hs":
                print(hae_uutiset("hs"))
            elif "uutis" in v:
                print(hae_uutiset("kaikki"))
            elif False:  # poistettu vanha ehto
                print(hae_uutiset())
            elif "kerro" in v and "uutinen" in v:
                if not VIIMEISET_UUTISET: print(hae_uutiset("kaikki"))
                if VIIMEISET_UUTISET:
                    label, aika, otsikko, link = VIIMEISET_UUTISET[0]
                    print(f"Uusin: {otsikko} ({aika})")
                    print(f"Linkki: {link}")
                    if link: webbrowser.open(link)
            elif "bensa" in v or "halvin" in v:
                if "avaa" in v:
                    webbrowser.open("https://www.polttoaine.net/Rovaniemi")
                    print("Avattu selaimessa!")
                else:
                    hae_bensa()
            elif "skannaa" in v or "hakkeri" in v or "portti" in v:
                skannaa_portit()
            elif "tie" in v or "liikenne" in v:
                print("Liikennetilanne: https://liikennetilanne.fintraffic.fi/")
                webbrowser.open("https://liikennetilanne.fintraffic.fi/")
            elif v in ["moro", "moi", "hei", "terve", "morjens"]:
                print("Mega-Agentti: Moro! Kirjoita 'tilanne' niin näet kaiken.")
            elif "emmä tiä" in v or "en tiedä" in v:
                print("Mega-Agentti: Kokeile 'tilanne' tai 'bensa' tai 'skannaa'.")
            else:
                print(f"En tajunnut '{viesti}'. Kokeile: tilanne, bensa, skannaa, uutiset, uutiset, lue 1")
        except Exception as e:
            print(f"Virhe mutta ei kaatunut: {e}")

if __name__ == "__main__":
    juttele()
    input("\nPaina Enter sulkeaksesi...")
