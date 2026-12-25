import base64
from pathlib import Path
import pandas as pd
import streamlit as st

CIMER_FAJLOK = {
    "Kovászna": "cv_cimer.png",
    "Covasna": "cv_cimer.png",
    "Kézdivásárhely": "k_cimer.png",
    "Kézdi": "k_cimer.png",
    "Târgu Secuiesc": "k_cimer.png",
    "Sepsiszentgyörgy": "sf_cimer.png",
    "Szentgyörgy": "sf_cimer.png",
    "Sfântu Gheorghe": "sf_cimer.png",
}


def alkalmaz_stilus(fajl_nev: str = "style.css") -> None:
    css_utvonal = Path(__file__).parent / fajl_nev
    if css_utvonal.exists():
        css_tartalom = css_utvonal.read_text(encoding="utf-8")
        st.markdown(f"<style>\n{css_tartalom}\n</style>", unsafe_allow_html=True)


def megjelenit_frissitesi_datum(datum: str, cimke: str) -> None:
    if datum:
        st.markdown(
            f'<div class="updated-meta">{cimke}: {datum}</div>',
            unsafe_allow_html=True,
        )


def megjelenit_narancs_jelmagyarazat(szoveg: str) -> None:
    st.markdown(
        f'<div class="orange-legend">{szoveg}</div>',
        unsafe_allow_html=True,
    )


def megjelenit_apk_kartya(cim: str, leiras: str) -> None:
    st.markdown(
        f"""
        <div class="apk-box">
            <div class="apk-title">{cim}</div>
            <p class="apk-desc">{leiras}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def megjelenit_taxi_kartya(nev: str, varos: str, telefonok: list[str]) -> None:
    gombok_html = "".join(
        f'<a class="taxi-phone-btn" href="tel:{tel.replace(" ", "")}">📞 {tel}</a>'
        for tel in telefonok
    )
    st.markdown(
        f"""
        <div class="taxi-card">
            <div class="taxi-header">
                <span class="taxi-name">{nev}</span>
                <span class="taxi-badge">{varos}</span>
            </div>
            <div class="taxi-phones">{gombok_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def _kep_data_uri(fajl_nev: str | None) -> str | None:
    if not fajl_nev:
        return None
    utvonal = Path(__file__).parent / fajl_nev.strip()
    if not utvonal.exists():
        return None
    b64 = base64.b64encode(utvonal.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _cimer_data_uri(varos_nev: str) -> str | None:
    fajl = CIMER_FAJLOK.get((varos_nev or "").strip())
    return _kep_data_uri(fajl)


def megjelenit_oldalsav_cimer_stilus(fajl_nev: str = "cv_cimer.png") -> None:
    uri = _kep_data_uri(fajl_nev)
    if not uri:
        return
    st.markdown(
        f"""
        <style>
        [data-testid="stSidebar"] div[role="radiogroup"] > label:nth-of-type(2) > div:first-child {{
            display: none !important;
        }}
        [data-testid="stSidebar"] div[role="radiogroup"] > label:nth-of-type(2)::before {{
            content: "";
            flex: 0 0 22px;
            width: 22px;
            height: 26px;
            margin-right: 10px;
            background: url("{uri}") center / contain no-repeat;
            filter: drop-shadow(0 0 4px rgba(251, 146, 60, 0.35));
            align-self: center;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def megjelenit_utvonal_fejlec(
    cimke: str,
    honnan: str,
    hova: str,
    honnan_cimke: str = "Indulás",
    hova_cimke: str = "Célállomás",
    kozlekedes_ikon: str = "➔",
    kozlekedes_cimer_fajl: str | None = None,
) -> None:
    uri_honnan = _cimer_data_uri(honnan)
    uri_hova = _cimer_data_uri(hova)
    uri_kozep = _kep_data_uri(kozlekedes_cimer_fajl)

    bal_cimer = (
        f'<img class="route-crest-img" src="{uri_honnan}" alt="{honnan}" />'
        if uri_honnan
        else '<div class="route-crest-fallback">🏛️</div>'
    )
    jobb_cimer = (
        f'<img class="route-crest-img" src="{uri_hova}" alt="{hova}" />'
        if uri_hova
        else '<div class="route-crest-fallback">🏛️</div>'
    )
    kozep_elem = (
        f'<img class="route-vehicle-img" src="{uri_kozep}" alt="" />'
        if uri_kozep
        else f'<span class="route-vehicle">{kozlekedes_ikon}</span>'
    )

    st.markdown(
        f"""
        <div class="route-banner">
            <div class="route-banner-top">{cimke}</div>
            <div class="route-banner-grid">
                <div class="route-city-box">
                    <div class="route-crest-wrap">{bal_cimer}</div>
                    <div class="route-city-meta">
                        <div class="route-city-name">{honnan}</div>
                        <span class="route-city-tag">{honnan_cimke}</span>
                    </div>
                </div>
                <div class="route-connector" aria-hidden="true">
                    <span class="route-dot"></span>
                    <span class="route-line"></span>
                    {kozep_elem}
                    <span class="route-line"></span>
                    <span class="route-arrow">→</span>
                </div>
                <div class="route-city-box route-city-box--right">
                    <div class="route-crest-wrap">{jobb_cimer}</div>
                    <div class="route-city-meta">
                        <div class="route-city-name">{hova}</div>
                        <span class="route-city-tag route-city-tag--dest">{hova_cimke}</span>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def formaz_menetrend_tabla(
    df: pd.DataFrame,
    szurke_indexek: list[int] | None = None,
    narancs_indexek: list[int] | None = None,
    zold_indexek: list[int] | None = None,
):
    szurke_set = set(szurke_indexek or [])
    narancs_set = set(narancs_indexek or [])
    zold_set = set(zold_indexek or [])

    def szinez_sor(row):
        if row.name in szurke_set:
            return [
                "background-color: #050a14; color: #94a3b8; font-style: italic;"
            ] * len(row)
        if row.name in narancs_set:
            return [
                "background-color: rgba(249, 115, 22, 0.34); color: #fff7ed; font-weight: 700;"
            ] * len(row)
        if row.name in zold_set:
            return [
                "background-color: #050a14; color: #4ade80; font-weight: 700;"
            ] * len(row)
        return ["background-color: #050a14; color: #fb923c;"] * len(row)

    return df.style.apply(szinez_sor, axis=1)


def formaz_narancs_soros_tabla(df: pd.DataFrame, narancs_indexek: list[int]):
    return formaz_menetrend_tabla(df, narancs_indexek=narancs_indexek)


def megjelenit_taxi_varos_lista(taxik: list[dict]) -> None:
    kartyak_html = []
    for item in taxik:
        gombok_html = "".join(
            f'<a class="taxi-phone-btn" href="tel:{tel.replace(" ", "")}">📞 {tel}</a>'
            for tel in item["telefonok"]
        )
        kartyak_html.append(
            f'<div class="taxi-entry">'
            f'<div class="taxi-entry-name">{item["nev"]}</div>'
            f'<div class="taxi-phones">{gombok_html}</div>'
            f'</div>'
        )

    st.markdown(
        f'<div class="taxi-city-body"><div class="taxi-city-grid">{"".join(kartyak_html)}</div></div>',
        unsafe_allow_html=True,
    )