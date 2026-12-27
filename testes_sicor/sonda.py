"""Consulta de leitura ao servico publico do Banco Central (Matriz de Dados do Credito Rural)."""
import time,urllib.parse,urllib.request
B="https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/"
def g(p,lim=1500):
    for k in range(3):
        try:
            t=time.time(); r=urllib.request.urlopen(B+p,timeout=120); b=r.read(); print("==",p[:200],r.status,len(b),f"{time.time()-t:.1f}s"); print(b[:lim].decode("utf-8","replace")); return b
        except Exception as e:
            print("==",p[:200],repr(e)[:200],(e.read()[:300] if hasattr(e,"read") else "")); time.sleep(5)
q=lambda **k:"&".join("$"+a+"="+urllib.parse.quote(str(v)) for a,v in k.items())
g("?$format=json",4000)
g("$metadata",14000)
for r in("CusteioMunicipioProduto","InvestMunicipioProduto"): g(r+"?"+q(top=3,format="json"))
