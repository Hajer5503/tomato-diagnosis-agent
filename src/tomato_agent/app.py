"""Demo chatbot: upload a tomato leaf photo, then talk with the agent about it.

The agent can ask for missing details (where the field is, organic or conventional farming) and
answer once it has them. Each message is sent with the conversation so far, so the agent reads
its own questions and the farmer's answers in context.

The interface calls the same agent as the command line (`tomato_agent.agent.diagnose`), so the
demo shows the real pipeline: YOLO, the MCP tools, the knowledge base and the decision rules.
The execution trace of the last answer is shown under the conversation.

Run from the project root (after `pip install -e ".[demo]"`):
    python -m tomato_agent.app
then open http://127.0.0.1:7860 in a browser.

Settings (in .env or the environment):
    DEMO_HOST   address to listen on (default 127.0.0.1; use 0.0.0.0 inside Docker)
    DEMO_PORT   port (default 7860)
"""

import asyncio
import os

import gradio as gr
from dotenv import load_dotenv

from tomato_agent.agent.__main__ import diagnose
from tomato_agent.evaluation.show_trace import load_events, render

POLICY_FILE = "configs/policy.yaml"

INTRO = (
    "Bonjour ! Ajoutez une photo de feuille de tomate, puis décrivez votre situation "
    "(lieu, mode de culture). Si je manque d'informations, je vous les demanderai."
)
NO_PHOTO = "Ajoutez d'abord une photo de feuille, puis envoyez votre message."


def fresh_chat() -> list[dict]:
    return [{"role": "assistant", "content": INTRO}]


def respond(message: str | None, chat: list[dict] | None, image_path: str | None):
    """Answer one message. Returns (chat, empty input box, trace in markdown)."""
    chat = list(chat or [])
    text = (message or "").strip()
    if not text:
        return chat, "", ""
    if not image_path:
        chat = chat + [{"role": "user", "content": text}, {"role": "assistant", "content": NO_PHOTO}]
        return chat, "", ""
    try:
        answer, trace_path = asyncio.run(diagnose(image_path, text, POLICY_FILE, history=chat))
    except SystemExit as error:  # configuration problems (missing API key...) come with a message
        chat = chat + [{"role": "user", "content": text},
                 {"role": "assistant", "content": f"**Configuration incomplète.** {error}"}]
        return chat, "", ""
    except Exception as error:  # the demo stays usable; the message says what went wrong
        chat = chat + [{"role": "user", "content": text},
                 {"role": "assistant",
                  "content": f"**Erreur pendant le diagnostic** ({type(error).__name__}) : {error}"}]
        return chat, "", ""
    chat = chat + [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
    trace = f"```\n{render(load_events(trace_path))}\n```"
    return chat, "", trace


def new_conversation():
    """A new photo starts a new conversation."""
    return fresh_chat(), "", ""


def build_app() -> gr.Blocks:
    with gr.Blocks(title="Diagnostic des feuilles de tomate") as app:
        gr.Markdown("# Diagnostic des feuilles de tomate")
        with gr.Row():
            with gr.Column(scale=1):
                image = gr.Image(type="filepath", label="Photo de la feuille", height=320)
                gr.Markdown("Une nouvelle photo démarre une nouvelle conversation.")
            with gr.Column(scale=2):
                chat = gr.Chatbot(value=fresh_chat(), label="Conversation", height=460)
                message = gr.Textbox(label="Votre message",
                                     placeholder="Par exemple : Je suis à Tunis, agriculture biologique.",
                                     lines=2)
                send = gr.Button("Envoyer", variant="primary")
        with gr.Accordion("Trace de la dernière réponse (étapes de l'agent)", open=False):
            trace = gr.Markdown()
        send.click(respond, inputs=[message, chat, image], outputs=[chat, message, trace])
        message.submit(respond, inputs=[message, chat, image], outputs=[chat, message, trace])
        image.change(new_conversation, inputs=None, outputs=[chat, message, trace])
    return app


def main() -> None:
    load_dotenv()  # before the first request, so the API key and WEATHER_MODE are read
    build_app().launch(server_name=os.getenv("DEMO_HOST", "127.0.0.1"),
                       server_port=int(os.getenv("DEMO_PORT", "7860")))


if __name__ == "__main__":
    main()
