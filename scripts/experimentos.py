"""Executa processos reais contra ElasticMQ e verifica as evidencias produzidas."""
import collections
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fila import cliente

os.chdir(ROOT)
OUT = ROOT / 'evidencias'
OUT.mkdir(exist_ok=True)
RESULTADO = {'dataUTC': datetime.now(timezone.utc).isoformat(),
             'execucao': f"https://github.com/{os.getenv('GITHUB_REPOSITORY')}/actions/runs/{os.getenv('GITHUB_RUN_ID')}",
             'commit': os.getenv('GITHUB_SHA'), 'cenarios': {}}


def run(args, filename):
    p = subprocess.run(args, capture_output=True, text=True, timeout=180)
    output = f'$ {shlex.join(args)}\n{p.stdout}{p.stderr}\nExit code: {p.returncode}\n'
    with (OUT / filename).open('a', encoding='utf-8') as f:
        f.write(output)
    print(output, flush=True)
    if p.returncode:
        raise RuntimeError(f'Comando falhou: {args}')
    return p.stdout


def registros(path):
    result = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('{'):
            try:
                result.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # Pode ser a ultima linha, ainda sendo escrita pelo processo.
    return result


def cenario(nome, quantidade, prefixos):
    fila = 'guias-' + nome
    sqs = cliente()
    run([sys.executable, 'criar_fila.py', '--fila', fila], prefixos[0] + '.txt')
    url = sqs.get_queue_url(QueueName=fila)['QueueUrl']
    attrs = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=['All'])['Attributes']
    assert attrs['VisibilityTimeout'] == '15', attrs
    assert int(attrs['ApproximateNumberOfMessages']) == 0, 'Use um container novo para cada execucao'
    processes, files, paths = [], [], []
    try:
        for i in range(quantidade):
            path = OUT / f'{prefixos[2]}-{i+1}.txt'
            f = path.open('w', encoding='utf-8')
            args = [sys.executable, '-u', 'consumidor.py', '--fila', fila]
            f.write('$ ' + shlex.join(args) + '\n')
            f.flush()
            processes.append(subprocess.Popen(args, stdout=f, stderr=subprocess.STDOUT))
            files.append(f)
            paths.append(path)
        deadline = time.monotonic() + 25
        while not all(any(r['evento'] == 'CONSUMIDOR_INICIADO' for r in registros(p)) for p in paths):
            assert all(p.poll() is None for p in processes), 'Consumidor encerrou prematuramente'
            if time.monotonic() > deadline:
                raise TimeoutError('Consumidores nao iniciaram')
            time.sleep(0.2)
        run([sys.executable, 'produtor.py', '--fila', fila], prefixos[1] + '.txt')
        deadline = time.monotonic() + 70
        while True:
            events = sorted([r for p in paths for r in registros(p)], key=lambda r: r['tempoNs'])
            confirmed = [r for r in events if r['evento'] == 'CONFIRMADA']
            failed = [r for r in events if r['evento'] == 'FALHOU_SEM_APAGAR']
            if len(confirmed) == 20 and len(failed) >= 2:
                break
            assert all(p.poll() is None for p in processes), 'Consumidor encerrou prematuramente'
            if time.monotonic() > deadline:
                raise TimeoutError(f'{nome}: faltaram guias ou reentregas')
            time.sleep(0.2)
    finally:
        for p in processes:
            p.terminate()
        for p in processes:
            try:
                p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
        for f in files:
            f.close()
    events = sorted([r for p in paths for r in registros(p)], key=lambda r: r['tempoNs'])
    published = [r for r in registros(OUT / (prefixos[1] + '.txt')) if r['evento'] == 'PUBLICADA']
    confirmed = [r for r in events if r['evento'] == 'CONFIRMADA']
    failed = [r for r in events if r['evento'] == 'FALHOU_SEM_APAGAR']
    received = [r for r in events if r['evento'] == 'RECEBIDA']
    invalid_id = next(r['messageId'] for r in published if 'requisicaoId' not in r['pedido'])
    invalid_received = [r for r in received if r['messageId'] == invalid_id]
    assert len(published) == 21
    assert len(confirmed) == 20
    assert len({r['messageId'] for r in confirmed}) == 20
    assert {r['guia'] for r in confirmed} == {f'G-R-{i:03d}' for i in range(1, 21)}
    assert all(r['messageId'] == invalid_id for r in failed)
    assert [r['tentativa'] for r in invalid_received[:2]] == [1, 2]
    interval = (invalid_received[1]['tempoNs'] - invalid_received[0]['tempoNs']) / 1e9
    assert interval >= 14.5, interval
    for ack in confirmed:
        assert any(e['evento'] == 'PROCESSADA' and e['messageId'] == ack['messageId']
                   and e['pid'] == ack['pid'] and e['tempoNs'] < ack['tempoNs'] for e in events)
    distribution = dict(collections.Counter(str(r['pid']) for r in confirmed))
    assert len(distribution) == quantidade, distribution
    remaining = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=['All'])['Attributes']
    assert int(remaining['ApproximateNumberOfMessages']) + int(remaining['ApproximateNumberOfMessagesNotVisible']) == 1
    valid_ids = [r['messageId'] for r in published if 'requisicaoId' in r['pedido']]
    arrival_ids = [r['messageId'] for r in received if r['messageId'] != invalid_id]
    report = {
        'fila': fila, 'consumidores': quantidade, 'publicadas': len(published),
        'guiasConfirmadas': len(confirmed), 'guiasPorPID': distribution,
        'ordemPublicacao': [r['pedido']['requisicaoId'] for r in published if 'requisicaoId' in r['pedido']],
        'ordemRecebimentoMantida': arrival_ids == valid_ids,
        'ordemConclusao': [r['guia'] for r in confirmed],
        'ordemConclusaoMantida': [r['guia'] for r in confirmed] == [f'G-R-{i:03d}' for i in range(1, 21)],
        'invalidaMessageId': invalid_id,
        'tentativasInvalida': [{'pid': r['pid'], 'instante': r['instante'], 'tentativa': r['tentativa']} for r in invalid_received],
        'intervaloReentregaSegundos': round(interval, 3),
        'atributosFinais': remaining,
    }
    RESULTADO['cenarios'][nome] = report
    print(json.dumps(report, indent=2), flush=True)


