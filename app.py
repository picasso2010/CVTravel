import json
import os
import subprocess
import sys
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from typing import List
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
from megjelenes import (
    alkalmaz_stilus,
    formaz_menetrend_tabla,
    formaz_narancs_soros_tabla,
    megjelenit_apk_kartya,
    megjelenit_cim_cimerrel,
    megjelenit_frissitesi_datum,
    megjelenit_narancs_jelmagyarazat,
    megjelenit_taxi_kartya,
    megjelenit_taxi_varos_lista,
    megjelenit_utvonal_fejlec,
)

HELYI_IDOZONA = ZoneInfo("Europe/Bucharest")
MENETREND_DATUMOK = {"helyi": "2026-11-24", "tavolsagi": "2026-12-09", "szentgyorgy": "2026-11-24"}
JSON_URL = "https://raw.githubusercontent.com/picasso2010/CVTravel/main/multitrans_tiszta.json"
JSON_FILENAME = "multitrans_tiszta.json"
APK_URL = "https://raw.githubusercontent.com/picasso2010/CVTravel/main/cvtravel.apk"
APK_FILENAME = "cvtravel.apk"
HELYI_HELYSZINEK = ["Centru", "Voinesti", "Gara"]
CODREANU_HETVEGI_IDOPONTOK = {
    ("Kovászna", "Szentgyörgy"): {"06:00", "10:00", "17:00"},
    ("Szentgyörgy", "Kovászna"): {"08:45", "12:45", "18:00"},
}
HETKOZNAPI_JELZESEK = {
    "csak hétköznap",
    "csak hétköznapokon",
    "doar în zilele lucrătoare",
    "zile lucrătoare",
    "weekdays only",
    "weekday only",
}
TAVOLSAGI_HELYSZINEK = {
    "Magyar": {"Kovászna": "Kovászna", "Kézdivásárhely": "Kézdi", "Sepsiszentgyörgy": "Szentgyörgy"},
    "Română": {"Covasna": "Kovászna", "Târgu Secuiesc": "Kézdi", "Sfântu Gheorghe": "Szentgyörgy"},
    "English": {"Covasna": "Kovászna", "Târgu Secuiesc": "Kézdi", "Sfântu Gheorghe": "Szentgyörgy"},
}
HELYI_HELYSZIN_FORDITASOK = {
    "Magyar": {
        "Centru": "Városközpont - Dozsa György utca, 1 szám",
        "Voinesti": "Vajnafalva - Mihai Eminescu utca, 225 szám",
        "Gara": "Vasutállomás - Állomás utca",
    },
    "Română": {
        "Centru": "Centru - str. Gheorghiu Doja, nr.1",
        "Voinesti": "Voinesti - Spitalul de cardiologie - str. Mihai Eminescu, nr. 225",
        "Gara": "Gara CFR - str. Garii",
    },
    "English": {
        "Centru": "City center , str.Gheorghiu Doja, nr.1",
        "Voinesti": "Voinesti - Cardiology Hospital - Mihai Eminescu Street no 225",
        "Gara": "Train Station",
    },
}
NYELV_KODOK = {
    "hu": "Magyar",
    "ro": "Română",
    "en": "English",
}
NYELV_TO_KOD = {v: k for k, v in NYELV_KODOK.items()}
NYELVEK = ["Magyar", "Română", "English"]
TAXI_ADATOK = [
    {"varos_kulcs": "varos_kovaszna", "nev": "Tóth József", "telefonok": ["0740074870"]},
    {"varos_kulcs": "varos_kovaszna", "nev": "Beder Csaba", "telefonok": ["0745298037"]},
    {"varos_kulcs": "varos_kovaszna", "nev": "Blöki", "telefonok": ["0760320594"]},
    {"varos_kulcs": "varos_kovaszna", "nev": "Raduly József", "telefonok": ["0744168021"]},
    {"varos_kulcs": "varos_kezdi", "nev": "Bomba", "telefonok": ["0766949229"]},
    {"varos_kulcs": "varos_kezdi", "nev": "West", "telefonok": ["0741203080"]},
    {"varos_kulcs": "varos_szentgyorgy", "nev": "Capitaly", "telefonok": ["0744839707", "0720450303", "0766103000", "0267306100"]},
    {"varos_kulcs": "varos_szentgyorgy", "nev": "Herr taxi", "telefonok": ["0740 439 999"]},
    {"varos_kulcs": "varos_szentgyorgy", "nev": "Day taxi", "telefonok": ["0740 848 034"]},
]
SZOTAR = {
    "Magyar": {
        "cim": "Tömegközlekedés", "alcim": "Kovászna — Kézdivásárhely — Sepsiszentgyörgy", "menu_cim": "🧭 Navigáció",
        "ful_helyi": "Kovásznai helyi járatok", "ful_tavolsagi": "🚆 Interurbán járatok (Kézdivásárhely / Szentgyörgy)",
        "ful_szentgyorgy": "🚌 Sepsiszentgyörgy (Multitrans)", "ful_taxi": "🚕 Taxi elérhetőségek",
        "kereses_fejlec": "🔍 Útvonal keresése", "honnan": "Honnan indulnál?", "hova": "Hova utaznál?",
        "indulas_cimke": "Indulás", "cel_cimke": "Célállomás",
        "gomb": "Járatok keresése", "hiba_ugyanaz": "Az indulási és az érkezési helyszín nem lehet azonos!",
        "talalat": "Találatok", "nincs_jarat": "Nem találtunk közvetlen járatot. Átszállásos lehetőségek:",
        "nincs_semmi": "Nem találtunk sem közvetlen, sem átszállásos járatot.", "buszok": "🚌 Buszjáratok",
        "vonatok": "🚆 Vonatjáratok", "nincs_busz": "Nincs elérhető busz.", "nincs_vonat": "Nincs elérhető vonat.",
        "indulas_szoveg": "Indulás", "megjegyzes": "Megjegyzés", "mar_elment": "Már elment",
        "csak_hetkoznap": "Csak hétköznap", "frissitve": "Frissítve",
        "nincs_hetvegen": "Nem közlekedik hétvégén és ünnepnapokon",
        "hetvegi_magyarazat": "🟠 Narancssárga sorok / kiemelés: ezek a járatok nem közlekednek hétvégén, illetve ünnepnapokon.",
        "urlap_cim": "✈️ Új járat javaslása", "urlap_szoveg": "Hiányzó járatot találtál? Küldd el nekünk!",
        "urlap_gomb": "Beküldési űrlap", "szentgyorgy_cim": "Sepsiszentgyörgy Helyi Menetrend",
        "szentgyorgy_alcim": "Multitrans kereső (Időalapú rendezés)",
        "apk_cim": "📱 Android alkalmazás offline móddal",
        "apk_leiras": "A sepsiszentgyörgyi helyi járatok offline is böngészhetők telefonon a CVTravel Android appal.",
        "apk_gomb": "⬇️ Android alkalmazás letöltése", "frissites_sikeres": "A menetrend sikeresen frissítve!",
        "frissites_hiba": "Hiba történt a frissítés során.", "hibas_pin": "Fejlesztés alatt!", "elrejtes_gomb": "🔒 Elrejtés",
        "vonal": "Vonal", "celallomas": "Célállomás", "atszallas": "🔄 Átszállásos találatok",
        "kozvetlen": "✨ Közvetlen járatok", "nincs_ma_jarat": "A megadott útvonalra nincs közvetlen járat. Átszállásos lehetőségek:",
        "talalatok_szama": "Találatok száma", "szuro_honnan": "Szűrés / Keresés megállóra:",
        "szuro_hova": "Szűrés / Keresés célállomásra:", "szuro_from_placeholder": "Pl. Központ...",
        "szuro_to_placeholder": "Pl. Állomás...", "taxi_cim": "🚕 Helyi Taxi Elérhetőségek",
        "taxi_alcim": "Kattints a telefonszámra a közvetlen híváshoz", "taxi_varos_szuro": "Város kiválasztása:",
        "taxi_osszes_varos": "Összes város", "taxi_kereses": "Keresés név vagy telefonszám alapján:",
        "taxi_kereses_placeholder": "Pl. Capitaly, Tóth József, 0740...",
        "taxi_nincs_talalat": "Nincs a keresésnek megfelelő taxis elérhetőség.",
        "taxi_elerhetoseg_db": "elérhetőség", "taxi_elozo_varos": "Előző város", "taxi_kovetkezo_varos": "Következő város",
        "varos_kovaszna": "Kovászna", "varos_kezdi": "Kézdivásárhely", "varos_szentgyorgy": "Sepsiszentgyörgy",
        "frissites_multitrans_gomb": "🔄 Frissítés a Multitrans oldaláról",
        "frissites_folyamatban": "Adatok lekérése a Multitrans oldaláról...",
        "atszallas_1_indulas": "1. Indulás", "atszallas_vonal_1": "Vonal 1", "atszallas_hely": "Átszállási hely",
        "atszallas_2_indulas": "2. Indulás", "atszallas_vonal_2": "Vonal 2", "atszallas_celallomas": "Célállomás",
        "nincs_atszallas": "Nem található átszállásos útvonal sem.",
    },
    "Română": {
        "cim": "Transport public", "alcim": "Covasna — Târgu Secuiesc — Sfântu Gheorghe", "menu_cim": "🧭 Navigare",
        "ful_helyi": "Curse locale Covasna", "ful_tavolsagi": "🚆 Curse interurbane (Tg. Secuiesc / Sf. Gheorghe)",
        "ful_szentgyorgy": "🚌 Sf. Gheorghe (Multitrans)", "ful_taxi": "🚕 Contacte Taxi",
        "kereses_fejlec": "🔍 Căutare rute", "honnan": "Locație plecare:", "hova": "Locație destinație:",
        "indulas_cimke": "Plecare", "cel_cimke": "Destinație",
        "gomb": "Caută curse", "hiba_ugyanaz": "Locația de plecare și cea de destinație nu pot fi identice!",
        "talalat": "Rezultate", "nincs_jarat": "Nu am găsit curse directe. Opțiuni cu schimb:",
        "nincs_semmi": "Nu am găsit nicio cursă directă sau cu schimb.", "buszok": "🚌 Curse de autobuz",
        "vonatok": "🚆 Curse de tren", "nincs_busz": "Nu există autobuze.", "nincs_vonat": "Nu există trenuri.",
        "indulas_szoveg": "Plecare", "megjegyzes": "Mențiune", "mar_elment": "Deja a plecat",
        "csak_hetkoznap": "Doar în zilele lucrătoare", "frissitve": "Actualizat la",
        "nincs_hetvegen": "Nu circulă în weekend și de sărbători legale",
        "hetvegi_magyarazat": "🟠 Rândurile / marcajele portocalii: aceste curse nu circulă în weekend și de sărbători legale.",
        "urlap_cim": "✈️ Propune o cursă", "urlap_szoveg": "Ai găsit o cursă lipsă? Trimite-o!",
        "urlap_gomb": "Formular trimitere", "szentgyorgy_cim": "Orar Local Sfântu Gheorghe",
        "szentgyorgy_alcim": "Orar Multitrans căutare inteligentă",
        "apk_cim": "📱 Aplicație Android cu mod offline",
        "apk_leiras": "Poți consulta cursele locale din Sfântu Gheorghe și offline cu aplicația Android CVTravel.",
        "apk_gomb": "⬇️ Descarcă aplicația Android", "frissites_sikeres": "Orarul a fost actualizat cu succes!",
        "frissites_hiba": "Eroare la actualizare.", "hibas_pin": "In dezvoltare!", "elrejtes_gomb": "🔒 Ascunde",
        "vonal": "Linie", "celallomas": "Destinație", "atszallas": "🔄 Rute cu schimb",
        "kozvetlen": "✨ Curse directe", "nincs_ma_jarat": "Nu există curse directe. Opțiuni cu schimb:",
        "talalatok_szama": "Număr de rezultate", "szuro_honnan": "Filtrare stație plecare:",
        "szuro_hova": "Filtrare destinație:", "szuro_from_placeholder": "Ex. Centru...",
        "szuro_to_placeholder": "Ex. Gară...", "taxi_cim": "🚕 Contacte Taxi Locale",
        "taxi_alcim": "Apasă pe numărul de telefon pentru apelare directă", "taxi_varos_szuro": "Selectează orașul:",
        "taxi_osszes_varos": "Toate orașele", "taxi_kereses": "Caută după nume sau număr de telefon:",
        "taxi_kereses_placeholder": "Ex. Capitaly, Tóth József, 0740...",
        "taxi_nincs_talalat": "Nu s-au găsit contacte taxi pentru căutarea ta.",
        "taxi_elerhetoseg_db": "contacte", "taxi_elozo_varos": "Orașul anterior", "taxi_kovetkezo_varos": "Orașul următor",
        "varos_kovaszna": "Covasna", "varos_kezdi": "Târgu Secuiesc", "varos_szentgyorgy": "Sfântu Gheorghe",
        "frissites_multitrans_gomb": "🔄 Actualizare de pe site-ul Multitrans",
        "frissites_folyamatban": "Se preiau datele de pe site-ul Multitrans...",
        "atszallas_1_indulas": "1. Plecare", "atszallas_vonal_1": "Linia 1", "atszallas_hely": "Loc de schimb",
        "atszallas_2_indulas": "2. Plecare", "atszallas_vonal_2": "Linia 2", "atszallas_celallomas": "Destinație",
        "nincs_atszallas": "Nu s-a găsit nicio rută cu schimb.",
    },
    "English": {
        "cim": "Public transportation", "alcim": "Covasna — Târgu Secuiesc — Sfântu Gheorghe", "menu_cim": "🧭 Navigation",
        "ful_helyi": "Covasna Local Buses", "ful_tavolsagi": "🚆 Intercity Rides (Târgu Secuiesc / Sf. Gheorghe)",
        "ful_szentgyorgy": "🚌 Sf. Gheorghe Local (Multitrans)", "ful_taxi": "🚕 Taxi Contacts",
        "kereses_fejlec": "🔍 Search Routes", "honnan": "Departure location:", "hova": "Destination location:",
        "indulas_cimke": "Departure", "cel_cimke": "Destination",
        "gomb": "Search Rides", "hiba_ugyanaz": "Departure and destination locations cannot be the same!",
        "talalat": "Results", "nincs_jarat": "No direct rides found. Options with transfer:",
        "nincs_semmi": "No direct or connecting rides found.", "buszok": "🚌 Bus Services",
        "vonatok": "🚆 Train Services", "nincs_busz": "No buses available.", "nincs_vonat": "No trains available.",
        "indulas_szoveg": "Departure", "megjegyzes": "Note", "mar_elment": "Allready gone",
        "csak_hetkoznap": "Weekdays only", "frissitve": "Updated",
        "nincs_hetvegen": "Does not operate on weekends and public holidays",
        "hetvegi_magyarazat": "🟠 Orange rows / highlights: these services do not operate on weekends or public holidays.",
        "urlap_cim": "✈️ Propose a ride", "urlap_szoveg": "Found a missing ride? Send it to us!",
        "urlap_gomb": "Submit Form", "szentgyorgy_cim": "Sfântu Gheorghe Local Schedule",
        "szentgyorgy_alcim": "Multitrans smart search",
        "apk_cim": "📱 Android App with Offline Mode",
        "apk_leiras": "Browse Sfântu Gheorghe local transit offline on your phone using the CVTravel Android app.",
        "apk_gomb": "⬇️ Download Android app", "frissites_sikeres": "Schedule successfully updated!",
        "frissites_hiba": "Error updating data.", "hibas_pin": "Under construction!", "elrejtes_gomb": "🔒 Hide",
        "vonal": "Line", "celallomas": "Destination", "atszallas": "🔄 Connecting routes",
        "kozvetlen": "✨ Direct rides", "nincs_ma_jarat": "No direct rides. Options with transfer:",
        "talalatok_szama": "Number of results", "szuro_honnan": "Filter departure station:",
        "szuro_hova": "Filter destination:", "szuro_from_placeholder": "E.g. Center...",
        "szuro_to_placeholder": "E.g. Station...", "taxi_cim": "🚕 Local Taxi Contacts",
        "taxi_alcim": "Tap a phone number to call directly", "taxi_varos_szuro": "Select city:",
        "taxi_osszes_varos": "All cities", "taxi_kereses": "Search by name or phone number:",
        "taxi_kereses_placeholder": "E.g. Capitaly, Tóth József, 0740...",
        "taxi_nincs_talalat": "No matching taxi contacts found.",
        "taxi_elerhetoseg_db": "contacts", "taxi_elozo_varos": "Previous city", "taxi_kovetkezo_varos": "Next city",
        "varos_kovaszna": "Covasna", "varos_kezdi": "Târgu Secuiesc", "varos_szentgyorgy": "Sfântu Gheorghe",
        "frissites_multitrans_gomb": "🔄 Update from Multitrans website",
        "frissites_folyamatban": "Fetching data from Multitrans website...",
        "atszallas_1_indulas": "1. Departure", "atszallas_vonal_1": "Line 1", "atszallas_hely": "Transfer stop",
        "atszallas_2_indulas": "2. Departure", "atszallas_vonal_2": "Line 2", "atszallas_celallomas": "Destination",
        "nincs_atszallas": "No connecting route found either.",
    },
}


