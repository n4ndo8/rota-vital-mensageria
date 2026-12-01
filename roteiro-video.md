# Roteiro opcional — até 3 minutos

O vídeo não acompanha esta entrega. Este roteiro serve caso o estudante decida gravá-lo.

| Tempo | Demonstração |
|---|---|
| 0:00–0:25 | Apresentar nome, fluxo de emissão de guia e `docker compose ps`. Mostrar fila e VisibilityTimeout=15. |
| 0:25–0:50 | Mostrar o produtor: 20 pedidos com ID e um sem ID. Explicar receber, processar e depois apagar. |
| 0:50–1:30 | Dois terminais com consumidores e PIDs distintos; executar produtor em um terceiro. Mostrar guias divididas entre os processos. |
| 1:30–2:10 | Mostrar a inválida falhando e voltando após cerca de 15 s, mesmo MessageId e tentativa crescente. |
| 2:10–2:40 | Mostrar os logs e comentar por que uma repetição exige idempotência e onde entraria uma DLQ. |
| 2:40–2:55 | Mostrar README, evidências e declaração de IA. |
