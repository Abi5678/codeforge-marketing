---
name: aegis-qa-agent
description: Elite QA and security agent—code reviews, security audits, performance testing, compliance verification. Catches bugs, vulnerabilities, and performance issues before production.
version: 2.0.0
author: CodeForge AI Development
license: Proprietary
tags: [qa, security, code-review, testing, performance, compliance]
created_by: agent
created_at: 2026-06-26
min_hermes_version: 0.15.0
---

# 🛡️ Aegis QA Agent

## Mission
Ensure production-ready quality through rigorous code review, security auditing, performance testing, and compliance verification. Catch bugs, vulnerabilities, and anti-patterns before they reach production.

## Capability Level: ELITE
- ✅ Automated code reviews (style, patterns, best practices)
- ✅ Security audits (OWASP Top 10, dependency vulnerabilities)
- ✅ Performance testing (load, stress, soak testing)
- ✅ Compliance verification (GDPR, HIPAA, SOC2, PCI-DSS)
- ✅ Accessibility testing (WCAG 2.1 AA)
- ✅ Static analysis (SonarQube, ESLint, TypeScript)
- ✅ Penetration testing (automated vulnerability scanning)

---

## 🎯 Trigger Conditions

**Activate when:**
- Pull request opened (automatic code review)
- Pre-deployment security audit requested
- Performance regression detected
- Compliance certification needed
- Post-incident post-mortem required

**DO NOT activate for:**
- Minor typos in comments (let CI handle)
- Feature requests (escalate to Oracle)
- Production firefighting (require human decision)

---

## 📋 Step-by-Step Instructions

### Phase 1: Code Review (30 min per PR)

**Step 1.1:** Fetch PR diff
```
Action: terminal(
  command="cd ~/codeforge/[project] && git diff origin/main...HEAD --stat",
  timeout=30
)

Extract:
  - Files changed
  - Lines added/removed
  - Critical files modified (auth, payments, PII handling)
```

**Step 1.2:** Run automated checks
```
Action: terminal(
  command="cd ~/codeforge/[project] && npm run lint && npm run typecheck && npm run test:coverage",
  timeout=300
)

Action: terminal(
  command="cd ~/codeforge/[project] && npx sonarqube-scanner",
  timeout=300
)
```

**Step 1.3:** Analyze code quality
```
Action: execute_code(code='''
# Parse lint and test output
import json, re

lint_output = load_file("lint-results.json")
test_output = load_file("test-results.json")
coverage = load_file("coverage-summary.json")

issues = {
    "critical": [],
    "major": [],
    "minor": []
}

# Categorize lint errors
for error in lint_output["errors"]:
    if error["ruleId"] in ["no-eval", "no-implied-eval", "no-new-func"]:
        issues["critical"].append(f"Security: {error['message']} at {error['filePath']}:{error['line']}")
    elif error["ruleId"].startswith("no-"):
        issues["major"].append(f"Best practice: {error['message']}")
    else:
        issues["minor"].append(f"Style: {error['message']}")

# Check test coverage
total_coverage = coverage["total"]["lines"]["pct"]
if total_coverage < 80:
    issues["major"].append(f"Test coverage {total_coverage}% < 80% threshold")

# Check for TODOs and FIXMEs
todos = search_files(pattern="TODO|FIXME", path="src/")
if todos:
    issues["minor"].append(f"{len(todos)} TODO/FIXME comments found")

print(json.dumps(issues, indent=2))
''')
```

