import json
import unittest
from unittest.mock import Mock, patch
import consumidor
import produtor


class MensageriaTest(unittest.TestCase):
    def mensagem(self, body):
        return {'MessageId': 'M-1', 'ReceiptHandle': 'RECIBO-ATUAL',
                'Body': body, 'Attributes': {'ApproximateReceiveCount': '2'}}

    @patch('consumidor.registrar')
    def test_confirma_somente_apos_processar(self, log):
        sqs = Mock()
        sequencia = []
        with patch('consumidor.processar', side_effect=lambda *_: sequencia.append('processar') or {'guia': 'G-R-001'}):
            sqs.delete_message.side_effect = lambda **_: sequencia.append('apagar')
            self.assertTrue(consumidor.tratar(sqs, 'url', self.mensagem('{"requisicaoId":"R-001"}'), 0))
        self.assertEqual(['processar', 'apagar'], sequencia)
        sqs.delete_message.assert_called_once_with(QueueUrl='url', ReceiptHandle='RECIBO-ATUAL')

    @patch('consumidor.registrar')
    def test_invalida_nao_e_apagada(self, log):
        for body in ('{}', '{', '[]', '{"requisicaoId":" "}', '{"requisicaoId":123}'):
            with self.subTest(body=body):
                sqs = Mock()
                self.assertFalse(consumidor.tratar(sqs, 'url', self.mensagem(body), 0))
                sqs.delete_message.assert_not_called()

    @patch('consumidor.registrar')
    def test_falha_no_processamento_nao_confirma(self, log):
        sqs = Mock()
        with patch('consumidor.processar', side_effect=RuntimeError('indisponivel')):
            self.assertFalse(consumidor.tratar(sqs, 'url', self.mensagem('{}'), 0))
        sqs.delete_message.assert_not_called()

    @patch('consumidor.registrar')
    def test_falha_no_delete_nao_registra_confirmacao(self, log):
        sqs = Mock()
        sqs.delete_message.side_effect = RuntimeError('falha de rede')
        self.assertFalse(consumidor.tratar(sqs, 'url', self.mensagem('{"requisicaoId":"R-001"}'), 0))
        self.assertNotIn('CONFIRMADA', [c.args[0] for c in log.call_args_list])

    @patch('produtor.registrar')
    def test_produtor_envia_vinte_validas_e_uma_invalida(self, log):
        sqs = Mock()
        sqs.send_message.return_value = {'MessageId': 'M'}
        produtor.publicar(sqs, 'url')
        bodies = [json.loads(c.kwargs['MessageBody']) for c in sqs.send_message.call_args_list]
        self.assertEqual(21, len(bodies))
        self.assertEqual([f'R-{i:03d}' for i in range(1, 21)], [b['requisicaoId'] for b in bodies[:-1]])
        self.assertNotIn('requisicaoId', bodies[-1])

    def test_guia_preserva_identificador_e_hospital(self):
        self.assertEqual({'guia': 'G-R-001', 'hospital': 'H-Recife'},
                         consumidor.processar({'requisicaoId': 'R-001', 'hospital': 'H-Recife'}, 0))


if __name__ == '__main__':
    unittest.main()
