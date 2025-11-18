#!/usr/bin/env python3
"""
Email DNS Configuration Checker
Validates SPF, DKIM, DMARC, and reverse DNS records for email deliverability
"""

import dns.resolver
import dns.reversename
import socket
import sys
import re
from urllib.parse import urlparse

# Color codes for terminal output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text.center(70)}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.CYAN}ℹ {text}{Colors.END}")

def check_spf(domain):
    """Check SPF record"""
    print_header("SPF Record Check")

    try:
        # Query TXT records
        answers = dns.resolver.resolve(domain, 'TXT')
        spf_records = []

        for rdata in answers:
            txt_string = rdata.to_text().strip('"')
            if txt_string.startswith('v=spf1'):
                spf_records.append(txt_string)

        if not spf_records:
            print_error(f"No SPF record found for {domain}")
            print_info("Add SPF record to DNS:")
            print(f"  Type: TXT")
            print(f"  Name: @ (or {domain})")
            print(f"  Value: v=spf1 ip4:YOUR_SERVER_IP -all")
            return False

        if len(spf_records) > 1:
            print_warning(f"Multiple SPF records found (should only have one)")
            for i, record in enumerate(spf_records, 1):
                print(f"  {i}. {record}")
            return False

        spf_record = spf_records[0]
        print_success(f"SPF record found")
        print(f"  {spf_record}\n")

        # Analyze SPF record
        print(f"{Colors.BOLD}SPF Analysis:{Colors.END}")

        # Check for mechanisms
        mechanisms = {
            'ip4': re.findall(r'ip4:([0-9.]+(?:/[0-9]+)?)', spf_record),
            'ip6': re.findall(r'ip6:([0-9a-fA-F:]+(?:/[0-9]+)?)', spf_record),
            'include': re.findall(r'include:([^\s]+)', spf_record),
            'a': 'a' in spf_record.split(),
            'mx': 'mx' in spf_record.split(),
        }

        if mechanisms['ip4']:
            print(f"  IPv4 addresses: {', '.join(mechanisms['ip4'])}")
        if mechanisms['ip6']:
            print(f"  IPv6 addresses: {', '.join(mechanisms['ip6'])}")
        if mechanisms['include']:
            print(f"  Includes: {', '.join(mechanisms['include'])}")
        if mechanisms['a']:
            print(f"  A record authorized")
        if mechanisms['mx']:
            print(f"  MX record authorized")

        # Check qualifier
        if spf_record.endswith('-all'):
            print_success("Policy: Hard fail (-all) - Strict rejection")
        elif spf_record.endswith('~all'):
            print_warning("Policy: Soft fail (~all) - Lenient, may be treated as spam")
        elif spf_record.endswith('+all'):
            print_error("Policy: Pass all (+all) - INSECURE, allows any server!")
        elif spf_record.endswith('?all'):
            print_warning("Policy: Neutral (?all) - No recommendation")

        # Check for common issues
        if len(spf_record) > 255:
            print_warning("SPF record is very long (>255 chars)")

        # Count DNS lookups
        lookups = len(mechanisms['include']) + len(re.findall(r'\b(a|mx)\b', spf_record))
        if lookups > 10:
            print_error(f"Too many DNS lookups ({lookups}) - SPF limit is 10")
        else:
            print_info(f"DNS lookups: {lookups}/10")

        return True

    except dns.resolver.NXDOMAIN:
        print_error(f"Domain {domain} does not exist")
        return False
    except dns.resolver.NoAnswer:
        print_error(f"No TXT records found for {domain}")
        return False
    except Exception as e:
        print_error(f"Error checking SPF: {str(e)}")
        return False

