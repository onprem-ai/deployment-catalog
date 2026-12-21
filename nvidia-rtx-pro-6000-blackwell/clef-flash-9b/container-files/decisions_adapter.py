"""Typed decisions (the OpenAI Decisions API, ``POST /v1/decisions``) for a Clef engine.

A deploy profile's container file. SGLang serves Cloudflare's Clef decision models only at
``POST /v1/systemone`` (the System One API) and refuses ``/v1/decisions``, chat and
generation. This small ASGI app runs beside the engine in the same container, on the port
the API gateway connects to:

- ``POST /v1/decisions`` is translated into one ``POST /v1/systemone`` request: the evidence
  becomes the ``state`` (images become ``images``), every question becomes one typed
  question of the same request, so Clef reads the state once and scores all questions
  jointly in one prefill. The answers are mapped back into the Decisions API shape.
- Every other request (``/v1/systemone``, ``/health``, ``/metrics``, ``/v1/models``, ...)
  is forwarded to the engine unchanged.

The mapping, per question type:

- ``predicate``: a System One ``noul``; the answer is the probability of ``true``.
- ``choice``: a System One ``choice`` whose option ids are the values as text (``true``
  and ``false`` for boolean values), each with its description. Clef scores the options
  with its joint schema head, so up to 255 values are asked (SGLang's limit).
- ``score``: a System One ``score`` with one criterion per level (``label: description``);
  SGLang answers each level's probability keyed ``"0"`` to ``"n-1"``, and the score is the
  expected level index. Up to 10 levels (SGLang's limit).

``confidence`` is the probability of the chosen option, as in the profile's other decision
models; SGLang's own System One ``confidence`` (TypeSafe's adapter formula) stays available
on ``/v1/systemone``.

Configuration, from the container's environment:

- ``DECISIONS_ENGINE_URL``: the engine's address (default ``http://127.0.0.1:8081``).

Only what the SGLang image already carries is imported: pydantic, httpx, starlette.
"""

from __future__ import annotations

import base64
import json
import logging
import os
from typing import Annotated, Any, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

logger = logging.getLogger("decisions_adapter")

DECISIONS_PATH = "/v1/decisions"
SYSTEMONE_PATH = "/v1/systemone"
#: SGLang's System One limits (sglang/srt/entrypoints/systemone/protocol.py, v1.0.0).
MAXIMUM_CHOICES = 255
MAXIMUM_SCORE_LEVELS = 10
#: OpenAI's own bound on inline images per request.
MAXIMUM_IMAGES = 128
#: One decision request is one prefill; a 16K-token state with images takes seconds.
ENGINE_TIMEOUT_SECONDS = 120.0
#: Hop-by-hop headers are not forwarded (RFC 9110, 7.6.1), nor the length the proxy recomputes.
_HOP_HEADERS = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te",
    "trailer", "transfer-encoding", "upgrade", "host", "content-length",
}

# --- the OpenAI Decisions request -----------------------------------------------------

_REQUEST = ConfigDict(extra="forbid")


class DecisionInputText(BaseModel):
    model_config = _REQUEST
    type: Literal["input_text"]
    text: str


class DecisionInputImage(BaseModel):
    model_config = _REQUEST
    type: Literal["input_image"]
    image_url: str
    detail: Literal["low", "high", "auto", "original"] | None = None

    @field_validator("image_url")
    @classmethod
    def _inline_only(cls, value: str) -> str:
        if not value.startswith("data:image/") or ";base64," not in value:
            raise ValueError(
                "must be an inline image: a base64 data URL such as 'data:image/png;base64,...'; "
                "external URLs are not fetched"
            )
        try:
            base64.b64decode(value.split(";base64,", 1)[1], validate=True)
        except ValueError as error:
            raise ValueError(f"the data URL's base64 payload does not decode: {error}") from error
        return value


DecisionInputPart = Annotated[DecisionInputText | DecisionInputImage, Field(discriminator="type")]


