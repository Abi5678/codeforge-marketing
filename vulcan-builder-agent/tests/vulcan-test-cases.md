# Vulcan Builder Agent - Test Cases

## Test Suite Overview

**Coverage Goals:**
- ✅ Code generation from OpenAPI specs
- ✅ Test execution and reporting
- ✅ Deployment automation
- ✅ Error handling and recovery
- ✅ Performance optimization

---

## 1. Code Generation Tests

### Test 1.1: Generate Backend Routes from OpenAPI

**Input:**
```yaml
paths:
  /articles:
    get:
      operationId: listArticles
      tags: [Articles]
    post:
      operationId: createArticle
    get:
      path: /articles/{id}
      operationId: getArticle
    put:
      path: /articles/{id}
      operationId: updateArticle
    delete:
      path: /articles/{id}
      operationId: deleteArticle
```

**Expected Output:**
```typescript
// src/routes/articles.routes.ts
✅ Express router with all 5 endpoints
✅ Authentication middleware applied
✅ Validation middleware for POST/PUT
✅ Error handling with AppError
✅ Proper HTTP status codes (200, 201, 204, 400, 404)
```

**Assertions:**
```python
generated = generator.generate_backend(spec)
assert 'src/routes/articles.routes.ts' in generated.keys()
assert 'router.get(' in generated['src/routes/articles.routes.ts']
assert 'router.post(' in generated['src/routes/articles.routes.ts']
assert 'authenticate' in generated['src/routes/articles.routes.ts']
```

---

### Test 1.2: Generate Service Layer

**Expected Output:**
```typescript
// src/services/articles.service.ts
✅ Service class with CRUD methods
✅ Caching with Redis (5 min TTL)
✅ Duplicate name checking
✅ Multi-tenant isolation (userId)
✅ Logging for audit trail
```

---

### Test 1.3: Generate Frontend Components

**Expected Output:**
```tsx
// frontend/src/components/ArticlesList.tsx
✅ React functional component
✅ React Query for data fetching
✅ Pagination support
✅ Loading and error states
✅ Delete confirmation modal
✅ Create modal integration
```

---

### Test 1.4: Handle Complex OpenAPI Features

**Input:** OpenAPI with:
- Request/response schemas
- Security requirements
- Pagination parameters
- Sorting/filtering
- File uploads

**Expected Behavior:**
```
✅ All schemas mapped to TypeScript types
✅ Security requirements enforced
✅ Query parameters validated
✅ File upload endpoints detect
```

---

## 2. Test Runner Tests

### Test 2.1: Execute Unit Tests

**Setup:** Project with 50 unit tests (45 passing, 5 failing)

**Expected Output:**
```
✅ Test runner executes all tests
✅ Parses JSON report correctly
✅ Reports: 45 passed, 5 failed
✅ Exit code 1 (failure)
```

---

### Test 2.2: Auto-Retry Failed Tests

**Setup:** 5 flaky tests (fail 30% of time)

**Expected Behavior:**
```
✅ Retry up to 2 times
✅ Exponential backoff (1s, 2s, 4s)
✅ Track retry success rate
✅ Skip consistently failing tests after 3 retries
```

---

### Test 2.3: Coverage Threshold Enforcement

**Setup:** Project with 75% coverage

**Expected Behavior:**
```
✅ Coverage analysis runs
✅ Reports 75% coverage
✅ Fails quality gate (<80%)
✅ Lists uncovered files
```

---

### Test 2.4: Parallel Test Execution

**Setup:** 200 unit tests across 10 files

**Expected Behavior:**
```
✅ Tests run in parallel (max 4 workers)
✅ Total time < sum of individual times
✅ No test interference/isolation issues
✅ Accurate aggregated results
```

---

## 3. Deployment Tests

### Test 3.1: Docker Build Success

**Expected Output:**
```
✅ Multi-stage build completes
✅ Production image <500MB
✅ Non-root user configured
✅ Health check passes
✅ No build warnings/errors
```

---

### Test 3.2: CI/CD Pipeline Execution

**Setup:** Push to develop branch

**Expected Workflow:**
```
✅ lint-and-typecheck job runs
✅ test job runs (with DB/Redis)
✅ build job runs
✅ deploy-staging deploys to ECS
✅ All jobs complete successfully
```

---

### Test 3.3: Production Deployment (Blue-Green)

**Expected Behavior:**
```
✅ Deploy to inactive slot (green)
✅ Run smoke tests on green
✅ Switch traffic from blue to green
✅ Monitor for 5 minutes
✅ If errors: rollback to blue
✅ If success: mark blue as standby
```

