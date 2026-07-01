"""
Oracle Architect Agent - Architecture Decision Matrix
Version: 2.0.0

Scores and recommends architecture patterns, databases, and tech stacks
based on requirements, constraints, and industry benchmarks.
"""

import json
from typing import Dict, List, Any

class ArchitectureScorer:
    """Score architecture patterns against requirements."""
    
    def __init__(self):
        self.patterns = {
            "monolith": {
                "base_score": 60,
                "bonuses": {
                    "team_size_small": 20,  # <5 devs
                    "timeline_short": 15,   # <8 weeks
                    "budget_tight": 15,     # <$100K
                    "simple_domain": 10,    # CRUD app
                    "uncertain_requirements": 10  # Flexibility needed
                },
                "penalties": {
                    "high_scale_expected": -20,  # >100K users
                    "complex_domain": -15,       # Multiple bounded contexts
                    "microservices_team": -10    # Team has MS experience
                }
            },
            "microservices": {
                "base_score": 50,
                "bonuses": {
                    "large_team": 20,           # >10 devs
                    "complex_domain": 15,       # Multiple contexts
                    "high_scale": 15,           # >100K users
                    "independent_deployments": 10,
                    "polyglot_needed": 10       # Multiple languages
                },
                "penalties": {
                    "small_team": -20,
                    "simple_domain": -15,
                    "tight_timeline": -15,
                    "limited_devops": -10
                }
            },
            "serverless": {
                "base_score": 45,
                "bonuses": {
                    "sporadic_traffic": 20,     # Unpredictable load
                    "event_driven": 15,
                    "low_initial_cost": 15,
                    "no_devops_team": 10,
                    "rapid_prototyping": 10
                },
                "penalties": {
                    "consistent_high_traffic": -20,
                    "long_running_processes": -15,
                    "vendor_lockin_concern": -10,
                    "cold_start_sensitive": -10
                }
            },
            "event_sourcing": {
                "base_score": 40,
                "bonuses": {
                    "audit_required": 20,       # Financial/healthcare
                    "temporal_queries": 15,     # State at time X
                    "high_writes": 10,          # Write-heavy
                    "complex_business_logic": 10
                },
                "penalties": {
                    "simple_crud": -20,
                    "eventual_consistency_unacceptable": -15,
                    "team_inexperienced": -10
                }
            }
        }
    
    def score_pattern(self, pattern: str, requirements: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate score for a pattern given requirements."""
        if pattern not in self.patterns:
            return {"error": f"Unknown pattern: {pattern}"}
        
        pattern_data = self.patterns[pattern]
        score = pattern_data["base_score"]
        applied_bonuses = []
        applied_penalties = []
        
        # Apply bonuses
        for condition, bonus in pattern_data["bonuses"].items():
            if self._check_condition(condition, requirements):
                score += bonus
                applied_bonuses.append(f"+{bonus}: {condition}")
        
        # Apply penalties
        for condition, penalty in pattern_data["penalties"].items():
            if self._check_condition(condition, requirements):
                score += penalty  # Penalties are negative
                applied_penalties.append(f"{penalty}: {condition}")
        
        # Normalize to 0-100
        score = max(0, min(100, score))
        
        return {
            "pattern": pattern,
            "score": score,
            "bonuses": applied_bonuses,
            "penalties": applied_penalties,
            "recommendation": self._get_recommendation(score)
        }
    
    def _check_condition(self, condition: str, req: Dict[str, Any]) -> bool:
        """Check if a condition is met based on requirements."""
        conditions = {
            "team_size_small": req.get("team_size", 5) < 5,
            "team_size_large": req.get("team_size", 5) > 10,
            "timeline_short": req.get("timeline_weeks", 12) < 8,
            "budget_tight": req.get("budget_usd", 200000) < 100000,
            "simple_domain": req.get("domain_complexity", "medium") == "simple",
            "complex_domain": req.get("domain_complexity", "medium") == "complex",
            "high_scale_expected": req.get("expected_users", 10000) > 100000,
            "sporadic_traffic": req.get("traffic_pattern", "steady") == "sporadic",
            "consistent_high_traffic": req.get("traffic_pattern", "steady") == "high",
            "audit_required": req.get("compliance", []) and any(c in ["SOC2", "HIPAA", "PCI-DSS"] for c in req.get("compliance", [])),
            "event_driven": req.get("architecture_style", "") == "event-driven",
            "long_running_processes": req.get("has_long_processes", False),
            "vendor_lockin_concern": req.get("concerns", {}).get("vendor_lockin", False),
            "cold_start_sensitive": req.get("latency_sensitive", False),
            "temporal_queries": req.get("needs_time_travel", False),
            "high_writes": req.get("read_write_ratio", 10) < 5,
            "eventual_consistency_unacceptable": req.get("consistency_required", "eventual") == "strong",
            "team_inexperienced": req.get("team_experience", "medium") == "junior",
            "limited_devops": not req.get("has_devops_team", True),
            "polyglot_needed": req.get("needs_multiple_languages", False),
            "independent_deployments": req.get("needs_independent_deploys", False),
            "microservices_team": req.get("team_experience_with", []) and "microservices" in req.get("team_experience_with", []),
            "simple_crud": req.get("app_type", "general") == "crud"
        }
        return conditions.get(condition, False)
    
    def _get_recommendation(self, score: int) -> str:
        if score >= 80:
            return "Highly Recommended"
        elif score >= 60:
            return "Good Fit"
        elif score >= 40:
            return "Acceptable with Trade-offs"
        else:
            return "Not Recommended"
    
    def evaluate_all(self, requirements: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Evaluate all patterns and return sorted by score."""
        results = []
        for pattern in self.patterns.keys():
            result = self.score_pattern(pattern, requirements)
            results.append(result)
        
        return sorted(results, key=lambda x: x["score"], reverse=True)

# Example usage
if __name__ == "__main__":
    scorer = ArchitectureScorer()
    
    # Example requirements
    requirements = {
        "team_size": 3,
        "timeline_weeks": 10,
        "budget_usd": 150000,
        "domain_complexity": "medium",
        "expected_users": 50000,
        "traffic_pattern": "steady",
        "compliance": ["GDPR"],
        "consistency_required": "eventual",
        "has_devops_team": False,
        "team_experience": "medium"
    }
    
    results = scorer.evaluate_all(requirements)
    
    print("Architecture Pattern Evaluation")
    print("=" * 50)
    for result in results:
        print(f"\n{result['pattern'].upper()}: {result['score']}/100")
        print(f"Recommendation: {result['recommendation']}")
        if result['bonuses']:
            print(f"Bonuses: {', '.join(result['bonuses'])}")
        if result['penalties']:
            print(f"Penalties: {', '.join(result['penalties'])}")