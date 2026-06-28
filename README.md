<p align="center">
  <h1>溯 VibeTrace</h1>
  <p><em>溯本求源——从源码反推创作过程，让每一个项目都可被理解</em></p>
</p>

---

## 这是什么？

**VibeTrace（溯）** 是一个 Claude Code Skill，它做的事情很特别：

> 拿到一份项目源码 → 像侦探一样反推作者的创作思路 → 拆成多个版本 → 一步步教你复刻出来

它不是帮你"复制"代码，而是帮你**复刻作者的思考过程**。最终目标是让你看完别人的项目后，能说出"作者为什么这样写"。

## 怎么工作？

```
源码 → 三阶段流程 → 你亲手复刻出整个项目

阶段一：AI 自动分析源码，识别里程碑，生成隐藏分析文档
阶段二：向你展示项目全景、版本规划、环境配置
阶段三：逐版本引导——你说思路→AI纠正→写提示词→对比优化→循环
```

每个版本你会产出两份代码：
- `user-code/` — 按你自己的提示词生成的代码
- `ai-code/`  — AI 读源码后写提示词生成的代码

两相对比，差距一目了然。这就是你提示词能力的成长轨迹。

## 快速开始

```bash
# 1. 安装 Skill
mkdir -p .claude/skills
git clone https://github.com/AIGHT-Zhen/VibeTrace.git .claude/skills/vibetrace

# 2. 在 Claude Code 中启动
用 vibetrace 分析这个项目
```

## 适用场景

| 场景 | 效果 |
|------|------|
| 想学习一个开源项目但代码太多无从下手 | AI 帮你拆成版本序列，逐个击破 |
| 看到别人的项目效果好，想知道怎么实现的 | 从结果反推过程，还原创作思路 |
| 想提升写提示词的能力 | 双提示词对比，直观看到"差在哪" |
| 想讲解一个项目给别人听 | 自动生成教学版本规划和知识点 |

## 目录结构

```
vibetrace/
├── SKILL.md                       # 核心 Skill 定义
├── scripts/
│   └── setup_checker.py           # 环境检查
├── references/
│   ├── analysis_schema.md         # 分析文档规范
│   └── patterns/                  # 经验蒸馏（可复用知识）
└── analysis/
    └── project-analysis.json      # 分析结果示例
```

## 许可

MIT
