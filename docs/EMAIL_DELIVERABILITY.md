# Email Deliverability Guide for Gophish

This guide helps ensure your phishing simulation emails reach the inbox instead of spam folders.

## Quick Checklist

- [ ] Configure SPF record
- [ ] Configure DKIM signing
- [ ] Configure DMARC policy
- [ ] Set up reverse DNS (PTR record)
- [ ] Use proper email headers
- [ ] Warm up your sending IP
- [ ] Use a dedicated domain
- [ ] Monitor sender reputation

## 1. DNS Configuration

### SPF (Sender Policy Framework)

Add a TXT record to your domain's DNS:

```dns
v=spf1 ip4:YOUR_SERVER_IP include:_spf.google.com ~all
```

**Example:**
```dns
example.com.  TXT  "v=spf1 ip4:203.0.113.10 ~all"
```

**Testing:**
```bash
dig TXT example.com +short
nslookup -type=TXT example.com
```

### DKIM (DomainKeys Identified Mail)

#### Option 1: Using External SMTP Service
If using services like SendGrid, AWS SES, or Mailgun, they handle DKIM automatically.

#### Option 2: Self-Hosted DKIM

1. **Install OpenDKIM:**
   ```bash
   # Ubuntu/Debian
   sudo apt-get install opendkim opendkim-tools

   # CentOS/RHEL
   sudo yum install opendkim
   ```

2. **Generate DKIM keys:**
   ```bash
   sudo mkdir -p /etc/opendkim/keys/example.com
   sudo opendkim-genkey -D /etc/opendkim/keys/example.com/ -d example.com -s default
   sudo chown -R opendkim:opendkim /etc/opendkim
   ```

3. **Add DNS TXT record:**
   ```bash
   # View the public key
   cat /etc/opendkim/keys/example.com/default.txt
   ```

   Add to DNS:
   ```dns
   default._domainkey.example.com.  TXT  "v=DKIM1; k=rsa; p=YOUR_PUBLIC_KEY_HERE"
   ```

4. **Configure Postfix (if using):**
   ```bash
   # /etc/postfix/main.cf
   milter_default_action = accept
   milter_protocol = 6
   smtpd_milters = inet:localhost:8891
   non_smtpd_milters = inet:localhost:8891
   ```

#### Option 3: Using Gophish with DKIM via Custom Headers

For basic DKIM support through your SMTP relay, configure custom headers in Gophish SMTP profile.

### DMARC (Domain-based Message Authentication)

Add a TXT record for DMARC:

```dns
_dmarc.example.com.  TXT  "v=DMARC1; p=quarantine; rua=mailto:dmarc@example.com; pct=100"
```

**DMARC Policies:**
- `p=none` - Monitor only (recommended for testing)
- `p=quarantine` - Send to spam if fails
- `p=reject` - Reject if fails

**Progressive rollout:**
```dns
# Week 1: Monitor
"v=DMARC1; p=none; rua=mailto:dmarc@example.com"

# Week 2-4: Quarantine 25%
"v=DMARC1; p=quarantine; pct=25; rua=mailto:dmarc@example.com"

# Month 2+: Quarantine 100%
"v=DMARC1; p=quarantine; pct=100; rua=mailto:dmarc@example.com"
```

### Reverse DNS (PTR Record)

Ensure your sending IP has a PTR record pointing to your sending domain:

```bash
# Check current PTR
dig -x YOUR_IP_ADDRESS +short
host YOUR_IP_ADDRESS

# Should return something like:
mail.example.com.
```

**To set up PTR:** Contact your hosting provider or cloud provider (AWS, GCP, Azure, etc.)

## 2. Gophish SMTP Configuration

### Required Headers

In your Gophish SMTP profile, add these custom headers:

```json
{
  "name": "Production SMTP",
  "host": "smtp.example.com:587",
  "from_address": "security@example.com",
  "headers": [
    {
      "key": "List-Unsubscribe",
      "value": "<mailto:unsubscribe@example.com?subject=unsubscribe>"
    },
    {
      "key": "Precedence",
      "value": "bulk"
    },
    {
      "key": "X-Auto-Response-Suppress",
      "value": "OOF, AutoReply"
    },
    {
      "key": "Return-Path",
      "value": "<bounce@example.com>"
    }
  ]
}
```

