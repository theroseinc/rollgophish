# Email Deliverability Guide for Phishing Simulations

Complete guide to ensure your phishing simulation emails reach the inbox instead of spam folders.

## Table of Contents

1. [Overview](#overview)
2. [DNS Configuration](#dns-configuration)
3. [SMTP Server Setup](#smtp-server-setup)
4. [Gophish Configuration](#gophish-configuration)
5. [Email Content Optimization](#email-content-optimization)
6. [Domain Reputation Management](#domain-reputation-management)
7. [Testing & Monitoring](#testing--monitoring)
8. [Troubleshooting](#troubleshooting)

---

## Overview

### Why Emails Go to Spam

Email providers use multiple factors to determine if emails are legitimate:

1. **Authentication** - SPF, DKIM, DMARC records
2. **Reputation** - Sender IP and domain reputation
3. **Content** - Spam trigger words, suspicious links
4. **Engagement** - How recipients interact with emails
5. **Technical** - Proper headers, valid HTML, no broken links

### Success Metrics

- **Inbox placement rate:** Target 90%+ for internal simulations
- **Spam rate:** Keep below 5%
- **Bounce rate:** Keep below 2%

---

## DNS Configuration

### Required DNS Records

#### 1. SPF (Sender Policy Framework)

**What it does:** Specifies which mail servers can send email for your domain.

**DNS Record Type:** TXT

**Example:**
```
Type: TXT
Name: @
Value: v=spf1 ip4:YOUR_SERVER_IP include:_spf.google.com ~all
TTL: 3600
```

**For Gophish server at 203.0.113.10:**
```
v=spf1 ip4:203.0.113.10 -all
```

**Multiple IPs:**
```
v=spf1 ip4:203.0.113.10 ip4:203.0.113.11 -all
```

**SPF Mechanisms:**
- `ip4:` - Authorize specific IPv4 address
- `include:` - Include another domain's SPF record
- `a` - Authorize domain's A record
- `mx` - Authorize domain's MX records
- `-all` - Hard fail (strict, recommended)
- `~all` - Soft fail (lenient)

#### 2. DKIM (DomainKeys Identified Mail)

**What it does:** Cryptographically signs emails to verify they haven't been tampered with.

**Setup Steps:**

1. **Generate DKIM keys:**
```bash
# Install opendkim
sudo apt-get install opendkim opendkim-tools

# Generate keys
sudo mkdir -p /etc/opendkim/keys/yourdomain.com
sudo opendkim-genkey -D /etc/opendkim/keys/yourdomain.com/ -d yourdomain.com -s default
```

2. **Add DNS Record:**
```
Type: TXT
Name: default._domainkey
Value: v=DKIM1; k=rsa; p=YOUR_PUBLIC_KEY_HERE
TTL: 3600
```

3. **Configure your mail server** with the private key (see SMTP section)

#### 3. DMARC (Domain-based Message Authentication)

**What it does:** Tells receiving servers what to do with emails that fail SPF/DKIM checks.

**DNS Record:**
```
Type: TXT
Name: _dmarc
Value: v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com; ruf=mailto:dmarc@yourdomain.com; pct=100
TTL: 3600
```

**DMARC Policies:**
- `p=none` - Monitor only (start here)
- `p=quarantine` - Send to spam if fails
- `p=reject` - Reject if fails (strictest)

**Full Example:**
```
v=DMARC1; p=quarantine; rua=mailto:dmarc-reports@yourdomain.com; ruf=mailto:dmarc-failures@yourdomain.com; sp=quarantine; adkim=r; aspf=r; pct=100; fo=1
```

#### 4. Reverse DNS (PTR Record)

**What it does:** Maps your server's IP address back to your domain name.

**Setup:** Contact your hosting provider or configure in server control panel.

**Verify:**
```bash
dig -x YOUR_SERVER_IP +short
```

Should return: `mail.yourdomain.com`

**Example PTR Record:**
```
IP: 203.0.113.10
PTR: mail.phishsim.yourdomain.com
```

### DNS Validation Commands

**Check SPF:**
```bash
dig TXT yourdomain.com +short
```

**Check DKIM:**
```bash
dig TXT default._domainkey.yourdomain.com +short
```

**Check DMARC:**
```bash
dig TXT _dmarc.yourdomain.com +short
```

**Check Reverse DNS:**
```bash
dig -x YOUR_SERVER_IP +short
```

---

## SMTP Server Setup

### Option 1: Use Dedicated SMTP Service (Recommended for Beginners)

**Pros:** Easy setup, good reputation, high deliverability
**Cons:** Costs money, potential usage limits

**Recommended Services:**
1. **Amazon SES** - $0.10 per 1,000 emails
2. **SendGrid** - Free tier: 100 emails/day
3. **Mailgun** - Free tier: 5,000 emails/month
4. **Postmark** - $10/month for 10,000 emails

**Example: Amazon SES Configuration**

```python
# In Gophish Sending Profile
SMTP From: noreply@yourdomain.com
Host: email-smtp.us-east-1.amazonaws.com:587
Username: YOUR_SES_SMTP_USERNAME
Password: YOUR_SES_SMTP_PASSWORD
```

### Option 2: Self-Hosted SMTP Server

**Pros:** Full control, no usage limits
**Cons:** Complex setup, requires maintenance

#### Installing Postfix (Ubuntu/Debian)

```bash
# Update system
sudo apt-get update

# Install Postfix
sudo apt-get install postfix mailutils

# During installation:
# - Select "Internet Site"
# - Enter your domain name: yourdomain.com
```

#### Postfix Configuration (`/etc/postfix/main.cf`)

```bash
# Basic configuration
myhostname = mail.yourdomain.com
mydomain = yourdomain.com
myorigin = $mydomain
inet_interfaces = all
inet_protocols = ipv4

# TLS/SSL settings
smtpd_tls_cert_file = /etc/ssl/certs/mail.crt
smtpd_tls_key_file = /etc/ssl/private/mail.key
smtpd_use_tls = yes
smtpd_tls_auth_only = yes
smtp_tls_security_level = may
smtpd_tls_security_level = may

# Authentication
smtpd_sasl_type = dovecot
smtpd_sasl_path = private/auth
smtpd_sasl_auth_enable = yes

# Restrictions
smtpd_recipient_restrictions =
    permit_sasl_authenticated,
    permit_mynetworks,
    reject_unauth_destination

# Rate limiting (prevent being flagged as spam)
default_destination_rate_delay = 1s
default_destination_recipient_limit = 5
```

#### DKIM Setup with Postfix

```bash
# Install opendkim
sudo apt-get install opendkim opendkim-tools

# Configure opendkim (/etc/opendkim.conf)
cat <<EOF | sudo tee /etc/opendkim.conf
AutoRestart             Yes
AutoRestartRate         10/1h
UMask                   002
Syslog                  yes
SyslogSuccess           Yes
LogWhy                  Yes

Canonicalization        relaxed/simple
ExternalIgnoreList      refile:/etc/opendkim/TrustedHosts
InternalHosts           refile:/etc/opendkim/TrustedHosts
KeyTable                refile:/etc/opendkim/KeyTable
SigningTable            refile:/etc/opendkim/SigningTable

Mode                    sv
PidFile                 /var/run/opendkim/opendkim.pid
SignatureAlgorithm      rsa-sha256

UserID                  opendkim:opendkim

Socket                  inet:12301@localhost
EOF

# Create trusted hosts
sudo mkdir -p /etc/opendkim
echo "127.0.0.1
localhost
*.yourdomain.com" | sudo tee /etc/opendkim/TrustedHosts

# Create key table
echo "default._domainkey.yourdomain.com yourdomain.com:default:/etc/opendkim/keys/yourdomain.com/default.private" | sudo tee /etc/opendkim/KeyTable

# Create signing table
echo "*@yourdomain.com default._domainkey.yourdomain.com" | sudo tee /etc/opendkim/SigningTable

# Generate DKIM keys
sudo mkdir -p /etc/opendkim/keys/yourdomain.com
sudo opendkim-genkey -D /etc/opendkim/keys/yourdomain.com/ -d yourdomain.com -s default
sudo chown -R opendkim:opendkim /etc/opendkim/keys

# Get public key for DNS
sudo cat /etc/opendkim/keys/yourdomain.com/default.txt

# Configure Postfix to use DKIM
echo "
# DKIM
milter_protocol = 6
milter_default_action = accept
smtpd_milters = inet:localhost:12301
non_smtpd_milters = inet:localhost:12301
" | sudo tee -a /etc/postfix/main.cf

# Restart services
sudo systemctl restart opendkim
sudo systemctl restart postfix
```

#### SSL/TLS Certificate Setup

**Option A: Let's Encrypt (Free)**
```bash
# Install certbot
sudo apt-get install certbot

# Get certificate
sudo certbot certonly --standalone -d mail.yourdomain.com

# Certificates will be at:
# /etc/letsencrypt/live/mail.yourdomain.com/fullchain.pem
# /etc/letsencrypt/live/mail.yourdomain.com/privkey.pem

# Update Postfix config
sudo postconf -e 'smtpd_tls_cert_file = /etc/letsencrypt/live/mail.yourdomain.com/fullchain.pem'
sudo postconf -e 'smtpd_tls_key_file = /etc/letsencrypt/live/mail.yourdomain.com/privkey.pem'

# Restart Postfix
sudo systemctl restart postfix
```

### Testing SMTP Server

```bash
# Test sending email
echo "Test email body" | mail -s "Test Subject" test@example.com

# Check mail logs
sudo tail -f /var/log/mail.log

# Test SMTP connection
telnet mail.yourdomain.com 25
```

---

## Gophish Configuration

### Creating a Sending Profile

1. **Log into Gophish** admin panel
2. **Navigate to:** Sending Profiles
3. **Click:** New Profile

#### Example Configuration

**Name:** Production SMTP

**SMTP Server Configuration:**

**For Amazon SES:**
```
SMTP From: Security Team <security@yourdomain.com>
Host: email-smtp.us-east-1.amazonaws.com:587
Username: [Your SES SMTP Username]
Password: [Your SES SMTP Password]
```

**For Self-Hosted Postfix:**
```
SMTP From: Security Awareness <awareness@yourdomain.com>
Host: mail.yourdomain.com:587
Username: gophish@yourdomain.com
Password: [Your SMTP Password]
```

**Important Settings:**
- ✅ **Ignore Certificate Errors:** Only check if using self-signed certs (NOT recommended for production)
- ✅ **Send Test Email:** Always test before launching campaign

### Email Headers Configuration

**Custom Headers** (optional, in Gophish sending profile):

```
X-Mailer: Microsoft Outlook 16.0
X-Priority: 1
Importance: High
X-MSMail-Priority: High
```

**Avoid suspicious headers:**
- ❌ X-Gophish
- ❌ X-Phishing-Test
- ❌ X-Security-Simulation

### Sender Email Best Practices

**Good sender addresses:**
- ✅ `security@yourdomain.com`
- ✅ `it-support@yourdomain.com`
- ✅ `no-reply@yourdomain.com`
- ✅ `admin@yourdomain.com`

**Bad sender addresses:**
- ❌ `phishing@yourdomain.com`
- ❌ `test@yourdomain.com`
- ❌ `noreply@suspicious-domain.com`

---

## Email Content Optimization

### Avoid Spam Trigger Words

**High-risk words to avoid or minimize:**

**Financial:**
- ❌ "Free money", "Cash bonus", "Prize"
- ❌ "Click here now", "Act now", "Limited time"
- ❌ "100% free", "Guarantee"

**Urgency/Pressure:**
- ⚠️ Use sparingly: "Urgent", "Immediate action"
- ⚠️ "Your account will be closed"
- ⚠️ "Verify immediately"

**Safe alternatives:**
- ✅ "Please review" instead of "Act now"
- ✅ "Action required" instead of "Urgent action"
- ✅ "Security notification" instead of "Warning"

### HTML Email Best Practices

**1. Clean HTML:**
```html
<!-- GOOD: Clean, table-based layout -->
<table width="600" cellpadding="0" cellspacing="0">
    <tr>
        <td style="padding: 20px;">
            <p>Clean content here</p>
        </td>
    </tr>
</table>

<!-- BAD: Complex nested divs, external CSS -->
<div class="container">
    <div class="wrapper">...</div>
</div>
```

**2. Image-to-Text Ratio:**
- ✅ Keep images < 40% of email content
- ✅ Always include ALT text
- ✅ Don't use images for important text

**3. Link Best Practices:**
- ✅ Use HTTPS links only
- ✅ Match link text to destination
- ✅ Avoid URL shorteners
- ❌ Don't use suspicious domains

**4. Include Plain Text Version:**
Gophish automatically includes this, but customize it:
```
In templates, set:
"text": "Clean plain text version of your email"
```

### Tracking Pixel Optimization

**Gophish {{.Tracker}} generates:**
```html
<img src="https://your-gophish.com/track?rid=ABC123" style="display:none;">
```

**Best placement:**
```html
<!-- At the very end of email body, before </body> -->
{{.Tracker}}
</body>
</html>
```

### Link Formatting

**Format tracking URLs properly:**

**Bad:**
```html
<a href="{{.URL}}">Click here</a>
```

**Good:**
```html
<a href="{{.URL}}" style="color: #0066cc; text-decoration: none;">
    Review your account security settings
</a>
```

---

## Domain Reputation Management

### Warming Up Your Domain/IP

**Week 1:** 50 emails/day
**Week 2:** 100 emails/day
**Week 3:** 250 emails/day
**Week 4:** 500 emails/day
**Week 5+:** Full volume

**Warming up script:**
```bash
# Example: Gradual volume increase
# Day 1-7: 50/day
# Day 8-14: 100/day
# Day 15-21: 250/day

# In Gophish, schedule campaigns with increasing recipient counts
```

### Monitor Sender Reputation

**Check your IP reputation:**

1. **Sender Score:** https://www.senderscore.org/
2. **Google Postmaster Tools:** https://postmaster.google.com/
3. **Microsoft SNDS:** https://sendersupport.olc.protection.outlook.com/snds/
4. **Talos Intelligence:** https://talosintelligence.com/reputation_center

**Maintain good reputation:**
- ✅ Keep bounce rate < 2%
- ✅ Keep spam complaint rate < 0.1%
- ✅ Remove invalid email addresses immediately
- ✅ Honor opt-out requests
- ✅ Send consistently (no sudden volume spikes)

### Domain Selection Strategy

**Option 1: Use subdomain (Recommended)**
```
Main domain: company.com
Email domain: security-awareness.company.com
```

**Pros:**
- Protects main domain reputation
- Easy to isolate issues
- Can reset if reputation damaged

**Option 2: Separate domain**
```
Main domain: company.com
Email domain: company-security.com
```

**Pros:**
- Complete isolation
- Professional appearance
- No impact on main domain

---

## Testing & Monitoring

### Pre-Campaign Testing

#### 1. Mail-Tester.com

```bash
# Get your test email address from https://www.mail-tester.com/
# Send test email from Gophish to: test-xxxxx@srv1.mail-tester.com

# Check score (aim for 8+/10)
```

**What it checks:**
- SPF, DKIM, DMARC authentication
- Spam score
- Email formatting
- Blacklist status

#### 2. GlockApps

**URL:** https://glockapps.com/

**Features:**
- Tests inbox placement across providers
- Spam filter testing
- Authentication validation

#### 3. Manual Testing

**Test with major providers:**

```python
# Create test campaign with these addresses:
test_emails = [
    "yourtest@gmail.com",
    "yourtest@outlook.com",
    "yourtest@yahoo.com",
    "yourtest@protonmail.com"
]
```

**Check:**
- ✅ Arrives in inbox (not spam)
- ✅ Images load correctly
- ✅ Links work
- ✅ Authentication passes
- ✅ Renders correctly on mobile

### Monitoring Tools

#### 1. DMARC Reports

**Aggregate reports (RUA):**
- Sent daily by email providers
- Shows authentication results
- Identifies delivery issues

**Parse DMARC reports:**
```bash
# Use service like:
# - https://dmarc.postmarkapp.com/
# - https://dmarcian.com/
# - https://mxtoolbox.com/dmarc.aspx
```

#### 2. Email Logs

**Monitor Postfix logs:**
```bash
# Real-time monitoring
sudo tail -f /var/log/mail.log

# Search for specific recipient
sudo grep "recipient@example.com" /var/log/mail.log

# Check for bounces
sudo grep "bounced" /var/log/mail.log

# Check for deferrals (temporary failures)
sudo grep "deferred" /var/log/mail.log
```

#### 3. Gophish Analytics

**In Gophish dashboard:**
- Email Sent count
- Email Opened count
- Clicked Link count
- Submitted Data count
- Email Reported count

**Low open rates may indicate spam filtering:**
- < 50% opens = Check spam folders
- < 20% opens = Likely spam filtered

### Deliverability Metrics

**Track these metrics per campaign:**

| Metric | Formula | Target |
|--------|---------|--------|
| Delivered | (Sent - Bounced) / Sent × 100% | > 98% |
| Inbox Rate | Opened / Delivered × 100% | > 90% |
| Open Rate | Opened / Delivered × 100% | > 70% |
| Click Rate | Clicked / Opened × 100% | Varies |
| Bounce Rate | Bounced / Sent × 100% | < 2% |
| Spam Rate | Spam Reports / Delivered × 100% | < 0.1% |

---

## Troubleshooting

### Issue: Emails Going to Spam

**Diagnosis checklist:**

1. **Check DNS records:**
```bash
# SPF
dig TXT yourdomain.com +short | grep spf

# DKIM
dig TXT default._domainkey.yourdomain.com +short

# DMARC
dig TXT _dmarc.yourdomain.com +short

# Reverse DNS
dig -x YOUR_IP +short
```

2. **Test with mail-tester.com**
   - Send test email
   - Check score (must be 8+/10)
   - Fix all reported issues

3. **Check email content:**
   - Remove spam trigger words
   - Reduce exclamation marks
   - Add more text, fewer images
   - Fix broken links

4. **Verify authentication:**
```bash
# Check email headers in spam folder
# Look for: Authentication-Results header

# Should see:
# spf=pass
# dkim=pass
# dmarc=pass
```

### Issue: High Bounce Rate

**Causes & Solutions:**

1. **Hard bounces (permanent):**
   - Invalid email addresses
   - **Solution:** Clean email list, validate addresses

2. **Soft bounces (temporary):**
   - Mailbox full
   - Server temporarily unavailable
   - **Solution:** Retry after 24-48 hours

**Email validation service:**
```python
# Use services like:
# - https://www.zerobounce.net/
# - https://hunter.io/email-verifier
# - https://www.emaillistverify.com/
```

### Issue: SPF/DKIM/DMARC Failures

**SPF fails:**
```bash
# Verify SPF record exists
dig TXT yourdomain.com +short

# Check if your server IP is included
# Should contain: ip4:YOUR_SERVER_IP

# Fix: Update SPF record to include server IP
```

**DKIM fails:**
```bash
# Verify DKIM record
dig TXT default._domainkey.yourdomain.com +short

# Check DKIM signing is working
sudo grep -i dkim /var/log/mail.log

# Fix: Regenerate DKIM keys, update DNS
```

**DMARC fails:**
```bash
# Verify DMARC record
dig TXT _dmarc.yourdomain.com +short

# Check DMARC reports
# Fix: Adjust DMARC policy, ensure SPF/DKIM pass
```

### Issue: Blocked by Email Provider

**Gmail blocking:**
- **Error:** "550-5.7.1 This message does not have authentication information"
- **Solution:** Configure SPF, DKIM, DMARC properly

**Microsoft/Outlook blocking:**
- **Error:** "550 5.7.1 Service unavailable; Client host blocked"
- **Solution:**
  - Check https://sender.office.com/
  - Submit delist request if blocked
  - Fix authentication issues

**Yahoo blocking:**
- **Error:** "421 4.7.0 [TSS04] Messages temporarily deferred"
- **Solution:**
  - Slow down sending rate
  - Improve content quality
  - Ensure authentication passes

### Issue: Low Engagement

**If open rates < 50%:**

1. **Check spam placement:**
   - Manually check if emails in spam folder
   - Ask recipients to check spam

2. **Improve sender name:**
   ```
   Bad:  noreply@company.com
   Good: Security Team <security@company.com>
   ```

3. **Improve subject line:**
   ```
   Bad:  "URGENT ACTION REQUIRED!!!"
   Good: "Security notification for your account"
   ```

4. **Send during business hours:**
   - Best: Tuesday-Thursday, 10 AM - 2 PM
   - Avoid: Weekends, early morning, late evening

---

## Best Practices Summary

### ✅ DO:

1. **Configure authentication:**
   - Set up SPF, DKIM, DMARC
   - Use valid SSL/TLS certificates
   - Configure reverse DNS

2. **Warm up your domain:**
   - Start with small volumes
   - Gradually increase over 4+ weeks
   - Maintain consistent sending patterns

3. **Monitor reputation:**
   - Check sender scores regularly
   - Review DMARC reports
   - Monitor bounce/spam rates

4. **Test before launching:**
   - Use mail-tester.com
   - Send to multiple providers
   - Verify inbox placement

5. **Maintain list hygiene:**
   - Remove bounces immediately
   - Validate email addresses
   - Honor opt-outs

### ❌ DON'T:

1. **Don't use suspicious content:**
   - Avoid spam trigger words
   - No excessive capitalization
   - No too many exclamation marks!!!

2. **Don't send too fast:**
   - No sudden volume spikes
   - Limit to 500-1000/hour initially
   - Spread campaigns over time

3. **Don't skip authentication:**
   - Never send without SPF
   - Always configure DKIM
   - Don't ignore DMARC reports

4. **Don't use poor infrastructure:**
   - Avoid shared hosting for SMTP
   - Don't use blacklisted IPs
   - No self-signed certificates in production

5. **Don't ignore metrics:**
   - Track deliverability rates
   - Monitor inbox placement
   - Review recipient feedback

---

## Quick Setup Checklist

### Minimum Requirements (1-2 hours)

- [ ] Purchase domain for phishing simulations
- [ ] Configure DNS A record for mail server
- [ ] Set up SPF record
- [ ] Set up basic DMARC record (p=none)
- [ ] Use reputable SMTP service (Amazon SES/SendGrid)
- [ ] Create Gophish sending profile
- [ ] Send test emails to mail-tester.com
- [ ] Achieve 8+/10 score
- [ ] Test with Gmail, Outlook, Yahoo

### Recommended Setup (1 day)

- [ ] All minimum requirements
- [ ] Configure DKIM signing
- [ ] Set up reverse DNS (PTR)
- [ ] Set up DMARC with monitoring (p=quarantine)
- [ ] Configure SSL/TLS certificates
- [ ] Set up DMARC report monitoring
- [ ] Create dedicated sending subdomain
- [ ] Warm up domain (2-4 weeks)
- [ ] Test inbox placement with GlockApps
- [ ] Configure monitoring and logging

### Enterprise Setup (1 week)

- [ ] All recommended requirements
- [ ] Self-hosted SMTP server with Postfix
- [ ] Advanced DKIM configuration
- [ ] Strict DMARC policy (p=reject)
- [ ] Email authentication monitoring
- [ ] Automated deliverability testing
- [ ] IP reputation management
- [ ] Dedicated IP addresses
- [ ] Geographic distribution (if needed)
- [ ] 24/7 monitoring and alerting

---

## Additional Resources

### Tools & Services

**Email Testing:**
- https://www.mail-tester.com/ - Free email spam checker
- https://glockapps.com/ - Inbox placement testing
- https://mxtoolbox.com/ - DNS and email diagnostics

**DNS Tools:**
- https://dnschecker.org/ - DNS propagation checker
- https://mxtoolbox.com/SuperTool.aspx - All-in-one email DNS tool

**Reputation Monitoring:**
- https://www.senderscore.org/ - IP reputation score
- https://postmaster.google.com/ - Gmail postmaster tools
- https://talosintelligence.com/ - IP/domain reputation

**DMARC Monitoring:**
- https://dmarc.postmarkapp.com/ - Free DMARC report parser
- https://dmarcian.com/ - DMARC analytics
- https://mxtoolbox.com/dmarc.aspx - DMARC checker

### Documentation

- **SPF:** https://www.rfc-editor.org/rfc/rfc7208
- **DKIM:** https://www.rfc-editor.org/rfc/rfc6376
- **DMARC:** https://dmarc.org/overview/
- **Postfix:** http://www.postfix.org/documentation.html
- **Gophish:** https://docs.getgophish.com/

---

## Support

For issues or questions:
1. Check this documentation
2. Run the DNS checker script: `python3 scripts/check_email_dns.py`
3. Review Gophish logs
4. Test with mail-tester.com
5. Consult Gophish documentation

---

**⚠️ Remember:** These configurations are for authorized security awareness training only. Ensure you have proper authorization before launching phishing simulations.
