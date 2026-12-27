"""Regra unica dos pedidos de dados, usada ao separar, ao abrir o pedido, na verificacao obrigatoria e antes de publicar.
Todo pedido que mexe em site/data ou registros/ traz um manifesto. O que decide se ha dado e o diff, nunca o nome da branch.
Pedido manual (feito por pessoa ou agente, pode vir com codigo): python automacao/manifesto.py manual "motivo da mudanca" """
import hashlib,json,os,re,shutil,subprocess,sys,tempfile
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gh import Recusa,exige
D="site/data"; PAM=("lavouras.json","pecuaria.json")
# fonte: (coletor, arquivos, fichas em fontes.json, limite em segundos)
FONTES={"ibge":("agro_ibge.py",PAM,("pam","ppm","animal","silv","ipca"),1200),"economia":("agro_economia.py",("economia.json",),("pib","comex"),300),
 "oliva":("agro_oliva.py",("oliva.json",),("cadastro","safras","evolucao","rag","ibraoliva"),300),"seguro":("agro_seguro.py",("seguro.json",),("psr",),1800),"credito":("agro_credito.py",("credito.json",),("sicor",),1800)}
TODOS=tuple(sorted({"fontes.json",*(f for x in FONTES.values() for f in x[1])})); ROTINA=tuple(f for f in TODOS if f not in PAM)
SITUACOES={"rotina":("ok",),"pam":("sem-revisao","revisao"),"manual":("ok","sem-revisao","revisao")}
sha=lambda b:hashlib.sha256(b).hexdigest(); HEX=re.compile(r"[0-9a-f]{64}"); SHA=re.compile(r"[0-9a-f]{40}")
def grava(o): return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
def identidade(m): return sha(grava(m))
def git(*a,txt=True,raiz=None):
    r=subprocess.run(["git",*a],cwd=raiz or RAIZ,capture_output=True,text=txt); exige(r.returncode==0,"git "+" ".join(a)+" falhou"); return r.stdout.strip() if txt else r.stdout
def conteudo(ref,f,raiz=None): return git("show",f"{ref}:{f}",txt=False,raiz=raiz)
def testa(arqs):
    """Roda o teste completo numa copia do projeto com este conjunto de dados. arqs: todos os arquivos de site/data."""
    with tempfile.TemporaryDirectory() as t:
        p=os.path.join(t,"p"); shutil.copytree(RAIZ,p,ignore=shutil.ignore_patterns(".git","raw","saida","__pycache__"))
        for f,b in arqs.items():
            with open(os.path.join(p,D,f),"wb") as a: a.write(b)
        r=subprocess.run([sys.executable,"tests/test_dados.py"],cwd=p,capture_output=True,text=True)
    return r.returncode==0 and "dados conferidos:" in r.stdout,[x for x in (r.stdout+r.stderr).splitlines() if x.startswith("ALERTA") or "Error" in x]
def compara(a,b):
    """(sem-revisao | revisao | erro, relatorio). Saida 1 so vale como revisao se o comparador terminou e contou divergencias."""
    with tempfile.TemporaryDirectory() as t:
        for n,x in(("anterior.json",a),("novo.json",b)):
            with open(os.path.join(t,n),"wb") as g: g.write(x)
        r=subprocess.run([sys.executable,os.path.join(RAIZ,"tests/compara_pam.py"),"anterior.json","novo.json"],cwd=t,capture_output=True,text=True)
    n=re.search(r"^PAM: (\d+) divergências bloqueantes, \d+ alertas, \d+ informações\.$",r.stdout,re.M); n=int(n[1]) if n and not r.stderr.strip() else None
    return ("sem-revisao" if (r.returncode,n)==(0,0) else "revisao" if r.returncode==1 and n else "erro"),r.stdout+r.stderr
def avalia(velho,muda):
    """Situacao do conjunto, sempre recalculada: ok, sem-revisao, revisao ou erro. Devolve tambem o relatorio da PAM e os avisos."""
    ok,u=testa({**velho,**muda}); s,rel="ok",None
    if any(f in muda for f in PAM): s,rel=compara(velho["lavouras.json"],muda.get("lavouras.json",velho["lavouras.json"]))
    return (s if ok else "erro"),rel,u
def monta(tipo,base,arqs,sit,rel=None,motivo=None): return dict(versao=1,tipo=tipo,base=base,situacao=sit,arquivos={f:sha(b) for f,b in sorted(arqs.items())},relatorio=sha(rel.encode("utf-8")) if rel else None,motivo=motivo)
def esquema(m,permite_erro=False):
    exige(isinstance(m,dict) and set(m)=={"versao","tipo","base","situacao","arquivos","relatorio","motivo"} and m["versao"]==1,"manifesto fora do formato"); t=m["tipo"]; exige(t in SITUACOES,"tipo de pedido desconhecido"); exige(isinstance(m["base"],str) and SHA.fullmatch(m["base"]),"base invalida no manifesto")
    exige(m["situacao"] in SITUACOES[t] or permite_erro and m["situacao"]=="erro",f"situacao nao permitida em pedido {t}: {m['situacao']}"); a=m["arquivos"]; exige(isinstance(a,dict) and a and all(f in TODOS and isinstance(h,str) and HEX.fullmatch(h) for f,h in a.items()),"lista de arquivos invalida no manifesto")
    if t=="rotina": exige(set(a)<=set(ROTINA),"pedido de rotina com arquivo da PAM")
    if t=="pam": exige(set(a)<={*PAM,"fontes.json"} and set(a)&set(PAM),"pedido da PAM com arquivo de outra fonte")
    if t=="manual": exige(isinstance(m["motivo"],str) and len(m["motivo"].strip())>=20,"pedido manual sem motivo")
    exige((m["relatorio"] is not None)==bool(set(a)&set(PAM)),"relatorio da PAM ausente ou sobrando no manifesto")