def most_helyi_ido() -> datetime:
    return datetime.now(HELYI_IDOZONA)


def mobil_latogato_e() -> bool:
    try:
        ua = (st.context.headers or {}).get("User-Agent", "").lower()
        return any(k in ua for k in ("iphone", "android", "mobile", "ipod"))
    except Exception:
        return False


def admin_pin_ertek() -> str:
    try:
        titok = str(st.secrets.get("ADMIN_PIN", "")).strip()
        if titok:
            return titok
    except Exception:
        pass
    return os.environ.get("ADMIN_PIN", "").strip()


def admin_frissites_engedelyezve_e() -> bool:
    return bool(st.session_state.get("multitrans_admin_feloldva"))


def normalizal_ido(ido_str: str) -> str:
    try:
        reszek = ido_str.strip().split(":")
        return f"{int(reszek[0]):02d}:{int(reszek[1]):02d}"
    except Exception:
        return ido_str.strip()


def ido_perc(ido_str: str) -> int:
    reszek = normalizal_ido(ido_str).split(":")
    return int(reszek[0]) * 60 + int(reszek[1])


def aktualis_perc_most() -> int:
    most = most_helyi_ido()
    return most.hour * 60 + most.minute


def mar_elment_e(indulas_str: str, aktualis_perc: int) -> bool:
    try:
        return ido_perc(indulas_str) < aktualis_perc
    except Exception:
        return False


