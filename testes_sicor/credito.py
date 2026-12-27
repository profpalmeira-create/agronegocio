"""Credito rural por municipio e produto (Banco Central, Sicor/MDCR). So leitura; guarda totais por ano-safra (julho a junho)."""
import collections,json,os,sys,time,unicodedata,urllib.error,urllib.parse,urllib.request
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(R,"coleta"))
from regiao import COD,TODOS
B="https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/"; N=100000
lim=lambda s:"".join(c for c in unicodedata.normalize("NFD",s.upper()) if c.isalpha())
NOME={lim(n):n for n in TODOS}; NOME["SANTANADOLIVRAMENTO"]="Sant'Ana do Livramento"
def pag(rec,filtro,_=None):
    """Um ano do Estado por consulta. Se bater no teto, a leitura estaria cortada: para."""
    q="&".join("$"+a+"="+urllib.parse.quote(str(v)) for a,v in dict(filter=filtro,top=N,format="json").items())
    for t in range(6):
        try: v=json.load(urllib.request.urlopen(B+rec+"?"+q,timeout=300))["value"]; assert 0<len(v)<N,len(v); time.sleep(5); return v
        except urllib.error.HTTPError as e:
            if e.code==403: raise SystemExit("acesso negado pelo servico: parar")
            print("  repete",rec,filtro,e.code,flush=True); time.sleep(20*(t+1))
        except OSError as e: print("  repete",rec,filtro,repr(e)[:120],flush=True); time.sleep(10*(t+1))
    raise SystemExit("sem resposta")
safra=lambda x:int(x["AnoEmissao"])-(int(x["MesEmissao"])<7)
C=collections.defaultdict(lambda:[0,0,0]); G=collections.defaultdict(lambda:[0,0]); I=collections.defaultdict(float); fora=collections.Counter(); ult="0"
for ano in range(2013,2027):
    t=time.time(); n=0
    for x in pag("CusteioMunicipioProduto",f"cdEstado eq '24' and AnoEmissao eq '{ano}'","codIbge,nomeProduto,MesEmissao,AnoEmissao,cdTipoSeguro,Atividade,VlCusteio,AreaCusteio"):
        n+=1; s=safra(x); p=x["nomeProduto"].strip('" '); v=x["VlCusteio"] or 0; a=x["AreaCusteio"] or 0; ult=max(ult,x["AnoEmissao"]+x["MesEmissao"].zfill(2)); m=COD.get(x["codIbge"])
        for k in ("RS",m):
            if k: c=C[k,s,p]; c[0]+=v; c[1]+=a; c[2]+=1
            if k and p in("SOJA","ARROZ"): g=G[k,s,p,x["cdTipoSeguro"]]; g[0]+=v; g[1]+=a
        if not x["codIbge"]: fora["sem codigo"]+=v
    q=0
    for x in pag("InvestMunicipioProduto",f"cdEstado eq '24' and AnoEmissao eq '{ano}'","Municipio,nomeProduto,MesEmissao,AnoEmissao,VlInvest"):
        q+=1; s=safra(x); p=x["nomeProduto"].strip('" '); m=NOME.get(lim(x["Municipio"]))
        for k in("RS",m):
            if k: I[k,s,p]+=x["VlInvest"] or 0
    print(ano,"custeio",n,"investimento",q,f"{time.time()-t:.0f}s",flush=True)
f=lambda D:[[*k,*( [round(z) for z in v] if isinstance(v,list) else [round(v)])] for k,v in sorted(D.items(),key=str)]
json.dump(dict(ultimo=ult,custeio=f(C),seguro=f(G),invest=f(I)),open(os.path.join(R,"testes_sicor","credito.json"),"w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
print("ultimo mes",ult,"municipios",len({k[0] for k in C})-1,"fora",dict(fora),"municipios invest",len({k[0] for k in I})-1)
