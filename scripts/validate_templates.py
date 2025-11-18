#!/usr/bin/env python3
"""
Template Validation Test Suite
Validates HTML templates for Gophish phishing simulations
"""

import os
import re
import sys
from pathlib import Path
from html.parser import HTMLParser
import json

# Color codes for terminal output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'
    BOLD = '\033[1m'

class TemplateValidator:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.passed = []

    def validate_html(self, file_path):
        """Validate HTML syntax"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check for basic HTML structure
            if not re.search(r'<!DOCTYPE html>', content, re.IGNORECASE):
                self.warnings.append(f"{file_path}: Missing DOCTYPE declaration")

            if not re.search(r'<html[^>]*>', content, re.IGNORECASE):
                self.errors.append(f"{file_path}: Missing <html> tag")

            if not re.search(r'<head[^>]*>', content, re.IGNORECASE):
                self.errors.append(f"{file_path}: Missing <head> tag")

            if not re.search(r'<body[^>]*>', content, re.IGNORECASE):
                self.errors.append(f"{file_path}: Missing <body> tag")

            # Check for charset
            if not re.search(r'charset=', content, re.IGNORECASE):
                self.warnings.append(f"{file_path}: Missing charset declaration")

            # Check for viewport (mobile responsiveness)
            if not re.search(r'viewport', content, re.IGNORECASE):
                self.warnings.append(f"{file_path}: Missing viewport meta tag (not mobile responsive)")

            return True
        except Exception as e:
            self.errors.append(f"{file_path}: HTML validation error - {str(e)}")
            return False

    def validate_gophish_variables(self, file_path):
        """Validate Gophish template variables"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Common Gophish variables
            gophish_vars = [
                r'\{\{\.URL\}\}',
                r'\{\{\.Tracker\}\}',
                r'\{\{\.FirstName\}\}',
                r'\{\{\.LastName\}\}',
                r'\{\{\.Email\}\}',
                r'\{\{\.Position\}\}',
                r'\{\{\.From\}\}',
                r'\{\{\.RId\}\}'
            ]

            found_vars = []
            for var in gophish_vars:
                if re.search(var, content):
                    found_vars.append(var.replace(r'\{\{\.', '{{.').replace(r'\}\}', '}}'))

            if not found_vars:
                self.warnings.append(f"{file_path}: No Gophish variables found")

            # Check for {{.URL}} in landing pages and emails
            if 'landing-pages' not in str(file_path):  # Email template
                if not re.search(r'\{\{\.URL\}\}', content):
                    self.errors.append(f"{file_path}: Email template missing {{{{.URL}}}} variable")
                if not re.search(r'\{\{\.Tracker\}\}', content):
                    self.warnings.append(f"{file_path}: Email template missing {{{{.Tracker}}}} tracking pixel")

            return True
        except Exception as e:
            self.errors.append(f"{file_path}: Gophish variable validation error - {str(e)}")
            return False

    def validate_form_fields(self, file_path):
        """Validate form fields for credential capture"""
        if 'landing-pages' not in str(file_path):
            return True  # Only validate landing pages

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check for form tag
            if not re.search(r'<form[^>]*>', content, re.IGNORECASE):
                self.warnings.append(f"{file_path}: Landing page has no form (may be intentional for info pages)")
                return True

            # Check for form method
            if not re.search(r'method=["\']POST["\']', content, re.IGNORECASE):
                self.warnings.append(f"{file_path}: Form should use POST method")

            # Check for input fields with name attributes (required for Gophish)
            input_fields = re.findall(r'<input[^>]+name=["\']([^"\']+)["\']', content, re.IGNORECASE)
            if not input_fields:
                self.warnings.append(f"{file_path}: No input fields with name attributes found")

            # Check for password field
            if not re.search(r'type=["\']password["\']', content, re.IGNORECASE):
                self.warnings.append(f"{file_path}: No password field found (may be intentional)")

            # Check for submit button
            if not re.search(r'type=["\']submit["\']|<button[^>]*>.*?</button>', content, re.IGNORECASE | re.DOTALL):
                self.warnings.append(f"{file_path}: No submit button found")

            return True
        except Exception as e:
            self.errors.append(f"{file_path}: Form validation error - {str(e)}")
            return False

    def validate_assets(self, file_path):
        """Check for broken links and assets"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check for external resources that might fail
            external_resources = re.findall(r'(?:src|href)=["\']([^"\']+)["\']', content)

            for resource in external_resources:
                # Skip Gophish variables and internal links
                if '{{' in resource or resource.startswith('#') or resource.startswith('mailto:'):
                    continue

                # Warn about external dependencies
                if resource.startswith('http://') or resource.startswith('https://'):
                    self.warnings.append(f"{file_path}: External resource dependency: {resource}")

                # Check for relative paths that might be broken
                elif resource.startswith('../'):
                    # Verify the file exists
                    base_path = Path(file_path).parent
                    resource_path = (base_path / resource).resolve()
                    if not resource_path.exists():
                        self.errors.append(f"{file_path}: Broken relative link: {resource}")

            return True
        except Exception as e:
            self.errors.append(f"{file_path}: Asset validation error - {str(e)}")
            return False

    def validate_security(self, file_path):
        """Check for potential security issues"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check for inline JavaScript that might be suspicious
            if re.search(r'<script[^>]*src=["\']http://', content, re.IGNORECASE):
                self.warnings.append(f"{file_path}: Loading scripts over HTTP (not HTTPS)")

            # Check for hardcoded credentials (common mistake)
            if re.search(r'password\s*=\s*["\'][^"\']+["\']', content, re.IGNORECASE):
                self.warnings.append(f"{file_path}: Possible hardcoded password found")

            # Check for autocomplete on password fields (should be on for phishing)
            if 'landing-pages' in str(file_path):
                if re.search(r'autocomplete=["\']off["\']', content, re.IGNORECASE):
                    self.warnings.append(f"{file_path}: Autocomplete is disabled (may reduce effectiveness)")

            return True
        except Exception as e:
            self.errors.append(f"{file_path}: Security validation error - {str(e)}")
            return False

    def validate_template(self, file_path):
        """Run all validations on a template"""
        print(f"\n{Colors.BLUE}Validating: {file_path}{Colors.END}")

        success = True
        success &= self.validate_html(file_path)
        success &= self.validate_gophish_variables(file_path)
        success &= self.validate_form_fields(file_path)
        success &= self.validate_assets(file_path)
        success &= self.validate_security(file_path)

        if success and not any(err for err in self.errors if str(file_path) in err):
            self.passed.append(str(file_path))
            print(f"{Colors.GREEN}✓ Validation passed{Colors.END}")

        return success

    def print_summary(self):
        """Print validation summary"""
        print(f"\n{Colors.BOLD}{'='*60}{Colors.END}")
        print(f"{Colors.BOLD}VALIDATION SUMMARY{Colors.END}")
        print(f"{Colors.BOLD}{'='*60}{Colors.END}\n")

        print(f"{Colors.GREEN}✓ Passed: {len(self.passed)} templates{Colors.END}")
        print(f"{Colors.YELLOW}⚠ Warnings: {len(self.warnings)}{Colors.END}")
        print(f"{Colors.RED}✗ Errors: {len(self.errors)}{Colors.END}\n")

        if self.warnings:
            print(f"{Colors.YELLOW}{Colors.BOLD}WARNINGS:{Colors.END}")
            for warning in self.warnings:
                print(f"{Colors.YELLOW}  ⚠ {warning}{Colors.END}")
            print()

        if self.errors:
            print(f"{Colors.RED}{Colors.BOLD}ERRORS:{Colors.END}")
            for error in self.errors:
                print(f"{Colors.RED}  ✗ {error}{Colors.END}")
            print()

        return len(self.errors) == 0

def main():
    """Main validation function"""
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}Template Validation Test Suite{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}")

    # Get project directory
    script_dir = Path(__file__).parent.parent
    template_dir = script_dir / "templates"

    if not template_dir.exists():
        print(f"{Colors.RED}Error: Templates directory not found: {template_dir}{Colors.END}")
        sys.exit(1)

    validator = TemplateValidator()

    # Find all HTML templates
    email_templates = list((template_dir / "email").glob("*.html"))
    landing_pages = list((template_dir / "landing-pages").glob("*.html"))

    all_templates = email_templates + landing_pages

    if not all_templates:
        print(f"{Colors.RED}Error: No templates found in {template_dir}{Colors.END}")
        sys.exit(1)

    print(f"\nFound {len(email_templates)} email templates and {len(landing_pages)} landing pages\n")

    # Validate all templates
    for template in sorted(all_templates):
        validator.validate_template(template)

    # Print summary
    success = validator.print_summary()

    if success:
        print(f"{Colors.GREEN}{Colors.BOLD}All templates validated successfully!{Colors.END}\n")
        sys.exit(0)
    else:
        print(f"{Colors.RED}{Colors.BOLD}Validation failed with errors.{Colors.END}\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
