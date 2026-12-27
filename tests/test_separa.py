"""Ensaia a automacao inteira num repositorio temporario: separacao, pedidos e branches. Sem rede e sem GitHub (gh e simulado)."""
import copy,json,os,shutil,subprocess,sys,tempfile,unittest
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D="site/data"
class TestSepara(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.p=os.path.join(self.t.name,"p"); self.o=os.path.join(self.t.name,"o.git"); self.log=os.path.join(self.t.name,"gh.log")
        shutil.copytree(RAIZ,self.p,ignore=shutil.ignore_patterns(".git","raw","saida","__pycache__")); b=os.path.join(self.t.name,"bin"); os.makedirs(b)
        with open(os.path.join(b,"gh"),"w") as f: f.write(f'#!/bin/sh\necho "$@" >> {self.log}\ncase "$*" in *"--json state"*) cat {self.log}.estado 2>/dev/null;; *"--json number"*) grep -q OPEN {self.log}.estado 2>/dev/null && echo 7;; esac\nexit 0\n')
        os.chmod(os.path.join(b,"gh"),0o755); self.env={**os.environ,"PATH":b+":"+os.environ["PATH"],"GITHUB_OUTPUT":os.path.join(self.t.name,"out"),"PYTHONDONTWRITEBYTECODE":"1"}
        self.r("git init -q -b main && git config user.name t && git config user.email t@example.invalid && git add -A && git commit -qm base && git init -q --bare "+self.o+" && git remote add origin "+self.o+" && git push -q origin main"); self.base=self.r("git rev-parse HEAD").strip(); self.env["BASE_SHA"]=self.base
    def r(self,c,ok=True):
        x=subprocess.run(c,shell=True,cwd=self.p,env=self.env,capture_output=True,text=True)
        if ok: self.assertEqual(x.returncode,0,c+x.stdout+x.stderr)
        return x.stdout if ok else x
    def le(self,f): return json.load(open(os.path.join(self.p,D,f),encoding="utf-8"))
    def poe(self,f,o): json.dump(o,open(os.path.join(self.p,D,f),"w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
    def separa(self):
        open(self.env["GITHUB_OUTPUT"],"w").close(); x=self.r(sys.executable+" automacao/separa.py",False); return x.returncode,dict(l.strip().split("=",1) for l in open(self.env["GITHUB_OUTPUT"]))
    def rotina(self): e=self.le("economia.json"); e["exp"]["total"]["Bagé"]+=1; self.poe("economia.json",e)
    def ano_novo(self,muda=None):
        l=self.le("lavouras.json"); p=self.le("pecuaria.json"); f=self.le("fontes.json"); a=str(int(l["anos"][-1])+1); l["anos"].append(a); p["anos"].append(a); l["ipca"]=[round(x*1.04,6) for x in l["ipca"]]+[1]
        for m in l["linhas"]:
            l["total"][m].append(l["total"][m][-1])
            for c in [*l["linhas"][m].values(),p["linhas"][m]]:
                for v in c.values(): v.append(v[-1])
        if muda: muda(l)
        for k in("pam","ppm","animal","silv"): f["fontes"][k]["dado"]=a
        f["coleta"]="01/01/2099"; self.poe("lavouras.json",l); self.poe("pecuaria.json",p); self.poe("fontes.json",f)
    def test_nada_novo(self): self.assertEqual(self.separa(),(0,dict(rotina="false",pam="false",pam_id="",pam_situacao="")))
    def test_data_de_consulta_nao_e_novidade(self):
        f=self.le("fontes.json"); f["coleta"]="01/01/2099"; f["fontes"]["sicor"]["atualizado"]="consulta em 01/01/2099"; self.poe("fontes.json",f); c=self.le("credito.json"); c["consulta"]="01/01/2099"; self.poe("credito.json",c)
        self.assertEqual(self.separa()[1]["rotina"],"false")
    def test_so_rotina(self):
        self.rotina(); c,o=self.separa(); self.assertEqual((c,o["rotina"],o["pam"]),(0,"true","false")); self.assertEqual(os.listdir(os.path.join(self.p,"saida/rotina",D)),["economia.json"])
    def test_ano_novo_nao_segura_a_rotina(self):
        self.ano_novo(); self.rotina(); c,o=self.separa(); self.assertEqual((c,o["rotina"],o["pam"],o["pam_situacao"]),(0,"true","true","ano-novo-ou-alerta"))
        self.assertNotIn("lavouras.json",os.listdir(os.path.join(self.p,"saida/rotina",D))); self.assertEqual(sorted(os.listdir(os.path.join(self.p,"saida/pam",D))),["fontes.json","lavouras.json","pecuaria.json"])
        b="dados/pam-"+o["pam_id"]; self.r(f"bash automacao/abre_pedido.sh pam {b} PAM"); self.r("bash automacao/abre_pedido.sh rotina dados/rotina Rotina")
        self.assertEqual(self.r("git ls-remote origin refs/heads/main").split()[0],self.base)
        dif=lambda b:self.r(f"git diff --name-only {self.base} origin/{b}").split(); self.r("git fetch -q origin")
        self.assertEqual(dif("dados/rotina"),[D+"/economia.json"]); self.assertEqual(dif(b),[f"registros/pam-{o['pam_id']}.tsv",D+"/fontes.json",D+"/lavouras.json",D+"/pecuaria.json"])
        n=open(self.log).read().count("pr create"); self.assertEqual(n,2); 
        self.estado("OPEN"); x=self.r(f"bash automacao/abre_pedido.sh pam {b} PAM"); self.assertIn("sobre a main atual",x); self.estado("CLOSED"); x=self.r(f"bash automacao/abre_pedido.sh pam {b} PAM"); self.assertIn("recusado",x); self.assertEqual(open(self.log).read().count("pr create"),2)
    def estado(self,e): open(self.log+".estado","w").write(e+"\n")
    def test_aprovar_a_rotina_antes_nao_trava_a_pam(self):
        def coleta(): self.ano_novo(); f=self.le("fontes.json"); f["fontes"]["ipca"]["dado"]="dez/2099"; self.poe("fontes.json",f)
        coleta(); _,o=self.separa(); b="dados/pam-"+o["pam_id"]; self.r(f"bash automacao/abre_pedido.sh pam {b} PAM"); self.r("bash automacao/abre_pedido.sh rotina dados/rotina Rotina")
        self.r("git switch -q main && git fetch -q origin && git merge -q --no-ff -m rotina origin/dados/rotina && git push -q origin main"); self.assertNotEqual(self.r(f"git merge --no-ff -m pam origin/{b}",False).returncode,0)   # o conflito existe
        self.r("git merge --abort"); self.env["BASE_SHA"]=self.r("git rev-parse HEAD").strip(); coleta(); _,o2=self.separa(); self.assertEqual((o2["pam_id"],o2["rotina"]),(o["pam_id"],"false"))
        self.estado("OPEN"); self.r(f"bash automacao/abre_pedido.sh pam {b} PAM"); self.assertIn("pr edit 7",open(self.log).read()); self.r("git switch -q main && git fetch -q origin"); self.r(f"git merge -q --no-ff -m pam origin/{b}")
        f=self.le("fontes.json")["fontes"]; self.assertEqual((f["ipca"]["dado"],f["pam"]["dado"]),("dez/2099",self.le("lavouras.json")["anos"][-1])); self.r(sys.executable+" tests/test_dados.py")
    def test_revisao_historica_exige_decisao(self):
        l=self.le("lavouras.json"); s=l["linhas"]["Bagé"]["Soja"]["q"]; s[7]+=1; self.poe("lavouras.json",l); c,o=self.separa(); self.assertEqual((c,o["pam"],o["pam_situacao"],o["rotina"]),(0,"true","revisao","false"))
        t=open(os.path.join(self.p,"saida/pam.md"),encoding="utf-8").read(); self.assertIn("Exige decisão",t); self.assertIn("ERRO\tBagé\tSoja\tq\t2012",t)
    def test_pam_errada_vira_erro_e_rotina_segue(self):
        def f(l): l["linhas"]["Bagé"]["Soja"]["q"][-1]=None
        self.ano_novo(f); self.rotina(); c,o=self.separa(); self.assertEqual((c,o["pam_situacao"],o["rotina"]),(0,"erro","true")); self.assertIn("Não aprovar",open(os.path.join(self.p,"saida/pam.md"),encoding="utf-8").read())
    def test_rotina_errada_nao_vira_pedido(self):
        e=self.le("economia.json"); e["va"]["Bagé"]["agro"][0]=-1; self.poe("economia.json",e); c,o=self.separa(); self.assertEqual((c,o["rotina"]),(1,"false"))
    def test_so_grava_em_branch_de_dados(self): self.assertNotEqual(self.r("bash automacao/abre_pedido.sh rotina main x",False).returncode,0)
if __name__=="__main__": unittest.main(warnings="ignore")
