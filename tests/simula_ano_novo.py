"""Simulação manual sobre o último ano armazenado. Nunca grava os dados."""
import contextlib
import copy
import io
import json
from pathlib import Path

import compara_pam as cp
from integridade_pam import validar_pam


def candidato(anterior):
    b=copy.deepcopy(anterior)
    b["anos"].append(str(int(b["anos"][-1])+1))
    b["ipca"]=[round(v*1.04,6) for v in b["ipca"]]+[1]
    for m,t in b["total"].items():
        t.append(t[-1])
        for s in b["linhas"][m].values():
            for v in s.values():
                v.append(v[-1])
    return b


def area_bage(b):
    b["linhas"]["Bagé"]["Soja"]["ha"][-1]*=5


def escala_bage(b):
    s=b["linhas"]["Bagé"]["Soja"]
    v=s["v"][-1]
    s["q"][-1]/=1000
    s["v"][-1]/=1000
    b["total"]["Bagé"][-1]+=s["v"][-1]-v


def metade_soja(b):
    for m in cp.PAMPA:
        b["linhas"][m]["Soja"]["q"][-1]/=2


def valor_dez(b):
    for m,t in b["total"].items():
        t[-1]*=10
        for s in b["linhas"][m].values():
            if s["v"][-1] is not None:
                s["v"][-1]*=10


def main():
    arquivo=Path(__file__).resolve().parents[1]/cp.ARQUIVO
    a=json.loads(arquivo.read_bytes())
    for nome,alterar in (("baseline",lambda b:None),("área Bagé x5",area_bage),
                         ("quantidade e valor Bagé /1000",escala_bage),
                         ("soja pela metade nos 24",metade_soja),
                         ("todos os valores x10",valor_dez)):
        b=candidato(a)
        alterar(b)
        try:
            with contextlib.redirect_stdout(io.StringIO()) as saida:
                validar_pam(b,cp.TODOS,cp.PAMPA)
            resultado="PASSA"
        except ValueError as e:
            resultado="BLOQUEIA: "+str(e)
        mudancas=cp.comparar(a,b)
        relatorio=cp.relatorio_ano_novo(a,b)
        print(f"{b['anos'][-1]} {nome}: {resultado}")
        print(f"  divergências históricas: {sum(m.nivel=='ERRO' for m in mudancas)}")
        print(f"  alertas de área: {sum(m.nivel=='ALERTA' and m.campo=='ha' for m in relatorio)}; repetições ha/col/q: {sum(m.campo=='ha/col/q' for m in relatorio)}")
        for m in relatorio:
            if (m.cultura=="Soja" and
                ((m.municipio=="Bagé" and m.nivel=="ALERTA" and m.campo=="ha")
                 or (m.municipio=="24 municípios" and m.campo in ("q","v","produtividade (kg/ha plantado)","preço implícito (R$/t nominal)")))):
                print(" ",m.linha())


if __name__=="__main__":
    main()
