"""Webová vrstva (Flask) – on-line hypoteční kalkulačka."""
from flask import Flask, redirect, render_template, request, url_for

import db
from calculator import Vstup, validuj, vypocitej

app = Flask(__name__)
db.init_db()

POLE = {
    "prijem": "Příjem", "vydaje": "Výdaje", "osoby": "Počet osob",
    "splatky": "Splátky úvěrů", "dluh": "Zbývající dluh", "cena": "Cena nemovitosti",
    "vlastni": "Vlastní zdroje", "urok": "Úroková sazba", "roky": "Doba splácení",
}
DEFAULTY = {"prijem": "55000", "vydaje": "20000", "osoby": "2", "splatky": "0",
            "dluh": "0", "cena": "5000000", "vlastni": "1000000", "urok": "4.9",
            "roky": "30", "ucel": "bydleni", "ulozit": "on"}


def nacti_formular(form):
    """Převede hodnoty z formuláře na čísla; vrátí (Vstup | None, chyby)."""
    hodnoty, chyby = {}, []
    for klic, nazev in POLE.items():
        try:
            hodnoty[klic] = float(form.get(klic, "").replace(",", ".").replace(" ", ""))
        except ValueError:
            chyby.append(f"Pole „{nazev}“ musí být číslo.")
    if chyby:
        return None, chyby
    return Vstup(**hodnoty, ucel=form.get("ucel", "bydleni"),
                 do36=form.get("do36") == "on"), []


@app.route("/", methods=["GET", "POST"])
def index():
    hodnoty, chyby, vysledek = DEFAULTY, [], None
    if request.method == "POST":
        hodnoty = request.form
        vstup, chyby = nacti_formular(request.form)
        if vstup:
            chyby = validuj(vstup)
            if not chyby:
                vysledek = vypocitej(vstup)
                if request.form.get("ulozit") == "on":
                    db.uloz_vypocet(vstup, vysledek)
    return render_template("index.html", h=hodnoty, chyby=chyby, v=vysledek)


@app.route("/historie")
def historie():
    return render_template("historie.html", zaznamy=db.nacti_historii())


@app.route("/historie/<int:id_zaznamu>/smazat", methods=["POST"])
def smazat(id_zaznamu):
    db.smaz_vypocet(id_zaznamu)
    return redirect(url_for("historie"))


@app.template_filter("kc")
def kc(x):
    return f"{round(x):,}".replace(",", "\u00a0") + "\u00a0Kč"


if __name__ == "__main__":
    app.run(debug=True)
