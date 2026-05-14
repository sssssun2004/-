"""
NeuralFlow AI平台 单元测试
覆盖：认证、模型管理、训练任务、部署管理、系统信息核心接口
"""
import pytest
from fastapi.testclient import TestClient

# conftest.py 已经设置好测试环境
from app.api import app

client = TestClient(app)

# ─────────────────────────────────────────
# 工具函数
# ─────────────────────────────────────────

def get_token(username="admin", password="admin123"):
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, f"登录失败: {resp.text}"
    return resp.json()["access_token"]

def auth(token):
    return {"Authorization": f"Bearer {token}"}


# ─────────────────────────────────────────
# 认证模块
# ─────────────────────────────────────────

class TestAuth:
    def test_login_success(self):
        resp = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
        assert resp.status_code == 200
        assert "access_token" in resp.json()
        assert resp.json()["token_type"] == "bearer"

    def test_login_wrong_password(self):
        resp = client.post("/api/auth/login", json={"username": "admin", "password": "wrongpass"})
        assert resp.status_code == 401

    def test_login_nonexistent_user(self):
        resp = client.post("/api/auth/login", json={"username": "nobody", "password": "pass"})
        assert resp.status_code == 401

    def test_get_me_authenticated(self):
        token = get_token()
        resp = client.get("/api/auth/me", headers=auth(token))
        assert resp.status_code == 200
        assert resp.json()["username"] == "admin"

    def test_get_me_unauthenticated(self):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401

    def test_invalid_token(self):
        resp = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
        assert resp.status_code == 401


# ─────────────────────────────────────────
# 模型管理
# ─────────────────────────────────────────

class TestModels:
    def setup_method(self):
        self.token = get_token()
        self.h = auth(self.token)

    def _create_model(self, name="TestModel"):
        return client.post("/api/models", json={
            "name": name,
            "description": "test",
            "model_type": "classification",
            "framework": "pytorch"
        }, headers=self.h)

    def test_create_model(self):
        resp = self._create_model()
        assert resp.status_code in (200, 201)
        assert resp.json()["name"] == "TestModel"
        assert resp.json()["status"] == "draft"

    def test_list_models(self):
        self._create_model("M1")
        self._create_model("M2")
        resp = client.get("/api/models", headers=self.h)
        assert resp.status_code == 200
        assert len(resp.json()) >= 2

    def test_get_model_by_id(self):
        model_id = self._create_model("M3").json()["id"]
        resp = client.get(f"/api/models/{model_id}", headers=self.h)
        assert resp.status_code == 200
        assert resp.json()["id"] == model_id

    def test_get_nonexistent_model(self):
        resp = client.get("/api/models/99999", headers=self.h)
        assert resp.status_code == 404

    def test_update_model(self):
        model_id = self._create_model("M4").json()["id"]
        resp = client.put(f"/api/models/{model_id}", json={
            "name": "M4-updated", "description": "updated", "model_type": "classification", "framework": "pytorch"
        }, headers=self.h)
        assert resp.status_code == 200
        assert resp.json()["name"] == "M4-updated"

    def test_delete_model(self):
        model_id = self._create_model("M5").json()["id"]
        resp = client.delete(f"/api/models/{model_id}", headers=self.h)
        assert resp.status_code == 200
        assert client.get(f"/api/models/{model_id}", headers=self.h).status_code == 404

    def test_unauthenticated_access(self):
        resp = client.get("/api/models")
        assert resp.status_code == 401


# ─────────────────────────────────────────
# 训练任务
# ─────────────────────────────────────────

class TestTraining:
    def setup_method(self):
        self.token = get_token()
        self.h = auth(self.token)
        model = client.post("/api/models", json={
            "name": "TrainModel", "description": "", "model_type": "classification", "framework": "pytorch"
        }, headers=self.h).json()
        self.model_id = model["id"]

    def _create_model(self, name):
        """创建独立模型用于多任务测试"""
        return client.post("/api/models", json={
            "name": name, "description": "", "model_type": "classification", "framework": "pytorch"
        }, headers=self.h).json()["id"]

    def _create_task(self, model_id=None, name="Task1"):
        mid = model_id or self.model_id
        return client.post(f"/api/models/{mid}/train", json={
            "name": name,
            "model_id": mid,
            "total_epochs": 5,
            "gpu_count": 1
        }, headers=self.h)

    def test_create_task(self):
        resp = self._create_task()
        assert resp.status_code in (200, 201)
        assert resp.json()["status"] == "pending"

    def test_list_tasks(self):
        # 为不同模型创建任务，避免"已有进行中任务"限制
        mid1 = self._create_model("ListModel1")
        mid2 = self._create_model("ListModel2")
        self._create_task(mid1, "T1")
        self._create_task(mid2, "T2")
        resp = client.get("/api/tasks", headers=self.h)
        assert resp.status_code == 200
        assert len(resp.json()) >= 2

    def test_get_task_by_id(self):
        task_id = self._create_task().json()["task_id"]
        resp = client.get(f"/api/tasks/{task_id}", headers=self.h)
        assert resp.status_code == 200
        assert resp.json()["task_id"] == task_id

    def test_stop_task(self):
        task_id = self._create_task().json()["task_id"]
        resp = client.post(f"/api/tasks/{task_id}/stop", headers=self.h)
        assert resp.status_code == 200

    def test_delete_stopped_task(self):
        task_id = self._create_task().json()["task_id"]
        client.post(f"/api/tasks/{task_id}/stop", headers=self.h)
        resp = client.delete(f"/api/tasks/{task_id}", headers=self.h)
        assert resp.status_code == 200


