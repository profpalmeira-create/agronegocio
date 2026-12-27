"""Validação dos indicadores principais da PAM, sem consulta externa.

A base legada é esparsa. As únicas omissões aceitas para as culturas
essenciais são as duas séries de arroz explicitadas abaixo. Não se
reconstroem códigos de ausência das demais culturas.
"""
import math
import re
import unittest
from contextlib import redirect_stdout
from io import StringIO

CAMPOS = ("ha", "col", "q", "v")
CULTURAS = ("Arroz", "Soja")
SEM_SERIE_ARROZ = frozenset(("Arroio do Padre", "Morro Redondo"))
# Limites de triagem propostos pelo Claude (série 2005–2025), não norma do
# IBGE. Uma ocorrência legítima fora da faixa exige revisão, não alteração
# do dado. Nunca se exige mínimo municipal: pode haver perda de safra.
FAIXAS = {"Soja": (300, 6000), "Arroz": (3000, 13000)}
# Faixas de triagem do preço relativo ao RS, propostas pelo Claude para
# 2005–2025. Não são normas do IBGE nem limites de preços de mercado.
FAIXAS_PRECO = {"Soja": (1/3, 2), "Arroz": (.4, 2)}
# A produção e o valor são publicados em unidades arredondadas; volumes
# municipais menores que 100 t E áreas plantadas menores que 100 ha
# podem ter valor zero ou preço distorcido.
# Nesses casos, alertar sem bloquear. O RS permanece sujeito ao bloqueio.
VOLUME_MINIMO_PRECO = 100
AREA_MINIMA_PRECO = 100


def _exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def _numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor) and valor >= 0


def tolerancia(valor):
    # 5 unidades absolutas ou 0,2% do valor de referência, o maior.
    # No total de produção são milhares de reais (arredondamento da PAM);
    # na comparação territorial, as 5 unidades seguem o campo: ha, t ou
    # milhares de reais. É uma barreira conservadora, não prova de exatidão.
    return max(5, .002 * valor)


