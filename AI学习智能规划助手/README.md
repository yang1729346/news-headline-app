# 🚀 AI 学习路径规划助手

基于 **Streamlit + DeepSeek API** 的个性化 AI 学习规划工具。填写 5 个简单问题，即可获得一份量身定制的 AI 学习路线图，支持导出 PDF / Markdown。

## 功能特性

| 功能 | 说明 |
|------|------|
| 🎯 个性化问卷 | 从技术背景、学习时间、目标等 5 个维度收集用户画像 |
| 🤖 AI 智能规划 | 调用 DeepSeek Chat 模型，生成结构化、可执行的学习路径 |
| 📄 PDF 导出 | 自动生成含封面、用户画像、完整规划的 PDF 报告（支持中文） |
| ✏️ 在线编辑 | 支持对 AI 生成的内容二次修改和调整 |
| 📋 Markdown 下载 | 一键导出 .md 格式，方便分享和存档 |
| ⚡ 会话缓存 | 相同表单数据不重复调用 API，节省额度 |
| 🔁 自动重试 | API 调用失败自动重试（最多 3 次，指数退避） |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API 密钥

在项目根目录创建 `.env` 文件：

```env
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx
```

> 获取密钥：[DeepSeek 开放平台](https://platform.deepseek.com/) → API Keys → 创建 API Key

### 3. 启动应用

```bash
streamlit run app.py
```

浏览器访问 `http://localhost:8501`

## 使用方法

1. 填写左侧表单：技术背景、每日学习时间、学习目标等
2. 点击 **"生成我的学习规划"**
3. 等待 AI 生成（约 20-40 秒），内容流式实时展示
4. 可在线编辑调整，或导出 PDF / Markdown

## 项目结构

```
ai-learning-path-planner/
├── app.py              # 主应用（单文件，含全部逻辑）
├── requirements.txt    # Python 依赖
├── .env                # 环境变量（不提交到 Git）
├── .gitignore
└── README.md           # 本文档
```

## 部署到 Streamlit Cloud

1. 将仓库 Fork 或推送到 GitHub
2. 登录 [share.streamlit.io](https://share.streamlit.io)
3. 选择仓库和入口文件 `app.py`
4. 在 Secrets 中配置 `DEEPSEEK_API_KEY`
5. 点击 Deploy

## PDF 中文支持

PDF 导出需要中文字体，脚本会自动尝试以下路径：

| 系统 | 字体 |
|------|------|
| Windows | `C:\Windows\Fonts\simhei.ttf`（黑体） |
| macOS | `/System/Library/Fonts/PingFang.ttc`（苹方） |
| Linux | `/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc`（文泉驿） |

如系统无中文字体，可手动下载放置到项目根目录，或在 Linux 上安装：

```bash
sudo apt-get install fonts-wqy-zenhei
```

## 技术栈

- **前端/框架**: Streamlit
- **AI 模型**: DeepSeek Chat（deepseek-chat）
- **PDF 生成**: ReportLab
- **API 协议**: OpenAI 兼容接口

## License

MIT
