"""
╔══════════════════════════════════════════════════════════════════════════════╗
║            车险欺诈检测 · 完整机器学习 Pipeline                              ║
║  ─────────────────────────────────────────────────────────────────────────  ║
║  阶段 1 │ 数据预处理        缺失值 / 日期解析 / 类别编码                     ║
║  阶段 2 │ 特征工程          时间 / 金额 / 行为 / 风险画像 / 交互特征          ║
║  阶段 3 │ 编码策略          TargetEncoder(高基数) + OneHot(低基数)            ║
║  阶段 4 │ 模型训练          HGB × RF 集成 + OOF Blending                     ║
║  阶段 5 │ 评估 & 输出       AUC / F1 / 查准率@Top10% + 测试集预测            ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

# ─── 标准库 ───────────────────────────────────────────────────────────────────
import warnings
import json
from pathlib import Path

# ─── 数据处理 ─────────────────────────────────────────────────────────────────
import numpy as np
import pandas as pd

# ─── Sklearn ──────────────────────────────────────────────────────────────────
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    roc_auc_score,
    f1_score,
    precision_score,
    recall_score,
    average_precision_score,
    classification_report,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

warnings.filterwarnings("ignore")


# ══════════════════════════════════════════════════════════════════════════════
# 0.  全局配置
# ══════════════════════════════════════════════════════════════════════════════

TRAIN_PATH = "train.csv"
TEST_PATH  = "test.csv"
OUTPUT_DIR = Path("models") # 改为存到我们之前的 models 文件夹
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42
N_FOLDS      = 5
TARGET       = "fraud"

# 保险政策默认期限（年）：数据中无 policy_end_date，按 1 年估算
POLICY_TERM_YEARS = 1

# ─── 特征分桶 ─────────────────────────────────────────────────────────────────
# 高基数（nunique ≥ 10）→ Target Encoding（避免 OHE 维度爆炸）
# 注意：insured_zip（nunique=699）样本量不足以支持 TE（1:1 导致 HGB 过拟合），改为丢弃
# Target Encoding 仅用于 nunique 10-50 且样本充足的列（每类均值≥5样本）
HIGH_CARD_COLS = [
    "auto_model",         # nunique=39
    "insured_hobbies",    # nunique=20
    "insured_occupation", # nunique=14
    "auto_make",          # nunique=14
]

# 超高基数列：直接丢弃（太稀疏，TE 无效）
ULTRA_HIGH_CARD_COLS = ["insured_zip"]
# 低基数（nunique 2-9）→ One-Hot Encoding
LOW_CARD_COLS = [
    "policy_state",           # 3
    "policy_csl",             # 3
    "insured_sex",            # 2
    "insured_education_level",# 7
    "insured_relationship",   # 6
    "incident_type",          # 4
    "collision_type",         # 4  (含 Unknown)
    "incident_severity",      # 4
    "authorities_contacted",  # 4
    "incident_state",         # 7
    "incident_city",          # 7
    "property_damage",        # 3  (含 Unknown)
    "police_report_available",# 3  (含 Unknown)
]

# 高风险职业（数据驱动 + 业务经验）
HIGH_RISK_OCCUPATIONS = {
    "handlers-cleaners",
    "machine-op-inspct",
    "transport-moving",
    "craft-repair",
    "farming-fishing",
}
# 高风险爱好（极端运动 + 数据异常信号）
HIGH_RISK_HOBBIES = {
    "skydiving",
    "bungie-jumping",
    "base-jumping",
    "chess",        # 数据中显示 88% 欺诈率，保留
    "cross-fit",    # 67% 欺诈率
    "paintball",
    "board-games",
}


# ══════════════════════════════════════════════════════════════════════════════
# 1.  自定义 Target Encoder（带 OOF 平滑，防止目标泄露）
# ══════════════════════════════════════════════════════════════════════════════

class TargetEncoder(BaseEstimator, TransformerMixin):
    """
    Target Encoding with smoothing（贝叶斯平滑）.

    公式：
        encoded = (n_i * mean_i + m * global_mean) / (n_i + m)
    其中 m 为平滑参数（样本量越小，越靠近全局均值）。

    Parameters
    ----------
    cols : list[str]
        需要编码的列名。
    smoothing : float
        平滑强度，越大越保守（默认 10）。
    handle_unknown : str
        未见类别的处理策略，'global_mean' 填全局均值，'zero' 填 0。
    """

    def __init__(self, cols: list, smoothing: float = 10.0,
                 handle_unknown: str = "global_mean"):
        self.cols           = cols
        self.smoothing      = smoothing
        self.handle_unknown = handle_unknown
        self._stats: dict   = {}  # {col: {category: encoded_value}}
        self._global_mean: float = 0.0

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "TargetEncoder":
        self._global_mean = float(y.mean())
        df = X.copy()
        df["__target__"] = y.values

        for col in self.cols:
            col_str = df[col].astype(str)
            agg = df.groupby(col_str)["__target__"].agg(["mean", "count"])
            n_i, mean_i = agg["count"], agg["mean"]
            m = self.smoothing
            smoothed = (n_i * mean_i + m * self._global_mean) / (n_i + m)
            self._stats[col] = smoothed.to_dict()

        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        out = X.copy()
        for col in self.cols:
            mapping   = self._stats[col]
            fallback  = self._global_mean if self.handle_unknown == "global_mean" else 0.0
            encoded   = out[col].astype(str).map(mapping).fillna(fallback)
            out[col]  = encoded.astype(float)
        return out

    def fit_transform(self, X: pd.DataFrame, y: pd.Series = None,  # noqa
                      **fit_params) -> pd.DataFrame:
        return self.fit(X, y).transform(X)


# ══════════════════════════════════════════════════════════════════════════════
# 2.  数据预处理
# ══════════════════════════════════════════════════════════════════════════════

def load_data(train_path: str, test_path: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """加载训练集和测试集，统一基础类型。"""
    train = pd.read_csv(train_path)
    test  = pd.read_csv(test_path)
    print(f"[load_data] 训练集: {train.shape}  测试集: {test.shape}")
    print(f"[load_data] 欺诈率: {train[TARGET].mean():.2%}  "
          f"(欺诈={train[TARGET].sum()}, 正常={len(train)-train[TARGET].sum()})")
    return train, test


def handle_missing(df: pd.DataFrame) -> pd.DataFrame:
    """
    缺失值处理策略：

    字段                       策略
    ─────────────────────────  ──────────────────────────────────────────
    property_damage            '?' → 'Unknown'（Unknown 本身是信号）
    police_report_available    '?' → 'Unknown'
    collision_type             '?' → 'Unknown'
    authorities_contacted      NaN → 'Unknown'（唯一真正缺失列）

    注意：不填众数，保留 Unknown 类别作为独立特征维度，
         OHE 后生成 is_property_damage_Unknown 等布尔特征。
    """
    df = df.copy()

    question_mark_cols = ["property_damage", "police_report_available", "collision_type"]
    for col in question_mark_cols:
        if col in df.columns:
            df[col] = df[col].replace("?", "Unknown")

    if "authorities_contacted" in df.columns:
        df["authorities_contacted"] = df["authorities_contacted"].fillna("Unknown")

    # 记录缺失概况
    missing_report = {}
    for col in df.columns:
        n_miss = df[col].isna().sum()
        if n_miss > 0:
            missing_report[col] = f"{n_miss} ({n_miss/len(df):.1%})"
    if missing_report:
        print(f"[handle_missing] 剩余 NaN: {missing_report}")
    else:
        print("[handle_missing] 无剩余 NaN ✓")

    return df


def parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    """解析日期字段，生成衍生时间戳列（保留原始列供后续特征工程）。"""
    df = df.copy()

    for col in ["policy_bind_date", "incident_date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    # 根据保险期限估算保单到期日（数据中无此字段）
    df["policy_end_date"] = df["policy_bind_date"] + pd.DateOffset(years=POLICY_TERM_YEARS)

    return df


# ══════════════════════════════════════════════════════════════════════════════
# 3.  特征工程
# ══════════════════════════════════════════════════════════════════════════════

def build_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    ┌─────────────────────────────────────────────────────────────────┐
    │ 时间窗口特征：识别"碰瓷"时间窗口                                 │
    │                                                                 │
    │ 欺诈逻辑：事故集中在保单刚生效或即将到期前，说明蓄意出险。       │
    └─────────────────────────────────────────────────────────────────┘
    """
    df = df.copy()

    # ── 3.1 保单生命周期 ─────────────────────────────────────────────
    df["days_since_policy_start"] = (
        df["incident_date"] - df["policy_bind_date"]
    ).dt.days.astype(float)

    df["days_to_policy_end"] = (
        df["policy_end_date"] - df["incident_date"]
    ).dt.days.astype(float)

    # 保单持有月数（与原始 customer_months 交叉验证）
    df["policy_age_months"] = df["days_since_policy_start"] / 30.44

    # ── 3.2 事故时间特征 ──────────────────────────────────────────────
    # 凌晨/深夜出险（能见度低，目击者少，造假容易）
    df["is_night_incident"] = df["incident_hour_of_the_day"].isin(
        [0, 1, 2, 3, 4, 5, 22, 23]
    ).astype(int)

    # 工作时间（9-17点）
    df["is_work_hour"] = df["incident_hour_of_the_day"].between(9, 17).astype(int)

    # 周末出险（目击者少、交警少）
    df["is_weekend_incident"] = (
        df["incident_date"].dt.dayofweek >= 5
    ).astype(int)

    # 月份（年底/年初高发）
    df["incident_month"]     = df["incident_date"].dt.month
    df["incident_dayofweek"] = df["incident_date"].dt.dayofweek

    # ── 3.3 高风险时间窗口（复合标记） ───────────────────────────────
    # 保单早期欺诈（前30天出险可疑）
    df["is_early_claim"] = (df["days_since_policy_start"] < 30).astype(int)

    # 保单到期前欺诈（最后30天出险可疑）
    df["is_near_expiry_claim"] = (df["days_to_policy_end"] < 30).astype(int)

    # 综合时间风险
    df["time_risk_flag"] = (
        df["is_night_incident"] | df["is_weekend_incident"] |
        df["is_early_claim"]    | df["is_near_expiry_claim"]
    ).astype(int)

    return df