class DecisionInputMessage(BaseModel):
    model_config = _REQUEST
    role: Literal["user"]
    type: Literal["message"] | None = None
    content: str | list[DecisionInputPart]


class PredicateQuestion(BaseModel):
    model_config = _REQUEST
    type: Literal["predicate"]
    instructions: str = Field(min_length=1)
    name: str | None = None


class ChoiceValue(BaseModel):
    model_config = _REQUEST
    value: str | bool
    description: str | None = None


def option_id(choice: ChoiceValue) -> str:
    """A choice value as a System One option id: booleans as ``true`` and ``false``."""
    return str(choice.value).lower() if isinstance(choice.value, bool) else choice.value


class ChoiceQuestion(BaseModel):
    model_config = _REQUEST
    type: Literal["choice"]
    instructions: str = Field(min_length=1)
    choices: list[ChoiceValue] = Field(min_length=2)
    name: str | None = None

    @field_validator("choices")
    @classmethod
    def _bounded_and_distinct(cls, choices: list[ChoiceValue]) -> list[ChoiceValue]:
        if len(choices) > MAXIMUM_CHOICES:
            raise ValueError(
                f"this model chooses among at most {MAXIMUM_CHOICES} values; "
                f"{len(choices)} were sent. Split the question, or narrow the values first"
            )
        # The values become System One option ids, which must stay distinct after
        # trimming and case folding (SGLang's check_option_names).
        ids = [option_id(choice).strip().casefold() for choice in choices]
        if len(set(ids)) != len(ids):
            raise ValueError(
                "every choice value must be distinct, also after trimming and ignoring case "
                "(a boolean true and the text 'true' are the same option here)"
            )
        return choices


class ScoreLevel(BaseModel):
    model_config = _REQUEST
    label: str = Field(min_length=1)
    description: str | None = None


class ScoreQuestion(BaseModel):
    model_config = _REQUEST
    type: Literal["score"]
    instructions: str = Field(min_length=1)
    levels: list[ScoreLevel] = Field(min_length=2)
    name: str | None = None

    @field_validator("levels")
    @classmethod
    def _bounded(cls, levels: list[ScoreLevel]) -> list[ScoreLevel]:
        if len(levels) > MAXIMUM_SCORE_LEVELS:
            raise ValueError(
                f"this model rates on at most {MAXIMUM_SCORE_LEVELS} levels; {len(levels)} were sent"
            )
        return levels


Question = Annotated[PredicateQuestion | ChoiceQuestion | ScoreQuestion, Field(discriminator="type")]


class DecisionRequest(BaseModel):
    """``POST /v1/decisions``: the evidence once, and the questions about it."""

    model_config = _REQUEST

    model: str = Field(min_length=1)
    input: str | list[DecisionInputMessage]
    questions: list[Question] = Field(min_length=1, max_length=32)
    safety_identifier: str | None = None


def parse_decision_request(payload: Any) -> DecisionRequest:
    """The request, or ``ValueError`` naming every field that does not fit."""
    try:
        request = DecisionRequest.model_validate(payload)
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc']) or 'body'}: {issue['msg']}"
            for issue in error.errors()
        )
        raise ValueError(f"the decision request does not fit the Decisions API: {problems}") from error
    if len(_images(request.input)) > MAXIMUM_IMAGES:
        raise ValueError(f"at most {MAXIMUM_IMAGES} images per request")
    return request


# --- the System One request -------------------------------------------------------------


def _images(decision_input: str | list[DecisionInputMessage]) -> list[str]:
    if isinstance(decision_input, str):
        return []
    return [
        part.image_url
        for message in decision_input
        if not isinstance(message.content, str)
        for part in message.content
        if isinstance(part, DecisionInputImage)
    ]