def kovetkezo_5_index_keszlet(indulasi_idok: list[str], aktualis_perc: int, limit: int = 5) -> set[int]:
    kovetkezok: list[tuple[int, int]] = []
    for idx, ido_str in enumerate(indulasi_idok):
        try:
            p = ido_perc(ido_str)
        except Exception:
            continue
        if p >= aktualis_perc:
            kovetkezok.append((p, idx))
    kovetkezok.sort(key=lambda elem: (elem[0], elem[1]))
    return {idx for _, idx in kovetkezok[:limit]}


def formaz_hatralevo_ido(indulas_str: str, aktualis_perc: int, nyelv: str) -> str:
    kulonbseg = max(0, ido_perc(indulas_str) - aktualis_perc)
    orak = kulonbseg // 60
    percek = kulonbseg % 60
    if nyelv == "Română":
        if orak == 0:
            return f"Peste {percek} de minute"
        return f"Peste {orak} oră și {percek} de minute"
    if nyelv == "English":
        if orak == 0:
            return f"Next in {percek} minutes"
        ora_szo = "hour" if orak == 1 else "hours"
        perc_szo = "minute" if percek == 1 else "minutes"
        return f"Next in {orak} {ora_szo} and {percek} {perc_szo}"
    if orak == 0:
        return f"{percek} perc múlva"
    return f"{orak} óra {percek} perc múlva"


def hetkoznapi_megjegyzes_e(megj: str) -> bool:
    return (megj or "").strip().lower() in HETKOZNAPI_JELZESEK


def nem_kozlekedik_hetvegen_es_unnepnapokon(honnan: str, hova: str, jaratszam: str, indulas: str) -> bool:
    if jaratszam.strip().lower() != "codreanu":
        return False
    engedelyezett = CODREANU_HETVEGI_IDOPONTOK.get((honnan, hova))
    return False if engedelyezett is None else normalizal_ido(indulas) not in engedelyezett


def nem_kozlekedik_hetvegen_jarat(jarat: "Jarat") -> bool:
    if hetkoznapi_megjegyzes_e(jarat.megjegyzes):
        return True
    if jarat.tipus == "Busz":
        return nem_kozlekedik_hetvegen_es_unnepnapokon(
            jarat.honnan, jarat.hova, jarat.jaratszam, jarat.indulas
        )
    return False


