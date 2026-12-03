PASSWORD = "password123"


def auth_headers(client, email="a@example.com"):
    client.post("/auth/register", json={"email": email, "password": PASSWORD})
    res = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def make_task(client, headers, title="Label images", **extra):
    res = client.post("/tasks", json={"title": title, **extra}, headers=headers)
    assert res.status_code == 201
    return res.json()


def move(client, headers, task_id, status, note=None):
    body = {"status": status}
    if note:
        body["review_note"] = note
    return client.patch(f"/tasks/{task_id}/status", json=body, headers=headers)


# ---------- auth ----------

def test_register_and_login(client):
    res = client.post("/auth/register", json={"email": "A@Example.com", "password": PASSWORD})
    assert res.status_code == 201
    assert res.json()["email"] == "a@example.com"
    assert "password" not in res.json() and "hashed_password" not in res.json()
    login = client.post("/auth/login", json={"email": "a@example.com", "password": PASSWORD})
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"


def test_duplicate_email_returns_409(client):
    client.post("/auth/register", json={"email": "a@example.com", "password": PASSWORD})
    res = client.post("/auth/register", json={"email": "a@example.com", "password": PASSWORD})
    assert res.status_code == 409


def test_short_password_returns_422(client):
    res = client.post("/auth/register", json={"email": "a@example.com", "password": "short"})
    assert res.status_code == 422


def test_wrong_password_returns_401(client):
    client.post("/auth/register", json={"email": "a@example.com", "password": PASSWORD})
    res = client.post("/auth/login", json={"email": "a@example.com", "password": "wrong-password"})
    assert res.status_code == 401


def test_me_requires_valid_token(client):
    assert client.get("/auth/me").status_code == 401
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/auth/me", headers=bad).status_code == 401
    assert client.get("/auth/me", headers=auth_headers(client)).status_code == 200


# ---------- tasks ----------

def test_tasks_require_auth(client):
    assert client.get("/tasks").status_code == 401
    assert client.post("/tasks", json={"title": "x"}).status_code == 401


def test_create_and_get_task(client):
    headers = auth_headers(client)
    task = make_task(client, headers, priority="high")
    assert task["status"] == "todo"
    assert task["priority"] == "high"
    res = client.get(f"/tasks/{task['id']}", headers=headers)
    assert res.status_code == 200
    assert res.json()["title"] == "Label images"


def test_empty_title_returns_422(client):
    headers = auth_headers(client)
    res = client.post("/tasks", json={"title": "   "}, headers=headers)
    assert res.status_code == 422


def test_list_pagination_filter_and_search(client):
    headers = auth_headers(client)
    for i in range(12):
        make_task(client, headers, title=f"Task {i}")
    first = client.get("/tasks?page=1&page_size=5", headers=headers).json()
    assert first["total"] == 12
    assert len(first["items"]) == 5
    last = client.get("/tasks?page=3&page_size=5", headers=headers).json()
    assert len(last["items"]) == 2
    found = client.get("/tasks?q=Task 7", headers=headers).json()
    assert found["total"] == 1
    none = client.get("/tasks?status=done", headers=headers).json()
    assert none["total"] == 0


def test_update_task_fields(client):
    headers = auth_headers(client)
    task = make_task(client, headers)
    res = client.patch(f"/tasks/{task['id']}", json={"title": "New title", "priority": "low"}, headers=headers)
    assert res.status_code == 200
    assert res.json()["title"] == "New title"
    assert res.json()["priority"] == "low"


def test_user_cannot_access_another_users_task(client):
    owner = auth_headers(client, "owner@example.com")
    other = auth_headers(client, "other@example.com")
    task = make_task(client, owner)
    assert client.get(f"/tasks/{task['id']}", headers=other).status_code == 404
    assert client.patch(f"/tasks/{task['id']}", json={"title": "Hacked"}, headers=other).status_code == 404
    assert client.delete(f"/tasks/{task['id']}", headers=other).status_code == 404
    assert client.get("/tasks", headers=other).json()["total"] == 0


def test_delete_task(client):
    headers = auth_headers(client)
    task = make_task(client, headers)
    assert client.delete(f"/tasks/{task['id']}", headers=headers).status_code == 204
    assert client.get(f"/tasks/{task['id']}", headers=headers).status_code == 404


# ---------- review workflow ----------

def test_full_workflow_to_done(client):
    headers = auth_headers(client)
    task = make_task(client, headers)
    for status in ["in_progress", "in_review", "done"]:
        res = move(client, headers, task["id"], status)
        assert res.status_code == 200
        assert res.json()["status"] == status


def test_invalid_transition_returns_400(client):
    headers = auth_headers(client)
    task = make_task(client, headers)
    assert move(client, headers, task["id"], "done").status_code == 400
    assert move(client, headers, task["id"], "in_review").status_code == 400


def test_sending_back_requires_review_note(client):
    headers = auth_headers(client)
    task = make_task(client, headers)
    move(client, headers, task["id"], "in_progress")
    move(client, headers, task["id"], "in_review")
    assert move(client, headers, task["id"], "in_progress").status_code == 400
    res = move(client, headers, task["id"], "in_progress", note="Missing labels on 3 images")
    assert res.status_code == 200
    assert res.json()["review_note"] == "Missing labels on 3 images"


def test_stats_counts_by_status(client):
    headers = auth_headers(client)
    a = make_task(client, headers, title="A")
    make_task(client, headers, title="B")
    move(client, headers, a["id"], "in_progress")
    stats = client.get("/tasks/stats", headers=headers).json()
    assert stats == {"todo": 1, "in_progress": 1, "in_review": 0, "done": 0, "total": 2}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
