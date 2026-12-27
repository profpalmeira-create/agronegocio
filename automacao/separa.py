"""Separa os dados novos em dois pedidos de aprovacao: a PAM (com a pecuaria do IBGE) e o resto. Roda depois de coleta.py; grava so em saida/.
Cada pedido e um conjunto fechado: o manifesto traz a base e o SHA-256 de cada arquivo, e o nome da branch sai dele. Mudou um byte ou a base, e outro pedido."""
import hashlib,json,os,shutil,subprocess,sys,tempfile
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from coleta import D,FONTES,base,cam
SAIDA=os.path.join(RAIZ,"saida"); PAM,FICHAS=FONTES["ibge"][1],FONTES["ibge"][2]
sha=lambda b:hashlib.sha256(b).hexdigest()
def grava(o): return json.dumps(o,ensure_ascii=False,separators=(",",":")).encode("utf-8")
def essencia(f,b):
    """Conteudo sem as datas de consulta, que mudam todo dia e nao sao dado novo."""
    o=json.loads(b)
    if f=="fontes.json": o.pop("coleta",None); o["fontes"]["sicor"].pop("atualizado",None)
    if f=="credito.json": o.pop("consulta",None)
    return o
def confere(arqs):
    """Roda o teste completo numa copia do projeto com este conjunto de dados."""
    with tempfile.TemporaryDirectory() as t:
        p=os.path.join(t,"p"); shutil.copytree(RAIZ,p,ignore=shutil.ignore_patterns(".git","raw","saida","__pycache__"))
        for f,b in arqs.items():
            with open(os.path.join(p,D,f),"wb") as a: a.write(b)
        r=subprocess.run([sys.executable,"tests/test_dados.py"],cwd=p,capture_output=True,text=True)
    return r.returncode==0,[x for x in (r.stdout+r.stderr).splitlines() if x.startswith("ALERTA") or "Error" in x]
def compara(a,b):
    with tempfile.TemporaryDirectory() as t:
        ps=[os.path.join(t,n) for n in("anterior.json","novo.json")]
        for p,x in zip(ps,(a,b)):
            with open(p,"wb") as g: g.write(x)
        r=subprocess.run([sys.executable,os.path.join(RAIZ,"tests/compara_pam.py"),*ps],cwd=RAIZ,capture_output=True,text=True)
    return r.returncode,r.stdout+r.stderr
def manifesto(arqs,b,sit): m=dict(base=b,situacao=sit,arquivos={f:sha(x) for f,x in sorted(arqs.items())}); return m,sha(grava(m))[:12]
def escreve(nome,arqs,man,mid,texto,rel=None):
    p=os.path.join(SAIDA,nome); os.makedirs(os.path.join(p,D)); os.makedirs(os.path.join(p,"registros"))
    for f,b in arqs.items():
        with open(os.path.join(p,D,f),"wb") as a: a.write(b)
    with open(os.path.join(p,"registros",f"{nome}-{mid}.json"),"w",encoding="utf-8") as a: json.dump(man,a,ensure_ascii=False,indent=1)
    if rel:
        with open(os.path.join(p,"registros",f"{nome}-{mid}.tsv"),"w",encoding="utf-8") as a: a.write(rel)
    tab="| Arquivo | SHA-256 |\n|---|---|\n"+"".join(f"| `{f}` | `{h}` |\n" for f,h in man["arquivos"].items())
    fim=f"\n\n{tab}\nBase: `{man['base']}`. Manifesto: `{mid}`.\n\nA aprovação vale só para este conjunto sobre esta base. Dado novo abre outro pedido; este não é alterado.\n"
    with open(os.path.join(SAIDA,nome+".md"),"w",encoding="utf-8") as a: a.write(texto+fim)
def main():
    for n in("pam","rotina"): shutil.rmtree(os.path.join(SAIDA,n),ignore_errors=True)
    os.makedirs(SAIDA,exist_ok=True); hb=subprocess.run(["git","rev-parse","HEAD"],cwd=RAIZ,capture_output=True,text=True,check=True).stdout.strip()
    fs=sorted({"fontes.json",*(f for x in FONTES.values() for f in x[1])}); velho={f:base(f) for f in fs}; novo={}
    for f in fs:
        with open(cam(f),"rb") as a: novo[f]=a.read()
    fn,fv=json.loads(novo["fontes.json"]),json.loads(velho["fontes.json"]); pam=any(json.loads(novo[f])!=json.loads(velho[f]) for f in PAM); rot=dict(novo)
    if pam:                                                                  # a rotina segue sem nada da PAM, nem dado nem ficha
        rot.update({f:velho[f] for f in PAM}); o=json.loads(novo["fontes.json"]); o["fontes"].update({k:fv["fontes"][k] for k in FICHAS}); rot["fontes.json"]=grava(o)
    muda={f:b for f,b in rot.items() if essencia(f,b)!=essencia(f,velho[f])}; out=dict(base=hb,rotina="",pam="",pam_dados="",pam_situacao=""); falhou=False
    if muda:
        ok,u=confere({**velho,**muda})
        if ok: man,mid=manifesto(muda,hb,"ok"); escreve("rotina",muda,man,mid,"Dados novos das fontes que não são a PAM. Teste completo: **passa**."); out["rotina"]=mid
        else: falhou=True; print("ROTINA REPROVADA:",*u[-3:],sep="\n")
    if pam:
        o=json.loads(velho["fontes.json"]); o["fontes"].update({k:fn["fontes"][k] for k in FICHAS}); cand={f:novo[f] for f in PAM}; cand["fontes.json"]=grava(o)
        ok,u=confere({**velho,**cand}); cod,rel=compara(velho["lavouras.json"],novo["lavouras.json"]); sit="erro" if not ok or cod not in(0,1) else "revisao" if cod==1 else "sem-revisao"
        frase={"erro":"**Não aprovar.** O conjunto não passa nas regras de integridade.","revisao":"**Exige decisão.** O IBGE mudou número já publicado, ou entrou ou saiu uma série com histórico. Isso não prova erro na fonte.","sem-revisao":"Nenhum número já publicado de arroz, soja, azeitona ou total mudou. Conferir os alertas antes de aprovar."}[sit]
        lin=[x[:220] for x in rel.splitlines() if x.startswith(("ERRO","ALERTA"))][:60]; res=[x for x in rel.splitlines() if x.startswith("PAM:")]; man,mid=manifesto(cand,hb,sit)
        t=[frase,"","Resumo: "+(res[0] if res else "comparação não concluída"),"","Teste completo: "+("passa" if ok else "**não passa**"),"",*("- "+x for x in u[:20]),"","Primeiras linhas do relatório (o completo está em `registros/`):","","```",*lin,"```"]
        escreve("pam",cand,man,mid,"\n".join(t),rel); out.update(pam=mid,pam_dados=sha(novo["lavouras.json"]+novo["pecuaria.json"])[:12],pam_situacao=sit)
    print(out)
    with open(os.path.join(SAIDA,"pedidos.json"),"w") as a: json.dump(out,a)
    return 1 if falhou else 0
if __name__=="__main__": sys.exit(main())