# ─────────────────────────────────────────
# 系统信息
# ─────────────────────────────────────────

class TestSystem:
    def setup_method(self):
        self.h = auth(get_token())

    def test_system_info_structure(self):
        resp = client.get("/api/system/info", headers=self.h)
        assert resp.status_code == 200
        data = resp.json()
        assert "counts" in data
        assert "system_health" in data
        assert "active" in data

    def test_system_health_is_healthy(self):
        resp = client.get("/api/system/info", headers=self.h)
        health = resp.json()["system_health"]
        assert health["api"] == "healthy"
        assert health["database"] == "healthy"

    def test_counts_fields(self):
        resp = client.get("/api/system/info", headers=self.h)
        counts = resp.json()["counts"]
        for key in ("models", "tasks", "deployments", "workflows"):
            assert key in counts


# ─────────────────────────────────────────
# 数据集上传
# ─────────────────────────────────────────

class TestDatasetUpload:
    def setup_method(self):
        self.token = get_token()
        self.h = auth(self.token)

    def test_upload_invalid_format(self):
        """上传非CSV文件应返回400"""
        resp = client.post(
            "/api/datasets/upload",
            files={"file": ("readme.txt", b"hello world", "text/plain")},
            headers=self.h
        )
        assert resp.status_code == 400

    def test_upload_valid_csv(self):
        """上传有效CSV应返回200并包含行数、列名等元数据"""
        csv_bytes = b"col1,col2,label\n1.0,2.0,A\n3.0,4.0,B\n5.0,6.0,A\n"
        resp = client.post(
            "/api/datasets/upload",
            files={"file": ("data.csv", csv_bytes, "text/csv")},
            headers=self.h
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["rows"] == 3
        assert data["label_column"] == "label"
        assert len(data["feature_columns"]) == 2

    def test_upload_requires_auth(self):
        """未认证时上传应返回401"""
        csv_bytes = b"a,b\n1,2\n"
        resp = client.post(
            "/api/datasets/upload",
            files={"file": ("data.csv", csv_bytes, "text/csv")}
        )
        assert resp.status_code == 401

    def test_sample_dataset_download(self):
        """示例数据集接口应返回CSV内容"""
        resp = client.get("/api/datasets/sample", headers=self.h)
        assert resp.status_code == 200
        assert "text/csv" in resp.headers.get("content-type", "")
        lines = resp.text.strip().split("\n")
        assert lines[0] == "sepal_length,sepal_width,petal_length,petal_width,species"
        assert len(lines) == 151  # 1 header + 150 data rows


# ─────────────────────────────────────────
# 推理接口
# ─────────────────────────────────────────

class TestPredict:
    def setup_method(self):
        self.token = get_token()
        self.h = auth(self.token)

    def test_predict_nonexistent_deployment(self):
        """对不存在的部署发起推理应返回404"""
        resp = client.post(
            "/api/deployments/DEP-NOTEXIST-00000000/predict",
            json={"features": [5.1, 3.5, 1.4, 0.2]},
            headers=self.h
        )
        assert resp.status_code == 404

    def test_predict_no_model_weights(self):
        """running状态但无权重文件的部署发起推理应返回400"""
        from tests.conftest import TestingSessionLocal
        from app.models import Deployment as Dep, User as U
        import uuid

        # 创建测试模型
        model_resp = client.post("/api/models", json={
            "name": "PredictTest", "description": "",
            "model_type": "classification", "framework": "pytorch"
        }, headers=self.h)
        model_id = model_resp.json()["id"]

        # 手动插入一个 running 的 deployment（绕过后台任务）
        db = TestingSessionLocal()
        user = db.query(U).filter(U.username == "admin").first()
        dep_id = f"DEP-TEST-{uuid.uuid4().hex[:8].upper()}"
        dep = Dep(
            deployment_id=dep_id, name="TestDep", model_id=model_id,
            user_id=user.id, status="running", replicas=1, port=8000
        )
        db.add(dep)
        db.commit()
        db.close()

        resp = client.post(
            f"/api/deployments/{dep_id}/predict",
            json={"features": [5.1, 3.5, 1.4, 0.2]},
            headers=self.h
        )
        assert resp.status_code == 400
        assert "权重文件" in resp.json()["detail"]
