import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime
from dataclasses import dataclass
from typing import List
from zoneinfo import ZoneInfo
import streamlit as st
import pandas as pd

from megjelenes import (
    alkalmaz_stilus,
    formaz_menetrend_tabla,
    formaz_narancs_soros_tabla,
    megjelenit_apk_kartya,
    megjelenit_frissitesi_datum,
    megjelenit_narancs_jelmagyarazat,
    megjelenit_taxi_kartya,
)

HELYI_IDOZONA = ZoneInfo("Europe/Bucharest")


def most_helyi_ido() -> datetime:
    return datetime.now(HELYI_IDOZONA)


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


def mobil_latogato_e() -> bool:
    try:
        ua = (st.context.headers or {}).get("User-Agent", "").lower()
        return any(k in ua for k in ("iphone", "android", "mobile", "ipod"))
    except Exception:
        return False


st.set_page_config(
    page_title="Utazás",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed" if mobil_latogato_e() else "expanded",
)
alkalmaz_stilus("style.css")

# Saját frissítési dátumok menetrendenként (igény szerint szabadon módosíthatók)
MENETREND_DATUMOK = {
    "helyi": "2026-11-24",
    "tavolsagi": "2026-12-09",
    "szentgyorgy": "2026-11-24",
}

if "frissitett_datumok" not in st.session_state:
    st.session_state["frissitett_datumok"] = {}

