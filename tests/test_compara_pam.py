"""Testes sintéticos do comparador; independentes da fonte e da rede."""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import compara_pam as cp


class TestComparaPAM(unittest.TestCase):
    def setUp(self):
        self.municipios=[f"M{i}" for i in range(24)] + ["RS"]
        self.a={"anos":["2024","2025"],"ipca":[1.05,1],
                "total":{}, "linhas":{}}
        for i,m in enumerate(self.municipios):
            self.a["total"][m]=[100+i,130+i]
            self.a["linhas"][m]={
                "Soja":{"ha":[10,11],"col":[10,11],"q":[30+i,35+i],"v":[40+i,50+i]},
                "Arroz":{"ha":[10,11],"col":[10,11],"q":[80+i,85+i],"v":[30,40]},
                "Trigo":{"ha":[10,11],"col":[10,11],"q":[20,22],"v":[30,40]}}
        self.b=copy.deepcopy(self.a)

    def comparar(self):
        return cp.comparar(self.a,self.b)

    def erros(self):
        return [m for m in self.comparar() if m.nivel=="ERRO"]

    def erro_unico(self,m,c,k,a,antigo,novo,motivo):
        self.assertEqual(self.erros(),[cp.Mudanca("ERRO",m,c,k,a,antigo,novo,motivo)])

    def novo_ano(self):
        self.b["anos"].append("2026")
        self.b["ipca"]=[round(v*1.04,6) for v in self.b["ipca"]]+[1]
        for m,total in self.b["total"].items():
            total.append(total[-1])
            for s in self.b["linhas"][m].values():
                for v in s.values():
                    v.append(v[-1])

    def test_identicos(self):
        self.assertEqual(self.comparar(),[])

    def test_ano_novo_sem_revisao(self):
        self.novo_ano()
        mudancas=self.comparar()
        self.assertEqual(len(mudancas),25*13)
        self.assertTrue(all(m.nivel=="INFO" and m.ano=="2026" and m.motivo=="ano novo" for m in mudancas))

    def test_ano_novo_com_revisao(self):
        self.novo_ano()
        self.b["linhas"]["M0"]["Soja"]["q"][0]=31
        self.erro_unico("M0","Soja","q","2024",30,31,"revisão de valor publicado")

    def test_ano_em_posicao_diferente(self):
        self.b["anos"].reverse()
        self.b["ipca"].reverse()
        for m,t in self.b["total"].items():
            t.reverse()
            for s in self.b["linhas"][m].values():
                for v in s.values():
                    v.reverse()
        self.assertEqual(self.comparar(),[])

    def test_revisao_uma_celula(self):
        self.b["linhas"]["M0"]["Soja"]["q"][0]=31
        self.erro_unico("M0","Soja","q","2024",30,31,"revisão de valor publicado")

    def test_dois_municipios_trocados(self):
        for k in ("linhas","total"):
            self.b[k]["M0"],self.b[k]["M1"]=self.b[k]["M1"],self.b[k]["M0"]
        self.assertEqual({m.municipio for m in self.erros()},{"M0","M1"})
        self.assertTrue(all(m.motivo=="revisão de valor publicado" for m in self.erros()))

    def test_dois_anos_trocados(self):
        self.b["ipca"].reverse()
        for m,t in self.b["total"].items():
            t.reverse()
            for s in self.b["linhas"][m].values():
                for v in s.values():
                    v.reverse()
        self.assertEqual({m.ano for m in self.erros() if m.cultura!="IPCA"},{"2024","2025"})
        self.assertTrue(any(m.motivo=="razão IPCA histórica alterada" for m in self.erros()))

    def test_soja_pela_metade_24_municipios(self):
        for m in self.municipios[:-1]:
            self.b["linhas"][m]["Soja"]["q"][1]/=2
        erros=self.erros()
        self.assertEqual(len(erros),24)
        self.assertTrue(all(m.cultura=="Soja" and m.campo=="q" and cp.variacao(m.antigo,m.novo)=="-50%" for m in erros))

    def test_valor_rs_vezes_dez(self):
        self.b["total"]["RS"][1]*=10
        for s in self.b["linhas"]["RS"].values():
            s["v"][1]*=10
        erros=self.erros()
        self.assertEqual({m.cultura for m in erros},{"Arroz","Soja","Total"})
        self.assertTrue(all(cp.variacao(m.antigo,m.novo)=="900%" for m in erros))
        self.assertTrue(any(m.cultura=="Trigo" and m.nivel=="ALERTA" for m in self.comparar()))

    def test_total_alterado(self):
        self.b["total"]["M0"][1]=131
        self.erro_unico("M0","Total","v","2025",130,131,"revisão de valor publicado")

    def test_outra_cultura_alerta(self):
        self.b["linhas"]["M0"]["Trigo"]["ha"][0]=11
        self.assertEqual(self.comparar(),[cp.Mudanca("ALERTA","M0","Trigo","ha","2024",10,11,"revisão de valor publicado")])

    def test_valor_virou_nulo(self):
        self.b["linhas"]["M0"]["Arroz"]["q"][0]=None
        self.erro_unico("M0","Arroz","q","2024",80,None,"valor virou nulo")

    def test_nulo_virou_valor(self):
        self.a["linhas"]["M0"]["Trigo"]["q"][0]=None
        self.assertEqual(self.comparar(),[cp.Mudanca("ALERTA","M0","Trigo","q","2024",None,20,"nulo virou valor")])

    def test_zero_antigo_sem_divisao(self):
        self.a["linhas"]["M0"]["Soja"]["q"][0]=0
        m=self.erros()[0]
        self.assertEqual(cp.variacao(m.antigo,m.novo),"n/a")
        self.assertIn("\t0\t30\tn/a\t",m.linha())

    def test_cultura_entrando_e_saindo(self):
        del self.b["linhas"]["M0"]["Arroz"]
        self.b["linhas"]["M0"]["Milho"]=copy.deepcopy(self.b["linhas"]["M0"]["Trigo"])
        mudancas=self.comparar()
        self.assertEqual(len(self.erros()),8)
        self.assertTrue(all(m.motivo=="cultura ou campo saiu" and m.novo is cp.AUSENTE for m in self.erros()))
        self.assertEqual(len([m for m in mudancas if m.cultura=="Milho" and m.nivel=="ALERTA" and m.motivo=="cultura ou campo entrou"]),8)

    def test_municipio_entrando_e_saindo(self):
        for k in ("linhas","total"):
            self.b[k]["Novo"]=self.b[k].pop("M0")
        erros=self.erros()
        self.assertEqual({m.motivo for m in erros},{"município entrou","município saiu"})
        self.assertEqual({m.municipio for m in erros},{"M0","Novo"})

    def test_ano_publicado_removido(self):
        self.b["anos"].pop(0)
        self.b["ipca"].pop(0)
        for m,t in self.b["total"].items():
            t.pop(0)
            for s in self.b["linhas"][m].values():
                for v in s.values():
                    v.pop(0)
        self.assertTrue(any(m.motivo=="ano publicado removido" for m in self.erros()))
        self.assertIn(cp.Mudanca("ERRO","RS","IPCA","razão anual","2024–2025",1.05,cp.AUSENTE,"par IPCA histórico removido"),self.erros())

    def test_ipca_rebase_tolerancia(self):
        self.novo_ano()
        self.b["ipca"][0]+=0.000001
        self.assertEqual(self.erros(),[])

    def test_ipca_mudanca_razao(self):
        self.b["ipca"][0]=1.07
        self.erro_unico("RS","IPCA","razão anual","2024–2025",1.05,1.07,"razão IPCA histórica alterada")

    # Cinco regressões que sobreviviam aos testes anteriores.
    def test_ipca_desvio_pequeno_acima_da_tolerancia(self):
        self.b["ipca"][0]=1.05002
        self.erro_unico("RS","IPCA","razão anual","2024–2025",1.05,1.05002,"razão IPCA histórica alterada")

    def test_insercao_ano_antigo_nao_e_ano_novo(self):
        self.b["anos"].insert(0,"2023")
        self.b["ipca"].insert(0,1.1)
        for m,t in self.b["total"].items():
            t.insert(0,t[0])
            for serie in self.b["linhas"][m].values():
                for v in serie.values():
                    v.insert(0,v[0])
        mudancas=self.comparar()
        self.assertEqual(len(self.erros()),25*9)
        self.assertTrue(all(m.ano=="2023" and m.nivel!="INFO" for m in mudancas))

    def test_municipios_diferentes_entre_linhas_e_total(self):
        self.b["total"].pop("M0")
        with self.assertRaisesRegex(ValueError,"^PAM: municípios divergentes entre linhas e total$"):
            self.comparar()

    def test_valor_nao_numerico(self):
        self.b["linhas"]["M0"]["Soja"]["q"][0]="30"
        with self.assertRaisesRegex(ValueError,"^PAM: valor não numérico: M0, Soja, q, 2024$"):
            self.comparar()

    def test_campos_inesperados(self):
        self.b["linhas"]["M0"]["Soja"]["extra"]=[0,0]
        with self.assertRaisesRegex(ValueError,"^PAM: estrutura de campos inválida: M0, Soja$"):
            self.comparar()

    def test_anos_duplicados(self):
        self.b["anos"][1]="2024"
        with self.assertRaisesRegex(ValueError,"^PAM: lista de anos inválida ou duplicada$"):
            self.comparar()

    def test_serie_incompativel(self):
        self.b["linhas"]["M0"]["Soja"]["q"].pop()
        with self.assertRaisesRegex(ValueError,"^PAM: tamanho da série incompatível: M0, Soja, q$"):
            self.comparar()

    def test_ipca_invalido(self):
        self.b["ipca"][0]=None
        with self.assertRaisesRegex(ValueError,"^PAM: fatores IPCA inválidos para comparação$"):
            self.comparar()

    def test_sem_versao_anterior_head(self):
        with patch.object(cp.subprocess,"run",return_value=subprocess.CompletedProcess([],128,"","fatal")):
            with contextlib.redirect_stderr(io.StringIO()) as saida, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cp.main([]),2)
            self.assertEqual(saida.getvalue().strip(),"ERRO: PAM: versão anterior indisponível em HEAD; revisão obrigatória")

    def test_cli_arquivo_ausente(self):
        with tempfile.TemporaryDirectory() as pasta:
            ausente=str(Path(pasta)/"ausente.json")
            with contextlib.redirect_stderr(io.StringIO()) as saida, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cp.main([ausente,ausente]),2)
            self.assertEqual(saida.getvalue().strip(),"ERRO: PAM: versão anterior indisponível; revisão obrigatória")

    def test_cli_saida_bloqueante_e_identicos(self):
        with tempfile.TemporaryDirectory() as pasta:
            a=Path(pasta)/"a.json"
            b=Path(pasta)/"b.json"
            a.write_text(json.dumps(self.a),encoding="utf-8")
            b.write_text(json.dumps(self.b),encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as saida:
                self.assertEqual(cp.main([str(a),str(b)]),0)
            self.assertIn("PAM: 0 divergências bloqueantes, 0 alertas, 0 informações.",saida.getvalue())
            self.assertIn("arquivos idênticos: nenhuma revisão a avaliar",saida.getvalue())
            self.assertIn("Referência anterior: "+str(a),saida.getvalue())
            self.assertIn("SHA-256 anterior: "+hashlib.sha256(a.read_bytes()).hexdigest(),saida.getvalue())
            self.assertIn("SHA-256 novo: "+hashlib.sha256(b.read_bytes()).hexdigest(),saida.getvalue())
            self.b["linhas"]["M0"]["Soja"]["q"][0]=31
            b.write_text(json.dumps(self.b),encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as saida:
                self.assertEqual(cp.main([str(a),str(b)]),1)
            self.assertIn("ERRO\tM0\tSoja\tq\t2024\t30\t31",saida.getvalue())
            self.assertIn("Revisão obrigatória: Eduardo precisa decidir; divergência não comprova erro na fonte.",saida.getvalue())

    def test_base_anterior_apos_commitar_revisao(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz=Path(pasta)
            caminho=raiz/cp.ARQUIVO
            caminho.parent.mkdir(parents=True)
            def git(*args):
                return subprocess.run(["git",*args],cwd=raiz,check=True,capture_output=True,text=True).stdout.strip()
            git("init","-q")
            git("config","user.name","Teste local")
            git("config","user.email","teste@example.invalid")
            antigo=json.dumps(self.a).encode("utf-8")
            caminho.write_bytes(antigo)
            git("add",cp.ARQUIVO)
            git("commit","-qm","anterior")
            ref=git("rev-parse","HEAD")
            git("update-ref","refs/remotes/origin/main",ref)
            self.b["linhas"]["M0"]["Soja"]["q"][0]=31
            novo=json.dumps(self.b).encode("utf-8")
            caminho.write_bytes(novo)
            git("add",cp.ARQUIVO)
            git("commit","-qm","revisão")
            with patch.object(cp,"RAIZ",raiz):
                with contextlib.redirect_stdout(io.StringIO()) as saida:
                    self.assertEqual(cp.main([]),0)
                self.assertIn("arquivos idênticos: nenhuma revisão a avaliar",saida.getvalue())
                for base in (ref,"origin/main"):
                    with self.subTest(base=base), contextlib.redirect_stdout(io.StringIO()) as saida:
                        self.assertEqual(cp.main(["--base",base]),1)
                        texto=saida.getvalue()
                        self.assertIn("Referência anterior: "+base,texto)
                        self.assertIn("SHA-256 anterior: "+hashlib.sha256(antigo).hexdigest(),texto)
                        self.assertIn("SHA-256 novo: "+hashlib.sha256(novo).hexdigest(),texto)
                        self.assertIn("ERRO\tM0\tSoja\tq\t2024\t30\t31",texto)
                        self.assertNotIn("arquivos idênticos",texto)


class TestAnoNovo(unittest.TestCase):
    def setUp(self):
        self.a={"anos":["2025"],"ipca":[1],"total":{},"linhas":{}}
        for m in [*cp.TODOS,"RS"]:
            fator=100 if m=="RS" else 1
            self.a["linhas"][m]={c:{"ha":[500*fator],"col":[500*fator],"q":[1000*fator],"v":[2000*fator]} for c in ("Arroz","Soja")}
            self.a["total"][m]=[4000*fator]
        self.a["linhas"]["Bagé"]["Azeitona"]={"ha":[10],"col":[0],"q":[0],"v":[0]}
        self.b=copy.deepcopy(self.a)
        self.b["anos"].append("2026")
        self.b["ipca"]=[1.04,1]
        for m,t in self.b["total"].items():
            t.append(t[-1])
            for serie in self.b["linhas"][m].values():
                for v in serie.values():
                    v.append(v[-1])

    def eventos(self):
        return cp.relatorio_ano_novo(self.a,self.b)

    def area(self):
        return [m for m in self.eventos() if m.municipio=="Bagé" and m.cultura=="Soja" and m.campo=="ha" and m.nivel=="ALERTA"]

    def test_area_dobra_com_limites(self):
        for valor,esperado in ((1000,False),(1001,True),(250,False),(249,True)):
            with self.subTest(valor=valor):
                self.b["linhas"]["Bagé"]["Soja"]["ha"][1]=valor
                eventos=self.area()
                self.assertEqual(bool(eventos),esperado)
                if esperado:
                    self.assertEqual(eventos,[cp.Mudanca("ALERTA","Bagé","Soja","ha","2025–2026",500,valor,
                        "área plantada mais que dobrou ou caiu a menos da metade (ano anterior >= 500 ha)")])

    def test_area_anterior_menor_500(self):
        self.a["linhas"]["Bagé"]["Soja"]["ha"][0]=499
        self.b["linhas"]["Bagé"]["Soja"]["ha"][1]=2000
        self.assertEqual(self.area(),[])

    def test_area_compara_versao_publicada(self):
        self.b["linhas"]["Bagé"]["Soja"]["ha"]=[2000,2000]
        self.assertEqual(self.area(),[cp.Mudanca("ALERTA","Bagé","Soja","ha","2025–2026",500,2000,
                         "área plantada mais que dobrou ou caiu a menos da metade (ano anterior >= 500 ha)")])

    def test_repeticao_tres_campos(self):
        evento=cp.Mudanca("ALERTA","Bagé","Soja","ha/col/q","2025–2026","500/500/1000","500/500/1000",
                         "área plantada, colhida e quantidade iguais ao ano anterior")
        self.assertIn(evento,self.eventos())
        for campo in ("ha","col","q"):
            with self.subTest(campo=campo):
                self.b["linhas"]["Bagé"]["Soja"][campo][1]+=1
                self.assertNotIn(evento,self.eventos())
                self.b["linhas"]["Bagé"]["Soja"][campo][1]-=1

    def test_metricas_tres_recortes_sem_limite(self):
        self.b["linhas"]["Bagé"]["Soja"]["q"][1]=500
        eventos=self.eventos()
        metricas=[m for m in eventos if m.motivo=="variação anual (sem limite de bloqueio)"]
        self.assertEqual(len(metricas),12)
        self.assertTrue(all(m.nivel=="ALERTA" for m in metricas))
        for nome,grupo in cp.RECORTES:
            for c in ("Arroz","Soja"):
                n=len(grupo) if nome!="RS" else 100
                q=1000*n-(500 if c=="Soja" and nome!="RS" else 0)
                self.assertIn(cp.Mudanca("ALERTA",nome,c,"produtividade (kg/ha plantado)","2025–2026",2000,1000*q/(500*n),"variação anual (sem limite de bloqueio)"),metricas)
                self.assertIn(cp.Mudanca("ALERTA",nome,c,"preço implícito (R$/t nominal)","2025–2026",2000,1000*(2000*n)/q,"variação anual (sem limite de bloqueio)"),metricas)

    def test_metrica_sem_denominador_ou_cobertura(self):
        self.b["linhas"]["Bagé"]["Soja"]["q"][1]=None
        for campo in ("produtividade (kg/ha plantado)","preço implícito (R$/t nominal)"):
            self.assertIn(cp.Mudanca("ALERTA","24 municípios","Soja",campo,"2025–2026",2000,None,
                                      "variação anual (sem limite de bloqueio)"),self.eventos())

    def test_resumo_registros_e_cobertura_azeitona(self):
        self.b["linhas"]["Bagé"]["Azeitona"]["q"][1]=None
        e=cp.Mudanca("INFO","24 municípios","Azeitona","q","2025–2026",0,None,
                     "resumo: soma dos registros; anterior: 1/24 números, 0 nulos, 23 ausentes; novo: 0/24 números, 1 nulos, 23 ausentes")
        self.assertIn(e,self.eventos())
        self.assertTrue(all(m.nivel=="INFO" for m in self.eventos() if m.cultura=="Azeitona"))

    def test_azeitona_historica_bloqueia(self):
        self.b["linhas"]["Bagé"]["Azeitona"]["q"][0]=None
        self.assertIn(cp.Mudanca("ERRO","Bagé","Azeitona","q","2025",0,None,"valor virou nulo"),cp.comparar(self.a,self.b))

    def test_azeitona_novo_ano_so_info(self):
        self.b["linhas"]["Bagé"]["Azeitona"]["q"][1]=123456
        mudancas=cp.comparar(self.a,self.b)+self.eventos()
        self.assertTrue(all(m.nivel=="INFO" for m in mudancas if m.cultura=="Azeitona"))

    def test_olival_novo_itaqui_historico_zerado(self):
        self.b["linhas"]["Itaqui"]["Azeitona"]={k:[0,v] for k,v in
                                               (("ha",10),("col",5),("q",8),("v",20))}
        mudancas=cp.comparar(self.a,self.b)
        self.assertFalse(any(m.nivel=="ERRO" for m in mudancas))
        self.assertEqual([m for m in mudancas if m.municipio=="Itaqui" and
                          m.cultura=="Azeitona" and m.ano=="2025"],
                         [cp.Mudanca("INFO","Itaqui","Azeitona",k,"2025",cp.AUSENTE,0,
                                     "cultura nova, histórico zerado") for k in sorted(cp.CAMPOS)])

    def test_serie_nova_valor_historico_bloqueia(self):
        self.b["linhas"]["Itaqui"]["Azeitona"]={k:[0,10] for k in cp.CAMPOS}
        self.b["linhas"]["Itaqui"]["Azeitona"]["ha"][0]=1
        mudancas=cp.comparar(self.a,self.b)
        self.assertEqual([m for m in mudancas if m.nivel=="ERRO"],
                         [cp.Mudanca("ERRO","Itaqui","Azeitona",k,"2025",cp.AUSENTE,
                                     1 if k=="ha" else 0,"cultura ou campo entrou")
                          for k in sorted(cp.CAMPOS)])

    def test_azeitona_bage_revisao_e_saida_bloqueiam(self):
        self.b["linhas"]["Bagé"]["Azeitona"]["ha"][0]=11
        self.assertIn(cp.Mudanca("ERRO","Bagé","Azeitona","ha","2025",10,11,
                                 "revisão de valor publicado"),cp.comparar(self.a,self.b))
        del self.b["linhas"]["Bagé"]["Azeitona"]
        self.assertEqual([m for m in cp.comparar(self.a,self.b) if m.nivel=="ERRO"],
                         [cp.Mudanca("ERRO","Bagé","Azeitona",k,"2025",
                                     10 if k=="ha" else 0,cp.AUSENTE,"cultura ou campo saiu")
                          for k in sorted(cp.CAMPOS)])

    def test_entrada_saida_zerada_todas_culturas(self):
        for cultura in ("Arroz","Soja","Azeitona","Trigo"):
            with self.subTest(cultura=cultura):
                self.setUp()
                self.a["linhas"]["Itaqui"].pop(cultura,None)
                self.b["linhas"]["Itaqui"][cultura]={k:[0,0] for k in cp.CAMPOS}
                self.assertEqual([m for m in cp.comparar(self.a,self.b) if m.municipio=="Itaqui"
                                  and m.cultura==cultura and m.ano=="2025"],
                                 [cp.Mudanca("INFO","Itaqui",cultura,k,"2025",cp.AUSENTE,0,
                                             "cultura nova, histórico zerado") for k in sorted(cp.CAMPOS)])
                self.a["linhas"]["Itaqui"][cultura]={k:[0] for k in cp.CAMPOS}
                del self.b["linhas"]["Itaqui"][cultura]
                self.assertEqual([m for m in cp.comparar(self.a,self.b) if m.municipio=="Itaqui"
                                  and m.cultura==cultura],
                                 [cp.Mudanca("INFO","Itaqui",cultura,k,"2025",0,cp.AUSENTE,
                                             "cultura retirada, histórico zerado") for k in sorted(cp.CAMPOS)])

    def test_historico_nulo_na_entrada_e_saida(self):
        for cultura,nivel in (("Azeitona","ERRO"),("Trigo","ALERTA")):
            with self.subTest(cultura=cultura):
                self.setUp()
                self.b["linhas"]["Itaqui"][cultura]={k:[None if k=="q" else 0,10] for k in cp.CAMPOS}
                self.assertEqual([m for m in cp.comparar(self.a,self.b) if m.municipio=="Itaqui"
                                  and m.cultura==cultura and m.ano=="2025"],
                                 [cp.Mudanca(nivel,"Itaqui",cultura,k,"2025",cp.AUSENTE,
                                             None if k=="q" else 0,"cultura ou campo entrou")
                                  for k in sorted(cp.CAMPOS)])
                self.a["linhas"]["Itaqui"][cultura]={k:[None if k=="q" else 0] for k in cp.CAMPOS}
                del self.b["linhas"]["Itaqui"][cultura]
                self.assertEqual([m for m in cp.comparar(self.a,self.b) if m.municipio=="Itaqui"
                                  and m.cultura==cultura],
                                 [cp.Mudanca(nivel,"Itaqui",cultura,k,"2025",None if k=="q" else 0,
                                             cp.AUSENTE,"cultura ou campo saiu") for k in sorted(cp.CAMPOS)])

    def test_serie_existente_zerada_para_nulo_nao_e_excecao(self):
        self.a["linhas"]["Itaqui"]["Azeitona"]={k:[0] for k in cp.CAMPOS}
        self.b["linhas"]["Itaqui"]["Azeitona"]={k:[0,0] for k in cp.CAMPOS}
        self.b["linhas"]["Itaqui"]["Azeitona"]["q"][0]=None
        self.assertIn(cp.Mudanca("ERRO","Itaqui","Azeitona","q","2025",0,None,
                                 "valor virou nulo"),cp.comparar(self.a,self.b))

    def test_repeticao_nao_alerta_se_colheita_ou_quantidade_mudam(self):
        for campo in ("col","q"):
            with self.subTest(campo=campo):
                self.setUp()
                self.b["linhas"]["Bagé"]["Soja"][campo][1]+=1
                self.assertFalse(any(m.municipio=="Bagé" and m.cultura=="Soja" and
                                     m.campo=="ha/col/q" for m in self.eventos()))

    def test_alertas_municipais_fora_dos_24(self):
        self.b["linhas"]["Pelotas"]["Soja"]["ha"][1]=1100
        self.assertIn(cp.Mudanca("ALERTA","Pelotas","Soja","ha","2025–2026",500,1100,
                     "área plantada mais que dobrou ou caiu a menos da metade (ano anterior >= 500 ha)"),self.eventos())
        self.assertIn(cp.Mudanca("ALERTA","Pelotas","Arroz","ha/col/q","2025–2026",
                     "500/500/1000","500/500/1000","área plantada, colhida e quantidade iguais ao ano anterior"),self.eventos())

    def test_recorte_42_inclui_18_adicionais(self):
        self.b["linhas"]["Pelotas"]["Soja"]["q"][1]=500
        eventos=self.eventos()
        self.assertIn(cp.Mudanca("ALERTA","42 municípios","Soja","produtividade (kg/ha plantado)",
                     "2025–2026",2000,1000*41500/21000,"variação anual (sem limite de bloqueio)"),eventos)
        self.assertIn(cp.Mudanca("ALERTA","24 municípios","Soja","produtividade (kg/ha plantado)",
                     "2025–2026",2000,2000,"variação anual (sem limite de bloqueio)"),eventos)
        self.assertIn(cp.Mudanca("INFO","42 municípios","Soja","q","2025–2026",42000,41500,
                     "resumo: soma dos registros; anterior: 42/42 números, 0 nulos, 0 ausentes; novo: 42/42 números, 0 nulos, 0 ausentes"),eventos)

    def test_alerta_area_municipal_arroz(self):
        self.b["linhas"]["Bagé"]["Arroz"]["ha"][1]=249
        self.assertIn(cp.Mudanca("ALERTA","Bagé","Arroz","ha","2025–2026",500,249,
                     "área plantada mais que dobrou ou caiu a menos da metade (ano anterior >= 500 ha)"),self.eventos())

    def test_arroz_duas_omissoes_declaradas_recorte_42(self):
        for m in ("Arroio do Padre","Morro Redondo"):
            del self.a["linhas"][m]["Arroz"]
            del self.b["linhas"][m]["Arroz"]
        eventos=self.eventos()
        self.assertIn(cp.Mudanca("INFO","42 municípios","Arroz","q","2025–2026",40000,40000,
                     "resumo: soma dos registros; anterior: 42/42 números, 0 nulos, 0 ausentes; novo: 42/42 números, 0 nulos, 0 ausentes"),eventos)
        for campo in ("produtividade (kg/ha plantado)","preço implícito (R$/t nominal)"):
            self.assertIn(cp.Mudanca("ALERTA","42 municípios","Arroz",campo,"2025–2026",
                         2000,2000,"variação anual (sem limite de bloqueio)"),eventos)

    def test_dois_anos_novos_usam_ano_anterior(self):
        self.b["linhas"]["Bagé"]["Soja"]["ha"][1]=1100
        self.b["anos"].append("2027")
        self.b["ipca"]=[round(v*1.04,6) for v in self.b["ipca"]]+[1]
        for m,t in self.b["total"].items():
            t.append(t[-1])
            for serie in self.b["linhas"][m].values():
                for v in serie.values():
                    v.append(v[-1])
        self.b["linhas"]["Bagé"]["Soja"]["ha"][2]=500
        eventos=self.eventos()
        for periodo,antes,depois in (("2025–2026",500,1100),("2026–2027",1100,500)):
            self.assertIn(cp.Mudanca("ALERTA","Bagé","Soja","ha",periodo,antes,depois,
                         "área plantada mais que dobrou ou caiu a menos da metade (ano anterior >= 500 ha)"),eventos)
            self.assertEqual(len([m for m in eventos if m.ano==periodo and
                                  m.motivo=="variação anual (sem limite de bloqueio)"]),12)
        self.assertFalse(any(m.nivel=="ERRO" for m in cp.comparar(self.a,self.b)))

    def test_resumo_padrao_e_detalhe(self):
        with tempfile.TemporaryDirectory() as pasta:
            a=Path(pasta)/"a.json"
            b=Path(pasta)/"b.json"
            a.write_text(json.dumps(self.a),encoding="utf-8")
            b.write_text(json.dumps(self.b),encoding="utf-8")
            for detalhe in (False,True):
                with self.subTest(detalhe=detalhe),contextlib.redirect_stdout(io.StringIO()) as saida:
                    self.assertEqual(cp.main(([ "--detalhe"] if detalhe else [])+[str(a),str(b)]),0)
                    texto=saida.getvalue()
                self.assertEqual("INFO\tBagé\tSoja\tha\t2026\tausente\t500" in texto,detalhe)
                self.assertIn("INFO\t24 municípios\tSoja\tha\t2025–2026\t12000\t12000",texto)
                self.assertIn("ALERTA\tBagé\tSoja\tha/col/q\t2025–2026",texto)

    def test_culturas_lista_cli_saida_2(self):
        self.b["linhas"]["Bagé"]=[]
        with tempfile.TemporaryDirectory() as pasta:
            a=Path(pasta)/"a.json"
            b=Path(pasta)/"b.json"
            a.write_text(json.dumps(self.a),encoding="utf-8")
            b.write_text(json.dumps(self.b),encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as saida:
                self.assertEqual(cp.main([str(a),str(b)]),2)
            self.assertEqual(saida.getvalue().strip(),"ERRO: PAM: culturas devem ser um objeto: Bagé")


def testar_comparacao():
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(TestComparaPAM)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(TestAnoNovo))
    resultado=unittest.TextTestRunner(verbosity=1).run(suite)
    if not resultado.wasSuccessful():
        raise SystemExit("Falha nos testes de comparação da PAM")


if __name__=="__main__":
    testar_comparacao()
