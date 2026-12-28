"""Separa os dados novos em dois pedidos de aprovacao: a PAM (com a pecuaria do IBGE) e o resto. Roda depois de coleta.py; grava so em saida/.
Cada pedido e um conjunto fechado, descrito por um manifesto (ver manifesto.py). O nome da branch sai dele: mudou um byte ou a base, e outro pedido."""
import json,os,shutil,sys
import manifesto as M
from manifesto import D,FONTES,PAM,TODOS,sha
FICHAS=FONTES["ibge"][2]; compacta=lambda o:json.dumps(o,ensure_ascii=False,separators=(",",":")).encode("utf-8")
FRASE={"erro":"**Não aprovar.** O conjunto não passa nas regras de integridade, e a verificação obrigatória impede o merge.","revisao":"**Exige decisão.** O IBGE mudou número já publicado, ou entrou ou saiu uma série com histórico. Isso não prova erro na fonte.",
 "sem-revisao":"Nenhum número já publicado de arroz, soja, azeitona ou total mudou. Conferir os alertas antes de aprovar.","ok":"Dados novos das fontes que não são a PAM. Teste completo: **passa**."}
def essencia(f,b):
    """Conteudo sem as datas de consulta, que mudam todo dia e nao sao dado novo."""
    o=json.loads(b)
    if f=="fontes.json": o.pop("coleta",None); o["fontes"]["sicor"].pop("atualizado",None)
    if f=="credito.json": o.pop("consulta",None)
    return o
def dados_id(novo): return sha(b"".join(novo[f] for f in PAM))[:16]
def escreve(m,arqs,rel,avisos):
    i,t=M.identidade(m),m["tipo"]; p=os.path.join(M.RAIZ,"saida",t); os.makedirs(os.path.join(p,D)); M.escreve(p,m,rel); x=[FRASE[m["situacao"]],""]
    for f,b in arqs.items():
        with open(os.path.join(p,D,f),"wb") as a: a.write(b)
    if rel: x+=["Resumo: "+next((l for l in rel.splitlines() if l.startswith("PAM:")),"comparação não concluída"),"",*("- "+l[:300] for l in avisos[:20]),"","Primeiras linhas do relatório (o completo está em `registros/`):","","```",*[l[:220] for l in rel.splitlines() if l.startswith(("ERRO","ALERTA"))][:60],"```",""]
    if m["situacao"]=="revisao": x+=["Para aceitar a revisão, a aprovação precisa trazer este texto, com o motivo preenchido:","","```",f"Reconheço a revisão do IBGE no manifesto {i}.","Motivo: ","```",""]
    x+=["| Arquivo | SHA-256 |","|---|---|",*(f"| `{f}` | `{h}` |" for f,h in m["arquivos"].items()),"",f"Base: `{m['base']}`","",f"Manifesto: `{i}`","","A aprovação vale só para este conjunto sobre esta base. Dado novo abre outro pedido; este não é alterado.",""]
    with open(os.path.join(M.RAIZ,"saida",t+".md"),"w",encoding="utf-8") as a: a.write("\n".join(x))
    return i
def main():
    s=os.path.join(M.RAIZ,"saida"); os.makedirs(s,exist_ok=True); hb=M.git("rev-parse","HEAD"); out=dict(base=hb,rotina="",pam="",pam_dados="",pam_situacao="",falha=""); cod=0
    for n in("pam","rotina"): shutil.rmtree(os.path.join(s,n),ignore_errors=True)
    velho={f:M.conteudo("HEAD",f"{D}/{f}") for f in TODOS}; novo={}
    for f in TODOS:
        with open(os.path.join(M.RAIZ,D,f),"rb") as a: novo[f]=a.read()
    fn,fv=json.loads(novo["fontes.json"]),json.loads(velho["fontes.json"]); pam={f:novo[f] for f in PAM if json.loads(novo[f])!=json.loads(velho[f])}; rot={f:b for f,b in novo.items() if f not in PAM}
    if pam: o=json.loads(novo["fontes.json"]); o["fontes"].update({k:fv["fontes"][k] for k in FICHAS}); rot["fontes.json"]=compacta(o)      # a rotina segue sem nada da PAM, nem dado nem ficha
    muda={f:b for f,b in rot.items() if essencia(f,b)!=essencia(f,velho[f])}
    if muda:
        sit,_,u=M.avalia(velho,muda)
        if sit=="ok": out["rotina"]=escreve(M.monta("rotina",hb,muda,sit),muda,None,u)
        else: cod=1; out["falha"]="as fontes passam sozinhas, mas nao juntas"; print("ROTINA REPROVADA:",*u[-3:],sep="\n")
    if pam:
        o=json.loads(velho["fontes.json"]); o["fontes"].update({k:fn["fontes"][k] for k in FICHAS}); f=compacta(o); cand={**pam,**({"fontes.json":f} if json.loads(f)!=fv else {})}
        sit,rel,u=M.avalia(velho,cand); out.update(pam=escreve(M.monta("pam",hb,cand,sit,rel),cand,rel,u),pam_dados=dados_id(novo),pam_situacao=sit)
    with open(os.path.join(s,"pedidos.json"),"w") as a: json.dump(out,a)
    print(out); return cod
if __name__=="__main__": sys.exit(main())