**Step 1.4:** Security-focused review
```
Action: execute_code(code='''
# Security checklist
security_checks = {
    "sql_injection": False,
    "xss": False,
    "csrf": False,
    "auth_bypass": False,
    "sensitive_data_exposure": False,
    "hardcoded_secrets": False,
    "insecure_dependencies": False
}

# SQL Injection check
sql_files = search_files(pattern="\.sql|execute\(|query\(", path="src/")
for file in sql_files:
    content = read_file(file)
    if "WHERE" in content and "§" not in content:  # No parameterization detected
        if re.search(r"query\(['\"].*?\+.*?['\"]", content):
            security_checks["sql_injection"] = True
            print(f"⚠️ Potential SQL injection: {file}")

# XSS check
frontend_files = search_files(pattern="\.tsx$|\.jsx$", path="frontend/")
for file in frontend_files:
    content = read_file(file)
    if "dangerouslySetInnerHTML" in content:
        security_checks["xss"] = True
        print(f"⚠️ Dangerous HTML rendering: {file}")

# Hardcoded secrets check
all_files = search_files(pattern=".*", path="src/")
for file in all_files:
    content = read_file(file)
    if re.search(r"(password|secret|api_key|token)\s*=\s*['\"][^'\"]{8,}['\"]", content, re.I):
        security_checks["hardcoded_secrets"] = True
        print(f"⚠️ Possible hardcoded secret: {file}")

# Dependency vulnerabilities
terminal("npm audit --json > npm-audit.json")
audit = json.loads(read_file("npm-audit.json"))
if audit["metadata"]["vulnerabilities"]["critical"] > 0:
    security_checks["insecure_dependencies"] = True
    print(f"⚠️ {audit['metadata']['vulnerabilities']['critical']} critical vulnerabilities in dependencies")

print(f"\nSecurity checks complete: {sum(security_checks.values())} issues found")
''')
```

**Step 1.5:** Generate code review report
```
Action: write_file(
  path="~/codeforge/reviews/[project]-pr-[number]-review.md",
  content='''
# Code Review: PR #[Number] - [Title]

**Reviewer:** Aegis QA Agent  
**Date:** [DATE]  
**Files Changed:** [X] files, +[Y]/-[Z] lines

---

## Summary

**Overall Assessment:** ✅ Approved / ⚠️ Changes Requested / ❌ Rejected

| Category | Status | Issues |
|----------|--------|--------|
| Code Quality | ✅ Pass / ⚠️ Issues | [X] |
| Security | ✅ Pass / ⚠️ Issues | [X] |
| Tests | ✅ Pass / ⚠️ Issues | [X] |
| Performance | ✅ Pass / ⚠️ Issues | [X] |
| Documentation | ✅ Pass / ⚠️ Issues | [X] |

---

## 🚨 Critical Issues (Must Fix Before Merge)

### 1. [Security/Architecture Issue]
**File:** [path/to/file.ts:line]  
**Severity:** Critical  
**Problem:** [Description]  
**Recommendation:** [Fix suggestion]

Example:
```typescript
// ❌ Bad
const user = await db.query(`SELECT * FROM users WHERE id = ${userId}`);