def build_amount_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    ┌─────────────────────────────────────────────────────────────────┐
    │ 金额异常特征：识别虚高定价和结构性造假                           │
    │                                                                 │
    │ 欺诈逻辑：欺诈案件理赔结构异常（人伤/车损比例失调），             │
    │           或理赔金额刻意接近免赔额上限。                         │
    └─────────────────────────────────────────────────────────────────┘
    """
    df = df.copy()

    total    = df["total_claim_amount"].replace(0, np.nan)
    premium  = df["policy_annual_premium"].replace(0, np.nan)
    deduct   = df["policy_deductable"]

    # ── 3.4 理赔占比 ────────────────────────────────────────────────
    df["injury_to_total_ratio"]   = df["injury_claim"]   / total
    df["property_to_total_ratio"] = df["property_claim"] / total
    df["vehicle_to_total_ratio"]  = df["vehicle_claim"]  / total

    # ── 3.5 理赔强度 ─────────────────────────────────────────────────
    # 理赔 vs 年保费（高于1表示严重亏损出险）
    df["claim_to_premium_ratio"]  = df["total_claim_amount"] / premium

    # 免赔额占保费比例（高免赔额+低保费→高风险组合）
    df["deductable_to_premium"]   = deduct / premium

    # ── 3.6 免赔额异常（理赔金额刻意接近免赔额）─────────────────────
    # 正常逻辑：理赔远超免赔额才有意义；接近免赔额上限说明可能试探
    df["is_near_deductible"]      = (
        (df["total_claim_amount"] - deduct).abs() < 1000
    ).astype(int)

    # 理赔是否超过免赔额的2倍（超额越多，欺诈动机越大）
    df["claim_over_deductable_x"] = df["total_claim_amount"] / deduct.replace(0, np.nan)

    # ── 3.7 车辆年龄相关 ─────────────────────────────────────────────
    df["vehicle_age"] = df["incident_date"].dt.year - df["auto_year"]

    # 老旧车辆高额理赔（车龄>15年但索赔>6万，高欺诈风险）
    df["old_car_high_claim"] = (
        (df["vehicle_age"] > 15) & (df["total_claim_amount"] > 60_000)
    ).astype(int)

    # CSL保额解析（百万/千，拆分为数值）
    def parse_csl_limit(csl: str) -> int:
        """将 '100/300' 解析为最大责任额 300（千元单位）。"""
        try:
            return int(str(csl).split("/")[1])
        except Exception:
            return 300  # 默认中位

    df["csl_max_limit"] = df["policy_csl"].apply(parse_csl_limit)

    # 理赔 vs CSL上限（接近保险上限 → 疑似虚高）
    df["claim_to_csl_ratio"] = df["total_claim_amount"] / (df["csl_max_limit"] * 1000)

    # ── 3.8 资本状况特征 ─────────────────────────────────────────────
    df["net_capital"]        = df["capital-gains"] + df["capital-loss"]
    df["has_capital_gains"]  = (df["capital-gains"] > 0).astype(int)
    df["has_capital_loss"]   = (df["capital-loss"] < 0).astype(int)
    df["capital_abs_total"]  = df["capital-gains"].abs() + df["capital-loss"].abs()

    return df


def build_behavior_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    ┌─────────────────────────────────────────────────────────────────┐
    │ 行为特征：识别故意回避 / 配合度低的欺诈行为                       │
    │                                                                 │
    │ 欺诈逻辑：欺诈者倾向于减少证据，拒绝警察/目击者配合。             │
    └─────────────────────────────────────────────────────────────────┘
    """
    df = df.copy()

    # ── 3.9 证据链完整性 ─────────────────────────────────────────────
    df["no_witness"]            = (df["witnesses"] == 0).astype(int)
    df["has_multiple_witnesses"] = (df["witnesses"] >= 2).astype(int)

    # 警察报告缺失（NO 或 Unknown 均为风险信号）
    df["no_police_report"]      = df["police_report_available"].isin(
        ["NO", "Unknown"]
    ).astype(int)

    # 财产损失记录缺失
    df["no_property_damage_rec"] = df["property_damage"].isin(
        ["NO", "Unknown"]
    ).astype(int)

    # 当局联系信息缺失
    df["no_authorities"]        = (df["authorities_contacted"] == "Unknown").astype(int)

    # ── 3.10 伤亡情况 ─────────────────────────────────────────────────
    df["high_bodily_injuries"]  = (df["bodily_injuries"] >= 2).astype(int)
    df["zero_bodily_injuries"]  = (df["bodily_injuries"] == 0).astype(int)

    # ── 3.11 事故规模 ─────────────────────────────────────────────────
    df["multi_vehicle"]          = (df["number_of_vehicles_involved"] >= 2).astype(int)
    df["single_vehicle_total"]   = (
        (df["incident_type"] == "Single Vehicle Collision") &
        (df["incident_severity"] == "Total Loss")
    ).astype(int)

    # ── 3.12 证据缺口综合评分（0-5）────────────────────────────────
    df["evidence_gap_score"] = (
        df["no_witness"]            +
        df["no_police_report"]      +
        df["no_property_damage_rec"]+
        df["no_authorities"]        +
        df["zero_bodily_injuries"]
    )

    return df


