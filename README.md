# agentffm

`agentffm` 是从 AgentD 中抽出的数据提取与 RAG 领域问答模块原型。

它包含：

- 数据提取设计文档：`docs/data_extraction_rag_qa_agent_design.md`
- 生物医学查询模块：`agentffm/tools/biomedical_lookup.py`
- 论文检索模块：`agentffm/tools/paper_retrieval.py`
- RAG 问答模块：`agentffm/tools/rag_qa.py`
- 提取结果 IO 与校验模块：`agentffm/tools/extraction_io.py`
- LangChain tool 兼容层：`agentffm/tools/retrieval.py`

## 安装

```bash
pip install -e .
```

## 环境变量

常用变量：

```bash
export OPENAI_API_KEY="..."
export SERPER_API_KEY="..."
export SEMANTIC_SCHOLAR_API_KEY="..."
```

## 快速检查

```bash
python -m py_compile agentffm/tools/*.py
python -m unittest
```

