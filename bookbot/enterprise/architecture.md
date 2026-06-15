# Bookbot Enterprise 架构

## 核心流程

```
用户请求 → Intent Parser (LLM) → Keyword Rewrite (LLM) → Search Engine
                                                              ↓
                                                Top 5 Results → LLM Judge → Best Match
                                                              ↓
                                                PDF Downloader → Delivery → User
```

## 模块设计

### 1. 意图解析 (Intent Parser)
- 输入: 用户消息
- 输出: 结构化意图 (书名、作者、版本、ISBN)
- LLM 调用: StepFun step-1-8k

### 2. 关键词改写 (Keyword Rewrite)
- 输入: 用户原始查询
- 输出: 多个搜索关键词变体
- LLM 调用: StepFun step-1-8k
- 目的: 提高召回率

### 3. 搜索引擎 (Search Engine)
- 本地书籍索引 (SQLite FTS)
- 多源搜索 (Z-Library, OpenLibrary, Internet Archive)
- 并发搜索，返回 Top 5

### 4. LLM 判别 (Judge)
- 输入: Top 5 结果 + 用户原始查询
- 输出: 最匹配的结果
- LLM 调用: StepFun step-1-8k

### 5. PDF 下载器
- 自动化脚本抓取 PDF
- 断点续传
- 去重校验

### 6. 记忆系统
- 短期记忆: Redis / 内存缓存 (TTL 24h)
- 用户隔离: 每个用户独立记忆
- 上下文维护: 最近 10 轮对话

### 7. 并发处理
- 线程池: ThreadPoolExecutor (max_workers=20)
- 消息队列: 内存队列 / Redis
- 限流: 每分钟 60 请求

## 数据库设计

### books 表
```sql
CREATE TABLE books (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    authors TEXT,
    edition TEXT,
    isbn TEXT UNIQUE,
    publisher TEXT,
    year INTEGER,
    pages INTEGER,
    category TEXT,
    description TEXT,
    pdf_url TEXT,
    source TEXT,  -- zlibrary, openlibrary, etc.
    download_status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_books_title ON books(title);
CREATE INDEX idx_books_isbn ON books(isbn);
CREATE INDEX idx_books_category ON books(category);
```

### user_sessions 表
```sql
CREATE TABLE user_sessions (
    user_id TEXT PRIMARY KEY,
    context TEXT,  -- JSON 格式，最近对话
    last_active TIMESTAMP,
    ttl INTEGER DEFAULT 86400  -- 24h
);
```

## API 推荐

### StepFun (推荐)
- 模型: step-1-8k (轻量), step-1-32k (标准)
- 价格: ¥0.005/1K tokens (8k), ¥0.015/1K tokens (32k)
- 特点: 中文理解好，速度快
- 用途: 意图解析、关键词改写、结果判别

### DeepSeek (备选)
- 模型: deepseek-chat
- 价格: ¥0.001/1K tokens
- 特点: 性价比高，推理能力强
- 用途: 结果判别、复杂推理

### 通义千问 (备选)
- 模型: qwen-turbo, qwen-plus
- 价格: ¥0.002/1K tokens (turbo)
- 特点: 稳定，国内可用
- 用途: 通用任务
