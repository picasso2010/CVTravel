from pathlib import Path
import pandas as pd
import streamlit as st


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
                "background-color: rgba(148, 163, 184, 0.14); color: #94a3b8; font-style: italic;"
            ] * len(row)
        if row.name in narancs_set:
            return [
                "background-color: rgba(249, 115, 22, 0.34); color: #fff7ed; font-weight: 700;"
            ] * len(row)
        if row.name in zold_set:
            return [
                "background-color: rgba(34, 197, 94, 0.16); color: #86efac; font-weight: 700;"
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