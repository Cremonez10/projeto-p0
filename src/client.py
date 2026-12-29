import os
import logging
from pathlib import Path
import requests
from time import perf_counter
from dotenv import load_dotenv

load_dotenv()

def _obter_logger():
    logger = logging.getLogger("projeto_p0.llm")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        pasta_logs = Path(__file__).resolve().parent.parent / "logs"
        pasta_logs.mkdir(exist_ok=True)

        gravador = logging.FileHandler(pasta_logs / "app.log", encoding="utf-8")
        gravador.setFormatter(logging.Formatter("%(asctime)s | %(message)s"))
        logger.addHandler(gravador)

    return logger


def enviar_prompt_llm(prompt: str) -> str:
    """
    Envia anotações ao LLM e trata erros HTTP e de conexão.
    """
    base_url = os.getenv(
        "LLM_API_BASE_URL",
        "https://generativelanguage.googleapis.com/v1beta/openai"
    )
    api_key = os.getenv("LLM_API_KEY")
    model = os.getenv("LLM_MODEL", "gemini-3.1-flash-lite")
    try:
        max_tokens = int(os.getenv("LLM_MAX_TOKENS", "500"))
    except ValueError:
        return "Erro de Configuração: LLM_MAX_TOKENS deve ser um número inteiro."

    if max_tokens <= 0:
        return "Erro de Configuração: LLM_MAX_TOKENS deve ser maior que zero."

    if not api_key or api_key == "sua_chave_do_google_ai_studio_aqui":
        _obter_logger().info(
            "status=401_LOCAL modelo=%r tamanho_entrada=%d latencia_ms=%.1f",
            model,
            len(prompt),
            0.0,
        )
        return "Erro de Configuração: A chave LLM_API_KEY não foi configurada."

    endpoint = f"{base_url.rstrip('/')}/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Transforme o texto recebido em tópicos curtos "
                    "de atas de reunião. Retorne as seções: "
                    "## Decisões, ## Ações e ## Pendências."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        # Utiliza o limite de tokens definido nas variáveis de ambiente.
        "max_tokens": max_tokens
    }
    inicio = perf_counter()
    try:
        # Define um timeout de 30 segundos para a requisição.
        response = requests.post(
            endpoint,
            json=payload,
            headers=headers,
            timeout=30
        )
        latencia_ms = (perf_counter() - inicio) * 1000
        _obter_logger().info(
         "status=%s modelo=%r tamanho_entrada=%d latencia_ms=%.1f",
         response.status_code,
         model,
         len(prompt),
         latencia_ms,
        )


        if response.status_code == 200:
            try:
                dados = response.json()
            except requests.exceptions.JSONDecodeError:
                return (
                    "Erro de Resposta: "
                    "A API retornou um JSON inválido."
                )

            try:
                conteudo = dados["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError):
                return (
                    "Erro de Resposta: "
                    "A API retornou uma estrutura inesperada."
                )

            if not isinstance(conteudo, str):
                return (
                    "Erro de Resposta: "
                    "A API retornou um conteúdo de tipo incompatível."
                )

            if not conteudo.strip():
                return (
                    "Erro de Resposta: "
                    "A API retornou um conteúdo vazio."
                )

            # Verifica o motivo do encerramento da geração.
            finish_reason = dados["choices"][0].get("finish_reason")

            if finish_reason == "length":
                return (
                    "Aviso: O limite de tokens foi atingido. "
                    "A resposta pode estar incompleta.\n\n"
                    f"{conteudo}"
                )

            return conteudo

        elif response.status_code == 400:
            return (
                "Erro de Requisição (400): "
                "Verifique o modelo e os parâmetros enviados."
            )

        elif response.status_code == 401:
            return (
                "Erro de Autenticação (401): "
                "Verifique sua chave de API."
            )

        elif response.status_code == 403:
            return (
                "Erro de Permissão (403): "
                "Acesso negado ao recurso solicitado."
            )

        elif response.status_code == 429:
            return (
                "Erro de Limite (429): "
                "Limite de requisições ou cota da API atingido."
            )

        else:
            return (
                f"Erro HTTP {response.status_code}: "
                "Falha ao processar a requisição."
            )

    except requests.exceptions.Timeout:
        latencia_ms = (perf_counter() - inicio) * 1000
        _obter_logger().info(
            "status=TIMEOUT modelo=%r tamanho_entrada=%d latencia_ms=%.1f",
            model,
            len(prompt),
            latencia_ms,
        )
        return "Erro de Conexão: A API do LLM demorou muito para responder (Timeout)."

    except requests.exceptions.ConnectionError:
        latencia_ms = (perf_counter() - inicio) * 1000
        _obter_logger().info(
            "status=CONN_ERROR modelo=%r tamanho_entrada=%d latencia_ms=%.1f",
            model,
            len(prompt),
            latencia_ms,
        )
        return "Erro de Conexão: Não foi possível concluir a comunicação com o servidor."

    except requests.exceptions.RequestException:
        return (
            "Erro de Conexão: "
            "Não foi possível concluir a comunicação com o servidor."
        )