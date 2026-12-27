"""Ficha de cada fonte: endereco, periodo do dado, ultima atualizacao feita pelo orgao, periodicidade e data da coleta.
As datas do IBGE e do Comex Stat sao lidas nos proprios servicos. As das publicacoes em PDF sao fixas: revisar a cada edicao nova."""
import datetime
from comum import MESES,grava,le
from regiao import js
HOJE=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%d/%m/%Y")
def ibge(t,nome,per,dado=None):
    p=js(f"https://servicodados.ibge.gov.br/api/v3/agregados/{t}/periodos"); u=p[-1]; d=dado or u["id"]
    if len(d)==6: d=f"{MESES[int(d[4:])-1]}/{d[:4]}"
    return dict(nome=f"IBGE, {nome}, tabela {t}",url=f"https://sidra.ibge.gov.br/tabela/{t}",dado=d,atualizado=u["modificacao"],periodicidade=per)
def main():
    c=js("https://api-comexstat.mdic.gov.br/cities/dates/updated")["data"]; a,m,d=c["updated"].split("-"); G="https://www.agricultura.rs.gov.br/upload/arquivos/"; S="Secretaria da Agricultura do RS, "
    s=le("seguro"); s["ultimo_ano"]=s["anos"][-1]
    F=dict(
     pam=ibge(5457,"Produção Agrícola Municipal","anual"),ppm=ibge(3939,"Pesquisa da Pecuária Municipal","anual"),
     animal=ibge(74,"Produção de origem animal","anual"),silv=ibge(291,"Extração Vegetal e Silvicultura","anual"),
     pib=ibge(5938,"PIB dos Municípios","anual","2021"),ipca=ibge(1737,"IPCA","mensal","médias anuais até "+le("lavouras")["anos"][-1])   # o periodo usado nas correcoes, nao o ultimo mes divulgado
     ,
     comex=dict(nome="MDIC, Comex Stat",url="https://comexstat.mdic.gov.br/pt/municipio",dado=f"{MESES[int(c['monthNumber'])-1]}/{c['year']}",atualizado=f"{d}/{m}/{a}",periodicidade="mensal"),
     psr=dict(nome="Ministério da Agricultura, SISSER/PSR",url="https://dados.agricultura.gov.br/dataset/sisser3",dado=f"apólices até {s['ultimo_ano']}, indenizações até {s['ultimo_ind']}",atualizado="/".join(reversed(s["base"].split("-"))),periodicidade="mensal; histórico anual"),
     sicor=dict(nome="Banco Central, Matriz de Dados do Crédito Rural (Sicor)",url="https://dadosabertos.bcb.gov.br/dataset/matrizdadoscreditorural",dado="contratos até "+le("credito")["ate"],atualizado="data não informada; consulta em "+le("credito")["consulta"],periodicidade="mensal"),
     cadastro=dict(nome=S+"Cadastro Olivícola",url=G+"202208/25095747-circular-tecnica-13-cadastro-olivicola-2022-final.pdf",dado="2022",atualizado="agosto de 2022",periodicidade="sem data fixa (edições de 2017 e 2022)"),
     safras=dict(nome=S+"Pró-Oliva, safras",url=G+"202608/05090743-safras-2023-2024-2025-2026.pdf",dado="safra 2026",atualizado="agosto de 2026",periodicidade="anual, por safra"),
     evolucao=dict(nome=S+"Pró-Oliva, evolução desde 2010",url=G+"202508/18121051-evolucao-producao-azeites-2010-2024-congreso-uy.pdf",dado="2006 a 2024",atualizado="agosto de 2025",periodicidade="sem data fixa"),
     rag=dict(nome=S+"Radiografia da Agropecuária Gaúcha",url=G+"202609/01100156-rag-2026-vf.pdf",dado="2026",atualizado="setembro de 2026",periodicidade="anual"),
     ibraoliva=dict(nome="Ibraoliva, divulgação à imprensa",url="https://www.agrolink.com.br/noticias/azeite-brasileiro-bate-recorde--mas-alerta-para-2027_518378.html",dado="safra 2026",atualizado="agosto de 2026",periodicidade="anual, por safra"))
    assert all(x["atualizado"] and x["dado"] for x in F.values())
    grava("fontes",dict(coleta=HOJE,fontes=F)); print({k:(v["dado"],v["atualizado"]) for k,v in F.items()})
if __name__=="__main__": main()