def check_dkim(domain, selector='default'):
    """Check DKIM record"""
    print_header("DKIM Record Check")

    dkim_domain = f"{selector}._domainkey.{domain}"

    try:
        answers = dns.resolver.resolve(dkim_domain, 'TXT')
        dkim_records = []

        for rdata in answers:
            txt_string = rdata.to_text().strip('"').replace('" "', '')
            if 'v=DKIM1' in txt_string or 'p=' in txt_string:
                dkim_records.append(txt_string)

        if not dkim_records:
            print_error(f"No DKIM record found for selector '{selector}'")
            print_info("Generate DKIM keys:")
            print(f"  sudo apt-get install opendkim opendkim-tools")
            print(f"  sudo opendkim-genkey -D /etc/opendkim/keys/{domain}/ -d {domain} -s {selector}")
            print_info("Add DKIM record to DNS:")
            print(f"  Type: TXT")
            print(f"  Name: {selector}._domainkey")
            print(f"  Value: v=DKIM1; k=rsa; p=YOUR_PUBLIC_KEY")
            return False

        dkim_record = dkim_records[0]
        print_success(f"DKIM record found for selector '{selector}'")

        # Parse DKIM record
        print(f"\n{Colors.BOLD}DKIM Analysis:{Colors.END}")

        # Extract public key
        pubkey_match = re.search(r'p=([A-Za-z0-9+/=]+)', dkim_record)
        if pubkey_match:
            pubkey = pubkey_match.group(1)
            if len(pubkey) > 50:
                print(f"  Public key: {pubkey[:50]}... ({len(pubkey)} chars)")
            else:
                print(f"  Public key: {pubkey}")

            if len(pubkey) < 100:
                print_warning("Public key seems short - may be weak")
        else:
            print_error("No public key found in DKIM record")
            return False

        # Check key type
        if 'k=rsa' in dkim_record:
            print(f"  Key type: RSA")
        elif 'k=ed25519' in dkim_record:
            print(f"  Key type: Ed25519")
        else:
            print_info("  Key type: RSA (default)")

        # Check for testing mode
        if 't=y' in dkim_record:
            print_warning("DKIM is in testing mode (t=y) - remove for production")

        # Check for strict canonicalization
        if 's=' in dkim_record:
            print_info("Signing algorithm specified")

        return True

    except dns.resolver.NXDOMAIN:
        print_error(f"DKIM domain {dkim_domain} does not exist")
        print_info(f"Try other common selectors: 'google', 'default', 'mail', 'dkim'")
        return False
    except dns.resolver.NoAnswer:
        print_error(f"No DKIM record found for selector '{selector}'")
        print_info(f"Try other common selectors: 'google', 'default', 'mail', 'dkim'")
        return False
    except Exception as e:
        print_error(f"Error checking DKIM: {str(e)}")
        return False

def check_dmarc(domain):
    """Check DMARC record"""
    print_header("DMARC Record Check")

    dmarc_domain = f"_dmarc.{domain}"

    try:
        answers = dns.resolver.resolve(dmarc_domain, 'TXT')
        dmarc_records = []

        for rdata in answers:
            txt_string = rdata.to_text().strip('"')
            if txt_string.startswith('v=DMARC1'):
                dmarc_records.append(txt_string)

        if not dmarc_records:
            print_error(f"No DMARC record found for {domain}")
            print_info("Add DMARC record to DNS:")
            print(f"  Type: TXT")
            print(f"  Name: _dmarc")
            print(f"  Value: v=DMARC1; p=quarantine; rua=mailto:dmarc@{domain}")
            return False

        if len(dmarc_records) > 1:
            print_warning(f"Multiple DMARC records found (should only have one)")
            return False

        dmarc_record = dmarc_records[0]
        print_success(f"DMARC record found")
        print(f"  {dmarc_record}\n")

        # Parse DMARC record
        print(f"{Colors.BOLD}DMARC Analysis:{Colors.END}")

        # Extract policy
        policy_match = re.search(r'p=(\w+)', dmarc_record)
        if policy_match:
            policy = policy_match.group(1)
            if policy == 'none':
                print_warning(f"Policy: {policy} - Monitor only, no enforcement")
                print_info("Consider upgrading to 'quarantine' or 'reject' after testing")
            elif policy == 'quarantine':
                print_success(f"Policy: {policy} - Failed emails sent to spam")
            elif policy == 'reject':
                print_success(f"Policy: {policy} - Failed emails rejected (strictest)")
            else:
                print_warning(f"Policy: {policy} - Unknown policy")
        else:
            print_error("No policy found in DMARC record")

        # Extract reporting addresses
        rua_match = re.search(r'rua=mailto:([^;]+)', dmarc_record)
        if rua_match:
            print(f"  Aggregate reports: {rua_match.group(1)}")
        else:
            print_warning("No aggregate reporting address (rua) configured")
            print_info("Add rua=mailto:dmarc-reports@{domain} to receive reports")

        ruf_match = re.search(r'ruf=mailto:([^;]+)', dmarc_record)
        if ruf_match:
            print(f"  Failure reports: {ruf_match.group(1)}")

        # Extract percentage
        pct_match = re.search(r'pct=(\d+)', dmarc_record)
        if pct_match:
            pct = pct_match.group(1)
            if int(pct) < 100:
                print_warning(f"Policy applied to {pct}% of emails - increase to 100 for full protection")
            else:
                print(f"  Percentage: {pct}%")

        # Check alignment modes
        adkim_match = re.search(r'adkim=([rs])', dmarc_record)
        if adkim_match:
            adkim = 'relaxed' if adkim_match.group(1) == 'r' else 'strict'
            print(f"  DKIM alignment: {adkim}")

        aspf_match = re.search(r'aspf=([rs])', dmarc_record)
        if aspf_match:
            aspf = 'relaxed' if aspf_match.group(1) == 'r' else 'strict'
            print(f"  SPF alignment: {aspf}")

        return True

    except dns.resolver.NXDOMAIN:
        print_error(f"DMARC domain {dmarc_domain} does not exist")
        return False
    except dns.resolver.NoAnswer:
        print_error(f"No DMARC record found")
        return False
    except Exception as e:
        print_error(f"Error checking DMARC: {str(e)}")
        return False