def _state(decision_input: str | list[DecisionInputMessage]) -> str:
    """The evidence's text, messages separated by a newline. Clef places images before it."""
    if isinstance(decision_input, str):
        return decision_input
    texts = []
    for message in decision_input:
        if isinstance(message.content, str):
            texts.append(message.content)
        else:
            texts.append("".join(part.text for part in message.content if isinstance(part, DecisionInputText)))
    return "\n".join(texts)


def question_id(index: int) -> str:
    return f"q{index}"


def systemone_question(question: PredicateQuestion | ChoiceQuestion | ScoreQuestion) -> dict[str, Any]:
    if isinstance(question, PredicateQuestion):
        return {"type": "noul", "instructions": question.instructions}
    if isinstance(question, ChoiceQuestion):
        return {
            "type": "choice",
            "instructions": question.instructions,
            "criteria": {option_id(choice): choice.description for choice in question.choices},
        }
    return {
        "type": "score",
        "instructions": question.instructions,
        "criteria": [
            f"{level.label}: {level.description}" if level.description else level.label
            for level in question.levels
        ],
    }


def systemone_request(request: DecisionRequest) -> dict[str, Any]:
    """The one ``/v1/systemone`` request that asks every question of ``request``."""
    body: dict[str, Any] = {
        "model": request.model,
        "state": _state(request.input),
        "questions": {
            question_id(index): systemone_question(question)
            for index, question in enumerate(request.questions)
        },
    }
    images = _images(request.input)
    if images:
        body["images"] = images
    return body


# --- the answer -------------------------------------------------------------------------


class EngineAnswerError(ValueError):
    """The engine's System One answer lacks what a Decisions API answer needs."""


def _probabilities(answer: dict[str, Any], keys: list[str]) -> list[float]:
    listed = answer.get("probabilities")
    if not isinstance(listed, dict):
        raise EngineAnswerError(f"the answer carries no probabilities: {answer!r}")
    missing = [key for key in keys if key not in listed]
    if missing:
        raise EngineAnswerError(f"the answer names no probability for {missing}")
    values = [float(listed[key]) for key in keys]
    total = sum(values)
    if not total > 0:
        raise EngineAnswerError(f"the answer's probabilities sum to {total}")
    return [value / total for value in values]


def decision_answer(
    question: PredicateQuestion | ChoiceQuestion | ScoreQuestion, answer: dict[str, Any]
) -> dict[str, Any]:
    """One answer in the Decisions API's shape, from the System One answer to it."""
    named: dict[str, Any] = {"name": question.name} if question.name is not None else {}
    if isinstance(question, PredicateQuestion):
        if not isinstance(answer.get("noul"), (int, float)):
            raise EngineAnswerError(f"the answer carries no noul probability: {answer!r}")
        return {**named, "type": "predicate", "probability": float(answer["noul"])}
    if isinstance(question, ChoiceQuestion):
        probabilities = _probabilities(answer, [option_id(choice) for choice in question.choices])
        best = max(range(len(probabilities)), key=probabilities.__getitem__)
        return {
            **named,
            "type": "choice",
            "choice": question.choices[best].value,
            "confidence": probabilities[best],
            "probabilities": [
                {"value": choice.value, "probability": probability}
                for choice, probability in zip(question.choices, probabilities, strict=True)
            ],
        }
    probabilities = _probabilities(answer, [str(index) for index in range(len(question.levels))])
    best = max(range(len(probabilities)), key=probabilities.__getitem__)
    return {
        **named,
        "type": "score",
        "score": sum(index * probability for index, probability in enumerate(probabilities)),
        "confidence": probabilities[best],
        "probabilities": [
            {"label": level.label, "value": index, "probability": probability}
            for index, (level, probability) in enumerate(zip(question.levels, probabilities, strict=True))
        ],
    }


