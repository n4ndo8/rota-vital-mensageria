"""Conexao exclusiva com o emulador local; as credenciais x sao ficticias."""
import json
import os
import time
from datetime import datetime, timezone

import boto3
from botocore.config import Config


def cliente():
    return boto3.client(
        'sqs', endpoint_url='http://localhost:9324', region_name='us-east-1',
        aws_access_key_id='x', aws_secret_access_key='x',
        config=Config(connect_timeout=3, read_timeout=15,
                      retries={'max_attempts': 2, 'mode': 'standard'}))


def registrar(evento, **campos):
    print(json.dumps({'evento': evento, 'pid': os.getpid(),
                      'instante': datetime.now(timezone.utc).isoformat(),
                      'tempoNs': time.time_ns(), **campos}, ensure_ascii=False), flush=True)
