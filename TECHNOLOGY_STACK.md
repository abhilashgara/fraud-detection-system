# Technology Stack Justifications

## Overview

This document provides detailed justifications for each technology choice in the fraud detection system architecture.

---

## 1. Event Streaming: Apache Kafka

### Why Kafka?

**Requirements:**
- Process 1,000 TPS (peak 2,000)
- Replay transactions for compliance (7-day window)
- Decouple services for independent scaling
- Maintain ordering per transaction

**Kafka Strengths:**
- **Throughput:** Proven at 1M+ messages/second at scale
- **Replay:** Built-in retention (can replay from any point)
- **Partitioning:** Guarantees message ordering per partition key
- **Ecosystem:** Schema Registry (Avro), Kafka Connect, Streams API
- **Operational Maturity:** Widely used in financial services (Bloomberg, JPMorgan, etc.)

**Alternatives Considered:**

| Alternative | Pros | Cons | Why Not Chosen |
|---|---|---|---|
| **AWS Kinesis** | AWS native, managed | High cost (~$0.36/hr), limited retention (24h default), no Avro | Cost 3x higher, replay limited to 24h |
| **Redis Streams** | In-memory, fast | Not durable for high volume, expensive at scale | Cannot handle 1000 TPS reliably, data loss risk |
| **RabbitMQ** | Mature, flexible | Lower throughput than Kafka (10-50K msgs/sec), less replay capability | Latency characteristics don't match requirements |
| **Apache Pulsar** | Multi-tenancy, storage | Operational complexity | Kafka ecosystem more mature, more ops expertise available |

### Deployment Architecture

**Self-Managed vs. Confluent Cloud:**

| Aspect | Self-Managed | Confluent Cloud |
|---|---|---|
| **Cost** | $5-8K/month | $3-5K/month |
| **Operations** | 20% SRE effort | <5% SRE effort |
| **Customization** | Full control | Limited |
| **Data Location** | On-premises/VPC | Confluent-managed |
| **Recommended For** | Bank owns infra, strong ops team | Faster time-to-market |

**Recommendation:** Start with **Confluent Cloud** for faster deployment, migrate to self-managed if cost becomes significant.

---

## 2. ML Model Serving: TensorFlow Serving

### Why TensorFlow Serving?

**Requirements:**
- Low-latency inference (<400ms P95)
- Model versioning for A/B testing
- Handle 1,000 inference requests/second
- Support multiple model formats

**TensorFlow Serving Strengths:**
- **Latency:** Optimized for sub-second inference
- **Throughput:** Handles 10,000+ RPS per server
- **Model Management:** Version control, canary deployments
- **Multi-Model:** Serve multiple models simultaneously
- **Ecosystem:** Native TensorFlow/Keras support, TFLite, SavedModel format

**Alternatives Considered:**

| Alternative | Use Cases | Why Not Here |
|---|---|---|
| **KServe** | Kubernetes-native model serving | Good but adds abstraction layer complexity |
| **Seldon Core** | Multi-framework (PyTorch, SKLearn) | Overkill if only TensorFlow models |
| **Ray Serve** | Distributed model serving | Better for batch processing, not real-time latency |
| **FastAPI + Manual** | Custom inference server | No built-in versioning, more ops burden |

### Configuration Strategy

**Model Architecture (for latency target):**

```
Decision Tree: Primary Model
├─ Inference: <100ms
├─ Accuracy: 92-94% (good for filtering obvious cases)
└─ Used for: Real-time scoring

Deep Learning: Secondary Model (Fallback for hard cases)
├─ Inference: 200-300ms
├─ Accuracy: 96-98% (better but slower)
└─ Used for: A/B testing (5% traffic)
```

**Deployment:**
- Primary model: 1 GB SavedModel format, TensorFlow Lite for edge
- Caching: Redis cache (5-min TTL) for previously seen user/account combinations
- Fallback: If model unavailable, use business rules (rule-based fallback)

---

## 3. Feature Store: Redis + Feast

### Why Hybrid Approach?

**Features needed:**
- User behavior (transaction history, spending patterns)
- Account features (age, credit score, velocity limits)
- Device features (fingerprint, location history)
- Real-time lookup latency (<50ms)

**Redis (Real-time Cache):**
- Pre-computed features stored in Redis
- 5-minute TTL for feature staleness tolerance
- 10GB cluster with automatic eviction

**Feast (Feature Management):**
- Feature registry (catalog of all features)
- Feature definitions (how to compute each feature)
- Historical data for model training
- Batch feature computation (nightly or on-demand)

**Alternative: Single Feature Store**

