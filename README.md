# 新闻头条 App (News Headline App)

基于 **Vue 3 + Vant + FastAPI + MySQL** 的全栈新闻资讯移动端应用，支持多语言、AI 智能问答、个性化推荐等功能。

## 项目结构

```
news-headline-app/
├── backend/                          # FastAPI 后端服务
│   ├── main.py                       # 应用入口
│   ├── init_db.py                    # 数据库初始化
│   ├── config/
│   │   ├── db_conf.py                # 数据库配置
│   │   └── cache_conf.py             # Redis 缓存配置
│   ├── routers/                      # API 路由
│   │   ├── news.py                   # 新闻接口
│   │   ├── users.py                  # 用户接口
│   │   ├── favorite.py               # 收藏接口
│   │   ├── history.py                # 浏览历史接口
│   │   └── ai.py                     # AI 问答接口
│   ├── models/                       # SQLAlchemy 模型
│   ├── schemas/                      # Pydantic 数据模型
│   ├── crud/                         # 数据库操作
│   └── utils/                        # 工具函数（认证、缓存等）
├── frontend/                         # Vue 3 移动端前端
│   ├── src/
│   │   ├── views/                    # 页面组件
│   │   │   ├── Home.vue              # 首页（新闻列表）
│   │   │   ├── Category.vue          # 分类浏览
│   │   │   ├── NewsDetail.vue        # 新闻详情
│   │   │   ├── Favorite.vue          # 收藏
│   │   │   ├── History.vue           # 浏览历史
│   │   │   ├── AIChat.vue            # AI 智能问答
│   │   │   ├── Login.vue             # 登录
│   │   │   ├── Register.vue          # 注册
│   │   │   ├── My.vue                # 个人中心
│   │   │   ├── Profile.vue           # 资料编辑
│   │   │   └── Settings.vue          # 设置
│   │   ├── components/               # 通用组件
│   │   ├── store/                    # Vuex 状态管理
│   │   ├── router/                   # 路由配置
│   │   ├── i18n/                     # 国际化（中/英文）
│   │   └── config/                   # API 配置
│   ├── package.json
│   └── vite.config.js
├── docs/                             # 项目文档
│   ├── API接口规范文档.md             # API 接口文档
│   ├── database.sql                  # 数据库建表 SQL
│   └── 项目后端设计说明文档.md        # 后端设计说明
├── .env.example                      # 环境变量示例
├── .gitignore
└── README.md
```

## 快速开始

### 前置条件

- Python 3.10+
- Node.js 18+
- MySQL 8.0+
- Redis（可选，用于缓存）

### 1. 后端启动

```bash
# 进入后端目录
cd backend

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
# 复制 .env.example 到项目根目录并填写配置
cp ../.env.example ../.env

# 初始化数据库
python init_db.py

# 启动服务
python main.py
# 或
uvicorn main:app --host 127.0.0.1 --port 8001 --reload
```

### 2. 前端启动

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

### 3. 访问应用

- 前端页面：http://localhost:5173
- 后端 API：http://localhost:8001
- API 文档：http://localhost:8001/docs

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端框架 | Vue 3 + Vite |
| 移动端 UI | Vant 4 |
| 状态管理 | Vuex 4 |
| 路由 | Vue Router 4 |
| 国际化 | vue-i18n (中/英) |
| 后端框架 | FastAPI |
| 数据库 | MySQL + SQLAlchemy (异步) |
| 缓存 | Redis |
| AI 对话 | DashScope (通义千问) |

## 功能特性

- 📰 **新闻资讯**：分类浏览、关键词搜索、文章详情
- 🤖 **AI 智能问答**：基于通义千问的新闻对话助手
- 👤 **用户系统**：注册登录、JWT 认证
- ❤️ **收藏功能**：收藏/取消收藏新闻
- 📚 **浏览历史**：自动记录浏览记录
- 🌐 **多语言**：支持中文和英文切换
- 🎨 **主题切换**：支持明暗主题

## License

MIT