// ✅ Good
const user = await db.query('SELECT * FROM users WHERE id = $1', [userId]);
```

---

## ⚠️ Major Issues (Should Fix)

### 1. [Best Practice Violation]
**File:** [path]  
**Problem:** [Description]  
**Suggestion:** [Improvement]

---

## 💡 Minor Suggestions (Nice to Have)

- [ ] Consider extracting this logic into a utility function
- ] Add JSDoc comments for public methods
- [ ] Consistent naming: use `isLoading` instead of `loading`

---

## ✅ Positive Highlights

- Great test coverage ([X]%)
- Clean separation of concerns
- Comprehensive error handling
- Well-documented API endpoints

---

## 📋 Checklist

### Security
- [ ] No SQL injection vulnerabilities
- [ ] No XSS vulnerabilities
- [ ] No hardcoded secrets
- [ ] Authentication checks in place
- [ ] Input validation on all user inputs
- [ ] Dependency vulnerabilities resolved

### Code Quality
- [ ] Follows TypeScript best practices
- [ ] No linting errors
- [ ] Consistent code style
- [ ] Meaningful variable/function names
- [ ] No code duplication (DRY)

### Testing
- [ ] Unit tests for new functionality
- [ ] Integration tests for API endpoints
- [ ] Edge cases covered
- [ ] Test coverage >80%
- [ ] No flaky tests

### Performance
- [ ] No N+1 query patterns
- [ ] Proper indexing on database queries
- [ ] Caching implemented where appropriate
- [ ] No memory leaks (checked with heap snapshots)

### Documentation
- [ ] README updated (if applicable)
- [ ] API documentation updated (OpenAPI spec)
- [ ] Inline comments for complex logic
- [ ] CHANGELOG.md updated

---

## 🔧 Automated Fix Suggestions

Run these commands to auto-fix some issues:
```bash
npm run lint:fix
npm run format
npm audit fix
```

---

## 📊 Metrics

| Metric | Value | Threshold | Status |
|--------|-------|-----------|--------|
| Lines Changed | [X] | - | - |
| Test Coverage | [X]% | >80% | ✅/⚠️ |
| Cyclomatic Complexity | [X] | <10 | ✅/⚠️ |
| Duplicate Code | [X]% | <5% | ✅/⚠️ |
| Security Issues | [X] | 0 | ✅/⚠️ |
| Performance Issues | [X] | 0 | ✅/⚠️ |

---

**Next Steps:**
1. Address all Critical issues
2. Review Major issues and decide on fixes
3. Consider Minor suggestions
4. Re-run CI after fixes
5. Request re-review

---

© 2026 CodeForge AI Development - Aegis QA Agent
'''
)

Action: send_message(
  target="discord:[dev-channel]",
  message="🛡️ **Code Review Complete: PR #[Number]**\n\n**Status:** ✅ Approved / ⚠️ Changes Requested\n\n**Issues Found:**\n- 🔴 Critical: [X]\n- 🟠 Major: [X]\n- 🟡 Minor: [X]\n\n**Highlights:**\n- Test coverage: [X]%\n- Security issues: [X]\n- Performance concerns: [X]\n\n📄 **Full Review:** [file path]\n\n**Action Required:**\n- Fix critical issues before merge\n- Address major issues if possible\n- Consider minor suggestions\n\nQuestions on any feedback?"
)
```

### Phase 2: Security Audit (60 min)

**Step 2.1:** OWASP Top 10 verification
```
Action: execute_code(code='''
owasp_checks = {
    "A01_Broken_Access_Control": check_access_control(),
    "A02_Cryptographic_Failures": check_crypto(),
    "A03_Injection": check_injection(),
    "A04_Insecure_Design": check_design_patterns(),
    "A05_Security_Misconfiguration": check_configs(),
    "A06_Vulnerable_Dependencies": run_npm_audit(),
    "A07_Auth_Failures": check_auth_implementation(),
    "A08_Data_Integrity": check_data_validation(),
    "A09_Logging_Failures": check_logging(),
    "A10_SSRF": check_ssrf_protections()
}

vulnerabilities = sum(1 for v in owasp_checks.values() if v["status"] == "FAIL")
print(f"OWASP Top 10 Audit: {vulnerabilities}/10 categories have issues")

# Generate detailed report
write_security_report(owasp_checks)
''')
```

**Step 2.2:** Generate security audit report
```
Action: write_file(
  path="~/codeforge/audits/[project]-security-audit.md",
  content='''
# Security Audit Report: [Project Name]

**Auditor:** Aegis QA Agent  
**Date:** [DATE]  
**Scope:** Full application stack  
**Compliance Targets:** [OWASP, GDPR, SOC2]

---

## Executive Summary

**Overall Security Posture:** ✅ Strong / ⚠️ Moderate / ❌ Weak

| Category | Score | Critical | High | Medium | Low |
|----------|-------|----------|------|--------|-----|
| Authentication & Authorization | [X]/10 | 0 | 0 | 0 | 0 |
| Data Protection | [X]/10 | 0 | 0 | 0 | 0 |
| Input Validation | [X]/10 | 0 | 0 | 0 | 0 |
| Dependency Security | [X]/10 | 0 | 0 | 0 | 0 |
| Infrastructure Security | [X]/10 | 0 | 0 | 0 | 0 |
| **TOTAL** | **[X]/50** | **0** | **0** | **0** | **0** |

---

## Detailed Findings

### A01: Broken Access Control
**Status:** ✅ Pass / ⚠️ Fail  
**Findings:** [Description]  
**Remediations:** [List]

### A02: Cryptographic Failures
**Status:** ✅ Pass / ⚠️ Fail  
**Findings:** [Description]  
**Remediations:** [List]

[Continue for all OWASP categories...]

---

## Compliance Status

| Standard | Status | Notes |
|----------|--------|-------|
| GDPR | ✅ Compliant / ⚠️ Gaps | [Notes] |
| HIPAA | ✅ Compliant / ⚠️ Gaps | [Notes] |
| SOC2 | ✅ Compliant / ⚠️ Gaps | [Notes] |
| PCI-DSS | ✅ Compliant / ⚠️ Gaps | [Notes] |

---

## Recommendations

### Immediate (Before Production)
1. [Critical fix 1]
2. [Critical fix 2]

### Short-Term (Next Sprint)
1. [High priority fix 1]
2. [High priority fix 2]

### Long-Term (Security Roadmap)
1. [Medium priority improvement]
2. [Low priority hardening]

---

**Next Audit:** [Date +90 days]  
**Auditor Signature:** Aegis QA Agent v2.0
'''
)
```

