import argparse
from fila import cliente, registrar


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--fila', default='guias')
    args = parser.parse_args()
    sqs = cliente()
    url = sqs.create_queue(QueueName=args.fila, Attributes={'VisibilityTimeout': '15'})['QueueUrl']
    attributes = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=['All'])['Attributes']
    registrar('FILA_CRIADA', fila=args.fila, queueUrl=url, atributos=attributes)


if __name__ == '__main__':
    main()