def multitrans_hetvegi_korlatozott_e(title: str) -> bool:
    t_low = (title or "").lower()
    hetvegi_kulcsok = ("szombat", "vasárnap", "sâmbătă", "duminică", "weekend", "saturday", "sunday")
    hetkoznapi_kulcsok = ("munkanap", "hétköznap", "zile lucrătoare", "weekday", "workday")
    if any(k in t_low for k in hetvegi_kulcsok):
        return False
    return any(k in t_low for k in hetkoznapi_kulcsok)


def formaz_hetvegi_megjegyzes(
    alapszoveg: str,
    nincs_hetvegen: bool,
    elment: bool,
    zold: bool,
    t: dict,
) -> str:
    if not nincs_hetvegen:
        return alapszoveg
    if elment:
        return f"{alapszoveg} · 🟠 {t['nincs_hetvegen']}"
    if zold:
        return f"{alapszoveg} · 🟠 {t['nincs_hetvegen']}"
    return f"🟠 {t['nincs_hetvegen']}"


def helyi_nev(kulcs: str, nyelv: str) -> str:
    return HELYI_HELYSZIN_FORDITASOK.get(nyelv, HELYI_HELYSZIN_FORDITASOK["Magyar"]).get(kulcs, kulcs)


def fordit_megjegyzest(megj: str, nyelv_szotar: dict) -> str:
    if not megj:
        return "-"
    return nyelv_szotar["csak_hetkoznap"] if hetkoznapi_megjegyzes_e(megj) else megj


def kiir_frissitesi_datum(menetrend_kulcs: str, nyelv_szotar: dict) -> None:
    datum = st.session_state.get("frissitett_datumok", {}).get(menetrend_kulcs) or MENETREND_DATUMOK.get(menetrend_kulcs, "")
    megjelenit_frissitesi_datum(datum, nyelv_szotar["frissitve"])


def json_ellenorzes_es_letoltes() -> None:
    if not os.path.exists(JSON_FILENAME):
        try:
            urllib.request.urlretrieve(JSON_URL, JSON_FILENAME)
        except Exception:
            pass


