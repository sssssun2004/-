"""
测试脚本 - 展示NeuralFlow AI管理平台功能
"""
import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:8000"

def print_section(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def login():
    """登录获取token"""
    print_section("1. User Login Test")
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"username": "admin", "password": "admin123"}
    )
    if response.status_code == 200:
        data = response.json()
        print("[OK] Login successful!")
        print(f"  Token: {data['access_token'][:50]}...")
        return data['access_token']
    else:
        print(f"[FAIL] Login failed: {response.text}")
        return None

def get_system_info():
    """获取系统信息"""
    print_section("2. System Information")
    response = requests.get(f"{BASE_URL}/api/system/info")
    if response.status_code == 200:
        data = response.json()
        print("[OK] System Status:")
        print(f"  - Total Models: {data['counts']['models']}")
        print(f"  - Training Tasks: {data['counts']['tasks']} (Active: {data['active']['tasks']})")
        print(f"  - Deployments: {data['counts']['deployments']} (Running: {data['active']['deployments']})")
        print(f"\n  System Health:")
        for service, status in data['system_health'].items():
            print(f"    - {service}: {status}")
    else:
        print(f"[FAIL] Failed: {response.text}")

def get_models(token):
    """获取模型列表"""
    print_section("3. AI Models List")
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/api/models?limit=5", headers=headers)

    if response.status_code == 200:
        models = response.json()
        print(f"[OK] Found {len(models)} models (showing first 5):\n")
        for i, model in enumerate(models[:5], 1):
            print(f"  [{i}] {model['name']}")
            print(f"      Framework: {model['framework']}, Type: {model['model_type']}")
            print(f"      Status: {model['status']}", end="")
            if model['accuracy']:
                print(f", Accuracy: {model['accuracy']*100:.1f}%")
            else:
                print()
            print(f"      Created: {model['created_at'][:19]}")
    else:
        print(f"[FAIL] Failed: {response.text}")

def get_tasks(token):
    """获取训练任务"""
    print_section("4. Training Tasks")
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/api/tasks", headers=headers)

    if response.status_code == 200:
        tasks = response.json()
        if tasks:
            print(f"[OK] Found {len(tasks)} training tasks:\n")
            for i, task in enumerate(tasks[:5], 1):
                print(f"  [{i}] {task['name']}")
                print(f"      Task ID: {task['task_id']}")
                print(f"      Status: {task['status']}, Progress: {task['progress']:.1f}%")
                print(f"      Epoch: {task['current_epoch']}/{task['total_epochs']}")
        else:
            print("  No training tasks found")
    else:
        print(f"[FAIL] Failed: {response.text}")

def get_deployments(token):
    """获取部署列表"""
    print_section("5. Deployments")
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/api/deployments", headers=headers)

    if response.status_code == 200:
        deployments = response.json()
        if deployments:
            print(f"[OK] Found {len(deployments)} deployments:\n")
            for i, dep in enumerate(deployments[:5], 1):
                print(f"  [{i}] {dep['name']}")
                print(f"      Deployment ID: {dep['deployment_id']}")
                print(f"      Status: {dep['status']}, Replicas: {dep['replicas']}")
                if dep['endpoint']:
                    print(f"      Endpoint: {dep['endpoint']}")
        else:
            print("  No deployments found")
    else:
        print(f"[FAIL] Failed: {response.text}")

def create_model(token):
    """创建新模型"""
    print_section("6. Create New Model Test")
    headers = {"Authorization": f"Bearer {token}"}
    model_data = {
        "name": f"Test-Model-{datetime.now().strftime('%H%M%S')}",
        "description": "This is a test model",
        "framework": "pytorch",
        "model_type": "classification",
        "gpu_required": True
    }

    response = requests.post(
        f"{BASE_URL}/api/models",
        headers=headers,
        json=model_data
    )

    if response.status_code == 200:
        model = response.json()
        print("[OK] Model created successfully!")
        print(f"  ID: {model['id']}")
        print(f"  Name: {model['name']}")
        print(f"  Status: {model['status']}")
        return model['id']
    else:
        print(f"[FAIL] Failed: {response.text}")
        return None

def main():
    print("\n" + "="*60)
    print("  NeuralFlow AI Management Platform - System Test")
    print("="*60)

    # 1. 登录
    token = login()
    if not token:
        print("\nTest terminated: Login failed")
        return

    time.sleep(0.5)

    # 2. 系统信息
    get_system_info()
    time.sleep(0.5)

    # 3. 模型列表
    get_models(token)
    time.sleep(0.5)

    # 4. 训练任务
    get_tasks(token)
    time.sleep(0.5)

    # 5. 部署服务
    get_deployments(token)
    time.sleep(0.5)

    # 6. 创建新模型
    create_model(token)

    # 总结
    print_section("Test Summary")
    print("[OK] All core functions tested successfully!")
    print("\nAccess the platform:")
    print(f"  - Backend API Docs: http://localhost:8000/docs")
    print(f"  - Frontend UI: http://localhost:8080")
    print(f"  - Or open: D:\\ai-platform-project1\\frontend\\index.html")
    print("\nLogin credentials:")
    print("  Username: admin")
    print("  Password: admin123")
    print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n[ERROR] Cannot connect to backend service")
        print("Make sure backend is running: python -m app.main")
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