def check_mx(domain):
    """Check MX records"""
    print_header("MX Record Check")

    try:
        answers = dns.resolver.resolve(domain, 'MX')
        mx_records = [(rdata.preference, str(rdata.exchange).rstrip('.')) for rdata in answers]
        mx_records.sort()

        if not mx_records:
            print_error(f"No MX records found for {domain}")
            return False

        print_success(f"MX records found ({len(mx_records)} servers)")
        for pref, mx in mx_records:
            print(f"  Priority {pref}: {mx}")

        return True

    except dns.resolver.NXDOMAIN:
        print_error(f"Domain {domain} does not exist")
        return False
    except dns.resolver.NoAnswer:
        print_warning(f"No MX records found - may use A record")
        return False
    except Exception as e:
        print_error(f"Error checking MX: {str(e)}")
        return False

def check_reverse_dns(ip_address):
    """Check reverse DNS (PTR record)"""
    print_header("Reverse DNS Check")

    try:
        # Get reverse DNS name
        addr = dns.reversename.from_address(ip_address)
        answers = dns.resolver.resolve(addr, 'PTR')

        ptr_records = [str(rdata).rstrip('.') for rdata in answers]

        if not ptr_records:
            print_error(f"No PTR record found for {ip_address}")
            print_info("Contact your hosting provider to set up reverse DNS")
            return False

        print_success(f"Reverse DNS found")
        for ptr in ptr_records:
            print(f"  {ip_address} → {ptr}")

        # Verify forward DNS matches
        print(f"\n{Colors.BOLD}Forward DNS verification:{Colors.END}")
        for ptr in ptr_records:
            try:
                forward_ips = socket.gethostbyname_ex(ptr)[2]
                if ip_address in forward_ips:
                    print_success(f"Forward DNS matches: {ptr} → {ip_address}")
                else:
                    print_warning(f"Forward DNS mismatch: {ptr} → {forward_ips}")
            except socket.gaierror:
                print_warning(f"Could not resolve {ptr} forward")

        return True

    except dns.resolver.NXDOMAIN:
        print_error(f"No PTR record found for {ip_address}")
        print_info("Contact your hosting provider to set up reverse DNS")
        return False
    except Exception as e:
        print_error(f"Error checking reverse DNS: {str(e)}")
        return False

