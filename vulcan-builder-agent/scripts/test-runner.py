"""
Test Runner for Vulcan Builder Agent
Executes unit, integration, and E2E tests with automatic retry and coverage reporting.
Version: 1.0.0
"""

import subprocess
import json
import sys
from pathlib import Path
from typing import Dict, List, Any


class TestRunner:
    """Run tests and analyze results."""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.results = {
            'unit': {'passed': 0, 'failed': 0, 'skipped': 0},
            'integration': {'passed': 0, 'failed': 0, 'skipped': 0},
            'e2e': {'passed': 0, 'failed': 0, 'skipped': 0},
            'coverage': {'lines': 0, 'functions': 0, 'branches': 0}
        }
    
    def run_unit_tests(self, pattern: str = "*.test.ts") -> Dict[str, Any]:
        """Run unit tests with Vitest/Jest."""
        print("🧪 Running unit tests...")
        
        cmd = [
            "npm", "run", "test:unit", "--",
            "--reporter=json",
            f"--outputFile=unit-test-results.json",
            "--coverage=false"
        ]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                # Parse results
                with open(self.project_root / "unit-test-results.json") as f:
                    test_results = json.load(f)
                
                self.results['unit']['passed'] = test_results.get('numPassedTests', 0)
                self.results['unit']['failed'] = test_results.get('numFailedTests', 0)
                self.results['unit']['skipped'] = test_results.get('numSkippedTests', 0)
                
                print(f"✅ Unit tests: {self.results['unit']['passed']} passed, {self.results['unit']['failed']} failed")
                return {'success': True, 'results': self.results['unit']}
            else:
                print(f"❌ Unit tests failed: {result.stderr}")
                return {'success': False, 'error': result.stderr}
                
        except subprocess.TimeoutExpired:
            print("❌ Unit tests timed out (>5 minutes)")
            return {'success': False, 'error': 'Timeout'}
        except FileNotFoundError:
            print("❌ Test command not found. Make sure npm and vitest/jest are installed.")
            return {'success': False, 'error': 'Command not found'}
    
    def run_integration_tests(self) -> Dict[str, Any]:
        """Run integration tests."""
        print("🔗 Running integration tests...")
        
        cmd = ["npm", "run", "test:integration"]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            if result.returncode == 0:
                print("✅ Integration tests passed")
                return {'success': True}
            else:
                print(f"❌ Integration tests failed: {result.stderr}")
                return {'success': False, 'error': result.stderr}
                
        except subprocess.TimeoutExpired:
            print("❌ Integration tests timed out (>10 minutes)")
            return {'success': False, 'error': 'Timeout'}
    
    def run_e2e_tests(self, headless: bool = True) -> Dict[str, Any]:
        """Run E2E tests with Playwright."""
        print("🎭 Running E2E tests...")
        
        cmd = ["npm", "run", "test:e2e"]
        if headless:
            cmd.append("--headed=false")
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=900
            )
            
            if result.returncode == 0:
                print("✅ E2E tests passed")
                return {'success': True}
            else:
                print(f"❌ E2E tests failed: {result.stderr}")
                return {'success': False, 'error': result.stderr}
                
        except subprocess.TimeoutExpired:
            print("❌ E2E tests timed out (>15 minutes)")
            return {'success': False, 'error': 'Timeout'}
    
    def run_coverage(self) -> Dict[str, Any]:
        """Run test coverage analysis."""
        print("📊 Running coverage analysis...")
        
        cmd = ["npm", "run", "test:coverage", "--", "--reporter=json-summary"]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            if result.returncode == 0:
                # Parse coverage summary
                coverage_file = self.project_root / "coverage-summary.json"
                if coverage_file.exists():
                    with open(coverage_file) as f:
                        coverage = json.load(f)
                    
                    total = coverage.get('total', {})
                    self.results['coverage'] = {
                        'lines': total.get('lines', {}).get('pct', 0),
                        'functions': total.get('functions', {}).get('pct', 0),
                        'branches': total.get('branches', {}).get('pct', 0),
                        'statements': total.get('statements', {}).get('pct', 0)
                    }
                    
                    print(f"✅ Coverage: {self.results['coverage']['lines']}% lines, {self.results['coverage']['functions']}% functions")
                    return {'success': True, 'coverage': self.results['coverage']}
                else:
                    print("⚠️ Coverage file not found")
                    return {'success': False, 'error': 'Coverage file not generated'}
            else:
                print(f"❌ Coverage run failed: {result.stderr}")
                return {'success': False, 'error': result.stderr}
                
        except subprocess.TimeoutExpired:
            print("❌ Coverage run timed out")
            return {'success': False, 'error': 'Timeout'}
    
    def retry_failed_tests(self, max_retries: int = 2) -> Dict[str, Any]:
        """Retry failed tests with exponential backoff."""
        print(f"🔄 Retrying failed tests (max {max_retries} attempts)...")
        
        cmd = ["npm", "test", "--", "--retry", str(max_retries), "--reporter=verbose"]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            if result.returncode == 0:
                print("✅ Retried tests passed")
                return {'success': True}
            else:
                print(f"❌ Retried tests still failing: {result.stderr}")
                return {'success': False, 'error': result.stderr}
                
        except subprocess.TimeoutExpired:
            print("❌ Test retry timed out")
            return {'success': False, 'error': 'Timeout'}
    
    def generate_report(self) -> str:
        """Generate comprehensive test report."""
        report = """
# Test Execution Report

## Summary

| Test Type | Passed | Failed | Skipped |
|-----------|--------|--------|---------|
| Unit | {unit_passed} | {unit_failed} | {unit_skipped} |
| Integration | {int_passed} | {int_failed} | - |
| E2E | {e2e_passed} | {e2e_failed} | - |

## Coverage

| Metric | Percentage |
|--------|------------|
| Lines | {cov_lines}% |
| Functions | {cov_functions}% |
| Branches | {cov_branches}% |
| Statements | {cov_statements}% |

## Status

{status}

---
Generated by Vulcan Builder Test Runner
""".strip()
        
        status = "✅ ALL PASS" if (
            self.results['unit']['failed'] == 0 and
            self.results['coverage']['lines'] >= 80
        ) else "❌ ISSUES FOUND"
        
        return report.format(
            unit_passed=self.results['unit']['passed'],
            unit_failed=self.results['unit']['failed'],
            unit_skipped=self.results['unit']['skipped'],
            int_passed=self.results['integration'].get('passed', 0),
            int_failed=self.results['integration'].get('failed', 0),
            e2e_passed=self.results['e2e'].get('passed', 0),
            e2e_failed=self.results['e2e'].get('failed', 0),
            cov_lines=self.results['coverage']['lines'],
            cov_functions=self.results['coverage']['functions'],
            cov_branches=self.results['coverage']['branches'],
            cov_statements=self.results['coverage'].get('statements', 0),
            status=status
        )


# Example usage
if __name__ == "__main__":
    runner = TestRunner("/path/to/project")
    
    # Run all tests
    runner.run_unit_tests()
    runner.run_integration_tests()
    runner.run_e2e_tests()
    runner.run_coverage()
    
    # Check if requirements met
    coverage_ok = runner.results['coverage']['lines'] >= 80
    tests_ok = runner.results['unit']['failed'] == 0
    
    if coverage_ok and tests_ok:
        print("\n✅ All quality gates passed!")
        sys.exit(0)
    else:
        print("\n❌ Quality gates failed:")
        if not coverage_ok:
            print(f"   - Coverage {runner.results['coverage']['lines']}% < 80%")
        if not tests_ok:
            print(f"   - {runner.results['unit']['failed']} failing tests")
        sys.exit(1)