# Email Deliverability Quick Start

**Goal:** Get your phishing simulation emails into the inbox, not spam.

## 5-Minute Setup (Minimum)

### 1. Choose SMTP Provider

**Recommended:** Amazon SES (best cost/performance)

```bash
# Sign up: aws.amazon.com/ses
# Cost: $0.10 per 1,000 emails
# Free tier: 62,000 emails/month from EC2
```

**Alternative:** SendGrid (easiest, free tier)

```bash
# Sign up: sendgrid.com
# Cost: Free (100/day) or $15/month
```

### 2. Add DNS Records (CRITICAL)

**Minimum required records:**

```bash
# SPF Record
Type: TXT
Name: @
Value: v=spf1 include:amazonses.com -all
TTL: 3600

# DKIM Record (provided by SMTP service)
Type: CNAME/TXT
Name: [from provider]
Value: [from provider]

# DMARC Record
Type: TXT
Name: _dmarc
Value: v=DMARC1; p=none; rua=mailto:dmarc@yourdomain.com
TTL: 3600
```

### 3. Configure Gophish

```
Sending Profile Settings:
- SMTP From: security@yourdomain.com
- Host: email-smtp.us-east-1.amazonaws.com:587
- Username: [From SMTP provider]
- Password: [From SMTP provider]
```

### 4. Validate Setup

```bash
# Run DNS checker
python3 scripts/check_email_dns.py yourdomain.com YOUR_SERVER_IP

# Test email
# Send test from Gophish to: test-xxxxx@mail-tester.com
# Check score at: https://www.mail-tester.com/
# Target: 8+/10
```

## Common Issues & Quick Fixes

### ❌ Emails Going to Spam

**Fix:**
```bash
# 1. Check DNS
python3 scripts/check_email_dns.py yourdomain.com

# 2. All checks must pass:
✓ SPF
✓ DKIM
✓ DMARC

# 3. Test content
# Visit: mail-tester.com and fix issues shown
```

### ❌ Authentication Failed

**Fix:**
```bash
# Gmail: Use app password (not account password)
# SendGrid: Username must be "apikey"
# Amazon SES: Use SMTP credentials (not AWS keys)
```

### ❌ Low Open Rates (<50%)

**Check:**
```bash
# 1. Ask recipients to check spam folder
# 2. Verify DNS authentication passes
# 3. Improve subject line (avoid "URGENT!!!")
# 4. Send during business hours
```

## Deliverability Checklist

Before launching campaign:

- [ ] DNS records configured (SPF, DKIM, DMARC)
- [ ] DNS checker passes all tests
- [ ] Test email score 8+/10 on mail-tester.com
- [ ] Test emails reach inbox (Gmail, Outlook, Yahoo)
- [ ] Email content avoids spam trigger words
- [ ] Sender name looks legitimate
- [ ] Links use HTTPS
- [ ] Reverse DNS configured (if self-hosted)

## Full Documentation

- **Complete Guide:** `docs/EMAIL_DELIVERABILITY_GUIDE.md`
- **SMTP Providers:** `docs/SMTP_PROVIDERS_CONFIG.md`
- **Template Guide:** `docs/TEMPLATE_API_DOCUMENTATION.md`

## Quick Commands

```bash
# Check DNS configuration
python3 scripts/check_email_dns.py yourdomain.com

# Validate templates
python3 scripts/validate_templates.py

# Install templates
python3 scripts/setup_templates.py

# Test deliverability
# 1. Go to: https://www.mail-tester.com/
# 2. Get test email address
# 3. Send from Gophish
# 4. Check score (must be 8+)
```

## Recommended SMTP Services

| Service | Free Tier | Setup Time | Best For |
|---------|-----------|------------|----------|
| Amazon SES | 62K/mo | 30 min | Production |
| SendGrid | 100/day | 15 min | Testing |
| Mailgun | 5K trial | 20 min | Features |
| Postmark | 100 test | 10 min | Quality |

## Success Metrics

Target these metrics for campaigns:

- **Inbox Rate:** >90%
- **Open Rate:** >70%
- **Bounce Rate:** <2%
- **Spam Rate:** <0.1%

## Support

1. Run DNS checker
2. Check mail-tester.com score
3. Review EMAIL_DELIVERABILITY_GUIDE.md
4. Test with multiple email providers

---

**⚠️ For authorized security awareness training only.**
