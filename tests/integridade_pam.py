"""Validação dos indicadores principais da PAM, sem consulta externa.

O JSON legado é esparso: produto omitido fora do recorte principal não
comprova zero. A validação não tenta reconstruir os códigos de ausência.
"""
import math
import unittest

CAMPOS = ("ha", "col", "q", "v")
CULTURAS = ("Arroz", "Soja")


def _exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def _numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor) and valor >= 0


def validar_pam(dados, municipios, recorte):
    """Rejeita séries-chave incompletas antes de qualquer publicação."""
    anos = dados["anos"]
    _exigir(len(anos) >= 15 and all(isinstance(a, str) and a.isdigit() for a in anos),
            "PAM: série anual inválida ou menor que 15 anos")
    _exigir(anos == [str(a) for a in range(2005, int(anos[-1]) + 1)],
            "PAM: anos faltantes, repetidos ou fora de ordem")
    esperado = set(municipios) | {"RS"}
    _exigir(len(municipios) == 42 and len(set(municipios)) == 42 and len(recorte) == len(set(recorte)) == 24
            and set(recorte) <= set(municipios), "PAM: recorte territorial inválido")
    _exigir(set(dados["linhas"]) == set(dados["total"]) == esperado, "PAM: municípios ausentes ou inesperados")
    n = len(anos)
    for m in sorted(esperado):
        total = dados["total"][m]
        _exigir(len(total) == n, f"PAM: total com tamanho inválido: {m}")
        for i, v in enumerate(total):
            _exigir(_numero(v), f"PAM: total ausente ou inválido: {m}, {anos[i]}")
        for c, serie in dados["linhas"][m].items():
            _exigir(set(serie) == set(CAMPOS), f"PAM: campos inesperados: {m}, {c}")
            for k in CAMPOS:
                _exigir(len(serie[k]) == n, f"PAM: tamanho inválido: {m}, {c}, {k}")
                for i, v in enumerate(serie[k]):
                    _exigir(v is None or _numero(v), f"PAM: valor inválido: {m}, {c}, {k}, {anos[i]}")
            for i, (ha, col, q) in enumerate(zip(serie["ha"], serie["col"], serie["q"])):
                _exigir(ha is None or col is None or col <= ha, f"PAM: área colhida maior que plantada: {m}, {c}, {anos[i]}")
                _exigir(ha != 0 or q is None or q == 0, f"PAM: produção positiva sem área plantada: {m}, {c}, {anos[i]}")
        # Uma ausência fora do recorte precisa ser investigada na fonte;
        # não a usamos para certificar os indicadores principais.
        if m in recorte or m == "RS":
            for c in CULTURAS:
                _exigir(c in dados["linhas"][m], f"PAM: cultura ausente: {m}, {c}")
                for k in CAMPOS:
                    for i, v in enumerate(dados["linhas"][m][c][k]):
                        _exigir(_numero(v), f"PAM: dado essencial ausente: {m}, {c}, {k}, {anos[i]}")
            for i, t in enumerate(total):
                v = sum(dados["linhas"][m][c]["v"][i] for c in CULTURAS)
                # Mesma tolerância de arredondamento do teste existente.
                _exigir(v <= t + max(5, .002 * t), f"PAM: arroz e soja superam total: {m}, {anos[i]}")
    for i, ano in enumerate(anos):
        total_rs = dados["total"]["RS"][i]
        _exigir(sum(dados["total"][m][i] for m in recorte) <= total_rs + max(5, .002 * total_rs),
                f"PAM: valor regional supera RS: {ano}")
        for c in CULTURAS:
            for k in CAMPOS:
                estadual = dados["linhas"]["RS"][c][k][i]
                regional = sum(dados["linhas"][m][c][k][i] for m in recorte)
                _exigir(regional <= estadual + max(5, .002 * estadual),
                        f"PAM: recorte supera RS: {c}, {k}, {ano}")
    for grupo in (recorte, ["RS"]):
        for i, ano in enumerate(anos):
            _exigir(sum(dados["total"][m][i] for m in grupo) > 0, f"PAM: denominador do valor zerado: {ano}")
            for c in CULTURAS:
                _exigir(sum(dados["linhas"][m][c]["ha"][i] for m in grupo) > 0, f"PAM: denominador de produtividade zerado: {c}, {ano}")