def validar_pam(dados, municipios, recorte):
    """Rejeita séries-chave incompletas e incoerentes antes da publicação."""
    anos = dados["anos"]
    _exigir(len(anos) >= 15 and all(isinstance(a, str) and a.isdigit() for a in anos),
            "PAM: série anual inválida ou menor que 15 anos")
    _exigir(anos == [str(a) for a in range(2005, int(anos[-1]) + 1)],
            "PAM: anos faltantes, repetidos ou fora de ordem")
    esperado = set(municipios) | {"RS"}
    _exigir(len(municipios) == 42 and len(set(municipios)) == 42 and "RS" not in municipios
            and len(recorte) == len(set(recorte)) == 24
            and set(recorte) <= set(municipios), "PAM: recorte territorial inválido")
    _exigir(set(dados["linhas"]) == set(dados["total"]) == esperado, "PAM: municípios ausentes ou inesperados")
    n = len(anos)
    _exigir(len(dados["ipca"]) == n, "PAM: tamanho da série IPCA inválido")
    for i, fator in enumerate(dados["ipca"]):
        _exigir(_numero(fator) and fator >= 1, f"PAM: fator IPCA inválido: {anos[i]}")
    _exigir(dados["ipca"][-1] == 1, "PAM: fator IPCA do último ano deve ser 1")

    # A média anual pode ter deflação ou estabilidade no futuro. A regra
    # então interrompe a validação para revisão, sem corrigir os fatores.
    for i in range(1,n):
        _exigir(dados["ipca"][i-1] > dados["ipca"][i],
                f"PAM: IPCA não estritamente decrescente: {anos[i-1]} a {anos[i]}")

    def valor(m, c, k, i):
        # Só é chamada após a validação das séries essenciais. A exceção
        # corresponde à omissão específica no JSON legado, não a uma
        # licença para converter células nulas em zero.
        if c == "Arroz" and m in SEM_SERIE_ARROZ and c not in dados["linhas"][m]:
            return 0
        return dados["linhas"][m][c][k][i]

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
        for c in CULTURAS:
            if c == "Arroz" and m in SEM_SERIE_ARROZ and c not in dados["linhas"][m]:
                continue
            _exigir(c in dados["linhas"][m], f"PAM: cultura ausente: {m}, {c}")
            serie = dados["linhas"][m][c]
            for k in CAMPOS:
                for i, v in enumerate(serie[k]):
                    _exigir(_numero(v), f"PAM: dado essencial ausente: {m}, {c}, {k}, {anos[i]}")
            for i, (ha, col, q, v) in enumerate(zip(serie["ha"], serie["col"], serie["q"], serie["v"])):
                _exigir(col == 0 or q > 0, f"PAM: área colhida positiva sem produção: {m}, {c}, {anos[i]}")
                _exigir(q == 0 or col > 0, f"PAM: produção positiva sem área colhida: {m}, {c}, {anos[i]}")
                if q > 0 and v == 0:
                    mensagem = f"PAM: produção positiva sem valor: {m}, {c}, {anos[i]}"
                    if m == "RS" or q >= VOLUME_MINIMO_PRECO or ha >= AREA_MINIMA_PRECO:
                        raise ValueError(mensagem)
                    print(f"ALERTA {mensagem} (quantidade municipal abaixo de 100 t e área abaixo de 100 ha)")
                if m != "RS" and ha > 0:
                    _exigir(1000*q/ha <= FAIXAS[c][1],
                            f"PAM: produtividade municipal fora de escala: {m}, {c}, {anos[i]}")
        for i, t in enumerate(total):
            v = sum(valor(m, c, "v", i) for c in CULTURAS)
            _exigir(v <= t + tolerancia(t), f"PAM: arroz e soja superam total: {m}, {anos[i]}")

    for i, ano in enumerate(anos):
        total_rs = dados["total"]["RS"][i]
        # As demais culturas podem ter lacunas no catálogo histórico. O
        # fechamento confere a soma dos valores registrados, sem afirmar
        # que cada célula ausente seja produção zero.
        soma_rs = sum(s["v"][i] for s in dados["linhas"]["RS"].values() if s["v"][i] is not None)
        _exigir(abs(soma_rs-total_rs) <= tolerancia(total_rs),
                f"PAM: soma das culturas do RS não fecha: {ano}, soma={soma_rs}, total={total_rs}")
        for grupo, nome in ((recorte, "24 municípios"), (municipios, "42 municípios")):
            _exigir(sum(dados["total"][m][i] for m in grupo) <= total_rs + tolerancia(total_rs),
                    f"PAM: valor regional supera RS: {nome}, {ano}")
            for c in CULTURAS:
                for k in CAMPOS:
                    estadual = valor("RS", c, k, i)
                    regional = sum(valor(m, c, k, i) for m in grupo)
                    _exigir(regional <= estadual + tolerancia(estadual),
                            f"PAM: recorte supera RS: {nome}, {c}, {k}, {ano}")
    for grupo, nome in ((recorte, "24 municípios"), (municipios, "42 municípios"), (["RS"], "RS")):
        for i, ano in enumerate(anos):
            _exigir(sum(dados["total"][m][i] for m in grupo) > 0,
                    f"PAM: denominador do valor zerado: {nome}, {ano}")
            for c in CULTURAS:
                ha = sum(valor(m, c, "ha", i) for m in grupo)
                _exigir(ha > 0, f"PAM: denominador de produtividade zerado: {nome}, {c}, {ano}")
                q = sum(valor(m, c, "q", i) for m in grupo)
                rendimento = 1000*q/ha
                minimo, maximo = FAIXAS[c]
                _exigir(minimo <= rendimento <= maximo,
                        f"PAM: produtividade agregada fora de escala: {nome}, {c}, {ano}, {rendimento:.1f} kg/ha")

    # v está em milhares de reais e q em toneladas para arroz e soja;
    # a razão dos preços da mesma cultura e ano cancela as unidades.
    for m in sorted(municipios):
        for c in CULTURAS:
            minimo,maximo = FAIXAS_PRECO[c]
            for i,ano in enumerate(anos):
                q = valor(m,c,"q",i)
                if q == 0:
                    continue
                qrs = valor("RS",c,"q",i)
                vrs = valor("RS",c,"v",i)
                # A faixa agregada do RS assegura qrs > 0, e a regra
                # de coerência assegura vrs > 0, antes deste cálculo.
                relativo = (valor(m,c,"v",i)/q)/(vrs/qrs)
                if not minimo <= relativo <= maximo:
                    mensagem = f"PAM: preço implícito fora de escala: {m}, {c}, {ano}, {relativo:.6f} vezes RS"
                    if q >= VOLUME_MINIMO_PRECO or valor(m,c,"ha",i) >= AREA_MINIMA_PRECO:
                        raise ValueError(mensagem)
                    print(f"ALERTA {mensagem} (quantidade municipal abaixo de 100 t e área abaixo de 100 ha)")
                elif relativo < .5:
                    print(f"ALERTA PAM: preço implícito abaixo de 0,5: {m}, {c}, {ano}, {relativo:.6f} vezes RS")


