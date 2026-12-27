"""Ensaia a barreira de publicacao num repositorio temporario, com a API do GitHub simulada."""
import copy,json,os,subprocess,sys,tempfile,unittest
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"automacao"))
import confere_aprovacao as A, separa
from unittest.mock import patch
class TestAprovacao(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.p=t.name; x=patch.object(A,"RAIZ",t.name); x.start(); self.addCleanup(x.stop); self.g("init","-q","-b","main"); self.g("config","user.name","t"); self.g("config","user.email","t@example.invalid"); self.poe("site/data/a.json",b"1"); self.marco=self.commit()
    def g(self,*a): return subprocess.run(["git",*a],cwd=self.p,check=True,capture_output=True,text=True).stdout.strip()
    def poe(self,f,b):
        p=os.path.join(self.p,f); os.makedirs(os.path.dirname(p),exist_ok=True)
        with open(p,"wb") as a: a.write(b)
    def commit(self): self.g("add","-A"); self.g("commit","-qm","x"); return self.g("rev-parse","HEAD")
    def pedido(self,sit="ok",extra=None,valor=b"2"):
        man,mid=separa.manifesto({"a.json":b"2"},self.g("rev-parse","HEAD"),sit); r="dados/rotina-"+mid; self.g("switch","-qc",r); self.poe("site/data/a.json",valor); self.poe(f"registros/rotina-{mid}.json",json.dumps(man,indent=1).encode())
        if extra: self.poe(extra,b"x")
        h=self.commit(); self.g("switch","-q","main"); self.g("merge","-q","--no-ff","-m","m",r); c=self.g("rev-parse","HEAD")
        self.d={"pulls":[dict(number=9,merged_at="x",merge_commit_sha=c,base=dict(ref="main"),head=dict(sha=h,ref=r),user=dict(login="palmeira-agentes"))],"reviews":[dict(user=dict(login=A.TITULAR),state="APPROVED",commit_id=h)],"check-runs":[dict(id=1,name="integridade",conclusion="success",app=dict(slug="github-actions"))]}; return c,h
    def api(self,c): k=c.rsplit("/",1)[1]; return [dict(check_runs=self.d[k])] if k=="check-runs" else [self.d[k]]
    def recusa(self,c,m):
        with self.assertRaisesRegex(A.Recusa,m): A.confere(c,"r",self.api)
    def test_aprovado(self): c,_=self.pedido(); self.assertEqual(A.confere(c,"r",self.api),9)
    def test_envio_direto(self): c,_=self.pedido(); self.d["pulls"]=[]; self.recusa(c,"sem pedido")
    def test_sem_aprovacao(self): c,_=self.pedido(); self.d["reviews"]=[]; self.recusa(c,"sem aprovacao")
    def test_aprovacao_de_outra_conta(self): c,_=self.pedido(); self.d["reviews"][0]["user"]["login"]="palmeira-agentes"; self.recusa(c,"sem aprovacao")
    def test_comentario_nao_aprova(self): c,_=self.pedido(); self.d["reviews"][0]["state"]="COMMENTED"; self.recusa(c,"sem aprovacao")
    def test_aprovacao_retirada(self): c,_=self.pedido(); self.d["reviews"].append({**self.d["reviews"][0],"state":"CHANGES_REQUESTED"}); self.recusa(c,"sem aprovacao")
    def test_mudou_depois_da_aprovacao(self): c,_=self.pedido(); self.d["reviews"][0]["commit_id"]="0"*40; self.recusa(c,"mudou depois")
    def test_pedido_do_proprio_titular(self): c,_=self.pedido(); self.d["pulls"][0]["user"]["login"]=A.TITULAR; self.recusa(c,"proprio pedido")
    def test_verificacao_ausente_ou_vermelha(self):
        c,_=self.pedido(); k=self.d["check-runs"]
        for x in([],[{**k[0],"conclusion":"failure"}],[{**k[0],"conclusion":None}],[{**k[0],"app":dict(slug="outro")}],[*k,{**k[0],"id":2,"conclusion":"failure"}]): self.d["check-runs"]=x; self.recusa(c,"verificacao integridade")
    def test_conteudo_diferente_do_aprovado(self):
        self.g("switch","-qc","y"); self.poe("z",b"1"); self.commit(); self.g("switch","-q","main"); c,h=self.pedido(); self.g("merge","-q","--no-ff","-m","y","y"); e=self.g("rev-parse","HEAD"); self.d["pulls"][0]["merge_commit_sha"]=e; self.recusa(e,"conteudo da main difere")
    def test_dado_diferente_do_manifesto(self): self.recusa(self.pedido(valor=b"3")[0],"SHA-256 diferente")
    def test_pedido_de_dados_com_codigo(self): self.recusa(self.pedido(extra="site/agro.js")[0],"outros arquivos")
    def test_conjunto_com_erro(self): self.recusa(self.pedido("erro")[0],"erro de integridade")
    def test_main_sem_marco_ou_com_falha_nao_publica(self):
        c,_=self.pedido()
        for m,ok in(("",1),("0"*40,1),(self.marco,0)):
            with patch.dict(os.environ,{"MARCO":m,"GITHUB_REPOSITORY":"r"}),patch.object(A,"api",self.api),patch.object(A.confere,"__defaults__",(self.api,)),patch("builtins.print"): self.assertEqual(A.main(),ok)
        self.poe("site/data/a.json",b"9"); self.commit(); self.d["pulls"]=[]
        with patch.dict(os.environ,{"MARCO":self.marco,"GITHUB_REPOSITORY":"r"}),patch.object(A.confere,"__defaults__",(self.api,)),patch("builtins.print"): self.assertEqual(A.main(),1)
if __name__=="__main__": unittest.main()
