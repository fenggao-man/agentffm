# Agent 设计：数据提取与基于 RAG 的领域问答

## 目标

设计一个贴合当前 AgentD 代码结构的领域 agent，支持两个核心工作流：

1. 数据提取：根据给定蛋白、疾病、药物或研究目标，检索并标准化 UniProt ID、FASTA 序列、候选/参考药物、SMILES 以及相关论文。
2. 领域问答：基于某次运行目录下已经下载的论文语料，使用 RAG 回答药物发现相关问题，并尽量保留证据来源。

该设计复用现有 AgentD 组件：

- Agent 封装：`agentD/agents.py`
- 数据提取 Prompt：`agentD/prompts/data_extraction.py`
- 问答 Prompt：`agentD/prompts/question_answering.py`
- 检索工具兼容层：`agentD/tools/retrieval.py`
- MCP 编排：`mcp_agent.py`
- 运行产物：`runs/<run_id>/`

## 总体架构

```mermaid
flowchart TD
    U["用户输入"] --> O["领域 Agent 编排器"]
    O --> E["数据提取 Agent"]
    O --> Q["RAG 问答 Agent"]

    E --> T1["UniProt 查询"]
    E --> T2["ChEMBL SMILES 查询"]
    E --> T3["Web 搜索"]
    E --> T4["论文检索与下载"]
    E --> V["提取结果校验"]
    V --> A1["runs/<run_id>/extraction.json"]
    T4 --> A2["runs/<run_id>/papers/*.pdf"]

    Q --> I["PDF 加载与索引"]
    I --> C["文本切块"]
    C --> EMB["Embedding"]
    EMB --> VS["FAISS 向量库"]
    Q --> R["相关片段检索"]
    R --> LLM["答案生成"]
    LLM --> A3["答案与证据"]
    A3 --> A4["runs/<run_id>/qna_log.jsonl"]
```

## Agent 分工

### 1. 领域编排器

领域编排器负责判断用户请求属于哪一类：

- 只做数据提取
- 基于已有论文做问答
- 先提取并下载论文，再进入问答

输入字段建议：

- `protein`
- `disease`
- `drug_name`，可选
- `question`，可选
- `run_id`，可选
- `model`，可选

输出字段建议：

- `run_id`
- 运行目录和产物路径
- 标准化后的提取结果
- 问答结果

建议暴露的 MCP 工具：

- `agentd_extract_domain_data`
- `agentd_prepare_rag_corpus`
- `agentd_domain_qna`

### 2. 数据提取 Agent

数据提取 Agent 的目标是把模糊的生物医药请求转成结构化、可复用的数据。

复用当前文件：

- `agentD/prompts/data_extraction.py`
- `agentD/tools/retrieval.py`
- `agentD.agents.agentD`

底层工具：

- `get_uniprot_ids(protein_name)`
- `fetch_uniprot_fasta(uniprot_id)`
- `search(query)`
- `get_drug_smiles(drug_name)`
- `download_relevant_papers(query)`
- `save_results(input_str)`

推荐输出 schema：

```json
{
  "run_id": "BCL2_selection",
  "protein": "BCL-2",
  "disease": "chronic lymphocytic leukemia",
  "uniprot": {
    "id": "P10415",
    "name": "Apoptosis regulator Bcl-2",
    "organism": "Homo sapiens",
    "fasta": "MAHAG..."
  },
  "reference_drugs": [
    {
      "name": "Venetoclax",
      "chembl_id": "CHEMBL3137309",
      "smiles": "CC1..."
    }
  ],
  "papers": [
    {
      "title": "...",
      "path": "runs/<run_id>/papers/example.pdf",
      "source": "Semantic Scholar",
      "url": "..."
    }
  ],
  "confidence": {
    "uniprot": "high",
    "reference_drugs": "medium",
    "papers": "medium"
  },
  "warnings": []
}
```

校验规则：

- FASTA 保存前应去掉 header 和换行，只保留序列。
- SMILES 如果可以使用 RDKit，应先做合法性校验。
- 药物名不能只依赖搜索结果，应至少用 ChEMBL 成功查询到 SMILES。
- 论文下载应该是可选的，并且写入 run-specific 目录。
- 无法确认的字段写成 `null`，并在 `warnings` 中说明原因，不允许编造。

### 3. RAG 问答 Agent

