"""Abre os pedidos preparados por separa.py. Nunca grava na main, nunca altera pedido aberto, nunca forca envio e nunca toca em pedido que nao seja do robo.
Antes de enviar, refaz o commit aqui, confere o manifesto contra ele e recalcula a situacao: artefato adulterado nao vira pedido.
Conjunto ja proposto: nada a fazer. Branch enviada sem pedido: retoma, se o conteudo for identico. PAM recusada nao volta com os mesmos dados. O pedido anterior so e fechado depois que o novo existe."""
import json,os,re,shutil,subprocess,sys
import manifesto as M
from gh import ROBO,Recusa,api,eh,exige,repo
S=os.path.join(M.RAIZ,"saida"); SUB="[Substituído] "; FORMA={"rotina":re.compile(r"dados/rotina-[0-9a-f]{16}"),"pam":re.compile(r"dados/pam-([0-9a-f]{16})-[0-9a-f]{16}")}
def gh(*c):
    r=subprocess.run(["gh",*c],cwd=M.RAIZ,capture_output=True,text=True); exige(r.returncode==0,"gh "+" ".join(c[:2])+" falhou: "+r.stderr.strip()[:200]); return r.stdout
def pedidos(tipo):
    """So os do robo, deste repositorio, para a main e com o nome no formato esperado."""
    return [p for p in api(f"repos/{repo()}/pulls?state=all") if eh(p["user"],ROBO) and (p["head"]["repo"] or {}).get("full_name")==repo() and p["base"]["ref"]=="main" and FORMA[tipo].fullmatch(p["head"]["ref"])]
def remota(b): x=M.git("ls-remote","origin","refs/heads/"+b); return x.split()[0] if x else None
def prepara(tipo,mid,base):
    """Monta o commit a partir da base e do artefato, e devolve o SHA so se tudo conferir."""
    p=os.path.join(S,tipo); arqs=[os.path.relpath(os.path.join(d,f),p) for d,_,fs in os.walk(p) for f in fs]; exige(arqs and not any(os.path.islink(os.path.join(p,a)) for a in arqs),"artefato vazio ou com atalho")
    with open(os.path.join(p,f"registros/{tipo}-{mid[:16]}.json"),encoding="utf-8") as a: m=json.load(a)
    M.esquema(m,permite_erro=tipo=="pam"); exige(M.identidade(m)==mid and m["tipo"]==tipo and m["base"]==base,"manifesto nao corresponde ao pedido"); exige(sorted(arqs)==sorted([*(f"{M.D}/{f}" for f in m["arquivos"]),*M.nomes(m)]),"artefato com arquivo a mais ou a menos")
    M.git("checkout","-q","-f","--detach",base); shutil.copytree(p,M.RAIZ,dirs_exist_ok=True); M.git("rm","-q","--cached","--ignore-unmatch","--",*arqs); M.git("add","--",*arqs);   # sai do indice antes, para o git reler o conteudo e nao confiar em data e tamanho
    M.git("commit","-q","-m",f"Dados: {tipo}, manifesto {mid}")
    velho={f:M.conteudo(base,f"{M.D}/{f}") for f in M.TODOS}; novo={f:M.conteudo("HEAD",f"{M.D}/{f}") for f in m["arquivos"]}
    for f,b in novo.items(): exige(M.sha(b)==m["arquivos"][f],"SHA-256 diferente do manifesto: "+f)
    sit,rel,_=M.avalia(velho,novo); exige(sit==m["situacao"],f"situacao declarada ({m['situacao']}) difere da recalculada ({sit})"); exige((M.sha(rel.encode("utf-8")) if rel else None)==m["relatorio"],"relatorio difere do recalculado")
    if rel: exige(M.sha(M.conteudo("HEAD",M.nomes(m)[1]))==m["relatorio"],"relatorio enviado difere do manifesto")
    if sit!="erro": exige(M.pedido(base,"HEAD",recalcula=False)[1]==mid,"commit nao corresponde ao manifesto")
    return M.git("rev-parse","HEAD")
def abre(tipo,o):
    mid=o[tipo]; base=o["base"]; exige(M.HEX.fullmatch(mid),"identidade invalida"); b=f"dados/{tipo}-"+(o["pam_dados"]+"-" if tipo=="pam" else "")+mid[:16]; exige(FORMA[tipo].fullmatch(b),"nome de branch invalido")
    ja=pedidos(tipo); igual=[p for p in ja if p["head"]["ref"]==b]
    if any(p["state"]=="open" or p["merged_at"] for p in igual): print(b,"ja proposto"); return
    chave=FORMA["pam"].fullmatch(b)[1] if tipo=="pam" else None; mesma=lambda p:p["head"]["ref"]==b or chave and FORMA["pam"].fullmatch(p["head"]["ref"])[1]==chave
    if any(p["state"]=="closed" and not p["merged_at"] and not p["title"].startswith(SUB) and mesma(p) for p in ja): print(b,"dados ja recusados"); return
    c=prepara(tipo,mid,base); exige(tipo!="pam" or o["pam_dados"]==M.sha(b"".join(M.conteudo(c,f"{M.D}/{f}") for f in M.PAM))[:16],"identificacao dos dados da PAM nao confere"); r=remota(b)
    if r is None: M.git("push","-q","origin",f"{c}:refs/heads/{b}")
    else:
        M.git("fetch","-q","origin","refs/heads/"+b); exige(M.git("rev-parse","FETCH_HEAD^{tree}")==M.git("rev-parse",c+"^{tree}") and M.git("rev-parse","FETCH_HEAD^")==base,f"{b} ja existe com outro conteudo; examinar e apagar a mao"); print(b,"existia sem pedido; retomando")
    exige(remota("main")==base,"a main andou; o pedido nao foi aberto e sera refeito na proxima coleta")
    if tipo=="pam": t=f"PAM do IBGE, conjunto {mid[:16]} ({o['pam_situacao']})"
    else: t="Dados novos das demais fontes, conjunto "+mid[:16]
    gh("pr","create","--base","main","--head",b,"--title",t,"--body-file",os.path.join(S,tipo+".md"),*(["--draft"] if o["pam_situacao"]=="erro" and tipo=="pam" else []))
    novo=[p for p in pedidos(tipo) if p["head"]["ref"]==b and p["state"]=="open"]; exige(len(novo)==1,"o pedido nao apareceu no GitHub; o anterior foi mantido"); print(b,"proposto")
    for p in ja:
        if p["state"]=="open": gh("pr","edit",str(p["number"]),"--title",SUB+p["title"]); gh("pr","close",str(p["number"]),"--comment",f"Substituído pelo pedido {novo[0]['number']}, com dados mais novos ou sobre a versão atual da main.")
def main():
    try:
        with open(os.path.join(S,"pedidos.json")) as a: o=json.load(a)
        exige(M.SHA.fullmatch(o["base"]) and remota("main")==o["base"],"a main andou desde a coleta; nada proposto")
    except (Recusa,OSError,ValueError,KeyError) as e: print("RECUSADO:",e); return 1
    cod=0
    for t in("rotina","pam"):                                                 # um pedido com problema nao impede o outro
        try:
            if o[t]: abre(t,o)
        except (Recusa,OSError,ValueError,KeyError,TypeError) as e: print("RECUSADO:",t,e); cod=1
    return cod
if __name__=="__main__": sys.exit(main())
