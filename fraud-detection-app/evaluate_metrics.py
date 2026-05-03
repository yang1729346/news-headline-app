import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve


def calculate_auc_ks(y_true, y_pred_prob):
    """
    计算二分类模型的 AUC 和 KS 值

    参数:
    y_true: 真实的标签，一维数组 (如 [0, 1, 0, 1])
    y_pred_prob: 模型预测为正类(欺诈)的概率，一维数组 (如 [0.1, 0.8, 0.3, 0.9])

    返回:
    auc_value, ks_value
    """
    # 1. 计算 AUC (Area Under Curve)
    auc_value = roc_auc_score(y_true, y_pred_prob)

    # 2. 计算 KS (Kolmogorov-Smirnov)
    # roc_curve 会返回不同阈值下的 FPR(假正例率) 和 TPR(真正例率)
    fpr, tpr, thresholds = roc_curve(y_true, y_pred_prob)

    # KS 就是 TPR 和 FPR 之间差值的最大绝对值
    ks_value = max(tpr - fpr)

    return auc_value, ks_value


# ==========================================
# 🚀 测试用例 (模拟你刚刚的保险欺诈预测结果)
# ==========================================
if __name__ == "__main__":
    # 模拟 10 个测试样本的真实标签 (0表示正常，1表示欺诈)
    y_real = np.array([0, 0, 1, 0, 1, 1, 0, 0, 1, 0])

    # 模拟集成模型 (Blending) 输出的欺诈概率
    y_prob = np.array([0.15, 0.22, 0.88, 0.35, 0.76, 0.92, 0.11, 0.45, 0.65, 0.05])

    # 调用函数计算
    auc, ks = calculate_auc_ks(y_real, y_prob)

    print("=" * 40)
    print("🎯 风控模型核心评估指标：")
    print(f"🔸 AUC 得分 : {auc:.4f} (越接近1越好，通常 >0.8 算优秀)")
    print(f"🔸 KS  得分 : {ks:.4f}  (越接近1区分度越好，通常 >0.3 即具备工业可用性)")
    print("=" * 40)