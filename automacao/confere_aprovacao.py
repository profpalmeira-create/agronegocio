"""Ultima barreira antes de publicar. Cada commit da main desde o marco precisa vir de um pedido aprovado pelo titular naquele SHA exato,
com a verificacao `integridade` verde e o mesmo conteudo aprovado. Em pedido de dados, o manifesto tem de bater com os arquivos. Na duvida, nao publica.
Uso: MARCO=<sha> GITHUB_REPOSITORY=dono/repo confere_aprovacao.py   (MARCO e variavel do repositorio, definida pelo titular; nao fica em arquivo)"""
import hashlib,json,os,subprocess,sys
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TITULAR="profpalmeira-create"; CHECK="integridade"
class Recusa(Exception): pass
def git(*a,txt=True):
    r=subprocess.run(["git",*a],cwd=RAIZ,capture_output=True,text=txt)
    if r.returncode: raise Recusa("git "+" ".join(a)+" falhou")
    return r.stdout.strip() if txt else r.stdout
def api(c):
    r=subprocess.run(["gh","api","--paginate","--slurp",c],capture_output=True,text=True)
    if r.returncode: raise Recusa("GitHub nao respondeu: "+c)
    return json.loads(r.stdout)
def exige(ok,m):
    if not ok: raise Recusa(m)
def manifesto(c,ramo):
    tipo=ramo.split("/")[1].split("-")[0]; mid=ramo.rsplit("-",1)[1]; m=json.loads(git("show",f"{c}:registros/{tipo}-{mid}.json"))
    exige(hashlib.sha256(json.dumps(m,ensure_ascii=False,separators=(",",":")).encode("utf-8")).hexdigest()[:12]==mid,"manifesto nao corresponde ao pedido "+ramo); exige(m["base"]==git("rev-parse",c+"^1"),"base diferente da aprovada em "+ramo); exige(m["situacao"]!="erro","conjunto com erro de integridade: "+ramo)
    for f,h in m["arquivos"].items(): exige(hashlib.sha256(git("show",f"{c}:site/data/{f}",txt=False)).hexdigest()==h,"SHA-256 diferente do aprovado: "+f)
    exige(set(git("diff","--name-only",c+"^1",c).splitlines())<={*("site/data/"+f for f in m["arquivos"]),f"registros/{tipo}-{mid}.json",f"registros/{tipo}-{mid}.tsv"},"pedido de dados mexeu em outros arquivos: "+ramo)
def confere(c,repo,api=api):
    ps=[p for pg in api(f"repos/{repo}/commits/{c}/pulls") for p in pg if p.get("merged_at") and p.get("merge_commit_sha")==c and p["base"]["ref"]=="main"]; exige(len(ps)==1,f"{c[:7]} entrou na main sem pedido"); p=ps[0]; n,h=p["number"],p["head"]["sha"]
    exige(p["user"]["login"]!=TITULAR,f"pedido {n} foi aberto pela conta do titular; ninguem aprova o proprio pedido")
    v=[r for pg in api(f"repos/{repo}/pulls/{n}/reviews") for r in pg if r["user"]["login"]==TITULAR and r["state"] in("APPROVED","CHANGES_REQUESTED","DISMISSED")]; exige(v and v[-1]["state"]=="APPROVED",f"pedido {n} sem aprovacao do titular"); exige(v[-1]["commit_id"]==h,f"pedido {n} mudou depois da aprovacao")
    k=sorted((x for pg in api(f"repos/{repo}/commits/{h}/check-runs") for x in pg["check_runs"] if x["name"]==CHECK and x["app"]["slug"]=="github-actions"),key=lambda x:x["id"]); exige(k and k[-1]["conclusion"]=="success",f"pedido {n} sem a verificacao {CHECK} verde no commit aprovado")
    exige(git("rev-parse",c+"^{tree}")==git("rev-parse",h+"^{tree}"),f"o conteudo da main difere do aprovado no pedido {n}; a branch estava desatualizada")
    if p["head"]["ref"].startswith("dados/"): manifesto(c,p["head"]["ref"])
    return n
def main():
    try:
        m,repo=os.environ.get("MARCO","").strip(),os.environ["GITHUB_REPOSITORY"]; exige(len(m)==40,"MARCO nao definido pelo titular"); cs=git("rev-list","--first-parent","HEAD").split(); exige(m in cs,"MARCO fora da main")
        for c in reversed(cs[:cs.index(m)]): print(c[:7],"aprovado no pedido",confere(c,repo))
    except (Recusa,KeyError,ValueError,TypeError) as e: print("NAO PUBLICAR:",e); return 1
    print("todos os commits desde o marco foram aprovados pelo titular"); return 0
if __name__=="__main__": sys.exit(main())
