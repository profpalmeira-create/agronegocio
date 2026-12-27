"""Compara a PAM candidata com a versão publicada anterior, sem gravar dados.

Uso: python tests/compara_pam.py [--detalhe] [--base REF | ANTERIOR.json NOVO.json]
Sem argumentos, lê o JSON de HEAD e o JSON da pasta de trabalho.
Após commit de dados, use --base origin/main ou o commit anterior.
Uma divergência bloqueante exige decisão do titular, não prova erro do IBGE.
"""
import argparse
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

ARQUIVO = "site/data/lavouras.json"
RAIZ = Path(__file__).resolve().parents[1]
# Azeitona é essencial somente na comparação histórica, por decisão de Eduardo.
ESSENCIAIS = {"Arroz", "Soja", "Azeitona", "Total"}
from integridade_pam import SEM_SERIE_ARROZ
sys.path.insert(0,str(RAIZ/"coleta"))
from regiao import PAMPA, TODOS
RECORTES = (("24 municípios",PAMPA),("42 municípios",TODOS),("RS",["RS"]))
CAMPOS = {"ha", "col", "q", "v"}
AUSENTE = object()
# Fatores são arredondados a seis casas; com ambos >= 1, a comparação
# de duas razões tolera esses resíduos. 3 ppm = 0,0003% relativo.
TOL_IPCA = 3e-6


@dataclass(frozen=True)
class Mudanca:
    nivel: str
    municipio: str
    cultura: str
    campo: str
    ano: str
    antigo: object
    novo: object
    motivo: str

    def linha(self):
        return "\t".join((self.nivel, self.municipio, self.cultura, self.campo,
                          self.ano, apresentar(self.antigo), apresentar(self.novo),
                          variacao(self.antigo,self.novo), self.motivo))


def numero(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)


def apresentar(v):
    if v is AUSENTE:
        return "ausente"
    if v is None:
        return "nulo"
    return str(v)


def variacao(a,b):
    if not numero(a) or not numero(b) or a == 0:
        return "n/a"
    return f"{100*(b-a)/a:.6g}%"


def mapa(d):
    """Mapeia os valores pela identidade territorial, produto, campo e ano."""
    anos=d["anos"]
    if (not isinstance(anos,list) or not anos
            or not all(isinstance(a,str) and a.isascii() and a.isdigit() and len(a)==4 for a in anos)
            or len(anos)!=len(set(anos))):
        raise ValueError("PAM: lista de anos inválida ou duplicada")
    if not isinstance(d["linhas"],dict) or not isinstance(d["total"],dict):
        raise ValueError("PAM: estrutura de municípios inválida")
    if not d["linhas"] or set(d["linhas"]) != set(d["total"]):
        raise ValueError("PAM: municípios divergentes entre linhas e total")
    itens={}
    def serie(m,c,k,s):
        if not isinstance(s,list) or len(s)!=len(anos):
            raise ValueError(f"PAM: tamanho da série incompatível: {m}, {c}, {k}")
        for ano,v in zip(anos,s):
            if v is not None and not numero(v):
                raise ValueError(f"PAM: valor não numérico: {m}, {c}, {k}, {ano}")
            itens[m,c,k,ano]=v
    for m,t in d["total"].items():
        serie(m,"Total","v",t)
    for m,culturas in d["linhas"].items():
        if not isinstance(culturas,dict):
            raise ValueError(f"PAM: culturas devem ser um objeto: {m}")
        for c,campos in culturas.items():
            if c=="Total" or not isinstance(campos,dict) or set(campos)!=CAMPOS:
                raise ValueError(f"PAM: estrutura de campos inválida: {m}, {c}")
            for k,s in campos.items():
                serie(m,c,k,s)
    ipca=d["ipca"]
    if (not isinstance(ipca,list) or len(ipca)!=len(anos)
            or not all(numero(v) and v>=1 for v in ipca)):
        raise ValueError("PAM: fatores IPCA inválidos para comparação")
    return itens,dict(zip(anos,ipca))