| Tool | Pros | Cons |
|---|---|---|
| **Feast** | Good feature management | Slower for real-time serving (usually needs external DB) |
| **Tecton** | Enterprise feature platform | Expensive ($50K+/year) for bank this size |
| **Custom** | Full control | High maintenance burden |

**Recommendation:** Use Feast as registry + Redis as real-time serving layer

---

## 4. Databases

### PostgreSQL for Compliance

**Why PostgreSQL?**

```
Requirement: 100% durable, immutable transaction records for 7 years
Answer: PostgreSQL with MVCC + WAL (write-ahead logging)
```

**Key Features:**
- **ACID Compliance:** Guarantees data integrity
- **Point-in-Time Recovery:** Restore to any second (retention: 35 days hot, 7 years in S3)
- **Replication:** 3-way replication across AZs for HA
- **Partitioning:** Monthly partitions for efficient archival
- **Audit Tables:** Keep immutable record of all changes

**Configuration:**
```
AWS RDS Multi-AZ
├─ Primary: db.r6i.2xlarge (8 vCPU, 64GB RAM, $2.5K/month)
├─ Standby 1: Same region (auto-failover)
├─ Standby 2: Different region (manual failover for DR)
└─ Automated backups: Daily + point-in-time (35 days retention)
```

**Scaling Strategy:**
- Vertical scaling: Larger instance type if CPU/memory saturated
- Read replicas: Separate instances for analytics queries
- Partitioning: Monthly archival to cold storage (S3)

---

### Redis for Caching & Sessions

**Why Redis?**

```
Requirement: <50ms feature lookup, <100ms alert delivery
Answer: Redis (in-memory, single-digit millisecond latency)
```

**Use Cases:**
1. **Feature Cache:** User/account features (5min TTL, 80% hit rate)
2. **Alert Buffer:** Temporary alert storage during peak load (1hr retention)
3. **Session Store:** Analyst session data (1hr TTL, 10K concurrent)

**Configuration:**
```
AWS ElastiCache Redis Cluster
├─ Cluster: 6 nodes (3 primary + 3 replica)
├─ Node Type: cache.r6g.xlarge (4GB each = 24GB total)
├─ Persistence: RDB + AOF (AOF every 1 second)
├─ Eviction: allkeys-lru (automatically evict LRU keys)
└─ Cost: ~$1,500/month
```

**Alternatives Considered:**

| Alternative | Why Not |
|---|---|
| **Memcached** | No persistence, no replication, limited data types |
| **DynamoDB** | Lower throughput than Redis for high-frequency access |
| **In-Process Cache** | Doesn't work across multiple service replicas |

---

## 5. Kubernetes & Container Orchestration

### Why Kubernetes (EKS)?

**Requirements:**
- Elastic scaling (5-20 replicas of fraud detection service)
- Service discovery (microservices finding each other)
- Self-healing (restart crashed pods)
- Rolling updates (zero-downtime deployments)

**EKS Advantages:**
- Managed control plane (AWS manages upgrades, patches)
- Multi-AZ support (HA by default)
- Integration with AWS services (IAM, ELB, CloudWatch)
- Mature ecosystem (Helm, Istio, Prometheus all battle-tested)

**Scaling Strategy:**
```
Horizontal Pod Autoscaler (HPA) Rules:

Fraud Detection Service:
├─ Scale out if: Kafka lag > 1000 messages OR CPU > 70%
├─ Scale in if: Kafka lag < 100 messages AND CPU < 30%
├─ Min replicas: 5 (handle baseline load)
└─ Max replicas: 20 (cost cap per business requirement)

Alert Service:
├─ Scale out if: Request rate > 1000 req/s
├─ Scale in if: Request rate < 500 req/s
├─ Min: 3, Max: 10
```

**Alternatives Considered:**

| Alternative | Why Not |
|---|---|
| **ECS (Elastic Container Service)** | Less flexible for complex scenarios, less community tooling |
| **Nomad (HashiCorp)** | Good but requires more ops expertise than Kubernetes |
| **Fargate (Serverless)** | Cannot maintain stateful services (Postgres, Redis) easily |

---

## 6. Service Mesh: Istio

### Why Istio?

**Requirements:**
- Mutual TLS (mTLS) between all services
- Traffic management (canary deployments, circuit breakers)
- Distributed tracing (understand request flow)
- Advanced observability (service-to-service metrics)

**Istio Strengths:**
- **mTLS:** Automatic certificate management and rotation
- **Traffic Policies:** VirtualService for weighted routing (canary)
- **Resilience:** CircuitBreaker, RequestPolicy for fault tolerance
- **Tracing:** Native integration with Jaeger
- **Observability:** Automatic metrics collection (latency, error rates)

