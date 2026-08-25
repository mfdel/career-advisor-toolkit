# 360° Company Deep Dive: Sentry Financial AI

**Target Company:** Sentry Financial AI  
**Sector:** Autonomous FinTech & Real-Time Decision Intelligence  
**Headquarters:** San Francisco, CA (Hybrid / Remote Nodes)  
**Target Role:** Director of Machine Learning & Applied AI  
**Overall Opportunity Verdict:** 🟢 **Tier A Target (High Conviction)**

---

## 1. Business Fundamentals & Capital Structure

- **Stage & Valuation:** Series C ($85M raised to date; $420M post-money valuation).
- **Lead Investors:** Sequoia Capital, Benchmark, Index Ventures.
- **Revenue Scale:** ~$35M ARR (120% Net Revenue Retention, growing 85% YoY).
- **Core Product Value Proposition:** Real-time autonomous credit underwriting and fraud prevention API for high-volume neo-banks, B2B payment processors, and global marketplaces.
- **Defensibility Moat:** Proprietary real-time transactional graph dataset with cross-merchant fraud signals; high switching costs due to mission-critical payment flow integration.

---

## 2. Engineering & AI Architecture

```
[ Ingestion API (Go) ] ──► [ Apache Kafka Stream ]
                                 │
                 ┌───────────────┴───────────────┐
                 ▼                               ▼
       [ Ray Feature Store ]          [ Triton Inference Cluster ]
       - Sub-10ms cache retrieval     - PyTorch Ensembles
       - Online/offline consistency   - Quantized Transformer Models
                 │                               │
                 └───────────────┬───────────────┘
                                 ▼
              [ Autonomous Decision Engine (<35ms P99) ]
```

- **Inference Infrastructure:** Triton Inference Server on Kubernetes (AWS EKS), Ray for distributed feature computation, Apache Kafka for event streaming.
- **Model Frameworks:** PyTorch, XGBoost, Hugging Face transformers, internal Graph Neural Network (GNN) architectures for entity resolution.
- **Data Warehousing:** Snowflake + dbt for analytics; DynamoDB + Redis for real-time feature caching.
- **Observability:** Custom model drift monitors, Prometheus, Grafana, OpenTelemetry.

---

## 3. Leadership Caliber & Team Composition

- **CEO:** Ex-Stripe VP Product; strong commercial instincts, values concise written documentation.
- **CTO:** Ex-Databricks Principal Systems Architect; high technical bar for systems scalability and distributed computing.
- **VP Engineering:** Ex-DoorDash Engineering Director; known for building high-autonomy, low-bureaucracy engineering teams.
- **Team Size:** Total company ~140 people; Engineering ~55; ML & Data Science ~14.

---

## 4. Compensation & Equity Benchmark

- **Base Salary:** $250,000 – $290,000 USD (Tier 3 Market Pay).
- **Equity:** 0.35% – 0.65% ISO options (4-year vesting, 1-year cliff, 10-year exercise window).
- **Performance Bonus:** 15% – 20% annual target tied to platform uptime and risk model impact.
- **Total First-Year Comp (Target):** ~$300,000 – $340,000 cash equivalent + meaningful equity upside.

---

## 5. Green Flags vs. Red Flags

### 🟢 Green Flags
- **AI Is Core:** The model *is* the revenue product. Every 1% improvement in model recall directly improves unit economics.
- **High Architectural Autonomy:** Engineering owns end-to-end deployment without an isolated "hand-off to DevOps" wall.
- **Strong Capital Runway:** 36+ months of runway remaining; positive unit economics per customer tier.

### 🚩 Red Flags & Diligence Questions
- **On-Call & Pager Burden:** Financial transactions run 24/7. Need to verify on-call rotation structure for ML platform failures.
- **Regulatory Pressure:** Operating in credit underwriting introduces FCRA (Fair Credit Reporting Act) compliance constraints; models require strict explainability.

---

## 6. Strategic Interview Angles & Questions to Ask Leadership

1. **For the CTO (Systems Design):**  
   *"When traffic spikes 5x during global payment events, how does the inference cluster trade off feature freshness vs. SLA timeouts?"*
2. **For the VP Engineering (Team Scaling):**  
   *"How is the boundary currently drawn between the core ML platform engineers and the applied data scientists training the risk models?"*
3. **For the VP Product / Risk (Commercial Strategy):**  
   *"What is the biggest operational bottleneck preventing your team from rolling out new model iterations to tier-1 enterprise clients faster?"*

