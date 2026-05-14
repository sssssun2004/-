"""
创建测试数据脚本
用于生成论文截图所需的演示数据
"""
import requests
import time
import sys

BASE_URL = "http://localhost:8000/api"

def login():
    resp = requests.post(f"{BASE_URL}/auth/login", json={
        "username": "admin",
        "password": "admin123"
    })
    if resp.status_code == 200:
        token = resp.json()["access_token"]
        print("[OK] 登录成功")
        return token
    else:
        print(f"[FAIL] 登录失败: {resp.text}")
        return None

def create_models(token):
    headers = {"Authorization": f"Bearer {token}"}
    models = [
        {
            "name": "鸢尾花分类模型-随机森林",
            "description": "基于随机森林算法的鸢尾花品种分类模型，使用iris数据集训练",
            "model_type": "classification",
            "framework": "pytorch",
            "version": "1.0.0"
        },
        {
            "name": "葡萄酒分类模型-梯度提升",
            "description": "基于梯度提升树的葡萄酒品质分类模型，使用wine数据集训练",
            "model_type": "classification",
            "framework": "pytorch",
            "version": "1.0.0"
        },
        {
            "name": "乳腺癌诊断模型-SVM",
            "description": "基于支持向量机的乳腺癌良恶性诊断模型，使用breast_cancer数据集训练",
            "model_type": "classification",
            "framework": "sklearn",
            "version": "1.0.0"
        },
        {
            "name": "糖尿病预测模型-RF回归",
            "description": "基于随机森林回归算法的糖尿病病情进展预测模型",
            "model_type": "classification",
            "framework": "sklearn",
            "version": "1.0.0"
        },
        {
            "name": "鸢尾花分类模型-KNN",
            "description": "基于K近邻算法的鸢尾花品种分类模型",
            "model_type": "classification",
            "framework": "sklearn",
            "version": "1.0.0"
        },
        {
            "name": "葡萄酒分类模型-MLP",
            "description": "基于多层感知机的葡萄酒品质分类模型",
            "model_type": "classification",
            "framework": "sklearn",
            "version": "1.0.0"
        }
    ]

    model_ids = []
    for model_data in models:
        resp = requests.post(f"{BASE_URL}/models", json=model_data, headers=headers)
        if resp.status_code == 200:
            model_id = resp.json()["id"]
            model_ids.append(model_id)
            print(f"[OK] 创建模型: {model_data['name']} (ID: {model_id})")
        else:
            # 尝试不带framework约束的字段
            print(f"[FAIL] 创建模型失败: {model_data['name']} -> {resp.text[:200]}")

    return model_ids

def create_models_v2(token):
    """尝试直接查看API接受的framework值"""
    headers = {"Authorization": f"Bearer {token}"}

    # 先查一下现有模型的framework字段
    resp = requests.get(f"{BASE_URL}/models", headers=headers)
    if resp.status_code == 200:
        data = resp.json()
        models = data.get("models", data) if isinstance(data, dict) else data
        if models:
            print(f"[INFO] 现有模型示例: {models[0]}")
    return []

def get_allowed_frameworks(token):
    """通过发送测试请求找出允许的framework值"""
    headers = {"Authorization": f"Bearer {token}"}
    test_frameworks = ["pytorch", "tensorflow", "sklearn", "scikit-learn", "onnx", "keras", "mxnet", "other"]
    allowed = []
    for fw in test_frameworks:
        resp = requests.post(f"{BASE_URL}/models", json={
            "name": f"test_{fw}",
            "description": "test",
            "model_type": "classification",
            "framework": fw,
            "version": "1.0.0"
        }, headers=headers)
        if resp.status_code == 200:
            allowed.append(fw)
            model_id = resp.json()["id"]
            # 删除测试模型
            requests.delete(f"{BASE_URL}/models/{model_id}", headers=headers)
    return allowed

