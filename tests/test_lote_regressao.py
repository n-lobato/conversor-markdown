import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import conversor_markdown as cm


class TestLote(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.saida = self.base / "saida"
        self.arqs = []
        for i in range(4):
            arq = self.base / str(i) / "nome.csv"
            arq.parent.mkdir()
            arq.write_text(f"item,valor\nlinha,{i}\n", encoding="utf-8")
            self.arqs.append(arq)
        self.motor = MagicMock()
        self.motor.aplicar.side_effect = lambda s: s
        self.motor.aplicar_nome.side_effect = lambda s: "codigo"
        modulo = SimpleNamespace(VERSAO_MOTOR="teste", Anonimizacao=lambda: self.motor)
        self.enterContext(patch.dict(sys.modules, anonimizacao=modulo))

    def lote(self, **kwargs):
        return cm.converter_lote(self.arqs, self.saida, usar_ocr=False, log=lambda s: None, **kwargs)

    def test_colisoes(self):
        for substituir in (True, False):
            self.assertEqual(self.lote(sobrescrever=substituir), (4, 0, 0))
            textos = {p.read_text(encoding="utf-8") for p in self.saida.glob("*.md")}
            self.assertEqual(len(textos), 4)
            for p in self.saida.glob("*.md"):
                p.unlink()

    def test_destino_final(self):
        self.saida.mkdir()
        antigo = self.saida / "nome_anonimizado.md"
        antigo.write_text("anterior", encoding="utf-8")
        self.assertEqual(self.lote(anonimizar=True), (4, 0, 0))
        self.assertEqual(antigo.read_text(encoding="utf-8"), "anterior")
        self.assertEqual(self.lote(anonimizar=True), (0, 4, 0))

    def test_falha_motor(self):
        self.motor.analisar.side_effect = RuntimeError("teste")
        self.assertEqual(self.lote(anonimizar=True), (0, 0, 4))
        self.assertFalse(list(self.saida.glob("*.md")))

    def test_cancelamento(self):
        self.assertEqual(self.lote(anonimizar=True, revisar=lambda _: False), (0, 0, 0))
        self.assertFalse(list(self.saida.glob("*.md")))