class TestIntegridadePAM(unittest.TestCase):
    def setUp(self):
        self.municipios = [f"M{i}" for i in range(42)]
        self.recorte = self.municipios[:24]
        self.dados = {
            "anos": [str(a) for a in range(2005, 2020)],
            "total": {m: [100] * 15 for m in self.municipios + ["RS"]},
            "linhas": {m: {c: {"ha": [10] * 15, "col": [10] * 15, "q": [20] * 15, "v": [40] * 15}
                           for c in CULTURAS} for m in self.municipios + ["RS"]},
        }

        self.dados["total"]["RS"] = [10000] * 15
        for c in CULTURAS:
            self.dados["linhas"]["RS"][c] = {"ha": [1000] * 15, "col": [1000] * 15, "q": [2000] * 15, "v": [4000] * 15}

    def validar(self):
        validar_pam(self.dados, self.municipios, self.recorte)

    def test_zero_legitimo(self):
        for k in CAMPOS:
            self.dados["linhas"]["M0"]["Soja"][k][0] = 0
        self.validar()

    def test_nulo_nao_e_zero(self):
        self.dados["linhas"]["M0"]["Soja"]["q"][0] = None
        with self.assertRaisesRegex(ValueError, "dado essencial ausente"):
            self.validar()

    def test_cultura_ausente(self):
        del self.dados["linhas"]["M0"]["Arroz"]
        with self.assertRaisesRegex(ValueError, "cultura ausente"):
            self.validar()

    def test_municipio_ausente(self):
        del self.dados["linhas"]["M0"]
        with self.assertRaisesRegex(ValueError, "municípios ausentes"):
            self.validar()

    def test_total_ausente(self):
        self.dados["total"]["RS"][0] = None
        with self.assertRaisesRegex(ValueError, "total ausente"):
            self.validar()

    def test_ano_repetido(self):
        self.dados["anos"][1] = "2005"
        with self.assertRaisesRegex(ValueError, "anos faltantes"):
            self.validar()

    def test_area_inconsistente(self):
        self.dados["linhas"]["M0"]["Soja"]["col"][0] = 11
        with self.assertRaisesRegex(ValueError, "área colhida"):
            self.validar()

    def test_nan(self):
        self.dados["linhas"]["M0"]["Soja"]["q"][0] = float("nan")
        with self.assertRaisesRegex(ValueError, "valor inválido"):
            self.validar()

    def test_denominador_zerado(self):
        for m in self.recorte:
            for k in CAMPOS:
                self.dados["linhas"][m]["Soja"][k][0] = 0
        with self.assertRaisesRegex(ValueError, "denominador de produtividade"):
            self.validar()

    def test_parte_maior_que_total(self):
        self.dados["linhas"]["M0"]["Soja"]["v"][0] = 100
        with self.assertRaisesRegex(ValueError, "superam total"):
            self.validar()

    def test_recorte_supera_estado(self):
        self.dados["linhas"]["RS"]["Soja"]["q"][0] = 10
        with self.assertRaisesRegex(ValueError, "recorte supera RS"):
            self.validar()

    def test_producao_sem_area(self):
        self.dados["linhas"]["M0"]["Soja"]["ha"][0] = 0
        self.dados["linhas"]["M0"]["Soja"]["col"][0] = 0
        with self.assertRaisesRegex(ValueError, "produção positiva"):
            self.validar()

    def test_ausencia_fora_do_recorte_nao_certificada(self):
        self.dados["linhas"]["M41"]["Soja"]["q"][0] = None
        self.validar()


def testar_validacao():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestIntegridadePAM)
    resultado = unittest.TextTestRunner(verbosity=1).run(suite)
    if not resultado.wasSuccessful():
        raise SystemExit("Falha nos testes de integridade da PAM")


if __name__ == "__main__":
    testar_validacao()
