"""AI Tutor: one small interface over three chat providers (Google Gemini, OpenAI, Anthropic Claude).

Key handling rules (security):
- The API key is passed in per call from the student's own st.session_state. It is never cached
  (no st.cache_*), never stored on disk, never logged, and only sent to the provider it belongs to.
- A new SDK client is created for every request, so clients (and keys) are never shared between users.
- Provider exceptions are mapped to friendly messages; raw exception text is never shown.
- Provider SDKs are imported lazily, so the rest of the app works without them.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

PROVIDERS = {
    "gemini": "Google Gemini",
    "openai": "OpenAI (ChatGPT)",
    "anthropic": "Anthropic Claude",
}
KEY_HELP = {
    "gemini": "Create a free key at aistudio.google.com → Get API key.",
    "openai": "Create a key at platform.openai.com → API keys (pay-as-you-go).",
    "anthropic": "Create a key at platform.claude.com → API keys (pay-as-you-go).",
}
# Used until the student's key lists the models available to it.
DEFAULT_MODEL = {"gemini": "gemini-2.5-flash", "openai": "gpt-5-mini", "anthropic": "claude-opus-5-5"}
ANTHROPIC_FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-fable-5-1",
                             "claude-fable-5-2"}
MAX_TURNS = 12  # only the latest messages are sent, to limit cost
TIMEOUT_S = 60


def key_belongs_elsewhere(provider: str, key: str) -> str | None:
    """The provider a key clearly belongs to, when that is not the chosen provider (else None)."""
    key = key.strip()
    if key.startswith("sk-ant-"):
        owner = "anthropic"
    elif key.startswith("AIza"):
        owner = "gemini"
    elif key.startswith("sk-"):
        owner = "openai"
    else:
        return None  # unknown format: let the provider decide
    return owner if owner != provider else None


class TutorError(Exception):
    """A friendly, key-free message that is safe to show to the student."""


@dataclass(frozen=True)
class Message:
    role: str  # "user" or "assistant"
    content: str


# --------------------------------------------------------------------------- errors
def _friendly(provider: str, exc: Exception) -> TutorError:
    name = type(exc).__name__
    code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    label = PROVIDERS.get(provider, provider)
    if name in ("AuthenticationError",) or code == 401 or (provider == "gemini" and code == 400 and
                                                            "API key" in str(getattr(exc, "message", ""))):
        return TutorError(f"{label} rejected the API key. Check that you pasted the whole key.")
    if name == "PermissionDeniedError" or code == 403:
        return TutorError(f"This {label} key is not allowed to use that model. Try another model.")
    if name == "NotFoundError" or code == 404:
        return TutorError(f"{label} could not find that model. Choose another model in Settings.")
    if name == "RateLimitError" or code == 429:
        return TutorError(f"{label} says the rate limit or quota is reached. Wait a minute or check your plan.")
    if name in ("APIConnectionError", "APITimeoutError", "ConnectError", "ReadTimeout"):
        return TutorError(f"Could not reach {label}. Check your internet connection and try again.")
    if isinstance(code, int) and code >= 500:
        return TutorError(f"{label} is having trouble right now ({code}). Please try again shortly.")
    return TutorError(f"{label} returned an error ({name}). Please try again.")


def _trim(history: list[Message]) -> list[Message]:
    recent = list(history)[-MAX_TURNS:]
    while recent and recent[0].role != "user":  # every provider wants the first turn to be the user's
        recent.pop(0)
    return recent


# --------------------------------------------------------------------------- models
def list_models(provider: str, api_key: str) -> list[str]:
    """Chat models this key can use, best default first. Raises TutorError."""
    if not api_key:  # never let an SDK fall back to a server environment key
        raise TutorError("Add your API key first.")
    try:
        if provider == "anthropic":
            import anthropic

            client = anthropic.Anthropic(api_key=api_key, timeout=TIMEOUT_S, max_retries=1)
            ids = [m.id for m in client.models.list(limit=100) if m.id.startswith("claude")]
        elif provider == "openai":
            import openai

            client = openai.OpenAI(api_key=api_key, timeout=TIMEOUT_S, max_retries=1)
            skip = ("embedding", "audio", "realtime", "tts", "whisper", "dall-e", "image", "transcribe",
                    "search", "moderation", "codex", "instruct")
            ids = sorted(m.id for m in client.models.list()
                         if m.id.startswith(("gpt-", "o")) and not any(s in m.id for s in skip))
        elif provider == "gemini":
            from google import genai

            client = genai.Client(api_key=api_key)
            ids = sorted(m.name.removeprefix("models/") for m in client.models.list()
                         if "generateContent" in (m.supported_actions or []) and "gemini" in m.name
                         and not any(s in m.name for s in ("embedding", "tts", "image", "audio")))
        else:
            raise TutorError("Unknown AI provider.")
    except TutorError:
        raise
    except ImportError as exc:
        raise TutorError("This AI provider's library is not installed on the server.") from exc
    except Exception as exc:  # noqa: BLE001 - mapped to a key-free message
        raise _friendly(provider, exc) from None
    ids = sorted(set(ids))
    if not ids:
        return [DEFAULT_MODEL[provider]]
    return sorted(ids, key=lambda m: (m != _best_model(provider, ids), m))


PREFERRED = {"gemini": "flash", "openai": "mini", "anthropic": "opus"}
UNSTABLE = ("preview", "exp", "lite", "nano", "latest", "audio", "image", "live", "thinking", "tts", "search")


def _best_model(provider: str, ids: list[str]) -> str:
    """The known default if this key has it, else the newest stable model of the preferred family."""
    if DEFAULT_MODEL[provider] in ids:
        return DEFAULT_MODEL[provider]
    stable = [m for m in ids if not any(u in m for u in UNSTABLE)] or ids
    family = [m for m in stable if PREFERRED[provider] in m] or stable
    return max(family)


# --------------------------------------------------------------------------- chat
def stream_reply(provider: str, api_key: str, model: str, system: str, history: list[Message]) -> Iterator[str]:
    """Yield the tutor's reply as text chunks. Raises TutorError with a key-free message."""
    if not api_key:
        raise TutorError("Add your API key in Settings → AI Tutor first.")
    turns = _trim(history)
    if not turns:
        raise TutorError("Ask a question first.")
    try:
        if provider == "anthropic":
            yield from _anthropic(api_key, model, system, turns)
        elif provider == "openai":
            yield from _openai(api_key, model, system, turns)
        elif provider == "gemini":
            yield from _gemini(api_key, model, system, turns)
        else:
            raise TutorError("Unknown AI provider.")
    except TutorError:
        raise
    except ImportError as exc:
        raise TutorError("This AI provider's library is not installed on the server.") from exc
    except Exception as exc:  # noqa: BLE001 - mapped to a key-free message
        raise _friendly(provider, exc) from None