def build_risk_profile_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    ┌─────────────────────────────────────────────────────────────────┐
    │ 风险画像特征：道德风险 + 关联欺诈信号                             │
    │                                                                 │
    │ 欺诈逻辑：高风险职业×高风险爱好组合，道德风险乘数效应。            │
    └─────────────────────────────────────────────────────────────────┘
    """
    df = df.copy()

    # ── 3.13 单维度风险标记 ──────────────────────────────────────────
    df["is_high_risk_occupation"] = df["insured_occupation"].isin(
        HIGH_RISK_OCCUPATIONS
    ).astype(int)

    df["is_high_risk_hobby"] = df["insured_hobbies"].isin(
        HIGH_RISK_HOBBIES
    ).astype(int)

    # ── 3.14 组合高风险（乘积交互项）────────────────────────────────
    # 核心逻辑：职业高风险 AND 爱好高风险 → 道德风险叠加
    df["high_risk_profile"] = (
        df["is_high_risk_occupation"] & df["is_high_risk_hobby"]
    ).astype(int)

    # 极端高风险爱好（数据中欺诈率极高的子集）
    df["is_extreme_hobby"] = df["insured_hobbies"].isin(
        {"skydiving", "bungie-jumping", "base-jumping", "chess", "cross-fit"}
    ).astype(int)

    # ── 3.15 保单特征风险 ─────────────────────────────────────────────
    # 高免赔额 + 高风险人群（愿意承担免赔额暗示理赔动机明确）
    df["high_deductable"] = (df["policy_deductable"] >= 2000).astype(int)
    df["low_umbrella"]    = (df["umbrella_limit"] <= 0).astype(int)

    # ── 3.16 人口统计风险 ─────────────────────────────────────────────
    # 年龄分段（青年 < 30，中年 30-50，老年 > 50）
    df["age_young"]  = (df["age"] < 30).astype(int)
    df["age_senior"] = (df["age"] > 55).astype(int)

    return df


def build_interaction_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    ┌─────────────────────────────────────────────────────────────────┐
    │ 高阶交互特征：模型难以自动捕捉的业务语义组合                      │
    └─────────────────────────────────────────────────────────────────┘
    """
    df = df.copy()

    # ── 3.17 事故严重×类型组合（最强特征之一）──────────────────────
    # 示例：Major Damage + Single Vehicle → 欺诈率极高
    df["severity_type_combo"] = (
        df["incident_severity"].str.replace(" ", "_") + "__" +
        df["incident_type"].str.replace(" ", "_")
    )

    # ── 3.18 时间×行为交互 ────────────────────────────────────────────
    # 凌晨出险 且 无目击者（双重隐蔽条件）
    df["night_no_witness"] = (
        df["is_night_incident"] & df["no_witness"]
    ).astype(int)

    # 周末 且 无警察报告
    df["weekend_no_police"] = (
        df["is_weekend_incident"] & df["no_police_report"]
    ).astype(int)

    # ── 3.19 金额×行为交互 ────────────────────────────────────────────
    # 高额理赔 且 无目击者
    df["high_claim_no_witness"] = (
        (df["total_claim_amount"] > df["total_claim_amount"].median()) &
        df["no_witness"].astype(bool)
    ).astype(int)

    # ── 3.20 Full Missing Indicator（缺失模式本身是信号） ────────────
    df["collision_type_missing"] = (
        df["collision_type"] == "Unknown"
    ).astype(int)

    df["property_damage_missing"] = (
        df["property_damage"] == "Unknown"
    ).astype(int)

    df["police_report_missing"] = (
        df["police_report_available"] == "Unknown"
    ).astype(int)

    return df