def decisions_response(request: DecisionRequest, engine_answer: Any) -> dict[str, Any]:
    if not isinstance(engine_answer, dict) or not isinstance(engine_answer.get("answers"), dict):
        raise EngineAnswerError(f"the engine's answer has no answers map: {str(engine_answer)[:500]}")
    answers = []
    for index, question in enumerate(request.questions):
        answer = engine_answer["answers"].get(question_id(index))
        if not isinstance(answer, dict):
            raise EngineAnswerError(f"the engine's answer has no answer to question {index}")
        try:
            answers.append(decision_answer(question, answer))
        except EngineAnswerError as error:
            label = f"question {index}" + (f" ({question.name!r})" if question.name else "")
            raise EngineAnswerError(f"{label}: {error}") from error
    usage = engine_answer.get("usage") if isinstance(engine_answer.get("usage"), dict) else {}
    input_tokens = int(usage.get("input_tokens", 0))
    return {
        "model": request.model,
        "answers": answers,
        "usage": {
            "input_tokens": input_tokens,
            "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
            "output_tokens": 0,
            "output_tokens_details": {"reasoning_tokens": 0},
            "total_tokens": input_tokens,
        },
    }


# --- the app ----------------------------------------------------------------------------

_client: httpx.AsyncClient | None = None


def _engine_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(
            base_url=os.environ.get("DECISIONS_ENGINE_URL", "http://127.0.0.1:8081"),
            timeout=httpx.Timeout(ENGINE_TIMEOUT_SECONDS),
        )
    return _client


def _error(status: int, message: str, error_type: str) -> JSONResponse:
    """An error in the OpenAI shape, the message complete."""
    return JSONResponse(
        {"error": {"message": message, "type": error_type, "param": None, "code": error_type}},
        status_code=status,
    )


async def decisions(request: Request) -> Response:
    """``POST /v1/decisions``, answered through one System One request, or refused with the reason."""
    try:
        payload = json.loads(await request.body())
    except ValueError as error:
        return _error(400, f"The request body is not JSON ({error})", "invalid_request_error")
    try:
        decision_request = parse_decision_request(payload)
    except ValueError as error:
        return _error(400, str(error), "invalid_request_error")
    try:
        reply = await _engine_client().post(SYSTEMONE_PATH, json=systemone_request(decision_request))
    except httpx.HTTPError as error:
        logger.warning("A decision request could not reach the engine (%s): %s", type(error).__name__, error)
        return _error(
            502,
            f"The decision request could not reach the model's engine ({type(error).__name__}): {error}",
            "server_error",
        )
    body = reply.content.decode("utf-8", errors="replace")[:2000]
    if reply.status_code in (400, 422):
        # The engine refused what the request asks (an option name, a state too long for
        # the questions and images): the client's request, with the engine's reason.
        return _error(400, f"The model refused the decision request: {body}", "invalid_request_error")
    if reply.status_code >= 400:
        return _error(502, f"The model answered HTTP {reply.status_code}: {body}", "server_error")
    try:
        return JSONResponse(decisions_response(decision_request, reply.json()))
    except (ValueError, EngineAnswerError) as error:
        logger.warning("A decision answer is unusable: %s", error)
        return _error(502, f"The model's answer is unusable: {error}", "server_error")


async def forward(request: Request) -> Response:
    """Any other request, to the engine as it is, and its answer back as it is."""
    headers = {key: value for key, value in request.headers.items() if key.lower() not in _HOP_HEADERS}
    try:
        reply = await _engine_client().request(
            request.method,
            request.url.path,
            params=request.query_params,
            headers=headers,
            content=await request.body(),
        )
    except httpx.HTTPError as error:
        return _error(502, f"The model's engine is not reachable ({type(error).__name__}): {error}", "server_error")
    reply_headers = {key: value for key, value in reply.headers.items() if key.lower() not in _HOP_HEADERS | {"content-encoding"}}
    return Response(reply.content, status_code=reply.status_code, headers=reply_headers)


_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]

app = Starlette(
    routes=[
        Route(DECISIONS_PATH, decisions, methods=["POST"]),
        Route("/{path:path}", forward, methods=_METHODS),
    ]
)