class TestIntegridadePAM(unittest.TestCase):
    def setUp(self):
        self.municipios = [f"M{i}" for i in range(40)] + sorted(SEM_SERIE_ARROZ)
        self.recorte = self.municipios[:24]
        self.dados = {
            "anos": [str(a) for a in range(2005, 2020)],
            "ipca": [1.0+(14-i)/20 for i in range(15)],
            "total": {m: [80]*15 for m in self.municipios + ["RS"]},
            "linhas": {m: {c: {"ha": [10]*15, "col": [10]*15, "q": [30 if c=="Soja" else 80]*15, "v": [40]*15}
                           for c in CULTURAS} for m in self.municipios + ["RS"]},
        }
        self.dados["total"]["RS"] = [8000]*15
        for c in CULTURAS:
            self.dados["linhas"]["RS"][c] = {"ha": [1000]*15, "col": [1000]*15, "q": [3000 if c=="Soja" else 8000]*15, "v": [4000]*15}

    def validar(self):
        validar_pam(self.dados, self.municipios, self.recorte)

    def falha(self, mensagem):
        with self.assertRaisesRegex(ValueError, mensagem):
            self.validar()

    def zerar(self, m, c):
        for k in CAMPOS:
            self.dados["linhas"][m][c][k][0] = 0

    def test_zero_legitimo(self):
        self.zerar("M0", "Soja")
        self.validar()

    def test_nulo_nao_e_zero(self):
        self.dados["linhas"]["M0"]["Soja"]["q"][0] = None
        self.falha("dado essencial ausente")

    def test_cultura_ausente(self):
        del self.dados["linhas"]["M0"]["Arroz"]
        self.falha("cultura ausente")

    def test_municipio_ausente(self):
        del self.dados["linhas"]["M0"]
        self.falha("municípios ausentes")

    def test_total_ausente(self):
        self.dados["total"]["RS"][0] = None
        self.falha("total ausente")

    def test_ano_repetido(self):
        self.dados["anos"][1] = "2005"
        self.falha("anos faltantes")

    def test_area_inconsistente(self):
        self.dados["linhas"]["M0"]["Soja"]["col"][0] = 11
        self.falha("área colhida")

    def test_nan(self):
        self.dados["linhas"]["M0"]["Soja"]["q"][0] = float("nan")
        self.falha("valor inválido")

    def test_numero_negativo(self):
        self.dados["linhas"]["M0"]["Soja"]["q"][0] = -1
        self.falha("valor inválido")

    def test_denominador_zerado(self):
        for m in self.recorte:
            self.zerar(m, "Soja")
        self.falha("denominador de produtividade")

    def test_parte_maior_que_total(self):
        self.dados["linhas"]["M0"]["Soja"]["v"][0] = 100
        self.falha("superam total")

    def test_recorte_supera_estado(self):
        self.dados["linhas"]["RS"]["Soja"]["q"][0] = 10
        self.falha("recorte supera RS")

    def test_producao_sem_area(self):
        self.dados["linhas"]["M0"]["Soja"]["ha"][0] = 0
        self.dados["linhas"]["M0"]["Soja"]["col"][0] = 0
        self.falha("produção positiva sem área plantada")

    # As sete regras do parecer sem teste próprio.
    def test_serie_curta(self):
        self.dados["anos"] = self.dados["anos"][:14]
        self.falha("menor que 15")

    def test_recorte_invalido(self):
        self.recorte[0] = self.recorte[1]
        self.falha("recorte territorial")

    def test_tamanho_total_invalido(self):
        self.dados["total"]["M0"].pop()
        self.falha("total com tamanho")

    def test_campo_inesperado(self):
        self.dados["linhas"]["M0"]["Soja"]["extra"] = [0]*15
        self.falha("campos inesperados")

    def test_tamanho_serie_invalido(self):
        self.dados["linhas"]["M0"]["Soja"]["q"].pop()
        self.falha("tamanho inválido")

    def test_total_regional_supera_estado(self):
        self.dados["total"]["M0"][0] = 9000
        self.falha("valor regional supera RS")

    def test_denominador_valor_zerado(self):
        for m in self.recorte:
            for c in CULTURAS:
                self.zerar(m,c)
            self.dados["total"][m][0] = 0
        self.falha("denominador do valor zerado")

    # Cobertura dos 42 e das exceções.
    def test_nulo_fora_dos_24(self):
        self.dados["linhas"]["M39"]["Soja"]["ha"][0] = None
        self.falha("dado essencial ausente")

    def test_cultura_ausente_fora_dos_24(self):
        del self.dados["linhas"]["M39"]["Soja"]
        self.falha("cultura ausente")

    def test_nulo_rs(self):
        self.dados["linhas"]["RS"]["Arroz"]["v"][0] = None
        self.falha("dado essencial ausente")

    def test_excecoes_arroz_omitido(self):
        for m in SEM_SERIE_ARROZ:
            del self.dados["linhas"][m]["Arroz"]
        self.validar()

    def test_excecao_nao_autoriza_nulo(self):
        self.dados["linhas"]["Arroio do Padre"]["Arroz"]["q"][0] = None
        self.falha("dado essencial ausente")

    def test_excecao_nao_autoriza_ausencia_soja(self):
        del self.dados["linhas"]["Morro Redondo"]["Soja"]
        self.falha("cultura ausente")

    def test_42_superam_rs(self):
        self.dados["linhas"]["RS"]["Soja"]["q"][0] = 1000
        self.falha("recorte supera RS: 42")

    # Escala: tetos municipais, mínimos agregados, sem mínimo municipal.
    def test_teto_municipal_soja(self):
        self.dados["linhas"]["M39"]["Soja"]["q"][0] = 61
        self.falha("produtividade municipal fora de escala")

    def test_teto_municipal_arroz(self):
        self.dados["linhas"]["M0"]["Arroz"]["q"][0] = 131
        self.falha("produtividade municipal fora de escala")

    def test_sem_minimo_municipal(self):
        self.dados["linhas"]["M0"]["Soja"]["q"][0] = .18  # 18 kg/ha
        self.dados["linhas"]["M0"]["Soja"]["v"][0] = .24  # preço coerente
        self.validar()

    def test_perda_total_municipal_com_area_plantada(self):
        self.dados["linhas"]["M0"]["Soja"]["col"][0] = 0
        self.dados["linhas"]["M0"]["Soja"]["q"][0] = 0
        self.dados["linhas"]["M0"]["Soja"]["v"][0] = 0
        self.validar()

    def test_minimo_agregado_24_soja(self):
        for m in self.recorte:
            self.dados["linhas"][m]["Soja"]["q"][0] = 2
        self.falha("produtividade agregada fora de escala: 24 municípios, Soja")

    def test_minimo_agregado_24_arroz(self):
        for m in self.recorte:
            self.dados["linhas"][m]["Arroz"]["q"][0] = 29
        self.falha("produtividade agregada fora de escala: 24 municípios, Arroz")

    def test_minimo_agregado_42_soja(self):
        for m in self.municipios:
            self.dados["linhas"][m]["Soja"]["q"][0] = 3 if m in self.recorte else 1
        self.falha("produtividade agregada fora de escala: 42 municípios, Soja")

    def test_minimo_agregado_42_arroz(self):
        for m in self.municipios:
            self.dados["linhas"][m]["Arroz"]["q"][0] = 30 if m in self.recorte else 1
        self.falha("produtividade agregada fora de escala: 42 municípios, Arroz")

    def test_minimos_agregados_rs(self):
        for c in CULTURAS:
            with self.subTest(c=c):
                self.setUp()
                self.dados["linhas"]["RS"][c]["ha"][0] = 100000
                self.falha("produtividade agregada fora de escala: RS, "+c)

    def test_tetos_agregados_rs(self):
        for c in CULTURAS:
            with self.subTest(c=c):
                self.setUp()
                self.dados["linhas"]["RS"][c]["q"][0] = FAIXAS[c][1]+1
                self.falha("produtividade agregada fora de escala: RS, "+c)

    def test_limites_inclusivos(self):
        for c,(minimo,maximo) in FAIXAS.items():
            with self.subTest(c=c):
                self.setUp()
                for m in self.municipios:
                    self.dados["linhas"][m][c]["q"][0] = maximo/100
                self.dados["linhas"]["RS"][c]["q"][0] = maximo
                self.validar()
                for m in self.municipios:
                    self.dados["linhas"][m][c]["q"][0] = minimo/100
                self.dados["linhas"]["RS"][c]["q"][0] = minimo
                self.validar()

    # Fechamento estadual, IPCA e coerência física/econômica.
    def test_total_rs_inflado(self):
        self.dados["total"]["RS"][0] *= 10
        self.falha("soma das culturas do RS não fecha")

    def test_total_rs_reduzido(self):
        self.dados["linhas"]["RS"]["Trigo"] = {"ha":[100]*15,"col":[100]*15,"q":[100]*15,"v":[1000]*15}
        self.dados["total"]["RS"] = [9000]*15
        self.dados["total"]["RS"][0] = 8500
        self.falha("soma das culturas do RS não fecha")

    def test_tolerancia_fechamento_rs(self):
        self.dados["total"]["RS"][0] = 8016
        self.validar()
        self.dados["total"]["RS"][0] = 8017
        self.falha("soma das culturas do RS não fecha")

    def test_ipca_invalidos(self):
        for v in (None,0,.99,float("nan"),float("inf"),"1",True):
            with self.subTest(v=v):
                self.setUp()
                self.dados["ipca"][0] = v
                self.falha("fator IPCA inválido")

    def test_ipca_tamanho(self):
        self.dados["ipca"].pop()
        self.falha("tamanho da série IPCA")

    def test_ipca_ultimo_ano(self):
        self.dados["ipca"][-1] = 1.01
        self.falha("último ano")

    def test_area_colhida_sem_producao(self):
        self.dados["linhas"]["M0"]["Soja"]["q"][0] = 0
        self.falha("área colhida positiva sem produção")

    def test_producao_sem_area_colhida(self):
        self.dados["linhas"]["M0"]["Arroz"]["col"][0] = 0
        self.falha("produção positiva sem área colhida")

    def test_producao_sem_valor(self):
        self.volume_100("M0","Soja")
        self.dados["linhas"]["M0"]["Soja"]["v"][0] = 0
        self.falha_exata("PAM: produção positiva sem valor: M0, Soja, 2005")

    def test_producao_sem_valor_abaixo_100_adverte(self):
        self.volume_100("M0","Soja",99)
        self.dados["linhas"]["M0"]["Soja"]["v"][0] = 0
        saida=StringIO()
        with redirect_stdout(saida):
            self.validar()
        self.assertIn("ALERTA PAM: produção positiva sem valor: M0, Soja, 2005 (quantidade municipal abaixo de 100 t e área abaixo de 100 ha)",saida.getvalue())

    def test_producao_sem_valor_rs_bloqueia_mesmo_abaixo_100(self):
        self.dados["linhas"]["RS"]["Soja"]["q"][0] = 99
        self.dados["linhas"]["RS"]["Soja"]["v"][0] = 0
        self.falha_exata("PAM: produção positiva sem valor: RS, Soja, 2005")

    def test_outra_cultura_valor_arredondado_zero(self):
        self.dados["linhas"]["M0"]["Limão"] = {"ha":[1]*15,"col":[1]*15,"q":[1]*15,"v":[0]*15}
        self.validar()

    def test_azeitona_sem_regra_essencial_de_integridade(self):
        # A cultura só é essencial na comparação histórica. Pode ter
        # ausência, lacuna, safra pequena ou valor arredondado a zero.
        self.dados["linhas"]["M0"]["Azeitona"]={"ha":[1]*15,"col":[1]*15,"q":[None]*15,"v":[None]*15}
        self.dados["linhas"]["M0"]["Azeitona"]["q"][0]=1
        self.dados["linhas"]["M0"]["Azeitona"]["v"][0]=0
        self.validar()

    def falha_exata(self, mensagem):
        with self.assertRaisesRegex(ValueError, "^"+re.escape(mensagem)+"$"):
            self.validar()

    def volume_100(self,m,c,q=100):
        serie=self.dados["linhas"][m][c]
        fator=q/serie["q"][0]
        v_antigo=serie["v"][0]
        for k in CAMPOS:
            serie[k][0] *= fator
        serie["q"][0]=q
        self.dados["total"][m][0] += serie["v"][0]-v_antigo

    # Preço implícito: alteramos apenas v ou q dentro da faixa de produtividade
    # e mantemos os totais ajustados quando necessário.
    def test_preco_soja_abaixo_minimo(self):
        self.volume_100("M0","Soja")
        self.dados["linhas"]["M0"]["Soja"]["v"][0] *= .25
        self.falha_exata("PAM: preço implícito fora de escala: M0, Soja, 2005, 0.250000 vezes RS")

    def test_preco_arroz_abaixo_minimo(self):
        self.volume_100("M0","Arroz")
        self.dados["linhas"]["M0"]["Arroz"]["v"][0] *= .375
        self.falha_exata("PAM: preço implícito fora de escala: M0, Arroz, 2005, 0.375000 vezes RS")

    def test_preco_acima_maximo(self):
        for c in CULTURAS:
            with self.subTest(c=c):
                self.setUp()
                self.volume_100("M0",c)
                v=self.dados["linhas"]["M0"][c]["v"][0]
                self.dados["linhas"]["M0"][c]["v"][0] *= 2.5
                self.dados["total"]["M0"][0] += 1.5*v
                self.falha_exata(f"PAM: preço implícito fora de escala: M0, {c}, 2005, 2.500000 vezes RS")

    def test_preco_fora_da_faixa_abaixo_100_adverte(self):
        for c in CULTURAS:
            for fator in (.25,2.5):
                with self.subTest(c=c,fator=fator):
                    self.setUp()
                    self.volume_100("M0",c,99)
                    v=self.dados["linhas"]["M0"][c]["v"][0]
                    self.dados["linhas"]["M0"][c]["v"][0] *= fator
                    self.dados["total"]["M0"][0] += (fator-1)*v
                    saida=StringIO()
                    with redirect_stdout(saida):
                        self.validar()
                    self.assertIn(f"ALERTA PAM: preço implícito fora de escala: M0, {c}, 2005, {fator:.6f} vezes RS (quantidade municipal abaixo de 100 t e área abaixo de 100 ha)",saida.getvalue())

    def test_grande_area_baixo_volume_preco_bloqueia(self):
        # A produção anormalmente baixa não pode usar a exceção de volume
        # se a área plantada é grande. O preço relativo aqui está fora da faixa.
        self.dados["linhas"]["M0"]["Soja"]["ha"][0] = 42000
        self.dados["linhas"]["M0"]["Soja"]["col"][0] = 42000
        self.dados["linhas"]["M0"]["Soja"]["q"][0] = 67.2
        self.dados["linhas"]["M0"]["Soja"]["v"][0] = 1
        # Preservar escala agregada e limites territoriais para isolar preço.
        for m in self.recorte[1:]:
            self.dados["linhas"][m]["Soja"]["ha"][0] = 1000
            self.dados["linhas"][m]["Soja"]["col"][0] = 1000
            self.dados["linhas"][m]["Soja"]["q"][0] = 3000
            self.dados["linhas"][m]["Soja"]["v"][0] = 4000
            self.dados["total"][m][0] = 4040
        self.dados["linhas"]["RS"]["Soja"]["ha"][0] = 100000
        self.dados["linhas"]["RS"]["Soja"]["col"][0] = 100000
        self.dados["linhas"]["RS"]["Soja"]["q"][0] = 300000
        self.dados["linhas"]["RS"]["Soja"]["v"][0] = 400000
        self.dados["total"]["RS"][0] = 404000
        self.falha_exata("PAM: preço implícito fora de escala: M0, Soja, 2005, 0.011161 vezes RS")

    def test_grande_area_producao_sem_valor_bloqueia(self):
        serie=self.dados["linhas"]["M0"]["Soja"]
        serie["ha"][0]=42000
        serie["col"][0]=42000
        serie["q"][0]=67.2
        serie["v"][0]=0
        self.falha_exata("PAM: produção positiva sem valor: M0, Soja, 2005")

    def test_area_99_baixo_volume_adverte(self):
        for valor,mensagem in (
            (10,"ALERTA PAM: preço implícito fora de escala: M0, Soja, 2005, 0.250000 vezes RS (quantidade municipal abaixo de 100 t e área abaixo de 100 ha)"),
            (0,"ALERTA PAM: produção positiva sem valor: M0, Soja, 2005 (quantidade municipal abaixo de 100 t e área abaixo de 100 ha)")):
            with self.subTest(valor=valor):
                self.setUp()
                serie=self.dados["linhas"]["M0"]["Soja"]
                serie["ha"][0]=99
                antigo=serie["v"][0]
                serie["v"][0]=valor
                self.dados["total"]["M0"][0]+=valor-antigo
                saida=StringIO()
                with redirect_stdout(saida):
                    self.validar()
                self.assertIn(mensagem,saida.getvalue().splitlines())

    def test_area_limite_100_preco_bloqueia(self):
        serie=self.dados["linhas"]["M0"]["Soja"]
        serie["ha"][0]=100
        serie["v"][0]=10
        self.falha_exata("PAM: preço implícito fora de escala: M0, Soja, 2005, 0.250000 vezes RS")

    def test_area_limite_100_sem_valor_bloqueia(self):
        serie=self.dados["linhas"]["M0"]["Soja"]
        serie["ha"][0]=100
        serie["v"][0]=0
        self.falha_exata("PAM: produção positiva sem valor: M0, Soja, 2005")

    def test_preco_abaixo_meio_alerta_sem_bloqueio(self):
        for c in CULTURAS:
            with self.subTest(c=c):
                self.setUp()
                self.dados["linhas"]["M0"][c]["v"][0] = 18
                saida=StringIO()
                with redirect_stdout(saida):
                    self.validar()
                self.assertIn(f"ALERTA PAM: preço implícito abaixo de 0,5: M0, {c}, 2005, 0.450000 vezes RS",saida.getvalue())

    def test_preco_limites_inclusivos(self):
        for c,(minimo,maximo) in FAIXAS_PRECO.items():
            with self.subTest(c=c):
                self.setUp()
                # Preço estadual unitário e quantidades múltiplas de 3;
                # testar limites exatos, sem ruído de ponto flutuante.
                self.dados["linhas"]["RS"][c]["q"][0] = 4000
                self.volume_100("M0",c,300)
                self.dados["linhas"]["M0"][c]["v"][0] = 300*minimo
                self.dados["total"]["M0"][0] = 40+300*minimo
                saida=StringIO()
                with redirect_stdout(saida):
                    self.validar()
                self.assertNotIn("fora de escala",saida.getvalue())
                self.dados["linhas"]["M0"][c]["v"][0] = 300*maximo
                self.dados["total"]["M0"][0] = 40+300*maximo
                self.validar()

    def test_preco_meio_sem_alerta(self):
        self.dados["linhas"]["M0"]["Soja"]["v"][0] = 20
        saida=StringIO()
        with redirect_stdout(saida):
            self.validar()
        self.assertNotIn("ALERTA PAM:",saida.getvalue())

    def test_preco_com_quantidade_zero_nao_divide(self):
        self.zerar("M0","Soja")
        saida=StringIO()
        with redirect_stdout(saida):
            self.validar()
        self.assertNotIn("ALERTA PAM:",saida.getvalue())

    def test_valor_rs_vezes_dez(self):
        self.volume_100("Arroio do Padre","Arroz")
        for serie in self.dados["linhas"]["RS"].values():
            serie["v"][0] *= 10
        self.dados["total"]["RS"][0] *= 10
        self.falha_exata("PAM: preço implícito fora de escala: Arroio do Padre, Arroz, 2005, 0.100000 vezes RS")

    def test_ipca_fatores_iguais(self):
        self.dados["ipca"][1] = self.dados["ipca"][0]
        self.falha_exata("PAM: IPCA não estritamente decrescente: 2005 a 2006")

    def test_ipca_fator_crescente(self):
        self.dados["ipca"][1] = self.dados["ipca"][0]+.01
        self.falha_exata("PAM: IPCA não estritamente decrescente: 2005 a 2006")


def testar_validacao():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestIntegridadePAM)
    resultado = unittest.TextTestRunner(verbosity=1).run(suite)
    if not resultado.wasSuccessful():
        raise SystemExit("Falha nos testes de integridade da PAM")


if __name__ == "__main__":
    testar_validacao()
