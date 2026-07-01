"""
Performance Profiler for Aegis QA Agent
Analyzes load test results, identifies bottlenecks, and provides optimization recommendations.
Version: 1.0.0
"""

import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Any


class PerformanceProfiler:
    """Analyze performance and identify bottlenecks."""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.metrics = {
            'latency': {'p50': 0, 'p90': 0, 'p95': 0, 'p99': 0},
            'throughput': {'requests_per_sec': 0},
            'errors': {'rate': 0, 'total': 0},
            'resources': {'cpu': 0, 'memory': 0}
        }
        self.bottlenecks = []
        self.recommendations = []
    
    def analyze_k6_results(self, k6_output_path: str) -> Dict[str, Any]:
        """Analyze k6 load test results."""
        print("📊 Analyzing k6 load test results...")
        
        try:
            with open(k6_output_path, 'r') as f:
                k6_data = json.load(f)
            
            # Extract latency metrics
            if 'metrics' in k6_data:
                http_req_duration = k6_data['metrics'].get('http_req_duration', {})
                values = http_req_duration.get('values', {})
                
                self.metrics['latency'] = {
                    'p50': values.get('p(50)', 0),
                    'p90': values.get('p(90)', 0),
                    'p95': values.get('p(95)', 0),
                    'p99': values.get('p(99)', 0)
                }
                
                # Extract throughput
                http_reqs = k6_data['metrics'].get('http_reqs', {})
                self.metrics['throughput']['requests_per_sec'] = http_reqs.get('rate', 0)
                
                # Extract error rate
                if 'errors' in k6_data['metrics']:
                    errors = k6_data['metrics']['errors']
                    self.metrics['errors']['rate'] = errors.get('values', {}).get('rate', 0)
            
            print(f"   p95 latency: {self.metrics['latency']['p95']}ms")
            print(f"   Throughput: {self.metrics['throughput']['requests_per_sec']} req/s")
            print(f"   Error rate: {self.metrics['errors']['rate']*100:.2f}%")
            
            return self.metrics
            
        except FileNotFoundError:
            print(f"   ❌ k6 output file not found: {k6_output_path}")
            return {'error': 'File not found'}
        except json.JSONDecodeError:
            print(f"   ❌ Invalid JSON in k6 output")
            return {'error': 'Invalid JSON'}
    
    def identify_bottlenecks(self) -> List[Dict[str, Any]]:
        """Identify performance bottlenecks."""
        print("🔍 Identifying bottlenecks...")
        
        bottlenecks = []
        
        # Check latency thresholds
        if self.metrics['latency']['p95'] > 500:
            bottlenecks.append({
                'type': 'High Latency',
                'severity': 'high',
                'metric': f"p95 = {self.metrics['latency']['p95']}ms",
                'threshold': '500ms',
                'message': 'p95 latency exceeds 500ms threshold',
                'possible_causes': [
                    'Slow database queries',
                    'Missing indexes',
                    'N+1 query patterns',
                    'Insufficient caching',
                    'Network latency'
                ],
                'recommendations': [
                    'Profile database queries with pg_stat_statements',
                    'Add indexes on frequently queried columns',
                    'Implement Redis caching for expensive operations',
                    'Use connection pooling',
                    'Consider CDN for static assets'
                ]
            })
        
        if self.metrics['latency']['p99'] > 1000:
            bottlenecks.append({
                'type': 'Tail Latency',
                'severity': 'medium',
                'metric': f"p99 = {self.metrics['latency']['p99']}ms",
                'threshold': '1000ms',
                'message': 'p99 latency exceeds 1 second',
                'possible_causes': [
                    'Garbage collection pauses',
                    'Resource contention',
                    'Blocking operations',
                    'External API calls'
                ],
                'recommendations': [
                    'Profile application for blocking operations',
                    'Use async/await for I/O operations',
                    'Implement circuit breakers for external APIs',
                    'Tune GC settings'
                ]
            })
        
        # Check error rate
        if self.metrics['errors']['rate'] > 0.01:  # >1% errors
            bottlenecks.append({
                'type': 'High Error Rate',
                'severity': 'critical' if self.metrics['errors']['rate'] > 0.05 else 'high',
                'metric': f"Error rate = {self.metrics['errors']['rate']*100:.2f}%",
                'threshold': '1%',
                'message': 'Error rate exceeds acceptable threshold',
                'possible_causes': [
                    'Insufficient server capacity',
                    'Database connection pool exhaustion',
                    'Memory leaks',
                    'Unhandled exceptions'
                ],
                'recommendations': [
                    'Check server CPU/memory utilization',
                    'Increase database connection pool size',
                    'Review error logs for patterns',
                    'Implement proper error handling'
                ]
            })
        
        # Check throughput vs. latency correlation
        if self.metrics['throughput']['requests_per_sec'] < 100 and self.metrics['latency']['p95'] > 200:
            bottlenecks.append({
                'type': 'Low Throughput',
                'severity': 'medium',
                'metric': f"Throughput = {self.metrics['throughput']['requests_per_sec']} req/s",
                'threshold': '100 req/s',
                'message': 'Low throughput with moderate latency',
                'possible_causes': [
                    'Single-threaded bottleneck',
                    'Synchronous processing',
                    'Inefficient algorithms',
                    'Resource locks'
                ],
                'recommendations': [
                    'Profile CPU usage to identify hot paths',
                    'Parallelize independent operations',
                    'Use worker threads for CPU-intensive tasks',
                    'Optimize critical code paths'
                ]
            })
        
        self.bottlenecks = bottlenecks
        print(f"   Identified {len(bottlenecks)} bottlenecks")
        return bottlenecks
    
    def detect_n_plus_one(self) -> List[Dict[str, Any]]:
        """Detect N+1 query patterns in code."""
        print("🔍 Scanning for N+1 query patterns...")
        issues = []
        
        for file in self.project_root.rglob('*.ts'):
            content = file.read_text()
            lines = content.split('\n')
            
            # Look for loops with database calls
            in_loop = False
            loop_start = 0
            
            for i, line in enumerate(lines, 1):
                if re.search(r'\.forEach\(|\.map\(|\.for\(|for\s*\(', line):
                    in_loop = True
                    loop_start = i
                
                if in_loop:
                    if re.search(r'\.findBy|\.findOne|\.getById|\.query\(', line):
                        issues.append({
                            'file': str(file),
                            'line': i,
                            'severity': 'high',
                            'type': 'N+1 Query',
                            'message': 'Database query inside loop - potential N+1 problem',
                            'code': line.strip(),
                            'remediation': 'Use eager loading or batch queries: findAll({ where: { id: { in: ids } } })'
                        })
                        in_loop = False
                    
                    # Exit loop after 10 lines
                    if i - loop_start > 10:
                        in_loop = False
        
        print(f"   Found {len(issues)} potential N+1 queries")
        return issues
    
    def analyze_database_performance(self) -> Dict[str, Any]:
        """Analyze database query performance."""
        print("🔍 Analyzing database performance...")
        
        # Run pg_stat_statements query (if PostgreSQL)
        try:
            query = """
            SELECT 
                query,
                calls,
                total_exec_time,
                mean_exec_time,
                rows
            FROM pg_stat_statements
            ORDER BY mean_exec_time DESC
            LIMIT 10;
            """
            
            # This would require actual DB connection
            # For now, return recommendation to run this query
            return {
                'status': 'manual',
                'recommendation': 'Run pg_stat_statements analysis to identify slow queries',
                'query': query
            }
        except Exception as e:
            return {'error': str(e)}
    
    def generate_report(self) -> str:
        """Generate performance analysis report."""
        report = """
# Performance Analysis Report

## Metrics Summary

| Metric | Value | Threshold | Status |
|--------|-------|-----------|--------|
| p50 Latency | {p50}ms | <200ms | {p50_status} |
| p90 Latency | {p90}ms | <400ms | {p90_status} |
| p95 Latency | {p95}ms | <500ms | {p95_status} |
| p99 Latency | {p99}ms | <1000ms | {p99_status} |
| Throughput | {throughput} req/s | >100 req/s | {throughput_status} |
| Error Rate | {error_rate}% | <1% | {error_status} |

## Bottlenecks Identified

{bottlenecks}

## Recommendations

{recommendations}

## Next Steps

1. Address critical/high severity bottlenecks first
2. Re-run load tests after optimizations
3. Compare before/after metrics
4. Monitor production performance

---
Generated by Aegis QA Performance Profiler
""".strip()
        
        # Determine status icons
        def status(value, threshold):
            return "✅" if value < threshold else "❌"
        
        bottlenecks_text = ""
        if self.bottlenecks:
            for i, bn in enumerate(self.bottlenecks, 1):
                bottlenecks_text += f"""
### {i}. {bn['type']} ({bn['severity'].upper()})
**Metric:** {bn['metric']}  
**Threshold:** {bn['threshold']}  
**Possible Causes:**
"""
                for cause in bn['possible_causes'][:3]:
                    bottlenecks_text += f"- {cause}\n"
                
                bottlenecks_text += "**Recommendations:**\n"
                for rec in bn['recommendations'][:3]:
                    bottlenecks_text += f"- {rec}\n"
                bottlenecks_text += "\n"
        else:
            bottlenecks_text = "✅ No significant bottlenecks detected\n"
        
        recommendations_text = ""
        if self.bottlenecks:
            all_recs = set()
            for bn in self.bottlenecks:
                all_recs.update(bn['recommendations'])
            for rec in list(all_recs)[:5]:
                recommendations_text += f"- {rec}\n"
        else:
            recommendations_text = "Continue monitoring and optimization\n"
        
        return report.format(
            p50=self.metrics['latency']['p50'],
            p90=self.metrics['latency']['p90'],
            p95=self.metrics['latency']['p95'],
            p99=self.metrics['latency']['p99'],
            p50_status=status(self.metrics['latency']['p50'], 200),
            p90_status=status(self.metrics['latency']['p90'], 400),
            p95_status=status(self.metrics['latency']['p95'], 500),
            p99_status=status(self.metrics['latency']['p99'], 1000),
            throughput=self.metrics['throughput']['requests_per_sec'],
            throughput_status=status(self.metrics['throughput']['requests_per_sec'], 100),
            error_rate=f"{self.metrics['errors']['rate']*100:.2f}",
            error_status=status(self.metrics['errors']['rate'], 0.01),
            bottlenecks=bottlenecks_text,
            recommendations=recommendations_text
        )


# Example usage
if __name__ == "__main__":
    profiler = PerformanceProfiler("/path/to/project")
    
    # Analyze k6 results
    profiler.analyze_k6_results("/path/to/k6-output.json")
    
    # Identify bottlenecks
    bottlenecks = profiler.identify_bottlenecks()
    
    # Generate report
    report = profiler.generate_report()
    print(report)