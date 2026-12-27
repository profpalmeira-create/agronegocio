"""Roda os coletores com volta atras. Cada fonte e um grupo fechado: dados e fichas andam juntos ou nao andam.
Fica como esta aprovado em HEAD o grupo que falha, estoura o tempo, grava JSON fora do formato, perde a ficha ou nao passa no teste sozinho.
Os demais seguem. Excecao: PAM que nao passa no teste segue como erro, para o Eduardo ver. Sem o arquivo de fichas, nada e proposto: dado sem data comprovada nao entra.
Grava saida/estado.json."""
import json,os,shutil,subprocess,sys
import manifesto as M
from manifesto import D,FONTES,TODOS
CAMPOS=("nome","url","dado","atualizado","periodicidade")
cam=lambda f:os.path.join(M.RAIZ,D,f)
def grava(f,b):
    with open(cam(f),"wb") as a: a.write(b)
def le(f):
    """Objeto JSON com todas as chaves de primeiro nivel do aprovado; senao, None."""
    try:
        with open(cam(f),encoding="utf-8") as a: o=json.load(a)
        return o if isinstance(o,dict) and set(o)>=set(json.loads(VELHO[f])) else None
    except (OSError,ValueError): return None
VELHO={}
def volta(fs):
    for f in fs: grava(f,VELHO[f])
def roda(py,lim):
    try: return subprocess.run([sys.executable,os.path.join("coleta",py)],cwd=M.RAIZ,timeout=lim).returncode
    except subprocess.TimeoutExpired: return None
def ficha(x): return isinstance(x,dict) and set(x)==set(CAMPOS) and all(isinstance(x[c],str) and x[c].strip() for c in CAMPOS) and x["url"].startswith("https://")
def compoe(novas,data): o=json.loads(VELHO["fontes.json"]); o["fontes"].update(novas); o["coleta"]=data; return json.dumps(o,ensure_ascii=False,separators=(",",":")).encode("utf-8")
def main():
    VELHO.update({f:M.conteudo("HEAD",f"{D}/{f}") for f in TODOS}); volta(TODOS); est={}      # parte sempre do que esta aprovado
    for n,(py,fs,_,lim) in FONTES.items():
        est[n]="ok" if roda(py,lim)==0 and all(le(f) is not None for f in fs) else "falhou"
        if est[n]!="ok": volta(fs)
    roda("agro_fontes.py",300); o=le("fontes.json"); fic=o["fontes"] if o and isinstance(o["fontes"],dict) and isinstance(o["coleta"],str) and o["coleta"] else {}; boas={}   # saida 3 = faltou alguma ficha; as que vieram valem
    for n,(_,fs,ks,_) in FONTES.items():
        if est[n]=="ok" and not all(ficha(fic.get(k)) for k in ks): est[n]="sem-ficha"
        if est[n]=="ok" and n!="ibge":
            g={k:fic[k] for k in ks}; muda={"fontes.json":compoe(g,o["coleta"])}
            for f in fs:
                with open(cam(f),"rb") as a: muda[f]=a.read()
            if any(muda[f]!=VELHO[f] for f in muda) and not M.testa({**VELHO,**muda})[0]: est[n]="reprovada"
        if est[n]=="ok": boas.update({k:fic[k] for k in ks})
        else: volta(fs)
    grava("fontes.json",compoe(boas,o["coleta"]) if boas else VELHO["fontes.json"]); s=os.path.join(M.RAIZ,"saida"); shutil.rmtree(s,ignore_errors=True); os.makedirs(s)
    with open(os.path.join(s,"estado.json"),"w") as a: json.dump(est,a)
    print("fontes:",est); return 0
if __name__=="__main__": sys.exit(main())
