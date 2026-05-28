# API.md

# API 接口文档


---

## 一、概述

### 1.1 基础信息
- **Base URL**：`http://<host>:<port>`（本地开发默认 `http://localhost:8000`，生产环境为阿里云 ECS 公网 IP）
- **协议**：HTTP/1.1
- **数据格式**：所有请求和响应均使用 `application/json`
- **字符编码**：UTF-8

### 1.2 通用响应格式
成功响应：
```json
{
  "code": 200,
  "data": { ... },
  "message": "success"
}
```
错误响应：
```json
{
  "code": 400,
  "data": null,
  "message": "具体错误描述"
}
```
（注：本项目 API 为轻量级，部分端点直接返回 data 内容，未统一封装，以各端点定义为准）

---

## 二、接口列表

### 2.1 对话接口

**端点**：`POST /chat`

**描述**：接收用户消息，返回 Agent 生成的回复。支持多轮对话，通过 `session_id` 区分会话。

**请求头**：
| 参数 | 类型 | 必填 | 说明 |
|:---|:---|:---|:---|
| Content-Type | string | 是 | `application/json` |

**请求体（JSON）**：
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| user_id | string | 是 | - | 用户唯一标识，用于记忆和偏好管理 |
| message | string | 是 | - | 用户输入的文本消息 |
| session_id | string | 否 | "default" | 会话 ID，同一用户不同会话隔离上下文 |

**请求示例**：
```json
{
  "user_id": "user_001",
  "message": "蜜兰香用盖碗怎么泡",
  "session_id": "session_20260525"
}
```

**响应体（JSON）**：
| 参数 | 类型 | 说明 |
|:---|:---|:---|
| response | string | Agent 的回复内容 |
| scene | string | 当前命中的场景 ID（S1-S8），无匹配时为空 |
| suggestions | list[string] | 建议的下一步操作或追问，供前端快捷按钮使用 |

**响应示例**：
```json
{
  "response": "好的，蜜兰香属于凤凰单丛，用盖碗冲泡建议如下：\n- 投茶量：5g（约盖碗1/3满）\n- 水温：100℃沸水\n- 温润泡：快速洗茶一遍\n- 第一泡：10秒出汤\n- 后续每泡递增5秒\n\n注意：用沸水激发蜜兰香的蜜韵，出汤要快，否则容易苦涩。需要我重复或调整参数吗？",
  "scene": "S1",
  "suggestions": ["调整水温", "换成紫砂壶", "记录本次冲泡"]
}
```

**状态码**：
| 状态码 | 说明 |
|:---|:---|
| 200 | 请求成功 |
| 422 | 请求参数校验失败（缺少必填字段） |
| 500 | 服务器内部错误（LLM 调用失败等） |

---

### 2.2 对话历史接口

**端点**：`GET /history/{user_id}`

**描述**：获取指定用户的对话历史摘要，按时间倒序排列。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|:---|:---|:---|:---|
| user_id | string | 是 | 用户唯一标识 |

**查询参数**：
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| limit | int | 否 | 10 | 返回条数上限 |
| offset | int | 否 | 0 | 偏移量，用于分页 |

**请求示例**：
```
GET /history/user_001?limit=5
```

**响应体（JSON）**：
返回一个会话摘要列表，每个元素包含：
| 参数 | 类型 | 说明 |
|:---|:---|:---|
| session_id | string | 会话 ID |
| date | string | 会话开始日期（YYYY-MM-DD） |
| summary | string | 会话内容摘要（由 LLM 自动生成或提取首条消息） |

**响应示例**：
```json
{
  "sessions": [
    {
      "session_id": "session_20260525",
      "date": "2026-05-25",
      "summary": "冲泡蜜兰香（盖碗）"
    },
    {
      "session_id": "session_20260524",
      "date": "2026-05-24",
      "summary": "六大茶类区别、天气推荐"
    }
  ],
  "total": 2
}
```

---

### 2.3 品鉴笔记接口

**端点**：`GET /notes/{user_id}`

**描述**：获取用户保存的品鉴笔记列表。

**路径参数**：
| 参数 | 类型 | 必填 | 说明 |
|:---|:---|:---|:---|
| user_id | string | 是 | 用户唯一标识 |

