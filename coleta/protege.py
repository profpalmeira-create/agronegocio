"""Protecao dos totais do seguro rural antes de gravar. O arquivo oficial identifica o segurado; um total com poucas apolices facilitaria o cruzamento.
Regras: (1) so sai o que o painel mostra: serie anual de Todas, Soja e Arroz, com quatro campos, e causas em % por cultura;
(2) numero apoiado em menos de MIN apolices fica em branco (null), nunca zero; (3) se a subtracao entre recortes revelar um grupo menor que MIN,
as celulas que permitem a conta tambem ficam em branco; (4) causa so sai com MIN ou mais apolices indenizadas na cultura."""
MIN=5; CAMPOS=["apolices","ha","premio","indenizacao"]; SERIES=("Todas","Soja","Arroz"); CULTURAS=("Todas","Soja","Arroz","Trigo","Milho","Uva"); POS=(0,1,3,5); DEMAIS="abaixo de 0,5%"      # "Demais causas" ja e um nome da fonte
PF,CA,FO,SU,TR="Pampa e Fronteira","COREDE Campanha","COREDE Fronteira Oeste","COREDE Sul","Os três COREDEs"
VAZIA=[None]*len(CAMPOS)
def pouco(n): return n is not None and 0<n<MIN
def restos(n):
    """Grupos que a subtracao entre recortes revela. n: apolices por recorte; None quando a celula esta em branco."""
    d=lambda a,*b:None if None in(n[a],*(n[x] for x in b)) else n[a]-sum(n[x] for x in b)
    r=[d(PF,CA,FO),d(TR,PF),d(TR,CA,FO),d(TR,CA,SU),d(TR,FO,SU)]
    if r[0] is not None and n[SU] is not None: r.append(n[SU]-r[0])
    return r+[d("RS",TR)]
def percentual(c):
    t=sum(c.values())
    if not t: return {}
    p={k:round(100*v/t,1) for k,v in c.items() if 100*v/t>=.5}; p[DEMAIS]=round(max(0,100-sum(p.values())),1); return p
def protege(d):
    """d: totais brutos, com os sete campos do coletor. Devolve o que pode ser publicado."""
    R={r:{} for r in d["recortes"]}
    for c in SERIES:
        for r in R: R[r][c]=dict(serie=[VAZIA[:] if pouco(x[0]) else [x[i] for i in POS] for x in d["recortes"][r][c]["serie"]])
        for i in range(len(d["anos"])):
            n=lambda:{r:R[r][c]["serie"][i][0] for r in R}
            for alvos in((CA,SU),(FO,),(PF,),(TR,)):
                if not any(map(pouco,restos(n()))): break
                for a in alvos: R[a][c]["serie"][i]=VAZIA[:]
            assert not any(map(pouco,restos(n()))),(c,d["anos"][i],n())
    for r in R:
        for c in CULTURAS:
            q=sum(x[6] for x in d["recortes"][r][c]["serie"]); R[r].setdefault(c,{})["causas"]=None if pouco(q) else percentual(d["recortes"][r][c]["causas"])
    M={m:(lambda t:None if t is None or t[0]<MIN else dict(Soja=[t[i] for i in POS]))(v["Soja"]) for m,v in d["municipios"].items()}
    return dict(d,recortes=R,municipios=M,campos=CAMPOS,minimo=MIN)
def confere(s):
    """Levanta AssertionError se o arquivo publicado furar alguma regra."""
    assert s["minimo"]>=MIN and s["campos"]==CAMPOS,"campos do seguro"
    for r,x in s["recortes"].items():
        assert set(x)==set(CULTURAS),r
        for c,d in x.items():
            assert ("serie" in d)==(c in SERIES),(r,c)
            assert d["causas"] is None or not d["causas"] or abs(sum(d["causas"].values())-100)<=.5,(r,c)      # arredondamento
            for a,v in zip(s["anos"],d.get("serie",[])): assert len(v)==len(CAMPOS) and not pouco(v[0]) and (v[0] is not None or v==VAZIA),f"menos de {MIN} apolices: {r}, {c}, {a}"
    for c in SERIES:
        for i,a in enumerate(s["anos"]): assert not any(map(pouco,restos({r:x[c]["serie"][i][0] for r,x in s["recortes"].items()}))),f"subtracao revela grupo pequeno: {c}, {a}"
    for m,v in s["municipios"].items(): assert v is None or set(v)=={"Soja"} and len(v["Soja"])==len(CAMPOS) and v["Soja"][0]>=MIN,m
