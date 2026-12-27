"""Olivicultura: Cadastro Olivicola 2022 (Secretaria da Agricultura do RS, com Emater e Ibraoliva) e safras de azeite.
Le a base ja conferida pelo painel do Enogastroolivoturismo. Publicacao sem calendario fixo: a edicao nova entra por la."""
from comum import grava
from regiao import COD,js
U="https://raw.githubusercontent.com/profpalmeira-create/turismo-bage/main/site/data/azeite_setor.json"
def main():
    d=js(U); C=d["cadastro"]; rs=round(sum(c["ha"] for c in C.values()),2)
    assert len(C)==110 and round(rs)==5986 and sum(c["prod"] for c in C.values())==321     # totais publicados
    grava("oliva",dict(ano="2022",cadastro={COD[k]:v for k,v in C.items() if k in COD},rs=dict(ha=rs,prod=321,municipios=110),litros=[[a,x] for a,x in d["litros"]],area=d["area"],fontes={k:d["fontes"][k] for k in("cadastro","safras","rag","evolucao")}))
    print("oliva:",sum(k in COD for k in C),"municipios, azeite ate",d["litros"][-1])
if __name__=="__main__": main()
