#!/bin/bash

# Email Configuration Checker for Gophish
# This script checks your email deliverability configuration

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print status
print_status() {
    if [ "$1" == "PASS" ]; then
        echo -e "${GREEN}✓${NC} $2"
    elif [ "$1" == "FAIL" ]; then
        echo -e "${RED}✗${NC} $2"
    elif [ "$1" == "WARN" ]; then
        echo -e "${YELLOW}⚠${NC} $2"
    else
        echo -e "  $2"
    fi
}

# Check if required commands exist
check_command() {
    if ! command -v $1 &> /dev/null; then
        print_status "FAIL" "$1 is not installed. Please install it to continue."
        exit 1
    fi
}

# Check required commands
check_command dig
check_command host

echo "=================================================="
echo "  Gophish Email Deliverability Configuration Checker"
echo "=================================================="
echo ""

# Get domain and IP from user
read -p "Enter your sending domain (e.g., example.com): " DOMAIN
read -p "Enter your sending server IP address: " SENDING_IP

if [ -z "$DOMAIN" ] || [ -z "$SENDING_IP" ]; then
    print_status "FAIL" "Domain and IP address are required"
    exit 1
fi

echo ""
echo "Checking configuration for:"
echo "  Domain: $DOMAIN"
echo "  IP: $SENDING_IP"
echo ""

# 1. Check SPF Record
echo "1. Checking SPF Record..."
SPF_RECORD=$(dig TXT $DOMAIN +short | grep "v=spf1" || echo "")
if [ -n "$SPF_RECORD" ]; then
    print_status "PASS" "SPF record found: $SPF_RECORD"

    # Check if IP is included
    if echo "$SPF_RECORD" | grep -q "ip4:$SENDING_IP"; then
        print_status "PASS" "Your IP ($SENDING_IP) is included in SPF"
    else
        print_status "WARN" "Your IP ($SENDING_IP) may not be included in SPF record"
        print_status "INFO" "Consider adding: ip4:$SENDING_IP"
    fi
else
    print_status "FAIL" "No SPF record found"
    print_status "INFO" "Add this TXT record to $DOMAIN:"
    print_status "INFO" "v=spf1 ip4:$SENDING_IP ~all"
fi
echo ""

# 2. Check DKIM Record
echo "2. Checking DKIM Record..."
DKIM_SELECTORS=("default" "mail" "smtp" "k1" "selector1" "selector2")
DKIM_FOUND=0

for SELECTOR in "${DKIM_SELECTORS[@]}"; do
    DKIM_RECORD=$(dig TXT ${SELECTOR}._domainkey.$DOMAIN +short | grep "v=DKIM1" || echo "")
    if [ -n "$DKIM_RECORD" ]; then
        print_status "PASS" "DKIM record found (selector: $SELECTOR)"
        DKIM_FOUND=1
        break
    fi
done

if [ $DKIM_FOUND -eq 0 ]; then
    print_status "WARN" "No DKIM record found for common selectors"
    print_status "INFO" "Generate DKIM keys: opendkim-genkey -d $DOMAIN -s default"
fi
echo ""

# 3. Check DMARC Record
echo "3. Checking DMARC Record..."
DMARC_RECORD=$(dig TXT _dmarc.$DOMAIN +short | grep "v=DMARC1" || echo "")
if [ -n "$DMARC_RECORD" ]; then
    print_status "PASS" "DMARC record found: $DMARC_RECORD"

    # Check policy
    if echo "$DMARC_RECORD" | grep -q "p=reject"; then
        print_status "INFO" "Policy: reject (strict)"
    elif echo "$DMARC_RECORD" | grep -q "p=quarantine"; then
        print_status "INFO" "Policy: quarantine (moderate)"
    elif echo "$DMARC_RECORD" | grep -q "p=none"; then
        print_status "WARN" "Policy: none (monitoring only)"
    fi
else
    print_status "FAIL" "No DMARC record found"
    print_status "INFO" "Add this TXT record to _dmarc.$DOMAIN:"
    print_status "INFO" "v=DMARC1; p=quarantine; rua=mailto:dmarc@$DOMAIN"
fi
echo ""

