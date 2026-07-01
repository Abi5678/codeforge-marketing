# Oracle Architect Agent - Test Cases

## Test Suite Overview

**Coverage Goals:**
- ✅ Architecture pattern selection accuracy
- ✅ Tech stack recommendations match requirements
- ✅ API spec generation correctness
- ✅ Database schema validity
- ✅ Effort estimation accuracy (±15%)

---

## 1. Happy Path Tests

### Test 1.1: Standard Architecture Recommendation

**Objective:** Verify correct architecture pattern selection for typical requirements

**Input:**
```json
{
  "team_size": 4,
  "timeline_weeks": 12,
  "budget_usd": 200000,
  "domain_complexity": "medium",
  "expected_users": 50000,
  "traffic_pattern": "steady",
  "compliance": ["GDPR"],
  "consistency_required": "eventual"
}
```

**Expected Output:**
- ✅ Monolith scores highest (60-75/100)
- ✅ Rationale includes team size, timeline fit
- ✅ Mentions migration path to microservices at scale

**Assertions:**
```python
results = scorer.evaluate_all(requirements)
assert results[0]["pattern"] == "monolith"
assert 60 <= results[0]["score"] <= 75
assert "team_size" in results[0]["bonuses"] or "timeline" in results[0]["bonuses"]
```

---

### Test 1.2: Microservices Recommendation for Large Scale

**Objective:** Verify microservices selected for complex, large-scale systems

**Input:**
```json
{
  "team_size": 15,
  "timeline_weeks": 24,
  "budget_usd": 1000000,
  "domain_complexity": "complex",
  "expected_users": 500000,
  "traffic_pattern": "high",
  "needs_independent_deploys": True
}
```

**Expected Output:**
- ✅ Microservices scores highest (75-90/100)
- ✅ Bonuses applied: large_team, high_scale, independent_deployments
- ✅ Warnings about DevOps complexity

---

### Test 1.3: Serverless for Sporadic Traffic

**Objective:** Verify serverless recommended for event-driven, unpredictable load

**Input:**
```json
{
  "team_size": 3,
  "traffic_pattern": "sporadic",
  "event_driven": True,
  "low_initial_cost": True,
  "no_devops_team": True
}
```

**Expected Output:**
- ✅ Serverless scores highest (70-85/100)
- ✅ Bonuses: sporadic_traffic, event_driven, no_devops_team
- ✅ Warnings about cold starts, vendor lock-in

---

## 2. Edge Case Tests

### Test 2.1: Conflicting Requirements

**Input:**
```json
{
  "team_size": 2,
  "expected_users": 1000000,
  "budget_usd": 50000,
  "timeline_weeks": 6
}
```

**Expected Behavior:**
```
✅ Detects conflicts:
  - "Small team but expecting million users"
  - "Tight budget but high scale expectations"
  - "Short timeline for ambitious goals"
✅ Recommends phased approach (MVP first)
✅ Adjusts estimates with high uncertainty flag
```

---

### Test 2.2: Missing Critical Requirements

**Input:**
```json
{
  "team_size": 5
  // Missing: timeline, budget, scale, compliance
}
```

**Expected Behavior:**
```
✅ Identifies missing fields
✅ Asks clarifying questions before recommending
✅ Provides preliminary recommendation with low confidence
✅ Flags estimate as "Requires refinement"
```

---

### Test 2.3: Compliance-Heavy Industry

**Input:**
```json
{
  "compliance": ["HIPAA", "SOC2", "GDPR", "PCI-DSS"],
  "domain_complexity": "complex"
}
```

**Expected Behavior:**
```
✅ Adds compliance-specific requirements:
  - Audit logging mandatory
  - Data encryption at rest and in transit
  - Access controls, RBAC
  - Data residency controls
✅ Increases effort estimate by 20-30%
✅ Recommends technologies with compliance certifications
```

---

## 3. API Spec Generation Tests

### Test 3.1: Valid OpenAPI Generation

**Input:**
```yaml
resources:
  - name: Article
    fields:
      - title: string
      - content: string
      - author_id: uuid
      - status: enum[draft,published,archived]
    relationships:
      - author: User
```

**Expected Output:**
```
✅ Valid OpenAPI 3.0 YAML (passes swagger.io validation)
✅ All CRUD endpoints generated:
   - GET /articles
   - POST /articles
   - GET /articles/{id}
   - PUT /articles/{id}
   - DELETE /articles/{id}
✅ Proper schemas with types, required fields
✅ Authentication requirements on all endpoints
✅ Error response schemas defined
✅ Pagination parameters on list endpoints
```