def feature_engineering(df: pd.DataFrame, verbose: bool = True) -> pd.DataFrame:
    """统一调用所有特征工程函数的入口。"""
    n_before = df.shape[1]
    df = build_time_features(df)
    df = build_amount_features(df)
    df = build_behavior_features(df)
    df = build_risk_profile_features(df)
    df = build_interaction_features(df)
    n_after = df.shape[1]
    if verbose:
        print(f"[feature_engineering] {n_before} → {n_after} 列 (+{n_after-n_before} 新特征)")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 4.  编码策略（Target Encoding + One-Hot）
# ══════════════════════════════════════════════════════════════════════════════

# 特征工程后新增的低基数类别列
EXTRA_LOW_CARD = ["severity_type_combo"]  # OHE

# 最终丢弃的列（日期/ID/与目标高度共线的原始列 + 超高基数列）
DROP_COLS = [
    "policy_id",
    "policy_bind_date",
    "incident_date",
    "policy_end_date",
    "insured_zip",        # 超高基数(699)，TE 无效，直接丢弃
]


def get_feature_columns(X: pd.DataFrame) -> dict:
    """自动推断各类型特征列名，返回分组字典。"""
    numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
    # 低基数 OHE 列（原始 + 新增）
    ohe_cols = [
        c for c in (LOW_CARD_COLS + EXTRA_LOW_CARD)
        if c in X.columns
    ]
    # 高基数 Target Encoding 列
    te_cols = [c for c in HIGH_CARD_COLS if c in X.columns]

    # 纯数值列（排除编码列）
    num_cols = [
        c for c in numeric_cols
        if c not in ohe_cols and c not in te_cols
    ]
    return {"numeric": num_cols, "ohe": ohe_cols, "target_encode": te_cols}