szotar = {
    "Magyar": {
        "cim": "Tömegközlekedés",
        "alcim": "Kovászna — Kézdi — Szentgyörgy",
        "menu_cim": "🧭 Navigáció",
        "ful_helyi": "🚌 Kovásznai helyi járatok",
        "ful_tavolsagi": "🚆 Interurbán járatok (Kézdi / Szentgyörgy)",
        "ful_szentgyorgy": "🚌 Szentgyörgy (Multitrans)",
        "ful_taxi": "🚕 Taxi elérhetőségek",
        "kereses_fejlec": "🔍 Útvonal keresése",
        "honnan": "Honnan indulnál?",
        "hova": "Hova utaznál?",
        "gomb": "Járatok keresése",
        "hiba_ugyanaz": "Az indulási és az érkezési helyszín nem lehet azonos!",
        "talalat": "Találatok",
        "nincs_jarat": "Nem találtunk közvetlen járatot. Átszállásos lehetőségek:",
        "nincs_semmi": "Nem találtunk sem közvetlen, sem átszállásos járatot.",
        "buszok": "🚌 Buszjáratok",
        "vonatok": "🚆 Vonatjáratok",
        "nincs_busz": "Nincs elérhető busz.",
        "nincs_vonat": "Nincs elérhető vonat.",
        "indulas_szoveg": "Indulás",
        "megjegyzes": "Megjegyzés",
        "mar_elment": "Már elment",
        "csak_hetkoznap": "Csak hétköznap",
        "frissitve": "Frissítve",
        "nincs_hetvegen": "Nem közlekedik hétvégén és ünnepnapokon",
        "hetvegi_magyarazat": "🟠 Narancssárga sorok: ezek a Codreanu járatok nem közlekednek hétvégén, illetve ünnepnapokon.",
        "urlap_cim": "✈️ Új járat javaslása",
        "urlap_szoveg": "Hiányzó járatot találtál? Küldd el nekünk!",
        "urlap_gomb": "Beküldési űrlap",
        "szentgyorgy_cim": "Sepsiszentgyörgy Helyi Menetrend",
        "szentgyorgy_alcim": "Multitrans okos kereső (Időalapú rendezés)",
        "apk_cim": "📱 Android alkalmazás offline móddal",
        "apk_leiras": "A sepsiszentgyörgyi helyi járatok offline is böngészhetők telefonon a CVTravel Android appal.",
        "apk_gomb": "⬇️ Android alkalmazás letöltése",
        "frissites_sikeres": "A menetrend sikeresen frissítve!",
        "frissites_hiba": "Hiba történt a frissítés során.",
        "hibas_pin": "Fejlesztés alatt!",
        "elrejtes_gomb": "🔒 Elrejtés",
        "vonal": "Vonal",
        "celallomas": "Célállomás",
        "atszallas": "🔄 Átszállásos találatok",
        "kozvetlen": "✨ Közvetlen járatok",
        "nincs_ma_jarat": "A megadott útvonalra nincs közvetlen járat. Átszállásos lehetőségek:",
        "talalatok_szama": "Találatok száma",
        "szuro_honnan": "Szűrés / Keresés megállóra:",
        "szuro_hova": "Szűrés / Keresés célállomásra:",
        "szuro_from_placeholder": "Pl. Központ...",
        "szuro_to_placeholder": "Pl. Állomás...",
        "taxi_cim": "🚕 Helyi Taxi Elérhetőségek",
        "taxi_alcim": "Kattints a telefonszámra a közvetlen híváshoz",
        "taxi_varos_szuro": "Város kiválasztása:",
        "taxi_osszes_varos": "Összes város",
        "taxi_kereses": "Keresés név vagy telefonszám alapján:",
        "taxi_kereses_placeholder": "Pl. Capitaly, Tóth József, 0740...",
        "taxi_nincs_talalat": "Nincs a keresésnek megfelelő taxis elérhetőség.",
        "varos_kovaszna": "Kovászna",
        "varos_kezdi": "Kézdivásárhely",
        "varos_szentgyorgy": "Sepsiszentgyörgy",
        "frissites_multitrans_gomb": "🔄 Frissítés a Multitrans oldaláról",
        "frissites_folyamatban": "Adatok lekérése a Multitrans oldaláról...",
        "atszallas_1_indulas": "1. Indulás",
        "atszallas_vonal_1": "Vonal 1",
        "atszallas_hely": "Átszállási hely",
        "atszallas_2_indulas": "2. Indulás",
        "atszallas_vonal_2": "Vonal 2",
        "atszallas_celallomas": "Célállomás",
        "nincs_atszallas": "Nem található átszállásos útvonal sem.",
    },
    "Română": {
        "cim": "Transport public",
        "alcim": "Covasna — Târgu Secuiesc — Sfântu Gheorghe",
        "menu_cim": "🧭 Navigare",
        "ful_helyi": "🚌 Curse locale Covasna",
        "ful_tavolsagi": "🚆 Curse interurbane (Tg. Secuiesc / Sf. Gheorghe)",
        "ful_szentgyorgy": "🚌 Sf. Gheorghe (Multitrans)",
        "ful_taxi": "🚕 Contacte Taxi",
        "kereses_fejlec": "🔍 Căutare rute",
        "honnan": "Locație plecare:",
        "hova": "Locație destinație:",
        "gomb": "Caută curse",
        "hiba_ugyanaz": "Locația de plecare și cea de destinație nu pot fi identice!",
        "talalat": "Rezultate",
        "nincs_jarat": "Nu am găsit curse directe. Opțiuni cu schimb:",
        "nincs_semmi": "Nu am găsit nicio cursă directă sau cu schimb.",
        "buszok": "🚌 Curse de autobuz",
        "vonatok": "🚆 Curse de tren",
        "nincs_busz": "Nu există autobuze.",
        "nincs_vonat": "Nu există trenuri.",
        "indulas_szoveg": "Plecare",
        "megjegyzes": "Mențiune",
        "mar_elment": "Deja a plecat",
        "csak_hetkoznap": "Doar în zilele lucrătoare",
        "frissitve": "Actualizat la",
        "nincs_hetvegen": "Nu circulă în weekend și de sărbători legale",
        "hetvegi_magyarazat": "🟠 Rândurile portocalii: aceste curse Codreanu nu circulă în weekend și de sărbători legale.",
        "urlap_cim": "✈️ Propune o cursă",
        "urlap_szoveg": "Ai găsit o cursă lipsă? Trimite-o!",
        "urlap_gomb": "Formular trimitere",
        "szentgyorgy_cim": "Orar Local Sfântu Gheorghe",
        "szentgyorgy_alcim": "Orar Multitrans căutare inteligentă",
        "apk_cim": "📱 Aplicație Android cu mod offline",
        "apk_leiras": "Poți consulta cursele locale din Sfântu Gheorghe și offline cu aplicația Android CVTravel.",
        "apk_gomb": "⬇️ Descarcă aplicația Android",
        "frissites_sikeres": "Orarul a fost actualizat cu succes!",
        "frissites_hiba": "Eroare la actualizare.",
        "hibas_pin": "In dezvoltare!",
        "elrejtes_gomb": "🔒 Ascunde",
        "vonal": "Linie",
        "celallomas": "Destinație",
        "atszallas": "🔄 Rute cu schimb",
        "kozvetlen": "✨ Curse directe",
        "nincs_ma_jarat": "Nu există curse directe. Opțiuni cu schimb:",
        "talalatok_szama": "Număr de rezultate",
        "szuro_honnan": "Filtrare stație plecare:",
        "szuro_hova": "Filtrare destinație:",
        "szuro_from_placeholder": "Ex. Centru...",
        "szuro_to_placeholder": "Ex. Gară...",
        "taxi_cim": "🚕 Contacte Taxi Locale",
        "taxi_alcim": "Apasă pe numărul de telefon pentru apelare directă",
        "taxi_varos_szuro": "Selectează orașul:",
        "taxi_osszes_varos": "Toate orașele",
        "taxi_kereses": "Caută după nume sau număr de telefon:",
        "taxi_kereses_placeholder": "Ex. Capitaly, Tóth József, 0740...",
        "taxi_nincs_talalat": "Nu s-au găsit contacte taxi pentru căutarea ta.",
        "varos_kovaszna": "Covasna",
        "varos_kezdi": "Târgu Secuiesc",
        "varos_szentgyorgy": "Sfântu Gheorghe",
        "frissites_multitrans_gomb": "🔄 Actualizare de pe site-ul Multitrans",
        "frissites_folyamatban": "Se preiau datele de pe site-ul Multitrans...",
        "atszallas_1_indulas": "1. Plecare",
        "atszallas_vonal_1": "Linia 1",
        "atszallas_hely": "Loc de schimb",
        "atszallas_2_indulas": "2. Plecare",
        "atszallas_vonal_2": "Linia 2",
        "atszallas_celallomas": "Destinație",
        "nincs_atszallas": "Nu s-a găsit nicio rută cu schimb.",
    },
    "English": {
        "cim": "Public transportation",
        "alcim": "Covasna — Târgu Secuiesc — Sfântu Gheorghe",
        "menu_cim": "🧭 Navigation",
        "ful_helyi": "🚌 Covasna Local Buses",
        "ful_tavolsagi": "🚆 Intercity Rides (Târgu Secuiesc / Sf. Gheorghe)",
        "ful_szentgyorgy": "🚌 Sf. Gheorghe Local (Multitrans)",
        "ful_taxi": "🚕 Taxi Contacts",
        "kereses_fejlec": "🔍 Search Routes",
        "honnan": "Departure location:",
        "hova": "Destination location:",
        "gomb": "Search Rides",
        "hiba_ugyanaz": "Departure and destination locations cannot be the same!",
        "talalat": "Results",
        "nincs_jarat": "No direct rides found. Options with transfer:",
        "nincs_semmi": "No direct or connecting rides found.",
        "buszok": "🚌 Bus Services",
        "vonatok": "🚆 Train Services",
        "nincs_busz": "No buses available.",
        "nincs_vonat": "No trains available.",
        "indulas_szoveg": "Departure",
        "megjegyzes": "Note",
        "mar_elment": "Allready gone",
        "csak_hetkoznap": "Weekdays only",
        "frissitve": "Updated",
        "nincs_hetvegen": "Does not operate on weekends and public holidays",
        "hetvegi_magyarazat": "🟠 Orange rows: these Codreanu services do not operate on weekends or public holidays.",
        "urlap_cim": "✈️ Propose a ride",
        "urlap_szoveg": "Found a missing ride? Send it to us!",
        "urlap_gomb": "Submit Form",
        "szentgyorgy_cim": "Sfântu Gheorghe Local Schedule",
        "szentgyorgy_alcim": "Multitrans smart search",
        "apk_cim": "📱 Android App with Offline Mode",
        "apk_leiras": "Browse Sfântu Gheorghe local transit offline on your phone using the CVTravel Android app.",
        "apk_gomb": "⬇️ Download Android app",
        "frissites_sikeres": "Schedule successfully updated!",
        "frissites_hiba": "Error updating data.",
        "hibas_pin": "Under construction!",
        "elrejtes_gomb": "🔒 Hide",
        "vonal": "Line",
        "celallomas": "Destination",
        "atszallas": "🔄 Connecting routes",
        "kozvetlen": "✨ Direct rides",
        "nincs_ma_jarat": "No direct rides. Options with transfer:",
        "talalatok_szama": "Number of results",
        "szuro_honnan": "Filter departure station:",
        "szuro_hova": "Filter destination:",
        "szuro_from_placeholder": "E.g. Center...",
        "szuro_to_placeholder": "E.g. Station...",
        "taxi_cim": "🚕 Local Taxi Contacts",
        "taxi_alcim": "Tap a phone number to call directly",
        "taxi_varos_szuro": "Select city:",
        "taxi_osszes_varos": "All cities",
        "taxi_kereses": "Search by name or phone number:",
        "taxi_kereses_placeholder": "E.g. Capitaly, Tóth József, 0740...",
        "taxi_nincs_talalat": "No matching taxi contacts found.",
        "varos_kovaszna": "Covasna",
        "varos_kezdi": "Târgu Secuiesc",
        "varos_szentgyorgy": "Sfântu Gheorghe",
        "frissites_multitrans_gomb": "🔄 Update from Multitrans website",
        "frissites_folyamatban": "Fetching data from Multitrans website...",
        "atszallas_1_indulas": "1. Departure",
        "atszallas_vonal_1": "Line 1",
        "atszallas_hely": "Transfer stop",
        "atszallas_2_indulas": "2. Departure",
        "atszallas_vonal_2": "Line 2",
        "atszallas_celallomas": "Destination",
        "nincs_atszallas": "No connecting route found either.",
    },
}


