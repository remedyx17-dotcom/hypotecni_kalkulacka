"""Výpočetní logika hypoteční kalkulačky (bez závislosti na Flasku)."""
from dataclasses import dataclass

# Limity a doporučení ČNB (stav k 25. 11. 2026, zdroj: cnb.cz)
LTV_BYDLENI = 80.0        # závazný limit pro vlastní bydlení
LTV_DO_36_LET = 90.0      # závazný limit pro žadatele do 36 let (vlastní bydlení)
LTV_INVESTICNI = 70.0     # doporučení ČNB pro investiční nemovitosti (od 1. 4. 2026)
DSTI_OBEZRETNOST = 40.0   # doporučená hranice obezřetnosti, není závazná
DTI_OBEZRETNOST = 8.0     # doporučená hranice obezřetnosti, není závazná
DTI_INVESTICNI = 7.0      # doporučení ČNB pro investiční nemovitosti

# Vlastní modelová hranice kalkulačky (NENÍ hranicí ČNB)
MIN_ZBYTEK_NA_OSOBU = 5000.0


@dataclass
class Vstup:
    prijem: float          # čistý měsíční příjem (Kč)
    vydaje: float          # měsíční výdaje na živobytí (Kč)
    osoby: float           # počet osob v domácnosti
    splatky: float         # splátky stávajících úvěrů (Kč/měs.)
    dluh: float            # zbývající dluh ze stávajících úvěrů (Kč)
    cena: float            # cena nemovitosti (Kč)
    vlastni: float         # vlastní zdroje (Kč)
    urok: float            # úroková sazba (% p. a.)
    roky: float            # doba splácení (roky)
    ucel: str = "bydleni"  # "bydleni" nebo "investicni"
    do36: bool = False     # žadatel mladší 36 let


def limity(ucel: str, do36: bool) -> dict:
    """Vrátí hranice LTV, DSTI a DTI podle účelu úvěru a věku žadatele."""
    if ucel == "investicni":
        return {"ltv": LTV_INVESTICNI, "ltv_zavazny": False,
                "dsti": DSTI_OBEZRETNOST, "dti": DTI_INVESTICNI}
    return {"ltv": LTV_DO_36_LET if do36 else LTV_BYDLENI, "ltv_zavazny": True,
            "dsti": DSTI_OBEZRETNOST, "dti": DTI_OBEZRETNOST}


def mesicni_splatka(jistina: float, urok_pa: float, roky: float) -> float:
    """Měsíční splátka anuitního úvěru."""
    if jistina <= 0:
        return 0.0
    n = int(roky * 12)
    r = urok_pa / 100 / 12
    if r == 0:
        return jistina / n
    return jistina * r / (1 - (1 + r) ** -n)


def max_uver(splatka: float, urok_pa: float, roky: float) -> float:
    """Nejvyšší úvěr, který lze splácet danou měsíční splátkou."""
    if splatka <= 0:
        return 0.0
    n = int(roky * 12)
    r = urok_pa / 100 / 12
    if r == 0:
        return splatka * n
    return splatka * (1 - (1 + r) ** -n) / r


def amortizace(jistina: float, urok_pa: float, roky: float) -> list[dict]:
    """Roční přehled splácení: úroky, splacená jistina a zůstatek na konci roku."""
    splatka = mesicni_splatka(jistina, urok_pa, roky)
    r = urok_pa / 100 / 12
    zustatek = jistina
    plan = []
    for rok in range(1, int(roky) + 1):
        urok_rok = jistina_rok = 0.0
        for _ in range(12):
            urok_m = zustatek * r
            jistina_m = splatka - urok_m
            zustatek -= jistina_m
            urok_rok += urok_m
            jistina_rok += jistina_m
        plan.append({"rok": rok, "urok": urok_rok, "jistina": jistina_rok,
                     "zustatek": max(zustatek, 0.0)})
    return plan


def scenare(jistina: float, urok_pa: float, roky: float) -> list[dict]:
    """Porovnání splátky při změně úrokové sazby o -1, 0, +1 a +2 procentní body."""
    vysledek = []
    for zmena in (-1.0, 0.0, 1.0, 2.0):
        urok = max(urok_pa + zmena, 0.0)
        splatka = mesicni_splatka(jistina, urok, roky)
        vysledek.append({"zmena": zmena, "urok": urok, "splatka": splatka,
                         "celkem_urok": splatka * int(roky) * 12 - jistina})
    return vysledek


