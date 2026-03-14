# Real Estate Financial Assistant

This project implements a **multi-agent system** for analyzing financial data from a **real-estate portfolio**.

The assistant allows users to ask **natural language questions** about properties, tenants, revenue, expenses, and profit, and retrieves answers from a **financial ledger dataset**.

The system is designed using a **multi-agent architecture**, where each agent is responsible for a specific task in the reasoning pipeline.

---

# System Architecture

The system is composed of several **specialized agents** that work together to process user queries.

## Router Agent

The **Router Agent** is the entry point of the system.

It analyzes the user query and classifies it into one of several categories, such as:

- portfolio P&L  
- property P&L  
- property comparison  
- financial breakdown  
- clarification needed  
- unsupported query  

This routing decision determines **which agents will be triggered next**.

---

## Extraction Agent

The **Extraction Agent** converts natural language into **structured parameters**.

It extracts information such as:

- property names  
- tenant names  
- financial metric (profit, revenue, expenses, P&L)  
- timeframe (year / quarter / month)  
- scope (single property or portfolio)  
- breakdown fields  

This structured representation allows the system to **interact with the dataset in a reliable way**.

---

## Validation Agent

The **Validation Agent** checks whether extracted entities actually **exist in the dataset**.

It verifies:

- property names  
- tenant names  

If an entity does not exist, the system:

- suggests similar names using **fuzzy matching**  
- asks the user for **clarification**

---

## Execution Planning Agent

The **Planning Agent** determines which operation should be executed.

Based on the routing category and extracted entities, it creates an **execution plan** that specifies:

- the tool to run  
- the parameters required  
- whether clarification or validation is required before execution  

---

## Response Agent

The **Response Agent** formats the **final output**.

It converts structured results into a **clear, user-friendly answer** that includes:

- key financial numbers  
- comparisons  
- breakdowns  
- explanations when clarification is required  

---

# System Flow

The **end-to-end query flow** is:

1. User query is received  
2. Router Agent classifies the request  
3. Extraction Agent extracts structured entities  
4. Validation Agent verifies entities against the dataset  
5. Execution Planning Agent creates an execution plan  
6. The relevant calculation/tool is executed  
7. Response Agent formats the final answer  

If information is **missing or invalid**, the system asks the user for **clarification**.

---

# Challenges

## 1. Limited dataset

One of the main challenges was that the provided dataset is **very limited**.

The database contains financial ledger records with fields such as:

- property_name  
- tenant_name  
- ledger_type  
- ledger_category  
- month / quarter / year  
- profit  

However, it does **not include important real-estate attributes**, such as:

- property addresses  
- property prices or valuations  
- property metadata  
- asset characteristics  

Because of this limitation, some example queries mentioned in the task (for example **price comparisons by address**) cannot be answered directly.

To handle this, the system focuses only on the information that **actually exists in the dataset** (financial performance, expenses, revenue, tenant activity). Unsupported queries are handled gracefully by the **Router Agent**.

---

## 2. Mapping natural language to a structured dataset

Another challenge was translating **flexible natural language questions** into a **structured financial schema**.

For example, the system needed to correctly map phrases such as:

- “profit”  
- “P&L”  
- “expenses”  
- “revenue”  

to the correct fields in the dataset.

This was solved by introducing the **Extraction Agent**, which converts user queries into **structured parameters before data retrieval**.

---

## 3. Multi-agent architecture for a simple dataset

The dataset queries themselves are relatively **simple** (mainly filtering and aggregating financial records).

However, the goal of the assignment was to demonstrate **multi-agent reasoning and orchestration**.

Therefore, the system was intentionally designed with multiple **specialized agents**:

- Router Agent  
- Extraction Agent  
- Validation Agent  
- Execution Planning Agent  
- Response Agent  

This modular design makes the system **easier to extend to more complex datasets in the future**.

---

## 4. Handling invalid entities and user mistakes

Users may reference **properties or tenants that do not exist in the dataset**.

To address this, the system includes a **validation layer** that:

- checks extracted entities against the database  
- uses **fuzzy matching** to suggest similar names  
- asks the user for **clarification when necessary**

This significantly improves the **robustness of the assistant**.