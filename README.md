# 🤖 Mega-Agentti - Rovaniemi

Oma tekoälyagentti, joka on koodattu yhden lauantai-illan (ja sunnuntai-aamun) aikana humalassa ja selvinpäin.

Se ei ole mikään valmis tuote, se on mun oma agentti joka kasvaa sitä mukaa kun keksitään mitä sen pitäisi osata.

## Mitä se osaa?

### 📡 Tilannehuone - Rovaniemi / Lappi
- `tilanne` - näyttää kaiken kerralla: sään, revontulet, uutiset
- `sää` - oikea sää mistä vaan Suomesta, esim. `sää Helsinki`, `sää Oulu`, `sää Putkivaara`
- `revontulet` - Kp-indeksi, onko tänään järkeä mennä ulos?
- `kannattaako mennä ulos?` - katsoo sään + Kp + valosaasteen ja sanoo tuomion suoraan
- `pimeät paikat` - missä Rovaniemellä on pimeää, kun keskustassa on liikaa valosaastetta

### 📰 Uutiset
- `uutiset` - Yle + Iltalehti + Ilta-Sanomat + Helsingin Sanomat, 12 tuoreinta
- `yle` - vain Yle
- `iltalehti` - vain Iltalehti
- `ilta-sanomat` - vain Ilta-Sanomat
- `hesari` - vain Helsingin Sanomat
- `lue 1` tai pelkkä `1` - avaa uutisen selaimessa

### ⛽ Bensa-Vahti
- `bensa` - halvimmat bensat Rovaniemeltä
- `avaa bensa` - avaa listan selaimessa

### 😈 Hakkeri-Agentti (eettinen, vain oma kone)
- `skannaa` - skannaa sun oman koneen avoimet portit ja kertoo heikkoudet
- Ei hakkaa muiden koneita, vain sun omaa

## Miten käynnistetään?

Tarvitset Pythonin: https://www.python.org/downloads/
Muista laittaa rasti kohtaan "Add python.exe to PATH" asennuksessa.

Tuplaklikkaa:
```
Käynnistä-Mega-Agentti-v6.bat
```

Tai komentorivillä:
```
python Mega-Agentti-v6.py
```

## Miten se on tehty?

- Python, ei mitään hienoa kirjastoa
- Sää: Open-Meteo API (ilmainen, ei tarvitse avainta)
- Revontulet: NOAA Kp-indeksi
- Uutiset: Yle / Iltalehti / Ilta-Sanomat / HS RSS-feedit
- Bensa: polttoaine.net / tankille.fi

## Jatkokehitys

Seuraavaksi ehkä:
- Hintavahti
- Keikka-vahti
- Mitä ikinä keksitään

---

Tehty Rovaniemellä, lauantai-iltana, jatkettu sunnuntai-aamuna.
