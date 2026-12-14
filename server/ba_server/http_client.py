"""Clientul HTTP al serverului, pentru apeluri către alte servicii (Gemini).

E injectabil: ruterele cer `Depends(get_http)`, iar testele pun un fals în loc
(`app.dependency_overrides[get_http] = lambda: fake`). Implicit: `urllib` din
biblioteca standard, ca pachetul Lambda să rămână mic (fără `httpx`).
"""
from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol


class HttpError(Exception):
    """Nu s-a putut ajunge la serviciu (rețea, DNS, timp depășit). Nu poartă adrese sau antete."""


@dataclass(frozen=True)
class HttpResponse:
    status: int
    # Corpul JSON, sau None dacă nu era JSON.
    body: Any = None


class HttpClient(Protocol):
    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, Any], timeout: float) -> HttpResponse: ...

    def request_json(self, method: str, url: str, headers: dict[str, str], payload: dict[str, Any] | None, timeout: float) -> HttpResponse:
        """GET, PUT, PATCH sau DELETE (și POST), cu corp JSON opțional (GitHub cere corp la DELETE pe conținut).
        Același contract ca `post_json`: răspunsul cu orice cod HTTP se întoarce, doar rețeaua căzută ridică `HttpError`."""
        ...


class UrllibClient:
    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, Any], timeout: float) -> HttpResponse:
        return self.request_json("POST", url, headers, payload, timeout)

    def request_json(self, method: str, url: str, headers: dict[str, str], payload: dict[str, Any] | None, timeout: float) -> HttpResponse:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        hdrs = {"content-type": "application/json", **headers} if data is not None else dict(headers)
        req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return HttpResponse(res.status, _parse(res.read()))
        except urllib.error.HTTPError as err:
            return HttpResponse(err.code, _parse(err.read()))
        except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException) as err:
            # Fără textul erorii în mesaj: ar putea purta adresa cererii.
            raise HttpError(type(err).__name__) from None


def _parse(raw: bytes) -> Any:
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None


_default = UrllibClient()


def get_http() -> HttpClient:
    return _default