def nomes(m): i=identidade(m); return [f"registros/{m['tipo']}-{i[:16]}.json"]+([f"registros/{m['tipo']}-{i[:16]}.tsv"] if m["relatorio"] else [])
def pedido(base,alvo,recalcula=True,raiz=None):
    """Confere o que muda de base para alvo. Sem dado: devolve None. Com dado: exige manifesto fiel e devolve (manifesto, identidade)."""
    base=git("rev-parse",base+"^{commit}",raiz=raiz); mud=[x.split("\t") for x in git("diff","--no-renames","--name-status",base,alvo,raiz=raiz).splitlines()]; dad=[x for x in mud if x[1].startswith((D+"/","registros/"))]
    if not dad: return None
    exige(all(s in "AM" for s,_ in dad),"pedido apaga dado ou registro"); reg=[f for _,f in dad if f.startswith("registros/")]; exige(all(s=="A" for s,f in dad if f in reg),"pedido altera registro antigo")
    js=[f for f in reg if f.endswith(".json")]; exige(len(js)==1,"mudanca de dados sem manifesto, ou com mais de um")
    try: m=json.loads(conteudo(alvo,js[0],raiz))
    except ValueError: raise Recusa("manifesto ilegivel")
    esquema(m); i=identidade(m); exige(sorted(reg)==sorted(nomes(m)),"nome do registro nao corresponde ao manifesto"); exige(m["base"]==base,"o pedido foi feito sobre outra versao da main; refazer")
    exige({f[len(D)+1:] for _,f in dad if f not in reg}==set(m["arquivos"]),"arquivos alterados diferem dos declarados no manifesto"); novo={f:conteudo(alvo,f"{D}/{f}",raiz) for f in m["arquivos"]}
    for f,b in novo.items(): exige(sha(b)==m["arquivos"][f],"SHA-256 diferente do manifesto: "+f)
    if m["relatorio"]: exige(sha(conteudo(alvo,nomes(m)[1],raiz))==m["relatorio"],"relatorio diferente do manifesto")
    if m["tipo"]!="manual": exige(len(mud)==len(dad),"pedido de dados mexe em outros arquivos")
    if recalcula:
        velho={f:conteudo(base,f"{D}/{f}",raiz) for f in TODOS}; s,rel,u=avalia(velho,novo); exige(s!="erro","os dados nao passam nas regras: "+" ".join(u[-2:])); exige(s==m["situacao"],f"situacao declarada ({m['situacao']}) difere da recalculada ({s})"); exige(not rel or sha(rel.encode("utf-8"))==m["relatorio"],"relatorio difere do recalculado")
    return m,i
def manual(motivo,ref="origin/main"):
    b=git("rev-parse",ref); velho={f:conteudo(b,f"{D}/{f}") for f in TODOS}; novo={}
    for f in TODOS:
        with open(os.path.join(RAIZ,D,f),"rb") as a: x=a.read()
        if x!=velho[f]: novo[f]=x
    exige(novo,"nenhum dado mudou em relacao a "+ref); s,rel,u=avalia(velho,novo); exige(s!="erro","os dados nao passam nas regras: "+" ".join(u[-2:])); m=monta("manual",b,novo,s,rel,motivo); esquema(m); escreve(RAIZ,m,rel); return m
def escreve(raiz,m,rel):
    os.makedirs(os.path.join(raiz,"registros"),exist_ok=True); n=nomes(m)
    with open(os.path.join(raiz,n[0]),"w",encoding="utf-8",newline="\n") as a: json.dump(m,a,ensure_ascii=False,indent=1)
    if rel:
        with open(os.path.join(raiz,n[1]),"w",encoding="utf-8",newline="\n") as a: a.write(rel)
def main():
    try:
        if sys.argv[1:2]==["manual"] and len(sys.argv)==3: m=manual(sys.argv[2]); print("manifesto",identidade(m),m["situacao"]); return 0
        if sys.argv[1:2]==["confere"] and len(sys.argv)==3: r=pedido(sys.argv[2],"HEAD"); print("pedido sem mudanca de dados" if r is None else f"pedido de dados {r[0]['tipo']}, {r[0]['situacao']}, manifesto {r[1]}"); return 0
        print("uso: manifesto.py manual MOTIVO | confere BASE"); return 2
    except Recusa as e: print("RECUSADO:",e); return 1
if __name__=="__main__": sys.exit(main())
