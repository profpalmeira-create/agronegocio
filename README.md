# Agronegócio do Pampa e da Fronteira

Painel de lavouras, rebanhos, cadeias produtivas e exportações em 42 municípios gaúchos, desde 2005.

| Fonte | Script | Ritmo da fonte |
|---|---|---|
| IBGE: PAM, PPM, PEVS e IPCA | `coleta/agro_ibge.py` | anual e mensal |
| IBGE (PIB dos Municípios) e MDIC (Comex Stat), pelo repositório `desenvolvimento` | `coleta/agro_economia.py` | anual e mensal |
| Banco Central: crédito rural por município e produto (Sicor) | `coleta/agro_credito.py` | mensal |
| Ministério da Agricultura: seguro rural (SISSER/PSR) | `coleta/agro_seguro.py` | mensal |
| Secretaria da Agricultura do RS e Ibraoliva, pelo repositório `turismo-bage` | `coleta/agro_oliva.py` | sem data fixa |

**Situação:** publicado em https://profpalmeira-create.github.io/agronegocio/ desde 27/12/2026, a partir do ramo `publicacao-estatica`, que traz só o conteúdo de `site/`. A coleta automática está desligada. Os arquivos `automacao/coleta.yml`, `testes.yml`, `decisao.yml` e `publica.yml` passam para `.github/workflows/` depois da aprovação do autor; o que falta está em `automacao/LIGAR.md`. A rotina antiga, que publicava sem aprovação, foi retirada.

**Privacidade:** o arquivo do seguro rural identifica o segurado. `coleta/protege.py` deixa em branco todo total com menos de cinco apólices, inclusive o que se descobriria por subtração entre recortes, e `tests/test_dados.py` barra o arquivo que não cumprir a regra.

Elaborado por Eduardo Mauch Palmeira, Economista, Corecon-RS nº 6518. © 2026, todos os direitos reservados, exceto `site/data/credito.json`, derivado de base do Banco Central e disponível sob a [ODbL v1.0](https://opendatacommons.org/licenses/odbl/1-0/). Condições em [LICENSE](LICENSE).

Regras para assistentes de IA: [AGENTS.md](AGENTS.md). Registro de conferências: [REVISOES.md](REVISOES.md).
