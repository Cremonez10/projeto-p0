import os
import unittest
from unittest.mock import Mock, patch

import requests


from src.client import enviar_prompt_llm


class TestClienteLLM(unittest.TestCase):
    def test_retorna_ata_quando_api_responde_com_sucesso(self):
        ata_esperada = (
            "## Decisões\nManter a reunião semanal.\n"
            "## Ações\nPreparar a pauta.\n"
            "## Pendências\nDefinir o horário."
        )
        resposta = Mock(status_code=200)
        resposta.json.return_value = {
            "choices": [{"message": {"content": ata_esperada}}]
        }

        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_called_once()
        self.assertEqual(resultado, ata_esperada)

    def test_informa_erro_quando_api_excede_tempo_limite(self):
        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}):
            with patch(
                "src.client.requests.post",
                side_effect=requests.exceptions.Timeout,
            ) as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_called_once()
        self.assertIn("Timeout", resultado)

    def test_informa_erro_quando_api_retorna_401(self):
        resposta = Mock(status_code=401)

        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_called_once()
        self.assertIn("Autenticação (401)", resultado)

    def test_informa_limite_quando_api_retorna_429(self):
        resposta = Mock(status_code=429)

        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_called_once()
        self.assertIn("Limite (429)", resultado)

    def test_avisa_quando_chave_nao_esta_configurada(self):
        with patch.dict(os.environ, {"LLM_API_KEY": ""}):
            with patch("src.client.requests.post") as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_not_called()
        self.assertIn("LLM_API_KEY não foi configurada", resultado)

    def test_registra_falha_de_conexao(self):
        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}):
            with patch(
                "src.client.requests.post",
                side_effect=requests.exceptions.ConnectionError,
            ), patch("src.client._obter_logger") as obter_logger:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        self.assertIn("Erro de Conexão", resultado)
        registro = obter_logger.return_value.info
        registro.assert_called_once()
        self.assertIn("status=CONN_ERROR", registro.call_args.args[0])