### Recommended Headers for Better Deliverability

```json
{
  "headers": [
    {
      "key": "List-Unsubscribe",
      "value": "<mailto:unsubscribe@example.com>"
    },
    {
      "key": "List-Unsubscribe-Post",
      "value": "List-Unsubscribe=One-Click"
    },
    {
      "key": "Precedence",
      "value": "bulk"
    },
    {
      "key": "X-Priority",
      "value": "3"
    },
    {
      "key": "Importance",
      "value": "Normal"
    }
  ]
}
```

## 3. Content Best Practices

### Avoid Spam Triggers

❌ **Avoid:**
- ALL CAPS SUBJECT LINES
- Excessive exclamation marks!!!
- Phrases like "Click here now", "Free money", "Act now"
- Excessive use of images with little text
- Large attachments
- Shortened URLs (use full URLs)
- Multiple link redirects

✅ **Use:**
- Professional, business-like language
- Clear, descriptive subject lines
- Balanced text-to-image ratio (60% text, 40% images)
- Proper HTML formatting
- Full, descriptive URLs
- Alt text for images

### HTML Best Practices

```html
<!-- Good HTML structure -->
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Email Title</title>
</head>
<body>
    <table width="100%" cellpadding="0" cellspacing="0">
        <tr>
            <td align="center">
                <!-- Content here -->
            </td>
        </tr>
    </table>
</body>
</html>
```

### Text-to-HTML Ratio

Always include both HTML and plain text versions. Gophish supports this in templates:

```
Subject: {{.FirstName}}, Action Required: Security Update

Text Version:
Hello {{.FirstName}},

We need you to verify your account...

HTML Version:
<html>
<body>
    <p>Hello {{.FirstName}},</p>
    <p>We need you to verify your account...</p>
</body>
</html>
```

## 4. IP Reputation & Warm-up

### IP Warm-up Schedule

If using a new IP address, gradually increase sending volume:

| Day | Emails | Notes |
|-----|--------|-------|
| 1   | 50     | Monitor bounce rates |
| 2   | 100    | Check spam complaints |
| 3   | 250    | Verify deliverability |
| 4   | 500    | Continue monitoring |
| 7   | 1,000  | Increase if metrics good |
| 14  | 5,000  | Full volume |

### Monitor Metrics

- **Bounce rate:** Should be < 5%
- **Spam complaint rate:** Should be < 0.1%
- **Open rate:** Industry average 15-25%

### Check Your Sender Reputation

```bash
# Check IP reputation
# Visit these sites:
https://www.senderscore.org/
https://www.senderbase.org/
https://mxtoolbox.com/blacklists.aspx

# Check domain reputation
https://postmaster.google.com/
https://postmaster.yahoo.com/
https://sendersupport.olc.protection.outlook.com/
```

## 5. SMTP Service Providers (Recommended)

For better deliverability, consider using established SMTP services:

### AWS SES (Simple Email Service)
- **Pros:** Cheap, reliable, good reputation
- **Cons:** Requires verification, initial sandbox limits
- **Setup:** https://aws.amazon.com/ses/

```json
{
  "host": "email-smtp.us-east-1.amazonaws.com:587",
  "username": "YOUR_SMTP_USERNAME",
  "password": "YOUR_SMTP_PASSWORD",
  "from_address": "security@example.com"
}
```

### SendGrid
- **Pros:** Easy setup, good dashboard, reliable
- **Cons:** Can be expensive at scale
- **Setup:** https://sendgrid.com/

### Mailgun
- **Pros:** Developer-friendly, good API
- **Cons:** Pricing varies

### Postmark
- **Pros:** Excellent deliverability, transactional focus
- **Cons:** More expensive

## 6. Testing Email Deliverability