**查询参数**：
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|:---|:---|:---|:---|:---|
| limit | int | 否 | 10 | 返回条数上限 |
| tea_name | string | 否 | 无 | 按茶品名称筛选（如“蜜兰香”） |

**请求示例**：
```
GET /notes/user_001?tea_name=蜜兰香
```

**响应体（JSON）**：
| 参数 | 类型 | 说明 |
|:---|:---|:---|
| notes | list[object] | 笔记列表 |

**笔记对象结构**：
| 参数 | 类型 | 说明 |
|:---|:---|:---|
| id | string | 笔记唯一 ID |
| tea_name | string | 茶品名称 |
| date | string | 品鉴日期 |
| appearance | string | 干茶外观描述 |
| aroma | string | 香气描述 |
| taste | string | 滋味描述 |
| overall | string | 综合感受 |
| brewing_params | string | 关联的冲泡参数 |

**响应示例**：
```json
{
  "notes": [
    {
      "id": "note_001",
      "tea_name": "蜜兰香",
      "date": "2026-05-25",
      "appearance": "条索紧结，乌褐油润",
      "aroma": "蜜香浓郁，带兰花香",
      "taste": "醇厚顺滑，回甘迅速",
      "overall": "非常满意，蜜韵明显",
      "brewing_params": "盖碗 100℃ 10s出汤"
    }
  ],
  "total": 1
}
```

---

### 2.4 健康检查接口

**端点**：`GET /health`

**描述**：服务健康检查，用于监控或负载均衡（本项目单机，但保留接口）。

**请求示例**：
```
GET /health
```

**响应示例**：
```json
{
  "status": "ok",
  "version": "1.0.0",
  "uptime": 3600
}
```

**状态码**：
| 状态码 | 说明 |
|:---|:---|
| 200 | 服务正常 |

---

## 三、错误码定义

| HTTP 状态码 | 错误码 | 说明 |
|:---|:---|:---|
| 400 | BAD_REQUEST | 请求参数不合法 |
| 401 | UNAUTHORIZED | 未提供认证信息（如后续添加 API Key） |
| 404 | NOT_FOUND | 资源不存在 |
| 422 | VALIDATION_ERROR | 参数校验失败（FastAPI 自动返回详细错误） |
| 500 | INTERNAL_ERROR | 服务器内部错误，如 LLM 超时、工具调用失败 |
| 503 | SERVICE_UNAVAILABLE | 服务暂时不可用（如 ChromaDB 未就绪） |

**错误响应示例**：
```json
{
  "detail": [
    {
      "loc": ["body", "user_id"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

---

## 四、鉴权说明（当前版本）

MVP 阶段未实现用户认证，所有接口可直接访问。`user_id` 由前端生成并持久化（如 localStorage UUID），用于区分不同用户数据。后续若需鉴权，可在 FastAPI 中间件层添加 API Key 或 JWT 验证。

---

## 五、前端对接示例

### 5.1 发起对话（JavaScript）
```javascript
async function sendMessage(userId, message, sessionId) {
  const response = await fetch('http://localhost:8000/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      user_id: userId,
      message: message,
      session_id: sessionId
    })
  });
  const data = await response.json();
  // data.response -> 显示在聊天框
  // data.suggestions -> 渲染为快捷按钮
  return data;
}
```

### 5.2 获取历史
```javascript
async function loadHistory(userId) {
  const resp = await fetch(`http://localhost:8000/history/${userId}`);
  const data = await resp.json();
  // data.sessions -> 渲染历史列表
}
```

---

## 六、版本历史

| 版本 | 日期 | 变更内容 |
|:---|:---|:---|
| V1.0 | 2026-05-25 | 初始版本，定义 `/chat`、`/history`、`/notes`、`/health` 四个端点 |
| V1.1 | 2026-05-27 | 新增 `/chat/{uid}/{sid}` 消息恢复、DELETE 端点、Swagger `/docs`，共 9 个端点 |

---

**文档结束。所有开发需遵循本接口定义，前端与后端以本文档为契约。后续接口变更须同步更新本文档。**