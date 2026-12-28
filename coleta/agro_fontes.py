"""Ficha de cada fonte: endereco, periodo do dado, ultima atualizacao feita pelo orgao, periodicidade e data da coleta.
As datas do IBGE e do Comex Stat sao lidas nos proprios servicos. As das publicacoes em PDF sao fixas: revisar a cada edicao nova."""
import datetime,sys
from comum import MESES,grava,le
from regiao import js
HOJE=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%d/%m/%Y")
def ibge(t,nome,per,dado=None):
    p=js(f"https://servicodados.ibge.gov.br/api/v3/agregados/{t}/periodos"); u=p[-1]; d=dado or u["id"]
    if len(d)==6: d=f"{MESES[int(d[4:])-1]}/{d[:4]}"
    return dict(nome=f"IBGE, {nome}, tabela {t}",url=f"https://sidra.ibge.gov.br/tabela/{t}",dado=d,atualizado=u["modificacao"],periodicidade=per)
def comex():
    c=js("https://api-comexstat.mdic.gov.br/cities/dates/updated")["data"]; a,m,d=c["updated"].split("-")
    return dict(nome="MDIC, Comex Stat",url="https://comexstat.mdic.gov.br/pt/municipio",dado=f"{MESES[int(c['monthNumber'])-1]}/{c['year']}",atualizado=f"{d}/{m}/{a}",periodicidade="mensal")
def psr():
    s=le("seguro"); s["ultimo_ano"]=s["anos"][-1]
    return dict(nome="Ministério da Agricultura, SISSER/PSR",url="https://dados.agricultura.gov.br/dataset/sisser3",dado=f"apólices até {s['ultimo_ano']}, indenizações até {s['ultimo_ind']}",atualizado="/".join(reversed(s["base"].split("-"))),periodicidade="mensal; histórico anual")
def main():
    G="https://www.agricultura.rs.gov.br/upload/arquivos/"; S="Secretaria da Agricultura do RS, "
    F=dict(
     pam=lambda:ibge(5457,"Produção Agrícola Municipal","anual"),ppm=lambda:ibge(3939,"Pesquisa da Pecuária Municipal","anual"),
     animal=lambda:ibge(74,"Produção de origem animal","anual"),silv=lambda:ibge(291,"Extração Vegetal e Silvicultura","anual"),
     pib=lambda:ibge(5938,"PIB dos Municípios","anual","2021"),ipca=lambda:ibge(1737,"IPCA","mensal","médias anuais até "+le("lavouras")["anos"][-1]),   # ipca: o periodo usado nas correcoes, nao o ultimo mes divulgado
     comex=comex,
     psr=psr,
     sicor=lambda:dict(nome="Banco Central, Matriz de Dados do Crédito Rural (Sicor)",url="https://dadosabertos.bcb.gov.br/dataset/matrizdadoscreditorural",dado="contratos até "+le("credito")["ate"],atualizado="data não informada; consulta em "+le("credito")["consulta"],periodicidade="mensal"),
     cadastro=lambda:dict(nome=S+"Cadastro Olivícola",url=G+"202208/25095747-circular-tecnica-13-cadastro-olivicola-2022-final.pdf",dado="2022",atualizado="agosto de 2022",periodicidade="sem data fixa (edições de 2017 e 2022)"),
     safras=lambda:dict(nome=S+"Pró-Oliva, safras",url=G+"202608/05090743-safras-2023-2024-2025-2026.pdf",dado="safra 2026",atualizado="agosto de 2026",periodicidade="anual, por safra"),
     evolucao=lambda:dict(nome=S+"Pró-Oliva, evolução desde 2010",url=G+"202508/18121051-evolucao-producao-azeites-2010-2024-congreso-uy.pdf",dado="2006 a 2024",atualizado="agosto de 2025",periodicidade="sem data fixa"),
     rag=lambda:dict(nome=S+"Radiografia da Agropecuária Gaúcha",url=G+"202609/01100156-rag-2026-vf.pdf",dado="2026",atualizado="setembro de 2026",periodicidade="anual"),
     ibraoliva=lambda:dict(nome="Ibraoliva, divulgação à imprensa",url="https://www.agrolink.com.br/noticias/azeite-brasileiro-bate-recorde--mas-alerta-para-2027_518378.html",dado="safra 2026",atualizado="agosto de 2026",periodicidade="anual, por safra"))
    R={}
    for k,f in F.items():
        try: x=f(); assert x["atualizado"] and x["dado"]; R[k]=x
        except Exception as e: print("ficha indisponivel:",k,type(e).__name__,e)     # quem chama decide: sem ficha, a fonte fica como estava
    grava("fontes",dict(coleta=HOJE,fontes=R)); print({k:(v["dado"],v["atualizado"]) for k,v in R.items()}); return len(R)==len(F)
if __name__=="__main__": sys.exit(0 if main() else 3)