### Mail-Tester.com
1. Send a test email to the address provided by https://www.mail-tester.com/
2. Check your score (aim for 9/10 or higher)
3. Review and fix any issues

### GlockApps / Email on Acid
- Comprehensive deliverability testing
- Shows inbox placement across providers
- Identifies spam triggers

### Manual Testing
Send test emails to:
- Gmail
- Outlook/Office 365
- Yahoo Mail
- Your corporate email system

Check:
- Inbox vs Spam placement
- Authentication headers (View > Show Original in Gmail)
- DKIM/SPF/DMARC pass status

## 7. Troubleshooting Common Issues

### Emails Going to Spam

**Check SPF/DKIM/DMARC:**
```bash
# Gmail: View > Show Original
# Look for:
spf=pass
dkim=pass
dmarc=pass
```

**Common fixes:**
1. Verify DNS records are correct
2. Check IP is not blacklisted
3. Improve content quality
4. Add List-Unsubscribe header
5. Warm up IP if new

### Bounce Backs

**Hard bounces (permanent):**
- Invalid email addresses
- Domain doesn't exist
- Remove from list immediately

**Soft bounces (temporary):**
- Mailbox full
- Server temporarily unavailable
- Retry later

### Authentication Failures

**SPF Failures:**
```bash
# Check SPF
dig TXT example.com +short | grep spf
# Ensure your sending IP is included
```

**DKIM Failures:**
```bash
# Check DKIM record
dig TXT default._domainkey.example.com +short
# Ensure public key matches private key
```

## 8. Advanced Configuration

### Multiple Sending Domains

Use different domains for different campaign types:
- `security.example.com` - Security training
- `hr.example.com` - HR phishing tests
- `it.example.com` - IT department tests

### Dedicated IP Pool

For high-volume sending:
- Request dedicated IPs from your provider
- Warm up each IP separately
- Use different IPs for different email types

### Feedback Loops

Register for feedback loops with major providers:
- **Gmail:** https://postmaster.google.com/
- **Microsoft:** https://postmaster.live.com/
- **Yahoo:** https://help.yahoo.com/kb/postmaster/

## 9. Monitoring & Maintenance

### Regular Checks

- Weekly: Check blacklist status
- Weekly: Review bounce/complaint rates
- Monthly: Audit DNS records
- Monthly: Review sender scores
- Quarterly: Rotate DKIM keys

### Automation Script

```bash
#!/bin/bash
# check-email-config.sh

DOMAIN="example.com"
SENDING_IP="203.0.113.10"

echo "Checking SPF..."
dig TXT $DOMAIN +short | grep spf

echo "Checking DKIM..."
dig TXT default._domainkey.$DOMAIN +short

echo "Checking DMARC..."
dig TXT _dmarc.$DOMAIN +short

echo "Checking Reverse DNS..."
dig -x $SENDING_IP +short

echo "Checking Blacklists..."
curl -s https://api.mxtoolbox.com/api/v1/Lookup/blacklist/$SENDING_IP
```

## 10. Compliance & Legal

### CAN-SPAM Requirements
- Honor opt-out requests within 10 days
- Include physical mailing address
- Don't use deceptive subject lines
- Label commercial messages

### GDPR Considerations
- Document consent for phishing simulations
- Provide data handling information
- Allow opt-out mechanisms
- Maintain records

### Internal Policy
- Get written authorization for simulations
- Notify stakeholders appropriately
- Document campaigns
- Have incident response plan

## Resources

- [Google Postmaster Tools](https://postmaster.google.com/)
- [Microsoft SNDS](https://sendersupport.olc.protection.outlook.com/snds/)
- [DMARC.org](https://dmarc.org/)
- [MXToolbox](https://mxtoolbox.com/)
- [Mail-tester](https://www.mail-tester.com/)
- [Return Path](https://returnpath.com/)

## Support

For Gophish-specific questions:
- GitHub: https://github.com/gophish/gophish
- Documentation: https://docs.getgophish.com/

For deliverability issues:
- Consult your SMTP provider's documentation
- Check provider-specific postmaster tools
- Consider hiring an email deliverability consultant
