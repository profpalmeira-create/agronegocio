"""Seguro rural com subvencao federal (PSR/SISSER, Ministerio da Agricultura): apolices, area segurada, premio, indenizacao e causa.
Os arquivos trazem nome e documento do segurado. A leitura e em fluxo: nada disso e gravado, impresso nem publicado.
Totais municipais com menos de MIN apolices sao omitidos."""
import collections,csv,io,time,urllib.request
from comum import grava,le,sem
from regiao import COD,COREDE,PAMPA,TODOS,js
API="https://dados.agricultura.gov.br/api/3/action/package_show?id=sisser3"; MIN=5
NOME={sem(n).replace("'","").replace("-"," "):n for n in TODOS}; NOME["SANTANA DO LIVRAMENTO"]="Sant'Ana do Livramento"
REC={"Pampa e Fronteira":set(PAMPA),"COREDE Campanha":set(COREDE["Campanha"]),"COREDE Fronteira Oeste":set(COREDE["Fronteira Oeste"]),"COREDE Sul":set(COREDE["Sul"]),"Os três COREDEs":set(TODOS)}
def num(v):
    v=(v or "").strip()
    if v in("","-"): return 0.0
    if "," in v: v=v.replace(".","").replace(",",".")
    return float(v)
def linhas(u,trata):
    """Le o CSV remoto linha a linha; se a conexao cair, recomeca o arquivo do zero."""
    for k in range(8):
        try:
            est=trata(None)
            with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=120) as r:
                t=io.TextIOWrapper(r,encoding="utf-8-sig",errors="replace",newline=""); h=t.readline(); d=";" if h.count(";")>h.count(",") else ","
                H=next(csv.reader([h],delimiter=d))
                for x in csv.reader(t,delimiter=d):
                    if len(x)==len(H): trata((est,H,x))
            return est
        except (OSError,EOFError) as e: print("nova tentativa",type(e).__name__); time.sleep(10*(k+1))
    raise SystemExit("seguro rural: fonte sem resposta")
cult=lambda c:"Soja" if c.startswith("SOJA") else "Arroz" if c.startswith("ARROZ") else "Trigo" if c.startswith("TRIGO") else "Milho" if c.startswith("MILHO") else "Uva" if c.startswith("UVA") else "Demais"
def apolices(a):
    if a is None: return {}
    est,H,x=a; ix=est.get("_")
    if ix is None: ix=est["_"]={k:H.index(k) for k in("ID_PROPOSTA","SG_UF_PROPRIEDADE","NM_MUNICIPIO_PROPRIEDADE","NM_CULTURA_GLOBAL","NR_AREA_TOTAL","VL_LIMITE_GARANTIA","VL_PREMIO_LIQUIDO","VL_SUBVENCAO_FEDERAL","ANO_APOLICE")}; ix["geo"]=H.index("CD_GEOCMU") if "CD_GEOCMU" in H else None
    if x[ix["SG_UF_PROPRIEDADE"]].strip()!="RS": return
    m=COD.get(x[ix["geo"]].strip()) if ix["geo"] is not None else None
    m=m or NOME.get(sem(x[ix["NM_MUNICIPIO_PROPRIEDADE"]]).replace("'","").replace("-"," "))
    i=x[ix["ID_PROPOSTA"]]; assert i not in est,"proposta repetida"
    est[i]=(m,x[ix["ANO_APOLICE"]].strip()[:4],cult(sem(x[ix["NM_CULTURA_GLOBAL"]])),num(x[ix["NR_AREA_TOTAL"]]),num(x[ix["VL_LIMITE_GARANTIA"]]),num(x[ix["VL_PREMIO_LIQUIDO"]]),num(x[ix["VL_SUBVENCAO_FEDERAL"]]))
def main():
    p=js(API)["result"]; AP=[r["url"] for r in p["resources"] if "sisser_apolices" in r["url"]]; IN=next(r for r in p["resources"] if "indenizadas" in r["url"] and r["url"].endswith(".csv")); assert len(AP)>=5
    v=le("seguro") or {}; base=max(r["last_modified"] for r in p["resources"] if "sisser_apolices" in r["url"])[:10]
    if v.get("base")==base and v.get("base_ind")==IN["last_modified"][:10]: print("base ja processada"); return
    B={}
    for u in AP:
        e=linhas(u,apolices); e.pop("_",None); assert not(B.keys()&e.keys()); B.update(e); print(u.rsplit("/",1)[1],len(e),"apolices no RS")
    def ind(a):
        if a is None: return {}
        est,H,x=a; i=x[H.index("ID_PROPOSTA")]
        if i in B:
            v=est.get(i,(0,"")); est[i]=(v[0]+num(x[next(k for k,h in enumerate(H) if h.startswith("VALOR_INDENIZ"))]),x[H.index("EVENTO_PREPONDERANTE")].strip().capitalize() or "Não informada")
    I=linhas(IN["url"],ind); anos=sorted({b[1] for b in B.values()}); uind=max(B[i][1] for i in I)
    def soma(f):
        """Por ano: apolices, hectares, valor segurado, premio, subvencao, indenizacao e apolices indenizadas."""
        S={a:[0]*7 for a in anos}; C=collections.Counter()
        for i,b in B.items():
            if not f(b): continue
            s=S[b[1]]; s[0]+=1
            for k,v in enumerate(b[3:],1): s[k]+=v
            if i in I and I[i][0]>0: s[5]+=I[i][0]; s[6]+=1; C[I[i][1]]+=I[i][0]
        return [[round(v) for v in S[a]] for a in anos],{k:round(v) for k,v in C.most_common()}
    R={}
    for n,G in [*REC.items(),("RS",None)]:
        R[n]={}
        for c in("Todas","Soja","Arroz","Trigo","Milho","Uva"):
            s,e=soma(lambda b:(G is None or b[0] in G) and (c=="Todas" or b[2]==c)); R[n][c]=dict(serie=s,causas=e)
    M={}; de=str(int(uind)-9)                                              # municipio: soma dos dez ultimos anos com indenizacao apurada
    for m in TODOS:
        M[m]={}
        for c in("Todas","Soja"):
            s,_=soma(lambda b:b[0]==m and (c=="Todas" or b[2]==c) and de<=b[1]<=uind); t=[sum(x) for x in zip(*s)]
            M[m][c]=t if t[0]>=MIN else None
    grava("seguro",dict(anos=anos,ultimo_ind=uind,de=de,minimo=MIN,recortes=R,municipios=M,campos=["apolices","ha","garantia","premio","subvencao","indenizacao","indenizadas"],base=base,base_ind=IN["last_modified"][:10]))
    print(anos[0],anos[-1],"ind ate",uind,"RS",len(B),"indenizadas",len(I),"omitidos",[m for m in TODOS if not M[m]["Todas"]]); r=R["Pampa e Fronteira"]
    for a,x in zip(anos,r["Soja"]["serie"]): print(a,x)
    for c in("Todas","Soja","Arroz"): print(c,r[c]["causas"])
if __name__=="__main__": main()
