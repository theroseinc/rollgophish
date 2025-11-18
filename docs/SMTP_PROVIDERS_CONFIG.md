# SMTP Provider Configuration Guide

Quick configuration guide for popular SMTP services with Gophish.

## Table of Contents

1. [Amazon SES](#amazon-ses-recommended)
2. [SendGrid](#sendgrid)
3. [Mailgun](#mailgun)
4. [Postmark](#postmark)
5. [Gmail/Google Workspace](#gmail--google-workspace)
6. [Microsoft 365](#microsoft-365)
7. [Self-Hosted Postfix](#self-hosted-postfix)
8. [Comparison Table](#comparison-table)

---

## Amazon SES (Recommended)

**Best for:** Production phishing simulations, high volume, low cost

### Pricing
- **Free Tier:** 62,000 emails/month (if sent from EC2)
- **Paid:** $0.10 per 1,000 emails

### Setup Steps

#### 1. Create AWS Account & Verify Domain

```bash
# 1. Go to AWS Console → SES
# 2. Navigate to "Verified identities"
# 3. Click "Create identity"
# 4. Choose "Domain" and enter your domain
# 5. Add DNS records shown (SPF, DKIM, DMARC)
```

#### 2. Request Production Access

```bash
# By default, SES is in "Sandbox mode" (limited to verified emails)
# Request production access:
# 1. Go to SES → Account dashboard
# 2. Click "Request production access"
# 3. Fill form with use case: "Security awareness training"
# 4. Wait 24-48 hours for approval
```

#### 3. Create SMTP Credentials

```bash
# 1. Go to SES → SMTP settings
# 2. Click "Create SMTP credentials"
# 3. Enter IAM user name (e.g., "gophish-smtp")
# 4. Download credentials (Username & Password)
```

#### 4. Gophish Configuration

**Sending Profile:**
```
Name: Amazon SES

SMTP From: Security Team <security@yourdomain.com>

Host: email-smtp.us-east-1.amazonaws.com:587
(or your region's endpoint)

Username: [SMTP Username from step 3]
Password: [SMTP Password from step 3]

☐ Ignore Certificate Errors: UNCHECKED
```

**Regional Endpoints:**
- US East (N. Virginia): `email-smtp.us-east-1.amazonaws.com`
- US West (Oregon): `email-smtp.us-west-2.amazonaws.com`
- EU (Ireland): `email-smtp.eu-west-1.amazonaws.com`
- Asia Pacific (Singapore): `email-smtp.ap-southeast-1.amazonaws.com`

### DNS Records

Add these to your DNS (provided by AWS):

```
# SPF (if not already set)
Type: TXT
Name: @
Value: v=spf1 include:amazonses.com -all

# DKIM (AWS provides 3 records)
Type: CNAME
Name: abc123._domainkey
Value: abc123.dkim.amazonses.com

# DMARC
Type: TXT
Name: _dmarc
Value: v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com
```

### Testing

```bash
# Send test email
python3 << EOF
import smtplib

smtp = smtplib.SMTP('email-smtp.us-east-1.amazonaws.com', 587)
smtp.starttls()
smtp.login('YOUR_USERNAME', 'YOUR_PASSWORD')

msg = """From: test@yourdomain.com
To: your-email@example.com
Subject: Test Email

This is a test email from Amazon SES.
"""

smtp.sendmail('test@yourdomain.com', 'your-email@example.com', msg)
smtp.quit()
print("Email sent!")
EOF
```

---

## SendGrid

**Best for:** Developer-friendly API, good free tier

### Pricing
- **Free Tier:** 100 emails/day forever
- **Essentials:** $15/month for 50,000 emails
- **Pro:** $60/month for 100,000 emails

### Setup Steps

#### 1. Create Account & API Key

```bash
# 1. Sign up at sendgrid.com
# 2. Navigate to Settings → API Keys
# 3. Click "Create API Key"
# 4. Name: "Gophish SMTP"
# 5. Permissions: "Full Access" or "Mail Send"
# 6. Copy API key (shown only once!)
```

#### 2. Verify Domain

```bash
# 1. Go to Settings → Sender Authentication
# 2. Click "Authenticate Your Domain"
# 3. Enter your domain
# 4. Add DNS records (CNAME for DKIM, SPF, DMARC)
# 5. Verify in 24-48 hours
```

#### 3. Gophish Configuration

**Sending Profile:**
```
Name: SendGrid

SMTP From: Security Team <security@yourdomain.com>

Host: smtp.sendgrid.net:587

Username: apikey
(literally the word "apikey")

Password: [Your API key from step 1]

☐ Ignore Certificate Errors: UNCHECKED
```

### DNS Records

```
# SPF
Type: TXT
Name: @
Value: v=spf1 include:sendgrid.net -all

# DKIM (SendGrid provides)
Type: CNAME
Name: s1._domainkey
Value: s1.domainkey.u123456.wl.sendgrid.net

Type: CNAME
Name: s2._domainkey
Value: s2.domainkey.u123456.wl.sendgrid.net

# DMARC
Type: TXT
Name: _dmarc
Value: v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com
```

---

## Mailgun

**Best for:** High deliverability, detailed analytics

### Pricing
- **Trial:** 5,000 emails/month for 3 months
- **Foundation:** $35/month for 50,000 emails
- **Growth:** $80/month for 100,000 emails

### Setup Steps

#### 1. Create Account & Domain

```bash
# 1. Sign up at mailgun.com
# 2. Go to Sending → Domains
# 3. Click "Add New Domain"
# 4. Enter subdomain (e.g., mg.yourdomain.com)
# 5. Add DNS records shown
```

#### 2. Get SMTP Credentials

```bash
# 1. Go to Sending → Domain settings
# 2. Click on your domain
# 3. Find "SMTP credentials" section
# 4. Username: postmaster@mg.yourdomain.com
# 5. Password: Click "Reset password" to generate
```

#### 3. Gophish Configuration

**Sending Profile:**
```
Name: Mailgun

SMTP From: Security Team <security@mg.yourdomain.com>

Host: smtp.mailgun.org:587

Username: postmaster@mg.yourdomain.com

Password: [Your SMTP password]

☐ Ignore Certificate Errors: UNCHECKED
```

### DNS Records

```
# SPF
Type: TXT
Name: mg (or your subdomain)
Value: v=spf1 include:mailgun.org -all

# DKIM
Type: TXT
Name: smtp._domainkey.mg
Value: k=rsa; p=YOUR_PUBLIC_KEY...

# DMARC
Type: TXT
Name: _dmarc.mg
Value: v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com

# MX Records
Type: MX
Priority: 10
Value: mxa.mailgun.org

Type: MX
Priority: 10
Value: mxb.mailgun.org
```

---

## Postmark

**Best for:** Transactional emails, excellent deliverability

### Pricing
- **Free Trial:** 100 emails to test
- **Starter:** $10/month for 10,000 emails
- **Production:** Custom pricing

### Setup Steps

#### 1. Create Account & Server

```bash
# 1. Sign up at postmarkapp.com
# 2. Create a "Server" (SMTP endpoint)
# 3. Name it "Gophish"
```

#### 2. Verify Domain

```bash
# 1. Go to Servers → Your Server → Sender Signatures
# 2. Click "Add Domain"
# 3. Enter your domain
# 4. Add DNS records (DKIM, Return-Path)
# 5. Wait for verification
```

#### 3. Get SMTP Credentials

```bash
# 1. Go to Servers → Your Server → Settings
# 2. Find "SMTP" section
# 3. SMTP Token is your password
```

#### 4. Gophish Configuration

**Sending Profile:**
```
Name: Postmark

SMTP From: Security Team <security@yourdomain.com>

Host: smtp.postmarkapp.com:587

Username: [Your Server API Token]

Password: [Your Server API Token]
(same as username)

☐ Ignore Certificate Errors: UNCHECKED
```

### DNS Records

```
# Return-Path (required by Postmark)
Type: CNAME
Name: pm-bounces
Value: pm.mtasv.net

# DKIM
Type: TXT
Name: [provided by Postmark]
Value: [provided by Postmark]

# SPF
Type: TXT
Name: @
Value: v=spf1 include:spf.mtasv.net -all

# DMARC
Type: TXT
Name: _dmarc
Value: v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com
```

---

## Gmail / Google Workspace

**Best for:** Small-scale testing, internal simulations

### Pricing
- **Gmail (Free):** 500 emails/day limit
- **Google Workspace:** $6/user/month, 2000 emails/day

### Setup Steps

#### 1. Enable 2-Step Verification

```bash
# 1. Go to myaccount.google.com
# 2. Security → 2-Step Verification
# 3. Turn on
```

#### 2. Create App Password

```bash
# 1. Go to myaccount.google.com/apppasswords
# 2. Select app: "Mail"
# 3. Select device: "Other (Custom name)" → "Gophish"
# 4. Click "Generate"
# 5. Copy 16-character password
```

#### 3. Gophish Configuration

**Sending Profile:**
```
Name: Gmail

SMTP From: your-email@gmail.com

Host: smtp.gmail.com:587

Username: your-email@gmail.com

Password: [16-character app password]

☐ Ignore Certificate Errors: UNCHECKED
```

### Limitations

⚠️ **Important:**
- 500 emails/day limit (Gmail free)
- 2,000 emails/day limit (Workspace)
- May be flagged as bulk email
- Not recommended for production

### DNS Records

```
# If using custom domain with Google Workspace

# SPF
Type: TXT
Name: @
Value: v=spf1 include:_spf.google.com ~all

# DKIM (enable in Google Admin)
Type: TXT
Name: google._domainkey
Value: [provided by Google Admin]

# DMARC
Type: TXT
Name: _dmarc
Value: v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com
```

---

## Microsoft 365

**Best for:** Enterprise environments already using O365

### Pricing
- **Business Basic:** $6/user/month
- **Business Standard:** $12.50/user/month
- **Sending Limit:** 10,000 recipients/day

### Setup Steps

#### 1. Create Mailbox

```bash
# 1. Go to Microsoft 365 Admin Center
# 2. Users → Active users → Add a user
# 3. Create: security@yourdomain.com
# 4. Assign license
```

#### 2. Enable SMTP Authentication

```bash
# 1. Go to Exchange Admin Center
# 2. Recipients → Mailboxes
# 3. Select your mailbox
# 4. Mail flow settings → Edit
# 5. Enable "Authenticated SMTP"
```

#### 3. Gophish Configuration

**Sending Profile:**
```
Name: Microsoft 365

SMTP From: security@yourdomain.com

Host: smtp.office365.com:587

Username: security@yourdomain.com

Password: [Account password]

☐ Ignore Certificate Errors: UNCHECKED
```

### Modern Authentication (Recommended)

For better security, use OAuth 2.0:

```bash
# This requires additional configuration
# See: https://docs.microsoft.com/en-us/exchange/mail-flow-best-practices/how-to-set-up-a-multifunction-device-or-application-to-send-email-using-microsoft-365-or-office-365
```

### DNS Records

```
# SPF (if hosting with Microsoft)
Type: TXT
Name: @
Value: v=spf1 include:spf.protection.outlook.com -all

# DKIM (enable in Security & Compliance Center)
Type: CNAME
Name: selector1._domainkey
Value: selector1-yourdomain-com._domainkey.yourtenant.onmicrosoft.com

Type: CNAME
Name: selector2._domainkey
Value: selector2-yourdomain-com._domainkey.yourtenant.onmicrosoft.com

# DMARC
Type: TXT
Name: _dmarc
Value: v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com
```

---

## Self-Hosted Postfix

**Best for:** Full control, no usage limits, custom configuration

### Pricing
- **Server:** $5-20/month (VPS hosting)
- **Emails:** Unlimited

### Prerequisites

```bash
# Ubuntu/Debian server
# Root access
# Static IP address
# Domain name with DNS access
```

### Quick Setup

```bash
# 1. Update system
sudo apt-get update && sudo apt-get upgrade -y

# 2. Install Postfix
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y postfix

# 3. Install DKIM tools
sudo apt-get install -y opendkim opendkim-tools

# 4. Configure Postfix
sudo postconf -e 'myhostname = mail.yourdomain.com'
sudo postconf -e 'mydomain = yourdomain.com'
sudo postconf -e 'myorigin = $mydomain'
sudo postconf -e 'inet_interfaces = all'
sudo postconf -e 'inet_protocols = ipv4'

# 5. Enable SASL authentication
sudo apt-get install -y sasl2-bin libsasl2-modules
sudo postconf -e 'smtpd_sasl_type = dovecot'
sudo postconf -e 'smtpd_sasl_path = private/auth'
sudo postconf -e 'smtpd_sasl_auth_enable = yes'

# 6. Configure restrictions
sudo postconf -e 'smtpd_recipient_restrictions = permit_sasl_authenticated, permit_mynetworks, reject_unauth_destination'

# 7. Enable TLS
sudo postconf -e 'smtpd_tls_cert_file = /etc/ssl/certs/ssl-cert-snakeoil.pem'
sudo postconf -e 'smtpd_tls_key_file = /etc/ssl/private/ssl-cert-snakeoil.key'
sudo postconf -e 'smtpd_use_tls = yes'
sudo postconf -e 'smtp_tls_security_level = may'

# 8. Restart Postfix
sudo systemctl restart postfix
```

### Gophish Configuration

**Sending Profile:**
```
Name: Self-Hosted

SMTP From: security@yourdomain.com

Host: mail.yourdomain.com:587

Username: gophish@yourdomain.com

Password: [Your SMTP password]

☐ Ignore Certificate Errors: UNCHECKED (use proper SSL cert)
```

### See Full Guide

For complete Postfix setup with DKIM, SPF, SSL:
- See: `docs/EMAIL_DELIVERABILITY_GUIDE.md` → "SMTP Server Setup"

---

## Comparison Table

| Provider | Free Tier | Cost (10K emails) | Setup Time | Deliverability | Support |
|----------|-----------|-------------------|------------|----------------|---------|
| **Amazon SES** | 62K/mo (EC2) | $1/mo | 30 min | ⭐⭐⭐⭐⭐ | Docs only |
| **SendGrid** | 100/day | $15/mo | 15 min | ⭐⭐⭐⭐ | Email/Chat |
| **Mailgun** | 5K/mo trial | $35/mo | 20 min | ⭐⭐⭐⭐⭐ | Email |
| **Postmark** | 100 test | $10/mo | 10 min | ⭐⭐⭐⭐⭐ | Email/Chat |
| **Gmail** | 500/day | $6/user | 5 min | ⭐⭐⭐ | Limited |
| **Microsoft 365** | None | $6/user | 15 min | ⭐⭐⭐⭐ | Phone/Email |
| **Self-Hosted** | Unlimited | $10/mo VPS | 2-4 hours | ⭐⭐⭐⭐ | None |

### Recommendations

**For beginners:**
- 🥇 SendGrid (easiest setup, good free tier)
- 🥈 Postmark (excellent deliverability)

**For production:**
- 🥇 Amazon SES (best price/performance)
- 🥈 Mailgun (best features)

**For enterprise:**
- 🥇 Microsoft 365 (if already using)
- 🥈 Self-hosted Postfix (full control)

**For testing:**
- 🥇 Gmail (quick setup)
- 🥈 SendGrid free tier

---

## Testing Your Configuration

After setting up any provider:

### 1. Send Test Email in Gophish

```
1. Go to Sending Profiles
2. Select your profile
3. Click "Send Test Email"
4. Enter your email address
5. Check if it arrives in inbox (not spam)
```

### 2. Check Email Headers

```
1. Open received test email
2. View full headers (usually "Show original" or "View source")
3. Verify:
   ✓ SPF: pass
   ✓ DKIM: pass
   ✓ DMARC: pass
```

### 3. Use Mail-Tester

```bash
# 1. Go to https://www.mail-tester.com/
# 2. Copy the test email address
# 3. Send test email from Gophish
# 4. Check score (aim for 8+/10)
```

### 4. Test Multiple Providers

Send test emails to:
- Gmail
- Outlook/Hotmail
- Yahoo
- Your organization's email

Verify all reach inbox.

---

## Troubleshooting

### Authentication Failures

```
Error: 535 Authentication failed
```

**Solutions:**
- Double-check username/password
- For Gmail: Use app password, not account password
- For SendGrid: Username must be "apikey"
- For Postmark: Use Server API Token

### Connection Refused

```
Error: Connection refused on port 587
```

**Solutions:**
- Check firewall allows outbound port 587
- Try alternative ports: 25, 465, 2525
- Verify hostname is correct

### Emails Going to Spam

```
Emails delivered but in spam folder
```

**Solutions:**
- Run DNS checker: `python3 scripts/check_email_dns.py`
- Test with mail-tester.com
- Check SPF, DKIM, DMARC records
- Review email content for spam triggers
- See: `docs/EMAIL_DELIVERABILITY_GUIDE.md`

---

## Security Best Practices

1. **Use TLS/SSL:**
   - Always use port 587 (STARTTLS) or 465 (SSL)
   - Never send credentials in plain text

2. **Rotate Credentials:**
   - Change passwords/API keys every 90 days
   - Use different credentials per environment

3. **Limit Permissions:**
   - Use dedicated accounts for Gophish
   - Grant minimum required permissions

4. **Monitor Usage:**
   - Set up alerts for unusual sending patterns
   - Review logs regularly

5. **Secure Storage:**
   - Don't commit credentials to version control
   - Use environment variables or secure vaults

---

## Next Steps

1. **Choose your provider** based on your needs
2. **Set up DNS records** (SPF, DKIM, DMARC)
3. **Configure Gophish sending profile**
4. **Run DNS checker:** `python3 scripts/check_email_dns.py yourdomain.com`
5. **Send test emails** to multiple providers
6. **Check mail-tester.com** score
7. **Read full guide:** `docs/EMAIL_DELIVERABILITY_GUIDE.md`

---

**⚠️ Remember:** Only use for authorized security awareness training with proper approval.
