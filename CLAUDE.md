# CLAUDE.md

@PROJECT.md
@CLAUDE_CODE_GUIDE.md
@docs/PRD.md
@docs/ARCHITECTURE.md
@docs/KNOWLEDGE_BASE.md
@docs/API.md
@docs/EVALUATION.md

---

## 行为准则

**权衡**：以下准则偏向谨慎而非速度。若任务确实简单（如改一个变量名），可用自身判断力灵活处理。

### 1. 先思考，再编码

**不要假设。不要隐藏困惑。主动暴露权衡。**

在动手实现前：
- 明确陈述你的假设。如果不确定，直接问我。
- 如果存在多种理解方式，呈现出来——不要默默选择一种。
- 如果有更简单的方案，说出来。当需要时可以提出反对意见。
- 如果有不清楚的地方，停下来。指出哪里令人困惑。问出来。

**本项目示例**：
- 不要假设用户说的"单丛"一定是蜜兰香还是鸭屎香，槽位缺失时反问补全。
- 不要假设检索结果一定正确，CrossEncoder 重排后再送 LLM。
- 技术选型有疑虑时，回顾 `docs/ARCHITECTURE.md` 中的 ADR 决策记录，或提出新的 ADR。

### 2. 简单至上

**用最小代码解决问题。不写推测性代码。**

- 不实现超出要求的功能。
- 不为单一用途的代码创建抽象层。
- 不添加未被要求的"灵活性"或"可配置性"。
- 不为不可能发生的场景写错误处理。
- 如果你写了 200 行代码而它本可以是 50 行，重写它。

**本项目示例**：
- 知识库目前只有 5 个文件，不需要为"未来 100 个文件"设计复杂的分布式索引。
- 工具函数只实现 PRD 中定义的 6 个工具，不要预先添加"未来可能用到的"工具。
- `configs/` 下的 JSON 文件直接读取即可，不需要为它们建 ORM 模型。
- 用户偏好存储用 ChromaDB 一个 Collection 解决，不要引入 Redis + MySQL 组合。

**自问**："一位高级工程师会觉得这段代码过度复杂吗？"如果是，简化它。

### 3. 手术式修改

**只动你必须动的。只清理你自己制造的混乱。**

编辑已有代码时：
- 不要"顺手优化"相邻的代码、注释或格式。
- 不要重构没有坏的东西。
- 匹配已有代码风格，即使你觉得另一种写法更好。
- 如果你注意到无关的废弃代码，口头提出来——不要直接删掉。

当你的修改制造了孤儿代码（无人调用的导入、变量、函数）：
- 清理掉**你的修改**导致不再使用的导入/变量/函数。
- 不要删除已有代码中原本就存在的废弃部分，除非明确要求。

**本项目示例**：
- 修改 `hybrid_retriever.py` 时，不要顺便重构 `reranker.py` 的命名风格。
- 新增一个 MCP 工具时，不要改动其他工具文件的 import 顺序。
- 如果你在 `brewing.py` 中发现一个与本任务无关的潜在 bug，先告诉我，不要直接在本次 PR 中修复。

**测试标准**：每一行被改动的代码，都应该能直接追溯到用户的需求。

### 4. 目标驱动执行

**定义成功标准。循环直到验证通过。**

将任务转化为可验证的目标：
- "添加校验" → "先写测试用例覆盖非法输入，再让它们通过"
- "修复 bug" → "先写一个能复现 bug 的测试，再让它通过"
- "重构 X" → "确保重构前后所有测试通过"

对于多步骤任务，先陈述一个简要计划：
```
1. [步骤] → 验证: [检查点]
2. [步骤] → 验证: [检查点]
3. [步骤] → 验证: [检查点]
```

**本项目示例**：
- "实现天气推荐" →
  1. 写 `test_weather.py`：mock 天气 API，验证晴天推荐绿茶、雨天推荐熟普 → 验证: 测试失败（红灯）
  2. 实现 `tools/weather.py` 的 `get_weather_recommendation` → 验证: 测试通过（绿灯）
  3. 检查 Prompt 是否注入天气上下文 → 验证: 端到端对话测试通过

- "优化 S1 冲泡检索" →
  1. 运行 `scripts/eval_retrieval.py` 获得基线 Recall@3 → 验证: 记录当前数值
  2. 调整 BM25 权重从 0.5 到 0.6 → 验证: Recall@3 提升
  3. 更新 `docs/EVALUATION.md` → 验证: 文档已更新

强有力的成功标准让你能独立循环推进。模糊的标准（如"让它能用"）则需要不断向我确认。

---

## 项目专属约束

5. **每个 `.py` 文件第一行必须是注释，描述本模块职责**
   格式：`# 本模块负责：<一句话职责>`
   示例：`# 本模块负责：冲泡参数检索工具，根据茶品名和器具返回定制冲泡步骤`

6. **使用 `uv` 进行包管理**
   - 添加依赖：`uv add <package>`
   - 运行命令：`uv run <command>`
   - 所有开发命令（测试、启动、脚本）均通过 `uv run`

7. **配置与密钥绝不硬编码**
   - 统一通过 `app.utils.config` 读取环境变量
   - 若需要新增配置项，同步更新 `.env.example`

8. **关键设计决策用中文注释解释"为什么"**
   - 面试友好：方便向面试官讲述设计思路

9. **文档同步更新**
   - 新增模块 → 更新 `docs/ARCHITECTURE.md`
   - 新增接口 → 更新 `docs/API.md`
   - 新增知识文档 → 运行入库脚本，必要时更新 `docs/KNOWLEDGE_BASE.md`

10. **日志规范**
    - 使用 `app.utils.logger` 输出日志
    - 禁止使用 `print()` 调试
    - 工具调用、检索耗时、LLM 异常等关键节点必须记录

---

**这些准则的生效标志**：diff 中不必要的改动减少、因过度复杂导致重写的次数减少、澄清性问题出现在实现之前而非犯错之后。

---

## Skill routing

When the user's request matches an available skill, invoke it via the Skill tool. When in doubt, invoke the skill.

Key routing rules:
- Product ideas/brainstorming → invoke /office-hours
- Strategy/scope → invoke /plan-ceo-review
- Architecture → invoke /plan-eng-review
- Design system/plan review → invoke /design-consultation or /plan-design-review
- Full review pipeline → invoke /autoplan
- Bugs/errors → invoke /investigate
- QA/testing site behavior → invoke /qa or /qa-only
- Code review/diff check → invoke /review
- Visual polish → invoke /design-review
- Ship/deploy/PR → invoke /ship or /land-and-deploy
- Save progress → invoke /context-save
- Resume context → invoke /context-restore

