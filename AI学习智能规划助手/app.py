"""
AI学习路径规划助手 - 主应用文件
AI Learning Path Planning Assistant - Main Application
"""

import streamlit as st
import os
import json
import logging
from datetime import datetime
from dotenv import load_dotenv

# 加载环境变量
# 加载环境变量
from pathlib import Path
load_dotenv(dotenv_path=Path(__file__).parent / ".env")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# ── 页面配置（必须是第一个 Streamlit 调用）──────────────────────────────────
st.set_page_config(
    page_title="AI 学习路径规划助手",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── 自定义 CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&display=swap');

/* ── 全局基础 ── */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* ── 背景 ── */
.stApp {
    background: #0a0a12;
    color: #e8e8f0;
}

/* ── 去掉默认 padding ── */
.block-container {
    padding-top: 2rem !important;
    padding-bottom: 3rem !important;
    max-width: 1100px !important;
}

/* ── Hero 标题区 ── */
.hero-badge {
    display: inline-block;
    background: linear-gradient(135deg, #6C63FF22, #FF658422);
    border: 1px solid #6C63FF55;
    border-radius: 100px;
    padding: 6px 18px;
    font-size: 0.78rem;
    font-weight: 500;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #a89dff;
    margin-bottom: 1.2rem;
}
.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: clamp(2.2rem, 5vw, 3.6rem);
    font-weight: 800;
    line-height: 1.1;
    background: linear-gradient(135deg, #ffffff 0%, #a89dff 50%, #FF6584 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 1rem;
}
.hero-sub {
    font-size: 1.05rem;
    color: #8888aa;
    font-weight: 300;
    max-width: 520px;
    line-height: 1.7;
    margin-bottom: 2.5rem;
}

/* ── 卡片 ── */
.glass-card {
    background: linear-gradient(135deg, #13131f 0%, #0f0f1c 100%);
    border: 1px solid #2a2a45;
    border-radius: 20px;
    padding: 2rem 2.2rem;
    margin-bottom: 1.5rem;
    transition: border-color 0.3s;
}
.glass-card:hover { border-color: #6C63FF55; }

/* ── 区块标题 ── */
.section-label {
    font-family: 'Syne', sans-serif;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: #6C63FF;
    margin-bottom: 0.5rem;
}
.section-title {
    font-family: 'Syne', sans-serif;
    font-size: 1.4rem;
    font-weight: 700;
    color: #e8e8f0;
    margin-bottom: 1.5rem;
}

/* ── Streamlit 组件覆写 ── */
div[data-testid="stSelectbox"] label,
div[data-testid="stRadio"] label,
div[data-testid="stMultiSelect"] label,
div[data-testid="stTextInput"] label {
    font-size: 0.88rem !important;
    font-weight: 500 !important;
    color: #c0c0d8 !important;
    letter-spacing: 0.02em;
}

/* select / input 背景 */
div[data-testid="stSelectbox"] > div,
div[data-testid="stTextInput"] > div > div {
    background: #0d0d1a !important;
    border: 1px solid #2a2a45 !important;
    border-radius: 10px !important;
    color: #e8e8f0 !important;
}

/* radio pills */
div[data-testid="stRadio"] > div {
    flex-direction: row !important;
    flex-wrap: wrap;
    gap: 8px;
}
div[data-testid="stRadio"] > div > label {
    background: #13131f !important;
    border: 1px solid #2a2a45 !important;
    border-radius: 100px !important;
    padding: 6px 18px !important;
    cursor: pointer;
    transition: all 0.2s;
    color: #c0c0d8 !important;
    font-size: 0.85rem !important;
}
div[data-testid="stRadio"] > div > label:has(input:checked) {
    background: linear-gradient(135deg, #6C63FF33, #FF658422) !important;
    border-color: #6C63FF !important;
    color: #a89dff !important;
}

/* multiselect tags */
span[data-baseweb="tag"] {
    background: linear-gradient(135deg, #6C63FF44, #FF658422) !important;
    border: 1px solid #6C63FF66 !important;
    border-radius: 6px !important;
}

/* ── 主按钮 ── */
.stButton > button {
    background: linear-gradient(135deg, #6C63FF, #9b6cff) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 0.65rem 2rem !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
    letter-spacing: 0.04em !important;
    transition: all 0.25s !important;
    box-shadow: 0 4px 24px #6C63FF44 !important;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 32px #6C63FF66 !important;
}
.stButton > button:active { transform: translateY(0) !important; }

/* secondary button */
.btn-secondary > button {
    background: transparent !important;
    border: 1px solid #2a2a45 !important;
    color: #8888aa !important;
    box-shadow: none !important;
}
.btn-secondary > button:hover {
    border-color: #6C63FF55 !important;
    color: #a89dff !important;
    box-shadow: none !important;
    transform: translateY(-1px) !important;
}

/* ── 结果区域 Markdown ── */
.result-box {
    background: #0d0d1a;
    border: 1px solid #2a2a45;
    border-radius: 16px;
    padding: 2rem 2.4rem;
    line-height: 1.8;
}
.result-box h1, .result-box h2 {
    font-family: 'Syne', sans-serif;
    color: #a89dff;
}
.result-box h3 { color: #FF6584; }
.result-box code {
    background: #1a1a2e;
    border-radius: 4px;
    padding: 2px 6px;
    color: #a89dff;
}
.result-box pre {
    background: #1a1a2e;
    border-radius: 10px;
    padding: 1rem;
    overflow-x: auto;
}

/* ── 进度条 ── */
.stProgress > div > div > div {
    background: linear-gradient(90deg, #6C63FF, #FF6584) !important;
}

/* ── Expander ── */
details {
    background: #13131f !important;
    border: 1px solid #2a2a45 !important;
    border-radius: 14px !important;
    margin-bottom: 0.8rem !important;
}
summary {
    padding: 1rem 1.4rem !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 600 !important;
    color: #e8e8f0 !important;
    cursor: pointer !important;
}

/* ── 分割线 ── */
hr { border-color: #2a2a45 !important; }

/* ── 成功/错误提示 ── */
div[data-testid="stAlert"] {
    border-radius: 12px !important;
    border: 1px solid #2a2a45 !important;
}

/* ── 隐藏默认汉堡菜单 ── */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header { visibility: hidden; }

/* ── Metric ── */
div[data-testid="stMetric"] {
    background: #13131f;
    border: 1px solid #2a2a45;
    border-radius: 14px;
    padding: 1rem 1.4rem;
}
div[data-testid="stMetricLabel"] { color: #8888aa !important; font-size: 0.8rem !important; }
div[data-testid="stMetricValue"] {
    font-family: 'Syne', sans-serif !important;
    font-size: 1.6rem !important;
    color: #a89dff !important;
}
</style>
""", unsafe_allow_html=True)

# ── API 客户端 ──────────────────────────────────────────────────────────────
from openai import OpenAI
import time


def get_api_key() -> str:
    """从 Streamlit Secrets 或 .env 获取 API Key"""
    try:
        return st.secrets["DEEPSEEK_API_KEY"]
    except Exception:
        key = os.getenv("DEEPSEEK_API_KEY", "")
        if not key:
            logger.warning("未找到 DEEPSEEK_API_KEY，请配置环境变量或 st.secrets")
        return key


def stream_plan(user_prompt: str, system_prompt: str, max_retries: int = 3):
    """生成器：流式输出 DeepSeek API 返回的文本 chunks"""
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError(
            "未找到 DEEPSEEK_API_KEY。\n\n"
            "请在项目根目录创建 `.env` 文件并填入：\n```\nDEEPSEEK_API_KEY=你的密钥\n```"
        )

    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"调用 DeepSeek API（第 {attempt} 次）...")

            stream = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                timeout=120,
                stream=True,
            )

            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta

            logger.info("API 流式调用成功")
            return  # 正常结束

        except Exception as e:
            logger.error(f"第 {attempt} 次调用失败: {e}")
            if attempt < max_retries:
                wait = 2 ** attempt
                msg = f"\n\n⏳ 连接异常，{wait}s 后自动重试（第 {attempt} 次）...\n\n"
                yield msg
                logger.info(f"等待 {wait}s 后重试...")
                time.sleep(wait)
            else:
                raise RuntimeError(f"API 调用失败（已重试 {max_retries} 次）：{e}")


# ── PDF 生成 ────────────────────────────────────────────────────────────────
import io
import re


# ── PDF 生成 ────────────────────────────────────────────────────────────────
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable, PageBreak
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import re
import io


def _register_cn_font() -> str:
    """注册中文字体，返回字体名称"""
    candidates = [
        ("SimHei",   r"C:\Windows\Fonts\simhei.ttf"),
        ("SimSun",   r"C:\Windows\Fonts\simsun.ttc"),
        ("MsYaHei",  r"C:\Windows\Fonts\msyh.ttc"),
        ("MsYaHei",  r"C:\Windows\Fonts\msyh.ttf"),
        ("PingFang", "/System/Library/Fonts/PingFang.ttc"),
        ("WQY",      "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
    ]
    for name, path in candidates:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont(name, path))
                logger.info(f"ReportLab 字体加载成功: {path}")
                return name
            except Exception as e:
                logger.warning(f"字体注册失败 {path}: {e}")
    logger.error("未找到中文字体，PDF 将使用英文字体")
    return "Helvetica"


def _strip_markdown(text: str) -> str:
    """去除 Markdown 标记"""
    text = re.sub(r"#{1,6}\s+", "", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*",   r"\1", text)
    text = re.sub(r"`(.+?)`",     r"\1", text)
    text = re.sub(r"^[-*]\s+", "• ", text, flags=re.MULTILINE)
    return text


def generate_pdf(plan_text: str, user_info: dict, user_name: str = "学员") -> bytes:
    """
    使用 ReportLab 生成学习规划 PDF。
    """
    font_name = _register_cn_font()
    buf = io.BytesIO()

    # 颜色定义
    COLOR_PRIMARY  = colors.HexColor("#6C63FF")
    COLOR_ACCENT   = colors.HexColor("#FF6584")
    COLOR_BG_DARK  = colors.HexColor("#0a0a12")
    COLOR_TEXT     = colors.HexColor("#e8e8f0")
    COLOR_SUBTEXT  = colors.HexColor("#8888aa")
    COLOR_CARD     = colors.HexColor("#13131f")

    # 页眉页脚
    def on_page(canvas, doc):
        canvas.saveState()
        w, h = A4
        # 页眉
        canvas.setStrokeColor(COLOR_PRIMARY)
        canvas.setLineWidth(0.5)
        canvas.line(20*mm, h - 14*mm, w - 20*mm, h - 14*mm)
        canvas.setFont(font_name, 8)
        canvas.setFillColor(COLOR_SUBTEXT)
        canvas.drawString(20*mm, h - 11*mm, "AI 学习路径规划助手  |  Powered by DeepSeek")
        canvas.drawRightString(w - 20*mm, h - 11*mm,
                               datetime.now().strftime("%Y-%m-%d"))
        # 页脚
        canvas.line(20*mm, 12*mm, w - 20*mm, 12*mm)
        canvas.drawCentredString(w / 2, 8*mm,
                                 f"{user_name} 的专属规划  ·  第 {doc.page} 页")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=22*mm, rightMargin=22*mm,
        topMargin=22*mm, bottomMargin=22*mm,
        title=f"{user_name}的AI学习规划",
        author="AI学习路径规划助手",
    )

    # 样式
    def style(name, font=font_name, size=10, color=COLOR_TEXT,
              leading=16, space_before=4, space_after=4,
              left_indent=0, bold=False):
        return ParagraphStyle(
            name,
            fontName=font,
            fontSize=size,
            textColor=color,
            leading=leading,
            spaceBefore=space_before,
            spaceAfter=space_after,
            leftIndent=left_indent,
        )

    s_cover_title  = style("ct",  size=28, color=COLOR_PRIMARY,  leading=36, space_before=0)
    s_cover_sub    = style("cs",  size=16, color=COLOR_ACCENT,   leading=22)
    s_cover_info   = style("ci",  size=11, color=COLOR_SUBTEXT,  leading=18)
    s_h1           = style("h1",  size=18, color=COLOR_PRIMARY,  leading=26, space_before=14, space_after=6)
    s_h2           = style("h2",  size=14, color=COLOR_ACCENT,   leading=20, space_before=12, space_after=4)
    s_h3           = style("h3",  size=11, color=COLOR_TEXT,     leading=16, space_before=8,  space_after=3)
    s_body         = style("bd",  size=9,  color=COLOR_SUBTEXT,  leading=15, space_before=2,  space_after=2)
    s_bullet       = style("bl",  size=9,  color=COLOR_SUBTEXT,  leading=15, space_before=1,  space_after=1, left_indent=8)

    story = []

    # ── 封面 ──────────────────────────────────────────────────────────────
    story.append(Spacer(1, 40*mm))
    story.append(Paragraph("AI 学习路径规划", s_cover_title))
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph("专属学习规划报告", s_cover_sub))
    story.append(Spacer(1, 10*mm))
    story.append(HRFlowable(width="100%", thickness=0.5,
                             color=COLOR_PRIMARY, spaceAfter=8))
    story.append(Paragraph(f"学员姓名：{user_name}", s_cover_info))
    story.append(Paragraph(
        f"生成时间：{datetime.now().strftime('%Y年%m月%d日')}", s_cover_info))
    story.append(Spacer(1, 6*mm))

    # 用户画像
    info_lines = [f"{k}：{'、'.join(v) if isinstance(v, list) else v}"
                  for k, v in user_info.items() if v]
    for line in info_lines:
        story.append(Paragraph(line, s_cover_info))

    story.append(PageBreak())

    # ── 规划正文 ──────────────────────────────────────────────────────────
    for line in plan_text.split("\n"):
        s = line.strip()
        if not s:
            story.append(Spacer(1, 2*mm))
            continue

        clean = _strip_markdown(s)
        # 转义 reportlab 特殊字符
        clean = clean.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        if s.startswith("# "):
            story.append(Paragraph(clean, s_h1))
        elif s.startswith("## "):
            story.append(HRFlowable(width="100%", thickness=0.3,
                                     color=COLOR_ACCENT, spaceBefore=6, spaceAfter=2))
            story.append(Paragraph(clean, s_h2))
        elif s.startswith("### "):
            story.append(Paragraph(clean, s_h3))
        elif s.startswith("•") or s.startswith("-"):
            story.append(Paragraph(clean, s_bullet))
        else:
            story.append(Paragraph(clean, s_body))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return buf.getvalue()


# ── 会话状态初始化 ──────────────────────────────────────────────────────────
def init_session():
    defaults = {
        "plan_text": None,
        "user_info_snapshot": None,
        "user_name": "",
        "submitted": False,
        "show_edit": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_session()

# ── 提示词 ─────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """你是一位资深的AI教育专家，拥有10年教学经验。请根据用户的学习背景、时间投入、目标偏好，生成一份详细、实用、循序渐进的AI学习规划。

规划需要包含：
1. 学习阶段划分（清晰的里程碑）
2. 每个阶段的核心知识点
3. 推荐学习资源（免费优先，注明链接或平台名）
4. 实践项目建议（从简到难）
5. 时间分配建议（周维度）
6. 常见问题预防与解决

要求：
- 使用 Markdown 格式输出，包含清晰的标题层级（#、##、###）
- 语言亲切、鼓励性，避免过于学术
- 内容需高度个性化，贴合用户实际情况
- 总字数 1500-3000 字"""


def build_user_prompt(info: dict) -> str:
    goals = "、".join(info.get("learning_goals", [])) or "未指定"
    return f"""请为以下用户生成个性化AI学习规划：

**技术背景**：{info.get('background', '未知')}
**每日学习时间**：{info.get('daily_time', '未知')}
**学习目标**：{goals}
**偏好学习方式**：{info.get('learn_style', '未知')}
**期望达成时间**：{info.get('timeline', '未知')}
**补充说明**：{info.get('extra', '无')}

请生成一份完整的、高度个性化的学习规划。"""


# ── 示例数据 ────────────────────────────────────────────────────────────────
EXAMPLE_DATA = {
    "user_name": "小明",
    "background": "有编程基础（了解 Python 基础语法）",
    "daily_time": "1小时",
    "learning_goals": ["职业转型", "AI副业"],
    "learn_style": "混合模式（视频+实战）",
    "timeline": "6个月",
    "extra": "希望能做出一个实际的 AI 项目展示给面试官",
}

# ── UI 主体 ─────────────────────────────────────────────────────────────────

# Hero
st.markdown('<div class="hero-badge">🚀 AI × 个性化规划</div>', unsafe_allow_html=True)
st.markdown('<h1 class="hero-title">你的专属 AI<br>学习路径规划师</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="hero-sub">回答 5 个问题，AI 为你定制从零到实战的完整学习地图，'
    '精确到每一周的计划。</p>',
    unsafe_allow_html=True,
)

# ── 顶部统计 ────────────────────────────────────────────────────────────────
mc1, mc2, mc3, mc4 = st.columns(4)
mc1.metric("🎓 覆盖方向", "12+")
mc2.metric("📚 推荐资源", "50+")
mc3.metric("⏱ 平均生成", "< 30s")
mc4.metric("📄 支持导出", "PDF")

st.markdown("<br>", unsafe_allow_html=True)

# ── 主内容：左侧表单 + 右侧结果 ────────────────────────────────────────────
left, right = st.columns([1, 1.15], gap="large")

with left:
    st.markdown('<div class="section-label">Step 01</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">填写学习档案</div>', unsafe_allow_html=True)

    # 快速填充示例
    col_ex, _ = st.columns([1, 2])
    with col_ex:
        if st.button("✨ 填入示例数据", key="example_btn"):
            for k, v in EXAMPLE_DATA.items():
                st.session_state[f"form_{k}"] = v
            st.rerun()

    with st.container():
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)

        user_name = st.text_input(
            "👤 你的名字（将出现在PDF中）",
            value=st.session_state.get("form_user_name", ""),
            key="input_name",
            placeholder="例：小明",
        )

        background = st.selectbox(
            "💻 当前技术背景",
            options=[
                "完全零基础（不会编程和数学）",
                "有编程基础（了解 Python 基础语法）",
                "有数学基础（线性代数/概率论）",
                "有相关经验（做过数据分析或机器学习）",
            ],
            index=["完全零基础（不会编程和数学）",
                   "有编程基础（了解 Python 基础语法）",
                   "有数学基础（线性代数/概率论）",
                   "有相关经验（做过数据分析或机器学习）"].index(
                st.session_state.get("form_background",
                                     "完全零基础（不会编程和数学）")
            ) if st.session_state.get("form_background") else 0,
            key="sel_background",
        )

        daily_time = st.radio(
            "⏰ 每日可学习时间",
            options=["30分钟", "1小时", "2小时", "3小时+"],
            index=["30分钟", "1小时", "2小时", "3小时+"].index(
                st.session_state.get("form_daily_time", "1小时")
            ) if st.session_state.get("form_daily_time") else 1,
            horizontal=True,
            key="radio_time",
        )

        learning_goals = st.multiselect(
            "🎯 学习目标（可多选）",
            options=["职业转型", "AI副业", "学术研究", "兴趣爱好", "提升工作效率"],
            default=st.session_state.get("form_learning_goals", ["职业转型"]),
            key="ms_goals",
        )

        learn_style = st.radio(
            "📖 偏好学习方式",
            options=["视频教程", "文字教程", "实战项目", "混合模式（视频+实战）"],
            index=["视频教程", "文字教程", "实战项目", "混合模式（视频+实战）"].index(
                st.session_state.get("form_learn_style", "混合模式（视频+实战）")
            ) if st.session_state.get("form_learn_style") else 3,
            horizontal=True,
            key="radio_style",
        )

        timeline = st.radio(
            "📅 期望达成时间",
            options=["3个月", "6个月", "1年", "长期学习"],
            index=["3个月", "6个月", "1年", "长期学习"].index(
                st.session_state.get("form_timeline", "6个月")
            ) if st.session_state.get("form_timeline") else 1,
            horizontal=True,
            key="radio_timeline",
        )

        extra = st.text_input(
            "💬 补充说明（可选）",
            value=st.session_state.get("form_extra", ""),
            key="input_extra",
            placeholder="例：希望能做出能展示的项目…",
        )

        st.markdown("</div>", unsafe_allow_html=True)

    # 生成按钮
    generate_btn = st.button("🚀 生成我的学习规划", use_container_width=True, key="gen_btn")

    # 重置按钮
    st.markdown('<div class="btn-secondary">', unsafe_allow_html=True)
    if st.button("🔄 重置表单", use_container_width=True, key="reset_btn"):
        keys_to_clear = [k for k in st.session_state if k.startswith(
            ("form_", "input_", "sel_", "radio_", "ms_")
        )]
        for k in keys_to_clear:
            del st.session_state[k]
        st.session_state.plan_text = None
        st.session_state.submitted = False
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


# ── 触发生成 ────────────────────────────────────────────────────────────────
if generate_btn:
    if not learning_goals:
        st.error("请至少选择一个学习目标 🎯")
    else:
        user_info = {
            "background": background,
            "daily_time": daily_time,
            "learning_goals": learning_goals,
            "learn_style": learn_style,
            "timeline": timeline,
            "extra": extra,
        }
        # 避免重复调用
        info_hash = json.dumps(user_info, sort_keys=True, ensure_ascii=False)
        if info_hash != st.session_state.get("user_info_snapshot"):
            with right:
                st.markdown('<div class="section-label">Step 02</div>', unsafe_allow_html=True)
                st.markdown('<div class="section-title">🎯 正在生成专属规划…</div>',
                            unsafe_allow_html=True)
                try:
                    # 流式渲染：一边接收一边展示
                    plan_container = st.empty()
                    plan = plan_container.write_stream(
                        stream_plan(build_user_prompt(user_info), SYSTEM_PROMPT)
                    )
                    # 流式结束后缓存结果
                    st.session_state.plan_text = plan
                    st.session_state.user_info_snapshot = info_hash
                    st.session_state.user_name = user_name or "学员"
                    st.session_state.user_info = user_info
                    st.session_state.submitted = True
                    logger.info(f"规划生成成功，共 {len(plan)} 字")
                except RuntimeError as e:
                    st.error(f"**生成失败**\n\n{e}")
                    logger.error(f"生成失败: {e}")
        else:
            st.session_state.submitted = True


# ── 结果展示 ────────────────────────────────────────────────────────────────
with right:
    if st.session_state.plan_text:
        st.markdown('<div class="section-label">Step 02</div>', unsafe_allow_html=True)

        name_display = st.session_state.user_name or "学员"
        st.markdown(
            f'<div class="section-title">🎉 {name_display} 的专属规划</div>',
            unsafe_allow_html=True,
        )

        # 操作行
        op1, op2, op3 = st.columns(3)

        # PDF 下载
        with op1:
            try:
                pdf_bytes = generate_pdf(
                    st.session_state.plan_text,
                    st.session_state.get("user_info", {}),
                    name_display,
                )
                st.download_button(
                    label="📄 下载 PDF",
                    data=pdf_bytes,
                    file_name=f"AI学习规划_{name_display}_{datetime.now().strftime('%Y%m%d')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except Exception as e:
                logger.error(f"PDF 生成失败: {e}")
                st.warning("PDF 生成失败，请检查字体文件")

        # 复制文本
        with op2:
            st.download_button(
                label="📋 下载文本",
                data=st.session_state.plan_text.encode("utf-8"),
                file_name=f"AI学习规划_{name_display}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        # 重新生成
        with op3:
            st.markdown('<div class="btn-secondary">', unsafe_allow_html=True)
            if st.button("🔁 重新生成", use_container_width=True, key="regen_btn"):
                st.session_state.user_info_snapshot = None
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # 可编辑开关
        edit_toggle = st.toggle("✏️ 开启编辑模式", value=st.session_state.show_edit,
                                key="edit_toggle")
        st.session_state.show_edit = edit_toggle

        if edit_toggle:
            edited = st.text_area(
                "编辑规划内容",
                value=st.session_state.plan_text,
                height=600,
                key="edit_area",
            )
            if st.button("保存修改", key="save_edit"):
                st.session_state.plan_text = edited
                st.success("已保存修改 ✅")
        else:
            # 折叠面板展示
            sections = re.split(r"(?=^## )", st.session_state.plan_text,
                                flags=re.MULTILINE)
            if len(sections) <= 1:
                st.markdown(
                    f'<div class="result-box">{st.session_state.plan_text}</div>',
                    unsafe_allow_html=True,
                )
            else:
                # 第一段（# 标题）直接展示
                if sections[0].strip():
                    st.markdown(sections[0])
                # 剩余 ## 段落用 expander
                for sec in sections[1:]:
                    title_line = sec.strip().split("\n")[0].replace("## ", "").strip()
                    with st.expander(f"📌 {title_line}", expanded=True):
                        st.markdown(sec)

    else:
        # 空状态占位
        st.markdown("""
<div style="
    text-align:center;
    padding: 5rem 2rem;
    background: #0d0d1a;
    border: 1px dashed #2a2a45;
    border-radius: 20px;
    color: #444466;
">
    <div style="font-size:3.5rem;margin-bottom:1rem;">🗺️</div>
    <div style="font-family:'Syne',sans-serif;font-size:1.1rem;font-weight:700;
                color:#666688;margin-bottom:0.5rem;">规划尚未生成</div>
    <div style="font-size:0.9rem;line-height:1.6;">
        填写左侧表单并点击<br>
        <strong style="color:#6C63FF">「生成我的学习规划」</strong><br>
        即可获得专属 AI 学习地图
    </div>
</div>
""", unsafe_allow_html=True)

# ── 底部说明 ────────────────────────────────────────────────────────────────
st.markdown("<br><hr>", unsafe_allow_html=True)
info_col1, info_col2, info_col3 = st.columns(3)
with info_col1:
    with st.expander("🔑 如何配置 API Key？"):
        st.markdown("""
1. 访问 [DeepSeek 开放平台](https://platform.deepseek.com/) 注册账号
2. 在「API Keys」页面创建新密钥
3. 在项目根目录创建 `.env` 文件：
```
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx
```
4. 重新启动应用即可
        """)
with info_col2:
    with st.expander("📦 中文 PDF 字体配置"):
        st.markdown("""
PDF 中文字体依赖以下任一文件（放在项目根目录）：

- `SimSun.ttf`（Windows 宋体）
- 或系统已安装 `wqy-zenhei`（Linux）
- 或系统已安装 PingFang（macOS）

若无中文字体，PDF 中文字符将显示为占位符，
建议下载并放置 `SimSun.ttf`。
        """)
with info_col3:
    with st.expander("🚀 本地部署步骤"):
        st.markdown("""
```bash
# 1. 克隆项目
git clone <repo_url> && cd ai_learning_planner

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置密钥
cp .env.example .env
# 编辑 .env 填入 DEEPSEEK_API_KEY

# 4. 启动
streamlit run app.py
```
        """)

st.markdown(
    '<p style="text-align:center;color:#333355;font-size:0.8rem;margin-top:1rem;">'
    'Built with ❤️ using Streamlit + DeepSeek API'
    '</p>',
    unsafe_allow_html=True,
)
