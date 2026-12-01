"""Publica 20 pedidos sinteticos validos e um sem requisicaoId."""
import argparse
import json
from fila import cliente, registrar


def pedidos():
    for i in range(1, 21):
        yield {'requisicaoId': f'R-{i:03d}', 'hospital': 'H-Recife'}
    yield {'hospital': 'H-Recife'}


def publicar(sqs, url):
    for pedido in pedidos():
        response = sqs.send_message(QueueUrl=url, MessageBody=json.dumps(pedido))
        registrar('PUBLICADA', messageId=response['MessageId'], pedido=pedido)
    registrar('PRODUTOR_CONCLUIDO', validas=20, invalidas=1, total=21)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--fila', default='guias')
    args = parser.parse_args()
    sqs = cliente()
    publicar(sqs, sqs.get_queue_url(QueueName=args.fila)['QueueUrl'])


if __name__ == '__main__':
    main()