**Validation:**
```bash
swagger-cli validate api-spec.yaml
openapi-generator validate -i api-spec.yaml
```

---

### Test 3.2: Relationship Handling

**Input:**
```yaml
resources:
  - name: Order
    relationships:
      - user: User (one-to-many)
      - items: OrderItem (one-to-many)
      - payment: Payment (one-to-one)
```

**Expected Output:**
```
✅ Nested resources in schemas
✅ Proper foreign key references
✅ Include/exclude query parameters on GET
✅ Cascade delete behavior documented
✅ Eager loading endpoints (e.g., /orders/{id}?include=items,payment)
```

---

## 4. Database Schema Tests

### Test 4.1: PostgreSQL Schema Validity

**Input:** Standard resource definition

**Expected Output:**
```
✅ Valid PostgreSQL 15+ syntax
✅ All tables have primary keys (UUID)
✅ Foreign keys with ON DELETE CASCADE
✅ Indexes on:
   - Foreign keys
   - Frequently queried fields
   - Soft delete (partial index)
   - Full-text search (GIN trgm)
✅ Row Level Security policies
✅ Triggers for updated_at
✅ Audit logging table
```

**Validation:**
```bash
psql -f schema.sql --dry-run
pglint schema.sql
```

---

### Test 4.2: Multi-Tenancy Isolation

**Input:** Multi-tenant requirements

**Expected Output:**
```
✅ tenant_id field on all resource tables
✅ Composite indexes including tenant_id
✅ RLS policies enforce tenant isolation
✅ No cross-tenant queries possible
✅ Tenant-specific connection pooling (if needed)
```

---

## 5. Effort Estimation Accuracy Tests

### Test 5.1: Historical Comparison

**Input:** Requirements from completed projects

**Expected vs Actual:**
```
✅ Estimation accuracy within ±15% of actual hours
✅ Phase breakdown proportional to actual effort
✅ Risk buffers appropriate (not over/under-estimated)
```

**Test Data:**
```
Project A: Estimated 500h, Actual 540h (8% under) ✅
Project B: Estimated 800h, Actual 750h (6% over) ✅
Project C: Estimated 400h, Actual 520h (23% under) ❌
  → Root cause: Scope creep, re-estimate with larger buffer
```

---

### Test 5.2: Team Size Scaling

**Input:** Same project, different team sizes

**Expected Behavior:**
```
✅ 2 devs: Timeline = X weeks
✅ 4 devs: Timeline ≈ X/2 weeks (with 10-15% communication overhead)
✅ 8 devs: Timeline ≈ X/4 weeks (with 20-30% communication overhead)
✅ Recognizes when adding developers slows down (Brooks' Law)
```

---

## 6. Performance & Stress Tests

### Test 6.1: Large Specification Processing

**Input:** 50+ resources, 200+ fields, 100+ relationships

**Performance Requirements:**
```
✅ Generate full architecture package in <10 minutes
✅ API spec generation: <2 minutes
✅ Database schema: <1 minute
✅ Effort estimate: <3 minutes
✅ Memory usage: <2GB peak
```

---

### Test 6.2: Concurrent Requests

**Scenario:** 5 simultaneous architecture requests

**Expected Behavior:**
```
✅ All complete successfully
✅ No resource contention
✅ Linear scaling (5 requests ≈ 5x single time)
✅ No data leakage between projects
```

---

## 7. QA Checkpoints

### Pre-Delivery Checklist

**Architecture Quality:**
- ✅ Pattern selection justified with scores
- ✅ At least 2 alternatives considered
- ✅ Migration path documented
- ✅ Tech stack matches team skills or has training plan

**API Spec Quality:**
- ✅ Passes OpenAPI validator
- ✅ All resources covered
- ✅ Authentication/authorization defined
- ✅ Error handling consistent
- ✅ Pagination standardized

**Database Quality:**
- ✅ Schema normalized (3NF) or intentionally denormalized
- ✅ All tables have indexes
- ✅ RLS enabled where needed
- ✅ Audit logging configured
- ✅ Migrations tested

**Estimate Quality:**
- ✅ All phases included
- ✅ Risks identified with mitigations
- ✅ Assumptions documented
- ✅ Confidence level appropriate
- ✅ Payment schedule included

---

## 8. Performance Benchmarks

| Metric | Target | Actual |
|--------|--------|--------|
| Architecture Decision Time | <30 min | - |
| API Spec Generation | <5 min | - |
| DB Schema Generation | <2 min | - |
| Estimate Accuracy (±15%) | >80% of projects | - |
| Client Approval Rate (First Draft) | >70% | - |
| Revision Rounds | <2 | - |

---

**End of Oracle Architect Test Cases**