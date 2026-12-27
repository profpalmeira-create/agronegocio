# Antes de ligar a automação

O código não garante sozinho que só o Eduardo aprova. Essa garantia vem das configurações do GitHub, e hoje elas não existem.

1. **Conta dos agentes.** Claude e ChatGPT conectados por uma conta própria, com acesso de escrita e sem administração. A conta do Eduardo sai das duas ferramentas.
2. **Regra da `main`** (Settings, Rules, Rulesets), sem exceções: exigir pull request; 1 aprovação; cancelar a aprovação quando houver commit novo; exigir a verificação `integridade`, com a branch atualizada; bloquear exclusão e envio forçado. Não ligar o merge automático.
3. **Ambiente `github-pages`** (Settings, Environments): Eduardo como revisor obrigatório e publicação só a partir da `main`.
4. **Actions** (Settings, Actions, General): permitir que o Actions crie pull requests.
5. **Ensaio real:** rodar a coleta à mão e conferir que os pedidos saem no nome do robô, que a verificação roda (pedido aberto pelo robô pode ficar à espera de "Approve and run"), que a `main` recusa envio direto e que os agentes não conseguem aprovar.

## Como o Eduardo decide

- `integridade` vermelha: não aprovar. A regra impede o merge.
- `revisao-do-ibge` vermelha: o IBGE mudou número já publicado. Ler o relatório em `registros/` e decidir. A aprovação no GitHub é a decisão e vale só para aquele commit.
- Recusar: fechar o pedido. Os mesmos dados da PAM não voltam sozinhos.