**Istio Configuration Examples:**

```yaml
# Canary deployment: 95% old, 5% new
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: fraud-detection
spec:
  hosts:
  - fraud-detection
  http:
  - match:
    - uri:
        prefix: /
    route:
    - destination:
        host: fraud-detection
        subset: v1
      weight: 95
    - destination:
        host: fraud-detection
        subset: v2
      weight: 5
  timeout: 400ms
  retries:
    attempts: 1
    perTryTimeout: 100ms
```

**Alternatives Considered:**

| Alternative | Why Not |
|---|---|
| **Linkerd** | Lighter weight but less feature-rich for complex scenarios |
| **Consul Connect** | Good but requires separate Consul deployment |
| **No Service Mesh** | Manual TLS setup, harder to do canary deployments, less observability |

---

## 7. Monitoring & Observability

### Prometheus for Metrics

**Why Prometheus?**

- Pull-based model (services don't need to send data)
- Time-series database optimized for metrics
- PromQL query language (powerful + simple)
- Ecosystem (Grafana, AlertManager, exporters)

**Alternatives:** InfluxDB, Datadog, New Relic
**Recommendation:** Prometheus (open-source, proven at scale)

### Elasticsearch/ELK for Logs

**Why ELK Stack?**

- Elasticsearch: Distributed log storage with full-text search
- Logstash: Log parsing and enrichment
- Kibana: Web UI for log exploration

**Alternatives:** Splunk (cost), Datadog (cost), CloudWatch Logs (AWS lock-in)
**Recommendation:** ELK (open-source, good cost/performance)

### Jaeger for Tracing

**Why Jaeger?**

- Distributed tracing (understand request flow across services)
- Trace sampling (10% sampled to control cost)
- Jaeger UI (visualize traces, debug latency)

**Integration:** OpenTelemetry SDK automatically collects traces from all services

**Alternatives:** Zipkin (similar), Datadog (cost)
**Recommendation:** Jaeger (open-source, Kubernetes-native)

---

## 8. Deployment & Infrastructure

### Terraform for Infrastructure as Code

**Why Terraform?**

```
Infrastructure should be version-controlled, reproducible, and testable
```

**Terraform Modules:**
```
modules/
├── eks-cluster/
│   ├── vpc.tf
│   ├── subnet.tf
│   ├── eks.tf
│   └── variables.tf
├── rds/
│   ├── postgres.tf
│   ├── security.tf
│   └── backup.tf
├── elasticache/
│   ├── redis.tf
│   └── subnet-groups.tf
└── kafka/
    ├── broker-nodes.tf
    └── security-groups.tf
```

**Benefits:**
- Reproducible environments (dev = staging = prod)
- Version control (audit trail of infrastructure changes)
- Code review (all changes via pull request)

---

## 9. CI/CD Pipeline

### GitLab CI

**Why GitLab CI?**

- Built into GitLab (no separate tool)
- Kubernetes integration (runners in Kubernetes)
- Pipeline as code (.gitlab-ci.yml in repo)

**Pipeline Stages:**

```yaml
stages:
  - test           # Unit tests, integration tests
  - build          # Build Docker image
  - scan           # SAST, container scanning
  - deploy-staging # Deploy to staging cluster
  - deploy-canary  # Deploy to 5% of production
  - deploy-prod    # Full production rollout
```

---

## Summary: Technology Stack Quick Reference

| Component | Technology | Rationale |
|---|---|---|
| **Event Streaming** | Kafka | 1000 TPS, replay, proven |
| **ML Model Serving** | TensorFlow Serving | <100ms inference, versioning |
| **Feature Store** | Feast + Redis | Real-time features, management |
| **Primary DB** | PostgreSQL | ACID, compliance, 7-year retention |
| **Cache** | Redis | <50ms latency, feature storage |
| **Orchestration** | Kubernetes (EKS) | Elastic scaling, service discovery |
| **Service Mesh** | Istio | mTLS, canary deployments, tracing |
| **Metrics** | Prometheus | Scalable, queryable time-series |
| **Logs** | ELK Stack | Full-text search, Kibana UI |
| **Traces** | Jaeger | Distributed tracing, latency analysis |
| **IaC** | Terraform | Reproducible infrastructure |
| **CI/CD** | GitLab CI | Built-in, Kubernetes-native |

---

**Conclusion:** This technology stack is chosen for **reliability, scalability, and observability** while balancing **operational complexity** and **cost**.
