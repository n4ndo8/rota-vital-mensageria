"""Receive -> processar -> DeleteMessage. Falha deixa a mensagem para reentrega."""
import argparse
import json
import signal
import threading
import time

from fila import cliente, registrar


def processar(pedido, atraso=0.15):
    if not isinstance(pedido, dict):
        raise ValueError('mensagem deve ser um objeto JSON')
    rid = pedido.get('requisicaoId')
    if not isinstance(rid, str) or not rid.strip():
        raise ValueError('mensagem sem requisicaoId valido')
    # Simula trabalho curto; ajuda a observar a concorrencia entre processos.
    time.sleep(atraso)
    return {'guia': 'G-' + rid.strip(), 'hospital': pedido.get('hospital')}


def tratar(sqs, url, mensagem, atraso=0.15):
    contexto = {'messageId': mensagem['MessageId'],
                'tentativa': int(mensagem.get('Attributes', {}).get('ApproximateReceiveCount', '1'))}
    registrar('RECEBIDA', **contexto)
    try:
        guia = processar(json.loads(mensagem['Body']), atraso)
        registrar('PROCESSADA', **contexto, **guia)
        # Nunca apagar antes de concluir o processamento.
        sqs.delete_message(QueueUrl=url, ReceiptHandle=mensagem['ReceiptHandle'])
        registrar('CONFIRMADA', **contexto, **guia)
        return True
    except Exception as erro:
        registrar('FALHOU_SEM_APAGAR', **contexto, erro=str(erro))
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--fila', default='guias')
    args = parser.parse_args()
    sqs = cliente()
    url = sqs.get_queue_url(QueueName=args.fila)['QueueUrl']
    parar = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: parar.set())
    signal.signal(signal.SIGTERM, lambda *_: parar.set())
    registrar('CONSUMIDOR_INICIADO', fila=args.fila, queueUrl=url)
    while not parar.is_set():
        response = sqs.receive_message(
            QueueUrl=url, MaxNumberOfMessages=1, WaitTimeSeconds=2,
            MessageSystemAttributeNames=['ApproximateReceiveCount'])
        for mensagem in response.get('Messages', []):
            tratar(sqs, url, mensagem)
    registrar('CONSUMIDOR_ENCERRADO')


if __name__ == '__main__':
    main()
