"""Run the agent on one photo.

Usage (from the project root):
    python -m tomato_agent.agent --image data/processed/tomato/images/val/val_0007.jpg \\
        --message "Photo prise ce matin près de Pontoise. Je suis en bio, que dois-je faire ?"

The answer is printed; the full execution trace is saved in logs/traces/.
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

import openai
from dotenv import load_dotenv

from tomato_agent.agent.mcp_client import connect_tools
from tomato_agent.agent.policy import load_known_confusions, load_thresholds
from tomato_agent.agent.react import run_agent

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
TRACE_DIR = Path("logs/traces")


def make_llm() -> tuple[openai.OpenAI, str]:
    """OpenAI-compatible client (Groq by default) configured from .env."""
    key = os.getenv("LLM_API_KEY", "")
    if not key or key.startswith("your_"):
        raise SystemExit("LLM_API_KEY is missing: put your Groq key in .env (see .env.example).")
    client = openai.OpenAI(api_key=key, base_url=os.getenv("LLM_BASE_URL", DEFAULT_BASE_URL))
    return client, os.getenv("LLM_MODEL", DEFAULT_MODEL)


async def diagnose(image: str, message: str, policy_file: str) -> tuple[str, Path]:
    llm, model = make_llm()
    thresholds = load_thresholds(policy_file)
    confusions = load_known_confusions()
    if not confusions:
        print("WARNING: no known confusions loaded (configs/known_confusions.yaml missing or empty).",
              file=sys.stderr)
    async with connect_tools() as tools:
        answer, trace = await run_agent(llm, model, tools, image, message, thresholds, confusions)
    return answer, trace.save(TRACE_DIR)


def main() -> None:
    parser = argparse.ArgumentParser(description="Diagnose a tomato leaf photo.")
    parser.add_argument("--image", required=True, help="path of the leaf photo")
    parser.add_argument("--message", default="Que dois-je faire pour mes tomates ?",
                        help="the farmer's request (location, farming mode...)")
    parser.add_argument("--policy", default="configs/policy.yaml", help="decision thresholds")
    args = parser.parse_args()

    load_dotenv()  # before starting the server, so WEATHER_MODE etc. reach it
    sys.stdout.reconfigure(encoding="utf-8")  # French accents in the Windows console
    try:
        answer, trace_path = asyncio.run(diagnose(args.image, args.message, args.policy))
    except openai.NotFoundError:
        raise SystemExit("The LLM model was not found: check LLM_MODEL in .env.") from None
    except openai.AuthenticationError:
        raise SystemExit("The LLM API key was rejected: check LLM_API_KEY in .env.") from None
    except openai.RateLimitError:
        raise SystemExit("LLM rate limit reached: wait a minute and try again.") from None
    print(answer)
    print(f"\n[trace saved to {trace_path}]")


if __name__ == "__main__":
    main()
