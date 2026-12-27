"""Ensaia a conferencia da decisao do titular num repositorio temporario, com a API do GitHub simulada."""
import json,os,shutil,subprocess,sys,tempfile,unittest
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(RAIZ,"automacao"))
import confere_aprovacao as A, gh, manifesto as M
from unittest.mock import patch
T=dict(login=gh.TITULAR[0],id=gh.TITULAR[1]); AG=dict(login="palmeira-agentes",id=9)
class TestDecisao(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.t=tempfile.TemporaryDirectory(); c.molde=os.path.join(c.t.name,"m"); shutil.copytree(RAIZ,c.molde,ignore=shutil.ignore_patterns(".git","raw","saida","__pycache__","registros")); subprocess.run("git init -q -b main && git config user.name t && git config user.email t@example.invalid && git add -A && git commit -qm base",shell=True,cwd=c.molde,check=True)
    @classmethod
    def tearDownClass(c): c.t.cleanup()
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.p=os.path.join(t.name,"p"); shutil.copytree(self.molde,self.p)
        for x in(patch.object(M,"RAIZ",self.p),patch.dict(os.environ,{"GITHUB_REPOSITORY":"d/r"}),patch("builtins.print")): x.start(); self.addCleanup(x.stop)
        self.marco=M.git("rev-parse","HEAD")
    def poe(self,f,b):
        p=os.path.join(self.p,f); os.makedirs(os.path.dirname(p),exist_ok=True)
        with open(p,"wb") as a: a.write(b)
    def commit(self): M.git("add","-A"); M.git("commit","-qm","x"); return M.git("rev-parse","HEAD")
    def rotina(self,v=1): e=json.loads(M.conteudo("HEAD",M.D+"/economia.json")); e["ensaio"]=v; return {"economia.json":json.dumps(e,ensure_ascii=False).encode()}
    def pam(self): l=json.loads(M.conteudo("HEAD",M.D+"/lavouras.json")); l["linhas"]["Bagé"]["Soja"]["q"][7]+=1; return {"lavouras.json":json.dumps(l,ensure_ascii=False).encode()}
    def ramo(self,arqs=None,tipo="rotina",sit="ok",rel=None,ramo="dados/x",extra=None,motivo=None,real=None,registro=True):
        """Cria a branch do pedido. real: conteudo gravado, quando difere do declarado."""
        self.base=M.git("rev-parse","HEAD"); M.git("switch","-qc",ramo)
        if arqs is not None:
            m=M.monta(tipo,self.base,arqs,sit,rel,motivo); self.i=M.identidade(m)
            for f,b in (real or arqs).items(): self.poe(M.D+"/"+f,b)
            if registro: M.escreve(self.p,m,rel)
        for f,b in (extra or {}).items(): self.poe(f,b)
        return self.commit()
    def une(self,h,ramo="dados/x",corpo=""):
        M.git("switch","-q","main"); M.git("merge","-q","--no-ff","-m","m",ramo); c=M.git("rev-parse","HEAD"); self.resp(h,c,ramo,corpo); return c
    def resp(self,h,c,ramo="dados/x",corpo=""):
        self.d=dict(pulls=[dict(number=9,merged_at="2027-01-01T12:00:00Z",merge_commit_sha=c,base=dict(ref="main"),head=dict(sha=h,ref=ramo,repo=dict(full_name="d/r")),user=dict(AG))],reviews=[dict(id=1,user=dict(T),state="APPROVED",commit_id=h,submitted_at="2027-01-01T11:00:00Z",body=corpo,html_url="u")],
         runs=[dict(id=5,path=A.FLUXO,event="pull_request",head_sha=h,head_repository=dict(full_name="d/r"),run_number=1,run_attempt=1,status="completed",conclusion="success",created_at="2027-01-01T10:00:00Z",updated_at="2027-01-01T10:10:00Z")],jobs=[dict(name="integridade",head_sha=h,conclusion="success",steps=[dict(name=n,conclusion="success") for n in A.PASSOS])])
    def api(self,c,chave=None): return self.d[c.split("?")[0].rsplit("/",1)[1]]
    def recusa(self,c,m):
        with self.assertRaisesRegex(gh.Recusa,m): A.commit(c,self.api)
    def padrao(self): return self.une(self.ramo(self.rotina()))

    def test_pedido_de_dados_aprovado(self): self.assertEqual(A.commit(self.padrao(),self.api),9)
    def test_pedido_de_codigo_aprovado(self): h=self.ramo(extra={"site/x.txt":b"1"},ramo="claude/y"); self.assertEqual(A.commit(self.une(h,"claude/y"),self.api),9)
    # A1: decisao e verificacao certas
    def test_envio_direto(self): c=self.padrao(); self.d["pulls"]=[]; self.recusa(c,"sem pedido")
    def test_decisao_ausente_ou_de_outro(self):
        c=self.padrao(); r=self.d["reviews"][0]
        for x in([],[{**r,"user":AG}],[{**r,"user":{**T,"id":1}}],[{**r,"state":"COMMENTED"}],[r,{**r,"id":2,"state":"CHANGES_REQUESTED"}],[r,{**r,"id":2,"state":"DISMISSED"}],[{**r,"submitted_at":"2027-01-01T13:00:00Z"}]): self.d["reviews"]=x; self.recusa(c,"sem aprovacao")
    def test_mudou_depois_da_aprovacao(self): c=self.padrao(); self.d["reviews"][0]["commit_id"]="0"*40; self.recusa(c,"mudou depois")
    def test_pedido_do_titular_ou_de_fora(self):
        c=self.padrao(); self.d["pulls"][0]["user"]=T; self.recusa(c,"proprio pedido"); self.d["pulls"][0]["user"]=AG; self.d["pulls"][0]["head"]["repo"]=dict(full_name="x/fork"); self.recusa(c,"fora do repositorio")
    def test_verificacao_homonima_ou_errada(self):
        c=self.padrao(); r=self.d["runs"][0]
        for k,v in(("path",".github/workflows/outro.yml"),("event","push"),("head_sha","0"*40),("head_repository",dict(full_name="x/fork")),("created_at","2027-01-01T13:00:00Z")): self.d["runs"]=[{**r,k:v}]; self.recusa(c,"sem execucao")
        for k,v in(("conclusion","failure"),("conclusion",None),("status","in_progress"),("updated_at","2027-01-01T13:00:00Z")): self.d["runs"]=[{**r,k:v}]; self.recusa(c,"nao terminou verde")
        self.d["runs"]=[r,{**r,"id":6,"run_number":2,"conclusion":"failure"}]; self.recusa(c,"nao terminou verde")
    def test_verificacao_que_pulou_passo(self):
        c=self.padrao(); j=self.d["jobs"][0]
        for x in({**j,"name":"outro"},{**j,"conclusion":"failure"},{**j,"head_sha":"0"*40}): self.d["jobs"]=[x]; self.recusa(c,"ausente ou sem sucesso")
        for s in([j["steps"][0]],[j["steps"][0],{**j["steps"][1],"conclusion":"skipped"}]): self.d["jobs"]=[{**j,"steps":s}]; self.recusa(c,"nao executou todos")
    def test_branch_desatualizada(self):
        h=self.ramo(self.rotina()); M.git("switch","-q","main"); self.poe("z",b"1"); self.commit(); self.recusa(self.une(h),"branch estava desatualizada")
    # A2: o manifesto vale para qualquer branch
    def test_dado_sem_manifesto_em_branch_com_outro_nome(self):
        h=self.ramo(self.rotina(),ramo="feature/dados",registro=False); self.recusa(self.une(h,"feature/dados"),"sem manifesto")
        with self.assertRaisesRegex(gh.Recusa,"sem manifesto"): M.pedido(self.base,h)
    def confere(self,m,**k):
        h=k.pop("h",None) or self.ramo(**k)
        with self.assertRaisesRegex(gh.Recusa,m): M.pedido(self.base,h)
    def test_conteudo_diferente_do_manifesto(self): self.confere("SHA-256 diferente",arqs=self.rotina(),real=self.rotina(2))
    def test_situacao_arbitraria(self): self.confere("situacao nao permitida",arqs=self.rotina(),sit="qualquer")
    def test_conjunto_com_erro(self): self.confere("situacao nao permitida",arqs=self.pam(),tipo="pam",sit="erro",rel="x")
    def test_pedido_de_dados_com_codigo(self): self.confere("outros arquivos",arqs=self.rotina(),extra={"site/agro.js":b"x"})
    def test_arquivo_nao_declarado(self): self.confere("diferem dos declarados",arqs=self.rotina(),extra={M.D+"/novo.json":b"{}"})
    def test_pam_disfarcada_de_rotina(self): self.confere("arquivo da PAM",arqs=self.pam())
    def test_registro_a_mais(self): self.confere("nome do registro",arqs=self.rotina(),extra={"registros/y.tsv":b"x"})
    def test_dado_impossivel_e_recalculado(self): e=json.loads(M.conteudo("HEAD",M.D+"/economia.json")); e["va"]["Bagé"]["agro"][0]=-1; self.confere("nao passam nas regras",arqs={"economia.json":json.dumps(e).encode()})
    def test_revisao_declarada_como_normal(self): a=self.pam(); r=M.compara(M.conteudo("HEAD",M.D+"/lavouras.json"),a["lavouras.json"])[1]; self.confere("difere da recalculada",arqs=a,tipo="pam",sit="sem-revisao",rel=r)
    def test_relatorio_trocado(self): self.confere("relatorio difere",arqs=self.pam(),tipo="pam",sit="revisao",rel="nada mudou")
    def test_base_antiga(self):
        h=self.ramo(self.rotina()); M.git("switch","-q","main"); self.poe("z",b"1"); n=self.commit()
        M.git("switch","-q","dados/x"); M.git("merge","-q","-m","m","main")
        with self.assertRaisesRegex(gh.Recusa,"outra versao da main"): M.pedido(n,"HEAD")
    def test_apagar_dado(self):
        self.base=self.marco; os.remove(os.path.join(self.p,M.D,"oliva.json")); self.confere("apaga dado",h=self.commit())
    def test_manual_pode_vir_com_codigo_mas_exige_motivo(self):
        a=self.rotina(); self.assertEqual(M.pedido(self.marco,self.ramo(a,"manual",motivo="Correcao da ficha do IPCA no painel",extra={"site/x.txt":b"1"}))[0]["tipo"],"manual"); M.git("switch","-q","main"); self.confere("sem motivo",arqs=a,tipo="manual",motivo="ok",ramo="b")
    def test_comparador_que_quebra_nao_vira_revisao(self):
        self.assertEqual(M.compara(b"{}",b"{}")[0],"erro"); a=M.conteudo("HEAD",M.D+"/lavouras.json"); self.poe("tests/compara_pam.py",b"raise RuntimeError"); self.assertEqual(M.compara(a,a)[0],"erro")
    # Revisao do IBGE: aprovar nao basta
    def test_revisao_exige_reconhecimento_e_motivo(self):
        a=self.pam(); s,r=M.compara(M.conteudo("HEAD",M.D+"/lavouras.json"),a["lavouras.json"]); self.assertEqual(s,"revisao"); h=self.ramo(a,"pam",s,r); self.assertEqual(M.pedido(self.base,h)[1],self.i); c=self.une(h); f=f"Reconheço a revisão do IBGE no manifesto {self.i}."
        for b,m in(("","nao reconhece"),(None,"nao reconhece"),(f.replace(self.i,"0"*64)+"\nMotivo: revisao oficial do IBGE","nao reconhece"),(f,"nao diz o motivo"),(f+"\nMotivo: ok","nao diz o motivo"),(f+"\nMotivo:\nrevisao oficial do IBGE","nao diz o motivo")): self.d["reviews"][0]["body"]=b; self.recusa(c,m)
        self.d["reviews"][0]["body"]=f+"\r\nMotivo: revisão oficial divulgada pelo IBGE"; self.assertEqual(A.commit(c,self.api),9)
    # comandos
    def roda(self,*a,marco=""):
        with patch.object(sys,"argv",["x",*a]),patch.dict(os.environ,{"MARCO":marco}),patch.object(A,"api",self.api),patch.object(A.commit,"__defaults__",(self.api,)),patch.object(A.do_pedido,"__defaults__",(None,self.api)): return A.main()
    def test_main_exige_marco_e_todos_os_commits(self):
        self.padrao(); self.assertEqual([self.roda("main",marco=m) for m in("","0"*40,self.marco)],[1,1,0]); self.poe("z",b"1"); self.commit(); self.assertEqual(self.roda("main",marco=self.marco),1)
    def test_antes_do_merge(self):
        h=self.ramo(self.rotina()); M.git("update-ref","refs/remotes/origin/main",self.base); self.resp(h,None); self.assertEqual(self.roda("pedido","9"),0); self.d["reviews"]=[]; self.assertEqual(self.roda("pedido","9"),1); self.assertEqual(self.roda("pedido","8"),1)
if __name__=="__main__": unittest.main()