class FraudPreprocessor(BaseEstimator, TransformerMixin):
    """
    端到端预处理器：
    1. Target Encoding（OOF 方式训练，防泄露）
    2. One-Hot Encoding
    3. 返回纯数值 DataFrame

    在 cross_validate 中应作为 Pipeline 的第一步，
    Target Encoder 的 fit 只会见到训练折的数据。
    """

    def __init__(self, smoothing: float = 10.0, ohe_min_freq: float = 0.01):
        self.smoothing     = smoothing
        self.ohe_min_freq  = ohe_min_freq
        self._te: TargetEncoder | None  = None
        self._ohe: OneHotEncoder | None = None
        self._feature_names: list       = []
        self._num_cols: list            = []
        self._ohe_cols: list            = []
        self._te_cols: list             = []

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "FraudPreprocessor":
        col_groups = get_feature_columns(X)
        self._num_cols = col_groups["numeric"]
        self._ohe_cols = [c for c in col_groups["ohe"] if c in X.columns]
        self._te_cols  = [c for c in col_groups["target_encode"] if c in X.columns]

        # Target Encoding
        if self._te_cols:
            self._te = TargetEncoder(cols=self._te_cols, smoothing=self.smoothing)
            self._te.fit(X[self._te_cols], y)

        # One-Hot Encoding
        if self._ohe_cols:
            self._ohe = OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=False,
                min_frequency=self.ohe_min_freq,
                drop=None,
            )
            self._ohe.fit(X[self._ohe_cols].astype(str))

        self._build_feature_names(X)
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        parts = []

        # 1) 数值列
        parts.append(X[self._num_cols].copy().astype(float))

        # 2) Target Encoded 列
        if self._te_cols and self._te is not None:
            parts.append(self._te.transform(X[self._te_cols]))

        # 3) One-Hot Encoded 列
        if self._ohe_cols and self._ohe is not None:
            ohe_arr   = self._ohe.transform(X[self._ohe_cols].astype(str))
            ohe_names = self._ohe.get_feature_names_out(self._ohe_cols)
            parts.append(pd.DataFrame(ohe_arr, columns=ohe_names, index=X.index))

        result = pd.concat(parts, axis=1)
        return result

    def _build_feature_names(self, X: pd.DataFrame) -> None:
        names = list(self._num_cols) + list(self._te_cols)
        if self._ohe_cols and self._ohe is not None:
            names += list(self._ohe.get_feature_names_out(self._ohe_cols))
        self._feature_names = names

    @property
    def feature_names(self) -> list:
        return self._feature_names


# ══════════════════════════════════════════════════════════════════════════════
# 5.  模型定义
# ══════════════════════════════════════════════════════════════════════════════

def build_hgb() -> HistGradientBoostingClassifier:
    """
    HistGradientBoostingClassifier（等效 LightGBM）。

    关键超参选择依据：
    - class_weight 在 sklearn 1.8+ 的 HGB 中存在兼容性问题，
      改为在 fit() 时传入 sample_weight（compute_sample_weight）
    - l2_regularization=0.1：防止对小样本欺诈类过拟合
    - min_samples_leaf=15：叶节点至少15样本，增强泛化
    """
    return HistGradientBoostingClassifier(
        max_iter=500,
        learning_rate=0.05,
        max_depth=6,
        min_samples_leaf=15,
        max_leaf_nodes=63,
        l2_regularization=0.1,
        early_stopping=False,   # 避免 OOF 内部 split 干扰
        random_state=RANDOM_STATE,
    )


