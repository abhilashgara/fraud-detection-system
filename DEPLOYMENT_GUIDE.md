# Deployment Guide

## Phase 1: Infrastructure Setup (Weeks 1-2)

### 1.1 AWS Account & VPC Setup

```bash
# Using Terraform
terraform init
terraform plan -var-file=prod.tfvars
terraform apply -var-file=prod.tfvars

# Created resources:
# - VPC with 3 AZs
# - Subnets (public + private per AZ)
# - NAT Gateways (1 per AZ)
# - Internet Gateway
# - Route tables
```

### 1.2 EKS Cluster

```bash
# Create EKS cluster (via Terraform)
# - 3 master nodes (AWS-managed)
# - 9 worker nodes (m5.xlarge)
# - Auto-scaling group (3-15 nodes)
# - IAM service accounts for RBAC

# Post-deployment verification
aws eks describe-cluster --name fraud-detection-prod
kubectl get nodes
kubectl get svc -A
```

### 1.3 Data Stores

**PostgreSQL:**
```bash
# AWS RDS Multi-AZ PostgreSQL
# - Subnet group: fraud-detection-db-subnet
# - Security group: allow port 5432 from EKS
# - Parameter group: custom (max_connections=1000)
# - Backup: daily automated, 35-day retention

# Post-deployment
psql -h fraud-detection-db.c123456789.us-east-1.rds.amazonaws.com \
     -U postgres
CREATE DATABASE fraud_detection;
```

**Redis Cluster:**
```bash
# AWS ElastiCache Redis
# - Cluster: fraud-detection-prod (6 nodes)
# - Node type: cache.r6g.xlarge
# - Automatic failover: enabled
# - Multi-AZ: enabled

# Test connection
redis-cli -h fraud-detection-redis.c123456789.cache.amazonaws.com ping
```

**Kafka Cluster:**
```bash
# Confluent Cloud (recommended) OR self-managed
# - Cluster: fraud-detection-prod
# - Brokers: 3
# - Replication factor: 3
# - Throughput: 500 MB/sec (burst to 1000)

# Create topics
kafka-topics --bootstrap-server broker1,broker2,broker3 --create \
  --topic transactions.inbound \
  --partitions 16 \
  --replication-factor 3 \
  --config retention.ms=604800000  # 7 days

kafka-topics --bootstrap-server broker1,broker2,broker3 --create \
  --topic fraud.analysis.results \
  --partitions 16 \
  --replication-factor 3 \
  --config retention.ms=2592000000  # 30 days
```

---

## Phase 2: Kubernetes Setup (Weeks 3-4)

### 2.1 Istio Service Mesh Installation

```bash
# Install Istio
istioctl install --set profile=production -y

# Install ingress gateway
kubectl apply -f - <<EOF
apiVersion: networking.istio.io/v1beta1
kind: Gateway
metadata:
  name: fraud-detection-gateway
  namespace: fraud-detection
spec:
  selector:
    istio: ingressgateway
  servers:
  - port:
      number: 80
      name: http
      protocol: HTTP
    hosts:
    - "*"
  - port:
      number: 443
      name: https
      protocol: HTTPS
    tls:
      mode: SIMPLE
      credentialName: fraud-detection-tls
    hosts:
    - "api.fraud-detection.bank.com"
EOF

# Enable sidecar injection
kubectl label namespace fraud-detection istio-injection=enabled
```

### 2.2 Observability Stack

```bash
# Install Prometheus
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack \
  -n observability --create-namespace \
  -f prometheus-values.yaml

# Install Grafana
helm install grafana grafana/grafana \
  -n observability \
  -f grafana-values.yaml

# Install Jaeger
helm install jaeger jaegertracing/jaeger \
  -n observability \
  -f jaeger-values.yaml

# Install ELK Stack
helm install elasticsearch bitnami/elasticsearch -n observability
helm install logstash bitnami/logstash -n observability
helm install kibana bitnami/kibana -n observability
```

### 2.3 Namespaces & RBAC

```bash
# Create namespaces
kubectl create namespace fraud-detection
kubectl create namespace observability
kubectl create namespace ingress-nginx

# Create service accounts
kubectl create serviceaccount fraud-detection-ci -n fraud-detection

# Create role (permissions to deploy)
kubectl create role deployer \
  --verb=create,update,patch \
  --resource=deployments,statefulsets,services \
  -n fraud-detection

# Bind role to service account
kubectl create rolebinding deployer-binding \
  --role=deployer \
  --serviceaccount=fraud-detection-ci \
  -n fraud-detection
```

