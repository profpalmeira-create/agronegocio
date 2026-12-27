# Regras para assistentes de IA neste projeto

Vale para Claude, ChatGPT e qualquer outro. Responsável e autor: Eduardo Mauch Palmeira. Só ele aprova publicação.

## Divisão do trabalho
- **Claude**: coleta, código e montagem do painel.
- **ChatGPT**: auditoria independente. Refaz os cálculos a partir da fonte oficial, sem partir dos números do painel, e procura erro de método, de leitura e de texto.
- Os papéis podem ser invertidos por tarefa. Nunca os dois alteram o mesmo arquivo ao mesmo tempo.

## Regras
1. Todo número tem fonte com endereço, período do dado, data de atualização e periodicidade (`site/data/fontes.json`).
2. Não inventar número, fonte ou citação. Sem base, escrever "não tenho como confirmar".
3. Fontes divergentes aparecem lado a lado. Não escolher uma em silêncio.
4. Associação não é causa. Valores de anos diferentes só se comparam corrigidos pela inflação.
5. Nenhum dado pessoal: só totais por município.
6. Texto em português do Brasil, frases diretas, sem travessão e sem adjetivo de propaganda.
7. A concordância entre duas IAs não é prova. Vale a conferência na fonte oficial.

## Como passar o trabalho adiante
Registrar em `REVISOES.md`: data, quem revisou, o que conferiu, valor do painel, valor refeito, fonte, situação (confere, diverge ou não verificável) e decisão do Eduardo.
Antes de mudar algo, ler as últimas entradas. Rodar `python tests/test_dados.py` antes de entregar.
