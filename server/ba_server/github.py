"""GitHub (grile-zilnice, tichetul 08; ADR 0007): ce face serverul cu un PR de lot, prin clientul HTTP injectabil.

Tokenul (`DELIVERY_GITHUB_TOKEN`) are drept doar pe acest repo (conținut și PR-uri) și stă în antetul `Authorization`, niciodată
în adresă. Erorile poartă coduri fixe (metoda și codul HTTP), fără adrese, antete sau corpuri: nu ajung tokenul sau textul
răspunsului în jurnale.

Sursele (docs.github.com/en/rest, citite pe 2026-12-14): `GET /repos/{o}/{r}/pulls/{n}` (`state`, `merged`, `head.ref`);
`GET /repos/{o}/{r}/contents/{path}?ref=` (`sha`-ul blobului); `DELETE /repos/{o}/{r}/contents/{path}` (`message`, `sha`, `branch`);
`PUT /repos/{o}/{r}/pulls/{n}/merge` (`merge_method`: `merge` | `squash` | `rebase`, `commit_title`; 405 = nu se poate îmbina,
409 = `sha` nepotrivit); `PATCH /repos/{o}/{r}/pulls/{n}` cu `state: closed`.
"""
from __future__ import annotations

import urllib.parse
from typing import Any

from .http_client import HttpClient, HttpError

API = "https://api.github.com"
TIMEOUT_S = 15.0


class GitHubError(Exception):
    """O cerere către GitHub n-a mers. Mesajul e un cod fix (`merge: refused (HTTP 405)`), fără token sau adresă."""

    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


class GitHub:
    def __init__(self, http: HttpClient, token: str, repo: str):
        self._http, self._token, self._repo = http, token, repo

    def _call(self, what: str, method: str, path: str, payload: dict[str, Any] | None = None, ok: tuple[int, ...] = (200,)) -> Any:
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "ba-quizz-learn-server",  # GitHub refuză cererile fără User-Agent
        }
        try:
            res = self._http.request_json(method, f"{API}/repos/{self._repo}{path}", headers, payload, TIMEOUT_S)
        except HttpError:
            raise GitHubError(f"{what}: unreachable") from None
        if res.status not in ok:
            raise GitHubError(f"{what}: refused (HTTP {res.status})", res.status)
        return res.body

    def pr(self, number: int) -> dict[str, Any]:
        """`{"state": "open" | "closed", "merged": bool, "branch": str}` al unui PR."""
        body = self._call("pr", "GET", f"/pulls/{int(number)}")
        head = body.get("head") if isinstance(body, dict) else None
        if not isinstance(body, dict) or not isinstance(head, dict) or not isinstance(head.get("ref"), str):
            raise GitHubError("pr: unexpected response")
        return {"state": body.get("state"), "merged": bool(body.get("merged")), "branch": head["ref"]}

    def has_file(self, path: str, branch: str) -> bool:
        """Fișierul există pe ramura dată (`GET contents`: 404 = nu există). Alt eșec ridică `GitHubError`."""
        ref = urllib.parse.quote(branch, safe="")
        try:
            self._call("contents", "GET", "/contents/" + urllib.parse.quote(path, safe="/") + f"?ref={ref}")
        except GitHubError as err:
            if err.status == 404:
                return False
            raise
        return True

    def delete_files(self, paths: list[str], branch: str, message: str) -> None:
        """Șterge fișierele de pe ramura PR-ului, câte un commit pe fișier. Un fișier care nu mai există (404) e deja șters
        (la primirea lotului s-a verificat că fiecare fișier al itemilor era pe ramură: `has_file`, în `batch.receive`)."""
        ref = urllib.parse.quote(branch, safe="")
        for path in paths:
            url = "/contents/" + urllib.parse.quote(path, safe="/")
            try:
                found = self._call("contents", "GET", f"{url}?ref={ref}")
            except GitHubError as err:
                if err.status == 404:
                    continue
                raise
            sha = found.get("sha") if isinstance(found, dict) else None
            if not isinstance(sha, str):
                raise GitHubError("contents: unexpected response")
            self._call("delete", "DELETE", url, {"message": message, "sha": sha, "branch": branch})

    def merge(self, number: int, title: str) -> None:
        """Merge cu commit de merge (`merge_method: merge`), ca la PR-urile de până acum."""
        self._call("merge", "PUT", f"/pulls/{int(number)}/merge", {"merge_method": "merge", "commit_title": title})

    def close(self, number: int) -> None:
        self._call("close", "PATCH", f"/pulls/{int(number)}", {"state": "closed"})