def validuj(v: Vstup) -> list[str]:
    """Vrátí seznam chyb (prázdný seznam = vstup je v pořádku)."""
    chyby = []
    if v.prijem <= 0:
        chyby.append("Příjem musí být větší než 0.")
    if v.cena <= 0:
        chyby.append("Cena nemovitosti musí být větší než 0.")
    if min(v.vydaje, v.splatky, v.dluh, v.vlastni, v.urok) < 0:
        chyby.append("Hodnoty nesmějí být záporné.")
    if v.osoby < 1 or not float(v.osoby).is_integer():
        chyby.append("Počet osob v domácnosti musí být celé číslo, alespoň 1.")
    if v.cena > 0 and v.vlastni >= v.cena:
        chyby.append("Vlastní zdroje musí být nižší než cena nemovitosti, úvěr musí být kladný.")
    if not (5 <= v.roky <= 30) or not float(v.roky).is_integer():
        chyby.append("Doba splácení musí být celé číslo od 5 do 30 let.")
    if v.urok > 20:
        chyby.append("Úroková sazba nad 20 % je nereálná.")
    if v.ucel not in ("bydleni", "investicni"):
        chyby.append("Neplatný účel úvěru.")
    return chyby


def vypocitej(v: Vstup) -> dict:
    roky = int(v.roky)
    osoby = int(v.osoby)
    uver = v.cena - v.vlastni
    splatka = mesicni_splatka(uver, v.urok, roky)
    lim = limity(v.ucel, v.do36)

    ltv = uver / v.cena * 100
    dsti = (splatka + v.splatky) / v.prijem * 100
    dti = (uver + v.dluh) / (v.prijem * 12)
    zbytek_osoba = (v.prijem - v.vydaje - v.splatky - splatka) / osoby

    # Odhad maximálního úvěru: nejpřísnější ze tří omezení
    limit_dsti = v.prijem * lim["dsti"] / 100 - v.splatky
    limit_rozpocet = v.prijem - v.vydaje - v.splatky - MIN_ZBYTEK_NA_OSOBU * osoby
    max_splatka = max(0.0, min(limit_dsti, limit_rozpocet))
    max_podle_splatky = max_uver(max_splatka, v.urok, roky)
    max_podle_dti = max(0.0, lim["dti"] * v.prijem * 12 - v.dluh)
    max_podle_ltv = v.cena * lim["ltv"] / 100

    ok_ltv = ltv <= lim["ltv"]
    ok_dsti = dsti <= lim["dsti"]
    ok_dti = dti <= lim["dti"]
    ok_rozpocet = zbytek_osoba >= MIN_ZBYTEK_NA_OSOBU
    podminky = {
        f"LTV do {lim['ltv']:g} %": ok_ltv,
        f"DSTI do {lim['dsti']:g} % (doporučená hranice)": ok_dsti,
        f"DTI do {lim['dti']:g}násobku ročního příjmu (doporučená hranice)": ok_dti,
        "Po splátce zbývá na osobu dost peněz (modelová hranice)": ok_rozpocet,
    }
    if not (ok_ltv and ok_rozpocet):
        verdikt = ("bad", "Orientačně nevyhovuje")
    elif not (ok_dsti and ok_dti):
        verdikt = ("warn", "Orientačně vyhovuje, vyžaduje zvýšenou obezřetnost")
    else:
        verdikt = ("ok", "Orientačně vyhovuje")

    celkem = splatka * roky * 12
    return {
        "uver": uver, "splatka": splatka, "ltv": ltv, "dsti": dsti, "dti": dti,
        "zbytek_osoba": zbytek_osoba, "min_zbytek": MIN_ZBYTEK_NA_OSOBU,
        "max_splatka": max_splatka,
        "max_uver": min(max_podle_splatky, max_podle_dti, max_podle_ltv),
        "max_podle_splatky": max_podle_splatky, "max_podle_dti": max_podle_dti,
        "max_podle_ltv": max_podle_ltv,
        "podminky": podminky, "verdikt": verdikt,
        "orientacne_vyhovuje": verdikt[0] != "bad",
        "plan": amortizace(uver, v.urok, roky),
        "scenare": scenare(uver, v.urok, roky),
        "limity": lim,
        "celkem_zaplaceno": celkem, "celkem_urok": celkem - uver,
    }