def fordit_megjegyzest(megj: str) -> str:
    if not megj:
        return "-"
    if megj.strip().lower() == "csak hétköznap":
        return t["csak_hetkoznap"]
    return megj


tavolsagi_helyszinek = {
    "Magyar": {"Kovászna": "Kovászna", "Kézdivásárhely": "Kézdi", "Sepsiszentgyörgy": "Szentgyörgy"},
    "Română": {"Covasna": "Kovászna", "Târgu Secuiesc": "Kézdi", "Sfântu Gheorghe": "Szentgyörgy"},
    "English": {"Covasna": "Kovászna", "Târgu Secuiesc": "Kézdi", "Sfântu Gheorghe": "Szentgyörgy"},
}

helyi_helyszinek = ["Centru", "Voinesti", "Gara"]

helyi_helyszin_forditasok = {
    "Magyar": {
        "Centru": "Városközpont - Gábor Áron utca",
        "Voinesti": "Vajnafalva - Mihai Eminescu utca",
        "Gara": "Vasutállomás - Állomás utca",
    },
    "Română": {
        "Centru": "Centru - str. Gábor Áron",
        "Voinesti": "Voinesti - Spitalul de cardiologie - str. Mihai Eminescu",
        "Gara": "Gara CFR - str. Garii",
    },
    "English": {
        "Centru": "City center",
        "Voinesti": "Voinesti - Cardiology Hospital - Mihai Eminescu Street",
        "Gara": "Train Station",
    },
}


