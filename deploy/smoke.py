import json
import urllib.error
import urllib.request


def request(path, method="GET", data=None):
    req = urllib.request.Request(
        "http://localhost:8000" + path, method=method, data=data,
        headers={"Content-Type": "application/json"},
    )
    return urllib.request.urlopen(req, timeout=5)


with request("/") as response:
    html = response.read().decode()
    assert "<title>Familiens ønskeliste</title>" in html
with request("/eksempel-navn") as response:
    assert response.read().decode() == html
with request("/manifest.webmanifest") as response:
    assert json.load(response)["start_url"] == "/"
with request("/sw.js") as response:
    assert b"BUILD_VERSION" in response.read()
with request("/api/session/") as response:
    session = json.load(response)
    assert session["admin"] is False and session["csrfToken"]
with request("/api/people/") as response:
    assert isinstance(json.load(response), list)
with request("/api/wishes/") as response:
    assert isinstance(json.load(response), list)
try:
    request("/api/people/", method="POST", data=b'{"name":"Smoke test"}')
except urllib.error.HTTPError as error:
    assert error.code == 403
else:
    raise AssertionError("Guest update must require an admin session")
