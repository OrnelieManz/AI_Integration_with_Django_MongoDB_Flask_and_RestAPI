import json
import re
import secrets
import subprocess
import time
from http.cookiejar import CookieJar
from urllib.error import URLError
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

BASE_URL = "http://127.0.0.1:8000"
COMPOSE = ["docker", "compose", "-f", "server/database/docker-compose.yml"]
cookies = CookieJar()
client = build_opener(ProxyHandler({}), HTTPCookieProcessor(cookies))


def compose(*args):
    return subprocess.check_output([*COMPOSE, *args], text=True, timeout=90).strip()


def request(path, payload=None):
    headers = {}
    if payload is not None:
        headers = {
            "Content-Type": "application/json",
            "X-CSRFToken": next(cookie.value for cookie in cookies if cookie.name == "csrftoken"),
        }
    data = json.dumps(payload).encode() if payload is not None else None
    with client.open(Request(BASE_URL + path, data=data, headers=headers), timeout=5) as response:
        return response.read()


def wait_for_json(path, field):
    deadline = time.monotonic() + 90
    while True:
        try:
            document = json.loads(request(path))
            value = document.get(field)
            if isinstance(value, list):
                return value
        except (URLError, TimeoutError, ValueError):
            pass
        if time.monotonic() >= deadline:
            raise RuntimeError(f"Timed out waiting for {path}")
        time.sleep(2)


def check_published_ports():
    for name in ("django", "api", "mongo_db", "sentiment"):
        container = compose("ps", "-q", name)
        if not container:
            raise RuntimeError(f"{name} has no running container")
        ports = json.loads(subprocess.check_output(
            ["docker", "inspect", "--format", "{{json .NetworkSettings.Ports}}", container],
            text=True, timeout=15,
        ))
        published = {port: bindings for port, bindings in ports.items() if bindings}
        expected = {"8000/tcp": [{"HostIp": "127.0.0.1", "HostPort": "8000"}]} if name == "django" else {}
        assert published == expected, f"Unexpected published ports for {name}: {published}"


def main():
    migration_id = compose("ps", "-a", "-q", "django_migrate")
    migration_state = subprocess.check_output(
        ["docker", "inspect", "--format", "{{.State.Status}} {{.State.ExitCode}}", migration_id],
        text=True, timeout=15,
    ).strip()
    assert migration_state == "exited 0", migration_state
    query = "/djangoapp/get_dealers"
    assert not wait_for_json(query, "dealers"), "The test database must be fresh"

    compose("exec", "-T", "api", "npm", "run", "seed:dealerships")
    dealers = wait_for_json(query, "dealers")
    ids = {dealer["id"] for dealer in dealers}
    assert ids and len(ids) == len(dealers)
    compose("exec", "-T", "api", "npm", "run", "seed:dealerships")
    repeated = wait_for_json(query, "dealers")
    assert len(repeated) == len(ids)
    assert {dealer["id"] for dealer in repeated} == ids
    check_published_ports()

    login_html = request("/login/")
    script = re.search(rb'<script[^>]+src="(/static/[^"]+\.js)"', login_html)
    assert script and request(script.group(1).decode()), "React JS could not be loaded"
    assert request("/static/admin/css/base.css"), "Admin CSS could not be loaded"

    request("/djangoapp/csrf")
    username = "compose-smoke-reviewer"
    registration = json.loads(request("/djangoapp/register", {
        "userName": username, "password": secrets.token_urlsafe(24),
        "firstName": "Synthetic", "lastName": "Reviewer", "email": "reviewer@example.test",
    }))
    assert registration.get("status") == "Authenticated"

    dealer = min(ids)
    review = {
        "dealership": dealer, "review": "Excellent service", "purchase": True,
        "purchase_date": "2026-01-01", "car_make": "Example", "car_model": "Example",
        "car_year": 2024,
    }
    result = json.loads(request("/djangoapp/add_review", review))
    saved = result.get("message")
    assert isinstance(saved, dict) and saved.get("name") == username, result
    assert saved.get("id") == 1, saved

    compose("restart", "api")
    wait_for_json(query, "dealers")
    reviews = wait_for_json(f"/djangoapp/reviews/dealer/{dealer}", "reviews")
    assert len(reviews) == 1, reviews
    reread = reviews[0]
    assert (reread["id"], reread["name"], reread["review"], reread["sentiment"]) == (
        saved["id"], username, review["review"], "positive",
    )
    print("Compose migrations, assets, port isolation, seeding, sentiment and review persistence passed.")


if __name__ == "__main__":
    main()
