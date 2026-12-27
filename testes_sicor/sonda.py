"""Descobre quais filtros e tamanhos o servico aceita."""
import json,time,urllib.parse,urllib.request
B="https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/"
def g(rec,cod="%20",**k):
    q="&".join("$"+a+"="+(urllib.parse.quote(str(v)) if cod=="%20" else urllib.parse.quote_plus(str(v))) for a,v in k.items()); t=time.time()
    try: v=json.load(urllib.request.urlopen(B+rec+"?"+q,timeout=300))["value"]; print("OK ",rec,k,len(v),f"{time.time()-t:.0f}s",str(v[:1])[:420],flush=True)
    except Exception as e: print("ERRO",rec,k,repr(e)[:80],(e.read()[:250] if hasattr(e,"read") else ""),f"{time.time()-t:.0f}s",flush=True)
    time.sleep(2)
C="CusteioMunicipioProduto"; F=dict(format="json")
g(C,filter="codIbge eq '4301602'",top=5,**F)
g(C,filter="cdEstado eq '24'",top=5,**F)
g(C,filter="AnoEmissao eq '2025'",top=5,**F)
g(C,filter="cdEstado eq '24' and AnoEmissao eq '2025'",top=5,**F)
g(C,filter="cdEstado eq '24' and AnoEmissao eq '2025' and MesEmissao eq '10'",top=5,**F)
g(C,top=5,select="codIbge,nomeProduto,VlCusteio",**F)
g(C,filter="codIbge eq '4301602' and AnoEmissao eq '2025'",top=10000,**F)
g(C,filter="codIbge eq '4301602'",top=100000,**F)
g(C,filter="cdEstado eq '24' and AnoEmissao eq '2025' and MesEmissao eq '10'",top=100000,**F)
g(C,filter="cdEstado eq '24' and AnoEmissao eq '2025'",top=100000,**F)
I="InvestMunicipioProduto"
g(I,filter="Municipio eq 'BAGÉ' and cdEstado eq '24'",top=20000,**F)
S="CusteioInvestimentoComercialIndustrialSemFiltros"
g(S,filter="codMunicIbge eq '4301602' and AnoEmissao eq '2025'",top=20000,**F)
