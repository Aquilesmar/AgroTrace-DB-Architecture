"""Comprueba con SQLite los ejemplos de análisis del README."""

import unittest

from consultas_demo import consultar


class ConsultasTests(unittest.TestCase):
    def test_cuenta_una_vez_al_productor_con_varios_predios(self):
        _, filas = consultar("eudr")
        self.assertEqual(filas, [
            {"departamento": "Norte", "total_productores": 1, "total_hectareas": 15},
            {"departamento": "Sur", "total_productores": 1, "total_hectareas": 6},
        ])

    def test_toma_la_ultima_auditoria_dentro_de_cada_campana(self):
        for anio, nombres in [(2026, ["Predio Demo B"]), (2025, ["Predio Demo C"]), (2024, [])]:
            with self.subTest(anio=anio):
                _, filas = consultar("riesgo", anio)
                self.assertEqual([fila["nombre_predio"] for fila in filas], nombres)

    def test_suma_el_area_de_cada_variedad_solo_con_altitud_conocida(self):
        _, filas = consultar("variedades")
        self.assertEqual([
            (fila["nombre_variedad"], fila["total_hectareas_sembradas"], fila["altitud_promedio_metros"])
            for fila in filas
        ], [("Bourbon", 6, 1700), ("Caturra", 9, 1600), ("Typica", 6, 1300)])
