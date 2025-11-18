# Email Deliverability Quick Start

## 🚀 Quick Setup (5 minutes)

### 1. Check Your Current Configuration

```bash
cd scripts
./check_email_config.sh
```

This will check:
- ✓ SPF records
- ✓ DKIM configuration
- ✓ DMARC policy
- ✓ Reverse DNS
- ✓ Blacklist status

### 2. Fix DNS Records

Based on the checker output, add these DNS records:

**SPF (Required):**
```
Type: TXT
Name: @
Value: v=spf1 ip4:YOUR_SERVER_IP ~all
```

**DKIM (Highly Recommended):**
```
Type: TXT
Name: default._domainkey
Value: v=DKIM1; k=rsa; p=YOUR_PUBLIC_KEY
```

**DMARC (Recommended):**
```
Type: TXT
Name: _dmarc
Value: v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com
```

### 3. Configure Gophish SMTP Profile

In Gophish web UI, add these headers to your SMTP profile:

```json
{
  "headers": [
    {
      "key": "List-Unsubscribe",
      "value": "<mailto:unsubscribe@yourdomain.com>"
    },
    {
      "key": "List-Unsubscribe-Post",
      "value": "List-Unsubscribe=One-Click"
    },
    {
      "key": "Precedence",
      "value": "bulk"
    }
  ]
}
```

See `docs/smtp-profile-examples.json` for more examples.

### 4. Test Your Setup

1. Send test email to: https://www.mail-tester.com/
2. Check your score (aim for 9/10 or higher)
3. Review authentication results

## 📊 Using External SMTP Services (Easiest)

For best results, use a professional SMTP service:

### AWS SES (Recommended)
```
Host: email-smtp.us-east-1.amazonaws.com:587
Cost: $0.10 per 1,000 emails
Setup time: 15 minutes
```

### SendGrid
```
Host: smtp.sendgrid.net:587
Cost: Free tier available (100/day)
Setup time: 5 minutes
```

### Mailgun
```
Host: smtp.mailgun.org:587
Cost: Pay as you go
Setup time: 10 minutes
```

## 🔍 Monitoring

After sending campaigns:

1. **Check Bounce Rate:** Should be < 5%
2. **Check Spam Rate:** Should be < 0.1%
3. **Monitor Reputation:**
   - https://www.senderscore.org/
   - https://postmaster.google.com/

## 📚 More Information

- **Full Guide:** `docs/EMAIL_DELIVERABILITY.md`
- **SMTP Examples:** `docs/smtp-profile-examples.json`
- **Troubleshooting:** See EMAIL_DELIVERABILITY.md section 7

## ⚡ Pro Tips

1. **Always include** List-Unsubscribe header
2. **Use** both HTML and plain text email versions
3. **Warm up** new IPs gradually (see deliverability guide)
4. **Monitor** your sender reputation weekly
5. **Test** with mail-tester.com before large campaigns
6. **Avoid** spam trigger words (FREE, URGENT, ACT NOW, etc.)
7. **Keep** bounce rate below 5%
8. **Use** dedicated domain for phishing simulations

## 🆘 Quick Troubleshooting

**Emails going to spam?**
```bash
# Run the checker
./scripts/check_email_config.sh

# Check if you're blacklisted
https://mxtoolbox.com/blacklists.aspx
```

**High bounce rate?**
- Verify email addresses before sending
- Check SMTP credentials
- Review DNS configuration

**Authentication failures?**
- Verify SPF includes your sending IP
- Check DKIM keys match
- Ensure DMARC is properly configured

## 🎯 Success Metrics

| Metric | Target | Action if Above |
|--------|--------|----------------|
| Bounce Rate | < 5% | Clean email list |
| Spam Rate | < 0.1% | Review content/headers |
| Open Rate | > 15% | Improve subject lines |
| Sender Score | > 90 | Monitor reputation |

## 📞 Getting Help

1. Review full documentation in `docs/EMAIL_DELIVERABILITY.md`
2. Check provider-specific postmaster tools
3. Use mail-tester.com for diagnostics
4. Consult your SMTP provider support

---

**Remember:** Good deliverability is essential for realistic phishing simulations!
