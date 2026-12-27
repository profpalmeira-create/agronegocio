"""Confere a decisao do titular. Na duvida, recusa.
  confere_aprovacao.py pedido N   antes do merge: ha aprovacao do titular no commit atual e, se o IBGE revisou numero publicado, ela reconhece a revisao.
  confere_aprovacao.py main       antes de publicar: cada commit da main desde o MARCO veio de um pedido assim, com a verificacao obrigatoria verde.
Variaveis: GITHUB_REPOSITORY e, para main, MARCO (variavel do repositorio, definida pelo titular; nao fica em arquivo)."""
import os,re,sys
import manifesto as M
from gh import Recusa,TITULAR,api,eh,exige,repo
FLUXO=".github/workflows/testes.yml"; TRABALHO="integridade"; PASSOS=("Regras de integridade","Dados do pedido")
def aprovacao(n,h,ate=None,api=api):
    """Ultima posicao do titular no pedido: tem de ser APPROVED, no commit h e antes do merge."""
    v=[r for r in api(f"repos/{repo()}/pulls/{n}/reviews") if eh(r["user"],TITULAR) and r["state"] in("APPROVED","CHANGES_REQUESTED","DISMISSED") and (ate is None or r["submitted_at"]<=ate)]; exige(v,f"pedido {n} sem aprovacao do titular"); r=max(v,key=lambda x:(x["submitted_at"],x["id"]))
    exige(r["state"]=="APPROVED",f"pedido {n} sem aprovacao do titular"); exige(r["commit_id"]==h,f"pedido {n} mudou depois da aprovacao"); return r
def declaracao(r,m,i):
    """Revisao do IBGE: aprovar nao basta; o texto reconhece o manifesto e diz o motivo."""
    if m["situacao"]!="revisao": return
    t=(r.get("body") or "").replace("\r",""); exige(f"Reconheço a revisão do IBGE no manifesto {i}." in t,"a aprovacao nao reconhece a revisao do IBGE neste manifesto"); x=re.search(r"^Motivo:[ \t]*(\S.*)$",t,re.M); exige(x and len(x[1].strip())>=15,"a aprovacao da revisao nao diz o motivo")
def verificacao(p,ate,api=api):
    """A execucao mais recente do fluxo certo, no evento certo e no commit certo, terminou verde antes do merge e passou pelos passos exigidos."""
    n,h=p["number"],p["head"]["sha"]; rs=[r for r in api(f"repos/{repo()}/actions/workflows/testes.yml/runs?event=pull_request&head_sha={h}","workflow_runs") if r["path"].split("@")[0]==FLUXO and r["event"]=="pull_request" and r["head_sha"]==h and (r["head_repository"] or {}).get("full_name")==repo() and r["created_at"]<=ate]
    exige(rs,f"pedido {n} sem execucao de {FLUXO} no commit aprovado"); r=max(rs,key=lambda x:(x["run_number"],x["run_attempt"])); exige((r["status"],r["conclusion"])==("completed","success") and r["updated_at"]<=ate,f"pedido {n}: {FLUXO} nao terminou verde antes do merge")
    js=[j for j in api(f"repos/{repo()}/actions/runs/{r['id']}/jobs","jobs") if j["name"]==TRABALHO]; exige(len(js)==1 and js[0]["conclusion"]=="success" and js[0]["head_sha"]==h,f"pedido {n}: trabalho {TRABALHO} ausente ou sem sucesso"); ok={s["name"] for s in js[0]["steps"] if s["conclusion"]=="success"}; exige(set(PASSOS)<=ok,f"pedido {n}: a verificacao nao executou todos os passos exigidos")
def do_pedido(p,ate=None,api=api):
    exige(p["base"]["ref"]=="main" and (p["head"]["repo"] or {}).get("full_name")==repo(),"pedido de fora do repositorio ou para outra branch"); exige(not eh(p["user"],TITULAR) and p["user"].get("id")!=TITULAR[1],f"pedido {p['number']} foi aberto pela conta do titular; ninguem aprova o proprio pedido"); return aprovacao(p["number"],p["head"]["sha"],ate,api)
def commit(c,api=api):
    ps=[p for p in api(f"repos/{repo()}/commits/{c}/pulls") if p.get("merged_at") and p.get("merge_commit_sha")==c and p["base"]["ref"]=="main"]; exige(len(ps)==1,f"{c[:7]} entrou na main sem pedido"); p=ps[0]; h,ate=p["head"]["sha"],p["merged_at"]; pai=M.git("rev-parse",c+"^1")
    r=do_pedido(p,ate,api); verificacao(p,ate,api); exige(M.git("merge-base",pai,h)==pai and M.git("rev-parse",c+"^{tree}")==M.git("rev-parse",h+"^{tree}"),f"o conteudo da main difere do aprovado no pedido {p['number']}; a branch estava desatualizada")
    x=M.pedido(pai,c,recalcula=False)
    if x: declaracao(r,*x)
    print(c[:7],"pedido",p["number"],"aprovacao",r["html_url"],"sem dados" if not x else f"{x[0]['tipo']} {x[0]['situacao']} {x[1]}"); return p["number"]
def main():
    try:
        if sys.argv[1:2]==["pedido"] and len(sys.argv)==3:
            n=int(sys.argv[2]); ps=[p for p in api(f"repos/{repo()}/pulls?state=open") if p["number"]==n]; exige(len(ps)==1,"pedido nao esta aberto"); p=ps[0]; r=do_pedido(p); x=M.pedido("origin/main",p["head"]["sha"],recalcula=False)
            if x: declaracao(r,*x)
            print("decisao do titular confere:",r["html_url"]); return 0
        if sys.argv[1:]==["main"]:
            m=os.environ.get("MARCO","").strip(); exige(M.SHA.fullmatch(m),"MARCO nao definido pelo titular"); cs=M.git("rev-list","--first-parent","HEAD").split(); exige(m in cs,"MARCO fora da main")
            for c in reversed(cs[:cs.index(m)]): commit(c)
            print("todos os commits desde o marco foram aprovados pelo titular"); return 0
        print("uso: confere_aprovacao.py pedido N | main"); return 2
    except (Recusa,KeyError,ValueError,TypeError,AttributeError) as e: print("RECUSADO:",type(e).__name__,e); return 1
if __name__=="__main__": sys.exit(main())