---

## Phase 3: Service Deployment (Weeks 5-12)

### 3.1 Transaction Ingestion Service

```bash
# Build Docker image
docker build -t 123456789.dkr.ecr.us-east-1.amazonaws.com/transaction-ingestion:v1.0.0 .
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/transaction-ingestion:v1.0.0

# Deploy via Helm
helm install transaction-ingestion ./helm/transaction-ingestion \
  -n fraud-detection \
  --values values-prod.yaml

# Verify deployment
kubectl get pods -n fraud-detection -l app=transaction-ingestion
kubectl logs -n fraud-detection -l app=transaction-ingestion
```

**Helm values (values-prod.yaml):**
```yaml
replicaCount: 3
image:
  repository: 123456789.dkr.ecr.us-east-1.amazonaws.com/transaction-ingestion
  tag: v1.0.0
resources:
  requests:
    memory: "256Mi"
    cpu: "500m"
  limits:
    memory: "512Mi"
    cpu: "1000m"
autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
env:
  KAFKA_BOOTSTRAP_SERVERS: "broker1:9092,broker2:9092,broker3:9092"
  DATABASE_URL: "postgresql://user:pass@fraud-detection-db:5432/fraud_detection"
```

### 3.2 Fraud Detection Service (ML Model)

```bash
# Download pre-trained model
gsutil cp gs://bank-fraud-models/xgboost-v1.0.0.pb ./model/

# Build with TensorFlow Serving
docker build -t 123456789.dkr.ecr.us-east-1.amazonaws.com/fraud-detection:v1.0.0 .
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/fraud-detection:v1.0.0

# Deploy
helm install fraud-detection ./helm/fraud-detection \
  -n fraud-detection \
  --values values-prod.yaml

# Check model loaded
kubectl logs -n fraud-detection -l app=fraud-detection | grep "model loaded"
```

**Scaling Configuration:**
```yaml
autoscaling:
  enabled: true
  minReplicas: 5
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Pods
    pods:
      metric:
        name: kafka_consumer_lag
      target:
        type: AverageValue
        averageValue: "1000"  # Scale if lag > 1000
```

### 3.3 Alert Service

```bash
helm install alert-service ./helm/alert-service \
  -n fraud-detection \
  --values values-prod.yaml

# Verify WebSocket connectivity
kubectl port-forward -n fraud-detection svc/alert-service 8081:8081
# Test: wscat -c ws://localhost:8081/alerts
```

### 3.4 Compliance Service

```bash
helm install compliance-service ./helm/compliance-service \
  -n fraud-detection \
  --values values-prod.yaml

# Initialize database schema
kubectl exec -it -n fraud-detection pod/compliance-service-0 -- \
  psql -U postgres -d fraud_detection -f /scripts/schema.sql
```

### 3.5 Frontend API (BFF)

```bash
helm install frontend-api ./helm/frontend-api \
  -n fraud-detection \
  --values values-prod.yaml

# Test API
curl http://frontend-api.fraud-detection.svc.cluster.local/health
```

---

## Phase 4: Testing & Validation

### 4.1 Load Testing

```bash
# Using Apache JMeter or ghz for gRPC
ghz --insecure \
    --proto ./proto/transaction.proto \
    --call Transaction.ProcessTransaction \
    -d '{"transaction_id":"test-123","amount":1000}' \
    -c 100 -n 10000 \
    transaction-ingestion:50051

# Check latency metrics
# P50: 10ms
# P95: 25ms
# P99: 50ms
```

### 4.2 Integration Testing

```bash
# End-to-end flow
1. Send transaction via Transaction Ingestion API
2. Verify event in Kafka topic (transactions.inbound)
3. Wait for Fraud Detection to process
4. Verify fraud score in Kafka topic (fraud.analysis.results)
5. Wait for Alert Service to generate alert
6. Verify alert in Kafka topic (alerts.generated)
7. Verify alert in Frontend API via REST endpoint
8. Verify alert transmitted via WebSocket to analyst
```

### 4.3 Compliance Testing

```bash
# Verify audit log chain
1. Insert transaction into database
2. Retrieve transaction and audit log
3. Verify hash chain: hash(T1) = compute_hash(T0, T1_data)
4. Verify 7-year retention policy in S3

# Archive test
1. Trigger manual archive of old transactions
2. Verify data moved to S3
3. Query via Athena to confirm retrieval
```

