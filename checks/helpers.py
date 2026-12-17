import re


def csrf(client):
    page = client.get("/login")
    match = re.search(rb'name="csrf_token" value="([a-f0-9]+)"', page.data)
    assert match, "Expected a CSRF-protected login form"
    return match.group(1).decode()


def login(client, username):
    return client.post("/lab/login", data={
        "role": username,
        "csrf_token": csrf(client),
    })


def register_learner(client, username="learner-one"):
    return client.post("/account/register", data={"username": username, "password": "test-only-password-123", "csrf_token": csrf(client)})


def learner_login(client, username="learner-one", password="test-only-password-123"):
    return client.post("/account/login", data={"username": username, "password": password, "csrf_token": csrf(client)})
