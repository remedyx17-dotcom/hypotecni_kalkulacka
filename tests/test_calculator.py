import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import db
from calculator import (Vstup, amortizace, limity, max_uver, mesicni_splatka,
                        scenare, validuj, vypocitej)


def vstup(**zmeny):
    zaklad = dict(prijem=55000, vydaje=20000, osoby=2, splatky=0, dluh=0,
                  cena=5_000_000, vlastni=1_000_000, urok=4.9, roky=30,
                  ucel="bydleni", do36=False)
    zaklad.update(zmeny)
    return Vstup(**zaklad)


class TestSplatka(unittest.TestCase):
    def test_splatka_1m_5_procent(self):
        self.assertAlmostEqual(mesicni_splatka(1_000_000, 5, 30), 5368.22, places=2)

    def test_splatka_4m_3_5_procent(self):
        self.assertAlmostEqual(mesicni_splatka(4_000_000, 3.5, 30), 17961.79, delta=0.01)

    def test_nulovy_urok(self):
        self.assertAlmostEqual(mesicni_splatka(1_200_000, 0, 10), 10000.0)

    def test_max_uver_je_inverzni_ke_splatce(self):
        s = mesicni_splatka(3_000_000, 4.9, 25)
        self.assertAlmostEqual(max_uver(s, 4.9, 25), 3_000_000, places=2)


class TestAmortizaceScenare(unittest.TestCase):
    def test_zustatek_na_konci_je_nula(self):
        plan = amortizace(4_000_000, 3.5, 30)
        self.assertEqual(len(plan), 30)
        self.assertAlmostEqual(plan[-1]["zustatek"], 0, places=2)

    def test_soucet_jistiny_je_vyse_uveru(self):
        plan = amortizace(4_000_000, 3.5, 30)
        self.assertAlmostEqual(sum(r["jistina"] for r in plan), 4_000_000, places=2)

    def test_vyssi_urok_vyssi_splatka(self):
        splatky = [r["splatka"] for r in scenare(4_000_000, 3.5, 30)]
        self.assertEqual(splatky, sorted(splatky))


class TestValidace(unittest.TestCase):
    def test_platny_vstup(self):
        self.assertEqual(validuj(vstup()), [])

    def test_nulovy_prijem(self):
        self.assertTrue(validuj(vstup(prijem=0)))

    def test_nulova_cena(self):
        self.assertTrue(validuj(vstup(cena=0, vlastni=0)))

    def test_neplatna_doba_splaceni(self):
        for roky in (0, 4, 31, 7.5):
            self.assertTrue(validuj(vstup(roky=roky)), roky)

    def test_vlastni_zdroje_nad_cenou(self):
        self.assertTrue(validuj(vstup(vlastni=6_000_000)))

    def test_pocet_osob(self):
        for osoby in (0, -1, 1.5):
            self.assertTrue(validuj(vstup(osoby=osoby)), osoby)

    def test_zaporne_hodnoty(self):
        self.assertTrue(validuj(vstup(vydaje=-1)))


class TestVyhodnoceni(unittest.TestCase):
    def test_limity_ltv(self):
        self.assertEqual(limity("bydleni", False)["ltv"], 80.0)
        self.assertEqual(limity("bydleni", True)["ltv"], 90.0)
        self.assertEqual(limity("investicni", True)["ltv"], 70.0)

    def test_dti_zahrnuje_zbyvajici_dluh(self):
        bez = vypocitej(vstup())["dti"]
        s_dluhem = vypocitej(vstup(dluh=1_320_000))["dti"]
        self.assertAlmostEqual(s_dluhem - bez, 1_320_000 / (55000 * 12))

    def test_bezny_pripad_vyhovuje(self):
        r = vypocitej(vstup())
        self.assertEqual(r["verdikt"][0], "ok")
        self.assertTrue(r["orientacne_vyhovuje"])

    def test_vysoke_ltv_nevyhovuje(self):
        r = vypocitej(vstup(vlastni=0))
        self.assertEqual(r["verdikt"][0], "bad")
        self.assertFalse(r["orientacne_vyhovuje"])

    def test_vyssi_ltv_pro_mlade(self):
        # úvěr 4,5 mil. z ceny 5 mil. = LTV 90 %
        bez = vypocitej(vstup(vlastni=500_000))["podminky"]
        self.assertFalse(bez["LTV do 80 %"])
        mladi = vypocitej(vstup(vlastni=500_000, do36=True))["podminky"]
        self.assertTrue(mladi["LTV do 90 %"])


class TestDatabaze(unittest.TestCase):
    def setUp(self):
        self.soubor = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.soubor.close()
        db.init_db(self.soubor.name)

    def tearDown(self):
        os.remove(self.soubor.name)

    def test_ulozeni_a_nacteni(self):
        v = vstup()
        id_zaznamu = db.uloz_vypocet(v, vypocitej(v), self.soubor.name)
        radky = db.nacti_historii(cesta=self.soubor.name)
        self.assertEqual(len(radky), 1)
        self.assertEqual(radky[0]["id"], id_zaznamu)
        self.assertEqual(radky[0]["cena"], 5_000_000)

    def test_smazani(self):
        v = vstup()
        id_zaznamu = db.uloz_vypocet(v, vypocitej(v), self.soubor.name)
        db.smaz_vypocet(id_zaznamu, self.soubor.name)
        self.assertEqual(db.nacti_historii(cesta=self.soubor.name), [])


if __name__ == "__main__":
    unittest.main()
