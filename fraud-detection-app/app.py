import streamlit as st
import pandas as pd
import numpy as np
import joblib
import shap
import matplotlib.pyplot as plt
import re
from fraud_detection_full import feature_engineering, parse_dates, handle_missing, FraudPreprocessor, TargetEncoder

# ================= 1. 全局与页面配置 =================
st.set_page_config(page_title="保险欺诈检测引擎", page_icon="🛡️", layout="wide")
plt.rcParams['axes.unicode_minus'] = False


# ================= 2. 模型与底板数据缓存 =================
@st.cache_resource
def load_ml_pipeline():
    prep = joblib.load('models/preprocessor.pkl')
    bases = joblib.load('models/base_models.pkl')
    meta = joblib.load('models/meta_model.pkl')
    feats = joblib.load('models/model_features.pkl')
    return prep, bases, meta, feats


@st.cache_data
def load_template():
    df = pd.read_csv('train.csv')
    return df.iloc[[0]].copy()


try:
    preprocessor, base_models, meta_model, expected_features = load_ml_pipeline()
    template_df = load_template()
except Exception as e:
    st.error(f"🚨 致命错误：加载模型失败，请先运行 fraud_detection_full.py。详细错误: {e}")
    st.stop()

# ================= 3. 侧边栏：结构化数据录入 =================
st.sidebar.title("📝 案件特征录入")

st.sidebar.subheader("💰 财务与保单数据")
total_claim_amount = st.sidebar.number_input("理赔总金额 (元)", min_value=0, value=85000, step=1000)
policy_annual_premium = st.sidebar.number_input("年交保费 (元)", min_value=100, value=2000, step=100)
policy_deductable = st.sidebar.number_input("免赔额 (元)", min_value=0, value=1000, step=100)

st.sidebar.subheader("🚗 事故现场特征")
severity_map = {"极轻微损坏": "Trivial Damage", "轻微损坏": "Minor Damage", "严重损坏": "Major Damage",
                "全损报废": "Total Loss"}
collision_map = {"追尾碰撞": "Rear Collision", "侧面碰撞": "Side Collision", "正面碰撞": "Front Collision",
                 "无记录/缺失": "Missing"}
auth_map = {"交警": "Police", "消防": "Fire", "救护车": "Ambulance", "其他": "Other", "未联系": "None"}
police_map = {"有报告": "YES", "无报告": "NO", "信息缺失": "Missing"}

severity_cn = st.sidebar.selectbox("事故严重程度", list(severity_map.keys()), index=0)
collision_cn = st.sidebar.selectbox("碰撞类型", list(collision_map.keys()), index=0)
auth_cn = st.sidebar.selectbox("现场联系机构", list(auth_map.keys()), index=4)
police_cn = st.sidebar.radio("是否有警方认定书?", list(police_map.keys()), index=1)
incident_hour = st.sidebar.slider("出险时间 (24小时制)", 0, 23, 2)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "<div style='text-align: center; color: #888; font-size: 13px;'>✨ OOF Blending 架构<br><b style='font-size: 15px; color: #555;'>👨‍💻 杨磊磊 制作</b></div>",
    unsafe_allow_html=True)

# ================= 4. 主界面：评估逻辑与展示 =================
st.title("🛡️ 保险欺诈检测引擎")
st.divider()