RAG 问答 Agent 的目标是在某个 run 的论文语料内回答问题。

复用当前文件：

- `agentD/prompts/question_answering.py`
- `agentD/tools/retrieval.py` 中的 `question_answering`
- `agentD/utils.py` 中的 `RetrievalQABypassTokenLimit`
- `mcp_agent.py` 中的 `agentd_qna`

推荐流程：

1. 解析 `run_id`。
2. 定位 `runs/<run_id>/papers/`。
3. 加载 PDF。
4. 切分文本。
5. 计算 embedding。
6. 构建或复用 FAISS 向量库。
7. 用 MMR 检索 top-k 片段。
8. 生成答案，并说明证据和不确定性。
9. 写入 `qna_log.jsonl`。

推荐回答 schema：

```json
{
  "ok": true,
  "run_id": "BCL2_selection",
  "question": "Why is BCL-2 relevant in CLL?",
  "answer": "...",
  "evidence": [
    {
      "paper": "paper_name.pdf",
      "page": 3,
      "chunk_id": "paper_name:p3:c2",
      "snippet": "..."
    }
  ],
  "limitations": [
    "Only papers in this run were used."
  ]
}
```

## 模块拆分方案

原来的 `agentD/tools/retrieval.py` 同时承担了外部数据库查询、论文下载、PDF 处理、RAG 问答和文件写入。为了让职责更清楚，建议拆成：

```text
agentD/tools/
  biomedical_lookup.py      # UniProt、ChEMBL、Web 搜索
  paper_retrieval.py        # Semantic Scholar 查询和 PDF 下载
  rag_qa.py                 # PDF 加载、chunk、FAISS、问答
  extraction_io.py          # 提取结果保存、FASTA 清洗、schema 校验
  retrieval.py              # 兼容层：继续暴露原来的 LangChain @tool
```

这样 notebook、MCP 和旧代码依然可以从 `retrieval.py` 取工具，但后续新代码可以直接调用更清晰的纯函数模块。

## MCP 接口建议

### `agentd_extract_domain_data`

输入：

```json
{
  "protein": "BCL-2",
  "disease": "chronic lymphocytic leukemia",
  "drug_name": null,
  "download_papers": true,
  "model": "gpt-4o",
  "run_id": null
}
```

输出：

```json
{
  "ok": true,
  "run_id": "...",
  "run_dir": "runs/...",
  "extraction_json": "runs/.../extraction.json",
  "papers_dir": "runs/.../papers"
}
```

### `agentd_prepare_rag_corpus`

输入：

```json
{
  "run_id": "...",
  "rebuild": false,
  "chunk_size": 1000,
  "chunk_overlap": 100,
  "embedding_model": "text-embedding-3-large"
}
```

输出：

```json
{
  "ok": true,
  "run_id": "...",
  "num_papers": 10,
  "num_chunks": 430,
  "index_dir": "runs/.../rag"
}
```

### `agentd_domain_qna`

输入：

```json
{
  "question": "What mechanisms explain venetoclax resistance?",
  "run_id": "...",
  "model": "gpt-4o",
  "top_k": 8
}
```

输出：

```json
{
  "ok": true,
  "answer": "...",
  "evidence": []
}
```

## 最小落地计划

1. 将 `retrieval.py` 拆为多个模块，并保留原有工具名称。
2. 修复 `mcp_agent.py` 中不存在的 `retrieval_new` 引用。
3. 增加提取结果保存和校验函数。
4. 将 RAG 索引构建封装成可复用函数。
5. 后续再增加 FAISS 持久化缓存和证据引用。

## 测试建议

单元测试：

- FASTA 清洗能去掉 header 和空白字符。
- `save_extraction_results` 能保存合法 JSON，并在 JSON 非法时保存 txt。
- `get_tool_decorated_functions` 仍能从 `retrieval.py` 发现旧工具。
- `question_answering` 在没有 papers 目录时返回明确提示。

集成测试：

```bash
python -m unittest tests.test_agents
```

如果本地配置了 API key，再运行：

```bash
python run_agentd.py --qna --config pipeline_config.yaml
```

## 设计原则

LLM 负责模糊选择、领域综合和解释；确定性的数据库查询、文件写入、序列清洗、索引构建和校验应由普通代码完成。这样既保留 agent 的灵活性，也让数据产物足够稳定，方便后续药物发现流水线继续使用。
