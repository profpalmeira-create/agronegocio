"""Credito rural por municipio e produto (Banco Central, Matriz de Dados do Credito Rural, base Sicor), por ano-safra (julho a junho).
O servico aceita um ano do Estado por consulta, com teto de 100 mil linhas. Se negar o acesso, a coleta para e o painel mantem o ultimo dado.
Licenca da fonte: Open Data Commons Open Database License (ODbL)."""
import collections,datetime,json,time,urllib.error,urllib.parse,urllib.request
from comum import MESES,grava,le,sem
from regiao import COD,TODOS
B="https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/"; N=100000
lim=lambda s:"".join(c for c in sem(s) if c.isalpha()); NOME={lim(n):n for n in TODOS}; NOME["SANTANADOLIVRAMENTO"]="Sant'Ana do Livramento"
CLASSE={"SOJA":"Soja","ARROZ":"Arroz","BOVINOS":"Bovinos","MILHO":"Milho","TRIGO":"Trigo"}
# Tipos de seguro do Sicor: 1 Proagro Tradicional, 2 Proagro Mais, 3 seguro privado, 4 seguro privado com subvencao, 9 sem adesao
agora=lambda:datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
SEG={"1":"proagro","2":"proagro","3":"privado","4":"privado","9":"sem"}
def ano_rs(rec,ano):
    q="&".join("$"+k+"="+urllib.parse.quote(str(v)) for k,v in dict(filter=f"cdEstado eq '24' and AnoEmissao eq '{ano}'",top=N,format="json").items())
    for t in range(5):
        try: v=json.load(urllib.request.urlopen(B+rec+"?"+q,timeout=300))["value"]; assert 0<len(v)<N,len(v); time.sleep(5); return v
        except urllib.error.HTTPError as e:
            if e.code==403: raise SystemExit("credito rural: acesso negado pelo servico")
            time.sleep(20*(t+1))
        except OSError: time.sleep(20*(t+1))
    raise SystemExit("credito rural: sem resposta")
safra=lambda x:int(x["AnoEmissao"])-(int(x["MesEmissao"])<7)
def bruto():
    C=collections.defaultdict(lambda:[0,0,0]); G=collections.defaultdict(lambda:[0,0]); I=collections.defaultdict(float); ult="0"
    for ano in range(2013,agora().year+1):
        for x in ano_rs("CusteioMunicipioProduto",ano):
            s=safra(x); p=x["nomeProduto"].strip('" '); v,a=x["VlCusteio"] or 0,x["AreaCusteio"] or 0; ult=max(ult,x["AnoEmissao"]+x["MesEmissao"].zfill(2))
            for k in("RS",COD.get(x["codIbge"])):
                if k:
                    c=C[k,s,p]; c[0]+=v; c[1]+=a; c[2]+=1
                    if p in("SOJA","ARROZ"): g=G[k,s,p,x["cdTipoSeguro"]]; g[0]+=v; g[1]+=a
        for x in ano_rs("InvestMunicipioProduto",ano):
            for k in("RS",NOME.get(lim(x["Municipio"]))):
                if k: I[k,safra(x),x["nomeProduto"].strip('" ')]+=x["VlInvest"] or 0
    return dict(ultimo=ult,custeio=[[*k,*v] for k,v in C.items()],seguro=[[*k,*v] for k,v in G.items()],invest=[[*k,v] for k,v in I.items()])
def resumo(d):
    u=d["ultimo"]; fim=int(u[:4])-(int(u[4:])<7)-(0 if u[4:]=="06" else 1); S=list(range(2013,fim+1)); n=len(S)      # so safras completas
    M={m:dict(custeio={c:[0]*n for c in("Total",*CLASSE.values())},ha_soja=[0]*n,invest=[0]*n,seg={k:[0]*n for k in("proagro","privado","sem")}) for m in [*TODOS,"RS"]}
    for m,s,p,v,a,_ in d["custeio"]:
        if s in S:
            i=S.index(s); M[m]["custeio"]["Total"][i]+=v
            if p in CLASSE: M[m]["custeio"][CLASSE[p]][i]+=v
            if p=="SOJA": M[m]["ha_soja"][i]+=a
    for m,s,p,v in d["invest"]:
        if s in S: M[m]["invest"][S.index(s)]+=v
    for m,s,p,t,v,a in d["seguro"]:
        if s in S and p=="SOJA" and t in SEG: M[m]["seg"][SEG[t]][S.index(s)]+=a
    r=lambda o:{k:r(v) for k,v in o.items()} if isinstance(o,dict) else [round(x) for x in o]
    return dict(safras=[str(s) for s in S],ate=f"{MESES[int(u[4:])-1]}/{u[:4]}",consulta=agora().strftime("%d/%m/%Y"),linhas=r(M))
def main():
    v=le("credito") or {}; hoje=agora()
    if v.get("consulta","").endswith(hoje.strftime("%m/%Y")): print("credito ja consultado neste mes"); return      # fonte mensal
    grava("credito",resumo(bruto()))
if __name__=="__main__": main()
