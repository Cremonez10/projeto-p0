# Relatório de execução — Projeto P0 Softex

## Objetivo e funcionamento

O projeto transforma anotações de reuniões em atas organizadas em três seções: Decisões, Ações e Pendências. A interface de terminal, em `src/app.py`, recebe as anotações e exibe o resultado. O cliente, em `src/client.py`, lê a configuração do ambiente, envia a requisição à API do modelo e trata falhas de configuração, respostas HTTP e problemas de conexão.

## Evolução por nível

- **Básico:** implementei o primeiro fluxo de geração de atas pelo terminal, com entrada de anotações e chamada à API do modelo.
- **Intermediário:** separei a interface de terminal do cliente da API e organizei a configuração por variáveis de ambiente. Depois, diferenciei as mensagens dos erros HTTP 400, 401, 403 e 429 e mantive o tratamento de timeout.
- **Avançado:** adicionei testes automatizados offline e logs sanitizados. Em seguida, validei a instalação, os testes e a execução real em um clone limpo do repositório.

## Decisões técnicas

| Decisão adotada | Alternativa | Justificativa |
|---|---|---|
| Separar a interface de terminal do cliente da API | Concentrar a leitura da entrada, a chamada à API e a exibição da ata em um único arquivo | Permite testar o cliente diretamente, sem precisar digitar no terminal ou iniciar o programa inteiro. |
| Simular as respostas e falhas da API nos testes automatizados | Fazer chamadas reais ao modelo a cada execução dos testes | Permite reproduzir cenários como timeout, erros HTTP e falha de conexão sem depender da rede, da chave de API ou da disponibilidade do Gemini. |
| Registrar apenas metadados em `logs/app.log` | Gravar a requisição e a resposta completas | Data e hora, status, modelo, tamanho da entrada e latência ajudam a diagnosticar falhas sem gravar o texto da reunião, a ata produzida ou a chave de API. |

## Validação em ambiente limpo

- **Data:** 03/12/2026
- **Commit validado:** `353d801`
- **Ambiente:** Windows, PowerShell e Python 3.15.2
- **Provedor e modelo na execução real:** Google Gemini, `gemini-3.1-flash-lite`

Clonei o repositório em uma pasta temporária, criei um ambiente virtual novo e instalei as dependências a partir de `requirements.txt`. Executei os testes offline antes de criar o `.env`. Depois, gerei o `.env` a partir do `.env.example`, preenchi a configuração local e executei o aplicativo com anotações fictícias.

### Testes automatizados offline

Comando executado na raiz do clone, com o ambiente virtual novo:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_client.py -v
```

| Cenário | Resultado esperado | Resultado observado |
|---|---|---|
| Resposta HTTP 200 simulada | Devolver o texto da ata fornecido pela resposta simulada | A ata retornada foi igual ao texto esperado. |
| Timeout simulado | Exibir uma mensagem sobre o tempo limite | A mensagem retornada indicou timeout. |
| Resposta HTTP 401 simulada | Informar falha de autenticação | A mensagem retornada identificou o erro 401. |
| Resposta HTTP 429 simulada | Informar que o limite de uso foi atingido | A mensagem retornada identificou o erro 429. |
| Chave não configurada | Avisar sobre a configuração e interromper o fluxo antes da requisição | O aviso foi retornado e o teste confirmou que a chamada HTTP não foi acionada. |
| Falha de conexão simulada | Retornar uma mensagem de conexão e encaminhar `CONN_ERROR` ao logger | O teste confirmou a mensagem e a chamada ao logger simulado. |

O `unittest` executou **seis testes**, todos com resultado `OK`, sem chamadas reais ao Gemini.

### Execução real pelo terminal

Comando executado no mesmo clone:

```powershell
.\.venv\Scripts\python.exe -m src.app
```

| Cenário | Resultado esperado | Resultado observado |
|---|---|---|
| Primeira chamada real | Exibir uma mensagem de erro caso a API retorne uma falha e permitir nova entrada | A API retornou HTTP 503. O programa exibiu a mensagem e continuou disponível para outra tentativa. |
| Segunda chamada real | Gerar uma ata com Decisões, Ações e Pendências | A API retornou HTTP 200. A ata manteve a reunião semanal como decisão, atribuiu a preparação da pauta a Vitor e deixou a definição do horário como pendência. |
| Comando `sair` | Encerrar o aplicativo | O programa encerrou normalmente. |

Registros das duas chamadas reais:

```text
2026-12-03 15:17:52,745 | status=503 modelo='gemini-3.1-flash-lite' tamanho_entrada=101 latencia_ms=21659.9
2026-12-03 15:19:05,506 | status=200 modelo='gemini-3.1-flash-lite' tamanho_entrada=101 latencia_ms=24828.3
```

## Falhas e limitações

A geração da ata depende da disponibilidade da API. Na validação, a primeira tentativa retornou HTTP 503. A causa não foi identificada. A segunda tentativa, iniciada manualmente, foi concluída com sucesso.

A validação em ambiente limpo foi feita em Windows com Python 3.15.2. Os resultados deste relatório se referem ao commit e ao ambiente indicados.

## Uso de IA no desenvolvimento

Usei o ChatGPT para entender comandos Git, estruturar testes com `unittest.mock`, implementar logs sanitizados e diagnosticar um erro de indentação. Aproveitei os trechos de testes e de registro de metadados, ajustei a indentação de `src/client.py` e verifiquei o resultado no PowerShell. A validação incluiu a execução dos seis testes offline, a inspeção das linhas do log e o uso real do aplicativo em um clone limpo.

## Reflexão final

Neste projeto, aprendi a simular falhas da API para verificar como o programa reage sem depender de uma chamada real. A execução em um clone limpo também me ajudou a separar o que vinha do repositório do que dependia da configuração local. Um próximo aprimoramento é validar a estrutura da resposta do modelo antes de exibi-la como ata.