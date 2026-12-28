"""Regras de protecao do seguro rural, com casos que precisam falhar."""
import copy,json,os,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(R,"coleta"))
import protege as p
def bruto(n):
    """n: apolices de Soja por recorte em um ano; as demais culturas repetem um total grande."""
    G={p.PF:900,p.CA:300,p.FO:500,p.SU:400,p.TR:1200,"RS":9000}; f=lambda q,k=9:[q,q*10,q*100,q*7,q*3,q*5,k]
    return dict(anos=["2025"],recortes={r:{c:dict(serie=[f(n[r] if c=="Soja" else G[r])],causas={"Seca":90,"Geada":9.8,"Raio":.2}) for c in p.CULTURAS} for r in G},municipios={"A":{"Todas":f(9),"Soja":f(9)},"B":{"Todas":f(9),"Soja":f(4)},"C":{"Todas":None,"Soja":None}})
def recusa(s,muda):
    s=copy.deepcopy(s); muda(s)
    try: p.confere(s)
    except AssertionError: return
    raise SystemExit("a conferencia deixou passar dado que deveria recusar")
def testar_protecao():
    N={p.PF:900,p.CA:300,p.FO:500,p.SU:400,p.TR:1200,"RS":9000}; s=p.protege(bruto(N)); p.confere(s); S=lambda s,r:s["recortes"][r]["Soja"]["serie"][0]
    assert S(s,p.CA)==[300,3000,2100,1500] and s["municipios"]["A"]=={"Soja":[9,90,63,45]} and s["municipios"]["B"] is None and s["municipios"]["C"] is None
    assert s["recortes"]["RS"]["Uva"]=={"causas":{"Seca":90.0,"Geada":9.8,p.DEMAIS:.2}}
    for k in(1,4):                                    # poucas apolices: em branco, nunca zero
        x=p.protege(bruto({**N,p.CA:k,p.TR:500+400+k,p.PF:500+k+100})); p.confere(x); assert S(x,p.CA)==p.VAZIA
    z=p.protege(bruto({**N,p.CA:0,p.TR:900,p.PF:600})); p.confere(z); assert S(z,p.CA)==[0,0,0,0]
    x=p.protege(bruto({**N,p.PF:804})); p.confere(x); assert S(x,p.CA)==S(x,p.SU)==p.VAZIA and S(x,p.PF)[0]==804     # 804-300-500 revelaria 4
    b=bruto(N); b["recortes"][p.CA]["Uva"]["serie"][0][6]=2; x=p.protege(b); p.confere(x); assert x["recortes"][p.CA]["Uva"]["causas"] is None
    recusa(s,lambda o:S(o,p.CA).__setitem__(0,3)); recusa(s,lambda o:o["recortes"]["RS"]["Uva"].update(serie=[[1,1,1,1]])); recusa(s,lambda o:o["municipios"].update(A={"Soja":[2,1,1,1]})); recusa(s,lambda o:S(o,p.PF).__setitem__(0,803)); recusa(s,lambda o:o.update(campos=["apolices"]))
    print("protecao do seguro: regras conferidas")
if __name__=="__main__": testar_protecao()