def comparar(anterior,novo):
    a,ia=mapa(anterior)
    b,ib=mapa(novo)
    anos_ant=set(ia)
    ultimo=max(anos_ant)
    mudancas=[]
    # O coletor omite séries sem valor. A entrada/saída de uma cultura
    # inteira com histórico explicitamente zerado não revisa um valor
    # publicado. Não confundir com município/ano removido, ou nulo.
    historico_zerado={}
    if anos_ant <= set(ib):
        for m in anterior["linhas"].keys() & novo["linhas"].keys():
            ca,cb=anterior["linhas"][m],novo["linhas"][m]
            for c in ca.keys() ^ cb.keys():
                entrou=c in cb
                fonte=b if entrou else a
                if all(numero(v) and v==0 for y in anos_ant for k in CAMPOS
                       for v in (fonte.get((m,c,k,y),AUSENTE),)):
                    historico_zerado[m,c]=("cultura nova, histórico zerado" if entrou
                                            else "cultura retirada, histórico zerado")
    for m,c,k,ano in sorted(a.keys()|b.keys()):
        antigo=a.get((m,c,k,ano),AUSENTE)
        atual=b.get((m,c,k,ano),AUSENTE)
        if antigo==atual:
            continue
        if ano not in anos_ant and ano>ultimo:
            nivel="INFO"
            motivo="ano novo"
        elif ano in anos_ant and (m,c) in historico_zerado:
            nivel="INFO"
            motivo=historico_zerado[m,c]
        else:
            nivel="ERRO" if c in ESSENCIAIS else "ALERTA"
            if ano not in ib:
                motivo="ano publicado removido"
            elif m not in anterior["linhas"]:
                motivo="município entrou"
            elif m not in novo["linhas"]:
                motivo="município saiu"
            elif antigo is AUSENTE:
                motivo="cultura ou campo entrou"
            elif atual is AUSENTE:
                motivo="cultura ou campo saiu"
            elif antigo is None:
                motivo="nulo virou valor"
            elif atual is None:
                motivo="valor virou nulo"
            else:
                motivo="revisão de valor publicado"
        mudancas.append(Mudanca(nivel,m,c,k,ano,antigo,atual,motivo))
    # A razão F(a)/F(a+1) é independente da base de deflação. Compara-se
    # apenas pares consecutivos preexistentes, não o nível dos fatores.
    for ano in sorted(ia):
        seguinte=str(int(ano)+1)
        if seguinte not in ia:
            continue
        antigo=ia[ano]/ia[seguinte]
        if ano not in ib or seguinte not in ib:
            mudancas.append(Mudanca("ERRO","RS","IPCA","razão anual",ano+"–"+seguinte,
                                    antigo,AUSENTE,"par IPCA histórico removido"))
            continue
        atual=ib[ano]/ib[seguinte]
        if not math.isclose(antigo,atual,rel_tol=TOL_IPCA,abs_tol=0):
            mudancas.append(Mudanca("ERRO","RS","IPCA","razão anual",ano+"–"+seguinte,
                                    antigo,atual,"razão IPCA histórica alterada"))
    return mudancas


def _registro(itens,m,c,k,ano):
    v=itens.get((m,c,k,ano),AUSENTE)
    if (v is AUSENTE and c=="Arroz" and m in SEM_SERIE_ARROZ
            and (m,"Total","v",ano) in itens):
        return 0  # As duas omissões de arroz já declaradas na integridade.
    return v


def _soma_registros(itens,grupo,c,k,ano):
    valores=[_registro(itens,m,c,k,ano) for m in grupo]
    conhecidos=[v for v in valores if numero(v)]
    cobertura=f"{len(conhecidos)}/{len(grupo)} números, {sum(v is None for v in valores)} nulos, {sum(v is AUSENTE for v in valores)} ausentes"
    return (sum(conhecidos) if conhecidos else None),len(conhecidos)==len(grupo),cobertura


def _indicador(itens,grupo,c,ano,campo):
    # A produtividade e o preço relativo no tempo usam razão das somas,
    # somente quando ambos os campos têm cobertura completa.
    q,q_ok,_=_soma_registros(itens,grupo,c,"q",ano)
    denominador,ok,_=_soma_registros(itens,grupo,c,"ha" if campo=="produtividade (kg/ha plantado)" else "q",ano)
    if campo=="produtividade (kg/ha plantado)":
        numerador,n_ok=q,q_ok
    else:
        numerador,n_ok,_=_soma_registros(itens,grupo,c,"v",ano)
    return 1000*numerador/denominador if n_ok and ok and denominador>0 else None


