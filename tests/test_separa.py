"""Ensaia a automacao inteira num repositorio temporario: coleta com volta atras, separacao e pedidos. Sem rede; os coletores e o gh sao simulados."""
import json,os,shutil,subprocess,sys,tempfile,unittest,unittest.mock
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D="site/data"
# gh de mentira: guarda os pedidos num JSON e responde como a API de pedidos
GH='''#!/usr/bin/env python3
import json,os,re,sys
p=os.environ["GH_ESTADO"]; L=json.load(open(p)) if os.path.exists(p) else []; a=sys.argv[1:]; v=lambda k:a[a.index(k)+1]
if a[0]=="api":
    q=int(re.search("[?&]page=([0-9]+)",a[-1])[1]); print(json.dumps(L[100*(q-1):100*q])); sys.exit()
if a[1]=="create":
    if os.environ.get("GH_FALHA"): sys.exit("falhou" if os.environ["GH_FALHA"]=="1" else 0)     # 2 = diz que abriu, mas nao abriu
    L.append(dict(number=len(L)+1,user=dict(login="github-actions[bot]",id=41898282),head=dict(ref=v("--head"),repo=dict(full_name="d/r")),base=dict(ref="main"),state="open",merged_at=None,title=v("--title"),draft="--draft" in a,body=open(v("--body-file")).read()))
else:
    x=next(q for q in L if str(q["number"])==a[2])
    if a[1]=="edit": x["title"]=v("--title")
    if a[1]=="close": x["state"]="closed"
json.dump(L,open(p,"w"))
'''
class TestAutomacao(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.t=t.name; self.p=os.path.join(self.t,"p"); b=os.path.join(self.t,"bin"); os.makedirs(b); shutil.copytree(RAIZ,self.p,ignore=shutil.ignore_patterns(".git","raw","saida","__pycache__"))
        with open(os.path.join(b,"gh"),"w") as f: f.write(GH)
        os.chmod(os.path.join(b,"gh"),0o755); self.env={**os.environ,"PATH":b+":"+os.environ["PATH"],"GH_ESTADO":os.path.join(self.t,"prs.json"),"PYTHONDONTWRITEBYTECODE":"1","GITHUB_REPOSITORY":"d/r"}
        for n in("ibge","economia","oliva","seguro","credito","fontes"): self.coletor(n)
        o=os.path.join(self.t,"o.git"); self.r(f"git init -q -b main && git config user.name t && git config user.email t@example.invalid && git add -A && git commit -qm base && git init -q --bare -b main {o} && git remote add origin {o} && git push -q origin main"); self.base=self.r("git rev-parse HEAD").strip()
    def r(self,c,ok=True):
        x=subprocess.run(c,shell=True,cwd=self.p,env=self.env,capture_output=True,text=True)
        if ok: self.assertEqual(x.returncode,0,c+x.stdout+x.stderr)
        return x.stdout if ok else x
    def coletor(self,n,cod=""):
        """Coletor de mentira. O codigo fica fora do repositorio, para cada ensaio poder mudar sem sujar a main."""
        c=os.path.join(self.t,n+".py"); cab="import json,sys,os,time\nD='site/data/'\ndef le(f): return json.load(open(D+f,encoding='utf-8'))\ndef poe(f,o): json.dump(o,open(D+f,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))\n"
        with open(c,"w") as f: f.write(cab+cod)
        with open(os.path.join(self.p,"coleta",f"agro_{n}.py"),"w") as f: f.write(f"exec(open({c!r}).read())\n")
    ANO="""
l,p=le('lavouras.json'),le('pecuaria.json'); a=str(int(l['anos'][-1])+1); l['anos'].append(a); p['anos'].append(a); l['ipca']=[round(x*1.04,6) for x in l['ipca']]+[1]
for m in l['linhas']:
    l['total'][m].append(l['total'][m][-1])
    for c in [*l['linhas'][m].values(),p['linhas'][m]]:
        for v in c.values(): v.append(v[-1])
"""
    GRAVA="poe('lavouras.json',l); poe('pecuaria.json',p)\n"
    FICHA="f=le('fontes.json'); f['coleta']='01/01/2099'\nfor k in('pam','ppm','animal','silv'): f['fontes'][k].update(dado='2026',atualizado='01/01/2099')\nf['fontes']['ipca']['atualizado']='01/01/2099'\npoe('fontes.json',f)\n"
    ROT="e=le('{0}.json'); e['ensaio']={1}; poe('{0}.json',e)\n"
    def rotina(self,v=1):
        for n in("economia","seguro","credito"): self.coletor(n,self.ROT.format(n,v))
    def coleta(self):
        self.r("git switch -q main && git fetch -q origin && git reset -q --hard origin/main"); self.r(sys.executable+" automacao/coleta.py"); x=self.r(sys.executable+" automacao/separa.py",False)
        with open(os.path.join(self.p,"saida/pedidos.json")) as f: o=json.load(f)
        with open(os.path.join(self.p,"saida/estado.json")) as f: return x.returncode,o,json.load(f)
    def propoe(self,ok=True): return self.r(sys.executable+" automacao/abre_pedido.py",ok)
    def prs(self,e=None):
        if not os.path.exists(self.env["GH_ESTADO"]): return []
        with open(self.env["GH_ESTADO"]) as f: return [p for p in json.load(f) if e in(None,p["state"])]
    def poe_pr(self,n,**k):
        L=self.prs(); next(p for p in L if p["number"]==n).update(k)
        with open(self.env["GH_ESTADO"],"w") as f: json.dump(L,f)
    def arqs(self,n): return sorted(os.listdir(os.path.join(self.p,"saida",n,D)))
    def integra(self,p):
        self.r("git switch -q main && git fetch -q origin && git reset -q --hard origin/main && git merge -q --no-ff -m m origin/"+p["head"]["ref"]+" && git push -q origin main"); self.poe_pr(p["number"],state="closed",merged_at="x")
    def le(self,f):
        with open(os.path.join(self.p,D,f),encoding="utf-8") as a: return json.load(a)
    def main_remota(self): return self.r("git ls-remote origin refs/heads/main").split()[0]
    ROTINA=["credito.json","economia.json","seguro.json"]

    def test_nada_novo(self): c,o,e=self.coleta(); self.assertEqual((c,o["rotina"],o["pam"],set(e.values())),(0,"","",{"ok"})); self.propoe(); self.assertEqual(self.prs(),[])
    def test_data_de_consulta_nao_e_novidade(self):
        self.coletor("credito","e=le('credito.json'); e['consulta']='01/01/2099'; poe('credito.json',e)"); self.coletor("fontes","f=le('fontes.json'); f['coleta']='01/01/2099'; f['fontes']['sicor']['atualizado']='x 01/01/2099'; poe('fontes.json',f)"); self.assertEqual(self.coleta()[1]["rotina"],"")
    def test_ano_novo_nao_segura_a_rotina(self):
        self.coletor("ibge",self.ANO+self.GRAVA); self.coletor("fontes",self.FICHA); self.rotina(); c,o,_=self.coleta(); self.assertEqual((c,o["pam_situacao"]),(0,"sem-revisao")); self.assertEqual(self.arqs("rotina"),self.ROTINA); self.assertEqual(self.arqs("pam"),["fontes.json","lavouras.json","pecuaria.json"])
        self.propoe(); self.assertEqual(self.main_remota(),self.base); self.assertEqual(sorted(p["head"]["ref"][:9] for p in self.prs("open")),["dados/pam","dados/rot"])
    def test_revisao_do_ibge_exige_decisao(self):
        self.coletor("ibge","l=le('lavouras.json'); l['linhas']['Bagé']['Soja']['q'][7]+=1; poe('lavouras.json',l)"); self.rotina(); c,o,_=self.coleta(); self.assertEqual((c,o["pam_situacao"],self.arqs("rotina")),(0,"revisao",self.ROTINA)); self.propoe(); b=next(p["body"] for p in self.prs() if "/pam" in p["head"]["ref"]); self.assertIn("Exige decisão",b); self.assertIn("ERRO\tBagé\tSoja\tq\t2012",b)
    def test_pam_com_erro_vira_rascunho_e_a_rotina_segue(self):
        self.coletor("ibge",self.ANO+"l['linhas']['Bagé']['Soja']['q'][-1]=None\n"+self.GRAVA); self.coletor("fontes",self.FICHA); self.rotina(); c,o,_=self.coleta(); self.assertEqual((c,o["pam_situacao"],self.arqs("rotina")),(0,"erro",self.ROTINA)); self.propoe(); self.assertEqual({p["draft"] for p in self.prs() if "/pam" in p["head"]["ref"]},{True})
    def falha_ibge(self,cod):
        self.coletor("ibge",cod); self.coletor("fontes",self.FICHA); self.rotina(); c,o,e=self.coleta(); self.assertEqual((c,e["ibge"],e["economia"],o["pam"],self.arqs("rotina")),(0,"falhou","ok","",self.ROTINA)); self.assertEqual(self.r("git status -s -- site/data/lavouras.json site/data/pecuaria.json"),"")
        self.assertEqual({k:v["atualizado"] for k,v in self.le("fontes.json")["fontes"].items() if v["atualizado"]=="01/01/2099"},{})      # ficha nao avanca sem dado
    def test_ibge_fora_do_ar_com_ficha_nova(self): self.falha_ibge("sys.exit(1)")
    def test_ibge_trunca_o_arquivo(self): self.falha_ibge("open(D+'lavouras.json','w').write('{\"anos\":[')")
    def test_ibge_cai_entre_lavouras_e_pecuaria(self): self.falha_ibge(self.ANO+"poe('lavouras.json',l); sys.exit(1)")
    def test_ibge_apaga_o_arquivo(self): self.falha_ibge("os.remove(D+'pecuaria.json')")
    def test_fichas_fora_do_ar_nada_e_proposto(self):
        self.coletor("ibge",self.ANO+self.GRAVA); self.rotina(); self.coletor("fontes","open(D+'fontes.json','w').write('{'); sys.exit(1)"); c,o,e=self.coleta(); self.assertEqual((c,o["rotina"],o["pam"],set(e.values())),(0,"","",{"sem-ficha"}))
    def test_ficha_do_ipca_fica_com_a_pam_retida(self):
        self.coletor("ibge",self.ANO+self.GRAVA); self.coletor("fontes",self.FICHA); self.rotina(); self.coleta(); self.assertNotIn("fontes.json",self.arqs("rotina"))
    def test_limite_de_tempo(self):
        sys.path.insert(0,os.path.join(RAIZ,"automacao")); import coleta, manifesto
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t,"coleta"))
            with open(os.path.join(t,"coleta","x.py"),"w") as f: f.write("import time;time.sleep(9)")
            with unittest.mock.patch.object(manifesto,"RAIZ",t): self.assertIsNone(coleta.roda("x.py",1))
    def test_fonte_com_dado_impossivel_nao_segura_as_outras(self):
        self.rotina(); self.coletor("economia","e=le('economia.json'); e['va']['Bagé']['agro'][0]=-1; poe('economia.json',e)"); c,o,e=self.coleta(); self.assertEqual((c,e["economia"],e["credito"],self.arqs("rotina")),(0,"reprovada","ok",["credito.json","seguro.json"]))
    def test_objeto_vazio_ou_incompleto_e_recusado(self):
        for cod in("poe('economia.json',{})","e=le('economia.json'); e.pop('va'); poe('economia.json',e)"): self.rotina(); self.coletor("economia",cod); c,o,e=self.coleta(); self.assertEqual((c,e["economia"],self.arqs("rotina")),(0,"falhou",["credito.json","seguro.json"]))
    def test_fichas_vazias_nada_e_proposto_mas_termina(self): self.rotina(); self.coletor("fontes","poe('fontes.json',{})"); c,o,e=self.coleta(); self.assertEqual((c,o["rotina"],set(e.values())),(0,"",{"sem-ficha"}))
    def test_uma_ficha_ausente_ou_ruim_segura_so_a_sua_fonte(self):
        for cod in("f['fontes'].pop('psr')","f['fontes']['psr']['atualizado']=' '","f['fontes']['psr']['url']='http://x'","f['fontes']['psr']=None"): self.rotina(); self.coletor("fontes","f=le('fontes.json'); "+cod+"; poe('fontes.json',f); sys.exit(3)"); c,o,e=self.coleta(); self.assertEqual((c,e["seguro"],e["credito"],self.arqs("rotina")),(0,"sem-ficha","ok",["credito.json","economia.json"]))
    def test_artefato_adulterado_nao_vira_pedido(self):
        def muda(f,g):
            with open(os.path.join(self.p,"saida/rotina",f),encoding="utf-8") as a: o=json.load(a)
            g(o)
            with open(os.path.join(self.p,"saida/rotina",f),"w",encoding="utf-8") as a: json.dump(o,a)
        self.rotina()
        for n in range(4):
            _,o,_=self.coleta(); r="registros/rotina-"+o["rotina"][:16]+".json"
            if n==0: muda(D+"/economia.json",lambda x:x.update(ensaio=999))
            if n==1: muda(r,lambda x:x.update(situacao="qualquer"))
            if n==2: muda(r,lambda x:x["arquivos"].update({"economia.json":"0"*64}))
            if n==3: shutil.copy(os.path.join(self.p,"site/agro.js"),os.path.join(self.p,"saida/rotina/site/agro.js"))
            self.assertEqual(self.propoe(False).returncode,1); self.assertEqual(self.prs(),[]); self.assertEqual(self.r("git ls-remote origin 'refs/heads/dados/*'"),"")
    def test_situacao_da_pam_e_recalculada(self):
        self.coletor("ibge","l=le('lavouras.json'); l['linhas']['Bagé']['Soja']['q'][7]+=1; poe('lavouras.json',l)"); _,o,_=self.coleta(); p=os.path.join(self.p,"saida/pam/registros"); sys.path.insert(0,os.path.join(RAIZ,"automacao")); import manifesto as M
        with open(os.path.join(p,f"pam-{o['pam'][:16]}.json"),encoding="utf-8") as a: m=json.load(a)
        with open(os.path.join(p,f"pam-{o['pam'][:16]}.tsv"),encoding="utf-8") as a: rel=a.read()
        shutil.rmtree(p); m["situacao"]="sem-revisao"; M.escreve(os.path.join(self.p,"saida/pam"),m,rel); o["pam"]=M.identidade(m)
        with open(os.path.join(self.p,"saida/pedidos.json"),"w") as a: json.dump(o,a)
        x=self.propoe(False); self.assertEqual(x.returncode,1); self.assertIn("difere da recalculada",x.stdout); self.assertEqual(self.prs(),[])
    def test_branch_enviada_sem_pedido_e_retomada(self):
        self.rotina(); self.coleta(); self.env["GH_FALHA"]="1"; self.assertEqual(self.propoe(False).returncode,1); a=self.r("git ls-remote origin 'refs/heads/dados/*'"); self.assertTrue(a); self.assertEqual(self.prs(),[]); del self.env["GH_FALHA"]
        self.coleta(); self.assertIn("retomando",self.propoe()); self.assertEqual((len(self.prs("open")),self.r("git ls-remote origin 'refs/heads/dados/*'")),(1,a))
    def test_branch_orfa_com_outro_conteudo_e_recusada(self):
        self.rotina(); _,o,_=self.coleta(); self.r(f"git push -q origin HEAD:refs/heads/dados/rotina-{o['rotina'][:16]}"); x=self.propoe(False); self.assertEqual(x.returncode,1); self.assertIn("outro conteudo",x.stdout); self.assertEqual(self.prs(),[])
    def test_falha_ao_abrir_mantem_o_pedido_anterior(self):
        self.rotina(1); self.coleta(); self.propoe(); self.rotina(2); self.coleta(); 
        for x in "12": self.env["GH_FALHA"]=x; self.assertEqual(self.propoe(False).returncode,1); self.assertEqual([(p["number"],p["state"],p["title"][:5]) for p in self.prs()],[(1,"open","Dados")])
    def test_pedido_de_terceiro_nunca_e_tocado(self):
        b=dict(state="open",merged_at=None,title="x",base=dict(ref="main")); robo=dict(login="github-actions[bot]",id=41898282); h=lambda r,n="d/r":dict(ref=r,repo=dict(full_name=n)); ok="dados/rotina-"+"a"*16
        L=[dict(b,number=1,user=dict(login="outro",id=7),head=h(ok)),dict(b,number=2,user=robo,head=h("dados/rotina-estrangeiro")),dict(b,number=3,user=robo,head=h(ok,"x/fork")),dict(b,number=4,user=dict(login="github-actions[bot]",id=1),head=h(ok)),dict(b,number=5,user=robo,head=h(ok),base=dict(ref="outra"))]
        with open(self.env["GH_ESTADO"],"w") as f: json.dump(L,f)
        self.rotina(); self.coleta(); self.propoe(); self.assertEqual([p["state"] for p in self.prs()],["open"]*6)
    def test_recusa_antiga_e_vista_alem_de_uma_pagina(self):
        self.coletor("ibge","l=le('lavouras.json'); l['linhas']['Bagé']['Soja']['q'][7]+=1; poe('lavouras.json',l)"); self.coleta(); self.propoe(); self.poe_pr(1,state="closed"); L=[dict(self.prs()[0],number=n+2,user=dict(login="outro",id=7)) for n in range(650)]+self.prs()
        with open(self.env["GH_ESTADO"],"w") as f: json.dump(L,f)
        self.coleta(); self.assertIn("recusados",self.propoe()); self.assertEqual(self.prs("open"),[])
    def test_pedido_aberto_nunca_muda(self):
        self.rotina(1); self.coleta(); self.propoe(); p=self.prs()[0]; s=self.r("git ls-remote origin "+p["head"]["ref"]); self.assertIn("ja proposto",(self.coleta(),self.propoe())[1]); self.assertEqual(len(self.prs()),1)
        self.rotina(2); self.coleta(); self.propoe(); self.assertEqual(self.r("git ls-remote origin "+p["head"]["ref"]),s); a,b=self.prs(); self.assertEqual((a["state"],a["title"][:14],b["state"]),("closed","[Substituído] ","open")); self.assertNotEqual(a["head"]["ref"],b["head"]["ref"])
    def test_aprovar_a_rotina_antes_refaz_a_pam_sem_conflito(self):
        self.coletor("ibge",self.ANO+self.GRAVA); self.coletor("fontes",self.FICHA+"f['fontes']['comex']['dado']='dez/2099'; poe('fontes.json',f)\n"); self.rotina(); self.coleta(); self.propoe(); pam=next(p for p in self.prs() if "/pam" in p["head"]["ref"]); self.integra(next(p for p in self.prs() if "/rot" in p["head"]["ref"]))
        self.coletor("ibge",self.ANO+self.GRAVA); self.coleta(); self.propoe(); n=[p for p in self.prs("open")]; self.assertEqual(len(n),1); self.assertNotEqual(n[0]["head"]["ref"],pam["head"]["ref"]); self.integra(n[0]); f=self.le("fontes.json")["fontes"]; self.assertEqual((f["comex"]["dado"],f["pam"]["dado"],self.le("lavouras.json")["anos"][-1]),("dez/2099","2026","2026")); self.r(sys.executable+" tests/test_dados.py")
    def test_pam_recusada_nao_volta_mas_dado_novo_sim(self):
        cod="l=le('lavouras.json'); l['linhas']['Bagé']['Soja']['q'][7]+={}; poe('lavouras.json',l)"; self.coletor("ibge",cod.format(1)); self.coleta(); self.propoe(); self.poe_pr(1,state="closed"); self.rotina(); self.coleta(); self.propoe(); self.integra(self.prs("open")[0]); self.coleta(); self.assertIn("recusados",self.propoe()); self.assertEqual(self.prs("open"),[])
        self.coletor("ibge",cod.format(2)); self.coleta(); self.propoe(); self.assertEqual(len(self.prs("open")),1)
    def test_main_que_andou_nada_propoe(self):
        self.rotina(); self.coleta(); self.r("git commit -q --allow-empty -m x && git push -q origin main"); self.assertEqual(self.r(sys.executable+" automacao/abre_pedido.py",False).returncode,1); self.assertEqual(self.prs(),[])
if __name__=="__main__": unittest.main(warnings="ignore")
