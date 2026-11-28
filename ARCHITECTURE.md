# Real-Time Fraud Detection System - Solution Architecture Report

**Institution:** Major Financial Bank  
**Project:** Cloud-Native Fraud Detection System Uplift  
**Date:** November 28, 2026  
**Status:** Architecture Design Phase  

---

## Executive Summary

This document presents a comprehensive solution architecture for a real-time, cloud-native fraud detection system designed to process peak volumes of 1,000 transactions per second (TPS) with sub-second latency analysis and compliance-ready transaction replay capabilities.

The proposed architecture leverages event-driven microservices, machine learning model serving, and enterprise-grade observability to deliver:

- **Real-time Detection:** <500ms P95 latency for fraud analysis
- **High Throughput:** 1,000 TPS peak capacity with elastic scaling
- **Compliance Ready:** 100% transaction capture with replay capability
- **Operational Excellence:** Comprehensive observability with <100ms alert delivery
- **Cost Optimization:** Elastic scaling to avoid peak-level costs at off-peak times

This architecture replaces the aging, batch-driven fraud detection system with a modern, cloud-native platform that meets regulatory requirements and provides fraud analysts with real-time visibility into transaction risks.

---

## Table of Contents

1. [Problem Analysis](#problem-analysis)
2. [Core System Requirements](#core-system-requirements)
3. [Microservices Architecture](#microservices-architecture)
4. [Event-Driven Communication](#event-driven-communication)
5. [Frontend Architecture](#frontend-architecture)
6. [Data Architecture](#data-architecture)
7. [Technology Stack](#technology-stack)
8. [Observability Strategy](#observability-strategy)
9. [Deployment Architecture](#deployment-architecture)
10. [Security & Compliance](#security--compliance)
11. [Trade-offs & Critical Evaluation](#trade-offs--critical-evaluation)
12. [Implementation Roadmap](#implementation-roadmap)

---

## 1. Problem Analysis

### Current State

The existing fraud detection system suffers from critical limitations:

- **Batch Processing:** Transactions analyzed in batches (hourly/daily), creating regulatory and operational gaps
- **Detection Latency:** Fraudulent transactions go undetected for hours, exposing the bank to significant losses
- **Limited Scalability:** Monolithic batch architecture cannot handle growing transaction volumes
- **Compliance Risk:** Inability to meet new regulatory requirements for real-time detection
- **Operational Burden:** Manual intervention required for alerts and escalations
- **Poor Visibility:** Analysts lack real-time dashboards and alerting mechanisms

### Business Requirements

1. **Real-Time Detection:** Analyze 100% of transactions within seconds of processing
2. **Peak Load Handling:** Support 1,000 TPS during peak hours (10x current capacity)
3. **Compliance:** Meet regulatory requirements for real-time detection and transaction audit trails
4. **Cost Efficiency:** Implement elastic scaling to avoid sustained peak costs
5. **Analyst Experience:** Provide real-time visibility and alerting to fraud analysts
6. **Data Preservation:** Maintain complete, replayable transaction history for compliance and ML model training

### Key Constraints

- Cloud-native architecture (bank has migrated other services)
- Must integrate with existing banking infrastructure
- Zero tolerance for data loss in fraud detection
- Strict latency requirements for end-user experience
- Regulatory compliance (PCI-DSS, SOX, AML/CFT)

---

## 2. Core System Requirements

### Functional Requirements

| Requirement | Description | Priority |
|-------------|-------------|----------|
| Transaction Ingestion | Accept transaction data from banking core systems via API | P0 |
| Real-Time Analysis | Classify transactions as fraudulent/legitimate in <500ms | P0 |
| ML Model Serving | Execute fraud detection ML model with consistent latency | P0 |
| Alert Generation | Generate alerts for high-confidence fraud detections | P0 |
| Alert Delivery | Deliver alerts to analysts in <100ms (via real-time frontend) | P0 |
| Transaction Audit | Capture and store 100% of transactions for compliance | P0 |
| Event Replay | Support replay of transaction events for model retraining | P1 |
| Reporting | Generate fraud reports for compliance and analytics | P1 |
| Model Management | Support A/B testing and version rollout of ML models | P2 |

### Non-Functional Requirements

| Requirement | Target | Rationale |
|-------------|--------|-----------|
| Availability | 99.95% uptime | Financial services standard; allows ~22min/month downtime |
| Transaction Throughput | 1,000 TPS peak | Business requirement for peak load |
| P95 Latency | <500ms | User experience; fraud analysis must complete quickly |
| P99 Latency | <1000ms | Tail latency for worst-case scenarios |
| Alert Latency | <100ms | Real-time visibility for analysts |
| Data Durability | 100% (zero loss) | Compliance and audit trail requirements |
| Scaling Time | <2 minutes | Elastic scaling during traffic spikes |
| Recovery Time (RTO) | <5 minutes | Critical financial services requirement |
| Recovery Point (RPO) | Zero | No transaction data loss acceptable |

---

## 3. Microservices Architecture

### 3.1 Microservices Overview

The system is decomposed into six primary microservices, each with a single, well-defined responsibility:

```
┌─────────────────────────────────────────────────────────────────┐
│                  FRAUD DETECTION SYSTEM OVERVIEW                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │  Transaction │    │   Fraud      │    │   Alert      │       │
│  │  Ingestion   │───▶│  Detection   │───▶│  Service     │       │
│  │  Service     │    │  Service     │    │             │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│         │                    │                    │              │
│         │                    │                    │              │
│         ▼                    ▼                    ▼              │
│    ┌─────────────────────────────────────────────────────┐      │
│    │          Kafka Event Streaming Platform            │      │
│    │  (1000 TPS, Transaction Replay, 7-day retention)   │      │
│    └─────────────────────────────────────────────────────┘      │
│         │                    │                    │              │
│         ▼                    ▼                    ▼              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │  Compliance  │    │  Analytics   │    │  Reporting   │       │
│  │  Service     │    │  Service     │    │  Service     │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│                                                                   │
│  ┌────────────────────────────────────────────────────────┐     │
│  │  Frontend API (BFF)                                    │     │
│  │  - WebSocket for real-time alerts                      │     │
│  │  - REST for historical queries                         │     │
│  └────────────────────────────────────────────────────────┘     │
│                                                                   │
│  ┌────────────────────────────────────────────────────────┐     │
│  │  Observability Stack (Prometheus, ELK, Jaeger)        │     │
│  └────────────────────────────────────────────────────────┘     │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Detailed Microservice Specifications

#### **Service 1: Transaction Ingestion Service**

**Purpose:** Accept transactions from banking core systems and publish to event stream

**Responsibilities:**
- Validate incoming transactions against schema
- Enrich transaction data with metadata (source, timestamp, customer context)
- Publish transactions to Kafka event stream
- Implement backpressure handling for load spikes
- Track ingestion metrics and latency

**Technology:** 
- Language: Go (high throughput, low latency)
- Framework: gRPC + Protocol Buffers (for banking integration)
- Load Balancing: Round-robin across 3+ replicas

**Scaling Strategy:**
- Horizontal scaling: Add replicas based on incoming request volume
- Kafka partition count: 16 partitions for parallelism
- Autoscaling: Scale when queue depth > 1000 messages or CPU > 70%

**Data Flow:**
```
Banking Core System
        │
        │ gRPC (Transaction)
        ▼
┌──────────────────────────┐
│ Transaction Ingestion    │
│ - Validate schema        │
│ - Enrich metadata        │
│ - Add timestamp          │
└──────────────────────────┘
        │
        │ Kafka (TransactionReceived event)
        ▼
   Kafka Topic: transactions.inbound
```

**Key Metrics:**
- Requests per second (throughput)
- Ingestion latency (P50, P95, P99)
- Validation error rate
- Backpressure events

**Configuration:**
- Max request size: 10 KB per transaction
- Timeout: 5 seconds
- Retry policy: Exponential backoff (max 3 retries)

---

#### **Service 2: Fraud Detection Service**

**Purpose:** Analyze transactions using ML model and classify as fraudulent/legitimate

**Responsibilities:**
- Consume transaction events from Kafka
- Load and execute fraud detection ML model
- Apply business rules for fraud classification
- Publish fraud analysis results
- Handle model versioning and A/B testing
- Maintain in-memory feature cache for latency optimization

**Technology:**
- Language: Python (ML ecosystem, model serving)
- ML Framework: TensorFlow/MLflow for model serving
- Model Serving: TensorFlow Serving or KServe (Kubernetes-native)
- Feature Store: Redis for real-time features, Feast for feature management
- In-process caching: Redis (3GB per replica)

**Scaling Strategy:**
- Horizontal scaling based on Kafka lag
- Consumer groups: One group per model version (for A/B testing)
- Autoscaling: Scale when Kafka lag > 10,000 messages or P95 latency > 400ms
- GPU acceleration optional for peak loads (cost/benefit trade-off)

**Data Flow:**
```
Kafka Topic: transactions.inbound
        │
        ▼
┌────────────────────────────────────┐
│ Fraud Detection Service            │
│ ┌────────────────────────────────┐ │
│ │ Feature Engineering            │ │
│ │ - User behavior features       │ │
│ │ - Transaction features         │ │
│ │ - Device fingerprinting        │ │
│ └────────────────────────────────┘ │
│                                     │
│ ┌────────────────────────────────┐ │
│ │ ML Model Inference             │ │
│ │ - Fraud probability score      │ │
│ │ - Decision: Fraudulent/OK      │ │
│ │ - Confidence level             │ │
│ └────────────────────────────────┘ │
│                                     │
│ ┌────────────────────────────────┐ │
│ │ Business Rules Engine          │ │
│ │ - Thresholds & overrides       │ │
│ │ - Whitelist/blacklist          │ │
│ └────────────────────────────────┘ │
└────────────────────────────────────┘
        │
        │ Kafka (FraudAnalyzed event)
        ▼
   Kafka Topic: fraud.analysis.results
```

**Model Serving Architecture:**
- Primary model: Pre-trained XGBoost/Random Forest (low latency)
- Secondary model: Deep learning for complex patterns (higher latency, A/B test)
- Model versioning: Semantic versioning (v1.0.0, v1.1.0, etc.)
- Canary deployment: Route 5% → new model, 95% → current model
- Fallback: If model fails, use business rules engine

**Key Metrics:**
- Model inference latency (P50, P95, P99)
- Feature lookup latency (Redis hit rate)
- Model accuracy metrics (precision, recall, F1)
- Fraud detection rate
- False positive rate

**Configuration:**
- Inference timeout: 400ms (must complete within P95 requirement)
- Feature cache TTL: 5 minutes
- Batch inference: Optional for non-critical scoring (cost optimization)

---

#### **Service 3: Alert Service**

**Purpose:** Generate and deliver high-priority fraud alerts to analysts

**Responsibilities:**
- Consume fraud analysis results
- Apply alert thresholds and aggregation rules
- Format alerts for different channels (WebSocket, email, Slack)
- Track alert delivery and analyst responses
- Implement alert deduplication (avoid duplicate alerts for same transaction)
- Support alert enrichment with historical context

**Technology:**
- Language: Go (low latency, concurrent alert delivery)
- Message Queue: Redis Streams for fast alert delivery
- Notification: WebSocket (real-time), Email (async), Slack API

**Scaling Strategy:**
- Horizontal scaling: One replica per 100 alerts/second
- Alert buffer: Redis with 1-hour retention (for spike handling)
- Autoscaling: Scale when queue depth > 1000 or latency > 50ms

**Data Flow:**
```
Kafka Topic: fraud.analysis.results
        │
        ▼
┌────────────────────────────────┐
│ Alert Service                  │
│ - Apply thresholds             │
│ - Deduplication               │
│ - Enrichment                   │
└────────────────────────────────┘
        │
        ├─────────────────────────────────┐
        │                                 │
        ▼                                 ▼
   Redis Streams              Kafka Topic: alerts.generated
   (Real-time WebSocket)      (Audit trail)
        │
        ├─────────────────────────────────┐
        │                                 │
        ▼                                 ▼
   WebSocket Push            Email/Slack Service
   (Analyst UI)              (Async notification)
```

**Alert Workflow:**
1. Fraud score > 0.9 → Immediate alert (critical)
2. Fraud score 0.7-0.9 → Flagged for analyst review (high)
3. Fraud score 0.5-0.7 → Grouped in dashboard (medium)
4. Deduplication: Suppress duplicate alerts for same transaction (within 5 minutes)

**Key Metrics:**
- Alert generation latency (<100ms target)
- Alert delivery latency (WebSocket, email)
- Alert response time (analyst reaction)
- Alert accuracy (true positive rate)

---

#### **Service 4: Compliance Service**

**Purpose:** Capture and store transaction data for regulatory compliance and audit trails

**Responsibilities:**
- Consume all transaction and fraud analysis events
- Store immutable transaction records with full chain of custody
- Implement tamper-proof audit logging
- Support transaction replay for compliance queries
- Generate compliance reports
- Implement retention policies (7 years for financial records)

**Technology:**
- Language: Go (concurrent event processing)
- Primary Storage: PostgreSQL (relational integrity, audit tables)
- Archive Storage: Amazon S3 (long-term retention, cost-effective)
- Replication: 3-way replication for fault tolerance

**Scaling Strategy:**
- Partitioned by timestamp for efficient archival
- Monthly archive to S3 for cold storage
- Database replication: Primary + 2 standbys
- Autoscaling: Vertical scaling (more CPU/memory) rather than horizontal

**Data Model:**
```
compliance.transactions (audit table)
├── transaction_id (UUID, PK)
├── timestamp (timestamptz)
├── sender_id (FK to customer)
├── receiver_id (FK to customer)
├── amount (decimal)
├── transaction_data (JSONB for extensibility)
├── fraud_analysis_result (JSONB)
├── created_at (audit)
├── created_by (audit)
└── hash (tamper detection)

compliance.audit_log (immutable)
├── event_id (UUID, PK)
├── timestamp (timestamptz)
├── service (source microservice)
├── event_type (transaction_received, fraud_analyzed, etc.)
├── entity_id (transaction_id)
├── change_set (JSONB)
└── hash (chain of custody)
```

**Key Metrics:**
- Event ingestion rate (must match transaction rate = 1000 TPS)
- Database write latency
- Storage usage (growth rate)
- Audit log integrity (hash chain validation)

---

#### **Service 5: Analytics & Reporting Service**

**Purpose:** Generate insights and reports for fraud patterns and system performance

**Responsibilities:**
- Consume fraud analysis and alert data
- Aggregate metrics for dashboard display
- Generate compliance reports (daily, monthly, quarterly)
- Support ad-hoc queries for fraud investigation
- Provide historical trend analysis
- Support machine learning model training with labeled data

**Technology:**
- Language: Python (data analysis)
- Data Warehouse: PostgreSQL with TimescaleDB extension (time-series data)
- Analytics: Apache Superset or Metabase for dashboards
- Batch Processing: Apache Spark for large-scale analysis (optional)
- Workflow: Apache Airflow for scheduled reports

**Scaling Strategy:**
- Read-only replica of compliance database
- Columnar format for analytics queries (Parquet on S3)
- Scheduled batch imports (nightly from compliance DB to analytics warehouse)
- Autoscaling: Off-hours batch processing

**Key Metrics:**
- Dashboard query latency (<5 seconds for analyst queries)
- Report generation time
- Data freshness (latency from event to dashboard)

---

#### **Service 6: Frontend API (Backend for Frontend - BFF)**

**Purpose:** Provide unified API for fraud analyst frontend application

**Responsibilities:**
- Expose REST API for historical transaction queries
- Implement WebSocket connection for real-time alert delivery
- Aggregate data from multiple microservices
- Implement rate limiting and authentication
- Cache frequently accessed data
- Support search and filtering across transaction history

**Technology:**
- Language: Node.js (WebSocket support, rapid development)
- WebSocket Server: Socket.io or native WebSocket
- API Framework: Express.js
- Caching: Redis (session cache, frequent queries)
- Authentication: OAuth 2.0 / JWT

**Scaling Strategy:**
- Horizontal scaling with sticky sessions (for WebSocket)
- Load balancer: Layer 7 (application-aware) for WebSocket routing
- Connection pooling: 10,000+ concurrent WebSocket connections per replica

**Key Metrics:**
- API response latency
- WebSocket connection establishment time
- Concurrent user sessions
- Cache hit rate

**Data Flow (Analyst Frontend):**
```
Analyst Workstation
        │
        ├─────────────────────────────────┐
        │                                 │
        ▼                                 ▼
   WebSocket (Real-time)         REST API (Historical)
   - Connect → Alert stream       - GET /transactions
   - Receive alert push           - GET /alerts/{id}
   - Send acknowledge             - POST /search
        │                                 │
        └────────────────┬────────────────┘
                         │
                         ▼
            ┌────────────────────────────┐
            │ Frontend API (BFF)         │
            │ - Authentication           │
            │ - Rate limiting            │
            │ - Caching                  │
            └────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
   Alert Service   Compliance DB   Analytics DB
```

---

### 3.3 Service Dependencies & Coupling

**Dependency Graph:**

```
Transaction Ingestion → Kafka
                           ├─→ Fraud Detection → Kafka
                           │                       ├─→ Alert Service → Kafka
                           │                       │
                           │                       └─→ Compliance → PostgreSQL
                           │
                           └─→ Compliance → PostgreSQL
                                              │
                                              └─→ Analytics → TimescaleDB
                                                                   │
                                                                   └─→ Frontend API (BFF)
```

**Coupling Analysis:**

| Services | Coupling Type | Justification | Risks |
|----------|---------------|---------------|-------|
| Ingestion → Kafka | Event-based (loose) | Decouples transaction receipt from processing | Kafka availability critical |
| Fraud Detection ↔ Compliance | Event-based (loose) | Both consume same transaction events | Duplicate processing possible |
| Alert Service → Frontend API | Pull-based (loose) | WebSocket pulls from Redis for real-time | WebSocket connection drops |
| Analytics → Compliance DB | Batch read (loosest) | Nightly import of data | Eventual consistency acceptable |

**Key Principle:** Services are loosely coupled through Kafka event streaming, enabling independent scaling and deployment.

---

## 4. Event-Driven Communication

### 4.1 Event Architecture

The system uses Apache Kafka as the central nervous system, enabling:

- **High-throughput processing:** 1,000 TPS baseline with 2x burst capacity
- **Event replay:** 7-day retention for compliance and model retraining
- **Publish-Subscribe pattern:** Decoupled service communication
- **Event sourcing:** Complete audit trail of all events

### 4.2 Event Topics & Schemas

#### **Topic: transactions.inbound**

**Purpose:** Raw transaction data from banking core systems  
**Partition Key:** `transaction_id` (ensures single partition per transaction for ordering)  
**Retention:** 7 days (compliance requirement)  
**Throughput:** 1,000 TPS (peak), 100 TPS (baseline)  

**Event Schema (Avro):**
```json
{
  "type": "record",
  "namespace": "com.bank.fraud.events",
  "name": "TransactionReceived",
  "fields": [
    {
      "name": "transaction_id",
      "type": "string",
      "doc": "Unique transaction identifier (UUID v4)"
    },
    {
      "name": "timestamp",
      "type": "long",
      "logicalType": "timestamp-millis",
      "doc": "Transaction timestamp (epoch milliseconds)"
    },
    {
      "name": "sender_account",
      "type": "string",
      "doc": "Sender account identifier"
    },
    {
      "name": "receiver_account",
      "type": "string",
      "doc": "Receiver account identifier"
    },
    {
      "name": "amount",
      "type": {
        "type": "record",
        "name": "Money",
        "fields": [
          {"name": "value", "type": "long", "doc": "Amount in cents"},
          {"name": "currency", "type": "string", "doc": "ISO 4217 currency code"}
        ]
      }
    },
    {
      "name": "transaction_type",
      "type": {
        "type": "enum",
        "name": "TransactionType",
        "symbols": ["WIRE", "ACH", "CARD", "INTERNAL"]
      }
    },
    {
      "name": "metadata",
      "type": {
        "type": "record",
        "name": "TransactionMetadata",
        "fields": [
          {"name": "source_ip", "type": ["null", "string"]},
          {"name": "device_id", "type": ["null", "string"]},
          {"name": "user_agent", "type": ["null", "string"]},
          {"name": "location", "type": ["null", "string"]},
          {"name": "channel", "type": ["null", "string"], "doc": "mobile/web/atm/branch"}
        ]
      }
    }
  ]
}
```

---

#### **Topic: fraud.analysis.results**

**Purpose:** Fraud detection results for downstream consumption  
**Partition Key:** `transaction_id`  
**Retention:** 30 days (analytics and audit)  
**Consumers:** Alert Service, Compliance Service, Analytics Service  

**Event Schema (Avro):**
```json
{
  "type": "record",
  "namespace": "com.bank.fraud.events",
  "name": "FraudAnalyzed",
  "fields": [
    {
      "name": "analysis_id",
      "type": "string",
      "doc": "Unique analysis identifier"
    },
    {
      "name": "transaction_id",
      "type": "string",
      "doc": "Reference to original transaction"
    },
    {
      "name": "timestamp",
      "type": "long",
      "logicalType": "timestamp-millis"
    },
    {
      "name": "fraud_score",
      "type": "double",
      "doc": "Fraud probability (0.0 to 1.0)"
    },
    {
      "name": "decision",
      "type": {
        "type": "enum",
        "name": "FraudDecision",
        "symbols": ["FRAUDULENT", "LEGITIMATE", "REVIEW_REQUIRED"]
      }
    },
    {
      "name": "confidence_level",
      "type": {
        "type": "enum",
        "name": "ConfidenceLevel",
        "symbols": ["HIGH", "MEDIUM", "LOW"]
      }
    },
    {
      "name": "model_version",
      "type": "string",
      "doc": "ML model version used (e.g., v1.2.0)"
    },
    {
      "name": "risk_factors",
      "type": {
        "type": "array",
        "items": {
          "type": "record",
          "name": "RiskFactor",
          "fields": [
            {"name": "factor_name", "type": "string"},
            {"name": "severity", "type": {"type": "enum", "name": "Severity", "symbols": ["HIGH", "MEDIUM", "LOW"]}},
            {"name": "value", "type": ["null", "string"]}
          ]
        }
      },
      "doc": "Contributing factors to fraud score"
    },
    {
      "name": "rules_applied",
      "type": {
        "type": "array",
        "items": "string"
      },
      "doc": "Business rules that affected decision"
    }
  ]
}
```

---

#### **Topic: alerts.generated**

**Purpose:** High-priority fraud alerts for immediate action  
**Partition Key:** `transaction_id`  
**Retention:** 90 days  
**Consumers:** Frontend API, Compliance Service, Alerting Service  

**Event Schema (Avro):**
```json
{
  "type": "record",
  "namespace": "com.bank.fraud.events",
  "name": "AlertGenerated",
  "fields": [
    {
      "name": "alert_id",
      "type": "string",
      "doc": "Unique alert identifier"
    },
    {
      "name": "transaction_id",
      "type": "string"
    },
    {
      "name": "created_at",
      "type": "long",
      "logicalType": "timestamp-millis"
    },
    {
      "name": "severity",
      "type": {
        "type": "enum",
        "name": "AlertSeverity",
        "symbols": ["CRITICAL", "HIGH", "MEDIUM"]
      }
    },
    {
      "name": "title",
      "type": "string",
      "doc": "Short alert title for analyst UI"
    },
    {
      "name": "description",
      "type": "string",
      "doc": "Detailed description of fraud risk"
    },
    {
      "name": "analyst_assigned",
      "type": ["null", "string"],
      "doc": "Assigned analyst ID (null = unassigned)"
    },
    {
      "name": "status",
      "type": {
        "type": "enum",
        "name": "AlertStatus",
        "symbols": ["NEW", "ACKNOWLEDGED", "IN_REVIEW", "RESOLVED"]
      }
    }
  ]
}
```

---

### 4.3 Event Flow Diagrams

**High-Level Event Flow (Happy Path):**

```
Time: T0
Banking Core ──TransactionReceived event──→ Kafka Topic: transactions.inbound

Time: T0 + 10ms
Fraud Detection reads from Kafka
  ├─ Feature engineering: Extract features from transaction
  ├─ Model inference: Score transaction (200ms)
  └─ Decision: Output FraudAnalyzed event

Time: T0 + 250ms
FraudAnalyzed event → Kafka Topic: fraud.analysis.results

Time: T0 + 260ms
Alert Service reads FraudAnalyzed event
  ├─ Check fraud_score >= 0.9
  ├─ Generate AlertGenerated event
  └─ Publish to Kafka Topic: alerts.generated

Time: T0 + 270ms
AlertGenerated event → Kafka Topic: alerts.generated

Time: T0 + 275ms
Frontend API consumes from Redis Streams
  └─ Push WebSocket notification to analyst

Time: T0 + 300ms
Analyst receives alert notification on dashboard
```

**Timeline Summary:**
- T0: Transaction received by bank
- T0 + 250ms: Fraud analysis complete
- T0 + 300ms: Alert displayed to analyst
- **Total latency: 300ms (well below <500ms P95 requirement)**

---

### 4.4 Consumer Group Strategy

**Kafka Consumer Groups:**

| Consumer Group | Topics Consumed | Parallelism | Lag Tolerance | Purpose |
|---|---|---|---|---|
| `fraud-detection-group` | `transactions.inbound` | 16 (partition count) | Low (<10s) | Real-time model inference |
| `compliance-group` | `transactions.inbound`, `fraud.analysis.results` | 4 | Medium (minutes) | Audit trail creation |
| `analytics-group` | `fraud.analysis.results`, `alerts.generated` | 1 (batch) | High (1+ hours) | Nightly reporting |
| `alert-group` | `fraud.analysis.results` | 4 | Low (<5s) | Alert generation |
| `frontend-group` | `alerts.generated` | 1 | Low (<100ms) | Real-time WebSocket push |

**Scaling Strategy:**
- If fraud detection lag > 10 seconds → scale Fraud Detection Service
- If alert generation lag > 5 seconds → scale Alert Service
- Compliance Service: Single-threaded to maintain ordering (acceptable as it's not latency-critical)

---

## 5. Frontend Architecture

### 5.1 Real-Time Analyst Dashboard

The frontend application provides fraud analysts with real-time visibility into transaction risks and system status.

**Key Features:**
1. **Real-Time Alert Stream:** WebSocket-based push of new fraud alerts
2. **Alert Details Dashboard:** View transaction details and fraud evidence
3. **Historical Search:** Query past transactions and alerts
4. **Analyst Response:** Acknowledge alerts, mark false positives, add notes
5. **System Health:** View fraud detection system status and latency metrics
6. **Bulk Operations:** Whitelist/blacklist accounts or patterns

**Technology Stack:**
- Frontend: React 18 with TypeScript
- State Management: Redux Toolkit
- Real-Time: Socket.io for WebSocket
- UI Framework: Material-UI
- Charting: Recharts for metrics visualization

### 5.2 Data Fetching Strategy

**Strategy: Hybrid Approach**

1. **Real-Time Alerts (WebSocket):**
   - Establish persistent WebSocket connection to Frontend API
   - Receive alert push notifications <100ms after fraud detection
   - Maintains connection with heartbeat (ping/pong every 30s)

2. **Historical Data (REST API):**
   - Query transactions by date range, amount, account ID
   - Paginated results (100 per page)
   - Cached by Frontend API (1-minute TTL)

3. **User Context (REST API):**
   - Fetch user profile, roles, permissions
   - Cached in browser localStorage (1-hour TTL)

**Frontend UI Flow:**

```
Analyst Opens Dashboard
         │
         ├──────────────────────┐
         │                      │
         ▼                      ▼
    1. Establish          2. Fetch user profile
    WebSocket             & past alerts
         │                      │
         ├──────────────────────┤
         │                      │
         ▼                      ▼
    Wait for alerts      Display dashboard
    (real-time push)     with historical data
         │
         ├─── WebSocket push: New alert
         │
         ▼
    Display alert notification
         │
         ├─── Analyst clicks alert
         │
         ▼
    Fetch full transaction details
         │
         ├─── Display transaction + fraud evidence
         │
         ├─── Analyst reviews (1-5 minutes)
         │
         ├─── Analyst action: Confirm/False Positive
         │
         ▼
    POST /alerts/{id}/acknowledge
         │
         └──→ Update alert status in database
```

### 5.3 Performance Optimization

**Frontend Performance Targets:**
- Page load: <2 seconds
- Alert notification display: <100ms after WebSocket push
- Search results: <1 second (paginated)
- Dashboard metrics refresh: <5 seconds

**Optimization Strategies:**

1. **Code Splitting:**
   - Lazy load alert details modal (500KB)
   - Lazy load search interface (300KB)

2. **Caching:**
   - Service Worker: Cache static assets (JS, CSS, images)
   - Browser cache: User profile, frequently accessed accounts
   - API cache: Frontend API caches frequent queries (1 minute TTL)

3. **Network Optimization:**
   - Compression: gzip for all API responses
   - Pagination: 100 items per page for search results
   - Selective fields: Request only needed fields from API

4. **Bundle Size:**
   - Initial bundle: <300KB (gzipped)
   - Total with lazy-loaded modules: <1MB

---

## 6. Data Architecture

### 6.1 Database Design

**Primary Database: PostgreSQL 14+**

**Tables:**

```sql
-- Transaction audit table (Compliance Service)
CREATE TABLE compliance.transactions (
    transaction_id UUID PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    sender_account VARCHAR(50) NOT NULL,
    receiver_account VARCHAR(50) NOT NULL,
    amount BIGINT NOT NULL,  -- cents
    currency VARCHAR(3) NOT NULL,
    transaction_type VARCHAR(20) NOT NULL,
    transaction_data JSONB NOT NULL,
    fraud_analysis_result JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(100),
    hash VARCHAR(256) NOT NULL,  -- tamper detection
    INDEX idx_timestamp_created (created_at),
    INDEX idx_sender_receiver (sender_account, receiver_account)
) PARTITION BY RANGE (created_at);  -- Monthly partitions
```

```sql
-- Audit log table (Compliance Service)
CREATE TABLE compliance.audit_log (
    event_id UUID PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    service VARCHAR(50) NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    entity_id UUID NOT NULL,
    change_set JSONB NOT NULL,
    hash VARCHAR(256) NOT NULL,  -- Chain of custody
    INDEX idx_timestamp_entity (timestamp, entity_id),
    INDEX idx_service (service, timestamp)
) PARTITION BY RANGE (timestamp);  -- Weekly partitions
```

```sql
-- Alert table (Alert Service, Frontend API)
CREATE TABLE fraud_detection.alerts (
    alert_id UUID PRIMARY KEY,
    transaction_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    severity VARCHAR(20) NOT NULL,
    title VARCHAR(500) NOT NULL,
    description TEXT NOT NULL,
    analyst_assigned UUID,
    status VARCHAR(20) NOT NULL,  -- NEW, ACKNOWLEDGED, IN_REVIEW, RESOLVED
    created_by VARCHAR(100),
    updated_at TIMESTAMPTZ,
    updated_by VARCHAR(100),
    resolution_notes TEXT,
    FOREIGN KEY (transaction_id) REFERENCES compliance.transactions,
    INDEX idx_status_created (status, created_at),
    INDEX idx_assigned_analyst (analyst_assigned, status),
    INDEX idx_transaction (transaction_id)
);
```

```sql
-- Model performance metrics (Analytics Service)
CREATE TABLE analytics.model_performance (
    id BIGSERIAL PRIMARY KEY,
    model_version VARCHAR(20) NOT NULL,
    evaluation_date DATE NOT NULL,
    precision FLOAT,
    recall FLOAT,
    f1_score FLOAT,
    auc_roc FLOAT,
    true_positives BIGINT,
    false_positives BIGINT,
    true_negatives BIGINT,
    false_negatives BIGINT,
    UNIQUE(model_version, evaluation_date)
);
```

### 6.2 Caching Strategy

**Redis Cache Layers:**

| Cache Layer | TTL | Size | Purpose | Hit Rate Target |
|---|---|---|---|---|
| Feature Cache (Fraud Detection) | 5 min | 10GB | Real-time user/account features | >80% |
| Session Cache (Frontend API) | 1 hour | 500MB | Analyst session data | >95% |
| Query Cache (Frontend API) | 1 minute | 1GB | Frequent API queries | >70% |
| Alert Buffer (Alert Service) | 1 hour | 100MB | Temporary alert storage | >99% |
| Model Metadata (Fraud Detection) | 24 hours | 50MB | Model versions, thresholds | >99% |

**Redis Cluster Configuration:**
- Master-Replica: 3-node cluster with replicas for HA
- Persistence: RDB + AOF (append-only file) for durability
- Eviction Policy: `allkeys-lru` (least recently used)
- Max Memory: 20GB per node

### 6.3 Data Retention & Archival

**Retention Policy:**

| Data Type | Hot Storage | Warm Storage | Cold Storage | Retention |
|---|---|---|---|---|
| Raw Transactions | 7 days (Kafka) | 90 days (PostgreSQL) | 7 years (S3) | 7 years (compliance) |
| Fraud Analysis | 30 days (Kafka) | 1 year (PostgreSQL) | 7 years (S3) | 7 years |
| Alerts | 90 days (PostgreSQL) | — | 1 year (S3) | 1 year |
| Audit Log | 1 year (PostgreSQL) | — | 7 years (S3) | 7 years |

**Archival Process (Daily, 2 AM UTC):**
1. Query transactions older than 90 days from PostgreSQL
2. Convert to Parquet format for compression
3. Upload to S3: `s3://fraud-detection-archive/transactions/YYYY/MM/DD/`
4. Compress: 10:1 ratio (100GB → 10GB)
5. Delete from hot storage
6. Verify integrity with checksums

**Archive Retrieval:**
- Analyst needs to review archived transaction? Use AWS Athena for SQL queries
- Compliance requires specific period? RestoreTransaction Lambda function (restore to PostgreSQL)

---

## 7. Technology Stack

### 7.1 Technology Selections & Justifications

**Core Platform: Kubernetes on AWS (EKS)**

| Component | Technology | Justification | Alternatives Considered |
|---|---|---|---|
| **Container Orchestration** | Kubernetes (EKS) | Cloud-native, auto-scaling, service discovery | Docker Swarm, managed container services |
| **Event Streaming** | Apache Kafka | High throughput (1000 TPS), replay capability, pub-sub, proven in financial services | AWS Kinesis, Redis Streams, RabbitMQ |
| **Message Format** | Apache Avro | Schema versioning, backward compatibility, compact binary format | Protocol Buffers, JSON |
| **Service Mesh** | Istio | Advanced traffic management, security policies, observability (mTLS, tracing) | Linkerd, Consul, no mesh |
| **API Gateway** | AWS API Gateway + ALB | Native AWS integration, WebSocket support, rate limiting | Kong, NGINX Plus, Envoy |
| **Load Balancing** | Application Load Balancer (ALB) | Layer 7 routing for WebSocket, sticky sessions support | Network Load Balancer, NGINX |

---

### 7.2 Microservices Technology Stack

**Transaction Ingestion Service**
```
Language:        Go 1.21
Framework:       gRPC + Protocol Buffers
Build:           Makefile + Docker
Deployment:      Kubernetes Deployment (3 replicas)
Port:            50051 (gRPC), 8080 (Prometheus metrics)
Resource Limits: CPU 500m, Memory 256Mi per pod
Scaling:         Horizontal Pod Autoscaler (HPA) on CPU 70%
```

**Fraud Detection Service**
```
Language:        Python 3.11
ML Framework:    TensorFlow 2.13 (model serving)
Model Registry:  MLflow (model versioning)
Features:        Feast (feature store) or in-process Redis
Build:           Poetry + Docker
Deployment:      Kubernetes Deployment (5-10 replicas)
Port:            8000 (Python uvicorn), 8080 (metrics)
Resource Limits: CPU 2000m, Memory 2Gi per pod (ML model in memory)
GPU Support:     Optional NVIDIA GPU for large models (cost/benefit)
Scaling:         HPA on Kafka consumer lag (custom metric)
```

**Alert Service**
```
Language:        Go 1.21
Framework:       Echo (HTTP framework) + native WebSocket
Build:           Makefile + Docker
Deployment:      Kubernetes Deployment (3 replicas)
Port:            8080 (HTTP), 8081 (WebSocket)
Resource Limits: CPU 500m, Memory 512Mi per pod
Scaling:         HPA on request rate (1000 req/s per pod)
```

**Compliance Service**
```
Language:        Go 1.21
Database:        PostgreSQL 14+ (pgx driver)
Build:           Makefile + Docker
Deployment:      Kubernetes StatefulSet (single replica, strong consistency)
Port:            8080 (HTTP), 5432 (PostgreSQL)
Resource Limits: CPU 1000m, Memory 1Gi
Scaling:         Vertical scaling only (single instance for consistency)
Backup:          AWS RDS automated backups + point-in-time recovery
```

**Analytics & Reporting Service**
```
Language:        Python 3.11
Data Tools:      Pandas, NumPy, Scikit-learn
Workflow:        Apache Airflow (DAG-based scheduling)
Deployment:      Kubernetes CronJob (scheduled)
Port:            8080 (HTTP for dashboards)
Execution:       Nightly at 2 AM UTC
Report Types:    Daily summary, weekly trends, monthly compliance
```

**Frontend API (BFF)**
```
Language:        Node.js 18 (TypeScript)
Framework:       Express.js
Real-Time:       Socket.io (WebSocket library)
Build:           npm + Docker
Deployment:      Kubernetes Deployment (3 replicas)
Port:            3000 (HTTP), 3000 (WebSocket)
Resource Limits: CPU 500m, Memory 512Mi per pod
Scaling:         HPA on HTTP request rate
Session:         Sticky sessions (session affinity) for WebSocket
```

---

### 7.3 Data Storage Technologies

**Primary Databases:**

```
PostgreSQL 14+ (AWS RDS)
├── Instance Class: db.r6i.2xlarge (8 vCPU, 64GB RAM)
├── Storage: 500GB gp3 (3000 IOPS, 125 MB/s throughput)
├── Multi-AZ: Enabled (synchronous replica in different AZ)
├── Backup: Automated daily + point-in-time recovery (35 days)
├── Security: Encrypted at rest (AWS KMS), encrypted in transit (SSL)
├── Monitoring: AWS CloudWatch, enhanced monitoring
└── Maintenance: Weekly during off-peak hours

Kafka Cluster (Confluent Cloud or Self-Managed)
├── Brokers: 3 nodes (HA quorum)
├── Replication Factor: 3 (every partition replicated 3 times)
├── Partitions: 16 per topic (parallelism + 2x burst capacity)
├── Retention: 7 days (compliance requirement)
├── Throughput: 1000 TPS baseline, 2000 TPS burst
├── Storage: 10TB (1KB per message avg)
└── Monitoring: Confluent Control Center or Kafka Manager

Redis Cluster (AWS ElastiCache)
├── Node Type: cache.r6g.xlarge (4GB memory)
├── Cluster: 6 nodes (3 primary + 3 replica)
├── Replication: Cross-AZ for HA
├── Persistence: RDB snapshots every 5 minutes
├── Eviction: allkeys-lru (automatically evict LRU keys)
└── Memory: 24GB total (auto-failover if any node fails)

S3 (Long-term Archive)
├── Bucket: fraud-detection-archive-prod
├── Storage Class: S3 Intelligent-Tiering (auto moves old to Glacier)
├── Versioning: Enabled (compliance)
├── Encryption: AES-256 at rest, SSL/TLS in transit
├── Lifecycle Policy: Move to Glacier after 90 days, delete after 7 years
└── Cost: ~$0.001/GB/month (after tiering)
```

---

### 7.4 Observability Stack

**Logging: ELK Stack (Elasticsearch, Logstash, Kibana)**

```
Elasticsearch (AWS OpenSearch)
├── Nodes: 3 (HA deployment)
├── Storage: 2TB (hot tier), 20TB (warm tier)
├── Log Retention: 30 days hot, 90 days warm, 1 year cold (S3)
├── Index Strategy: Daily indices for time-based retention
├── Shards: 5 primary + 1 replica per index
└── Cluster: Dedicated 3-node domain

Logstash (Kubernetes pods)
├── Deployment: DaemonSet (one per Kubernetes node)
├── Configuration: Parse JSON logs from containers
├── Filtering: Extract request ID, latency, error details
├── Buffering: Local disk queue for guaranteed delivery
└── Output: Elasticsearch, also kafka for event replay
```

**Metrics: Prometheus + Grafana**

```
Prometheus (AWS Managed or Self-Hosted)
├── Scrape Interval: 15 seconds (all services)
├── Storage: 15GB (30-day retention)
├── Retention: 30 days local, 1 year in S3 via Thanos
├── Alerting: Prometheus AlertManager
├── High Availability: 2-node remote storage with Thanos
└── Targets: All Kubernetes pods, Kafka, PostgreSQL, Redis

Grafana
├── Dashboards: Pre-built for fraud detection, system health
├── Alerts: Triggered from Prometheus alert rules
├── Data Source: Prometheus (primary), Elasticsearch (logs), Loki (traces)
└── Users: On-call engineers, fraud team managers
```

**Distributed Tracing: Jaeger**

```
Jaeger
├── Deployment: Kubernetes StatefulSet (3 replicas)
├── Backend: Elasticsearch for trace storage
├── Sampling: 10% of requests traced (adjustable)
├── UI: Web dashboard for trace investigation
├── Integration: Automatic SDK integration (OpenTelemetry)
└── Retention: 30 days (Elasticsearch TTL)
```

**Service Mesh: Istio**

```
Istio
├── Version: 1.17+ (latest stable)
├── Control Plane: istiod (single replica with HA pod disruption budget)
├── Sidecar Injection: Automatic for labeled namespaces
├── mTLS: Enforced across all service-to-service communication
├── Traffic Management: VirtualService for canary deployments
├── Security Policies: NetworkPolicy + PeerAuthentication
└── Observability: Native metrics for all services
```

---

## 8. Observability Strategy

### 8.1 Key Metrics & SLOs

**Service Level Objectives (SLOs):**

```
1. TRANSACTION PROCESSING LATENCY
   SLO: 95% of fraud analyses complete in <500ms
   P95 Latency target: 500ms
   P99 Latency target: 1000ms
   
   Measurement: Time from transaction ingestion to fraud result
   Alert Threshold: P95 > 600ms for 5 minutes
   Tracking: Prometheus histogram (fraud_analysis_duration_ms)

2. ALERT DELIVERY LATENCY
   SLO: 99% of high-confidence alerts delivered to analyst UI within 100ms
   P99 Latency target: 100ms
   
   Measurement: Time from fraud result to analyst WebSocket notification
   Alert Threshold: P99 > 150ms for 10 minutes
   Tracking: Prometheus histogram (alert_delivery_latency_ms)

3. SYSTEM AVAILABILITY
   SLO: 99.95% uptime (22 minutes/month acceptable downtime)
   Target: Combined success rate of transaction ingestion, fraud detection, alerts
   
   Measurement: (Successful transactions) / (Total transactions)
   Alert Threshold: Availability < 99.5% over 15 minutes
   Tracking: Prometheus counter (transaction_processing_success_total)

4. KAFKA QUEUE DEPTH
   SLO: Consumer lag < 10 seconds (fraud detection must keep up)
   Target: Max 100 messages behind for fraud-detection-group
   
   Measurement: Kafka offset lag per consumer group
   Alert Threshold: Lag > 1000 messages for 5 minutes → trigger scaling
   Tracking: Kafka consumer group metrics

5. DATABASE QUERY LATENCY
   SLO: 95% of compliance queries complete in <1000ms
   P95 Latency target: 1000ms (compliance DB not latency-critical)
   
   Measurement: PostgreSQL query execution time
   Alert Threshold: P95 > 2000ms (indicates slow query or lock contention)
   Tracking: PostgreSQL logs via pgBadger

6. FRONTEND API RESPONSE TIME
   SLO: 95% of API calls respond in <500ms
   P95 Latency target: 500ms
   
   Measurement: HTTP request/response time at load balancer
   Alert Threshold: P95 > 750ms for 10 minutes
   Tracking: Prometheus histogram (api_request_duration_ms)
```

### 8.2 Instrumentation Points

**Key Metrics to Instrument:**

**Transaction Ingestion Service:**
```
histogram_ms 'transaction_ingestion_latency' {
  labels: { source, transaction_type }
  buckets: [1, 5, 10, 25, 50, 100, 250, 500]
}

counter 'transaction_validation_errors_total' {
  labels: { error_type }  // "invalid_format", "missing_field", etc.
}

gauge 'transaction_queue_depth' {
  value: messages_waiting_in_buffer
}

counter 'grpc_requests_total' {
  labels: { method, status_code }
}
```

**Fraud Detection Service:**
```
histogram_ms 'fraud_model_inference_latency' {
  labels: { model_version }
  buckets: [50, 100, 150, 200, 250, 300, 400, 500]
}

histogram_ms 'feature_engineering_latency' {
  labels: { feature_type }  // "user_behavior", "transaction_features", etc.
  buckets: [10, 25, 50, 100, 200]
}

histogram_ms 'feature_lookup_latency' {
  labels: { cache_tier }  // "redis_hit", "feature_store", "compute"
  buckets: [1, 5, 10, 25, 50, 100]
}

counter 'fraud_detections_total' {
  labels: { decision, confidence_level }
  // decision: "FRAUDULENT", "LEGITIMATE", "REVIEW_REQUIRED"
  // confidence_level: "HIGH", "MEDIUM", "LOW"
}

gauge 'kafka_consumer_lag' {
  value: current_lag_messages
}

histogram 'fraud_score_distribution' {
  labels: { model_version }
  buckets: [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
  // Understand model scoring behavior
}
```

**Alert Service:**
```
histogram_ms 'alert_generation_latency' {
  labels: { severity }
  buckets: [5, 10, 25, 50, 100, 200]
}

histogram_ms 'alert_delivery_latency' {
  labels: { channel }  // "websocket", "email", "slack"
  buckets: [1, 5, 10, 25, 50, 100, 250, 500]
}

counter 'alerts_total' {
  labels: { severity, channel }
}

gauge 'active_websocket_connections' {
  value: number_of_connected_analysts
}

counter 'alert_deduplication_total' {
  value: duplicate_alerts_suppressed
}
```

**Compliance Service:**
```
histogram_ms 'transaction_audit_latency' {
  labels: { operation }  // "insert", "select", "archive"
  buckets: [5, 10, 25, 50, 100, 200, 500, 1000, 2000]
}

counter 'audit_log_entries_total' {
  labels: { event_type, service }
}

gauge 'transaction_storage_bytes' {
  value: total_bytes_in_database
}

gauge 'audit_log_hash_mismatches' {
  value: failed_tamper_detection_checks  // Should be 0 (alerts on anomaly)
}

counter 'compliance_archive_jobs_total' {
  labels: { status }  // "success", "failure"
}
```

**Frontend API:**
```
histogram_ms 'api_request_duration' {
  labels: { endpoint, method, status_code }
  buckets: [10, 25, 50, 100, 250, 500, 1000, 2000]
}

counter 'api_requests_total' {
  labels: { endpoint, method, status_code }
}

histogram 'api_response_size_bytes' {
  labels: { endpoint }
  buckets: [1KB, 10KB, 100KB, 1MB]
}

gauge 'websocket_connections' {
  labels: { analyst_id }  // Track per analyst for debugging
}

counter 'api_cache_hits_total' {
  labels: { cache_type, endpoint }
  // "redis_hit", "redis_miss"
}
```

**System-Level Metrics:**
```
# Kubernetes pod metrics
container_cpu_usage_seconds_total
container_memory_usage_bytes
pod_network_receive_bytes_total
pod_network_transmit_bytes_total

# Kafka cluster metrics
kafka_server_brokerTopicMetrics_messagesInPerSec
kafka_server_brokerTopicMetrics_bytesOutPerSec
kafka_controller_kafkaController_activeControllerCount

# PostgreSQL metrics
pg_stat_statements_avg_time
pg_stat_statements_calls
pg_connections_total
pg_database_size_bytes

# Redis metrics
redis_connected_clients
redis_used_memory_bytes
redis_expired_keys_total
redis_evicted_keys_total
```

### 8.3 Alerting Rules

**Critical Alerts (Page on-call engineer):**

```
1. Fraud Detection Latency Too High
   Rule: p95_fraud_analysis_latency > 600ms for 5 minutes
   Severity: CRITICAL
   Action: Page on-call engineer, trigger scaling investigation

2. System Availability Below SLO
   Rule: transaction_processing_success_rate < 0.9995 for 10 minutes
   Severity: CRITICAL
   Action: Page entire on-call team, initiate incident response

3. Kafka Consumer Lag Critical
   Rule: fraud_detection_consumer_lag > 1000 messages for 5 minutes
   Severity: CRITICAL
   Action: Trigger immediate horizontal scaling of Fraud Detection pods

4. Database Connection Pool Exhausted
   Rule: pg_connections_total > 90 for 5 minutes
   Severity: CRITICAL
   Action: Page DBA, initiate connection pool investigation

5. Redis Memory Exceeds 90%
   Rule: redis_used_memory_bytes / redis_max_memory > 0.9 for 2 minutes
   Severity: CRITICAL
   Action: Trigger cache eviction policy investigation
```

**High Priority Alerts (Email on-call, escalate if not resolved in 15 min):**

```
1. API Response Time Degradation
   Rule: p95_api_latency > 750ms for 10 minutes
   Severity: HIGH
   Action: Email on-call, check for Kafka lag or database slow queries

2. High Error Rate
   Rule: error_rate > 1% for 5 minutes
   Severity: HIGH
   Action: Email on-call, review recent deployments

3. Alert Delivery Latency
   Rule: p99_alert_latency > 150ms for 10 minutes
   Severity: HIGH
   Action: Email team lead, investigate Frontend API bottleneck

4. Audit Log Hash Mismatch
   Rule: audit_log_hash_mismatches > 0
   Severity: CRITICAL (compliance issue)
   Action: Page security team immediately (tamper detection)
```

**Medium Priority Alerts (Slack notification, non-paging):**

```
1. Model Inference Latency Variance
   Rule: stddev(fraud_model_inference_latency) > 100ms
   Severity: MEDIUM
   Action: Post to #fraud-detection-alerts Slack channel

2. High False Positive Rate
   Rule: false_positive_rate > 2% (calculated daily)
   Severity: MEDIUM
   Action: Post to #ml-team for model review next day

3. WebSocket Disconnections
   Rule: active_websocket_connections drop > 20% in 1 minute
   Severity: MEDIUM
   Action: Post to #platform-alerts for investigation
```

---

## 9. Deployment Architecture

### 9.1 Kubernetes Cluster Architecture

**Multi-AZ Kubernetes Cluster (AWS EKS):**

```
┌─────────────────────────────────────────────────────────────┐
│                   AWS REGION (us-east-1)                    │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐             │
│  │ Availability Zone A       │ Availability Zone B │ ...    │
│  ├────────────┤  ├────────────┤  ├────────────┤             │
│  │            │  │            │  │            │             │
│  │ Master Node│  │ Master Node│  │ Master Node│             │
│  │ (control   │  │ (control   │  │ (control   │             │
│  │ plane)     │  │ plane)     │  │ plane)     │             │
│  │            │  │            │  │            │             │
│  │ Worker     │  │ Worker     │  │ Worker     │             │
│  │ Nodes x3   │  │ Nodes x3   │  │ Nodes x3   │             │
│  │ (m5.xlarge)│  │ (m5.xlarge)│  │ (m5.xlarge)│             │
│  └────────────┘  └────────────┘  └────────────┘             │
│                                                               │
└─────────────────────────────────────────────────────────────┘
              Shared Infrastructure
              ├─ Kafka Cluster (3 brokers across AZs)
              ├─ PostgreSQL RDS (Multi-AZ)
              ├─ Redis ElastiCache (3-node cluster)
              ├─ Application Load Balancer
              ├─ NAT Gateway (1 per AZ)
              └─ Elasticsearch (3-node cluster)
```

**Kubernetes Namespaces:**

```
├── fraud-detection (production services)
│   ├── transaction-ingestion
│   ├── fraud-detection
│   ├── alert-service
│   ├── compliance-service
│   ├── analytics-service
│   └── frontend-api
├── observability (monitoring stack)
│   ├── prometheus
│   ├── grafana
│   ├── jaeger
│   ├── elasticsearch (ELK)
│   └── alertmanager
├── ingress (API gateway)
│   ├── istio-system (service mesh)
│   └── ingress-nginx
├── kube-system (Kubernetes core)
└── kube-public
```

### 9.2 Deployment Pipeline

**CI/CD Pipeline (GitLab CI or GitHub Actions):**

```
Developer Push → Branch
     │
     ├─ Run Tests (unit + integration)
     ├─ Code Quality Scan (SonarQube)
     ├─ SAST (security scan)
     └─ Build Docker Image
     
Merge Request Approval
     │
     ├─ Deploy to Staging (dev cluster)
     ├─ Smoke Tests (verify basic functionality)
     └─ Performance Tests (latency benchmarks)
     
Merge to Main Branch
     │
     ├─ Build Release Docker Image
     ├─ Tag Release (Git tag + Docker tag)
     ├─ Publish to ECR (Elastic Container Registry)
     └─ Create Release Notes
     
Production Deployment (Blue-Green)
     ├─ Canary Deployment: Route 5% → new version
     │  └─ Monitor metrics for 10 minutes
     │     ├─ If OK: Gradually increase to 50%, then 100%
     │     └─ If Anomaly: Automatic rollback to previous version
     │
     ├─ Run Smoke Tests (production)
     └─ Update Load Balancer
```

**Deployment Configuration (Helm):**

```yaml
# Example: fraud-detection Helm values
fraudDetection:
  replicaCount: 5
  image:
    repository: 123456789.dkr.ecr.us-east-1.amazonaws.com/fraud-detection
    tag: v1.2.3
  resources:
    requests:
      memory: "2Gi"
      cpu: "2000m"
    limits:
      memory: "2.5Gi"
      cpu: "3000m"
  autoscaling:
    enabled: true
    minReplicas: 5
    maxReplicas: 20
    targetCPUUtilizationPercentage: 70
    targetMemoryUtilizationPercentage: 80
  livenessProbe:
    httpGet:
      path: /health
      port: 8080
    initialDelaySeconds: 30
    periodSeconds: 10
  readinessProbe:
    httpGet:
      path: /ready
      port: 8080
    initialDelaySeconds: 5
    periodSeconds: 5
```

---

## 10. Security & Compliance

### 10.1 Security Architecture

**Defense in Depth:**

```
┌─────────────────────────────────────────────┐
│ Layer 1: Perimeter Security                 │
│ - AWS VPC with security groups              │
│ - WAF (AWS Web Application Firewall)        │
│ - DDoS protection (AWS Shield)              │
└─────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────────────┐
│ Layer 2: API Gateway Security               │
│ - TLS 1.2+ (enforced)                       │
│ - API key authentication                    │
│ - Rate limiting per key (1000 req/sec)      │
│ - Request signing (HMAC-SHA256)             │
└─────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────────────┐
│ Layer 3: Service Mesh Security              │
│ - Istio mTLS (mutual TLS)                   │
│ - Certificate management (automatic)        │
│ - Service-to-service authorization policies │
└─────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────────────┐
│ Layer 4: Application Security               │
│ - Input validation & sanitization           │
│ - SQL injection prevention (parameterized)  │
│ - CSRF tokens for state-changing operations │
│ - Logging of all sensitive operations       │
└─────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────────────┐
│ Layer 5: Data Security                      │
│ - Encryption at rest (AWS KMS)              │
│ - Encryption in transit (TLS)               │
│ - Encryption in database (column-level)     │
│ - Secrets management (AWS Secrets Manager)  │
└─────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────────────┐
│ Layer 6: Audit & Compliance                 │
│ - CloudTrail (AWS API logging)              │
│ - Application audit logs (immutable)        │
│ - Compliance monitoring (AWS Config)        │
│ - Regular security assessments (annual)     │
└─────────────────────────────────────────────┘
```

### 10.2 Compliance Controls

**PCI-DSS Compliance (Payment Card Industry):**

| Requirement | Implementation | Evidence |
|---|---|---|
| Secure Network | VPC + Security Groups + WAF | AWS Console documentation |
| Encryption | TLS in transit, AES-256 at rest | Encryption key audit log |
| Access Control | RBAC via IAM roles, Kubernetes RBAC | IAM policies, audit logs |
| Regular Testing | DAST/SAST in CI/CD, penetration testing | Test reports |
| Security Policy | Bank's information security policy | Documented procedures |
| Audit Trail | Immutable audit logs, 7-year retention | Compliance audit service |

**SOX Compliance (IT Controls for Financial Reporting):**

| Control | Implementation | Monitoring |
|---|---|---|
| Change Management | Blue-green deployments, approval workflow | GitLab merge request log |
| Segregation of Duties | Dev ≠ Ops ≠ Audit, role-based access | IAM audit logs |
| System Availability | 99.95% SLO, disaster recovery plan | CloudWatch availability metric |
| Data Integrity | Immutable audit logs, hash chain verification | Daily hash validation |
| Incident Response | PagerDuty on-call, incident runbooks | Incident response logs |

---

## 11. Trade-offs & Critical Evaluation

### 11.1 Architectural Trade-offs

**Decision 1: Kafka for Event Streaming (vs. AWS Kinesis)**

**Choice: Apache Kafka**

**Justification:**
- Better throughput (1000+ TPS proven)
- Replay capability (7-day retention)
- Schema management (Avro + Schema Registry)
- Mature ecosystem in financial services
- Portable (not locked into AWS)

**Trade-offs:**
- Operational complexity: Kafka requires expertise to run
- Cost: Self-managed Kafka ~$5K/month vs. Kinesis ~$3K/month
- Learning curve: Team needs Kafka training

**Mitigations:**
- Use Confluent Cloud (managed Kafka) for reduced operations
- Invest in Kafka training for DevOps team
- Document runbooks for common scenarios

---

**Decision 2: Synchronous ML Model Serving (vs. Batch Processing)**

**Choice: Real-Time Model Serving (TensorFlow Serving)**

**Justification:**
- Meets <500ms latency requirement
- Each transaction analyzed independently
- Regulatory requirement for real-time detection
- Better fraud prevention (alerts within seconds)

**Trade-offs:**
- Higher infrastructure cost (~40% more than batch)
- Complexity of model versioning & A/B testing
- Requires feature store for consistent feature engineering

**Mitigations:**
- Use GPU acceleration during peak hours only (cost savings)
- Implement model caching to reduce inference latency
- Use canary deployments for model rollout safety

---

**Decision 3: PostgreSQL as Primary Data Store (vs. NoSQL)**

**Choice: PostgreSQL**

**Justification:**
- ACID compliance (data durability critical for financial services)
- Complex queries (compliance reporting, historical analysis)
- Mature backup/recovery tools
- Regulatory expectation for relational databases

**Trade-offs:**
- Lower horizontal scalability vs. NoSQL
- Complex transactions slower than key-value stores
- Requires careful schema design for partitioning

**Mitigations:**
- Partition by date for archival
- Read replicas for analytics queries (separate from primary)
- Vertical scaling to larger instances if needed

---

**Decision 4: Synchronous WebSocket for Real-Time Alerts (vs. Polling)**

**Choice: WebSocket with Fallback to Polling**

**Justification:**
- <100ms alert delivery requirement
- Persistent connection reduces latency
- Analyst experience is better (instant notifications)
- More efficient than polling (reduces server load)

**Trade-offs:**
- Stateful connections complicate load balancing
- WebSocket failures require graceful fallback
- More infrastructure for connection management

**Mitigations:**
- Implement automatic reconnection logic (exponential backoff)
- Use sticky sessions (L7 load balancer) to maintain connections
- Fallback to HTTP long-polling if WebSocket unavailable

---

**Decision 5: Kubernetes for Orchestration (vs. Fargate/Serverless)**

**Choice: Kubernetes (EKS) with Manual Scaling**

**Justification:**
- Fine-grained control over resource allocation
- Stateful services (PostgreSQL, Redis) need persistent storage
- Complex networking requirements (Kafka, service mesh)
- Mature tooling ecosystem (Helm, Istio, Prometheus)

**Trade-offs:**
- Operational overhead (cluster upgrades, security patches)
- Requires Kubernetes expertise
- Higher management burden vs. serverless

**Mitigations:**
- Use managed Kubernetes (EKS) to reduce operational burden
- Invest in SRE training and automation
- Use Infrastructure as Code (Terraform) for reproducibility

---

### 11.2 Risk Analysis

**High-Risk Scenarios & Mitigations:**

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| **Kafka Broker Failure** | Medium | High (data loss possible) | 3-node cluster with replication factor 3; RTO <5 min |
| **Model Inference Latency Spike** | High | High (missed SLO) | Model caching + GPU acceleration; fallback rules |
| **Database Performance Degradation** | Medium | High (alerts delayed) | Read replicas; connection pooling; query optimization |
| **WebSocket Connection Loss** | Medium | Medium (alerts not delivered) | Auto-reconnect; fallback to polling; in-memory buffer |
| **Kafka Consumer Lag Buildup** | Medium | High (detected fraud delayed) | Auto-scaling based on lag; alert at 1000-msg threshold |
| **Data Breach (Customer PII)** | Low | Critical (regulatory fines) | Encryption at rest/transit; access controls; audit logs |
| **Deployment Bug in Production** | Medium | Medium | Blue-green deployments; canary testing; rollback automation |
| **ML Model Accuracy Degradation** | Medium | Medium (false positives) | A/B testing; daily accuracy monitoring; model retraining pipeline |

---

### 11.3 Financial Services Specific Challenges

**Challenge 1: Regulatory Compliance**

The fraud detection system operates in a heavily regulated environment (PCI-DSS, SOX, AML/CFT). Key implications:

- **Audit Trail:** Every transaction must be captured and immutable for 7 years
- **Data Retention:** Cannot delete transaction data without documented retention policy
- **Change Management:** All system changes require approval and documentation
- **Segregation of Duties:** Different roles (dev, ops, audit) cannot perform each other's duties

**Architectural Response:**
- Immutable audit log table with cryptographic hash chain
- Automated archival to S3 (with legal hold capability)
- Kubernetes RBAC + AWS IAM for role segregation
- GitLab merge request workflow for change approval

---

**Challenge 2: Latency Requirements**

Fraud detection must complete in <500ms to avoid slowing down customer transactions. Missing this SLO can:
- Frustrate customers (transaction hanging)
- Increase fraud losses (delayed detection)
- Violate SLA with banking core systems

**Architectural Response:**
- Optimize model serving (small model, feature cache, GPU)
- Parallel processing (Kafka partitions, horizontal scaling)
- Circuit breaker pattern (timeout fraud detection after 400ms, allow transaction)
- Fallback rules (if model unavailable, use business rules)

---

**Challenge 3: False Positives vs. False Negatives**

The system must balance two risks:
- **High false positive rate:** Blocks legitimate transactions, customer frustration, revenue loss
- **High false negative rate:** Misses fraudulent transactions, financial loss, regulatory fines

**Architectural Response:**
- Confidence scores (output probability, not just yes/no)
- Multiple models (ensemble approach)
- Analyst review queue (high-confidence fraud + medium-confidence cases)
- Continuous model retraining (daily with new labeled data)
- A/B testing (compare model versions on 5% of traffic)

---

**Challenge 4: ML Model Reliability**

ML models can fail in subtle ways:
- Distribution shift (new types of fraud the model hasn't seen)
- Adversarial attacks (fraudsters learn to evade the model)
- Concept drift (legitimate customer behavior changes over time)

**Architectural Response:**
- Model versioning + canary deployments
- Daily model accuracy monitoring
- Fallback to previous model if accuracy drops > 5%
- Feature monitoring (detect distribution shift)
- Human-in-the-loop (analysts review high-uncertainty cases)

---

## 12. Implementation Roadmap

### Phase 1: Foundation (Weeks 1-4)
- [ ] Kubernetes cluster setup (EKS)
- [ ] Kafka cluster deployment
- [ ] PostgreSQL database setup
- [ ] CI/CD pipeline scaffolding
- [ ] Monitoring/observability stack (Prometheus, Grafana)

### Phase 2: Core Services (Weeks 5-12)
- [ ] Transaction Ingestion Service (MVP)
- [ ] Fraud Detection Service (pre-trained model)
- [ ] Alert Service
- [ ] Compliance Service
- [ ] Integration testing

### Phase 3: Frontend & Analytics (Weeks 13-16)
- [ ] Frontend API (BFF)
- [ ] Analyst Dashboard (React frontend)
- [ ] Analytics & Reporting Service
- [ ] User acceptance testing (UAT)

### Phase 4: Hardening & Launch (Weeks 17-20)
- [ ] Security penetration testing
- [ ] Performance tuning & load testing
- [ ] Disaster recovery testing
- [ ] Staff training
- [ ] Production launch (canary → full rollout)

---

## Conclusion

This architecture delivers a production-grade, real-time fraud detection system that meets the bank's critical requirements:

✅ **1,000 TPS throughput** with <500ms latency  
✅ **99.95% availability** with HA deployment across 3 AZs  
✅ **100% transaction replay** capability for compliance  
✅ **Real-time alerting** for fraud analysts (<100ms delivery)  
✅ **Elastic scaling** to handle demand spikes without peak-level costs  
✅ **Comprehensive observability** for operational excellence  

The design prioritizes **resilience, scalability, and compliance** while maintaining the flexibility to evolve as business needs change and new fraud patterns emerge.

---

**Document Version:** 1.0  
**Last Updated:** November 28, 2026  
**Status:** Ready for Review & Implementation Planning