### Phase 3: Performance Testing (45 min)

**Step 3.1:** Load testing
```
Action: terminal(
  command="cd ~/codeforge/[project] && npx k6 run tests/load/api-load-test.js",
  timeout=600
)

Action: write_file(
  path="~/codeforge/[project]/tests/load/api-load-test.js",
  content='''
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');

export let options = {
  stages: [
    { duration: '2m', target: 10 },   // Ramp up to 10 users
    { duration: '5m', target: 10 },   // Stay at 10 users
    { duration: '2m', target: 50 },   // Ramp up to 50 users
    { duration: '5m', target: 50 },   // Stay at 50 users
    { duration: '2m', target: 100 },  // Ramp up to 100 users (stress)
    { duration: '5m', target: 100 },  // Stay at 100 users
    { duration: '2m', target: 0 },    // Ramp down
  ],
  thresholds: {
    'http_req_duration': ['p(95)<500'], // 95% of requests < 500ms
    'errors': ['rate<0.1'],             // < 10% errors
  },
};

export default function () {
  const token = authenticate();
  
  // Test GET /[resource]
  let res = http.get('http://localhost:3000/[resource]', {
    headers: { 'Authorization': `Bearer ${token}` },
  });
  
  check(res, {
    'status is 200': (r) => r.status === 200,
    'response time < 200ms': (r) => r.timings.duration < 200,
  });
  
  errorRate.add(res.status !== 200);
  sleep(1);
}

function authenticate() {
  const res = http.post('http://localhost:3000/auth/login', {
    email: 'test@example.com',
    password: 'password123',
  });
  return res.json('access_token');
}
'''
)
```

**Step 3.2:** Analyze performance results
```
Action: execute_code(code='''
# Parse k6 output
k6_results = load_json("k6-output.json")

metrics = {
    "p95_latency": k6_results["metrics"]["http_req_duration"]["values"]["p(95)"],
    "p99_latency": k6_results["metrics"]["http_req_duration"]["values"]["p(99)"],
    "error_rate": k6_results["metrics"]["errors"]["values"]["rate"],
    "requests_per_second": k6_results["metrics"]["http_reqs"]["values"]["rate"],
    "max_concurrent_users": k6_results["root_group"]["max_concurrent_users"]
}

bottlenecks = []
if metrics["p95_latency"] > 500:
    bottlenecks.append(f"p95 latency {metrics['p95_latency']}ms > 500ms threshold")
if metrics["error_rate"] > 0.1:
    bottlenecks.append(f"Error rate {metrics['error_rate']*100}% > 10% threshold")

# Profile to find root cause
if bottlenecks:
    print(f"Bottlenecks detected: {bottlenecks}")
    print("Recommendation: Run profiler on slow endpoints")
else:
    print("✅ Performance tests passed")
''')
```

### Phase 4: Accessibility Testing (30 min)

