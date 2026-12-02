
"""
MEGA-AGENTTI v4 - pelkkä numero toimii - Yle + IL + IS + HS - Kaikki samassa - KORJATTU
Mika - Rovaniemi
Tilannehuone + Hakkeri + Bensa-Vahti
Aja: python Mega-Agentti.py
Komennot (ei enää uutiset-sanaa, vaan oikeat nimet): tilanne, sää, revontulet, uutiset, uutiset, bensa, skannaa, pimeät paikat, kannattaako mennä ulos, lopeta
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
    print(f"🌤️  SÄÄ: {hae_saa_paikasta('Rovaniemi')}")
    print(f"🌌 REVONTULET: {hae_revontulet()}")
    uutiset_teksti = hae_uutiset("kaikki")
    print(f"📰 {uutiset_teksti}")
    print("="*60)

def juttele():
    print("="*60)
    print("🤖 MEGA-AGENTTI v4 - pelkkä numero toimii - Yle + IL + IS + HS käynnistyi - kaikki samassa! - KORJATTU LUE")
    print(f"Kone: {platform.node()} | {platform.system()} {platform.release()}")
    print("Komennot (ei enää uutiset-sanaa, vaan oikeat nimet):")
    print(" tilanne | sää | sää Helsinki | revontulet | pimeät paikat | kannattaako mennä ulos?")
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
            if v in ["lopeta", "exit", "quit"]:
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
            elif v == "tilanne":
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
