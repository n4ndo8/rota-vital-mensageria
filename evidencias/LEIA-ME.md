# Evidências reais — mensageria

Execução: [GitHub Actions 46740277321](https://github.com/n4ndo8/rota-vital-mensageria/actions/runs/46740277321).
Resultado: **success**. Data: **01/12/2026, às 17h43 (America/Fortaleza)**.
Commit executado: `b30b6946098ea2a4b700cb48429bc8ead0d33f18`.
O commit posterior acrescenta os resultados e a documentação desta execução.

O ElasticMQ rodou em Docker na máquina Linux do workflow. O produtor e cada consumidor
foram processos Python reais, usando boto3 contra a API da fila. Os seis testes da lógica
usam mocks para verificar as condições de confirmação; **os experimentos de reentrega e
concorrência não usam mocks**.

Os PNGs são capturas feitas pelo Chromium de relatórios HTML com os comandos e saídas
reais, sem inventar logs. Não são capturas de um terminal Windows. Os TXT contêm a saída
integral. Logs maiores foram divididos em páginas para manter a leitura; o HTML de cada
captura está ao lado dela. O artefato original se chama `evidencias-mensageria`.

## Índice dos prints

| Critério | Capturas | Saída integral |
|---|---|---|
| Ambiente, testes, Docker e digest da imagem | [1](01-ambiente-p1.png), [2](01-ambiente-p2.png), [3](01-ambiente-p3.png) | [TXT](01-ambiente.txt) |
| Fila do primeiro cenário com VisibilityTimeout=15 | [PNG](02-fila-um-p1.png) | [TXT](02-fila-um.txt) |
| Produtor: 20 válidas e 1 inválida, cenário um | [PNG](03-produtor-um-p1.png) | [TXT](03-produtor-um.txt) |
| Um consumidor, 20 guias e reentrega | [1](04-consumidor-um-1-p1.png), [2](04-consumidor-um-1-p2.png) | [TXT](04-consumidor-um-1.txt) |
| Fila do segundo cenário com VisibilityTimeout=15 | [PNG](05-fila-dois-p1.png) | [TXT](05-fila-dois.txt) |
| Produtor: 20 válidas e 1 inválida, cenário dois | [PNG](06-produtor-dois-p1.png) | [TXT](06-produtor-dois.txt) |
| Consumidor PID 3123: 10 guias | [PNG](07-consumidor-dois-1-p1.png) | [TXT](07-consumidor-dois-1.txt) |
| Consumidor PID 3124: 10 guias e reentrega | [1](07-consumidor-dois-2-p1.png), [2](07-consumidor-dois-2-p2.png) | [TXT](07-consumidor-dois-2.txt) |
| ElasticMQ no ar e criação das duas filas | [PNG](08-elasticmq-p1.png) | [TXT](08-elasticmq.txt) |
| Resumo das medições | [PNG](09-resumo-p1.png) | [TXT](09-resumo.txt) |

## Como conferir os resultados

- [resultados.json](resultados.json): PIDs, quantidades, ordem de conclusão, tentativas, horários e atributos finais.
- Produtor: `PRODUTOR_CONCLUIDO` registra 21 mensagens, e cada `PUBLICADA` mostra o corpo e o MessageId.
- Consumidores: `PROCESSADA` antecede `CONFIRMADA` para cada guia válida; a confirmação ocorre após `DeleteMessage` retornar sucesso.
- Inválida no cenário um: `1bb7e4e0-3b19-4e61-b644-0a0387d73796`, tentativas 1 e 2, intervalo de 15,024 s.
- Inválida no cenário dois: `093ce5a1-f722-49d2-b205-a265372faaf5`, tentativas 1 e 2, intervalo de 15,027 s.
- A tentativa vem do atributo SQS `ApproximateReceiveCount`, solicitado em cada `receive_message`.
- A mensagem inválida permanece; as 20 válidas foram confirmadas. Não há DLQ neste experimento.

![Resumo medido](09-resumo-p1.png)

## Fila no ar

![ElasticMQ real em Docker](08-elasticmq-p1.png)
