# 隐藏分析文档 Schema

本文档定义 VibeTrace 阶段一输出的 JSON 数据结构规范。

## 完整 Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["project_name", "analysis_version", "generated_at", "summary", "versions", "assets_analysis", "teaching_strategy"],
  
  "properties": {
    "project_name": {
      "type": "string",
      "description": "项目名称，从README或文件夹名提取"
    },
    "analysis_version": {
      "type": "string",
      "description": "分析文档版本，固定为1.0"
    },
    "generated_at": {
      "type": "string",
      "format": "date-time",
      "description": "分析生成时间（ISO 8601格式）"
    },
    
    "summary": {
      "type": "object",
      "required": ["tech_stack", "architecture_decisions", "design_patterns", "workflow"],
      "properties": {
        "tech_stack": {
          "type": "object",
          "description": "技术栈详情",
          "properties": {
            "language": { "type": "string", "example": "Python 3.11" },
            "framework": { "type": "string", "example": "FastAPI 0.104.0" },
            "frontend": { "type": "string", "example": "React 18 + TailwindCSS" },
            "database": { "type": "string", "example": "PostgreSQL 15" },
            "others": { "type": "array", "items": { "type": "string" }, "example": ["Redis", "Celery"] }
          }
        },
        "architecture_decisions": {
          "type": "array",
          "description": "关键架构决策列表",
          "items": {
            "type": "object",
            "properties": {
              "area": { "type": "string", "description": "决策领域，如：分层架构、数据流" },
              "decision": { "type": "string", "description": "具体决策内容" },
              "rationale": { "type": "string", "description": "决策理由" }
            }
          }
        },
        "design_patterns": {
          "type": "array",
          "description": "使用的设计模式",
          "items": {
            "type": "object",
            "properties": {
              "pattern": { "type": "string", "example": "Singleton" },
              "category": { "type": "string", "enum": ["creational", "structural", "behavioral"] },
              "location": { "type": "string", "description": "在代码中的位置" },
              "purpose": { "type": "string", "description": "解决什么问题" }
            }
          }
        },
        "workflow": {
          "type": "string",
          "description": "开发工作流描述（一句话概括）"
        }
      }
    },
    
    "versions": {
      "type": "array",
      "description": "版本列表，按开发顺序排列",
      "items": {
        "type": "object",
        "required": ["id", "name", "goal", "files_changed", "author_intent", "prompt_template", "estimated_steps"],
        "properties": {
          "id": {
            "type": "string",
            "pattern": "^v\\d+\\.\\d+$",
            "description": "版本号，如v0.1"
          },
          "name": {
            "type": "string",
            "description": "版本名称，如：项目初始化与骨架搭建"
          },
          "goal": {
            "type": "string",
            "description": "这个版本要达成的目标"
          },
          "files_changed": {
            "type": "array",
            "items": { "type": "string" },
            "description": "涉及的文件列表"
          },
          "key_code": {
            "type": "string",
            "description": "核心代码片段（用于教学展示）"
          },
          "author_intent": {
            "type": "string",
            "description": "作者的意图和思考"
          },
          "prompt_template": {
            "type": "string",
            "description": "通用的提示词模板，供教学使用"
          },
          "skills_used": {
            "type": "array",
            "items": { "type": "string" },
            "description": "这个版本用到的Skill列表"
          },
          "assets_involved": {
            "type": "array",
            "items": { "type": "string" },
            "description": "涉及的素材文件列表"
          },
          "estimated_steps": {
            "type": "integer",
            "minimum": 1,
            "description": "预计的引导步骤数"
          },
          "prerequisites": {
            "type": "array",
            "items": { "type": "string" },
            "description": "前置条件（可选）"
          }
        }
      }
    },
    
    "assets_analysis": {
      "type": "array",
      "description": "素材文件分析列表",
      "items": {
        "type": "object",
        "required": ["filename", "type"],
        "properties": {
          "filename": { "type": "string" },
          "type": { 
            "type": "string",
            "enum": ["logo", "icon", "background", "ui_element", "screenshot", "other"]
          },
          "inferred_tool": {
            "type": "string",
            "description": "推测使用的AI绘图工具"
          },
          "inferred_prompt": {
            "type": "string",
            "description": "推测的AI绘图提示词"
          },
          "design_rationale": {
            "type": "string",
            "description": "设计意图分析"
          },
          "non_ai_alternatives": {
            "type": "string",
            "description": "非AI的替代实现方案"
          },
          "confidence": {
            "type": "string",
            "enum": ["high", "medium", "low"],
            "description": "分析置信度"
          }
        }
      }
    },
    
    "teaching_strategy": {
      "type": "object",
      "required": ["order", "emphasis"],
      "properties": {
        "order": {
          "type": "string",
          "description": "教学顺序策略"
        },
        "emphasis": {
          "type": "string",
          "description": "重点讲解的内容"
        },
        "skip_if_complex": {
          "type": "string",
          "description": "如果用户基础较弱，可跳过的部分"
        },
        "milestone_checks": {
          "type": "array",
          "items": { "type": "string" },
          "description": "每个版本完成时的验证点"
        }
      }
    }
  }
}