"""
算法对比实验
对比决策树、逻辑回归、随机森林、SVM、KNN 在鸢尾花数据集上的表现
运行：python compare_algorithms.py
"""
import time
import numpy as np
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

# 加载数据集
iris = load_iris()
X, y = iris.data, iris.target
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

algorithms = {
    "决策树 (Decision Tree)":     DecisionTreeClassifier(random_state=42),
    "逻辑回归 (Logistic Regression)": LogisticRegression(max_iter=200, random_state=42),
    "随机森林 (Random Forest)":   RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=-1),
    "支持向量机 (SVM)":           SVC(kernel='rbf', random_state=42),
    "K近邻 (KNN)":               KNeighborsClassifier(n_neighbors=5),
}

print(f"{'算法':<30} {'准确率':>8} {'精确率':>8} {'召回率':>8} {'F1':>8} {'训练时间':>10} {'5折交叉验证':>12}")
print("-" * 90)

for name, clf in algorithms.items():
    start = time.time()
    clf.fit(X_train, y_train)
    train_time = (time.time() - start) * 1000  # ms

    y_pred = clf.predict(X_test)
    acc  = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, average='macro')
    rec  = recall_score(y_test, y_pred, average='macro')
    f1   = f1_score(y_test, y_pred, average='macro')

    cv_scores = cross_val_score(clf, X, y, cv=5)
    cv_mean = cv_scores.mean()

    print(f"{name:<30} {acc:>7.2%} {prec:>7.2%} {rec:>7.2%} {f1:>7.2%} {train_time:>8.1f}ms {cv_mean:>10.2%}")
