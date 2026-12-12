import re

from locust import HttpUser, between, task


class StudentReadWorkload(HttpUser):
    """Ordinary-read workload for NFR-01 after seed-demo has run."""
    wait_time = between(0.2, 1.0)

    def on_start(self):
        login_page = self.client.get("/auth/login")
        token = re.search(r'name="csrf_token"[^>]*value="([^"]+)', login_page.text)
        self.client.post("/auth/login", data={"email": "eligible.student@cpms.local", "password": "DemoPass!2026", "csrf_token": token.group(1) if token else ""})

    @task(3)
    def dashboard(self):
        self.client.get("/student/dashboard", name="/student/dashboard")

    @task(2)
    def drives(self):
        self.client.get("/student/drives", name="/student/drives")

    @task(1)
    def applications(self):
        self.client.get("/student/applications", name="/student/applications")