if st.sidebar.button("🚀 立即执行深度扫描", type="primary", use_container_width=True):
    with st.spinner('正在调取双引擎与集成学习大脑执行精算...'):

        # ---------------- A. 专家规则引擎 ----------------
        rule_triggered = False
        incident_severity = severity_map[severity_cn]

        if incident_severity == 'Trivial Damage' and total_claim_amount > 20000:
            rule_triggered = True
            rule_name = "【高额轻微伤索赔】事故鉴定为极轻微损坏，但索赔金额严重超标。"
            rule_action = "绝对拦截！立即转交 SIU 进行现场复勘与定损倒查。"

        # ---------------- B. 机器学习引擎 ----------------
        input_df = template_df.copy()
        input_df['total_claim_amount'] = total_claim_amount
        input_df['policy_annual_premium'] = policy_annual_premium
        input_df['policy_deductable'] = policy_deductable
        input_df['incident_severity'] = incident_severity
        input_df['collision_type'] = collision_map[collision_cn]
        input_df['authorities_contacted'] = auth_map[auth_cn]
        input_df['police_report_available'] = police_map[police_cn]
        input_df['incident_hour_of_the_day'] = incident_hour

        df_prep = handle_missing(parse_dates(input_df))
        df_feat = feature_engineering(df_prep, verbose=False)

        for col in expected_features:
            if col not in df_feat.columns:
                df_feat[col] = 0
        df_feat = df_feat[expected_features]
        X_enc = preprocessor.transform(df_feat)

        hgb_proba = base_models['HGB'].predict_proba(X_enc)[:, 1]
        rf_proba = base_models['RF'].predict_proba(X_enc)[:, 1]

        test_matrix = np.column_stack([hgb_proba, rf_proba])
        fraud_prob = meta_model.predict_proba(test_matrix)[0, 1]

        explainer = shap.TreeExplainer(base_models['RF'])
        shap_values_rf = explainer.shap_values(X_enc)

        if isinstance(shap_values_rf, list):
            s_val = shap_values_rf[1][0]
            b_val = explainer.expected_value[1]
        elif len(shap_values_rf.shape) == 3:
            s_val = shap_values_rf[0, :, 1]
            b_val = explainer.expected_value[1]
        else:
            s_val = shap_values_rf[0]
            b_val = explainer.expected_value if not isinstance(explainer.expected_value, (list, np.ndarray)) else \
            explainer.expected_value[1]

        # 【核心修复】：使用编码后真实的列名，彻底解决 IndexError
        actual_features = list(X_enc.columns)
        feature_impacts = list(zip(actual_features, s_val, X_enc.iloc[0]))
        risk_drivers = sorted([f for f in feature_impacts if f[1] > 0], key=lambda x: x[1], reverse=True)
        safe_drivers = sorted([f for f in feature_impacts if f[1] < 0], key=lambda x: x[1])


        # 智能中文特征翻译器
        def translate_feat(f):
            mapping = {
                'total_claim_amount': '理赔总金额', 'policy_annual_premium': '年交保费',
                'policy_deductable': '免赔额', 'incident_hour_of_the_day': '出险时间(点)',
                'customer_months': '历史投保时长(月)', 'claim_to_premium_ratio': '索赔/保费比率',
                'incident_severity': '事故严重程度', 'collision_type': '碰撞类型',
                'authorities_contacted': '现场联系机构', 'police_report_available': '警方报告',
                'severity_type_combo': '事故程度/类型交叉特征'
            }
            for k, v in mapping.items():
                if f.startswith(k):
                    if f == k: return v
                    # 处理 One-Hot 衍生出来的特征后缀
                    return f"{v} [{f.replace(k + '_', '')}]"
            return f


        # ---------------- C. 结果展示面板 ----------------
        col1, col_space, col2 = st.columns([1.2, 0.1, 1.2])

        with col1:
            st.subheader("🎯 综合评估结论")
            if rule_triggered:
                st.error("🚨 业务规则强行拦截：触发 P0 级极高危警报")
                metric_col1, metric_col2 = st.columns(2)
                metric_col1.metric(label="最终风险指数", value="100%", delta="专家规则覆盖", delta_color="inverse")
                metric_col2.metric(label="系统建议", value="绝对拦截")

                st.markdown("### 📋 评级原因详细解释")
                st.write(
                    f"本案件被直接评定为 **极高危**，是因为其特征触发了保险实务中的绝对红线逻辑：**{rule_name}**。专家规则引擎具有一票否决权，为防止 AI 模型的历史数据偏差，系统已强制忽略底层 {fraud_prob:.1%} 的 AI 风险预测分。")
                st.write(f"**💡 建议执行:** {rule_action}")

            else:
                st.metric(label="最终风险指数 (AI 融合预测)", value=f"{fraud_prob:.1%}")
                st.progress(float(fraud_prob))

                if fraud_prob > 0.7:
                    st.error("🚨 极高危案件：触发 AI 模型 P0 级预警")
                    risk_level = "极高危"
                elif fraud_prob > 0.4:
                    st.warning("⚠️ 可疑案件：触发 AI 模型 P1 级预警")
                    risk_level = "可疑"
                else:
                    st.success("✅ 低危案件：双引擎均未发现明显异常")
                    risk_level = "低危"

                st.markdown("---")
                st.markdown("### 📋 评级原因详细解释")
                if fraud_prob > 0.4:
                    st.write(
                        f"本案件被智能引擎评定为 **{risk_level}**。系统发现以下几个异常特征严重背离了正常理赔规律，是推高风险的核心原因：")
                    for i, driver in enumerate(risk_drivers[:3]):
                        val_display = f"{driver[2]:.2f}" if isinstance(driver[2], float) else str(driver[2])
                        st.markdown(
                            f"- 🔺 **{translate_feat(driver[0])}** (计算值为 `{val_display}`)：该项指标异常，显著增加了骗保嫌疑。")
                    st.write("**💡 建议执行:** 立即转交人工调查，重点核实上述异常项的真实性。")
                else:
                    st.write(
                        f"本案件被智能引擎评定为 **{risk_level}**。案件未触碰专家红线，且 AI 判定其特征符合历史正常理赔逻辑。主要的信任依据为：")
                    for i, driver in enumerate(safe_drivers[:3]):
                        val_display = f"{driver[2]:.2f}" if isinstance(driver[2], float) else str(driver[2])
                        st.markdown(
                            f"- 📉 **{translate_feat(driver[0])}** (计算值为 `{val_display}`)：该项指标处于合理区间，大幅降低了系统疑虑。")
                    st.write("**💡 建议执行:** 转入自动化秒赔通道，无需过度人工干预。")

        with col2:
            st.subheader("🧠 模型决策链路透视图 (RF 代理)")
            # 【修改点：全中文图解】
            st.markdown(
                "<div style='font-size:0.9em; color:gray; margin-bottom:10px;'>图解：红色代表增加欺诈风险，蓝色代表降低欺诈风险。</div>",
                unsafe_allow_html=True)
            plt.figure(figsize=(7, 5))

            # 使用提取的真实列名画图，防止崩溃
            shap.waterfall_plot(
                shap.Explanation(values=s_val, base_values=b_val, data=X_enc.iloc[0], feature_names=actual_features),
                max_display=6, show=False
            )

            fig = plt.gcf()
            ax = plt.gca()
            for txt in ax.texts:
                new_text = txt.get_text().replace('\u2212', '-').replace('−', '-')
                if re.match(r'^[0-9]+\.[0-9]+$', new_text) and float(new_text) > 0:
                    new_text = '-' + new_text
                txt.set_text(new_text)
                txt.set_fontfamily('Arial')
            for tick in ax.get_xticklabels():
                tick.set_text(tick.get_text().replace('\u2212', '-').replace('−', '-'))
                tick.set_fontfamily('Arial')

            plt.figtext(0.01, 0.98, "👨‍💻 杨磊磊 制作", fontsize=11, color='#888888', weight='bold', ha='left')
            st.pyplot(fig, use_container_width=True)
            plt.clf()