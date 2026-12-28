# Registro de revisões

| Data | Revisor | Item | Painel | Refeito | Fonte | Situação | Decisão |
|---|---|---|---|---|---|---|---|
| 27/12/2026 | Claude | Área e valor da oliva: o IBGE subestima os olivais | 996 ha (IBGE, 2022) | 2.142 ha (cadastro, 2022) | Cadastro Olivícola 2022 | diverge | seção própria com as duas fontes |
| 27/12/2026 | Claude, por outro serviço do IBGE | Arroz e soja no valor das lavouras, 2005 e 2025 | 93% e 90% | 92,9% e 89,9% | IBGE, tabela 5457 | confere | |
| 27/12/2026 | Claude, por outro serviço do IBGE | Produtividade da soja, 2025 | 1.579 kg/ha; RS 2.010 | 1.579; RS 2.010 | IBGE, tabela 5457 | confere | |
| 27/12/2026 | Claude, por outro serviço do IBGE | Oscilação em 15 anos, soja e arroz | 22% e 6% | 21,9% e 6,2%; soja no RS 24,5% | IBGE, tabela 5457 | confere | incluir o RS no painel |
| 27/12/2026 | Claude | Queda da soja segurada, 2020 a 2025 | 454 mil para 8,4 mil ha | RS: 1.874 mil para 81 mil ha, mesmo movimento | SISSER/PSR | confere com o Estado | cobre só o seguro subvencionado |
| 27/12/2026 | Claude | Crédito rural: troca da base de agências (Estban) pela de contratos (Sicor) | 4,8% do crédito do RS (saldo, set/2026) | 14,3% do custeio do RS (safra 2025/26) | Banco Central | bases diferentes: agência e município do contrato | usar a de contratos |
| 27/12/2026 | ChatGPT | Participação de arroz e soja no valor total, recorte de 24 municípios | painel arredonda 93% e 90% | 92,9% (2005) e 89,9% (2025) | [IBGE PAM 5457](https://sidra.ibge.gov.br/tabela/5457), JSON armazenado | confere com o cálculo interno; fonte bruta não verificável nesta rodada | revisão estatística autorizada; integração pendente |
| 27/12/2026 | ChatGPT | Produtividade de soja por área plantada, 2025 | 1.579 kg/ha; RS 2.010 | 1.578,9; RS 2.009,7; abaixo do RS em 14 de 15 anos (2011–2025) | [IBGE PAM 5457](https://sidra.ibge.gov.br/tabela/5457), JSON armazenado | confere com o cálculo interno; fonte bruta não verificável | manter denominação por área plantada |
| 27/12/2026 | ChatGPT | Oscilação residual da tendência, 2011–2025 | 21,9% soja; 6,2% arroz | 21,9% soja; 6,2% arroz; RS 24,5% e 5,0% | [IBGE PAM 5457](https://sidra.ibge.gov.br/tabela/5457), JSON armazenado | confere com o cálculo interno; fonte bruta não verificável | explicitar método e limites em PR posterior |
| 27/12/2026 | ChatGPT | Integridade dos dados PAM | 2.800 células nulas no JSON de lavouras; nenhuma nos campos de arroz e soja do recorte principal | 13 novos testes sintéticos e teste existente dos 42 municípios passaram | JSON armazenado; [IBGE PAM 5457](https://sidra.ibge.gov.br/tabela/5457) | risco de ausência virar zero; nova barreira para indicadores essenciais | PR em rascunho; sem publicação |
| 27/12/2026 | Claude e ChatGPT | Ajustes 1 a 4 do parecer do PR nº 1 | Base PAM 2005–2025, 42 municípios e RS | 47 testes sintéticos e teste completo passaram; maior divergência do fechamento estadual: 0,1006% (2025) | [Parecer Claude](https://github.com/profpalmeira-create/agronegocio/pull/1#pullrequestreview-6523559464), JSON armazenado | confere com as regras propostas; sem validação independente da fonte | revisão em rascunho, integração pendente |
| 27/12/2026 | ChatGPT ou terceiro independente | Extração independente dos dados brutos do IBGE (5457) | JSON armazenado | não realizada por terceiro | [IBGE PAM 5457](https://sidra.ibge.gov.br/tabela/5457) | pendente | conferir antes de certificar a fonte |
| 27/12/2026 | ChatGPT | Comparação entre versões da PAM, preços relativos e trajetória IPCA | 42 municípios e RS, 2005–2025 | 83 testes sintéticos aprovados (58 integridade, 25 comparação); três alertas de preço, nenhum bloqueio; versões idênticas: zero mudanças | [IBGE PAM 5457](https://sidra.ibge.gov.br/tabela/5457), JSON da main 5955a81 | confere com regras de triagem; extração independente continua pendente | PR nº 2 em rascunho; integração pendente |
| 27/12/2026 | Claude e ChatGPT | Ajustes do parecer do PR nº 2: referência explícita, volume mínimo e testes de regressão | main 5955a81 e dados do PR 7f1844a | 92 testes aprovados (61 integridade e 31 comparação); três alertas de preço, nenhum bloqueio; HEAD e origin/main idênticos ao candidato | [Parecer Claude](https://github.com/profpalmeira-create/agronegocio/pull/2#pullrequestreview-6523765955), JSON armazenado | confere com as regras de triagem; extração independente pendente | revisão em rascunho, integração pendente |
| 27/12/2026 | ChatGPT | Etapa 3: alertas de ano novo e azeitona essencial na comparação histórica | main c2f8a02, 42 municípios e RS | 108 testes (66 integridade e 42 comparação), três alertas conhecidos, nenhum dado bloqueado | [IBGE PAM 5457](https://sidra.ibge.gov.br/tabela/5457), JSON armazenado | regras verificadas localmente; extração independente pendente | PR nº 3 em rascunho |
| 27/12/2026 | Claude e ChatGPT | Ajuste impeditivo do PR nº 3: entrada/saída de série com histórico zerado e sete lacunas | PR 02e9fda, PAM 2005–2025 | 121 testes (67 integridade e 54 comparação), três alertas conhecidos e nenhum bloqueio nos dados atuais | [Parecer Claude](https://github.com/profpalmeira-create/agronegocio/pull/3#pullrequestreview-6524033944) | validação local; extração independente pendente | rascunho aguardando nova revisão |

## Revisão de integridade estatística: etapa 1

- Base conferida: `4d1007246dd40d81e66a1f409cf9d5e66e6abd3b`. Os sete JSONs são idênticos aos usados nos testes locais.
- `tests/test_dados.py` passa a executar a validação de PAM e 13 testes de falhas simuladas. Zero numérico é válido; lacuna em arroz, soja ou total essencial é bloqueada. O recorte é o de 24 municípios definido em `coleta/regiao.py`, comparado ao RS.
- Limite desta etapa: o JSON esparso legado não permite distinguir ausência, sigilo e não aplicabilidade em todos os produtos. Não se altera a coleta, os dados ou o código visual. A fonte bruta não foi consultada; a concordância interna não certifica o IBGE.
- Pendências: conservar códigos de ausência e unidades da fonte na coleta; revalidar cache histórico; revisar agregações de todos os recortes e produtos, inclusive a exclusão de culturas sem valor registrado; definir e testar as fórmulas na interface; revisar denominadores nos demais painéis. A produção permanece desligada até autorização expressa.


## Ajustes após parecer do Claude (PR nº 1)

- As séries essenciais agora cobrem os 42 municípios e o RS, com omissão permitida apenas para a série de arroz de Arroio do Padre e Morro Redondo. Se uma série de arroz dessas localidades existir, seus valores são validados normalmente.
- Limites propostos pelo Claude para triagem da produtividade (kg/ha plantado): soja até 6.000 e arroz até 13.000 por município; nos agregados de 24, 42 e RS, soja entre 300 e 6.000 e arroz entre 3.000 e 13.000. São parâmetros de controle, não norma do IBGE. Não há mínimo municipal. Uma ocorrência real fora da faixa exige investigação da fonte e decisão explícita do titular; não corrigir automaticamente nem flexibilizar o teste.
- Fechamento do total do RS e dos municípios com a tolerância existente. Fatores IPCA numéricos, finitos, >= 1, com último igual a 1. Coerência entre área colhida, quantidade e valor apenas para arroz e soja.
- Os 47 testes sintéticos incluem as sete regras sem teste próprio do parecer, as novas regras, perdas legítimas por município e as exceções declaradas. A execução completa sobre os sete JSONs atuais passou, sem alterar os dados.
- Claude relatou 4.725 células iguais ao extrato bruto que ele próprio coletou. A extração independente por terceiro segue pendente. Os testes não detectam necessariamente troca plausível entre culturas ou repetição do ano anterior. Sigilo ou dado essencial ausente bloqueia a validação; política de retenção apenas da base afetada fica para decisão em PR próprio.
- Sem mudanças em coleta, site, dados, automação ou publicação.


## Etapa 2: comparação histórica e preço implícito

- Base: main `5955a81a48efecf43f5ae3e1f8ffc7d451cd3833`. `python tests/test_dados.py` executa 58 testes de integridade e 25 testes de comparação, além da verificação dos sete JSONs. `python tests/compara_pam.py` lê o JSON anterior com `git show HEAD:site/data/lavouras.json` e o da pasta de trabalho; alternativamente, aceita dois caminhos, anterior e novo. O teste sem argumentos foi feito em repositório temporário cujo HEAD contém a cópia exata do JSON de main, sem coleta externa.
- O relatório identifica município, cultura, campo, ano, valores anterior e novo, variação percentual (n/a quando o valor antigo é zero, nulo ou ausente) e motivo. Revisão histórica de arroz, soja ou total bloqueia; demais culturas alertam; ano novo informa. Ausência do arquivo anterior impede validação. A razão dos fatores IPCA entre anos seguidos é comparada com tolerância relativa de 3 ppm (0,0003%), para acomodar arredondamento a seis casas. Não se compara o nível dos fatores.
- Preço implícito (valor/quantidade, somente quantidade positiva) relativo ao RS no mesmo ano e cultura: soja de 1/3 a 2 e arroz de 0,4 a 2. Abaixo de 0,5, alerta quando dentro da faixa. Os limites são proposta do Claude, calibrados na série, não norma do IBGE. Alertas no JSON atual: Aceguá e Candiota, soja 2022 (0,353082 vez o RS), Pinheiro Machado, soja 2009 (0,430960 vez). Nenhum bloqueio. O preço implícito não é uma cotação de mercado independente.
- IPCA estritamente decrescente até 1. Se houver deflação ou estabilidade na média anual, parar para revisão. A hipótese não é uma lei econômica.
- Proposta de aprovação (não implementada): para cada alteração histórica bloqueante, guardar o relatório integral com hash dos dois arquivos, referência da fonte e data de divulgação/revisão oficial, justificativa e decisão explícita de Eduardo associada a esses hashes, em registro auditável no PR. Depois de revisão independente e autorização, integração manual da versão aprovada como nova referência; sem opção de ignorar, liberação automática ou modificação do dado para passar. Integrar coleta e automatização requer outro PR.
- Limitações: comparação não identifica erro já presente nos dois arquivos, não confirma a causa dos alertas de preço nem a exatidão da fonte; uma alteração em cultura não essencial apenas alerta. Extração independente do IBGE permanece pendente. Nenhum dado, coletor, site ou rotina de automação foi alterado.


## Ajustes do parecer do PR nº 2

- `tests/compara_pam.py --base REF` usa a referência Git indicada; sem opção, HEAD. O relatório explicita a referência, SHA-256 dos dois arquivos originais e se são idênticos. Depois de commitar uma revisão, HEAD pode ser idêntico ao candidato: a comparação relevante para o PR deve usar a main ou o commit anterior apropriado, não HEAD. O teste em Git temporário comprova a detecção da revisão após commit com `--base`.
- Limite municipal de 100 t para bloquear preço implícito fora de escala ou produção positiva sem valor. Abaixo de 100 t, alerta por possível arredondamento; no RS, produção positiva sem valor continua bloqueando independentemente do volume. As faixas são critérios de triagem propostos pelo Claude, não norma do IBGE. Os três alertas atuais permanecem.
- Acrescentados os cinco testes de regressão solicitados: tolerância IPCA, inserção histórica, municípios inconsistentes entre linhas e total, valor não numérico e campos inesperados.
- Execução local: `python tests/test_dados.py` (61 + 31 = 92 testes, dados 2005–2025, exatamente três alertas), `python tests/compara_pam.py` e `python tests/compara_pam.py --base origin/main` (zero divergências, arquivos idênticos). HEAD e origin/main locais contêm o snapshot do JSON de main 5955a81, idêntico ao do PR; SHA-256: bb39befd8e5b5f0f392e5a07b67856e3269492fee3aac7189e22a6b618337a5d. Não houve nova coleta, CI ou extração oficial independente.
- Melhorias futuras do parecer ficam para outro PR, após decisão do titular. Sem alteração de dados, coletores, interface, automação ou publicação.

 
## Etapa 3: conclusão da etapa de testes de integridade da PAM

- Base: main `c2f8a025f33593fff6531b25b4fc8eaf5a9c03ab`. Somente testes e documentação. Exceção municipal de preço fora da faixa e produção positiva sem valor exige simultaneamente q < 100 t e ha < 100 ha; RS bloqueia produção sem valor. O caso sintético de 42.000 ha e 67,2 t com preço fora da faixa ou valor zero bloqueia. Os três alertas de soja já conhecidos permanecem.
- Ano novo: alerta de variação de área municipal de arroz/soja acima do dobro ou abaixo da metade (base >= 500 ha), repetição numérica dos três campos ha/col/q; variação anual de produtividade (kg/ha plantado) e preço implícito nominal (R$/t) sempre exibida para arroz e soja nos 24, 42 e RS, sem bloqueio por variação anual. Compara com o ano anterior publicado quando disponível; se indisponível, a variação fica n/d. Sem limite agronômico mínimo municipal adicional.
- Resumo por cultura, campo e recorte por padrão, com cobertura dos registros; nulos/omissões de outras culturas não são apresentados como zeros. A produtividade e o preço exigem cobertura completa. `--detalhe` inclui as células do ano novo. Estrutura de culturas como lista retorna mensagem clara e saída 2.
- Azeitona essencial apenas na comparação histórica (mudança bloqueia). Ano novo é informação, sem estender regras de preço, produtividade, cultura ausente ou nulos. Sem dados por variedade.
- Simulação reproduzível: `python tests/simula_ano_novo.py`. Candidato 2026 é cópia de 2025 com IPCA rebaseado, sem coleta e sem gravação. Baseline passa (82 repetições ha/col/q). Cada mutação isolada:
  1. Área de soja Bagé ×5: passa integridade; alerta de área municipal +400%; produtividade dos 24 -11,86%.
  2. Quantidade e valor da soja Bagé /1000, total municipal ajustado: passa integridade e comparação histórica; sem alerta específico de área/preço municipal, pois o preço é preservado. Aparece no resumo (q dos 24 -3,40%, v -3,44%) e na variação agregada de produtividade (-3,40%) e preço (-0,04%). O teste de exceção com 42.000 ha e 67,2 t bloqueia quando preço fora da faixa ou valor zero, não se inventa mínimo municipal para detectar esse erro proporcional.
  3. Soja pela metade nos 24 com valor mantido: bloqueio pelo preço em Alegrete (2,068616 vezes RS), produtividade regional -50% e preço +100%.
  4. Todos os valores ×10 (inclusive totais e RS): passa integridade e comparação histórica; sem bloqueio porque preços relativos são preservados. Resumo +900% do valor e variação anual de preço nominal +900%. Não é alerta específico com limite, mas uma variação obrigatoriamente exibida.
- Executados `python tests/test_dados.py` (66 + 42 = 108 testes, dados 2005–2025, três alertas conhecidos, nenhum bloqueio), `python tests/compara_pam.py` e `python tests/compara_pam.py --base origin/main` (arquivos idênticos, zero divergências). HEAD e origin/main locais representam o snapshot do JSON de main c2f8a02, não uma nova coleta nem execução da CI. A simulação mostra limites dos controles; não prova acurácia do IBGE.

### Pendências para as próximas etapas

- Extração independente dos dados brutos do IBGE por terceiro.
- Conta separada para os agentes, distinguindo suas ações da aprovação do titular.
- Proteção da main, condicionada à aprovação explícita de Eduardo.
- Ligação com a automação, incluindo retenção da última versão validada da PAM sem impedir as demais bases, registro de hash e evidências, e proteção contra cache histórico sem revalidação. Nenhuma dessas rotinas foi implementada neste PR.


## Ajustes do parecer do PR nº 3

- Exceção restrita à entrada/saída de uma série inteira em município presente nos dois arquivos, com todos os quatro campos explicitamente zero em todos os anos já publicados. Cada célula histórica é registrada como INFO ("cultura nova, histórico zerado" ou "cultura retirada, histórico zerado"); ano novo permanece INFO. Nulo, valor histórico não zero, revisão de série que continua existente, retirada de município ou de ano publicado não ganham a exceção. Vale para todas as culturas, sem mexer nas regras de integridade agronômica.
- Simulação sobre o JSON armazenado: olival novo em Itaqui em 2026, com histórico 2005–2025 zerado, gera 84 INFO históricas e quatro INFO de ano novo, sem bloqueio; introduzir 1 ha em 2025 nessa série produz 84 divergências bloqueantes. Revisão e retirada de azeitona com histórico não zero em Bagé continuam bloqueando nos testes sintéticos. Entrada/saída com nulo também mantém a classificação anterior.
- Sete lacunas cobertas por testes de regressão: área de 99 ha com volume inferior a 100 t; repetição exige colheita e quantidade além de área; alertas municipais fora dos 24; agregação dos 42 incluindo os 18 adicionais; alerta de área de arroz; exceções de arroz de Arroio do Padre e Morro Redondo no recorte de 42; dois anos novos usando o ano imediatamente anterior.
- Execução local: 121 testes aprovados (67 + 54) em `python tests/test_dados.py`, exatamente três alertas históricos de soja e nenhum bloqueio na base atual. `python tests/compara_pam.py` e `python tests/compara_pam.py --base origin/main`: saída 0, arquivos idênticos, zero divergências, SHA-256 bb39befd8e5b5f0f392e5a07b67856e3269492fee3aac7189e22a6b618337a5d. `python tests/simula_ano_novo.py`: saída 0, mesmos resultados dos quatro cenários documentados acima. Ambiente local reconstruído com os arquivos da main c2f8a02 e do PR 02e9fda; não representa nova coleta, execução remota ou extração independente.
- As cinco sugestões futuras do parecer, **não implementadas** nesta rodada:
  1. Alerta de queda da produtividade municipal abaixo de um décimo do ano anterior, em áreas de pelo menos 500 ha.
  2. Diferenciar informação de alerta nos 12 indicadores anuais, destacando variações fora do intervalo observado (exemplo do Claude, soja nos 24: produtividade -52% a +120%, preço -28% a +75%).
  3. Alerta de IPCA anual fora de faixa a definir (intervalo observado pelo Claude, 2006–2025: 3,2% a 9,3%).
  4. Resumo padrão mais curto, com arroz, soja, azeitona e total; demais culturas em `--detalhe`.
  5. Avaliar alteração do coletor para gravar azeitona mesmo sem valor, distinguindo cultura nova de revisão; depende de PR próprio e aprovação.
- Os intervalos e frequências mencionados no parecer não são limites oficiais do IBGE. O teste histórico do Claude usa a série atual truncada, não versões contemporâneas da divulgação. Extração independente, conta separada dos agentes, proteção da main e ligação com automação continuam pendentes.


## Etapa 4: nota sobre produtos novos e automação com aprovação (proposta)

- Painel: nota e parágrafo no método sobre a mudança na lista de produtos do IBGE em 2025. Nos 24 municípios, a parte de arroz e soja é 89,9%, e seria 90,5% sem canola, morango e pimentão; no RS, 59,3% e 60,2%. O ChatGPT refez a conta direto na API do Sidra: 150 células de 2025, todas iguais ao JSON.
- Auditoria do ChatGPT no commit 8dd2045, cinco impeditivos (I1 a I5). Resposta do Claude:
  1. **I1, aprovação sem garantia técnica:** procede. No código, `automacao/confere_aprovacao.py` só deixa publicar commit aprovado pelo Eduardo naquele SHA, com a verificação `integridade` verde e SHA-256 iguais aos do manifesto. A garantia completa depende de configuração do GitHub, em `automacao/LIGAR.md`. A automação não deve ser ligada antes.
  2. **I2, pedido que muda depois de revisado:** corrigido. Cada pedido é um conjunto fechado, com manifesto (base e SHA-256) no nome da branch. Não há envio forçado; dado novo abre outro pedido e fecha o anterior.
  3. **I3, falha de fonte mal isolada:** corrigido. `automacao/coleta.py` volta dados e fichas ao que está aprovado quando a fonte falha, demora ou grava JSON inválido.
  4. **I4, nota deduzida da falta de dado:** corrigido. A mudança passa a ser registrada à mão, por ano, em `site/agro.js`.
  5. **I5, verificação e revisão histórica:** corrigido no desenho. Erro de integridade é verificação obrigatória; revisão do IBGE é sinal separado, que o Eduardo decide. O token de escrita ficou fora da coleta.
- Ficha do IPCA: passa a informar o período usado nas correções (médias anuais até 2025), e não o último mês divulgado. É a única mudança em `site/data`.
- Segunda auditoria do ChatGPT, no commit 5b30270: I4 resolvido; ajustes A1 a A3 no código e B1 a B3 nas configurações. Resposta do Claude:
  1. **A1, verificação homônima e decisão:** `confere_aprovacao.py` exige a execução mais recente do fluxo `testes.yml`, no evento de pedido, no commit aprovado, verde antes do merge e com os passos obrigatórios executados. O Eduardo é reconhecido por nome e número. Revisão do IBGE exige reconhecimento do manifesto e motivo no texto da aprovação.
  2. **A2, manifesto:** `automacao/manifesto.py` é a regra única. Vale para qualquer pedido que mexa em dados, pelo diff e não pelo nome da branch. Situação e relatório são recalculados antes de abrir o pedido e na verificação obrigatória. Saída 1 do comparador só conta como revisão se ele terminou e contou divergências.
  3. **A3, isolamento e recuperação:** cada fonte é testada sozinha, com suas fichas; ficha que falta segura só a sua fonte. Branch enviada sem pedido é retomada se o conteúdo for idêntico. O robô só toca em pedido dele, e o anterior só fecha depois que o novo existe.
  4. **B1 a B3:** em `automacao/LIGAR.md`, com a ordem para ligar.
- Ensaios: `python tests/test_separa.py`, 27 testes, e `python tests/test_aprovacao.py`, 27 testes, com coletores e GitHub simulados. Não houve execução no GitHub.
- A mudança em `fontes.json` entrou na main em 28/12/2026, com a proteção do seguro rural; o manifesto manual deste pedido deixou de ser necessário e foi retirado.
- Pendentes: `automacao/LIGAR.md` inteiro e a extração independente das demais células do IBGE.

## Proteção do seguro rural e retirada da rotina antiga (28/12/2026)

- Revisor: Claude, em leitura única com os critérios da skill de auditoria de segurança da Cloudflare; sem segundo revisor. Decisão: Eduardo pediu a correção em 28/12/2026.
- Achado: `site/data/seguro.json` trazia 66 células anuais por recorte e cultura com menos de cinco apólices, 30 delas com uma só (há repetição entre recortes). O mínimo só valia para os municípios.
- Correção em `coleta/protege.py`, aplicada aos dados já coletados, sem nova coleta: célula com menos de cinco apólices fica em branco; saem os campos e as séries que o painel não mostra; causa de perda sai em %, e só com cinco ou mais apólices indenizadas; ficam em branco também as células que, por subtração entre recortes, revelariam grupo menor que cinco (COREDEs Campanha e Sul: todas as culturas em 2006 e arroz em 2023).
- Efeito nas contas: a razão entre indenização e prêmio do arroz nesses dois COREDEs deixa de contar 2023.
- `tests/test_protege.py` tem casos que precisam ser recusados; roda dentro de `tests/test_dados.py`.
- `site/` da main volta a ser igual ao que está publicado. `coleta/agro_fontes.py` vem do pedido nº 4, para a ficha do IPCA sair como na página.
- `automacao/atualiza.yml` retirado: publicava sem a aprovação do titular.
- Limite: a versão anterior do arquivo continua no histórico do Git.