# 4. Check Reverse DNS
echo "4. Checking Reverse DNS (PTR)..."
PTR_RECORD=$(dig -x $SENDING_IP +short || echo "")
if [ -n "$PTR_RECORD" ]; then
    print_status "PASS" "PTR record found: $PTR_RECORD"

    # Check if PTR matches domain
    if echo "$PTR_RECORD" | grep -q "$DOMAIN"; then
        print_status "PASS" "PTR record matches your domain"
    else
        print_status "WARN" "PTR record ($PTR_RECORD) doesn't match domain ($DOMAIN)"
    fi
else
    print_status "FAIL" "No PTR record found for $SENDING_IP"
    print_status "INFO" "Contact your hosting provider to set up reverse DNS"
fi
echo ""

# 5. Check if IP is blacklisted (using simple method)
echo "5. Checking Blacklist Status..."
print_status "INFO" "Checking major blacklists..."

# Check a few major blacklists
BLACKLISTS=(
    "zen.spamhaus.org"
    "bl.spamcop.net"
    "b.barracudacentral.org"
    "dnsbl.sorbs.net"
)

BLACKLISTED=0
for BL in "${BLACKLISTS[@]}"; do
    # Create reverse IP for DNSBL lookup
    REVERSED_IP=$(echo $SENDING_IP | awk -F. '{print $4"."$3"."$2"."$1}')
    RESULT=$(dig +short ${REVERSED_IP}.${BL} A || echo "")

    if [ -n "$RESULT" ]; then
        print_status "FAIL" "Listed on $BL"
        BLACKLISTED=1
    fi
done

if [ $BLACKLISTED -eq 0 ]; then
    print_status "PASS" "Not listed on checked blacklists"
    print_status "INFO" "Check more blacklists: https://mxtoolbox.com/blacklists.aspx"
else
    print_status "WARN" "Your IP is blacklisted. Visit the blacklist sites to request delisting"
fi
echo ""

# 6. Check MX Records
echo "6. Checking MX Records..."
MX_RECORDS=$(dig MX $DOMAIN +short || echo "")
if [ -n "$MX_RECORDS" ]; then
    print_status "PASS" "MX records found:"
    echo "$MX_RECORDS" | while read line; do
        print_status "INFO" "  $line"
    done
else
    print_status "WARN" "No MX records found (not required for sending, but recommended)"
fi
echo ""

# 7. Summary
echo "=================================================="
echo "  Summary & Recommendations"
echo "=================================================="
echo ""

CRITICAL_ISSUES=0
WARNINGS=0

# Check for critical issues
if [ -z "$SPF_RECORD" ]; then
    CRITICAL_ISSUES=$((CRITICAL_ISSUES + 1))
    print_status "FAIL" "Missing SPF record - CRITICAL"
fi

if [ $DKIM_FOUND -eq 0 ]; then
    WARNINGS=$((WARNINGS + 1))
    print_status "WARN" "Missing DKIM record - Highly Recommended"
fi

if [ -z "$DMARC_RECORD" ]; then
    WARNINGS=$((WARNINGS + 1))
    print_status "WARN" "Missing DMARC record - Recommended"
fi

if [ -z "$PTR_RECORD" ]; then
    CRITICAL_ISSUES=$((CRITICAL_ISSUES + 1))
    print_status "FAIL" "Missing PTR record - CRITICAL"
fi

if [ $BLACKLISTED -eq 1 ]; then
    CRITICAL_ISSUES=$((CRITICAL_ISSUES + 1))
    print_status "FAIL" "IP is blacklisted - CRITICAL"
fi

echo ""
echo "Critical Issues: $CRITICAL_ISSUES"
echo "Warnings: $WARNINGS"
echo ""

if [ $CRITICAL_ISSUES -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    print_status "PASS" "All checks passed! Your configuration looks good."
elif [ $CRITICAL_ISSUES -eq 0 ]; then
    print_status "WARN" "Configuration is OK, but could be improved."
    print_status "INFO" "Fix warnings for better deliverability."
else
    print_status "FAIL" "Critical issues found. Fix these before sending emails."
fi

echo ""
echo "Next Steps:"
echo "1. Review docs/EMAIL_DELIVERABILITY.md for detailed setup instructions"
echo "2. Test email delivery: https://www.mail-tester.com/"
echo "3. Monitor sender reputation: https://www.senderscore.org/"
echo "4. Set up monitoring in Google Postmaster Tools"
echo ""
