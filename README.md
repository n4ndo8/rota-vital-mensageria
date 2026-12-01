# Rota Vital — mensageria com ElasticMQ

Atividade individual 2 · Unidade II · Infraestrutura de Software · ADS · CESAR School · 2026.2.

**Autor:** Fernando Andrade Leandro Peixoto · [n4ndo8](https://github.com/n4ndo8).
**Entrega:** 01/12/2026, às 19h15.

## Caminho escolhido

**Caminho A: ElasticMQ em Docker**, com API compatível com Amazon SQS, Python 3.13 e boto3.
A fila recebe pedidos sintéticos do Rota Vital e consumidores geram guias didáticas.
O processamento tem quatro etapas: publicar, receber, processar e confirmar com `DeleteMessage`.
Se o processamento falhar, o consumidor não apaga a mensagem; ela fica elegível para nova
entrega após o **visibility timeout de 15 segundos**.

Os experimentos automatizados executam o emulador em uma máquina Linux do GitHub Actions.
Não há implantação no Amazon SQS nem credenciais reais AWS. Os valores `x` do cliente
são fictícios e usados apenas no endpoint fixo `http://localhost:9324`.
O projeto é independente do backend Java do integrador e da atividade serverless anterior.

## Resultados e evidências

**Seis testes da lógica e todos os experimentos de integração passaram.**
[Execução verificável no GitHub Actions](https://github.com/n4ndo8/rota-vital-mensageria/actions/runs/46740277321)
em **01/12/2026, às 17h43 (America/Fortaleza)**.

| Medida | Um consumidor | Dois consumidores |
|---|---|---|
| Fila | `guias-um` | `guias-dois` |
| Mensagens publicadas | 20 válidas + 1 inválida | 20 válidas + 1 inválida |
| Guias confirmadas | 20 | 20 |
| Divisão por PID | 3097: 20 guias | 3123: 10 guias; 3124: 10 guias |
| Ordem de conclusão | Mantida nesta execução | Alterada: G-R-008 concluiu antes de G-R-007 |
| Contador da inválida | 1 → 2 | 1 → 2 |
| Intervalo entre entregas da inválida | 15,024 s | 15,027 s |
| Mensagens restantes | Apenas a inválida | Apenas a inválida |

[Índice das 14 capturas e logs](evidencias/LEIA-ME.md) ·
[Resultados completos em JSON](evidencias/resultados.json).

![Resumo dos experimentos executados](evidencias/09-resumo-p1.png)

Ambiente registrado: ElasticMQ 1.7.1, Docker 28.0.4, Python 3.13.18, boto3 1.44.17
e AWS CLI 2.42.5. As versões completas e o digest da imagem usada estão no
[log de preparação](evidencias/01-ambiente.txt). A imagem `latest` e a faixa de versões
de boto3 podem mudar em execuções futuras; os resultados publicados correspondem a esse ambiente.

## Estrutura

| Arquivo | Função |
|---|---|
| `compose.yaml` | Inicia o ElasticMQ na porta local 9324 |
| `fila.py` | Cliente boto3 e logs com PID, horário, MessageId e tentativa |
| `criar_fila.py` | Cria a fila com visibilidade de 15 s |
| `produtor.py` | Publica 20 pedidos válidos e um sem `requisicaoId` |
| `consumidor.py` | Recebe, valida, gera a guia e só depois apaga |
| `tests/` | Testes de confirmação, erros e conteúdo do produtor |
| `scripts/experimentos.py` | Executa cenários com um e dois processos reais |
| `scripts/capturas.py` | Captura no Chromium relatórios das saídas reais |
| `evidencias/` | Capturas PNG, logs TXT/HTML e resultados JSON |

## Como rodar no computador — PowerShell

Pré-requisitos: Docker Desktop iniciado com containers Linux, Python 3.13 e Git.
O AWS CLI v2 é opcional para os comandos manuais de inspeção abaixo; o código Python
cria a fila pela mesma API usando boto3.

```powershell
git clone https://github.com/n4ndo8/rota-vital-mensageria.git
cd rota-vital-mensageria
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker compose up -d
docker compose ps
.\.venv\Scripts\python.exe criar_fila.py --fila guias
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Se a criação da fila ocorrer antes de o container ficar pronto, aguardar alguns segundos
e repetir `criar_fila.py`. O script é idempotente para uma fila com os mesmos atributos.
Em Linux/macOS, usar `python3 -m venv .venv` e `.venv/bin/python` no lugar do executável Windows.

### Experimento 1: um consumidor

Terminal 1, na pasta do repositório:

```powershell
.\.venv\Scripts\python.exe -u consumidor.py --fila guias
```

Terminal 2:

```powershell
.\.venv\Scripts\python.exe produtor.py --fila guias
```

O produtor publica `R-001` até `R-020` e um objeto contendo apenas `hospital`.
O consumidor registra `RECEBIDA`, `PROCESSADA` e `CONFIRMADA` para cada pedido válido.
Na inválida, registra `FALHOU_SEM_APAGAR`. Esperar pelo menos duas tentativas e comparar
o mesmo `messageId`, o campo `tentativa` (derivado de `ApproximateReceiveCount`) e os horários.
Capturar os comandos e as saídas. Encerrar o consumidor com Ctrl+C.

### Experimento 2: dois consumidores

Usar uma fila nova para não misturar a mensagem inválida do primeiro experimento:

```powershell
.\.venv\Scripts\python.exe criar_fila.py --fila guias-dois
```

Abrir dois terminais, executar em **cada um**:

```powershell
.\.venv\Scripts\python.exe -u consumidor.py --fila guias-dois
```

Depois, em um terceiro terminal:

```powershell
.\.venv\Scripts\python.exe produtor.py --fila guias-dois
```

Os consumidores têm PIDs distintos e competem pelas mensagens da mesma fila; cada um
recebe uma parte do trabalho. Não é uma distribuição de cópias para todos os consumidores.
O lote é de uma mensagem e há uma espera didática de 150 ms no processamento para tornar
a concorrência visível. A divisão não é fixada no código e não precisa ser 10/10.
A ordem de recebimento e a de conclusão são observações diferentes.

### Inspecionar a fila pela AWS CLI (opcional)

```powershell
$env:AWS_ACCESS_KEY_ID = "x"
$env:AWS_SECRET_ACCESS_KEY = "x"
$env:AWS_DEFAULT_REGION = "us-east-1"
$queueUrl = aws sqs get-queue-url --queue-name guias-dois --endpoint-url http://localhost:9324 --query QueueUrl --output text
aws sqs get-queue-attributes --queue-url $queueUrl --attribute-names All --endpoint-url http://localhost:9324
```

O atributo `VisibilityTimeout` deve ser `15`. Enquanto recebida e não apagada, a mensagem
inválida aparece como não visível; depois do prazo, volta a ficar disponível. Os atributos
de quantidade são aproximados e não substituem os logs de processamento.

### Encerrar e repetir do zero

Parar os consumidores com Ctrl+C e executar:

```powershell
docker compose down
```

Esta configuração não monta volume: remover o container descarta as filas e mensagens
de demonstração. Um novo `docker compose up -d` começa com filas vazias.

## Reproduzir automaticamente no GitHub

Na aba [Actions](https://github.com/n4ndo8/rota-vital-mensageria/actions/workflows/evidencias.yml),
executar **Experimentos de mensageria → Run workflow** no próprio repositório com permissão
de escrita ou em um fork. Não são necessários secrets AWS. O workflow:

1. Instala Python/boto3 e inicia ElasticMQ em Docker.
2. Executa seis testes automatizados da lógica.
3. Cria `guias-um`, inicia um consumidor e publica 21 mensagens.
4. Verifica 20 confirmações e a reentrega da inválida com contador crescente.
5. Repete em `guias-dois` com dois processos e verifica que ambos processaram mensagens.
6. Confere que cada confirmação tem processamento anterior e que só a inválida resta na fila.
7. Gera resultados e capturas, disponibiliza o artefato `evidencias-mensageria` e encerra o container.

O script usa filas distintas para isolar os cenários. Rodar novamente exige um container
novo: ele se recusa a iniciar sobre uma fila com mensagens visíveis pendentes. Para rodar
a automação localmente, usar `python scripts/experimentos.py` após instalar as dependências
e disponibilizar Docker Compose e AWS CLI. Os screenshots requerem `pip install playwright`
e `python -m playwright install chromium`, seguidos de `python scripts/capturas.py`.

## Respostas

### 1. Por que apagar só depois de processar?

Receber a mensagem não significa que a guia foi gerada. A confirmação deve ocorrer
somente depois do sucesso; se o consumidor cair antes disso, a mensagem pode voltar
para uma nova tentativa. Se apagasse primeiro e falhasse em seguida, perderia o pedido
sem ter gerado a guia. No código, `delete_message` aparece depois de `processar`.
Os testes também verificam que validação inválida ou falha de processamento não chamam
`delete_message`. Uma falha de rede na confirmação pode deixar incerto se a exclusão
chegou ao servidor, reforçando a necessidade de tolerar duplicatas.

### 2. Divisão entre dois consumidores e ordem

O processo **3123 confirmou 10 guias**, e o processo **3124 confirmou outras 10**.
Juntos, confirmaram 20 IDs distintos. A divisão igual foi observada nesta execução,
mas não foi imposta pelo código e não é uma garantia da fila.

A ordem de conclusão **não foi mantida**: `G-R-008` foi confirmada antes de `G-R-007`,
e `G-R-014` antes de `G-R-013`. Os registros de recebimento dos dois processos, ordenados
pelo horário dos logs, também diferiram da sequência publicada. Essa é uma observação
dos consumidores concorrentes, não uma medição interna da ordem de retirada no servidor.
No cenário com apenas o PID 3097, as 20 guias foram concluídas em ordem nesta execução.

A fila padrão do SQS tenta preservar a ordem, mas não a garante: mensagens podem chegar
fora de ordem. Além disso, dois consumidores podem terminar em ordem diferente da retirada.
Uma execução em ordem no ElasticMQ não provaria uma garantia de ordenação no SQS.
Fonte: [filas padrão do SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues.html).

### 3. Entrega pelo menos uma vez e idempotência

O consumidor precisa aceitar que o mesmo evento seja recebido novamente sem repetir
um efeito de negócio, como emitir duas guias ou enviar duas notificações. Nesta demonstração,
a guia é exibida no log; não há banco nem garantia de deduplicação. Montar `G-` mais o ID
gera o mesmo texto, mas não torna uma futura gravação ou notificação idempotente.

Para produção, usaria uma chave de negócio como `requisicaoId + versaoDaEmissao`, com
restrição única no banco. Registraria a guia e o evento processado na mesma transação;
uma repetição consultaria o resultado existente e poderia ser confirmada sem nova emissão.
Uma consulta seguida de inserção sem transação não basta, pois dois consumidores podem
disputar a mesma chave. Para notificações externas, usaria outbox transacional e uma chave
de idempotência no destino. Assim, uma queda depois do commit e antes do DeleteMessage
não duplica o resultado de negócio na próxima tentativa.

### 4. Visibility timeout e DLQ

Com um consumidor, a mesma mensagem inválida foi recebida às **20:43:22,785 UTC** e
**20:43:37,809 UTC**, com contador **1 e 2**: intervalo de **15,024 s**. Com dois
consumidores, a inválida voltou após **15,027 s**, também com contador **1 e 2** e o
mesmo `MessageId` dentro daquele cenário. Ela não tinha `requisicaoId`, portanto não
foi processada nem apagada. Os atributos finais registraram zero mensagens visíveis e
uma não visível, porque a segunda tentativa havia acabado de recebê-la novamente.

O prazo começa no recebimento, e não no instante em que o erro é registrado. Durante esse
intervalo a mensagem continua na fila, mas fica oculta para as próximas retiradas. Sem
`DeleteMessage`, ela volta a ficar elegível após o prazo; a próxima entrega também depende
do polling do consumidor. O visibility timeout não é um prazo que mata o processo Python.
Se um trabalho legítimo demorar mais, é necessário ajustar ou estender a visibilidade.
Fonte: [visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html).

Uma DLQ separa mensagens que falham repetidamente, permitindo diagnóstico e correção sem
tentativas infinitas na fila principal. Uma política com `maxReceiveCount=3`, por exemplo,
limita as tentativas na origem antes do encaminhamento. Após corrigir a causa, é possível
reprocessar. A DLQ é opcional no enunciado e não foi configurada aqui para manter a reentrega
visível nos dois cenários. Fonte: [DLQs do SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html).

### 5. Emissão síncrona versus assíncrona no Rota Vital

Na chamada síncrona, o hospital aguarda a emissão e recebe a guia ou um erro na mesma
requisição. Isso simplifica a resposta imediata, mas mantém o cliente dependente da
disponibilidade e do tempo de processamento do serviço emissor.

Com fila, o sistema confirma que aceitou o pedido, e a guia é gerada depois. Isso permite
absorver picos, repetir falhas e ampliar o número de consumidores. Em troca, não há guia
imediata: o hospital precisa consultar um status ou receber uma notificação. Também entram
na solução controle de duplicatas, monitoramento, tratamento de mensagens problemáticas
e consistência eventual. Uma resposta de aceitação não deve ser apresentada como guia emitida.

O fluxo desta atividade recebe o identificador de uma requisição e o hospital após a
alocação de bolsas. Não altera o estoque e não executa integração automática com o backend.
O ElasticMQ desta demonstração guarda dados em memória; não oferece a durabilidade de uma
fila SQS real nesta configuração sem persistência.

## Uso de IA

Ferramenta: **OpenAI Codex**. Finalidade: leitura do enunciado, criação de produtor e
consumidor, configuração Docker, testes, automação dos experimentos, documentação e publicação.
Validação: testes da ordem processar/confirmar e das falhas, mais execução real dos processos
contra ElasticMQ com boto3. A automação confere 21 publicações, 20 guias, participação dos
dois PIDs, reentrega da mesma mensagem e crescimento de `ApproximateReceiveCount`.
As respostas usam os resultados efetivamente registrados e referências oficiais.
As imagens são capturas de relatórios com saídas reais, não imagens inventadas por IA.
O estudante deve revisar e compreender o código e as explicações para apresentá-los em sala.

## Escopo da entrega

Código, README, respostas, evidências e automação estão neste repositório individual.
O vídeo não está incluído. Um roteiro opcional está em [roteiro-video.md](roteiro-video.md).

## Referências

- [ElasticMQ: projeto e documentação](https://github.com/softwaremill/elasticmq).
- [Instalação do Docker](https://docs.docker.com/get-started/get-docker/).
- [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html).
- Enunciado: *Atividade Individual 2 U2 - Mensageria - 2026.2 (1).pdf*.
