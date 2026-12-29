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

        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}, clear=True):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_called_once()
        self.assertEqual(resultado, ata_esperada)

    def test_informa_erro_quando_api_excede_tempo_limite(self):
        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}, clear=True):
            with patch(
                "src.client.requests.post",
                side_effect=requests.exceptions.Timeout,
            ) as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_called_once()
        self.assertIn("Timeout", resultado)

    def test_informa_erro_quando_api_retorna_401(self):
        resposta = Mock(status_code=401)

        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}, clear=True):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_called_once()
        self.assertIn("Autenticação (401)", resultado)

    def test_informa_limite_quando_api_retorna_429(self):
        resposta = Mock(status_code=429)

        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}, clear=True):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_called_once()
        self.assertIn("Limite (429)", resultado)

    def test_avisa_quando_chave_nao_esta_configurada(self):
        with patch.dict(os.environ, {"LLM_API_KEY": ""}, clear=True):
            with patch("src.client.requests.post") as post:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        post.assert_not_called()
        self.assertIn("LLM_API_KEY não foi configurada", resultado)

    def test_registra_falha_de_conexao(self):
        with patch.dict(os.environ, {"LLM_API_KEY": "chave-ficticia"}, clear=True):
            with patch(
                "src.client.requests.post",
                side_effect=requests.exceptions.ConnectionError,
            ), patch("src.client._obter_logger") as obter_logger:
                resultado = enviar_prompt_llm("Anotações fictícias da reunião.")

        self.assertIn("Erro de Conexão", resultado)
        registro = obter_logger.return_value.info
        registro.assert_called_once()
        self.assertIn("status=CONN_ERROR", registro.call_args.args[0])

    def test_utiliza_limite_de_tokens_configurado(self):
        resposta = Mock(status_code=200)
        resposta.json.return_value = {
            "choices": [{"message": {"content": "Ata de teste."}}]
        }

        configuracao = {
            "LLM_API_KEY": "chave-ficticia",
            "LLM_MAX_TOKENS": "800"
        }

        with patch.dict(os.environ, configuracao, clear=True):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações de teste.")

        post.assert_called_once()
        self.assertEqual(post.call_args.kwargs["json"]["max_tokens"], 800)
        self.assertEqual(resultado, "Ata de teste.")

    def test_rejeita_limites_de_tokens_invalidos(self):
        valores_invalidos = ["abc", "-10", "0", ""]

        for valor in valores_invalidos:
            with self.subTest(valor=valor):
                configuracao = {
                    "LLM_API_KEY": "chave-ficticia",
                    "LLM_MAX_TOKENS": valor
                }

                with patch.dict(os.environ, configuracao, clear=True):
                    with patch("src.client.requests.post") as post:
                        resultado = enviar_prompt_llm("Anotações de teste.")

                post.assert_not_called()
                self.assertIn("Erro de Configuração", resultado)
                self.assertIn("LLM_MAX_TOKENS", resultado)

    def test_utiliza_limite_padrao_quando_variavel_ausente(self):
        resposta = Mock(status_code=200)
        resposta.json.return_value = {
            "choices": [{"message": {"content": "Ata de teste."}}]
        }

        configuracao = {
            "LLM_API_KEY": "chave-ficticia"
        }

        with patch.dict(os.environ, configuracao, clear=True):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações de teste.")

        post.assert_called_once()
        self.assertEqual(post.call_args.kwargs["json"]["max_tokens"], 500)
        self.assertEqual(resultado, "Ata de teste.")

    def test_informa_erro_quando_resposta_tem_estrutura_inesperada(self):
        resposta = Mock(status_code=200)
        resposta.json.return_value = {}

        configuracao = {
            "LLM_API_KEY": "chave-ficticia"
        }

        with patch.dict(os.environ, configuracao, clear=True):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações de teste.")

        post.assert_called_once()
        self.assertIn("estrutura inesperada", resultado.lower())


    def test_informa_erro_quando_api_retorna_json_invalido(self):
        resposta = Mock(status_code=200)
        resposta.json.side_effect = requests.exceptions.JSONDecodeError(
            "JSON inválido", "<html>Erro interno</html>", 0
        )

        configuracao = {
            "LLM_API_KEY": "chave-ficticia"
        }

        with patch.dict(os.environ, configuracao, clear=True):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações de teste.")

        post.assert_called_once()
        self.assertIn("json inválido", resultado.lower())

    def test_informa_erro_quando_conteudo_esta_vazio(self):
        conteudos_vazios = ["", "   ", "\n", "\t"]

        for conteudo in conteudos_vazios:
            with self.subTest(conteudo=conteudo):
                resposta = Mock(status_code=200)
                resposta.json.return_value = {
                    "choices": [{"message": {"content": conteudo}}]
                }

                configuracao = {
                    "LLM_API_KEY": "chave-ficticia"
                }

                with patch.dict(os.environ, configuracao, clear=True):
                    with patch("src.client.requests.post", return_value=resposta) as post:
                        resultado = enviar_prompt_llm("Anotações de teste.")

                post.assert_called_once()
                self.assertIn("conteúdo vazio", resultado.lower())

    def test_informa_erro_quando_conteudo_tem_tipo_incompativel(self):
        conteudos_invalidos = [None, 12345, [], {}]

        for conteudo in conteudos_invalidos:
            with self.subTest(conteudo=conteudo):
                resposta = Mock(status_code=200)
                resposta.json.return_value = {
                    "choices": [{"message": {"content": conteudo}}]
                }

                configuracao = {
                    "LLM_API_KEY": "chave-ficticia"
                }

                with patch.dict(os.environ, configuracao, clear=True):
                    with patch("src.client.requests.post", return_value=resposta) as post:
                        resultado = enviar_prompt_llm("Anotações de teste.")

                post.assert_called_once()
                self.assertIsInstance(resultado, str)
                self.assertIn("tipo incompatível", resultado.lower())

    def test_avisa_quando_resposta_atinge_limite_de_tokens(self):
        conteudo_parcial = "## Decisões\nManter a reunião semanal."

        resposta = Mock(status_code=200)
        resposta.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": conteudo_parcial
                    },
                    "finish_reason": "length"
                }
            ]
        }

        configuracao = {
            "LLM_API_KEY": "chave-ficticia"
        }

        with patch.dict(os.environ, configuracao, clear=True):
            with patch("src.client.requests.post", return_value=resposta) as post:
                resultado = enviar_prompt_llm("Anotações de teste.")

        post.assert_called_once()
        self.assertIn("limite de tokens", resultado.lower())
        self.assertIn(conteudo_parcial, resultado)