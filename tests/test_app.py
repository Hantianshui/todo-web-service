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

    def test_health_check(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_index_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.content_type)
        page = response.get_data(as_text=True)
        self.assertIn("Todo 便利贴", page)
        self.assertIn("新增便利贴", page)

    def test_crud_flow(self):
        create_response = self.client.post("/todos", json={"title": "学习 Docker"})
        self.assertEqual(create_response.status_code, 201)
        created = create_response.get_json()
        self.assertEqual(created["title"], "学习 Docker")
        self.assertFalse(created["completed"])

        todo_id = created["id"]

        list_response = self.client.get("/todos")
        self.assertEqual(list_response.status_code, 200)
        listed = list_response.get_json()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["id"], todo_id)

        update_response = self.client.put(
            f"/todos/{todo_id}", json={"completed": True, "title": "学习 Docker 部署"}
        )
        self.assertEqual(update_response.status_code, 200)
        updated = update_response.get_json()
        self.assertTrue(updated["completed"])
        self.assertEqual(updated["title"], "学习 Docker 部署")

        get_response = self.client.get(f"/todos/{todo_id}")
        self.assertEqual(get_response.status_code, 200)
        fetched = get_response.get_json()
        self.assertEqual(fetched["id"], todo_id)

        delete_response = self.client.delete(f"/todos/{todo_id}")
        self.assertEqual(delete_response.status_code, 200)

        missing_response = self.client.get(f"/todos/{todo_id}")
        self.assertEqual(missing_response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