def adatok_betoltese_multitrans() -> list:
    try:
        with open(JSON_FILENAME, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


@dataclass
class Jarat:
    tipus: str
    honnan: str
    hova: str
    jaratszam: str
    indulas: str
    megjegyzes: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "Jarat":
        return cls(**data)


class UtazasiRendszer:
    FAJL_NEV = "jaratok.json"

    def __init__(self) -> None:
        self.jaratok: List[Jarat] = []
        self.adatok_betoltese()
        self.helyi_jaratok_hozzaadasa()

    def adatok_betoltese(self) -> None:
        try:
            with open(self.FAJL_NEV, "r", encoding="utf-8") as f:
                adatok = json.load(f)
                self.jaratok = [Jarat.from_dict(d) for d in adatok if d.get("tipus") in ["Busz", "Vonat"]]
        except FileNotFoundError:
            self.jaratok = []

    def helyi_jaratok_hozzaadasa(self) -> None:
        helyi_adatok = [
            ("Centru", "Voinesti", [("6:00", ""), ("6:50", ""), ("7:20", ""), ("7:50", ""), ("9:00", ""), ("10:10", ""), ("10:40", ""), ("11:15", ""), ("11:35", ""), ("12:30", "Csak hétköznap"), ("13:25", ""), ("14:00", ""), ("14:45", "Csak hétköznap"), ("15:30", ""), ("16:10", ""), ("17:30", ""), ("18:40", ""), ("20:40", "")]),
            ("Centru", "Gara", [("6:30", ""), ("8:30", ""), ("11:55", ""), ("15:10", ""), ("17:15", ""), ("18:20", ""), ("20:10", "")]),
            ("Voinesti", "Centru", [("6:15", ""), ("7:35", ""), ("8:10", ""), ("9:15", ""), ("10:20", ""), ("10:55", ""), ("11:25", ""), ("11:45", ""), ("12:40", "Csak hétköznap"), ("13:40", ""), ("14:20", ""), ("15:00", "Csak hétköznap"), ("15:45", ""), ("16:20", ""), ("17:45", ""), ("18:50", ""), ("20:50", "")]),
            ("Gara", "Centru", [("6:45", ""), ("8:50", ""), ("12:10", ""), ("15:25", ""), ("16:00", "Csak hétköznap"), ("17:25", ""), ("18:35", ""), ("20:25", "")]),
        ]
        for honnan, hova, lista in helyi_adatok:
            for idx, (ido, megj) in enumerate(lista, 1):
                self.jaratok.append(
                    Jarat(
                        tipus="Helyi Busz",
                        honnan=honnan,
                        hova=hova,
                        jaratszam=f"Helyi-{idx:02d}",
                        indulas=ido,
                        megjegyzes=megj,
                    )
                )


def render_helyi(rendszer: UtazasiRendszer, t: dict, nyelv: str) -> None:
    megjelenit_cim_cimerrel(t["ful_helyi"], "cv_cimer.png")
    col1, col2 = st.columns(2)
    with col1:
        helyi_honnan = st.selectbox(t["honnan"], HELYI_HELYSZINEK, format_func=lambda k: helyi_nev(k, nyelv), key="helyi_honnan")
    with col2:
        helyi_hova = st.selectbox(t["hova"], HELYI_HELYSZINEK, format_func=lambda k: helyi_nev(k, nyelv), key="helyi_hova", index=1)
    st.markdown("<br>", unsafe_allow_html=True)
    if not st.button(t["gomb"], key="gomb_helyi"):
        return
    st.markdown("---")
    if helyi_honnan == helyi_hova:
        st.warning(t["hiba_ugyanaz"])
        return
    most_perc = aktualis_perc_most()
    talalatok = [j for j in rendszer.jaratok if j.tipus == "Helyi Busz" and j.honnan == helyi_honnan and j.hova == helyi_hova]
    megjelenit_utvonal_fejlec(
        cimke=t["talalat"],
        honnan=helyi_nev(helyi_honnan, nyelv),
        hova=helyi_nev(helyi_hova, nyelv),
        honnan_cimke=t["indulas_cimke"],
        hova_cimke=t["cel_cimke"],
        kozlekedes_ikon="🚌",
    )
    if talalatok:
        st.markdown(f"#### {t['kozvetlen']}")
        zold_indexek = sorted(kovetkezo_5_index_keszlet([b.indulas for b in talalatok], most_perc))
        zold_set = set(zold_indexek)
        szurke_indexek, narancs_indexek, df_data = [], [], []
        van_hetvegi_jelzes = False
        for idx, b in enumerate(talalatok):
            nincs_hetvegen = nem_kozlekedik_hetvegen_jarat(b)
            elment = mar_elment_e(b.indulas, most_perc)
            zold = idx in zold_set
            if nincs_hetvegen:
                van_hetvegi_jelzes = True
            if elment:
                szurke_indexek.append(idx)
                alap = t["mar_elment"]
            elif zold:
                alap = formaz_hatralevo_ido(b.indulas, most_perc, nyelv)
            else:
                alap = fordit_megjegyzest(b.megjegyzes, t)
            if nincs_hetvegen and not elment:
                narancs_indexek.append(idx)
            megj_ertek = formaz_hetvegi_megjegyzes(alap, nincs_hetvegen, elment, zold, t)
            df_data.append({t["indulas_szoveg"]: normalizal_ido(b.indulas), t["megjegyzes"]: megj_ertek})
        st.dataframe(
            formaz_menetrend_tabla(
                pd.DataFrame(df_data),
                szurke_indexek=szurke_indexek,
                narancs_indexek=narancs_indexek,
                zold_indexek=zold_indexek,
            ),
            use_container_width=True,
            hide_index=True,
        )
        if van_hetvegi_jelzes:
            megjelenit_narancs_jelmagyarazat(t["hetvegi_magyarazat"])
        kiir_frissitesi_datum("helyi", t)
        return
    atszallasok, szurke_atszallas_indexek = [], []
    for j1 in [j for j in rendszer.jaratok if j.tipus == "Helyi Busz" and j.honnan == helyi_honnan]:
        if j1.hova == helyi_hova:
            continue
        for j2 in [j for j in rendszer.jaratok if j.tipus == "Helyi Busz" and j.honnan == j1.hova and j.hova == helyi_hova]:
            if ido_perc(j2.indulas) >= ido_perc(j1.indulas) + 5:
                elment = mar_elment_e(j1.indulas, most_perc)
                if elment:
                    szurke_atszallas_indexek.append(len(atszallasok))
                nincs_hetvegen = nem_kozlekedik_hetvegen_jarat(j1) or nem_kozlekedik_hetvegen_jarat(j2)
                atszallasok.append({
                    "1. Indulás": normalizal_ido(j1.indulas),
                    "1. Járat": j1.jaratszam,
                    "Átszállás": helyi_nev(j1.hova, nyelv),
                    "2. Indulás": normalizal_ido(j2.indulas),
                    "2. Járat": j2.jaratszam,
                    "_elment": elment,
                    "_nincs_hetvegen": nincs_hetvegen,
                    "_eredeti_megj": " / ".join([m for m in [fordit_megjegyzest(j1.megjegyzes, t), fordit_megjegyzest(j2.megjegyzes, t)] if m != "-"]) or "-",
                })
    if atszallasok:
        zold_atsz_indexek = sorted(kovetkezo_5_index_keszlet([item["1. Indulás"] for item in atszallasok], most_perc))
        zold_atsz_set = set(zold_atsz_indexek)
        atsz_sorok, narancs_atsz_indexek = [], []
        van_hetvegi_jelzes = False
        for idx, item in enumerate(atszallasok):
            elment = item["_elment"]
            nincs_hetvegen = item["_nincs_hetvegen"]
            zold = idx in zold_atsz_set
            if nincs_hetvegen:
                van_hetvegi_jelzes = True
            if elment:
                alap = t["mar_elment"]
            elif zold:
                alap = formaz_hatralevo_ido(item["1. Indulás"], most_perc, nyelv)
            else:
                alap = item["_eredeti_megj"]
            if nincs_hetvegen and not elment:
                narancs_atsz_indexek.append(idx)
            atsz_sorok.append({
                "1. Indulás": item["1. Indulás"],
                "1. Járat": item["1. Járat"],
                "Átszállás": item["Átszállás"],
                "2. Indulás": item["2. Indulás"],
                "2. Járat": item["2. Járat"],
                t["megjegyzes"]: formaz_hetvegi_megjegyzes(alap, nincs_hetvegen, elment, zold, t),
            })
        st.info(t["nincs_jarat"])
        st.markdown(f"#### {t['atszallas']}")
        st.dataframe(
            formaz_menetrend_tabla(
                pd.DataFrame(atsz_sorok),
                szurke_indexek=szurke_atszallas_indexek,
                narancs_indexek=narancs_atsz_indexek,
                zold_indexek=zold_atsz_indexek,
            ),
            use_container_width=True,
            hide_index=True,
        )
        if van_hetvegi_jelzes:
            megjelenit_narancs_jelmagyarazat(t["hetvegi_magyarazat"])
    else:
        st.info(t["nincs_semmi"])
    kiir_frissitesi_datum("helyi", t)


def render_tavolsagi(rendszer: UtazasiRendszer, t: dict, nyelv: str) -> None:
    st.subheader(t["ful_tavolsagi"])
    varosok = TAVOLSAGI_HELYSZINEK[nyelv]
    megjelenitendo = list(varosok.keys())
    col3, col4 = st.columns(2)
    with col3:
        valasztott_honnan_nev = st.selectbox(t["honnan"], megjelenitendo, key="tav_honnan")
    cel_opciok = [nev for nev in megjelenitendo if nev != valasztott_honnan_nev]
    if st.session_state.get("tav_hova") not in cel_opciok:
        st.session_state["tav_hova"] = cel_opciok[0] if cel_opciok else None
    with col4:
        valasztott_hova_nev = st.selectbox(t["hova"], cel_opciok, key="tav_hova")
    tav_honnan, tav_hova = varosok[valasztott_honnan_nev], varosok[valasztott_hova_nev]
    st.markdown("<br>", unsafe_allow_html=True)
    if not st.button(t["gomb"], key="gomb_tav"):
        return
    st.markdown("---")
    if tav_honnan == tav_hova:
        st.warning(t["hiba_ugyanaz"])
        return
    most_perc = aktualis_perc_most()
    talalatok = [j for j in rendszer.jaratok if j.tipus in ["Busz", "Vonat"] and j.honnan == tav_honnan and j.hova == tav_hova]
    megjelenit_utvonal_fejlec(
        cimke=t["talalat"],
        honnan=valasztott_honnan_nev,
        hova=valasztott_hova_nev,
        honnan_cimke=t["indulas_cimke"],
        hova_cimke=t["cel_cimke"],
        kozlekedes_ikon="",
    )
    buszok = [j for j in talalatok if j.tipus == "Busz"]
    vonatok = [j for j in talalatok if j.tipus == "Vonat"]
    if not (buszok or vonatok):
        st.info(t["nincs_semmi"])
        kiir_frissitesi_datum("tavolsagi", t)
        return
    if buszok:
        st.markdown(f"#### {t['buszok']}")
        zold_busz_indexek = sorted(kovetkezo_5_index_keszlet([b.indulas for b in buszok], most_perc))
        zold_busz_set = set(zold_busz_indexek)
        sorok_b, narancs_indexek, szurke_busz_indexek = [], [], []
        van_hetvegi_busz = False
        for idx, b in enumerate(buszok):
            nincs_hetvegen = nem_kozlekedik_hetvegen_jarat(b)
            elment = mar_elment_e(b.indulas, most_perc)
            zold = idx in zold_busz_set
            if nincs_hetvegen:
                van_hetvegi_busz = True
            if elment:
                szurke_busz_indexek.append(idx)
                alap = t["mar_elment"]
            elif zold:
                alap = formaz_hatralevo_ido(b.indulas, most_perc, nyelv)
            else:
                alap = fordit_megjegyzest(b.megjegyzes, t)
            if nincs_hetvegen and not elment:
                narancs_indexek.append(idx)
            megj_ertek = formaz_hetvegi_megjegyzes(alap, nincs_hetvegen, elment, zold, t)
            sorok_b.append({"Járat": b.jaratszam, t["indulas_szoveg"]: normalizal_ido(b.indulas), t["megjegyzes"]: megj_ertek})
        st.dataframe(
            formaz_menetrend_tabla(
                pd.DataFrame(sorok_b),
                szurke_indexek=szurke_busz_indexek,
                narancs_indexek=narancs_indexek,
                zold_indexek=zold_busz_indexek,
            ),
            use_container_width=True,
            hide_index=True,
        )
        if van_hetvegi_busz:
            megjelenit_narancs_jelmagyarazat(t["hetvegi_magyarazat"])
    else:
        st.write(t["nincs_busz"])
    if vonatok:
        st.markdown(f"#### {t['vonatok']}")
        zold_vonat_indexek = sorted(kovetkezo_5_index_keszlet([v.indulas for v in vonatok], most_perc))
        zold_vonat_set = set(zold_vonat_indexek)
        szurke_vonat_indexek, narancs_vonat_indexek, sorok_v = [], [], []
        van_hetvegi_vonat = False
        for idx, v in enumerate(vonatok):
            nincs_hetvegen = nem_kozlekedik_hetvegen_jarat(v)
            elment = mar_elment_e(v.indulas, most_perc)
            zold = idx in zold_vonat_set
            if nincs_hetvegen:
                van_hetvegi_vonat = True
            if elment:
                szurke_vonat_indexek.append(idx)
                alap = t["mar_elment"]
            elif zold:
                alap = formaz_hatralevo_ido(v.indulas, most_perc, nyelv)
            else:
                alap = fordit_megjegyzest(v.megjegyzes, t)
            if nincs_hetvegen and not elment:
                narancs_vonat_indexek.append(idx)
            megj_ertek = formaz_hetvegi_megjegyzes(alap, nincs_hetvegen, elment, zold, t)
            sorok_v.append({"Járat": v.jaratszam, t["indulas_szoveg"]: normalizal_ido(v.indulas), t["megjegyzes"]: megj_ertek})
        st.dataframe(
            formaz_menetrend_tabla(
                pd.DataFrame(sorok_v),
                szurke_indexek=szurke_vonat_indexek,
                narancs_indexek=narancs_vonat_indexek,
                zold_indexek=zold_vonat_indexek,
            ),
            use_container_width=True,
            hide_index=True,
        )
        if van_hetvegi_vonat:
            megjelenit_narancs_jelmagyarazat(t["hetvegi_magyarazat"])
    else:
        st.write(t["nincs_vonat"])
    kiir_frissitesi_datum("tavolsagi", t)


def render_szentgyorgy(t: dict, nyelv: str) -> None:
    megjelenit_cim_cimerrel(t["szentgyorgy_cim"], "sf_cimer.png")
    st.caption(t["szentgyorgy_alcim"])
    statusz = st.session_state.pop("multitrans_statusz", None)
    if statusz:
        if statusz["ok"]:
            st.success(statusz["uzenet"])
        else:
            st.error(statusz["uzenet"])
            if statusz.get("reszlet"):
                st.caption(statusz["reszlet"])
    megjelenit_apk_kartya(t["apk_cim"], t["apk_leiras"])
    admin_engedelyezve = admin_frissites_engedelyezve_e()
    cols = st.columns([0.1, 0.3, 0.34, 0.16, 0.1]) if admin_engedelyezve else st.columns([0.25, 0.5, 0.25])
    with cols[1]:
        if os.path.exists(APK_FILENAME):
            with open(APK_FILENAME, "rb") as apk_file:
                st.download_button(
                    label=t["apk_gomb"],
                    data=apk_file,
                    file_name=APK_FILENAME,
                    mime="application/vnd.android.package-archive",
                    key="btn_download_apk_local",
                    use_container_width=True,
                )
        else:
            st.link_button(t["apk_gomb"], APK_URL, use_container_width=True)
    if admin_engedelyezve:
        with cols[2]:
            extrage_utvonal = os.path.join(os.path.dirname(os.path.abspath(__file__)), "extrage.py")
            if st.button(t["frissites_multitrans_gomb"], key="btn_frissites_multitrans", use_container_width=True):
                if not os.path.exists(extrage_utvonal):
                    st.session_state["multitrans_statusz"] = {
                        "ok": False,
                        "uzenet": f"{t['frissites_hiba']} (`extrage.py` nem található)",
                        "reszlet": "",
                    }
                    st.rerun()
                with st.spinner(t["frissites_folyamatban"]):
                    eredmeny = subprocess.run(
                        [sys.executable, extrage_utvonal],
                        cwd=os.path.dirname(os.path.abspath(__file__)),
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )
                most = most_helyi_ido()
                ido_most = most.strftime("%H:%M:%S")
                if eredmeny.returncode == 0 and os.path.exists(JSON_FILENAME):
                    st.session_state["frissitett_datumok"]["szentgyorgy"] = most.strftime("%Y-%m-%d %H:%M")
                    st.session_state["multitrans_statusz"] = {
                        "ok": True,
                        "uzenet": f"{t['frissites_sikeres']} ({ido_most})",
                        "reszlet": "",
                    }
                else:
                    st.session_state["multitrans_statusz"] = {
                        "ok": False,
                        "uzenet": f"{t['frissites_hiba']} ({ido_most})",
                        "reszlet": (eredmeny.stderr or "").strip(),
                    }
                st.rerun()
        with cols[3]:
            if st.button(t["elrejtes_gomb"], key="btn_elrejt_multitrans", use_container_width=True):
                st.session_state["multitrans_admin_feloldva"] = False
                st.rerun()
    beallitott_pin = admin_pin_ertek()
    if beallitott_pin and not admin_engedelyezve:
        _, pin_col, _ = st.columns([0.3, 0.4, 0.3])
        with pin_col:
            with st.expander("🔐", expanded=False):
                megadott_pin = st.text_input(
                    "PIN",
                    type="password",
                    key="multitrans_admin_pin_input",
                    label_visibility="collapsed",
                    placeholder="PIN",
                )
                if megadott_pin:
                    if megadott_pin == beallitott_pin:
                        st.session_state["multitrans_admin_feloldva"] = True
                        st.rerun()
                    st.error(t["hibas_pin"])
    st.markdown("<br>", unsafe_allow_html=True)

    multitrans_adatok = adatok_betoltese_multitrans()
    all_stations = sorted({s["hu"] for s in multitrans_adatok if "hu" in s})
    all_destinations = sorted({line["dest"] for s in multitrans_adatok for line in s.get("lines", []) if "dest" in line})
    col5, col6 = st.columns(2)
    with col5:
        st.markdown(f"**{t['honnan']}**")
        szentgyorgy_honnan = st.selectbox(
            "Válaszd ki a megállót",
            all_stations,
            key="select_honnan_st",
            label_visibility="collapsed",
        )
    with col6:
        st.markdown(f"**{t['hova']}**")
        szentgyorgy_hova = st.selectbox(
            "Válaszd ki a célállomást",
            all_destinations,
            key="select_hova_st",
            label_visibility="collapsed",
        )

    if not szentgyorgy_honnan or not szentgyorgy_hova:
        st.info(t["nincs_semmi"])
        kiir_frissitesi_datum("szentgyorgy", t)
        return

    if not st.button(t["gomb"], key="gomb_szentgyorgy"):
        return
    st.markdown("---")
    if szentgyorgy_honnan == szentgyorgy_hova:
        st.warning(t["hiba_ugyanaz"])
        return
    now = most_helyi_ido()
    most_perc = now.hour * 60 + now.minute
    is_weekend = now.weekday() >= 5
    talalatok = []
    for station in multitrans_adatok:
        if station.get("hu", "").lower() != szentgyorgy_honnan.lower():
            continue
        for line in station.get("lines", []):
            dest_name = line.get("dest", "")
            if szentgyorgy_hova.lower() not in dest_name.lower():
                continue
            for orare in line.get("orare", []):
                title = orare.get("title", "")
                title_low = title.lower()
                if is_weekend and "szombat" not in title_low and "sâmbătă" not in title_low:
                    continue
                if not is_weekend and "munkanapok" not in title_low and "zile lucrătoare" not in title_low:
                    continue
                nincs_hetvegen = multitrans_hetvegi_korlatozott_e(title)
                for row in orare.get("rows", []):
                    for perc in row.get("m", []) if hasattr(row, "get") else []:
                        ido_norm = normalizal_ido(f"{str(row.get('h')).zfill(2)}:{str(perc).zfill(2)}")
                        talalatok.append({
                            "vonal": str(line.get("num", "")),
                            "cel": dest_name,
                            "indulas": ido_norm,
                            "elment": mar_elment_e(ido_norm, most_perc),
                            "nincs_hetvegen": nincs_hetvegen,
                        })
    talalatok.sort(key=lambda x: ido_perc(x["indulas"]))
    megjelenit_utvonal_fejlec(
        cimke=t["talalat"],
        honnan=szentgyorgy_honnan,
        hova=szentgyorgy_hova,
        honnan_cimke=t["indulas_cimke"],
        hova_cimke=t["cel_cimke"],
        kozlekedes_ikon="🚌",
    )
    if talalatok:
        st.markdown(f"**{t['talalatok_szama']}:** {len(talalatok)}")
        zold_idx = sorted(kovetkezo_5_index_keszlet([j["indulas"] for j in talalatok], most_perc))
        zold_set = set(zold_idx)
        szurke_idx, narancs_idx, df_multi_sorok = [], [], []
        van_hetvegi_jelzes = False
        for idx, j in enumerate(talalatok):
            elment = j["elment"]
            nincs_hetvegen = j["nincs_hetvegen"]
            zold = idx in zold_set
            if nincs_hetvegen:
                van_hetvegi_jelzes = True
            if elment:
                szurke_idx.append(idx)
                alap = t["mar_elment"]
            elif zold:
                alap = formaz_hatralevo_ido(j["indulas"], most_perc, nyelv)
            else:
                alap = "-"
            if nincs_hetvegen and not elment:
                narancs_idx.append(idx)
            df_multi_sorok.append({
                t["indulas_szoveg"]: j["indulas"],
                t["vonal"]: j["vonal"],
                t["celallomas"]: j["cel"],
                t["megjegyzes"]: formaz_hetvegi_megjegyzes(alap, nincs_hetvegen, elment, zold, t),
            })
        st.dataframe(
            formaz_menetrend_tabla(
                pd.DataFrame(df_multi_sorok),
                szurke_indexek=szurke_idx,
                narancs_indexek=narancs_idx,
                zold_indexek=zold_idx,
            ),
            use_container_width=True,
            hide_index=True,
        )
        if van_hetvegi_jelzes:
            megjelenit_narancs_jelmagyarazat(t["hetvegi_magyarazat"])
        kiir_frissitesi_datum("szentgyorgy", t)
        return
    st.info(t["nincs_ma_jarat"])
    atszallasok = []
    for s1 in multitrans_adatok:
        if s1.get("hu", "").lower() != szentgyorgy_honnan.lower():
            continue
        for l1 in s1.get("lines", []):
            koztes = l1.get("dest", "")
            if koztes.lower() == szentgyorgy_hova.lower():
                continue
            for s2 in multitrans_adatok:
                if s2.get("hu", "").lower() != koztes.lower():
                    continue
                for l2 in s2.get("lines", []):
                    if szentgyorgy_hova.lower() not in l2.get("dest", "").lower():
                        continue
                    for o1 in l1.get("orare", []):
                        o1_korlatozott = multitrans_hetvegi_korlatozott_e(o1.get("title", ""))
                        for r1 in o1.get("rows", []):
                            for p1 in r1.get("m", []):
                                t1 = normalizal_ido(f"{str(r1.get('h')).zfill(2)}:{str(p1).zfill(2)}")
                                for o2 in l2.get("orare", []):
                                    o2_korlatozott = multitrans_hetvegi_korlatozott_e(o2.get("title", ""))
                                    for r2 in o2.get("rows", []):
                                        for p2 in r2.get("m", []):
                                            t2 = normalizal_ido(f"{str(r2.get('h')).zfill(2)}:{str(p2).zfill(2)}")
                                            if ido_perc(t2) >= ido_perc(t1) + 5:
                                                atszallasok.append({
                                                    "1. Indulás": t1,
                                                    "Vonal 1": str(l1.get("num", "")),
                                                    "Átszállási hely": koztes,
                                                    "2. Indulás": t2,
                                                    "Vonal 2": str(l2.get("num", "")),
                                                    "Célállomás": l2.get("dest", ""),
                                                    "elment": mar_elment_e(t1, most_perc),
                                                    "nincs_hetvegen": o1_korlatozott or o2_korlatozott,
                                                })
    if atszallasok:
        atszallasok.sort(key=lambda x: ido_perc(x["1. Indulás"]))
        unique_atszallasok, latott = [], set()
        for item in atszallasok:
            kulcs = (
                item["1. Indulás"],
                item["Vonal 1"],
                item["Átszállási hely"],
                item["2. Indulás"],
                item["Vonal 2"],
                item["Célállomás"],
            )
            if kulcs not in latott:
                latott.add(kulcs)
                unique_atszallasok.append(item)
        zold_atsz = sorted(kovetkezo_5_index_keszlet([item["1. Indulás"] for item in unique_atszallasok], most_perc))
        zold_atsz_set = set(zold_atsz)
        szurke_atsz, narancs_atsz, forditott = [], [], []
        van_hetvegi_jelzes = False
        for idx, item in enumerate(unique_atszallasok):
            elment = item["elment"]
            nincs_hetvegen = item["nincs_hetvegen"]
            zold = idx in zold_atsz_set
            if nincs_hetvegen:
                van_hetvegi_jelzes = True
            if elment:
                szurke_atsz.append(idx)
                alap = t["mar_elment"]
            elif zold:
                alap = formaz_hatralevo_ido(item["1. Indulás"], most_perc, nyelv)
            else:
                alap = "-"
            if nincs_hetvegen and not elment:
                narancs_atsz.append(idx)
            forditott.append({
                t["atszallas_1_indulas"]: item["1. Indulás"],
                t["atszallas_vonal_1"]: item["Vonal 1"],
                t["atszallas_hely"]: item["Átszállási hely"],
                t["atszallas_2_indulas"]: item["2. Indulás"],
                t["atszallas_vonal_2"]: item["Vonal 2"],
                t["atszallas_celallomas"]: item["Célállomás"],
                t["megjegyzes"]: formaz_hetvegi_megjegyzes(alap, nincs_hetvegen, elment, zold, t),
            })
        st.markdown(f"#### {t['atszallas']}")
        st.dataframe(
            formaz_menetrend_tabla(
                pd.DataFrame(forditott),
                szurke_indexek=szurke_atsz,
                narancs_indexek=narancs_atsz,
                zold_indexek=zold_atsz,
            ),
            use_container_width=True,
            hide_index=True,
        )
        if van_hetvegi_jelzes:
            megjelenit_narancs_jelmagyarazat(t["hetvegi_magyarazat"])
    else:
        st.warning(t["nincs_atszallas"])
    kiir_frissitesi_datum("szentgyorgy", t)


def render_taxi(t: dict) -> None:
    st.subheader(t["taxi_cim"])
    st.caption(t["taxi_alcim"])

    varos_kulcsok = ["varos_kovaszna", "varos_kezdi", "varos_szentgyorgy"]
    varos_csoportok = [
        (kulcs, [item for item in TAXI_ADATOK if item["varos_kulcs"] == kulcs])
        for kulcs in varos_kulcsok
    ]
    varos_csoportok = [(kulcs, taxik) for kulcs, taxik in varos_csoportok if taxik]

    if not varos_csoportok:
        st.info(t["taxi_nincs_talalat"])
        return

    st.session_state.setdefault("taxi_kartya_idx", 0)
    idx = st.session_state["taxi_kartya_idx"] % len(varos_csoportok)
    st.session_state["taxi_kartya_idx"] = idx

    def _leptet_varost(irany: int) -> None:
        st.session_state["taxi_kartya_idx"] = (
            st.session_state["taxi_kartya_idx"] + irany
        ) % len(varos_csoportok)

    kulcs, taxik = varos_csoportok[idx]

    with st.container(key="taxi_city_card_wrap"):
        fej_cols = st.columns([0.09, 0.58, 0.09, 0.24], vertical_alignment="center")
        with fej_cols[0]:
            st.button(
                "‹",
                key="taxi_prev_btn",
                type="tertiary",
                use_container_width=True,
                help=t["taxi_elozo_varos"],
                on_click=_leptet_varost,
                args=(-1,),
            )
        with fej_cols[1]:
            st.markdown(
                f'<div class="taxi-city-title-inline">🚕 {t[kulcs]}'
                f'<span class="taxi-city-sub-inline"> · {len(taxik)} {t["taxi_elerhetoseg_db"]}</span></div>',
                unsafe_allow_html=True,
            )
        with fej_cols[2]:
            st.button(
                "›",
                key="taxi_next_btn",
                type="tertiary",
                use_container_width=True,
                help=t["taxi_kovetkezo_varos"],
                on_click=_leptet_varost,
                args=(1,),
            )
        with fej_cols[3]:
            st.markdown(
                f'<div class="taxi-city-counter-wrap"><span class="taxi-city-counter">{idx + 1} / {len(varos_csoportok)}</span></div>',
                unsafe_allow_html=True,
            )

        megjelenit_taxi_varos_lista(taxik)


def main() -> None:
    qp_lang = (st.query_params.get("lang") or "").strip().lower()
    kezdo_nyelv = NYELV_KODOK.get(qp_lang, "Magyar")

    st.set_page_config(
        page_title="Utazás",
        page_icon="✈️",
        layout="wide",
        initial_sidebar_state="collapsed" if mobil_latogato_e() else "expanded",
    )
    alkalmaz_stilus("style.css")
    st.session_state.setdefault("frissitett_datumok", {})
    json_ellenorzes_es_letoltes()

    if "nyelv_valaszto" not in st.session_state:
        st.session_state["nyelv_valaszto"] = kezdo_nyelv
    elif qp_lang in NYELV_KODOK and st.session_state["nyelv_valaszto"] != kezdo_nyelv:
        st.session_state["nyelv_valaszto"] = kezdo_nyelv

    if os.path.exists("Logo.jpeg"):
        try:
            st.sidebar.image("Logo.jpeg", use_container_width=True)
        except TypeError:
            st.sidebar.image("Logo.jpeg", use_column_width=True)
    st.sidebar.markdown("### 🌐 Nyelv / Limba / Language")
    valasztott_nyelv = st.sidebar.selectbox(
        "Nyelv",
        NYELVEK,
        key="nyelv_valaszto",
        label_visibility="collapsed",
    )

    aktiv_kod = NYELV_TO_KOD[valasztott_nyelv]
    if st.query_params.get("lang") != aktiv_kod:
        st.query_params["lang"] = aktiv_kod

    t = SZOTAR[valasztott_nyelv]
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"### {t['menu_cim']}")
    menu_opciok = {
        "tavolsagi": t["ful_tavolsagi"],
        "helyi": t["ful_helyi"],
        "szentgyorgy": t["ful_szentgyorgy"],
        "taxi": t["ful_taxi"],
    }
    valasztott_oldal = st.sidebar.radio(
        "Menü",
        options=list(menu_opciok.keys()),
        format_func=lambda k: menu_opciok[k],
        label_visibility="collapsed",
    )
    st.title(t["cim"])
    st.caption(t["alcim"])
    st.markdown("---")
    rendszer = UtazasiRendszer()
    if valasztott_oldal == "helyi":
        render_helyi(rendszer, t, valasztott_nyelv)
    elif valasztott_oldal == "tavolsagi":
        render_tavolsagi(rendszer, t, valasztott_nyelv)
    elif valasztott_oldal == "szentgyorgy":
        render_szentgyorgy(t, valasztott_nyelv)
    elif valasztott_oldal == "taxi":
        render_taxi(t)
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"### {t['urlap_cim']}")
    st.sidebar.write(t["urlap_szoveg"])
    st.sidebar.link_button(t["urlap_gomb"], "https://forms.gle/kCtmR8P4gRP7acGG7")


if __name__ == "__main__":
    main()