def main():
    print("=" * 60)
    print("开始创建测试数据...")
    print("=" * 60)

    token = login()
    if not token:
        return

    headers = {"Authorization": f"Bearer {token}"}

    # 先检查允许的framework值
    print("\n检查API支持的framework值...")
    allowed_fw = get_allowed_frameworks(token)
    print(f"允许的framework: {allowed_fw}")

    if not allowed_fw:
        print("[FAIL] 没有找到允许的framework，请检查API")
        return

    fw = allowed_fw[0]  # 使用第一个允许的值

    print("\n" + "=" * 60)
    print("创建模型...")
    print("=" * 60)

    models_data = [
        ("鸢尾花分类模型-随机森林", "基于随机森林算法的鸢尾花品种分类模型，使用iris数据集训练", "classification"),
        ("葡萄酒分类模型-梯度提升", "基于梯度提升树的葡萄酒品质分类模型，使用wine数据集训练", "classification"),
        ("乳腺癌诊断模型-SVM", "基于支持向量机的乳腺癌良恶性诊断模型，使用breast_cancer数据集训练", "classification"),
        ("糖尿病预测模型-RF回归", "基于随机森林回归的糖尿病病情进展预测模型，使用diabetes数据集训练", "classification"),
        ("鸢尾花分类模型-KNN", "基于K近邻算法的鸢尾花品种分类模型", "classification"),
        ("葡萄酒分类模型-MLP神经网络", "基于多层感知机的葡萄酒品质分类模型", "classification"),
    ]

    model_ids = []
    for name, desc, mtype in models_data:
        resp = requests.post(f"{BASE_URL}/models", json={
            "name": name,
            "description": desc,
            "model_type": mtype,
            "framework": fw,
            "version": "1.0.0"
        }, headers=headers)
        if resp.status_code == 200:
            model_id = resp.json()["id"]
            model_ids.append(model_id)
            print(f"[OK] 创建模型: {name} (ID: {model_id})")
        else:
            print(f"[FAIL] {name}: {resp.text[:150]}")

    if not model_ids:
        print("[FAIL] 没有创建任何模型，退出")
        return

    print("\n" + "=" * 60)
    print("创建并启动训练任务...")
    print("=" * 60)

    # 训练配置
    train_configs = [
        (0, "random_forest", "iris", 10),
        (1, "gradient_boosting", "wine", 15),
        (2, "svm", "breast_cancer", 20),
        (3, "random_forest", "diabetes", 12),
        (4, "knn", "iris", 8),
        (5, "mlp", "wine", 25),
    ]

    task_names = [
        "鸢尾花RF分类训练",
        "葡萄酒GBT分类训练",
        "乳腺癌SVM诊断训练",
        "糖尿病RF回归训练",
        "鸢尾花KNN分类训练",
        "葡萄酒MLP分类训练",
    ]

    task_ids = []
    for idx, algo, dataset, epochs in train_configs:
        if idx >= len(model_ids):
            continue
        model_id = model_ids[idx]
        resp = requests.post(f"{BASE_URL}/models/{model_id}/train", json={
            "name": task_names[idx],
            "model_id": model_id,
            "total_epochs": epochs,
            "config": {
                "algorithm": algo,
                "dataset": dataset,
                "epochs": epochs,
                "test_size": 0.2
            }
        }, headers=headers)
        if resp.status_code == 200:
            task_id = resp.json().get("task_id") or resp.json().get("id")
            task_ids.append((task_id, model_id))
            print(f"[OK] 启动训练: 模型{model_id} | {algo} | {dataset} | {epochs}epochs (任务ID: {task_id})")
        else:
            print(f"[FAIL] 模型{model_id}训练失败: {resp.text[:200]}")

    print("\n" + "=" * 60)
    print("等待训练完成（约30-60秒）...")
    print("=" * 60)

    completed = set()
    max_wait = 300
    start_time = time.time()

    while len(completed) < len(task_ids) and (time.time() - start_time) < max_wait:
        for task_id, _ in task_ids:
            if task_id in completed:
                continue
            resp = requests.get(f"{BASE_URL}/tasks/{task_id}", headers=headers)
            if resp.status_code == 200:
                task = resp.json()
                status = task.get("status", "")
                if status == "completed":
                    completed.add(task_id)
                    acc = task.get("accuracy") or task.get("metrics", {})
                    print(f"[OK] 任务 {task_id} 完成 | accuracy: {acc}")
                elif status == "failed":
                    completed.add(task_id)
                    print(f"[FAIL] 任务 {task_id} 失败")

        remaining = len(task_ids) - len(completed)
        if remaining > 0:
            print(f"  还有 {remaining} 个任务训练中...")
            time.sleep(5)

    print(f"\n训练完成: {len(completed)}/{len(task_ids)} 个任务")

    print("\n" + "=" * 60)
    print("部署模型...")
    print("=" * 60)

    deploy_count = 0
    env_names = ["production", "testing", "development"]
    deploy_names = ["生产环境部署", "测试环境部署", "开发环境部署"]
    for task_id, model_id in task_ids:
        if task_id not in completed or deploy_count >= 3:
            continue
        replicas = deploy_count + 1
        resp = requests.post(f"{BASE_URL}/models/{model_id}/deploy", json={
            "name": deploy_names[deploy_count],
            "model_id": model_id,
            "replicas": replicas,
            "port": 8100 + deploy_count
        }, headers=headers)
        if resp.status_code == 200:
            dep_id = resp.json().get("deployment_id") or resp.json().get("id")
            print(f"[OK] 部署模型 {model_id} | 副本数: {replicas} (部署ID: {dep_id})")
            deploy_count += 1
        else:
            print(f"[FAIL] 部署模型 {model_id}: {resp.text[:150]}")
        time.sleep(1)

    print("\n" + "=" * 60)
    print("创建工作流...")
    print("=" * 60)

    wf_definition = {
        "nodes": [
            {"id": "1", "type": "start", "name": "开始"},
            {"id": "2", "type": "task", "name": "数据预处理"},
            {"id": "3", "type": "task", "name": "模型训练"},
            {"id": "4", "type": "task", "name": "模型评估"},
            {"id": "5", "type": "end", "name": "结束"}
        ],
        "edges": [
            {"from": "1", "to": "2"},
            {"from": "2", "to": "3"},
            {"from": "3", "to": "4"},
            {"from": "4", "to": "5"}
        ]
    }

    workflow_ids = []
    for wf_name, wf_desc in [
        ("模型训练与部署流水线", "自动化完成模型训练、评估和部署的完整流程"),
        ("模型监控与更新流水线", "定期监控模型性能并触发重训练的自动化流程"),
    ]:
        resp = requests.post(f"{BASE_URL}/workflows", json={
            "name": wf_name,
            "description": wf_desc,
            "definition": wf_definition
        }, headers=headers)
        if resp.status_code == 200:
            wf_id = resp.json()["id"]
            workflow_ids.append(wf_id)
            print(f"[OK] 创建工作流: {wf_name} (ID: {wf_id})")

            # 执行工作流
            run_resp = requests.post(f"{BASE_URL}/workflows/{wf_id}/run", headers=headers)
            if run_resp.status_code == 200:
                exec_id = run_resp.json().get("execution_id")
                print(f"[OK] 执行工作流 {wf_id} (执行ID: {exec_id})")
        else:
            print(f"[FAIL] 创建工作流失败: {resp.text[:200]}")

    print("\n" + "=" * 60)
    print("全部测试数据创建完成！")
    print("=" * 60)
    print("\n现在打开浏览器，访问:")
    print("  file:///D:/ai-platform-project1/frontend/index.html")
    print("\n按顺序截图:")
    print("  1. 登录页面")
    print("  2. 仪表盘 Dashboard")
    print("  3. 模型管理")
    print("  4. 训练任务列表")
    print("  5. 训练详情弹窗（训练曲线 + 特征重要性）")
    print("  6. 部署管理")
    print("  7. 推理测试")
    print("  8. 工作流管理")
    print("  9. 系统监控")

if __name__ == "__main__":
    main()