def helyi_nev(kulcs: str, nyelv: str) -> str:
    return helyi_helyszin_forditasok.get(nyelv, helyi_helyszin_forditasok["Magyar"]).get(kulcs, kulcs)


taxi_adatok = [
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

# Hétvégén és ünnepnapokon közlekedő Codreanu járatok (normalizált HH:MM formátumban)
CODREANU_HETVEGI_IDOPONTOK = {
    ("Kovászna", "Szentgyörgy"): {"06:00", "10:00", "17:00"},
    ("Szentgyörgy", "Kovászna"): {"08:45", "12:45", "18:00"},
}


def normalizal_ido(ido_str: str) -> str:
    try:
        reszek = ido_str.strip().split(":")
        return f"{int(reszek[0]):02d}:{int(reszek[1]):02d}"
    except Exception:
        return ido_str.strip()


def nem_kozlekedik_hetvegen_es_unnepnapokon(honnan: str, hova: str, jaratszam: str, indulas: str) -> bool:
    if jaratszam.strip().lower() != "codreanu":
        return False
    engedelyezett = CODREANU_HETVEGI_IDOPONTOK.get((honnan, hova))
    if engedelyezett is None:
        return False
    return normalizal_ido(indulas) not in engedelyezett


def kiir_frissitesi_datum(menetrend_kulcs: str):
    datum = st.session_state.get("frissitett_datumok", {}).get(menetrend_kulcs) or MENETREND_DATUMOK.get(
        menetrend_kulcs, ""
    )
    megjelenit_frissitesi_datum(datum, t["frissitve"])


# --- OLDALSÁV (SIDEBAR) ---
if os.path.exists("Logo.jpeg"):
    try:
        st.sidebar.image("Logo.jpeg", use_container_width=True)
    except TypeError:
        st.sidebar.image("Logo.jpeg", use_column_width=True)
st.sidebar.markdown("### 🌐 Nyelv / Limba / Language")
valasztott_nyelv = st.sidebar.selectbox("Nyelv", ["Magyar", "Română", "English"], label_visibility="collapsed")
t = szotar[valasztott_nyelv]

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

aktualis_tavolsagi_varosok = tavolsagi_helyszinek[valasztott_nyelv]
megjelenitendo_tavolsagi = list(aktualis_tavolsagi_varosok.keys())


@dataclass
class Jarat:
    tipus: str
    honnan: str
    hova: str
    jaratszam: str
    indulas: str
    megjegyzes: str = ""

    @classmethod
    def from_dict(cls, data):
        return cls(**data)


class UtazasiRendszer:
    FAJL_NEV = "jaratok.json"

    def __init__(self):
        self.jaratok: List[Jarat] = []
        self.adatok_betoltese()
        self.helyi_jaratok_hozzaadasa()

    def adatok_betoltese(self):
        try:
            with open(self.FAJL_NEV, "r", encoding="utf-8") as f:
                adatok = json.load(f)
                self.jaratok = [Jarat.from_dict(d) for d in adatok if d.get("tipus") in ["Busz", "Vonat"]]
        except FileNotFoundError:
            self.jaratok = []

    def helyi_jaratok_hozzaadasa(self):
        helyi_adatok = [
            ("Centru", "Voinesti", [
                ("6:00", ""), ("6:50", ""), ("7:20", ""), ("7:50", ""), ("9:00", ""),
                ("10:10", ""), ("10:40", ""), ("11:15", ""), ("11:35", ""), ("12:30", "Csak hétköznap"),
                ("13:25", ""), ("14:00", ""), ("14:45", "Csak hétköznap"), ("15:30", ""),
                ("16:10", ""), ("17:30", ""), ("18:40", ""), ("20:40", ""),
            ]),
            ("Centru", "Gara", [
                ("6:30", ""), ("8:30", ""), ("11:55", ""), ("15:10", ""),
                ("17:15", ""), ("18:20", ""), ("20:10", ""),
            ]),
            ("Voinesti", "Centru", [
                ("6:15", ""), ("7:35", ""), ("8:10", ""), ("9:15", ""), ("10:20", ""),
                ("10:55", ""), ("11:25", ""), ("11:45", ""), ("12:40", "Csak hétköznap"),
                ("13:40", ""), ("14:20", ""), ("15:00", "Csak hétköznap"), ("15:45", ""),
                ("16:20", ""), ("17:45", ""), ("18:50", ""), ("20:50", ""),
            ]),
            ("Gara", "Centru", [
                ("6:45", ""), ("8:50", ""), ("12:10", ""), ("15:25", ""),
                ("16:00", "Csak hétköznap"), ("17:25", ""), ("18:35", ""), ("20:25", ""),
            ]),
        ]

        for honnan, hova, lista in helyi_adatok:
            for idx, (ido, megj) in enumerate(lista, 1):
                self.jaratok.append(Jarat(
                    tipus="Helyi Busz",
                    honnan=honnan,
                    hova=hova,
                    jaratszam=f"Helyi-{idx:02d}",
                    indulas=ido,
                    megjegyzes=megj,
                ))


JSON_URL = "https://raw.githubusercontent.com/picasso2010/CVTravel/main/multitrans_tiszta.json"
JSON_FILENAME = "multitrans_tiszta.json"
APK_URL = "https://raw.githubusercontent.com/picasso2010/CVTravel/main/cvtravel.apk"
APK_FILENAME = "cvtravel.apk"


def json_ellenorzes_es_letoltes():
    if not os.path.exists(JSON_FILENAME):
        try:
            urllib.request.urlretrieve(JSON_URL, JSON_FILENAME)
        except Exception:
            pass


json_ellenorzes_es_letoltes()


def adatok_betoltese_multitrans():
    try:
        with open(JSON_FILENAME, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


st.title(t["cim"])
st.caption(t["alcim"])
st.markdown("---")

rendszer = UtazasiRendszer()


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


# --- 1. NÉZET: HELYI JÁRATOK (Kovászna) ---
if valasztott_oldal == "helyi":
    st.subheader(t["ful_helyi"])
    col1, col2 = st.columns(2)
    with col1:
        helyi_honnan = st.selectbox(
            t["honnan"],
            helyi_helyszinek,
            format_func=lambda k: helyi_nev(k, valasztott_nyelv),
            key="helyi_honnan",
        )
    with col2:
        helyi_hova = st.selectbox(
            t["hova"],
            helyi_helyszinek,
            format_func=lambda k: helyi_nev(k, valasztott_nyelv),
            key="helyi_hova",
            index=1,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button(t["gomb"], key="gomb_helyi"):
        st.markdown("---")
        if helyi_honnan == helyi_hova:
            st.warning(t["hiba_ugyanaz"])
        else:
            most_perc = aktualis_perc_most()
            talalatok = [
                j for j in rendszer.jaratok
                if j.tipus == "Helyi Busz" and j.honnan == helyi_honnan and j.hova == helyi_hova
            ]
            honnan_megjelenitett = helyi_nev(helyi_honnan, valasztott_nyelv)
            hova_megjelenitett = helyi_nev(helyi_hova, valasztott_nyelv)
            st.markdown(f"### {t['talalat']}: `{honnan_megjelenitett}` ➔ `{hova_megjelenitett}`")

            if talalatok:
                st.markdown(f"#### {t['kozvetlen']}")
                df_data = []
                szurke_indexek = []
                for idx, b in enumerate(talalatok):
                    elment = mar_elment_e(b.indulas, most_perc)
                    if elment:
                        szurke_indexek.append(idx)
                    df_data.append({
                        t["indulas_szoveg"]: normalizal_ido(b.indulas),
                        t["megjegyzes"]: t["mar_elment"] if elment else fordit_megjegyzest(b.megjegyzes),
                    })
                styled_df_helyi = formaz_menetrend_tabla(pd.DataFrame(df_data), szurke_indexek=szurke_indexek)
                st.dataframe(styled_df_helyi, use_container_width=True, hide_index=True)
                kiir_frissitesi_datum("helyi")
            else:
                atszallasok = []
                szurke_atszallas_indexek = []
                elso_lab = [j for j in rendszer.jaratok if j.tipus == "Helyi Busz" and j.honnan == helyi_honnan]
                for j1 in elso_lab:
                    kozos_megallo = j1.hova
                    if kozos_megallo != helyi_hova:
                        masodik_lab = [
                            j for j in rendszer.jaratok
                            if j.tipus == "Helyi Busz" and j.honnan == kozos_megallo and j.hova == helyi_hova
                        ]
                        for j2 in masodik_lab:
                            if ido_perc(j2.indulas) >= ido_perc(j1.indulas) + 5:
                                elment = mar_elment_e(j1.indulas, most_perc)
                                sor_idx = len(atszallasok)
                                if elment:
                                    szurke_atszallas_indexek.append(sor_idx)
                                    megj_szoveg = t["mar_elment"]
                                else:
                                    megj_lista = [
                                        m for m in [fordit_megjegyzest(j1.megjegyzes), fordit_megjegyzest(j2.megjegyzes)]
                                        if m != "-"
                                    ]
                                    megj_szoveg = " / ".join(megj_lista) if megj_lista else "-"
                                atszallasok.append({
                                    "1. Indulás": normalizal_ido(j1.indulas),
                                    "1. Járat": j1.jaratszam,
                                    "Átszállás": helyi_nev(kozos_megallo, valasztott_nyelv),
                                    "2. Indulás": normalizal_ido(j2.indulas),
                                    "2. Járat": j2.jaratszam,
                                    t["megjegyzes"]: megj_szoveg,
                                })

                if atszallasok:
                    st.info(t["nincs_jarat"])
                    st.markdown(f"#### {t['atszallas']}")
                    styled_atszallas = formaz_menetrend_tabla(
                        pd.DataFrame(atszallasok), szurke_indexek=szurke_atszallas_indexek
                    )
                    st.dataframe(styled_atszallas, use_container_width=True, hide_index=True)
                    kiir_frissitesi_datum("helyi")
                else:
                    st.info(t["nincs_semmi"])
                    kiir_frissitesi_datum("helyi")

# --- 2. NÉZET: TÁVOLSÁGI / INTERURBÁN JÁRATOK ---
elif valasztott_oldal == "tavolsagi":
    st.subheader(t["ful_tavolsagi"])
    col3, col4 = st.columns(2)
    with col3:
        valasztott_honnan_nev = st.selectbox(t["honnan"], megjelenitendo_tavolsagi, key="tav_honnan")
    with col4:
        valasztott_hova_nev = st.selectbox(
            t["hova"],
            megjelenitendo_tavolsagi,
            key="tav_hova",
            index=1 if len(megjelenitendo_tavolsagi) > 1 else 0,
        )

    tav_honnan = aktualis_tavolsagi_varosok[valasztott_honnan_nev]
    tav_hova = aktualis_tavolsagi_varosok[valasztott_hova_nev]

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button(t["gomb"], key="gomb_tav"):
        st.markdown("---")
        if tav_honnan == tav_hova:
            st.warning(t["hiba_ugyanaz"])
        else:
            most_perc = aktualis_perc_most()
            talalatok = [
                j for j in rendszer.jaratok
                if j.tipus in ["Busz", "Vonat"] and j.honnan == tav_honnan and j.hova == tav_hova
            ]
            st.markdown(f"### {t['talalat']}: `{valasztott_honnan_nev}` ➔ `{valasztott_hova_nev}`")

            buszok = [j for j in talalatok if j.tipus == "Busz"]
            vonatok = [j for j in talalatok if j.tipus == "Vonat"]

            if buszok or vonatok:
                if buszok:
                    st.markdown(f"#### {t['buszok']}")
                    van_narancs_busz = False
                    sorok_b = []
                    narancs_indexek = []
                    szurke_busz_indexek = []

                    for idx, b in enumerate(buszok):
                        nincs_hetvegen = nem_kozlekedik_hetvegen_es_unnepnapokon(
                            b.honnan, b.hova, b.jaratszam, b.indulas
                        )
                        elment = mar_elment_e(b.indulas, most_perc)

                        if nincs_hetvegen:
                            van_narancs_busz = True
                            narancs_indexek.append(idx)
                        if elment:
                            szurke_busz_indexek.append(idx)

                        if elment:
                            megj_ertek = t["mar_elment"]
                        elif nincs_hetvegen:
                            megj_ertek = t["nincs_hetvegen"]
                        else:
                            megj_ertek = fordit_megjegyzest(b.megjegyzes)

                        sorok_b.append({
                            "Járat": b.jaratszam,
                            t["indulas_szoveg"]: normalizal_ido(b.indulas),
                            t["megjegyzes"]: megj_ertek,
                        })

                    df_b = pd.DataFrame(sorok_b)
                    styled_df_b = formaz_menetrend_tabla(
                        df_b,
                        szurke_indexek=szurke_busz_indexek,
                        narancs_indexek=narancs_indexek,
                    )
                    st.dataframe(styled_df_b, use_container_width=True, hide_index=True)

                    if van_narancs_busz:
                        megjelenit_narancs_jelmagyarazat(t["hetvegi_magyarazat"])
                else:
                    st.write(t["nincs_busz"])

                if vonatok:
                    st.markdown(f"#### {t['vonatok']}")
                    sorok_v = []
                    szurke_vonat_indexek = []
                    for idx, v in enumerate(vonatok):
                        elment = mar_elment_e(v.indulas, most_perc)
                        if elment:
                            szurke_vonat_indexek.append(idx)
                        sorok_v.append({
                            "Járat": v.jaratszam,
                            t["indulas_szoveg"]: normalizal_ido(v.indulas),
                            t["megjegyzes"]: t["mar_elment"] if elment else fordit_megjegyzest(v.megjegyzes),
                        })
                    df_v = pd.DataFrame(sorok_v)
                    styled_df_v = formaz_menetrend_tabla(df_v, szurke_indexek=szurke_vonat_indexek)
                    st.dataframe(styled_df_v, use_container_width=True, hide_index=True)
                else:
                    st.write(t["nincs_vonat"])

                kiir_frissitesi_datum("tavolsagi")
            else:
                st.info(t["nincs_semmi"])
                kiir_frissitesi_datum("tavolsagi")

# --- 3. NÉZET: SEPSISZENTGYÖRGY MULTITRANS ---
elif valasztott_oldal == "szentgyorgy":
    st.subheader(t["szentgyorgy_cim"])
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
    if admin_engedelyezve:
        _, gomb_col1, gomb_col2, gomb_col3, _ = st.columns([0.1, 0.3, 0.34, 0.16, 0.1])
    else:
        _, gomb_col1, _ = st.columns([0.25, 0.5, 0.25])

    with gomb_col1:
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
        with gomb_col2:
            extrage_utvonal = os.path.join(os.path.dirname(os.path.abspath(__file__)), "extrage.py")
            if st.button(t["frissites_multitrans_gomb"], key="btn_frissites_multitrans", use_container_width=True):
                if not os.path.exists(extrage_utvonal):
                    st.session_state["multitrans_statusz"] = {
                        "ok": False,
                        "uzenet": f"{t['frissites_hiba']} (`extrage.py` nem található)",
                        "reszlet": "",
                    }
                    st.rerun()
                else:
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

        with gomb_col3:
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
                    else:
                        st.error(t["hibas_pin"])

    st.markdown("<br>", unsafe_allow_html=True)

    multitrans_adatok = adatok_betoltese_multitrans()

    all_stations = sorted(list(set(s["hu"] for s in multitrans_adatok if "hu" in s)))
    all_destinations = sorted(list(set(line["dest"] for s in multitrans_adatok for line in s.get("lines", []))))

    col5, col6 = st.columns(2)

    with col5:
        st.markdown(f"**{t['honnan']}**")
        szuro_from = st.text_input(
            t["szuro_honnan"],
            key=f"szuro_from_input_{valasztott_nyelv}",
            placeholder=t["szuro_from_placeholder"],
        )
        szurt_allomasok = (
            [stn for stn in all_stations if szuro_from.strip().lower() in stn.lower()]
            if szuro_from.strip()
            else all_stations
        )
        szentgyorgy_honnan = st.selectbox(
            "Válaszd ki a megállót",
            szurt_allomasok if szurt_allomasok else all_stations,
            key="select_honnan_st",
            label_visibility="collapsed",
        )

    with col6:
        st.markdown(f"**{t['hova']}**")
        szuro_to = st.text_input(
            t["szuro_hova"],
            key=f"szuro_to_input_{valasztott_nyelv}",
            placeholder=t["szuro_to_placeholder"],
        )
        szurt_celok = (
            [dst for dst in all_destinations if szuro_to.strip().lower() in dst.lower()]
            if szuro_to.strip()
            else all_destinations
        )
        szentgyorgy_hova = st.selectbox(
            "Válaszd ki a célállomást",
            szurt_celok if szurt_celok else all_destinations,
            key="select_hova_st",
            label_visibility="collapsed",
        )

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button(t["gomb"], key="gomb_szentgyorgy"):
        st.markdown("---")
        if szentgyorgy_honnan == szentgyorgy_hova:
            st.warning(t["hiba_ugyanaz"])
        else:
            now = most_helyi_ido()
            most_perc = now.hour * 60 + now.minute
            is_weekend = now.weekday() >= 5

            talalatok = []
            for station in multitrans_adatok:
                stn_name = station.get("hu", "")
                if stn_name.lower() == szentgyorgy_honnan.lower():
                    for line in station.get("lines", []):
                        dest_name = line.get("dest", "")
                        if szentgyorgy_hova.lower() in dest_name.lower():
                            vonal_szam = str(line.get("num", ""))

                            for orare in line.get("orare", []):
                                title = orare.get("title", "").lower()
                                if is_weekend and ("szombat" not in title and "sâmbătă" not in title):
                                    continue
                                if not is_weekend and ("munkanapok" not in title and "zile lucrătoare" not in title):
                                    continue

                                for row in orare.get("rows", []):
                                    ora = row.get("h")
                                    percek = row.get("m", []) if hasattr(row, "get") else []
                                    for perc in percek:
                                        jarat_idopont = f"{str(ora).zfill(2)}:{str(perc).zfill(2)}"
                                        elment = mar_elment_e(jarat_idopont, most_perc)
                                        talalatok.append({
                                            "vonal": vonal_szam,
                                            "cel": dest_name,
                                            "indulas": normalizal_ido(jarat_idopont),
                                            "elment": elment,
                                        })

            talalatok = sorted(talalatok, key=lambda x: ido_perc(x["indulas"]))

            st.markdown(f"### {t['talalat']}: `{szentgyorgy_honnan}` ➔ `{szentgyorgy_hova}`")

            if talalatok:
                st.markdown(f"**{t['talalatok_szama']}:** {len(talalatok)}")
                szurke_szentgyorgy_indexek = [idx for idx, j in enumerate(talalatok) if j["elment"]]
                df_multi = pd.DataFrame([
                    {
                        t["indulas_szoveg"]: j["indulas"],
                        t["vonal"]: j["vonal"],
                        t["celallomas"]: j["cel"],
                        t["megjegyzes"]: t["mar_elment"] if j["elment"] else "-",
                    }
                    for j in talalatok
                ])
                styled_multi = formaz_menetrend_tabla(df_multi, szurke_indexek=szurke_szentgyorgy_indexek)
                st.dataframe(styled_multi, use_container_width=True, hide_index=True)
                kiir_frissitesi_datum("szentgyorgy")
            else:
                st.info(t["nincs_ma_jarat"])

                atszallasok = []
                for s1 in multitrans_adatok:
                    s1_name = s1.get("hu", "")
                    if s1_name.lower() == szentgyorgy_honnan.lower():
                        for l1 in s1.get("lines", []):
                            koztes = l1.get("dest", "")
                            if koztes.lower() != szentgyorgy_hova.lower():
                                for s2 in multitrans_adatok:
                                    if s2.get("hu", "").lower() == koztes.lower():
                                        for l2 in s2.get("lines", []):
                                            if szentgyorgy_hova.lower() in l2.get("dest", "").lower():
                                                for o1 in l1.get("orare", []):
                                                    for r1 in o1.get("rows", []):
                                                        for p1 in r1.get("m", []):
                                                            t1 = f"{str(r1.get('h')).zfill(2)}:{str(p1).zfill(2)}"
                                                            for o2 in l2.get("orare", []):
                                                                for r2 in o2.get("rows", []):
                                                                    for p2 in r2.get("m", []):
                                                                        t2 = f"{str(r2.get('h')).zfill(2)}:{str(p2).zfill(2)}"
                                                                        if ido_perc(t2) >= ido_perc(t1) + 5:
                                                                            elment = mar_elment_e(t1, most_perc)
                                                                            atszallasok.append({
                                                                                "1. Indulás": normalizal_ido(t1),
                                                                                "Vonal 1": str(l1.get("num", "")),
                                                                                "Átszállási hely": koztes,
                                                                                "2. Indulás": normalizal_ido(t2),
                                                                                "Vonal 2": str(l2.get("num", "")),
                                                                                "Célállomás": l2.get("dest", ""),
                                                                                "elment": elment,
                                                                            })

                if atszallasok:
                    atszallasok = sorted(atszallasok, key=lambda x: ido_perc(x["1. Indulás"]))
                    unique_atszallasok = []
                    latott_kulcsok = set()
                    for item in atszallasok:
                        kulcs = (
                            item["1. Indulás"],
                            item["Vonal 1"],
                            item["Átszállási hely"],
                            item["2. Indulás"],
                            item["Vonal 2"],
                            item["Célállomás"],
                        )
                        if kulcs not in latott_kulcsok:
                            latott_kulcsok.add(kulcs)
                            unique_atszallasok.append(item)

                    szurke_multi_atszallas_indexek = [
                        idx for idx, item in enumerate(unique_atszallasok) if item["elment"]
                    ]
                    forditott_atszallasok = [
                        {
                            t["atszallas_1_indulas"]: item["1. Indulás"],
                            t["atszallas_vonal_1"]: item["Vonal 1"],
                            t["atszallas_hely"]: item["Átszállási hely"],
                            t["atszallas_2_indulas"]: item["2. Indulás"],
                            t["atszallas_vonal_2"]: item["Vonal 2"],
                            t["atszallas_celallomas"]: item["Célállomás"],
                            t["megjegyzes"]: t["mar_elment"] if item["elment"] else "-",
                        }
                        for item in unique_atszallasok
                    ]

                    st.markdown(f"#### {t['atszallas']}")
                    styled_multi_atszallas = formaz_menetrend_tabla(
                        pd.DataFrame(forditott_atszallasok),
                        szurke_indexek=szurke_multi_atszallas_indexek,
                    )
                    st.dataframe(styled_multi_atszallas, use_container_width=True, hide_index=True)
                    kiir_frissitesi_datum("szentgyorgy")
                else:
                    st.warning(t["nincs_atszallas"])
                    kiir_frissitesi_datum("szentgyorgy")

# --- 4. NÉZET: TAXI ELÉRHETŐSÉGEK ---
elif valasztott_oldal == "taxi":
    st.subheader(t["taxi_cim"])
    st.caption(t["taxi_alcim"])

    col_t1, col_t2 = st.columns(2)
    with col_t1:
        varos_opciok = {
            "all": t["taxi_osszes_varos"],
            "varos_kovaszna": t["varos_kovaszna"],
            "varos_kezdi": t["varos_kezdi"],
            "varos_szentgyorgy": t["varos_szentgyorgy"],
        }
        valasztott_varos = st.selectbox(
            t["taxi_varos_szuro"],
            options=list(varos_opciok.keys()),
            format_func=lambda k: varos_opciok[k],
            key="taxi_varos_select",
        )

    with col_t2:
        taxi_keresoszo = st.text_input(
            t["taxi_kereses"],
            placeholder=t["taxi_kereses_placeholder"],
            key="taxi_search_input",
        ).strip().lower()

    st.markdown("<br>", unsafe_allow_html=True)

    szurt_taxik = []
    for item in taxi_adatok:
        if valasztott_varos != "all" and item["varos_kulcs"] != valasztott_varos:
            continue
        if taxi_keresoszo:
            nev_egyezes = taxi_keresoszo in item["nev"].lower()
            tel_egyezes = any(taxi_keresoszo.replace(" ", "") in tel.replace(" ", "") for tel in item["telefonok"])
            if not (nev_egyezes or tel_egyezes):
                continue
        szurt_taxik.append(item)

    if not szurt_taxik:
        st.info(t["taxi_nincs_talalat"])
    else:
        for idx, item in enumerate(szurt_taxik):
            if idx % 2 == 0:
                taxi_cols = st.columns(2)
            with taxi_cols[idx % 2]:
                megjelenit_taxi_kartya(
                    nev=item["nev"],
                    varos=t[item["varos_kulcs"]],
                    telefonok=item["telefonok"],
                )

# --- OLDALSÁV LÁBLÉC ---
st.sidebar.markdown("---")
st.sidebar.markdown(f"### {t['urlap_cim']}")
st.sidebar.write(t["urlap_szoveg"])
st.sidebar.link_button(t["urlap_gomb"], "https://forms.gle/kCtmR8P4gRP7acGG7")
