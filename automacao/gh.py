"""Acesso ao GitHub pela linha de comando gh, com paginacao propria (nao depende de --slurp nem de limite de lista)."""
import json,os,subprocess
TITULAR=("profpalmeira-create",372516087); ROBO=("github-actions[bot]",41898282)     # nome e numero: o nome pode mudar de dono, o numero nao
class Recusa(Exception): pass
def exige(ok,m):
    if not ok: raise Recusa(m)
def api(c,chave=None):
    """Todas as paginas de um endereco. chave: nome da lista dentro da resposta, quando ela nao e a propria lista."""
    t=[]; p=1
    while True:
        r=subprocess.run(["gh","api","-H","X-GitHub-Api-Version: 2022-11-28",f"{c}{'&' if '?' in c else '?'}per_page=100&page={p}"],capture_output=True,text=True); exige(r.returncode==0,"GitHub nao respondeu: "+c)
        x=json.loads(r.stdout); x=x if chave is None else x.get(chave); exige(isinstance(x,list),"resposta inesperada do GitHub: "+c); t+=x
        if len(x)<100: return t
        p+=1
eh=lambda u,quem:bool(u) and (u.get("login"),u.get("id"))==quem
repo=lambda:os.environ["GITHUB_REPOSITORY"]