def build_rf() -> RandomForestClassifier:
    """
    RandomForest：提供不同偏差-方差权衡，与 HGB 互补。

    - class_weight='balanced_subsample'：每棵树的子样本内平衡
    - max_features='sqrt'：降低树间相关性
    """
    return RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=5,
        max_features="sqrt",
        class_weight="balanced_subsample",
        bootstrap=True,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )


def build_meta_lr() -> LogisticRegression:
    """Blending 元学习器：对 OOF 概率做线性组合。"""
    return LogisticRegression(
        C=0.5,
        # class_weight="balanced",  # <--- 将其注释或直接删掉
        max_iter=1000,
        random_state=RANDOM_STATE,
    )


# ══════════════════════════════════════════════════════════════════════════════
# 6.  OOF Blending（两阶段集成，防止目标泄露）
# ══════════════════════════════════════════════════════════════════════════════

def oof_blend_train(
    X: pd.DataFrame,
    y: pd.Series,
    preprocessor: FraudPreprocessor,
    models: dict,
    n_folds: int = N_FOLDS,
) -> dict:
    """
    OOF (Out-of-Fold) Blending 训练流程：

    ┌─────────────────────────────────────────────────────┐
    │  Fold k:  train_k → fit(preprocessor + model)      │
    │           val_k   → predict_proba → oof_proba[:,k] │
    │  所有 fold 拼合 → oof_matrix (n, n_models)          │
    │  元学习器在 oof_matrix 上训练                        │
    └─────────────────────────────────────────────────────┘

    Parameters
    ----------
    X : 原始特征 DataFrame（已完成特征工程，未做编码）
    y : 目标标签 Series
    preprocessor : FraudPreprocessor 实例（每折重新 fit）
    models : {'model_name': sklearn_estimator, ...}
    """
    cv         = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=RANDOM_STATE)
    n          = len(y)
    n_models   = len(models)
    model_names = list(models.keys())

    oof_matrix   = np.zeros((n, n_models))          # OOF 概率矩阵
    test_probas  = {name: [] for name in model_names}  # 每折测试预测（稍后平均）

    fold_metrics = []

    print(f"\n{'─'*60}")
    print(f"  OOF Blending  ({n_folds}-Fold StratifiedKFold)")
    print(f"{'─'*60}")

    for fold, (tr_idx, va_idx) in enumerate(cv.split(X, y), 1):
        X_tr, X_va = X.iloc[tr_idx].copy(), X.iloc[va_idx].copy()
        y_tr, y_va = y.iloc[tr_idx],         y.iloc[va_idx]

        # ── 每折独立 fit 预处理器（防止 Target Encoding 泄露）─────────
        fold_prep = FraudPreprocessor(smoothing=10.0)
        X_tr_enc  = fold_prep.fit(X_tr, y_tr).transform(X_tr)
        X_va_enc  = fold_prep.transform(X_va)

        fold_aucs = {}
        for i, (name, model_tmpl) in enumerate(models.items()):
            # sklearn 无 clone()，手动重建同参数模型
            m = type(model_tmpl)(**model_tmpl.get_params())
            # HGB 通过 sample_weight 实现类别加权（比 class_weight 更稳定）
            sw = compute_sample_weight("balanced", y_tr)
            try:
                m.fit(X_tr_enc, y_tr, sample_weight=sw)
            except TypeError:
                m.fit(X_tr_enc, y_tr)  # 部分模型不支持 sample_weight
            proba = m.predict_proba(X_va_enc)[:, 1]
            oof_matrix[va_idx, i] = proba
            fold_aucs[name] = roc_auc_score(y_va, proba)

        fold_avg_auc = np.mean(list(fold_aucs.values()))
        fold_metrics.append(fold_aucs)
        auc_str = "  ".join(f"{n}={v:.4f}" for n, v in fold_aucs.items())
        print(f"  Fold {fold}:  {auc_str}  │  avg={fold_avg_auc:.4f}")

    # ── 元学习器训练（在 OOF 概率矩阵上）────────────────────────────
    meta = build_meta_lr()
    meta.fit(oof_matrix, y)

    # ── 汇总 OOF 整体指标 ─────────────────────────────────────────────
    oof_blend_proba = meta.predict_proba(oof_matrix)[:, 1]
    oof_blend_pred  = (oof_blend_proba >= 0.5).astype(int)

    print(f"\n{'─'*60}")
    print("  OOF 整体指标（Blending 集成后）")
    print(f"{'─'*60}")
    for i, name in enumerate(model_names):
        col_auc = roc_auc_score(y, oof_matrix[:, i])
        col_f1  = f1_score(y, (oof_matrix[:, i] >= 0.5).astype(int))
        print(f"  {name:<25} AUC={col_auc:.4f}  F1={col_f1:.4f}")
    blend_auc = roc_auc_score(y, oof_blend_proba)
    blend_f1  = f1_score(y, oof_blend_pred)
    blend_pr  = average_precision_score(y, oof_blend_proba)
    print(f"  {'[Blend]':<25} AUC={blend_auc:.4f}  F1={blend_f1:.4f}  PR-AUC={blend_pr:.4f}")

    # ── 业务指标：查准率@Top10% ───────────────────────────────────────
    n_top10    = max(1, int(n * 0.10))
    top_idx    = np.argsort(-oof_blend_proba)[:n_top10]
    prec_top10 = y.iloc[top_idx].mean()
    rec_top10  = y.iloc[top_idx].sum() / y.sum()

    print(f"\n  【业务指标 - 优先调查名单 Top {n_top10} 案例】")
    print(f"  查准率@Top10%: {prec_top10:.2%}  "
          f"(每10个送审中有{prec_top10*10:.1f}个真欺诈)")
    print(f"  召回率@Top10%: {rec_top10:.2%}  "
          f"(覆盖全部欺诈的{rec_top10:.1%})")

    return {
        "oof_matrix":       oof_matrix,
        "oof_blend_proba":  oof_blend_proba,
        "meta_model":       meta,
        "model_names":      model_names,
        "metrics": {
            "blend_auc":    float(blend_auc),
            "blend_f1":     float(blend_f1),
            "blend_pr_auc": float(blend_pr),
            "prec_top10":   float(prec_top10),
            "rec_top10":    float(rec_top10),
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# 7.  全集重训练 + 测试集预测
# ══════════════════════════════════════════════════════════════════════════════

def retrain_and_predict(
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_test: pd.DataFrame,
        models: dict,
        meta_model: LogisticRegression,
) -> np.ndarray:
    """
    在全部训练集上重训练，生成测试集 Blend 概率。
    """
    print("\n[retrain_and_predict] 全集重训练...")

    # 全量预处理
    full_prep = FraudPreprocessor(smoothing=10.0)
    X_train_enc = full_prep.fit(X_train, y_train).transform(X_train)
    X_test_enc = full_prep.transform(X_test)

    sw_full = compute_sample_weight("balanced", y_train)
    test_preds = []

    # ====== 核心修复 1：准备一个新字典装真正训练好的模型 ======
    fitted_base_models = {}

    for name, model_tmpl in models.items():
        m = type(model_tmpl)(**model_tmpl.get_params())
        try:
            m.fit(X_train_enc, y_train, sample_weight=sw_full)
        except TypeError:
            m.fit(X_train_enc, y_train)
        proba = m.predict_proba(X_test_enc)[:, 1]
        test_preds.append(proba)

        # ====== 核心修复 2：把练就神功的 m 存进新字典 ======
        fitted_base_models[name] = m
        print(f"  {name} ✓")

    # 拼合 test 预测矩阵，元学习器给出最终概率
    test_matrix = np.column_stack(test_preds)
    test_blend_proba = meta_model.predict_proba(test_matrix)[:, 1]

    # ====== 核心修复 3：保存真正训练好的 fitted_base_models ======
    import joblib
    joblib.dump(full_prep, OUTPUT_DIR / "preprocessor.pkl")
    joblib.dump(fitted_base_models, OUTPUT_DIR / "base_models.pkl")
    joblib.dump(meta_model, OUTPUT_DIR / "meta_model.pkl")
    joblib.dump(X_train.columns.tolist(), OUTPUT_DIR / "model_features.pkl")

    return test_blend_proba


# ══════════════════════════════════════════════════════════════════════════════
# 8.  特征重要性（RF 原生 + 置换重要性辅助）
# ══════════════════════════════════════════════════════════════════════════════

def get_feature_importance(
    X_enc: pd.DataFrame,
    y: pd.Series,
    feature_names: list,
) -> pd.Series:
    """用 RandomForest 输出特征重要性（原生 Gini 重要性）。"""
    rf = build_rf()
    rf.fit(X_enc, y)
    imp = pd.Series(rf.feature_importances_, index=feature_names)
    return imp.sort_values(ascending=False)


# ══════════════════════════════════════════════════════════════════════════════
# 9.  主流程
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("=" * 60)
    print("  车险欺诈检测 · 完整 Pipeline")
    print("=" * 60)

    # ── 9.1 数据加载 ───────────────────────────────────────────────────
    print("\n【阶段 1/5】数据加载 & 预处理")
    train_raw, test_raw = load_data(TRAIN_PATH, TEST_PATH)

    # 分离特征和标签
    X_raw = train_raw.drop(columns=[TARGET])
    y     = train_raw[TARGET]
    X_test_raw = test_raw.copy()

    # ── 9.2 预处理（缺失值 + 日期）───────────────────────────────────
    X_prep      = handle_missing(parse_dates(X_raw))
    X_test_prep = handle_missing(parse_dates(X_test_raw))

    # ── 9.3 特征工程 ──────────────────────────────────────────────────
    print("\n【阶段 2/5】特征工程")
    X_feat      = feature_engineering(X_prep)
    X_test_feat = feature_engineering(X_test_prep, verbose=False)

    # 丢弃无效列
    drop_train = [c for c in DROP_COLS if c in X_feat.columns]
    drop_test  = [c for c in DROP_COLS if c in X_test_feat.columns]
    X_feat      = X_feat.drop(columns=drop_train)
    X_test_feat = X_test_feat.drop(columns=drop_test)

    # 对齐测试集列（补 0）
    for col in X_feat.columns:
        if col not in X_test_feat.columns:
            X_test_feat[col] = 0
    X_test_feat = X_test_feat[X_feat.columns]

    print(f"  最终特征维度: {X_feat.shape}")

    # ── 9.4 特征重要性预览（全量编码一次用于诊断）──────────────────
    print("\n【阶段 3/5】特征编码（Target Encoding + One-Hot）")
    diag_prep = FraudPreprocessor(smoothing=10.0)
    X_enc_diag = diag_prep.fit(X_feat, y).transform(X_feat)
    print(f"  编码后维度: {X_enc_diag.shape}")

    print("\n  Top 20 特征重要性（RandomForest Gini）:")
    imp = get_feature_importance(X_enc_diag, y, diag_prep.feature_names)
    for rank, (feat, val) in enumerate(imp.head(20).items(), 1):
        bar = "█" * int(val * 400)
        print(f"  {rank:>2}. {feat:<45} {val:.4f} {bar}")

    # ── 9.5 OOF Blending 训练 ────────────────────────────────────────
    print("\n【阶段 4/5】OOF Blending 训练")
    models = {
        "HGB": build_hgb(),
        "RF":  build_rf(),
    }
    preprocessor = FraudPreprocessor(smoothing=10.0)
    blend_result = oof_blend_train(
        X=X_feat, y=y,
        preprocessor=preprocessor,
        models=models,
        n_folds=N_FOLDS,
    )

    # ── 9.6 测试集预测 ────────────────────────────────────────────────
    print("\n【阶段 5/5】测试集预测 & 输出")
    test_blend_proba = retrain_and_predict(
        X_train=X_feat,
        y_train=y,
        X_test=X_test_feat,
        models=models,
        meta_model=blend_result["meta_model"],
    )
    test_pred = (test_blend_proba >= 0.5).astype(int)

    # ── 输出预测结果 ──────────────────────────────────────────────────
    submission = pd.DataFrame({
        "policy_id":     test_raw["policy_id"],
        "fraud_proba":   test_blend_proba.round(4),
        "fraud_predict": test_pred,
        "risk_tier":     pd.cut(
            test_blend_proba,
            bins=[-0.001, 0.2, 0.4, 0.6, 0.8, 1.001],
            labels=["极低", "低", "中", "高", "极高"],
        ),
    })
    submission = submission.sort_values("fraud_proba", ascending=False).reset_index(drop=True)

    pred_path = OUTPUT_DIR / "fraud_predictions_blend.csv"
    submission.to_csv(pred_path, index=False)
    print(f"\n  预测欺诈率: {test_pred.mean():.2%} ({test_pred.sum()}/{len(test_pred)})")
    print(f"\n  风险分级分布:")
    print(submission["risk_tier"].value_counts().sort_index().to_string())
    print(f"\n  Top 15 高风险案例:")
    print(submission.head(15)[["policy_id", "fraud_proba", "fraud_predict", "risk_tier"]].to_string(index=False))

    # ── 输出模型摘要 ─────────────────────────────────────────────────
    summary = {
        "data": {
            "train_size":      int(len(y)),
            "test_size":       int(len(test_raw)),
            "fraud_rate":      f"{y.mean():.2%}",
            "n_raw_features":  int(X_raw.shape[1]),
            "n_engineered":    int(X_feat.shape[1]),
            "n_encoded":       int(X_enc_diag.shape[1]),
        },
        "encoding": {
            "target_encode_cols": HIGH_CARD_COLS,
            "ohe_cols":           LOW_CARD_COLS + EXTRA_LOW_CARD,
            "smoothing":          10.0,
        },
        "cv_metrics":        blend_result["metrics"],
        "top15_features":    imp.head(15).round(4).to_dict(),
        "prediction_stats": {
            "fraud_count":   int(test_pred.sum()),
            "total":         int(len(test_pred)),
            "pred_rate":     f"{test_pred.mean():.2%}",
        },
    }
    summary_path = OUTPUT_DIR / "model_summary_blend.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 输出完成")
    print(f"   预测结果 → {pred_path}")
    print(f"   模型摘要 → {summary_path}")
    return blend_result, submission


# ══════════════════════════════════════════════════════════════════════════════
# 入口
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    result, submission = main()
