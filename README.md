# Bookbot 📚 闲鱼自动售书 Agent

> 闲鱼电子书自动客服 — 30 买家并发 · LLM 理解 + Python 检索 · 聊天直发 PDF

---

## 产品目标

支持 **30 个买家同时发消息**，系统自动完成：

1. 买家点开「聊一聊」→ **自动问候 + 找书指引**
2. 买家描述书籍（文字/图片）→ **LLM 提取关键词** → **Python 检索图书馆**
3. 召回候选 → **LLM 判别 Top5 或精准匹配** → 发书籍卡片（含封面图）+ 确认提示
4. 买家确认 → **聊天窗口直发 PDF** → 提示确认收货
5. 会话 **10 轮 / 24 小时** 后自动过期，减轻存储压力

**定价策略**：暂不固定，后续根据 LLM token 实际消耗量 + 书籍获取成本综合定价。

---

## 对话流程

```
买家点开聊天
    ↓
[Python] 自动问候 + 找书指引（零 token）
    ↓
买家描述书籍（书名/作者/版本/ISBN/图片）
    ↓
[LLM]  提取搜索关键词（描述详细时优先用原话）
    ↓
[Python] 关键词检索本地图书馆（不用 LLM 搜书）
    ↓
[Python] 候选列表压缩为极简格式（省 token）
    ↓
[LLM]  判别：自信 → 精准返回；不确定 → Top5 列表
    ↓
[Python] 发书籍信息卡片 + 封面图 +「是/不是」确认
    ↓
买家确认「是」→ [Python] 找 PDF → 聊天窗口发文件
    ↓
[Python]「已发货，请确认收货」→ 催促收货
```

### 状态机

| 状态 | 触发 | 动作 |
|------|------|------|
| `new` | 买家点开聊天 | 自动问候 |
| `waiting_query` | 等待描述 | 引导补充信息 |
| `searching` | 收到书籍描述 | LLM 关键词 + Python 检索 |
| `confirming` | 找到候选 | 发卡片 + 确认 |
| `delivering` | 买家确认 | 下载并发 PDF |
| `awaiting_receipt` | PDF 已发 | 催收货 |
| `closed` | 确认收货 | 结束 |

### 上下文管理

- 每用户独立会话，保留最近 **10 轮**对话
- **24 小时**无活动自动过期清零
- 过期后重新问候，不继承旧上下文

---

## 分工原则：LLM vs Python

| 任务 | 执行者 | 原因 |
|------|--------|------|
| 问候、确认、发货话术 | **Python 模板** | 固定文案，零 token |
| 理解买家描述、提取关键词 | **LLM** | 需要语义理解 |
| 识别买家发的书籍封面/截图 | **LLM 多模态** | 需要识图 |
| 图书馆关键词检索 | **Python** | 快、准、无 token 消耗 |
| 候选压缩 + Top5 判别 | **LLM** | 需要语义匹配 |
| PDF 下载与发送 | **Python** | 确定性操作 |
| 会话状态、过期、并发 | **Python** | 确定性逻辑 |

---

## LLM 推荐（含多模态识图）

Bookbot 的 LLM 调用分三档，按场景选模型，控制 token 成本：

### 推荐方案（国内首选）

