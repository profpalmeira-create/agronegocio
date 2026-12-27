"""IBGE para o painel de agronegocio: lavouras (PAM, 5457), rebanhos (PPM, 3939), leite, la e mel (74),
silvicultura e extracao vegetal (PEVS, 291 e 289) e IPCA (1737) para corrigir valores."""
import collections,datetime,json,os,statistics
from comum import RAW,grava
from regiao import COD,TODOS,PAMPA,js
Y0=2005; LOC=(f"n6/{','.join(COD)}","n3/43"); os.makedirs(RAW,exist_ok=True)
def num(v):
    try: return float(v)
    except ValueError: return 0.0 if v=="-" else None     # "-" e zero; "..", "..." e "X" sao ausencia ou sigilo
def cubo(t,loc,resto,guarda=False):
    """Linhas (municipio, ano, variavel, categoria, valor, nome). Anos fechados ficam em cache."""
    p=os.path.join(RAW,f"{t}_{loc[:2]}_{resto}".replace("/","_").replace(",","-")[:150]+".json")
    if guarda and os.path.exists(p): return [tuple(x) for x in json.load(open(p,encoding="utf-8"))]
    r=js(f"https://apisidra.ibge.gov.br/values/t/{t}/{loc}/{resto}"); h=r[0]
    kv=next(k for k,v in h.items() if v=="Variável (Código)"); ka=next(k for k,v in h.items() if v in("Ano (Código)","Mês (Código)"))
    kc=[k for k in h if k.startswith("D") and k.endswith("C") and k not in("D1C",kv,ka)]
    o=[(COD.get(x["D1C"],"RS" if x["D1C"]=="43" else "BR"),x[ka],x[kv],x[kc[0]] if kc else None,num(x["V"]),x[kc[0][:-1]+"N"] if kc else None) for x in r[1:]]
    if guarda: json.dump(o,open(p,"w",encoding="utf-8"))
    return o
curto=lambda n:n.split(" (")[0].rstrip("*").strip()
def anos_ate(t,v,c): 
    u=int(js(f"https://apisidra.ibge.gov.br/values/t/{t}/n3/43/v/{v}/p/last/{c}")[1]["D3C"]); return [str(a) for a in range(Y0,u+1)]
def ipca(anos):
    """Media anual do numero indice do IPCA, em relacao ao ultimo ano da serie."""
    S=collections.defaultdict(list)
    for _,m,_,_,x,_ in cubo(1737,"n1/all","v/2266/p/"+f"{anos[0]}01-{anos[-1]}12"): S[m[:4]].append(x)
    assert all(len(S[a])==12 for a in anos),{a:len(S[a]) for a in anos}
    f=statistics.mean(S[anos[-1]]); return [round(f/statistics.mean(S[a]),6) for a in anos]
def main():
    anos=anos_ate(5457,215,"c782/0"); L=collections.defaultdict(lambda:collections.defaultdict(dict)); nome={}
    # variaveis: 8331 area plantada ou destinada a colheita, 216 colhida, 214 quantidade, 215 valor
    V={"8331":"ha","216":"col","214":"q","215":"v"}
    for loc in LOC:
        for i,a in enumerate(anos):
            for m,_,v,c,x,n in cubo(5457,loc,f"v/{','.join(V)}/p/{a}/c782/all",guarda=a<anos[-1]):
                nome[c]=n; L[m,c][V[v]][a]=x
    # Cafe total soma arabica e canephora: entra so o total
    fora={c for c,n in nome.items() if n.startswith(("Café (em grão) Ar","Café (em grão) Ca"))}
    tot="0"; reg=collections.Counter()
    for (m,c),d in L.items():
        if m in COD.values() and c!=tot and c not in fora: reg[c]+=sum((d["v"].get(a) or 0) for a in anos)
    cult=[c for c,x in reg.most_common() if x>0]
    lin={m:{curto(nome[c]):{k:[L[m,c][k].get(a) for a in anos] for k in V.values()} for c in cult if any((L[m,c]["v"].get(a) or 0) for a in anos)} for m in [*TODOS,"RS"]}
    total={m:[L[m,tot]["v"].get(a) for a in anos] for m in [*TODOS,"RS"]}
    # conferencia: a soma das culturas fecha com o total publicado
    dif=[(m,a,sum((d["v"][i] or 0) for d in lin[m].values()),total[m][i]) for m in TODOS for i,a in enumerate(anos) if total[m][i]]
    ruins=[d for d in dif if abs(d[2]-d[3])>max(5,.002*d[3])]; print("soma x total: desvios",len(ruins),ruins[:4]); assert len(ruins)<5
    grava("lavouras",dict(anos=anos,ipca=ipca(anos),total=total,linhas=lin))
    R={"2670":"bovinos","2677":"ovinos","2672":"equinos","32794":"suinos","2681":"caprinos","2675":"bubalinos"}; B=collections.defaultdict(lambda:collections.defaultdict(dict))
    O={"2682":"leite","2684":"la","2687":"mel"}
    for loc in LOC:
        for i in range(0,len(anos),7):
            P=",".join(anos[i:i+7])
            for m,a,v,c,x,n in cubo(3939,loc,f"v/105/p/{P}/c79/{','.join(R)}"): B[m][R[c]][a]=x
            for m,a,v,c,x,n in cubo(74,loc,f"v/106,215/p/{P}/c80/0,{','.join(O)}"):
                if c=="0":
                    if v=="215": B[m]["v_animal"][a]=x
                else: B[m][("v_" if v=="215" else "")+O[c]][a]=x
            for m,a,v,c,x,n in cubo(291,loc,f"v/143/p/{P}/c194/0"): B[m]["v_silv"][a]=x
    grava("pecuaria",dict(anos=anos,linhas={m:{k:[B[m][k].get(a) for a in anos] for k in B[m]} for m in [*TODOS,"RS"]}))
    g=lambda k,m:lin[m].get(k,{}).get("v",[0])[-1] or 0
    print(anos[-1],len(cult),"culturas; arroz+soja no Pampa",round(100*sum(g("Arroz",m)+g("Soja",m) for m in PAMPA)/sum(total[m][-1] for m in PAMPA),1))
if __name__=="__main__": main()