---

## Phase 5: Production Deployment (Week 20)

### 5.1 Blue-Green Deployment

```bash
# Deploy new version to "green" environment
helm install fraud-detection-green ./helm/fraud-detection \
  --values values-prod.yaml \
  --set image.tag=v1.1.0

# Verify green environment is healthy
kubectl run health-check --image=curlimages/curl --rm -it -- \
  curl http://fraud-detection-green/health

# Switch traffic from blue to green
kubectl patch service fraud-detection -p \
  '{"spec":{"selector":{"deployment":"fraud-detection-green"}}}'

# Monitor for 10 minutes, then delete blue
helm uninstall fraud-detection-blue
```

### 5.2 Canary Deployment (Preferred)

```bash
# Deploy new version with 5% traffic
kubectl apply -f - <<EOF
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
        subset: v1  # Current version (95%)
      weight: 95
    - destination:
        host: fraud-detection
        subset: v2  # New version (5%)
      weight: 5
  timeout: 400ms
EOF

# Monitor metrics for 10 minutes
# If good: increase to 50%, then 100%
# If bad: automatic rollback to 100% v1
```

---

## Operational Procedures

### Database Backup & Recovery

```bash
# Automated backups
# AWS RDS: Daily snapshots, 35-day retention (automatic)

# Manual backup
aws rds create-db-snapshot \
  --db-instance-identifier fraud-detection-db \
  --db-snapshot-identifier fraud-detection-db-snap-$(date +%Y%m%d)

# Point-in-time recovery
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier fraud-detection-db \
  --target-db-instance-identifier fraud-detection-db-recovered \
  --restore-time 2026-11-28T14:30:00Z
```

### Kafka Disaster Recovery

```bash
# Monitor consumer lag
kafka-consumer-groups --bootstrap-server broker1:9092 \
  --group fraud-detection-group \
  --describe

# If lag is high, reset offset to latest
kafka-consumer-groups --bootstrap-server broker1:9092 \
  --group fraud-detection-group \
  --reset-offsets \
  --to-latest \
  --execute
```

### Scaling Procedures

```bash
# Manual scaling (if autoscaling not responding)
kubectl scale deployment fraud-detection \
  --replicas=15 \
  -n fraud-detection

# Check HPA status
kubectl describe hpa fraud-detection-hpa -n fraud-detection
```

---

## Monitoring & Alerting Setup

### Critical Alerts

```
Prometheus alert rules (prometheus-rules.yaml):

1. FraudDetectionLatency
   alert: if p95_latency > 600ms for 5 minutes

2. SystemAvailability
   alert: if error_rate > 0.5% for 10 minutes

3. KafkaLagHigh
   alert: if consumer_lag > 1000 for 5 minutes
```

### Grafana Dashboards

Pre-built dashboards:
1. **System Overview:** Throughput, latency, errors
2. **Fraud Detection:** Model inference, scores, accuracy
3. **Alerts:** Generation rate, delivery latency, analyst response
4. **Infrastructure:** Pod CPU/memory, Kubernetes node health
5. **Database:** Connection pool, query latency, storage growth

---

## Rollback Procedures

### Quick Rollback (Helm)

```bash
# If deployment causes issues
helm rollback fraud-detection 0 -n fraud-detection
# Returns to previous release

# Check rollback status
helm history fraud-detection -n fraud-detection
```

### Instant Rollback (Istio VirtualService)

```bash
# Revert traffic to previous version
kubectl apply -f - <<EOF
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: fraud-detection
spec:
  hosts:
  - fraud-detection
  http:
  - route:
    - destination:
        host: fraud-detection
        subset: v1  # All traffic back to v1
      weight: 100
EOF
```

---

## Post-Deployment Checklist

- [ ] All pods running (kubectl get pods -n fraud-detection)
- [ ] Services communication healthy (verify Kafka flow end-to-end)
- [ ] Metrics flowing to Prometheus
- [ ] Logs flowing to Elasticsearch
- [ ] Traces visible in Jaeger
- [ ] Grafana dashboards showing data
- [ ] Alerts configured and testing (send test alert)
- [ ] Backup/recovery tested (restore from snapshot)
- [ ] Load test completed (1000 TPS sustained)
- [ ] Compliance audit ready (audit log verified)
- [ ] Team training completed
- [ ] Runbooks documented

---

**Version:** 1.0  
**Last Updated:** November 28, 2026