---

### Test 3.4: Rollback on Failure

**Scenario:** Production deployment fails health checks

**Expected Behavior:**
```
✅ Detect deployment failure
✅ Automatic rollback to previous version
✅ Notify team of failure + rollback
✅ Generate incident report
```

---

## 4. Error Handling Tests

### Test 4.1: TypeScript Compilation Errors

**Input:** Code with type errors

**Expected Behavior:**
```
✅ Parse error output (file:line:message)
✅ Identify error type (type mismatch, missing import)
✅ Suggest fix (import, type annotation)
✅ Auto-fix simple errors if possible
✅ Escalate complex errors to human after 3 failures
```

---

### Test 4.2: Database Connection Failures

**Scenario:** DB unavailable during tests

**Expected Behavior:**
```
✅ Retry connection (3 attempts, 2s delay)
✅ If still failing: skip DB-dependent tests
✅ Report: "X tests skipped due to DB unavailability"
✅ Exit code 0 (partial success)
```

---

### Test 4.3: npm Install Failures

**Scenario:** Dependency install fails

**Expected Behavior:**
```
✅ Clear node_modules and retry
✅ Try alternative registry (backup)
✅ If still failing: report missing package
✅ Suggest workaround (different version)
```

---

### Test 4.4: Out of Memory During Build

**Scenario:** Build process exceeds memory limit

**Expected Behavior:**
```
✅ Detect OOM from exit code/signal
✅ Suggest: increase memory, reduce parallelism
✅ Retry with BUILD_MAX_WORKERS=1
✅ If still failing: escalate to human
```

---

## 5. Performance Tests

### Test 5.1: Code Generation Speed

**Benchmark:** Generate full backend + frontend for 10 resources

**Performance Requirements:**
```
✅ Parse OpenAPI spec: <100ms
✅ Generate all routes: <500ms
✅ Generate all services: <500ms
✅ Generate all components: <1s
✅ Total time: <2s
```

---

### Test 5.2: Large Codebase Processing

**Setup:** 100+ files, 50K+ lines of code

**Expected Behavior:**
```
✅ Static analysis completes in <5 minutes
✅ No memory leaks (peak <2GB)
✅ Results cached for incremental runs
```

---

### Test 5.3: Concurrent Build Requests

**Scenario:** 3 simultaneous build requests

**Expected Behavior:**
```
✅ All builds complete successfully
✅ No resource contention
✅ Linear scaling (3x single time max)
✅ No cross-contamination between builds
```

---

## 6. Integration Tests

### Test 6.1: End-to-End Code Generation + Testing

**Workflow:**
```
1. Load OpenAPI spec
2. Generate backend (routes, services)
3. Generate frontend components
4. Write test skeletons
5. Run tests
6. Report coverage
```

**Success Criteria:**
```
✅ All generated code compiles
✅ >80% test coverage achieved
✅ Zero linting errors
✅ All quality gates pass
```

---

### Test 6.2: Self-Healing Loop

**Scenario:** Generated code has type errors

**Expected Behavior:**
```
1. Detect compilation errors
2. Analyze error messages
3. Auto-fix type annotations
4. Re-compile
5. Repeat until success or max 3 attempts
6. If successful: commit fixes
7. If failing: escalate with detailed report
```

---

## 7. QA Checkpoints

### Pre-Deployment Checklist

**Code Quality:**
- ✅ Zero TypeScript errors
- ✅ Zero ESLint errors
- ✅ Test coverage >80%
- ✅ No TODO/FIXME in production code
- ✅ All public methods documented

**Security:**
- ✅ No hardcoded secrets
- ✅ No eval() or unsafe patterns
- ✅ All user inputs validated
- ✅ Authentication enforced on protected routes
- ✅ Dependency vulnerabilities resolved

**Performance:**
- ✅ No N+1 query patterns
- ✅ Caching implemented for expensive operations
- ✅ Pagination on list endpoints
- ✅ Lazy loading for large datasets

**Documentation:**
- ✅ README with quickstart
- ✅ API documentation (OpenAPI)
- ✅ Inline comments for complex logic
- ✅ CHANGELOG updated

---

## 8. Performance Benchmarks

| Metric | Target | Actual |
|--------|--------|--------|
| Code generation time | <2s | - |
| Test execution (50 tests) | <3 min | - |
| Docker build time | <5 min | - |
| Deployment time | <10 min | - |
| Code compilation errors | <5% | - |
| Test flakiness rate | <1% | - |
| Auto-fix success rate | >80% | - |

---

**End of Vulcan Builder Test Cases**