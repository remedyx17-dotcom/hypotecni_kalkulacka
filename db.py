"""Ukládání výpočtů do databáze SQLite."""
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).with_name("kalkulacka.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS vypocty (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    vytvoreno   TEXT    NOT NULL,
    prijem      REAL    NOT NULL,
    vydaje      REAL    NOT NULL,
    osoby       INTEGER NOT NULL,
    splatky     REAL    NOT NULL,
    dluh        REAL    NOT NULL,
    cena        REAL    NOT NULL,
    vlastni     REAL    NOT NULL,
    urok        REAL    NOT NULL,
    roky        INTEGER NOT NULL,
    ucel        TEXT    NOT NULL,
    do36        INTEGER NOT NULL,
    uver        REAL    NOT NULL,
    splatka     REAL    NOT NULL,
    ltv         REAL    NOT NULL,
    dsti        REAL    NOT NULL,
    dti         REAL    NOT NULL,
    vyhovuje    INTEGER NOT NULL,
    verdikt     TEXT    NOT NULL
)
"""


def pripoj(cesta=DB_PATH):
    con = sqlite3.connect(cesta)
    con.row_factory = sqlite3.Row
    return con


def init_db(cesta=DB_PATH):
    with closing(pripoj(cesta)) as con, con:
        con.execute(SCHEMA)


def uloz_vypocet(vstup, vysledek, cesta=DB_PATH) -> int:
    """Uloží vstupy a hlavní výsledky výpočtu, vrátí id nového záznamu."""
    zaznam = asdict(vstup)
    zaznam.update(
        vytvoreno=datetime.now().strftime("%d. %m. %Y %H:%M"),
        osoby=int(vstup.osoby), roky=int(vstup.roky), do36=int(vstup.do36),
        uver=vysledek["uver"], splatka=vysledek["splatka"], ltv=vysledek["ltv"],
        dsti=vysledek["dsti"], dti=vysledek["dti"],
        vyhovuje=int(vysledek["orientacne_vyhovuje"]), verdikt=vysledek["verdikt"][1],
    )
    sloupce = ", ".join(zaznam)
    zastupne = ", ".join(f":{k}" for k in zaznam)
    with closing(pripoj(cesta)) as con, con:
        cur = con.execute(f"INSERT INTO vypocty ({sloupce}) VALUES ({zastupne})", zaznam)
        return cur.lastrowid


def nacti_historii(limit=50, cesta=DB_PATH):
    with closing(pripoj(cesta)) as con:
        return con.execute("SELECT * FROM vypocty ORDER BY id DESC LIMIT ?", (limit,)).fetchall()


def smaz_vypocet(id_zaznamu, cesta=DB_PATH):
    with closing(pripoj(cesta)) as con, con:
        con.execute("DELETE FROM vypocty WHERE id = ?", (id_zaznamu,))
