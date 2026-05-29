# API.md

# API 接口文档

---

## 一、概述

### 1.1 基础信息
- **Base URL**：本地开发 `http://localhost:9000`，生产环境 `http://121.199.3.189`
- **协议**：HTTP/1.1
- **数据格式**：所有请求和响应均使用 `application/json`
- **字符编码**：UTF-8

### 1.2 环境变量
参考 `.env.example` 配置以下 API Key：
| 变量 | 用途 |
|:---|:---|
| `DASHSCOPE_API_KEY` | 阿里云百炼 LLM + Embedding |
| `AMAP_API_KEY` | 高德地图（天气 + 茶馆搜索） |
| `TAVILY_API_KEY` | Tavily 联网搜索 |
| `CORS_ORIGINS` | 跨域白名单，默认为 `*` |

---

## 二、接口列表

### 2.1 对话接口

**端点**：`POST /chat`

**描述**：接收用户消息，返回 Agent 生成的回复。支持多轮对话，通过 `session_id` 区分会话。

**请求体（JSON）**：
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| user_id | string | 是 | - | 用户唯一标识 |
| message | string | 是 | - | 用户输入的文本消息 |
| session_id | string | 否 | "default" | 会话 ID，同一用户不同会话隔离上下文 |
| city | string | 否 | "北京" | 用户所在城市，用于天气推荐和茶馆搜索的默认位置 |

**请求示例**：
```json
{
  "user_id": "user_001",
  "message": "蜜兰香用盖碗怎么泡",
  "session_id": "session_20260525",
  "city": "天津"
}
```

**响应体（JSON）**：
| 参数 | 类型 | 说明 |
|:---|:---|:---|
| response | string | Agent 的回复内容 |
| scene | string | 当前命中的场景 ID（S1-S8），无匹配时为空 |

**响应示例**：
```json
{
  "response": "好的，蜜兰香属于凤凰单丛，用盖碗冲泡建议如下：……",
  "scene": "S1"
}
```

**状态码**：
| 状态码 | 说明 |
|:---|:---|
| 200 | 请求成功 |
| 422 | 请求参数校验失败 |
| 500 | 服务器内部错误 |

---

### 2.2 会话消息恢复

**端点**：`GET /chat/{user_id}/{session_id}`

**描述**：获取指定会话的完整消息历史，用于前端切换会话时恢复对话。

**请求示例**：
```
GET /chat/user_001/session_20260525
```

**响应示例**：
```json
{
  "messages": [
    {"role": "user", "content": "蜜兰香用盖碗怎么泡"},
    {"role": "assistant", "content": "好的，蜜兰香属于凤凰单丛……"}
  ]
}
```

---

### 2.3 对话历史接口

**端点**：`GET /history/{user_id}`

**描述**：获取指定用户的对话历史摘要，按时间倒序排列。

**查询参数**：
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| limit | int | 否 | 10 | 返回条数上限 |
| offset | int | 否 | 0 | 偏移量，用于分页 |

**请求示例**：
```
GET /history/user_001?limit=5
```

**响应示例**：
```json
{
  "sessions": [
    {"session_id": "session_20260525", "summary": "冲泡蜜兰香（盖碗）"},
    {"session_id": "session_20260524", "summary": "六大茶类区别、天气推荐"}
  ],
  "total": 2
}
```

---

### 2.4 删除对话历史

**端点**：`DELETE /history/{user_id}/{session_id}`

**描述**：删除指定用户的单个会话记录。

**请求示例**：
```
DELETE /history/user_001/session_20260525
```

**响应示例**：
```json
{"deleted": true, "count": 1}
```

---

### 2.5 清空全部历史

**端点**：`DELETE /history/{user_id}`

**描述**：删除指定用户的全部对话历史。

**请求示例**：
```
DELETE /history/user_001
```

**响应示例**：
```json
{"deleted": true, "count": 5}
```

---

### 2.6 品鉴笔记接口

**端点**：`GET /notes/{user_id}`

**描述**：获取用户保存的品鉴笔记列表。

**查询参数**：
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| limit | int | 否 | 10 | 返回条数上限 |
| tea_name | string | 否 | 无 | 按茶品名称筛选 |

**请求示例**：
```
GET /notes/user_001?tea_name=蜜兰香
```

**响应示例**：
```json
{
  "notes": [
    {
      "id": "note_001",
      "content": "干茶条索紧结，乌褐油润。香气蜜香浓郁……",
      "tea_name": "蜜兰香",
      "date": "2026-05-25"
    }
  ],
  "total": 1
}
```

---

### 2.7 删除品鉴笔记

**端点**：`DELETE /notes/{user_id}/{note_id}`

**描述**：删除指定用户的单条品鉴笔记。

**请求示例**：
```
DELETE /notes/user_001/note_001
```

**响应示例**：
```json
{"deleted": true}
```

---

### 2.8 健康检查接口

**端点**：`GET /health`

**描述**：服务健康检查。

**请求示例**：
```
GET /health
```

**响应示例**：
```json
{
  "status": "ok",
  "version": "1.0.0"
}
```

---

### 2.9 Swagger 调试界面

**端点**：`GET /docs`

**描述**：FastAPI 自动生成的交互式 API 文档（Swagger UI），可直接在浏览器中测试所有端点。

---

## 三、错误码定义

| HTTP 状态码 | 说明 |
|:---|:---|
| 400 | 请求参数不合法 |
| 404 | 资源不存在 |
| 422 | 参数校验失败（FastAPI 自动返回详细错误） |
| 500 | 服务器内部错误，如 LLM 超时、工具调用失败 |

---

## 四、鉴权说明（当前版本）

MVP 阶段未实现用户认证，所有接口可直接访问。`user_id` 由前端生成并持久化（如 localStorage UUID），用于区分不同用户数据。

---

## 五、前端对接示例

```javascript
async function sendMessage(userId, message, sessionId, city) {
  const response = await fetch('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      user_id: userId,
      message: message,
      session_id: sessionId,
      city: city || '北京'
    })
  });
  const data = await response.json();
  return data;
}

async function loadHistory(userId) {
  const resp = await fetch(`/history/${userId}`);
  return await resp.json();
}

async function deleteSession(userId, sessionId) {
  const resp = await fetch(`/history/${userId}/${sessionId}`, { method: 'DELETE' });
  return await resp.json();
}
```

---

## 六、版本历史

| 版本 | 日期 | 变更内容 |
|:---|:---|:---|
| V1.0 | 2026-05-25 | 初始版本，定义 `/chat`、`/history`、`/notes`、`/health` |
| V1.1 | 2026-05-27 | 新增消息恢复、DELETE 端点、Swagger `/docs`，共 9 个端点 |
| V1.2 | 2026-05-29 | 补齐缺失端点文档，修正响应结构，新增 `city` 参数说明 |

---

**文档结束。后续接口变更须同步更新本文档。**
