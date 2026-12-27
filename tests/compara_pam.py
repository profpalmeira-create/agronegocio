"""Compara a PAM candidata com a versão publicada anterior, sem gravar dados.

Uso: python tests/compara_pam.py [ANTERIOR.json NOVO.json]
Sem argumentos, lê o JSON de HEAD e o JSON da pasta de trabalho.
Uma divergência bloqueante exige decisão do titular, não prova erro do IBGE.
"""
import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import subprocess
import sys

ARQUIVO = "site/data/lavouras.json"
RAIZ = Path(__file__).resolve().parents[1]
ESSENCIAIS = {"Arroz", "Soja", "Total"}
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
    for m,c,k,ano in sorted(a.keys()|b.keys()):
        antigo=a.get((m,c,k,ano),AUSENTE)
        atual=b.get((m,c,k,ano),AUSENTE)
        if antigo==atual:
            continue
        if ano not in anos_ant and ano>ultimo:
            nivel="INFO"
            motivo="ano novo"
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


def carregar(caminho):
    with open(caminho,encoding="utf-8") as f:
        return json.load(f)


def carregar_head():
    r=subprocess.run(["git","show",f"HEAD:{ARQUIVO}"],cwd=RAIZ,
                     capture_output=True,text=True,encoding="utf-8")
    if r.returncode:
        raise ValueError("PAM: versão anterior indisponível em HEAD; revisão obrigatória")
    return json.loads(r.stdout)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivos",nargs="*",metavar="JSON")
    args=parser.parse_args(argv)
    if len(args.arquivos) not in (0,2):
        parser.error("informe os dois arquivos ou nenhum")
    try:
        if args.arquivos:
            try:
                anterior=carregar(args.arquivos[0])
            except FileNotFoundError as e:
                raise ValueError("PAM: versão anterior indisponível; revisão obrigatória") from e
            novo=carregar(args.arquivos[1])
        else:
            anterior=carregar_head()
            novo=carregar(RAIZ/ARQUIVO)
        mudancas=comparar(anterior,novo)
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(f"ERRO: {e}",file=sys.stderr)
        return 2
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