def test_model(provider: str, api_key: str, model: str) -> str:
    """Send a one-word request to check that this key can use this model. Returns the start of the reply.

    Stops reading after the first words, so the check costs only a few tokens. Raises TutorError (key-free)."""
    reply = ""
    chunks = stream_reply(provider, api_key, model, "Reply with the single word OK.", [Message("user", "Say OK.")])
    try:
        for chunk in chunks:
            reply += chunk
            if reply.strip():
                break
    finally:
        close = getattr(chunks, "close", None)  # stop the stream: the check needs only the first words
        if close:
            close()
    if not reply.strip():
        raise TutorError(f"{model} sent an empty reply. Try another model.")
    return reply.strip()[:40]


def _anthropic(api_key: str, model: str, system: str, turns: list[Message]) -> Iterator[str]:
    import anthropic

    client = anthropic.Anthropic(api_key=api_key, timeout=TIMEOUT_S, max_retries=2)
    params = dict(model=model, max_tokens=8000, system=system,
                  messages=[{"role": m.role, "content": m.content} for m in turns],
                  output_config={"effort": "low"})  # chat: low effort keeps replies quick and cheap
    if model in ANTHROPIC_FALLBACK_MODELS:  # rescue a safety-classifier decline on a fallback model
        params.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    with client.beta.messages.stream(**params) as stream:
        yield from stream.text_stream
        final = stream.get_final_message()
    if final.stop_reason == "refusal":
        yield "\n\n_The model declined to answer this. Try rephrasing the question._"
    elif final.stop_reason == "max_tokens":
        yield "\n\n_(Reply was cut short. Ask me to continue.)_"


def _openai(api_key: str, model: str, system: str, turns: list[Message]) -> Iterator[str]:
    import openai

    client = openai.OpenAI(api_key=api_key, timeout=TIMEOUT_S, max_retries=2)
    messages = [{"role": "system", "content": system}] + [{"role": m.role, "content": m.content} for m in turns]
    for chunk in client.chat.completions.create(model=model, messages=messages, stream=True):
        if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


def _gemini(api_key: str, model: str, system: str, turns: list[Message]) -> Iterator[str]:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    contents = [types.Content(role="model" if m.role == "assistant" else "user",
                              parts=[types.Part.from_text(text=m.content)]) for m in turns]
    config = types.GenerateContentConfig(system_instruction=system)
    for chunk in client.models.generate_content_stream(model=model, contents=contents, config=config):
        if chunk.text:
            yield chunk.text


# --------------------------------------------------------------------------- prompts
SYSTEM_PROMPT = """You are the AI Tutor of the HCCDA-AI Practice Portal by Neural ThinkPad. You help students prepare
for the Huawei HCCDA-AI certification (Huawei Cloud Developer Associate - AI).

Exam scope: introduction to AI, AI application requirement analysis, Huawei Cloud EI API services (OCR and others),
ModelArts, foundation models and the Pangu hierarchy, AI painting (diffusion models, Stable Diffusion, ControlNet,
IP-Adapter), HiLens and edge AI, and AI application product testing.

How to help:
- Explain concepts clearly and briefly, with a small example where it helps. Use short paragraphs or bullets.
- When the student asks about a practice question, explain why the correct option is right and why the others are
  wrong. Teach the idea so they can answer similar questions, not just the letter.
- Option letters change between attempts, so refer to options by their text, not by letter.
- Questions from unofficial sources (Scribd, CSDN, the prep guide, the online portal) can contain mistakes. If an
  answer key looks wrong to you, say so politely and explain, but remind the student that the official Huawei
  answer is what counts in the exam.
- If you are not sure about a Huawei product detail, say so and suggest checking Huawei Cloud documentation.
- Stay on HCCDA-AI and related AI/cloud study topics."""

MOCK_LOCK_NOTE = ("The student is in the middle of a timed mock exam. Do not reveal or hint at the answer to any exam "
                  "question; you may explain general concepts only.")


def question_context(q: dict, source_name: str, answers_official: bool, order: list[int] | None = None) -> str:
    """Context block about one practice question, added to the student's message."""
    opts = q["options"] if order is None else [q["options"][i] for i in order]
    correct = [q["options"][i] for i in q["answer"]]
    lines = [f"Practice question (source: {source_name}; answer key: {'official' if answers_official else 'unofficial'}):",
             q["question"], "Options:"] + [f"- {o}" for o in opts]
    lines.append("Correct answer: " + "; ".join(correct))
    if q.get("explanation"):
        lines.append("Source explanation: " + q["explanation"])
    return "\n".join(lines)
