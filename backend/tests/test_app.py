import os
import tempfile
import unittest

from app import create_app


class TodoServiceTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test.db")
        self.app = create_app({"TESTING": True, "DATABASE": self.db_path})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_backend_index(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["service"], "todo-backend")
        self.assertEqual(payload["mode"], "api-behind-nginx")
        self.assertTrue(any(item["path"] == "/api/todos/create" for item in payload["endpoints"]))
        self.assertEqual(payload["docs"], "/api/docs")

    def test_openapi_endpoints(self):
        docs_response = self.client.get("/api/docs")
        self.assertEqual(docs_response.status_code, 200)
        self.assertIn("text/html", docs_response.content_type)
        self.assertIn("SwaggerUIBundle", docs_response.get_data(as_text=True))

        spec_response = self.client.get("/api/openapi.json")
        self.assertEqual(spec_response.status_code, 200)
        spec = spec_response.get_json()
        self.assertEqual(spec["openapi"], "3.1.0")
        self.assertIn("/api/todos/create", spec["paths"])
        self.assertIn("/api/todos/{todo_id}/status", spec["paths"])

    def test_health_check(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_crud_flow(self):
        create_response = self.client.post("/api/todos/create", json={"title": "学习前后端分离"})
        self.assertEqual(create_response.status_code, 201)
        created = create_response.get_json()
        self.assertEqual(created["title"], "学习前后端分离")
        self.assertFalse(created["completed"])

        todo_id = created["id"]

        list_response = self.client.get("/api/todos/list")
        self.assertEqual(list_response.status_code, 200)
        listed = list_response.get_json()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["id"], todo_id)

        update_response = self.client.put(
            f"/api/todos/{todo_id}/content", json={"title": "学习前后端分离部署"}
        )
        self.assertEqual(update_response.status_code, 200)
        updated = update_response.get_json()
        self.assertEqual(updated["title"], "学习前后端分离部署")

        status_response = self.client.put(
            f"/api/todos/{todo_id}/status", json={"completed": True}
        )
        self.assertEqual(status_response.status_code, 200)
        status_updated = status_response.get_json()
        self.assertTrue(status_updated["completed"])

        get_response = self.client.get(f"/api/todos/{todo_id}/detail")
        self.assertEqual(get_response.status_code, 200)
        fetched = get_response.get_json()
        self.assertEqual(fetched["id"], todo_id)

        delete_response = self.client.delete(f"/api/todos/{todo_id}/delete")
        self.assertEqual(delete_response.status_code, 200)

        missing_response = self.client.get(f"/api/todos/{todo_id}/detail")
        self.assertEqual(missing_response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