def main():
    for p in OUT.glob('*.txt'):
        p.write_text('', encoding='utf-8')
    for args in ([sys.executable, '--version'], ['docker', '--version'], ['aws', '--version'],
                 [sys.executable, '-m', 'pip', 'freeze'],
                 [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                 ['docker', 'compose', 'up', '-d']):
        run(args, '01-ambiente.txt')
    sqs = cliente()
    for i in range(30):
        try:
            sqs.list_queues()
            break
        except Exception:
            if i == 29:
                raise
            time.sleep(1)
    run(['docker', 'compose', 'ps'], '01-ambiente.txt')
    run(['docker', 'image', 'inspect', 'softwaremill/elasticmq-native:latest', '--format', '{{json .RepoDigests}}'], '01-ambiente.txt')
    cenario('um', 1, ('02-fila-um', '03-produtor-um', '04-consumidor-um'))
    cenario('dois', 2, ('05-fila-dois', '06-produtor-dois', '07-consumidor-dois'))
    RESULTADO['validacao'] = 'Todos os testes e experimentos passaram'


if __name__ == '__main__':
    try:
        main()
    finally:
        (OUT / 'resultados.json').write_text(json.dumps(RESULTADO, ensure_ascii=False, indent=2), encoding='utf-8')
        # Logs da infraestrutura sao preservados mesmo se uma assercao falhar.
        run(['docker', 'compose', 'logs', '--no-color'], '08-elasticmq.txt')
        lines = ['RELATORIO DE EXPERIMENTOS REAIS', RESULTADO['execucao'],
                 'Data UTC: ' + RESULTADO['dataUTC'], 'Commit: ' + str(RESULTADO['commit']), '']
        for nome, c in RESULTADO['cenarios'].items():
            lines += [f'Cenario: {nome} / fila {c["fila"]}',
                      f'Publicadas: {c["publicadas"]}; guias confirmadas: {c["guiasConfirmadas"]}',
                      f'Divisao por PID: {c["guiasPorPID"]}',
                      f'Ordem de recebimento mantida: {c["ordemRecebimentoMantida"]}',
                      f'Ordem de conclusao mantida: {c["ordemConclusaoMantida"]}',
                      f'MessageId invalido: {c["invalidaMessageId"]}',
                      f'Reentrega apos {c["intervaloReentregaSegundos"]} s (visibility timeout: 15 s)']
            lines += [f'  PID {t["pid"]}; tentativa {t["tentativa"]}; {t["instante"]}' for t in c['tentativasInvalida']]
            lines += ['Apenas a mensagem invalida permanece na fila.', '']
        lines += [RESULTADO.get('validacao', 'Execucao incompleta; consultar os logs.')]
        (OUT / '09-resumo.txt').write_text('\n'.join(lines), encoding='utf-8')