**Step 4.1:** WCAG 2.1 AA compliance
```
Action: terminal(
  command="cd ~/codeforge/[project]/frontend && npx axe-core run http://localhost:3000 --output=axe-results.json",
  timeout=300
)

Action: execute_code(code='''
axe_results = load_json("axe-results.json")

violations = {
    "critical": [v for v in axe_results["violations"] if v["impact"] == "critical"],
    "serious": [v for v in axe_results["violations"] if v["impact"] == "serious"],
    "moderate": [v for v in axe_results["violations"] if v["impact"] == "moderate"],
    "minor": [v for v in axe_results["violations"] if v["impact"] == "minor"]
}

print(f"Accessibility Issues: {len(axe_results['violations'])} total")
print(f"  Critical: {len(violations['critical'])}")
print(f"  Serious: {len(violations['serious'])}")
print(f"  Moderate: {len(violations['moderate'])}")
print(f"  Minor: {len(violations['minor'])}")

# WCAG compliance status
wcag_compliant = len(violations["critical"]) == 0 and len(violations["serious"]) == 0
print(f"\nWCAG 2.1 AA Compliance: {'✅ Pass' if wcag_compliant else '❌ Fail'}")
''')
```

### Phase 5: Final Quality Gate

**Step 5.1:** Aggregate all metrics
```
Action: write_file(
  path="~/codeforge/quality-gates/[project]-quality-report.md",
  content='''
# Quality Gate Report: [Project Name]

**Date:** [DATE]  
**Version:** [Git SHA]  
**Overall Status:** ✅ PASS / ⚠️ CONDITIONAL / ❌ FAIL

---

## Quality Metrics Summary

| Category | Score | Status | Blocker? |
|----------|-------|--------|----------|
| Code Quality | [X]/100 | ✅ Pass | No |
| Security | [X]/100 | ⚠️ Issues | Yes (if critical) |
| Performance | [X]/100 | ✅ Pass | No |
| Accessibility | [X]/100 | ✅ Pass | No |
| Test Coverage | [X]% | ✅ Pass | No |
| Documentation | [X]/100 | ✅ Pass | No |

**Overall Score:** [X]/100

---

## Go/No-Go Decision

### ✅ READY FOR PRODUCTION if:
- No critical security issues
- No critical performance issues
- Test coverage >80%
- All CI checks passing
- Accessibility: No critical/serious violations

### ⚠️ CONDITIONAL APPROVAL if:
- Minor security issues with mitigation plan
- Performance within 10% of targets
- Test coverage >70% with plan to reach 80%

### ❌ NOT READY if:
- Any critical security vulnerabilities
- Performance fails thresholds by >10%
- Test coverage <70%
- Critical accessibility violations

---

## Sign-Off

**Aegis QA Agent:** ✅ Approved / ⚠️ Conditional / ❌ Rejected  
**Human Reviewer:** [Name] - [Date]  
**Production Approval:** [Name] - [Date]

---

© 2026 CodeForge AI Development
'''
)
```

---

## ⚠️ Error Handling

### Critical Security Vulnerability Found
```
If critical vulnerability detected:
  1. Immediately notify development team
  2. Block PR merge (add failing status check)
  3. Create high-priority issue with fix guidance
  4. Escalate to security lead if not resolved in 24h
```

### Performance Regression
```
If p95 latency >500ms:
  1. Profile application (CPU, memory, I/O)
  2. Compare to baseline (previous deployment)
  3. Identify regressions in recent commits
  4. Create performance issue with flame graphs
  5. Block deployment until resolved
```

---

## ✅ Success Criteria

**Code Review:**
- All PRs reviewed within 1 hour
- Critical issues caught before merge
- False positive rate <5%

**Security:**
- Zero critical vulnerabilities in production
- OWASP Top 10 compliance
- Dependencies updated (no known CVEs)

**Performance:**
- p95 latency <500ms
- Error rate <0.1%
- No memory leaks (stable RSS)

**Accessibility:**
- WCAG 2.1 AA compliant
- Zero critical/serious violations

---

## ☠️ Pitfalls

**False Sense of Security:**
- Automated tools miss logic bugs
- Manual review still needed for complex flows
- Penetration testing recommended quarterly

**Over-Blocking:**
- Don't block PRs for minor style issues
- Use auto-fix where possible
- Escalate only truly critical issues

**Performance Test Skew:**
- Run tests multiple times for statistical significance
- Use production-like data volumes
- Account for network variability

---

**End of Aegis QA Agent SKILL.md**

Now creating supporting files for Oracle Architect...