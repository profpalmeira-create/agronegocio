"""Peso da agropecuaria no valor adicionado e exportacoes do agro.
Le as bases ja coletadas e conferidas pelo painel de desenvolvimento (IBGE, PIB dos Municipios; MDIC, Comex Stat)."""
from comum import grava
from regiao import TODOS,js
U="https://raw.githubusercontent.com/profpalmeira-create/desenvolvimento/main/site/data/"
# capitulos do Sistema Harmonizado: 01 a 24 (animais, vegetais, alimentos), couros, madeira, celulose, papel, la e algodao
CAP={*range(1,25),41,43,44,47,48,51,52}
def main():
    p=js(U+"des_pib.json"); n=p["anos"].index(p["ano_setor"])+1; i0=p["anos"].index("2005"); c=js(U+"des_comex.json"); b=js(U+"des_credito.json"); L={}
    for m in [*TODOS,"RS"]:
        q=p["linhas"][m]; L[m]={"agro":q["agro"][i0:n],"total":[sum(q[k][i] for k in("agro","ind","serv","adm")) for i in range(i0,n)]}
    pr={m:{k:v for k,v in c["produtos"].get(m,{}).items() if int(k[:2]) in CAP} for m in TODOS}
    assert L["RS"]["agro"][-1]>0 and any(pr.values())
    us={k for d in pr.values() for k in d}
    grava("economia",dict(anos=p["anos"][i0:n],va=L,exp=dict(ate=c["ate"],periodo=c["periodo"],ano=c["ano"],produtos=pr,total={m:sum(c["produtos"].get(m,{}).values()) for m in TODOS},nomes={k:c["nomes"][k] for k in us}),credito=dict(ate=b["ate"],anos=b["anos"],rural={m:b["linhas"][m]["rural"] for m in [*TODOS,"RS"]})))
    print("VA ate",p["ano_setor"],"exportacoes ate",c["ate"])
if __name__=="__main__": main()
