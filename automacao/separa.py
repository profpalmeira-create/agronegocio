"""Separa os dados novos em dois pedidos de aprovacao: a PAM (com a pecuaria do IBGE) e o resto.
Roda depois dos coletores e antes de qualquer commit. Le HEAD e a pasta de trabalho; grava so em saida/.
A PAM que chega nunca entra direto: vira um pedido proprio, com relatorio e SHA-256. O resto segue sem esperar por ela."""
import hashlib,json,os,shutil,subprocess,sys,tempfile
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D="site/data"; SAIDA=os.path.join(RAIZ,"saida")
PAM=("lavouras.json","pecuaria.json"); FICHAS=("pam","ppm","animal","silv")   # fichas de fonte que acompanham esses dois arquivos
def base(f):
    r=subprocess.run(["git","show",f"HEAD:{D}/{f}"],cwd=RAIZ,capture_output=True)
    if r.returncode: raise SystemExit(f"{f}: sem versao anterior em HEAD; revisao obrigatoria")
    return r.stdout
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
        for f,b in arqs.items(): open(os.path.join(p,D,f),"wb").write(b)
        r=subprocess.run([sys.executable,"tests/test_dados.py"],cwd=p,capture_output=True,text=True)
    u=[x for x in (r.stdout+r.stderr).splitlines() if x.startswith("ALERTA") or "Error" in x]
    return r.returncode==0,u
def compara(a,b):
    with tempfile.TemporaryDirectory() as t:
        pa,pb=os.path.join(t,"anterior.json"),os.path.join(t,"novo.json"); open(pa,"wb").write(a); open(pb,"wb").write(b)
        r=subprocess.run([sys.executable,os.path.join(RAIZ,"tests/compara_pam.py"),pa,pb],cwd=RAIZ,capture_output=True,text=True)
    return r.returncode,r.stdout+r.stderr
def escreve(nome,arqs,texto):
    p=os.path.join(SAIDA,nome,D); os.makedirs(p)
    for f,b in arqs.items(): open(os.path.join(p,f),"wb").write(b)
    open(os.path.join(SAIDA,nome+".md"),"w",encoding="utf-8").write(texto)
def tabela(arqs): return "| Arquivo | SHA-256 |\n|---|---|\n"+"".join(f"| `{f}` | `{hashlib.sha256(b).hexdigest()}` |\n" for f,b in sorted(arqs.items()))
def main():
    shutil.rmtree(SAIDA,ignore_errors=True); os.makedirs(SAIDA)
    fs=sorted(f for f in os.listdir(os.path.join(RAIZ,D)) if f.endswith(".json"))
    novo={f:open(os.path.join(RAIZ,D,f),"rb").read() for f in fs}; velho={f:base(f) for f in fs}
    pam=any(json.loads(novo[f])!=json.loads(velho[f]) for f in PAM); fn,fv=json.loads(novo["fontes.json"]),json.loads(velho["fontes.json"])
    rot=dict(novo)
    if pam:
        rot.update({f:velho[f] for f in PAM}); o=json.loads(novo["fontes.json"]); o["fontes"].update({k:fv["fontes"][k] for k in FICHAS}); rot["fontes.json"]=grava(o)
    muda={f:b for f,b in rot.items() if essencia(f,b)!=essencia(f,velho[f])}
    out=dict(rotina="false",pam="false",pam_id="",pam_situacao=""); falhou=False
    if muda:
        ok,u=confere({**velho,**muda})
        if ok:
            escreve("rotina",muda,"Dados novos das fontes que não são a PAM. Teste completo: **passa**.\n\n"+tabela(muda)+"\nAprovar este pedido publica estes dados no painel.\n"); out["rotina"]="true"
        else: falhou=True; print("ROTINA REPROVADA:",*u[-3:],sep="\n")
    if pam:
        o=json.loads(velho["fontes.json"]); o["fontes"].update({k:fn["fontes"][k] for k in FICHAS}); cand={f:novo[f] for f in PAM}; cand["fontes.json"]=grava(o)
        ok,u=confere({**velho,**cand}); cod,rel=compara(velho["lavouras.json"],novo["lavouras.json"]); h=hashlib.sha256(novo["lavouras.json"]+novo["pecuaria.json"]).hexdigest()
        sit="erro" if not ok or cod==2 else "revisao" if cod==1 else "ano-novo-ou-alerta"
        frase={"erro":"**Não aprovar.** O conjunto não passa nas regras de integridade.","revisao":"**Exige decisão.** O IBGE mudou número já publicado, ou entrou ou saiu uma série com histórico. Isso não prova erro na fonte.","ano-novo-ou-alerta":"Nenhum número já publicado de arroz, soja, azeitona ou total mudou. Conferir os alertas antes de aprovar."}[sit]
        lin=[x for x in rel.splitlines() if x.startswith(("ERRO","ALERTA"))]; res=[x for x in rel.splitlines() if x.startswith("PAM:")]
        t=[frase,"","Resumo: "+(res[0] if res else "comparação não concluída"),"","Teste completo: "+("passa" if ok else "**não passa**"),"",*("- "+x for x in u[:20]),"",tabela(cand),"Identificação do conjunto: `"+h+"`","","Primeiras linhas do relatório (o completo está em `registros/`):","","```",*(x[:220] for x in lin[:60]),"```","","A aprovação vale só para este conjunto. Se os arquivos mudarem, é preciso aprovar de novo."]
        escreve("pam",cand,"\n".join(t)+"\n"); r=os.path.join(SAIDA,"pam","registros"); os.makedirs(r); open(os.path.join(r,f"pam-{h[:12]}.tsv"),"w",encoding="utf-8").write(rel)
        out.update(pam="true",pam_id=h[:12],pam_situacao=sit)
    print(out)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"],"a") as g: g.writelines(f"{k}={v}\n" for k,v in out.items())
    return 1 if falhou else 0
if __name__=="__main__": sys.exit(main())