def relatorio_ano_novo(anterior,novo):
    """Alertas e somas por recorte. Nunca cria uma divergência bloqueante."""
    a,ia=mapa(anterior)
    b,ib=mapa(novo)
    relatorio=[]
    ultimo=max(ia)
    for ano in sorted(y for y in ib if y>ultimo):
        passado=str(int(ano)-1)
        # Se há revisão simultânea de um ano já publicado, comparar o novo
        # ano com a versão publicada; a revisão é tratada separadamente.
        origem=a if passado in ia else b
        for m in sorted(TODOS):
            for c in ("Arroz","Soja"):
                h0=_registro(origem,m,c,"ha",passado)
                h1=_registro(b,m,c,"ha",ano)
                par=passado+"–"+ano
                if numero(h0) and numero(h1) and h0>=500 and (h1>2*h0 or h1<h0/2):
                    relatorio.append(Mudanca("ALERTA",m,c,"ha",par,h0,h1,
                                            "área plantada mais que dobrou ou caiu a menos da metade (ano anterior >= 500 ha)"))
                antes=[origem.get((m,c,k,passado),AUSENTE) for k in ("ha","col","q")]
                depois=[b.get((m,c,k,ano),AUSENTE) for k in ("ha","col","q")]
                if all(numero(v) for v in antes+depois) and antes==depois:
                    relatorio.append(Mudanca("ALERTA",m,c,"ha/col/q",par,
                                            "/".join(map(str,antes)),"/".join(map(str,depois)),
                                            "área plantada, colhida e quantidade iguais ao ano anterior"))
        for nome,grupo in RECORTES:
            # Inclui as culturas registradas em qualquer um dos dois anos,
            # inclusive azeitona; unidades físicas não são somadas entre culturas.
            culturas={c for itens,ano_item in ((origem,passado),(b,ano))
                      for (m,c,k,y) in itens if y==ano_item and m in grupo}
            for c in sorted(culturas):
                for k in ("v",) if c=="Total" else ("ha","col","q","v"):
                    antigo,_,ca=_soma_registros(origem,grupo,c,k,passado)
                    atual,_,cb=_soma_registros(b,grupo,c,k,ano)
                    relatorio.append(Mudanca("INFO",nome,c,k,passado+"–"+ano,antigo,atual,
                                            f"resumo: soma dos registros; anterior: {ca}; novo: {cb}"))
            for c in ("Arroz","Soja"):
                for campo in ("produtividade (kg/ha plantado)","preço implícito (R$/t nominal)"):
                    antigo=_indicador(origem,grupo,c,passado,campo)
                    atual=_indicador(b,grupo,c,ano,campo)
                    relatorio.append(Mudanca("ALERTA",nome,c,campo,passado+"–"+ano,antigo,atual,
                                            "variação anual (sem limite de bloqueio)"))
    return relatorio


def carregar_base(ref):
    # Bytes originais, sem normalizar finais de linha antes do SHA-256.
    # --end-of-options impede que a referência seja interpretada como opção.
    r=subprocess.run(["git","show","--no-textconv","--end-of-options",f"{ref}:{ARQUIVO}"],
                     cwd=RAIZ,capture_output=True)
    if r.returncode:
        raise ValueError(f"PAM: versão anterior indisponível em {ref}; revisão obrigatória")
    return r.stdout


def sha256(conteudo):
    return hashlib.sha256(conteudo).hexdigest() if conteudo is not None else "indisponível"


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",metavar="REF",help="referência Git anterior (padrão HEAD)")
    parser.add_argument("--detalhe",action="store_true",help="inclui todas as células do ano novo, além do resumo")
    parser.add_argument("arquivos",nargs="*",metavar="JSON")
    args=parser.parse_args(argv)
    if len(args.arquivos) not in (0,2):
        parser.error("informe os dois arquivos ou nenhum")
    if args.arquivos and args.base is not None:
        parser.error("--base não pode ser combinado com dois arquivos")
    ref=args.base if args.base is not None else "HEAD"
    print("Referência anterior: "+(args.arquivos[0] if args.arquivos else ref))
    print("Arquivo novo: "+(args.arquivos[1] if args.arquivos else ARQUIVO))
    anterior_bytes=novo_bytes=None
    try:
        if args.arquivos:
            try:
                anterior_bytes=Path(args.arquivos[0]).read_bytes()
            except FileNotFoundError as e:
                try:
                    novo_bytes=Path(args.arquivos[1]).read_bytes()
                except OSError:
                    pass
                raise ValueError("PAM: versão anterior indisponível; revisão obrigatória") from e
            novo_bytes=Path(args.arquivos[1]).read_bytes()
        else:
            novo_bytes=(RAIZ/ARQUIVO).read_bytes()
            anterior_bytes=carregar_base(ref)
    except (OSError,ValueError) as e:
        print(f"ERRO: {e}",file=sys.stderr)
        return 2
    finally:
        print("SHA-256 anterior: "+sha256(anterior_bytes))
        print("SHA-256 novo: "+sha256(novo_bytes))
    try:
        anterior,novo=json.loads(anterior_bytes),json.loads(novo_bytes)
        mudancas=comparar(anterior,novo)
        relatorio=relatorio_ano_novo(anterior,novo)
        if not args.detalhe:
            mudancas=[m for m in mudancas if m.motivo!="ano novo"]
        mudancas+=relatorio
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(f"ERRO: {e}",file=sys.stderr)
        return 2
    if anterior_bytes==novo_bytes:
        print("arquivos idênticos: nenhuma revisão a avaliar")
    print("Nível\tMunicípio\tCultura\tCampo\tAno\tAntigo\tNovo\tVariação\tMotivo")
    for m in mudancas:
        print(m.linha())
    erros=sum(m.nivel=="ERRO" for m in mudancas)
    alertas=sum(m.nivel=="ALERTA" for m in mudancas)
    infos=sum(m.nivel=="INFO" for m in mudancas)
    print(f"PAM: {erros} divergências bloqueantes, {alertas} alertas, {infos} informações.")
    if erros:
        print("Revisão obrigatória: Eduardo precisa decidir; divergência não comprova erro na fonte.")
    return 1 if erros else 0


if __name__=="__main__":
    sys.exit(main())
