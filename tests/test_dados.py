"""Barra a publicacao se os dados vierem incompletos ou fora de escala."""
import json,os,sys
from integridade_pam import testar_validacao, validar_pam, tolerancia
from test_compara_pam import testar_comparacao
from test_protege import testar_protecao
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "coleta"))
from regiao import PAMPA, TODOS
from protege import confere
D=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"site","data"); le=lambda n:json.load(open(os.path.join(D,n+".json"),encoding="utf-8"))
l,p,e=le("lavouras"),le("pecuaria"),le("economia"); n=len(l["anos"]); M=[m for m in l["linhas"] if m!="RS"]
testar_validacao()
testar_comparacao()
testar_protecao()
validar_pam(l, TODOS, PAMPA)
assert len(M)==42 and l["anos"]==p["anos"] and len(l["ipca"])==n and l["ipca"][-1]==1
for m in [*M,"RS"]:
    assert all(len(s)==n for c in l["linhas"][m].values() for s in c.values()),m
    for i in range(n):
        t=l["total"][m][i]; s=sum(c["v"][i] or 0 for c in l["linhas"][m].values())
        assert abs(s-t)<=tolerancia(t),(m,l["anos"][i],s,t)
    assert p["linhas"][m]["bovinos"][-1]>0,m
for c in("Arroz","Soja"): assert sum(l["linhas"][m].get(c,{}).get("ha",[0])[-1] or 0 for m in M)<l["linhas"]["RS"][c]["ha"][-1]
assert all(0<=a<=t for m in M for a,t in zip(e["va"][m]["agro"],e["va"][m]["total"]))
o=le("oliva"); assert o["rs"]["ha"]>sum(c["ha"] for c in o["cadastro"].values())>2000 and o["litros"][-1][1]>0
f=le("fontes")["fontes"]; assert len(f)==14 and all(x["url"].startswith("https://") and x["dado"] and x["atualizado"] and x["periodicidade"] for x in f.values())
assert f["pam"]["dado"]==l["anos"][-1] and f["pib"]["dado"]==e["anos"][-1],"ficha da fonte e dado em anos diferentes"
s=le("seguro"); assert len(s["municipios"])==42 and len(s["recortes"])==6; confere(s)      # minimo de cinco apolices em tudo o que e publicado
assert not any(k in json.dumps(s).upper() for k in("CPF","SEGURADO","DOCUMENTO"))
for n in s["recortes"]:
    assert all(x[1] is None or x[1]<=y[1] for x,y in zip(s["recortes"][n]["Soja"]["serie"],s["recortes"]["RS"]["Soja"]["serie"]))
c=le("credito"); assert len(c["linhas"])==43
for i in range(len(c["safras"])):
    assert 0<sum(c["linhas"][m]["custeio"]["Total"][i] for m in M)<c["linhas"]["RS"]["custeio"]["Total"][i]
print("dados conferidos:",len(M),"municipios,",l["anos"][0],"a",l["anos"][-1])
