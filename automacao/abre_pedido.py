"""Abre os pedidos preparados por separa.py. Nunca grava na main, nunca altera um pedido aberto e nunca usa envio forcado.
Conjunto igual ja proposto: nada a fazer. Conjunto novo: pedido novo, e o anterior do mesmo tipo e fechado como substituido.
PAM recusada (pedido fechado sem merge e sem ser substituido) nao volta sozinha com os mesmos dados."""
import json,os,shutil,subprocess,sys
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S=os.path.join(RAIZ,"saida"); SUB="[Substituído] "
def r(*c): return subprocess.run(c,cwd=RAIZ,check=True,capture_output=True,text=True).stdout.strip()
def pedidos(pre): return [p for p in json.loads(r("gh","pr","list","--state","all","--limit","500","--json","number,headRefName,state,title") or "[]") if p["headRefName"].startswith(pre)]
def abre(tipo,branch,titulo,base,rascunho=False):
    ja=pedidos(f"dados/{tipo}-")
    if r("git","ls-remote","origin","refs/heads/"+branch) or any(p["headRefName"]==branch for p in ja): print(branch,"ja proposto"); return
    if tipo=="pam" and any(p["state"]=="CLOSED" and not p["title"].startswith(SUB) and p["headRefName"].startswith(branch.rsplit("-",1)[0]+"-") for p in ja): print(branch,"dados ja recusados"); return
    r("git","checkout","-q","-f","-B",branch,base); shutil.copytree(os.path.join(S,tipo),RAIZ,dirs_exist_ok=True); r("git","add","site/data","registros"); r("git","commit","-q","-m",titulo); r("git","push","-q","origin",f"HEAD:refs/heads/{branch}")
    r("gh","pr","create","--base","main","--head",branch,"--title",titulo,"--body-file",os.path.join(S,tipo+".md"),*(["--draft"] if rascunho else [])); print(branch,"proposto")
    for p in ja:
        if p["state"]=="OPEN": r("gh","pr","edit",str(p["number"]),"--title",SUB+p["title"]); r("gh","pr","close",str(p["number"]),"--comment","Substituído por um pedido com dados mais novos ou sobre a versão atual da main: "+branch)
def main():
    with open(os.path.join(S,"pedidos.json")) as a: o=json.load(a)
    if r("git","ls-remote","origin","refs/heads/main").split()[0]!=o["base"]: print("a main andou desde a coleta; nada proposto"); return 1
    if o["rotina"]: abre("rotina","dados/rotina-"+o["rotina"],"Dados novos das demais fontes, conjunto "+o["rotina"],o["base"])
    if o["pam"]: abre("pam",f"dados/pam-{o['pam_dados']}-{o['pam']}",f"PAM do IBGE, conjunto {o['pam']} ({o['pam_situacao']})",o["base"],o["pam_situacao"]=="erro")
    return 0
if __name__=="__main__": sys.exit(main())
