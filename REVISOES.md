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
