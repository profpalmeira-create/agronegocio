"""Roda os coletores, um por vez, com volta atras. Fonte que falha, estoura o tempo ou grava JSON invalido fica como estava em HEAD:
dados e fichas. Uma fonte com problema nao segura as outras nem ganha data nova. Grava saida/estado.json."""
import json,os,shutil,subprocess,sys
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D="site/data"
# fonte: (coletor, arquivos, fichas em fontes.json, limite em segundos)
FONTES={"ibge":("agro_ibge.py",("lavouras.json","pecuaria.json"),("pam","ppm","animal","silv","ipca"),1200),"economia":("agro_economia.py",("economia.json",),("pib","comex"),300),
 "oliva":("agro_oliva.py",("oliva.json",),("cadastro","safras","evolucao","rag","ibraoliva"),300),"seguro":("agro_seguro.py",("seguro.json",),("psr",),1800),"credito":("agro_credito.py",("credito.json",),("sicor",),1800)}
cam=lambda f:os.path.join(RAIZ,D,f)
def base(f):
    r=subprocess.run(["git","show",f"HEAD:{D}/{f}"],cwd=RAIZ,capture_output=True)
    if r.returncode: raise SystemExit(f"{f}: sem versao anterior em HEAD; revisao obrigatoria")
    return r.stdout
def volta(fs):
    for f in fs:
        with open(cam(f),"wb") as a: a.write(base(f))
def valido(f):
    try:
        with open(cam(f),encoding="utf-8") as a: return isinstance(json.load(a),dict)
    except (OSError,ValueError): return False
def roda(py,fs,lim):
    try: ok=subprocess.run([sys.executable,os.path.join("coleta",py)],cwd=RAIZ,timeout=lim).returncode==0
    except subprocess.TimeoutExpired: ok=False
    ok=ok and all(valido(f) for f in fs)
    if not ok: volta(fs)
    return ok
def main():
    volta([f for x in FONTES.values() for f in x[1]]+["fontes.json"])      # parte sempre do que esta aprovado
    est={n:roda(py,fs,lim) for n,(py,fs,_,lim) in FONTES.items()}; est["fontes"]=roda("agro_fontes.py",("fontes.json",),300)
    if not est["fontes"]: volta([f for x in FONTES.values() for f in x[1]])   # sem ficha nova, nenhum dado novo e proposto
    else:
        v=json.loads(base("fontes.json"))["fontes"]
        with open(cam("fontes.json"),encoding="utf-8") as a: o=json.load(a)
        for n,x in FONTES.items():
            if not est[n]: o["fontes"].update({k:v[k] for k in x[2]})
        with open(cam("fontes.json"),"w",encoding="utf-8") as a: json.dump(o,a,ensure_ascii=False,separators=(",",":"))
    s=os.path.join(RAIZ,"saida"); shutil.rmtree(s,ignore_errors=True); os.makedirs(s)
    with open(os.path.join(s,"estado.json"),"w") as a: json.dump(est,a)
    print("fontes:",est); return 0
if __name__=="__main__": sys.exit(main())
