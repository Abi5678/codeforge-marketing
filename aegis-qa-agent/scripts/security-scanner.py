"""
Security Scanner for Aegis QA Agent
Scans code for OWASP Top 10 vulnerabilities, dependency issues, and security anti-patterns.
Version: 1.0.0
"""

import re
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any


class SecurityScanner:
    """Scan codebase for security vulnerabilities."""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.vulnerabilities = []
        self.owasp_categories = {
            'A01_Broken_Access_Control': [],
            'A02_Cryptographic_Failures': [],
            'A03_Injection': [],
            'A04_Insecure_Design': [],
            'A05_Security_Misconfiguration': [],
            'A06_Vulnerable_Dependencies': [],
            'A07_Auth_Failures': [],
            'A08_Data_Integrity': [],
            'A09_Logging_Failures': [],
            'A10_SSRF': []
        }
    
    def scan_sql_injection(self) -> List[Dict[str, Any]]:
        """Detect potential SQL injection vulnerabilities."""
        print("🔍 Scanning for SQL injection...")
        issues = []
        
        # Find all TypeScript/Python/SQL files
        for ext in ['*.ts', '*.js', '*.py', '*.sql']:
            for file in self.project_root.rglob(ext):
                content = file.read_text()
                lines = content.split('\n')
                
                for i, line in enumerate(lines, 1):
                    # Raw SQL concatenation
                    if re.search(r'query\s*\(\s*[\'"`].*?\+', line, re.IGNORECASE):
                        issues.append({
                            'file': str(file),
                            'line': i,
                            'severity': 'critical',
                            'category': 'A03_Injection',
                            'type': 'SQL Injection',
                            'message': 'SQL query concatenation detected - use parameterized queries',
                            'code': line.strip(),
                            'remediation': 'Use parameterized queries: db.query("SELECT * FROM users WHERE id = $1", [userId])'
                        })
                    
                    # Template literals with variables (JS/TS)
                    if re.search(r'query\s*\(\s*`.*?\$\{', line, re.IGNORECASE):
                        issues.append({
                            'file': str(file),
                            'line': i,
                            'severity': 'critical',
                            'category': 'A03_Injection',
                            'type': 'SQL Injection',
                            'message': 'SQL query with template literal interpolation',
                            'code': line.strip(),
                            'remediation': 'Use parameterized queries instead of template literals'
                        })
        
        print(f"   Found {len(issues)} potential SQL injection issues")
        return issues
    
    def scan_xss(self) -> List[Dict[str, Any]]:
        """Detect potential XSS vulnerabilities."""
        print("🔍 Scanning for XSS vulnerabilities...")
        issues = []
        
        for file in self.project_root.rglob('**/*.tsx'):
            content = file.read_text()
            lines = content.split('\n')
            
            for i, line in enumerate(lines, 1):
                # dangerouslySetInnerHTML
                if 'dangerouslySetInnerHTML' in line:
                    issues.append({
                        'file': str(file),
                        'line': i,
                        'severity': 'high',
                        'category': 'A03_Injection',
                        'type': 'XSS',
                        'message': 'dangerouslySetInnerHTML detected - potential XSS vulnerability',
                        'code': line.strip(),
                        'remediation': 'Sanitize HTML with DOMPurify.sanitize() or avoid raw HTML rendering'
                    })
                
                # Unsafe innerHTML assignment
                if re.search(r'\.innerHTML\s*=', line):
                    issues.append({
                        'file': str(file),
                        'line': i,
                        'severity': 'high',
                        'category': 'A03_Injection',
                        'type': 'XSS',
                        'message': 'Direct innerHTML assignment - potential XSS',
                        'code': line.strip(),
                        'remediation': 'Use textContent or sanitize HTML before assignment'
                    })
                
                # eval() usage
                if re.search(r'\beval\s*\(', line):
                    issues.append({
                        'file': str(file),
                        'line': i,
                        'severity': 'critical',
                        'category': 'A03_Injection',
                        'type': 'Code Injection',
                        'message': 'eval() usage - severe security risk',
                        'code': line.strip(),
                        'remediation': 'Never use eval() - find alternative approach'
                    })
        
        print(f"   Found {len(issues)} potential XSS issues")
        return issues
    
    def scan_hardcoded_secrets(self) -> List[Dict[str, Any]]:
        """Detect hardcoded secrets, API keys, passwords."""
        print("🔍 Scanning for hardcoded secrets...")
        issues = []
        
        # Patterns for secrets
        secret_patterns = [
            r'(?:password|passwd|pwd)\s*[=:]\s*[\'"][^\'\"]{8,}[\'"]',
            r'(?:api[_-]?key|apikey)\s*[=:]\s*[\'"][^\'\"]{16,}[\'"]',
            r'(?:secret|token)\s*[=:]\s*[\'"][^\'\"]{16,}[\'"]',
            r'(?:private[_-]?key)\s*[=:]\s*[\'"][^\'\"]{20,}[\'"]',
            r'-----BEGIN (?:RSA |DSA |EC )?PRIVATE KEY-----',
            r'sk_live_[a-zA-Z0-9]{24,}',  # Stripe live key
            r'ghp_[a-zA-Z0-9]{36}',  # GitHub personal access token
        ]
        
        for file in self.project_root.rglob('*'):
            if file.suffix in ['.md', '.lock', '.min.js', '.map']:
                continue  # Skip non-source files
            
            try:
                content = file.read_text()
            except:
                continue
            
            for pattern in secret_patterns:
                matches = re.finditer(pattern, content, re.IGNORECASE)
                for match in matches:
                    # Get line number
                    line_num = content[:match.start()].count('\n') + 1
                    line_content = content.split('\n')[line_num - 1].strip()
                    
                    # Skip example/placeholder values
                    if any(skip in line_content.lower() for skip in ['example', 'placeholder', 'xxx', 'your_', '<', '>']):
                        continue
                    
                    issues.append({
                        'file': str(file),
                        'line': line_num,
                        'severity': 'critical',
                        'category': 'A05_Security_Misconfiguration',
                        'type': 'Hardcoded Secret',
                        'message': 'Potential hardcoded secret detected',
                        'code': line_content,
                        'remediation': 'Move secrets to environment variables or secure vault'
                    })
        
        print(f"   Found {len(issues)} potential hardcoded secrets")
        return issues
    
    def scan_auth_implementation(self) -> List[Dict[str, Any]]:
        """Check authentication implementation for common flaws."""
        print("🔍 Scanning authentication implementation...")
        issues = []
        
        # Find auth-related files. NOTE: pathlib does NOT expand brace patterns like
        # '*.{ts,js,py}', so we must iterate extensions explicitly or the scan silently
        # matches zero files.
        auth_files = []
        for ext in ('ts', 'js', 'py'):
            auth_files.extend(self.project_root.rglob(f'*auth*.{ext}'))
            auth_files.extend(self.project_root.rglob(f'*middleware*.{ext}'))
        
        for file in auth_files:
            content = file.read_text()
            
            # Check for weak password requirements
            if 'password' in content.lower():
                if not re.search(r'minlength.*[8-9]|\.[8-9]\}', content):
                    issues.append({
                        'file': str(file),
                        'severity': 'medium',
                        'category': 'A07_Auth_Failures',
                        'type': 'Weak Password Policy',
                        'message': 'No minimum password length requirement (should be >=8)',
                        'remediation': 'Enforce minimum password length of 8+ characters'
                    })
            
            # Check for missing rate limiting
            if 'login' in content.lower() or 'authenticate' in content.lower():
                if not re.search(r'rateLimit|rate-limit|throttle', content):
                    issues.append({
                        'file': str(file),
                        'severity': 'medium',
                        'category': 'A07_Auth_Failures',
                        'type': 'Missing Rate Limiting',
                        'message': 'No rate limiting on authentication endpoint',
                        'remediation': 'Implement rate limiting (e.g., 5 attempts per IP per minute)'
                    })
            
            # Check for JWT expiration
            if 'jwt' in content.lower() or 'token' in content.lower():
                if not re.search(r'expiresIn|exp|expires_in|expir', content):
                    issues.append({
                        'file': str(file),
                        'severity': 'high',
                        'category': 'A07_Auth_Failures',
                        'type': 'Missing Token Expiration',
                        'message': 'JWT tokens without expiration',
                        'remediation': 'Set JWT expiration (access: 15min, refresh: 7d)'
                    })
        
        print(f"   Found {len(issues)} auth implementation issues")
        return issues
    
    def check_dependency_vulnerabilities(self) -> List[Dict[str, Any]]:
        """Check for vulnerable npm/pip dependencies."""
        print("🔍 Checking dependencies for vulnerabilities...")
        issues = []
        
        # Run npm audit
        try:
            result = subprocess.run(
                ['npm', 'audit', '--json'],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                audit_data = json.loads(result.stdout)
                vulnerabilities = audit_data.get('vulnerabilities', {})
                
                for pkg, vulns in vulnerabilities.items():
                    if isinstance(vulns, dict):
                        severity = vulns.get('severity', 'unknown')
                        issues.append({
                            'file': 'package.json',
                            'severity': severity,
                            'category': 'A06_Vulnerable_Dependencies',
                            'type': 'Vulnerable Dependency',
                            'message': f'Package {pkg} has known vulnerabilities ({severity})',
                            'remediation': f'Run "npm audit fix" or update {pkg} to latest version'
                        })
        except Exception as e:
            print(f"   Warning: Could not run npm audit: {e}")
        
        print(f"   Found {len(issues)} vulnerable dependencies")
        return issues
    
    def generate_report(self) -> str:
        """Generate comprehensive security audit report."""
        report = """
# Security Audit Report

## Executive Summary

**Total Vulnerabilities:** {total}
- Critical: {critical}
- High: {high}
- Medium: {medium}
- Low: {low}

**Overall Risk Level:** {risk_level}

## OWASP Top 10 Breakdown

""".strip()
        
        # Count by severity
        critical = len([v for v in self.vulnerabilities if v['severity'] == 'critical'])
        high = len([v for v in self.vulnerabilities if v['severity'] == 'high'])
        medium = len([v for v in self.vulnerabilities if v['severity'] == 'medium'])
        low = len([v for v in self.vulnerabilities if v['severity'] == 'low'])
        total = len(self.vulnerabilities)
        
        # Determine risk level
        if critical > 0:
            risk_level = "🔴 CRITICAL - Do not deploy"
        elif high > 0:
            risk_level = "🟠 HIGH - Fix before production"
        elif medium > 5:
            risk_level = "🟡 MEDIUM - Address in next sprint"
        else:
            risk_level = "🟢 LOW - Acceptable for production"
        
        report = report.format(
            total=total,
            critical=critical,
            high=high,
            medium=medium,
            low=low,
            risk_level=risk_level
        )
        
        # Group by category
        by_category = {}
        for vuln in self.vulnerabilities:
            cat = vuln['category']
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(vuln)
        
        for category, vulns in by_category.items():
            report += f"\n## {category}\n\n"
            report += f"**Issues:** {len(vulns)}\n\n"
            
            for vuln in vulns[:5]:  # Show first 5 per category
                report += f"""
### {vuln.get('type', 'Unknown')}
- **File:** `{vuln.get('file', 'N/A')}`
- **Severity:** {vuln['severity'].upper()}
- **Message:** {vuln['message']}
- **Remediation:** {vuln.get('remediation', 'Review and fix')}
"""
        
        report += "\n---\n\n"
        report += "**Recommendation:** Address all critical and high severity issues before production deployment.\n"
        
        return report
    
    def run_full_scan(self) -> Dict[str, Any]:
        """Run all security scans."""
        print("🛡️ Starting comprehensive security scan...\n")
        
        # Run all scans
        self.vulnerabilities.extend(self.scan_sql_injection())
        self.vulnerabilities.extend(self.scan_xss())
        self.vulnerabilities.extend(self.scan_hardcoded_secrets())
        self.vulnerabilities.extend(self.scan_auth_implementation())
        self.vulnerabilities.extend(self.check_dependency_vulnerabilities())
        
        # Categorize
        for vuln in self.vulnerabilities:
            category = vuln.get('category')
            if category and category in self.owasp_categories:
                self.owasp_categories[category].append(vuln)
        
        # Generate report
        report = self.generate_report()
        
        return {
            'total_vulnerabilities': len(self.vulnerabilities),
            'by_severity': {
                'critical': len([v for v in self.vulnerabilities if v['severity'] == 'critical']),
                'high': len([v for v in self.vulnerabilities if v['severity'] == 'high']),
                'medium': len([v for v in self.vulnerabilities if v['severity'] == 'medium']),
                'low': len([v for v in self.vulnerabilities if v['severity'] == 'low'])
            },
            'by_category': self.owasp_categories,
            'report': report
        }


# Example usage
if __name__ == "__main__":
    scanner = SecurityScanner("/path/to/project")
    results = scanner.run_full_scan()
    
    print("\n" + "="*60)
    print(results['report'])
    
    # Exit with error if critical issues found
    if results['by_severity']['critical'] > 0:
        print("\n❌ CRITICAL vulnerabilities found - do not deploy!")
        exit(1)