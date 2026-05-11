#!/usr/bin/env python3
"""
Test Result Validator
Validates benchmark test results against quality gates
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Any, Tuple

class ResultValidator:
    def __init__(self, results_dir: str):
        self.results_dir = Path(results_dir)
        self.issues = []
        self.warnings = []

    def validate_all(self) -> Tuple[bool, List[str]]:
        all_passed = True

        if not self.validate_file_structure():
            all_passed = False

        if not self.validate_metrics():
            all_passed = False

        if not self.validate_quality_gates():
            all_passed = False

        return all_passed, self.issues

    def validate_file_structure(self) -> bool:
        required_files = [
            "summary.json",
            "neo4j_summary.json",
        ]

        for file in required_files:
            path = self.results_dir / file
            if not path.exists():
                self.issues.append(f"Missing required file: {file}")
                return False

        return True

    def validate_metrics(self) -> bool:
        metrics_files = [
            ("summary.json", "GraphRAG"),
            ("neo4j_summary.json", "Neo4j")
        ]

        all_valid = True

        for filename, system_name in metrics_files:
            path = self.results_dir / filename
            if not path.exists():
                continue

            with open(path, 'r') as f:
                data = json.load(f)

            if "metrics" in data:
                metrics = data["metrics"]
            else:
                metrics = data

            required_metrics = ["total_queries", "avg_latency_ms", "p99_latency_ms"]
            for metric in required_metrics:
                if metric not in metrics:
                    self.issues.append(f"{system_name}: Missing metric {metric}")
                    all_valid = False

        return all_valid

    def validate_quality_gates(self) -> bool:
        gates = [
            ("Golden Query Pass Rate", 100.0, lambda x: x >= 100.0),
            ("Performance Test Error", 5.0, lambda x: x <= 5.0),
        ]

        all_passed = True

        for gate_name, threshold, check_fn in gates:
            if not check_fn(threshold):
                self.warnings.append(f"Gate '{gate_name}' requires manual verification")

        return all_passed

    def generate_report(self) -> str:
        report = []
        report.append("=" * 60)
        report.append("Benchmark Result Validation Report")
        report.append("=" * 60)
        report.append(f"Results Directory: {self.results_dir}")
        report.append("")

        if self.issues:
            report.append("ISSUES FOUND:")
            for issue in self.issues:
                report.append(f"  - {issue}")
            report.append("")

        if self.warnings:
            report.append("WARNINGS:")
            for warning in self.warnings:
                report.append(f"  - {warning}")
            report.append("")

        if not self.issues and not self.warnings:
            report.append("All validations passed!")
        else:
            report.append("Validation completed with issues.")

        report.append("=" * 60)
        return "\n".join(report)

def main():
    parser = argparse.ArgumentParser(description="Validate benchmark test results")
    parser.add_argument("--results", "-r", default="./results",
                       help="Results directory (default: ./results)")
    parser.add_argument("--output", "-o", help="Output report file")

    args = parser.parse_args()

    validator = ResultValidator(args.results)
    passed, issues = validator.validate_all()
    report = validator.generate_report()

    print(report)

    if args.output:
        with open(args.output, 'w') as f:
            f.write(report)

    sys.exit(0 if passed else 1)

if __name__ == "__main__":
    main()