| 场景 | 推荐模型 | 平台 | 理由 |
|------|----------|------|------|
| **买家发书籍截图/封面识图** | `qwen3-vl-flash` | [阿里云百炼](https://help.aliyun.com/zh/model-studio/vision) | 中文 OCR 强、识图性价比高、国内延迟低 |
| **书籍内页文字 OCR** | `qwen-vl-ocr` | 阿里云百炼 | 专攻文字识别，比通用 VL 更省 |
| **关键词提取 / Top5 判别** | `qwen-turbo` 或 `deepseek-chat` | 百炼 / DeepSeek | 纯文本、极低成本 |
| **复杂模糊描述推理** | `qwen3-vl-plus` | 阿里云百炼 | 仅在高置信度不足时启用 |

### 备选方案

| 模型 | 适合场景 | 注意 |
|------|----------|------|
| **Gemini 2.5 Flash** | 大批量识图、英文书封面 | 需海外 API，国内延迟较高 |
| **GPT-4o** | 复杂图文混合理解 | 价格较高，$2.5/1M input |
| **StepFun step-1-8k** | 纯中文文本理解 | 无原生多模态，仅文本任务 |

### 推荐组合（性价比最优）

```
文本流水线（每单约 2 次 LLM 调用）：
  关键词提取  → deepseek-chat     （~300 tokens，¥0.001/1K）
  候选判别    → deepseek-chat     （~500 tokens，极简输入）

买家发图片时额外 1 次：
  封面/OCR识图 → qwen3-vl-flash   （识图 + 提取书名作者）
```

### 多模态接入示例

```python
# 买家发书籍截图时，用 Qwen-VL 识图
messages = [{
    "role": "user",
    "content": [
        {"image": "https://..."},  # 或 base64
        {"text": "识别这本书的书名、作者、版本、ISBN，返回JSON"}
    ]
}]
# API: https://dashscope.aliyuncs.com/compatible-mode/v1
# 模型: qwen3-vl-flash
```

### 定价与 token 追踪（待定）

后续定价将基于：

```
售价 = 基础服务费 + (LLM_input_tokens × 输入单价 + LLM_output_tokens × 输出单价) × 倍率
```

需在 `bookbot/pipeline/` 中记录每单 LLM 调用次数和 token 数，作为定价依据。

---

## 图书馆检索设计（待书单 AI 填充）

> 检索模块接口已预留，**图书馆数据由独立 AI 采集后入库**。当前临时回退到多源网络搜索。

### 设计目标：快 · 准 · 省 的权衡

| 层级 | 方式 | 速度 | 精度 | 适用 |
|------|------|------|------|------|
| L0 | **ISBN 精确匹配** | <1ms | 100% | 买家给了 ISBN |
| L1 | **FTS 全文索引**（title+author） | <10ms | 85% | 有明确书名 |
| L2 | **关键词倒排索引**（预计算标签） | <10ms | 75% | 模糊描述 |
| L3 | **分类过滤**（学科缩小范围） | <5ms | 辅助 | 大类确定时 |

**原则**：Python 做 L0-L2 检索，LLM 不做搜索；LLM 只在 L0-L2 召回后再做语义判别。

### 书单入库格式（推荐）

采用 **JSONL 入库 + SQLite 检索** 双文件策略：

**① 入库文件 `books.jsonl`（书单 AI 输出，一行一本书）**

```jsonl
{"id":"bk_000001","title":"C++ Primer 第5版","title_en":"C++ Primer","authors":["Stanley Lippman","Josée Lajoie"],"edition":"5","isbn13":"9780321714114","publisher":"Addison-Wesley","year":2012,"pages":976,"lang":"en","category_l1":"工学","category_l2":"计算机","category_l3":"编程语言","tags":["c++","primer","编程"],"keywords":["C++ Primer 第5版","Stanley Lippman C++","C++ Primer 5th"],"cover":"covers/bk_000001.jpg","pdf":"pdfs/bk_000001.pdf","source":"zlibrary"}
```

**② 字段说明**

| 字段 | 必填 | 用途 |
|------|------|------|
| `id` | ✅ | 主键，发货时定位 PDF |
| `title` | ✅ | FTS 检索 |
| `authors` | ✅ | FTS + 显示 |
| `isbn13` | 推荐 | L0 精确匹配（最高优先级） |
| `edition` | 推荐 | 版本消歧 |
| `category_l1/l2/l3` | 推荐 | 学科分类过滤（教材/文学/理学…） |
| `tags` | 推荐 | 预计算标签，L2 倒排索引 |
| `keywords` | 推荐 | 书单 AI 预生成搜索词，直接供 Python 匹配 |
| `cover` | 推荐 | 确认时发封面图 |
| `pdf` | ✅ | 本地 PDF 路径，发货用 |

**③ 检索索引（Python 自动构建，无需 AI 填写）**

```sql
-- 主表
books(id, title, title_en, authors, edition, isbn13, publisher, year, pages,
      category_l1, category_l2, category_l3, cover, pdf, source)

-- FTS5 全文索引（title + authors + tags）
books_fts(title, authors, tags, keywords, content='books', content_rowid='rowid')

-- 关键词倒排（加速模糊匹配）
keyword_index(keyword, book_id)
```

**④ 给 LLM 的极简候选格式（省 token）**

```json
[{"i":1,"t":"C++ Primer","a":"Lippman","e":"5th","isbn":"9780321714114","pg":976}]
```

### 学科分类参考（闲鱼热门电子书）

| 大类 | 小类示例 |
|------|----------|
| 工学 | 计算机、电子、机械、土木、化工 |
| 理学 | 数学、物理、化学、生物、统计 |
| 文学 | 小说、散文、诗歌、外国文学 |
| 经管 | 经济学、金融、管理、营销 |
| 法学 | 民法、刑法、宪法 |
| 医学 | 临床、护理、药学 |
| 教育学 | 教育学原理、心理学、考试 |
| 艺术 | 设计、音乐、美术 |

教材类（高等数学、线性代数、概率论、四六级、考研）是闲鱼电子书交易量最大的品类，书单 AI 应优先覆盖。

---

## 闲鱼接入方案

### 官方方式（长期目标）

闲鱼有官方开放平台，但门槛较高：

| 项目 | 说明 |
|------|------|
| 平台地址 | [闲鱼开放平台](https://open.goofish.com/) / [淘宝开放平台](https://open.taobao.com/) |
| 准入 | **企业资质**，需签约，小程序仅面向**受邀服务商** |
| 部署 | 服务端 API 必须部署在 **聚石塔** 环境 |
| 消息推送 | TMC 消息服务（`taobao.tmc.messages.consume`） |

#### 官方入驻实操指南（手把手）

> **先说清楚**：官方路线解决的是 **订单 + 虚拟发货**，**不能**解决普通卖家私信自动回复。Bookbot 私信仍要靠 WebSocket/Playwright；官方路线用来让 PDF 发货、付款确认更合规。

**你需要提前准备：**

| 材料 | 要求 |
|------|------|
| 企业营业执照 | 有限责任公司或股份有限公司 |
| 企业淘宝账号 | 与签约主体一致，完成企业实名 |
| 企业支付宝 | 与淘宝账号绑定，完成实名认证 |
| 企业闲鱼账号 | **不要用个人号**，后期不可变更 |
| 业务说明文档 | MRD/PRD：电子书代找、虚拟商品自动发货 |
| 聚石塔账号 | [聚石塔控制台](https://console.open.taobao.com/) |

**主体一致性（审核必查）：**

```
淘宝开放平台入驻主体 = 闲鱼账号主体 = 合同签约主体
```

---

**第 1 步：注册淘宝企业账号**

1. 打开 [淘宝企业账号注册](https://member1.taobao.com/member/reg/fast/fast_reg.htm)
2. 用**签约企业**信息注册，同步创建企业支付宝并完成实名
3. 登录 [淘宝开放平台](https://open.taobao.com/)，选择 **企业身份入驻**

---

**第 2 步：入驻淘宝开放平台（应用软件开发商）**

1. 点击「立即入驻」→ 选择 **应用软件开发商**
   - 文档：[生态伙伴入驻指南](https://developer.alibaba.com/docs/doc.htm?treeId=478&articleId=120867)
2. 按指引完成：风控扫描 → 企业资料 → 实人认证
3. 若看不到「阿里生态API开发」选项，去 [入驻工作台](https://work.open.taobao.com/open-console-enter) 申请 **应用软件开发商** 或 **闲鱼开发者** 身份
4. 审核约 **5–10 个工作日**

---

**第 3 步：申请 AppKey（Bookbot 需要 B 端）**

在淘宝开放平台 → 创建应用 → 选择 **阿里生态API开发**：

| 应用类型 | 类目 | Bookbot 是否需要 |
|----------|------|------------------|
| 商家端 AppKey | **闲鱼垂直行业-B端** | ✅ **必须**（订单、虚拟发货） |
| 小程序 AppKey | 闲鱼垂直行业-C端 | ❌ 暂不需要（除非做小程序） |

**商家端 AppKey 申请：**

1. 创建应用 → 阿里生态API开发 → **闲鱼垂直行业-B端**
2. 填写业务说明（可参考）：
   ```
   业务：闲鱼电子书虚拟商品自动客服
   功能：买家下单后自动匹配书籍、虚拟发货 PDF、订单状态查询
   用户：闲鱼个人卖家（虚拟商品类目）
   ```
3. 上传 MRD/PRD（业务背景文档）
4. 发起审批后，**联系闲鱼运营小二**推进（小程序目前**定向邀请**，未经邀请可能不通过）

---

**第 4 步：注册闲鱼三方开放平台**

1. 打开 [闲鱼三方开放平台](https://open.goofish.com/)
2. 用**企业闲鱼账号**登录（非个人号）
3. 右上角「+申请注册」，填写：
   - **淘宝 nick**：淘宝账号名（不是邮箱）
   - **小程序名称**：仔细想，**后续不可改**
   - **申请业务说明**：电子书虚拟商品自动发货系统
4. 将 AppKey 同步给运营小二，等待 **AppKey 回填**

---

**第 5 步：申请 API 权限（按最小权限）**

在闲鱼开放平台 → 对应应用 →「申请权限」，Bookbot 建议申请：

| 权限/API | 用途 |
|----------|------|
| `orderQuery` | 查询买家是否已付款 |
| `orderVirtualDelivery` | **PDF 虚拟发货**（核心） |
| `refundQuery` | 处理退款查询 |
| `orderClose` | 发货前关闭异常订单 |
| `userInfoQuery` | 获取买家基础信息 |

消息订阅（TMC）：

| Topic | 用途 |
|-------|------|
| `idle_autotrade_OrderStateSync` | 买家付款后自动触发发货 |

> 权限申请文档：[快速接入 - 申请权限](https://open.goofish.com/doc/quick-start.html#32-申请api权限申请此权限后才能正常调通api)

---

**第 6 步：部署到聚石塔（强制要求）**

闲鱼要求：**所有后端 API 必须部署在聚石塔**，不能用你自己的 `101.132.104.233` 直接调 TOP API。

1. 登录 [聚石塔控制台](https://console.open.taobao.com/)
2. 购买云服务器（与淘宝账号同主体）
3. 将 Bookbot 部署到聚石塔机器上
4. API 调用地址：`https://gw.api.taobao.com/router/rest`

**调用示例（虚拟发货）：**

```bash
curl -X POST 'https://gw.api.taobao.com/router/rest' \
  -d 'method=alibaba.idle.isv.goosefish.virtual.delivery' \
  -d 'app_key=你的AppKey' \
  -d 'session=卖家授权token' \
  -d 'timestamp=2026-06-14 12:00:00' \
  -d 'v=2.0' \
  -d 'sign=签名' \
  -d 'format=json'
```

文档：[服务端接入文档](https://open.goofish.com/doc/development/dev/server.html)

---

**第 7 步：发布闲鱼商品 + 联调**

1. 用卖家闲鱼账号发布一款 **通用虚拟商品**（电子书代找服务）
2. 把商品链接发给闲鱼技术，获取固定 **商品 ID**（后续创单用）
3. 线上联调（**不支持预发环境**，只能线上验证）：
   - 买家下单 → TMC 收到付款消息 → Bookbot 找书 → 虚拟发货 API 发 PDF
4. 订阅 TMC 消息：[消息服务文档](https://open.alitrip.com/docs/doc.htm?articleId=101663)

---

**官方路线时间线（预估）**

| 阶段 | 时间 | 你要做的事 |
|------|------|------------|
| 准备材料 | 1–3 天 | 营业执照、企业账号、业务文档 |
| 开放平台入驻 | 5–10 工作日 | 淘宝开放平台 + 闲鱼开放平台 |
| AppKey 审批 | 不确定 | 需运营邀请，可能数周 |
| 聚石塔部署 | 1–2 天 | 买服务器、迁移 Bookbot |
| 线上联调 | 3–5 天 | 商品发布、付款测试、虚拟发货 |

---

**官方路线 vs Bookbot 各模块**

| Bookbot 功能 | 官方 API 能否解决 | 替代方案 |
|--------------|-------------------|----------|
| 私信自动问候/回复 | ❌ 无公开 API | WebSocket 机器人 / Playwright |
| 买家付款检测 | ✅ TMC 订单消息 | 目前靠消息内容判断 |
| PDF 虚拟发货 | ✅ `orderVirtualDelivery` | 目前聊天窗口发文件 |
| 确认收货催促 | ⚠️ 部分（订单状态） | 私信提醒 |
| 30 买家并发聊天 | ❌ | 自建 Agent + 机器人 |

**推荐策略：两条腿走路**

```
腿 1（现在）  开源闲鱼机器人(WebSocket) + Bookbot Reply API  →  解决私信
腿 2（并行申请）  官方开放平台 + 聚石塔  →  解决付款后正规虚拟发货
```

**腿 1 你现在就能做（无需资质）：**

1. 部署 [xianyu-auto-reply](https://github.com/GuDong2003/xianyu-auto-reply-fix)（WebSocket 收发消息）
2. 启动 Bookbot 回复 API：`python3 scripts/reply_api.py`
3. 在机器人配置里填回调：`http://127.0.0.1:8080/xianyu/reply`

#### 方案 A 部署步骤（个人号，完整流程）

**你的服务器：** `101.132.104.233`（Ubuntu 22.04，2核2G）

**第一步：重置 SSH 密码（阿里云控制台）**

1. 打开阿里云 → 轻量应用服务器 → 你的实例 `Ubuntu-qosr`
2. 点 **重置密码** → 设一个新 root 密码 → 重启实例

**第二步：从 Mac 上传代码**

```bash
cd ~/Desktop/Bookbot
export BOOKBOT_SERVER_PASSWORD='你刚设的密码'
bash scripts/deploy_to_server.sh
```

**第三步：SSH 登录服务器，一键部署**

```bash
ssh root@101.132.104.233
cd /opt/bookbot && bash scripts/setup_plan_a.sh
```

**第四步：闲鱼号登录（扫码，最重要）**

在服务器上启动闲鱼机器人：

```bash
cd /opt/xianyu-auto-reply
source venv/bin/activate
python Start.py
```

然后在**你自己电脑的浏览器**打开（需先 SSH 端口转发）：

```bash
# 从 Mac 上另开终端，把机器人管理页转到本地
ssh -L 9000:127.0.0.1:9000 root@101.132.104.233
```

浏览器打开 **`http://localhost:9000`**，注册管理员账号 → 添加闲鱼账号 → **闲鱼 App 扫码登录**。

> 也可以用 Mac 本地登录后上传 Cookie：
> ```bash
> export BOOKBOT_SERVER_PASSWORD='你的密码'
> python3 local_cookie_saver.py
> ```

**第五步：配置机器人回调 Bookbot**

在机器人 Web 管理页 → **AI 回复** / **API 回复** → 填入：

```
http://127.0.0.1:8080/xianyu/reply
```

**第六步：测试**

```bash
# 测试 Bookbot API
curl http://101.132.104.233:8080/health

# 用闲鱼另一个号给你的卖家号发消息，看是否自动回复
```

**架构图：**

```
买家发私信 → 闲鱼服务器
                ↓ WebSocket
         xianyu-auto-reply（你的闲鱼号已登录）
                ↓ POST /xianyu/reply
         Bookbot Reply API（找书、确认、回复）
                ↓ 返回回复文字
         xianyu-auto-reply → 自动发给买家
```

---

| API | 用途 | 文档 |
|-----|------|------|
| `alibaba.idle.isv.goosefish.virtual.delivery` | **虚拟发货**（无物流，适合 PDF） | [服务端接入文档](https://open.goofish.com/doc/development/dev/server.html) |
| `alibaba.idle.isv.order.query` | 订单查询 | 同上 |
| `idle_autotrade_OrderStateSync` | 订单状态变更消息 | TMC 订阅 |
| `alibaba.idle.local.message.send` | 同城 IM 消息（范围有限） | [TOP API](https://open.alitrip.com/docs/api.htm?apiId=73775) |

**关键结论：**

- 官方 API 侧重 **订单和虚拟发货**，不提供普通卖家的 **私信聊天 API**
- 个人卖家自动回复私信，官方没有公开可用的标准接口
- 长期建议：注册企业开发者 → 申请「闲鱼垂直行业-B端」→ 用虚拟发货 API 正规发货

### 当前方案（短期可用）

| 方案 | 原理 | 优点 | 缺点 |
|------|------|------|------|
| **Playwright 浏览器自动化** ✅ 当前 | 模拟浏览器操作消息页 | 无需资质，快速上线 | 页面改版需维护选择器 |
| **WebSocket 协议** 中期 | 逆向闲鱼消息长连接 | 实时性好，资源占用低 | 协议变更风险，社区方案 |
| **官方虚拟发货 API** 长期 | 正规订单链路发货 | 合规、稳定 | 需企业资质 + 聚石塔 |

**演进路线：**

```
Phase 1（现在）  Playwright 轮询 + 聊天发 PDF
Phase 2（优化）  WebSocket 实时消息（参考 xianyu-auto-reply 社区方案）
Phase 3（合规）  申请开放平台 → 虚拟发货 API + TMC 订单消息
```

### PDF 交付方式

**首选：闲鱼聊天窗口直接发文件**（当前 `XianyuMessenger.send_file()` 实现）。

备选：虚拟发货 API（`alibaba.idle.isv.goosefish.virtual.delivery`）发下载链接，需官方资质。

---

## 快速启动

```bash
# 1. 安装依赖
pip install -r requirements.txt
playwright install chromium

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，填入 LLM API Key 和闲鱼 Cookie

# 3. 测试对话流水线（不需要闲鱼）
python3 tests/test_pipeline.py
python3 scripts/sales_daemon.py --test "C++ Primer 第5版"

# 4. 启动销售守护进程（30 买家并发）
python3 scripts/sales_daemon.py --workers 30
```

### 环境变量

```bash
# LLM - 文本任务
LLM_PROVIDER=deepseek          # deepseek / stepfun / openai / qwen
LLM_API_KEY=your_api_key
LLM_MODEL=deepseek-chat
LLM_API_BASE=https://api.deepseek.com/v1

# LLM - 多模态识图（可选，买家发图片时启用）
VLM_PROVIDER=qwen
VLM_API_KEY=your_dashscope_key
VLM_MODEL=qwen3-vl-flash
VLM_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1

# 会话
BOOKBOT_SESSION_DB=data/sales_sessions.db
MAX_CONCURRENT_BUYERS=30

# 闲鱼
XIANYU_COOKIE_FILE=xianyu_cookies.json
XIANYU_POLL_INTERVAL=5

# 下载
BOOKBOT_DOWNLOAD_DIR=data/downloads
```

### 闲鱼 Cookie 配置

```bash
# 本地登录闲鱼后上传 Cookie 到服务器
export BOOKBOT_SERVER_PASSWORD='你的密码'
python3 local_cookie_saver.py
```

### 服务器部署

```bash
python3 scripts/deploy_sales.py 101.132.104.233 --setup-service
```

---

## 项目结构

```
bookbot/
├── pipeline/               # 核心销售流水线（主路径）
│   ├── sales_agent.py      # 状态机 Agent
│   ├── session.py          # 10轮/24h 会话管理
│   ├── llm_orchestrator.py # LLM 关键词 + 判别
│   ├── search_provider.py  # 图书馆检索接口（Stub）
│   ├── templates.py        # 固定话术（零 token）
│   └── states.py           # 对话状态定义
├── xianyu/
│   ├── messenger.py        # 闲鱼消息收发（Playwright）
│   ├── browser.py          # 浏览器自动化
│   └── listener.py         # 消息轮询
├── enterprise/             # 企业版模块（LLM 客户端等）
├── searchers/              # 多源网络搜索（临时回退）
├── pricing/                # 定价引擎（待定，按 token 消耗定价）
└── agent/                  # 旧版 Agent（已弃用，保留参考）

scripts/
├── sales_daemon.py         # 销售守护进程（30 并发）
└── deploy_sales.py         # 服务器部署
```

---

## 系统能力清单

### 已完成

- [x] 对话状态机（问候 → 检索 → 确认 → 发货 → 催收货）
- [x] 固定话术模板（问候/确认/发货，零 token）
- [x] LLM 关键词提取 + 极简候选判别
- [x] 会话 10 轮 / 24h 过期
- [x] 30 买家并发（Agent 线程池 + Playwright 单线程发送）
- [x] 图书馆检索接口（Stub，等书单 AI 填充）
- [x] PDF 下载 + 聊天发文件
- [x] 闲鱼 Cookie 管理工具

### 待完成

- [ ] 图书馆数据入库（等书单 AI）
- [ ] 多模态识图接入（买家发书籍截图）
- [ ] LLM token 消耗追踪（为定价提供数据）
- [ ] 闲鱼 WebSocket 实时消息（替代轮询）
- [ ] 官方虚拟发货 API 对接（需企业资质）
- [ ] 定价引擎（基于 token 成本）
- [ ] 封面图自动发送验证（实机测试）
- [ ] 监控告警（Cookie 过期、服务宕机）

---

## 参考链接

- [闲鱼开放平台](https://open.goofish.com/)
- [闲鱼服务端接入文档](https://open.goofish.com/doc/development/dev/server.html)
- [淘宝开放平台 TMC 消息服务](https://open.alitrip.com/docs/doc.htm?articleId=101663)
- [通义千问 VL 视觉理解](https://help.aliyun.com/zh/model-studio/vision)
- [百炼模型价格](https://help.aliyun.com/zh/model-studio/model-pricing)
- [alibaba.idle.local.message.send](https://open.alitrip.com/docs/api.htm?apiId=73775)