def check_blacklists(ip_address):
    """Check if IP is blacklisted"""
    print_header("Blacklist Check")

    # Common DNS blacklists
    blacklists = [
        'zen.spamhaus.org',
        'bl.spamcop.net',
        'b.barracudacentral.org',
        'dnsbl.sorbs.net',
        'cbl.abuseat.org',
        'psbl.surriel.com'
    ]

    # Reverse IP for DNSBL lookup
    ip_parts = ip_address.split('.')
    reversed_ip = '.'.join(reversed(ip_parts))

    listed = []
    clean = []

    for bl in blacklists:
        try:
            query = f"{reversed_ip}.{bl}"
            dns.resolver.resolve(query, 'A')
            listed.append(bl)
            print_error(f"Listed on {bl}")
        except dns.resolver.NXDOMAIN:
            clean.append(bl)
            print_success(f"Clean on {bl}")
        except Exception:
            print_info(f"Could not check {bl}")

    print()
    if listed:
        print_error(f"IP {ip_address} is listed on {len(listed)} blacklist(s)")
        print_info("Request delisting at:")
        for bl in listed:
            if bl == 'zen.spamhaus.org':
                print(f"  Spamhaus: https://www.spamhaus.org/lookup/")
            elif bl == 'bl.spamcop.net':
                print(f"  SpamCop: https://www.spamcop.net/bl.shtml")
            elif bl == 'b.barracudacentral.org':
                print(f"  Barracuda: https://www.barracudacentral.org/rbl/removal-request")
        return False
    else:
        print_success(f"IP {ip_address} is not blacklisted")
        return True

def main():
    """Main function"""
    print(f"{Colors.BOLD}{Colors.CYAN}")
    print("=" * 70)
    print("Email DNS Configuration Checker".center(70))
    print("=" * 70)
    print(f"{Colors.END}")

    # Get domain from user
    if len(sys.argv) > 1:
        domain = sys.argv[1]
    else:
        domain = input(f"\n{Colors.CYAN}Enter your domain (e.g., example.com): {Colors.END}").strip()

    if not domain:
        print_error("No domain provided")
        sys.exit(1)

    # Get IP address
    ip_address = None
    if len(sys.argv) > 2:
        ip_address = sys.argv[2]
    else:
        ip_input = input(f"{Colors.CYAN}Enter your mail server IP address (optional): {Colors.END}").strip()
        if ip_input:
            ip_address = ip_input

    # Get DKIM selector
    dkim_selector = 'default'
    selector_input = input(f"{Colors.CYAN}Enter DKIM selector (default: 'default'): {Colors.END}").strip()
    if selector_input:
        dkim_selector = selector_input

    print()

    # Run checks
    results = {
        'spf': False,
        'dkim': False,
        'dmarc': False,
        'mx': False,
        'ptr': False,
        'blacklist': False
    }

    results['spf'] = check_spf(domain)
    results['dkim'] = check_dkim(domain, dkim_selector)
    results['dmarc'] = check_dmarc(domain)
    results['mx'] = check_mx(domain)

    if ip_address:
        results['ptr'] = check_reverse_dns(ip_address)
        results['blacklist'] = check_blacklists(ip_address)

    # Summary
    print_header("Summary")

    total_checks = len([v for v in results.values() if v is not False])
    passed_checks = len([v for v in results.values() if v is True])

    print(f"Domain: {Colors.BOLD}{domain}{Colors.END}")
    if ip_address:
        print(f"IP Address: {Colors.BOLD}{ip_address}{Colors.END}\n")

    for check, result in results.items():
        if result is False and check in ['ptr', 'blacklist'] and not ip_address:
            continue  # Skip if IP not provided

        check_name = check.upper().replace('PTR', 'Reverse DNS')
        if result:
            print_success(f"{check_name} check passed")
        else:
            print_error(f"{check_name} check failed")

    print()

    if passed_checks == total_checks:
        print_success(f"All checks passed! ({passed_checks}/{total_checks})")
        print_info("Your email configuration looks good for high deliverability")
    elif passed_checks >= total_checks * 0.7:
        print_warning(f"Most checks passed ({passed_checks}/{total_checks})")
        print_info("Fix remaining issues to improve deliverability")
    else:
        print_error(f"Multiple issues found ({passed_checks}/{total_checks} passed)")
        print_info("Address all issues before sending emails")

    print()
    print_info("For detailed deliverability guide, see: docs/EMAIL_DELIVERABILITY_GUIDE.md")
    print_info("Test your emails at: https://www.mail-tester.com/")
    print()

if __name__ == "__main__":
    try:
        import dns.resolver
        import dns.reversename
    except ImportError:
        print(f"{Colors.RED}Error: dnspython not installed{Colors.END}")
        print("Install with: pip3 install dnspython")
        sys.exit(1)

    main()
