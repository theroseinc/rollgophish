# Template API Documentation

Complete guide for creating and managing Gophish phishing simulation templates in the rollgophish project.

## Table of Contents

1. [Overview](#overview)
2. [Template Structure](#template-structure)
3. [Gophish Variables](#gophish-variables)
4. [Email Templates](#email-templates)
5. [Landing Pages](#landing-pages)
6. [Template Installation](#template-installation)
7. [Best Practices](#best-practices)
8. [Testing & Validation](#testing--validation)

---

## Overview

Rollgophish uses HTML templates for both email messages and landing pages. Templates support Gophish's template variable system for personalization and tracking.

### Template Categories

- **Email Templates**: HTML emails sent to targets (`templates/email/`)
- **Landing Pages**: Credential capture pages (`templates/landing-pages/`)
- **BitB Templates**: Browser-in-the-Browser attack simulations (`templates/bitb/`)
- **Evilginx Configs**: Session hijacking configurations (`templates/evilginx-configs/`)

---

## Template Structure

### Directory Layout

```
templates/
├── email/                    # Email templates
│   ├── platform-scenario.html
│   └── ...
├── landing-pages/           # Landing page templates
│   ├── platform-login.html
│   └── ...
├── bitb/                    # Browser-in-the-Browser templates
│   ├── lib/                 # BitB library files
│   └── platform/
└── evilginx-configs/        # Evilginx phishlet configs
    └── platform.yaml
```

### Naming Conventions

**Email Templates:**
- Format: `{platform}-{scenario}.html`
- Examples:
  - `microsoft365-security-alert.html`
  - `gmail-password-reset.html`
  - `linkedin-connection-request.html`

**Landing Pages:**
- Format: `{platform}-{type}.html`
- Examples:
  - `microsoft365-login.html`
  - `amazon-signin.html`
  - `2fa-otp-code.html`

---

## Gophish Variables

### Available Variables

All email and landing page templates can use these Gophish template variables:

| Variable | Description | Example Value |
|----------|-------------|---------------|
| `{{.FirstName}}` | Target's first name | John |
| `{{.LastName}}` | Target's last name | Doe |
| `{{.Email}}` | Target's email address | john.doe@example.com |
| `{{.Position}}` | Target's position/title | Software Engineer |
| `{{.URL}}` | Tracking URL with unique ID | https://phish.example.com/?rid=ABC123 |
| `{{.Tracker}}` | Tracking pixel image | `<img src="...">` |
| `{{.From}}` | Sender's email address | noreply@example.com |
| `{{.RId}}` | Unique result ID | ABC123 |

### Variable Usage

**In Email Templates:**

```html
<p>Hi {{.FirstName}},</p>
<p>We detected unusual activity on your account {{.Email}}.</p>
<a href="{{.URL}}">Verify Account</a>

<!-- Tracking pixel (required for open tracking) -->
{{.Tracker}}
```

**In Landing Pages:**

Landing pages receive the tracking URL automatically but don't need to reference variables explicitly (credentials are captured via POST).

---

## Email Templates

### Required Elements

1. **DOCTYPE and HTML structure**
   ```html
   <!DOCTYPE html>
   <html lang="en">
   <head>
       <meta charset="UTF-8">
       <meta name="viewport" content="width=device-width, initial-scale=1.0">
       <title>Email Subject</title>
   </head>
   <body>
       <!-- Email content -->
   </body>
   </html>
   ```

2. **Tracking URL (`{{.URL}}`)**
   - Must appear at least once in the email
   - Typically in call-to-action buttons or links

3. **Tracking Pixel (`{{.Tracker}}`)**
   - Must appear at the end of the email body
   - Enables email open tracking

### Email Template Example

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Security Alert</title>
</head>
<body style="font-family: Arial, sans-serif; background-color: #f5f5f5;">
    <table width="600" style="margin: 0 auto; background-color: #ffffff;">
        <tr>
            <td style="padding: 40px;">
                <h1>Security Alert</h1>

                <p>Hi {{.FirstName}},</p>

                <p>We detected unusual activity on your account {{.Email}}.</p>

                <!-- CTA Button -->
                <a href="{{.URL}}" style="display: inline-block; padding: 12px 24px; background-color: #0066cc; color: #ffffff; text-decoration: none;">
                    Verify Account
                </a>

                <p>Thanks,<br>Security Team</p>
            </td>
        </tr>
    </table>

    <!-- Tracking pixel -->
    {{.Tracker}}
</body>
</html>
```

### Styling Best Practices

- **Use inline CSS**: Email clients strip `<style>` tags
- **Table-based layouts**: Better email client compatibility
- **Avoid external resources**: Images, fonts, CSS should be inline or data URIs
- **Test mobile responsiveness**: Use viewport meta tag and media queries

---

## Landing Pages

### Required Elements

1. **Form with POST method**
   ```html
   <form id="loginForm" method="POST" action="">
       <!-- Form fields -->
   </form>
   ```

2. **Named input fields**
   - Input fields must have `name` attributes
   - Common names: `username`, `email`, `password`

3. **JavaScript for submission**
   - Capture form data
   - Submit to Gophish
   - Redirect to legitimate site

### Landing Page Example

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sign In</title>
    <style>
        /* Full CSS styling */
    </style>
</head>
<body>
    <div class="container">
        <h1>Sign In</h1>

        <form id="loginForm" method="POST" action="">
            <input type="email" name="email" placeholder="Email" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">Sign In</button>
        </form>
    </div>

    <script>
        document.getElementById('loginForm').addEventListener('submit', function(e) {
            e.preventDefault();

            // Get form data
            var formData = new FormData(this);

            // Submit to Gophish
            fetch(window.location.href, {
                method: 'POST',
                body: formData
            }).then(function() {
                // Redirect to real site
                window.location.href = 'https://real-site.com';
            });
        });
    </script>
</body>
</html>
```

### Form Field Naming

| Field Type | Recommended Names | Example |
|------------|------------------|---------|
| Email | `email`, `username`, `user` | `<input name="email">` |
| Password | `password`, `pass`, `passwd` | `<input name="password">` |
| 2FA Code | `code`, `otp`, `token` | `<input name="code">` |
| Phone | `phone`, `mobile` | `<input name="phone">` |

### Redirect Strategy

Always redirect to the legitimate service after credential capture:

```javascript
// Platform-specific redirects
var redirects = {
    'microsoft': 'https://login.microsoftonline.com/',
    'google': 'https://accounts.google.com/',
    'amazon': 'https://www.amazon.com/',
    'linkedin': 'https://www.linkedin.com/'
};

// Redirect after submission
window.location.href = redirects['microsoft'];
```

---

## Template Installation

### Automatic Installation (Recommended)

Use the provided installation script:

```bash
python3 scripts/setup_templates.py
```

**Script prompts for:**
- Gophish API key
- Which templates to install
- Installation confirmation

### Manual Installation via API

**Email Template:**

```python
import requests

url = "https://localhost:3333/api/templates/"
headers = {
    "Authorization": "Bearer YOUR_API_KEY",
    "Content-Type": "application/json"
}

data = {
    "name": "Template Name",
    "subject": "Email Subject Line",
    "text": "Plain text version",
    "html": "<html>Email HTML content</html>",
    "attachments": []
}

response = requests.post(url, json=data, headers=headers, verify=False)
```

**Landing Page:**

```python
url = "https://localhost:3333/api/pages/"
headers = {
    "Authorization": "Bearer YOUR_API_KEY",
    "Content-Type": "application/json"
}

data = {
    "name": "Landing Page Name",
    "html": "<html>Landing page HTML content</html>",
    "capture_credentials": True,
    "capture_passwords": True,
    "redirect_url": ""
}

response = requests.post(url, json=data, headers=headers, verify=False)
```

### Adding New Templates to setup_templates.py

Edit `scripts/setup_templates.py` and add your template to the appropriate array:

```python
email_templates = [
    # Existing templates...
    {
        "name": "Your Template - Scenario Name",
        "subject": "Email Subject Line",
        "path": template_dir / "email" / "your-template.html"
    }
]

landing_pages = [
    # Existing templates...
    {
        "name": "Your Template - Login Page",
        "path": template_dir / "landing-pages" / "your-template-login.html"
    }
]
```

---

## Best Practices

### Email Templates

✅ **DO:**
- Use realistic branding and logos
- Include urgency triggers (limited time, security alerts)
- Personalize with {{.FirstName}} and {{.Email}}
- Use professional language and formatting
- Include tracking pixel {{.Tracker}}
- Make emails mobile-responsive
- Use table-based layouts for email client compatibility

❌ **DON'T:**
- Use suspicious or generic sender names
- Include obvious spelling/grammar errors
- Use external image hosting (may be blocked)
- Forget the tracking URL {{.URL}}
- Use JavaScript (email clients strip it)

### Landing Pages

✅ **DO:**
- Match the real service's design exactly
- Capture credentials with named form fields
- Redirect to the real service after submission
- Use HTTPS-looking URLs if possible
- Include trust indicators (lock icons, security badges)
- Make pages mobile-responsive
- Use client-side validation for realism

❌ **DON'T:**
- Leave debug code or console logs
- Use suspicious domain names in redirects
- Include error messages that reveal phishing
- Forget to capture all relevant fields
- Use broken images or assets

### Security & Ethics

🔒 **Important:**
- Only use for authorized security awareness training
- Obtain written permission before campaigns
- Never target unauthorized individuals
- Store captured credentials securely
- Delete campaign data after completion
- Follow responsible disclosure practices

---

## Testing & Validation

### Automated Validation

Run the validation script:

```bash
python3 scripts/validate_templates.py
```

**Checks performed:**
- HTML syntax validation
- Gophish variable presence
- Form field validation
- Asset link verification
- Security best practices

### Manual Testing Checklist

**Email Templates:**
- [ ] Opens correctly in Gmail
- [ ] Opens correctly in Outlook
- [ ] Mobile responsive
- [ ] Links work and include {{.URL}}
- [ ] Tracking pixel present
- [ ] Personalization variables work
- [ ] Branding matches real service

**Landing Pages:**
- [ ] Loads without errors
- [ ] Form submits credentials
- [ ] Redirects to real service
- [ ] Works on mobile devices
- [ ] Looks identical to real service
- [ ] No console errors
- [ ] Assets load correctly

### Testing in Gophish

1. **Create test campaign**
   - Use your own email address
   - Select your template
   - Launch campaign

2. **Verify tracking**
   - Check email opens are tracked
   - Verify link clicks are logged
   - Confirm credential capture works

3. **Test user experience**
   - Open email on different devices
   - Click through to landing page
   - Submit test credentials
   - Verify redirect works

---

## Template Development Workflow

### 1. Design Phase
- Research target platform's actual emails/login pages
- Screenshot reference designs
- Identify key visual elements

### 2. Development Phase
- Create HTML template
- Add Gophish variables
- Style with inline CSS (emails) or CSS (landing pages)
- Implement credential capture (landing pages)

### 3. Validation Phase
- Run `validate_templates.py`
- Fix any errors or warnings
- Test in browser/email client

### 4. Integration Phase
- Add to `setup_templates.py`
- Install in Gophish test instance
- Create test campaign
- Verify functionality

### 5. Documentation Phase
- Update this documentation
- Add to template catalog
- Document any special requirements

---

## API Reference

### Gophish REST API Endpoints

**Get API Key:**
1. Log into Gophish admin panel
2. Navigate to Settings > Account Settings
3. Copy API key

**Base URL:** `https://localhost:3333/api`

### Email Template Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/templates/` | List all templates |
| GET | `/templates/{id}` | Get specific template |
| POST | `/templates/` | Create new template |
| PUT | `/templates/{id}` | Update template |
| DELETE | `/templates/{id}` | Delete template |

### Landing Page Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/pages/` | List all pages |
| GET | `/pages/{id}` | Get specific page |
| POST | `/pages/` | Create new page |
| PUT | `/pages/{id}` | Update page |
| DELETE | `/pages/{id}` | Delete page |

### Example: Create Email Template

```bash
curl -X POST https://localhost:3333/api/templates/ \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Microsoft 365 Security Alert",
    "subject": "Unusual sign-in activity detected",
    "text": "Please view in HTML",
    "html": "<html>...</html>",
    "attachments": []
  }' \
  --insecure
```

---

## Template Catalog

### Currently Available Templates

**Email Templates (18):**
- Microsoft 365: Security Alert, Password Reset
- Gmail: Security Alert, Password Reset
- LinkedIn: Connection Request, Password Reset
- PayPal: Account Limitation, Password Reset
- Slack: Workspace Invitation, Password Reset
- Stripe: Payment Failed
- Dropbox: File Share
- DocuSign: Signature Required
- Apple iCloud: Storage Full
- Twitter/X: Security Alert
- Instagram: Security Alert
- Amazon: Account Alert
- Chase Bank: Fraud Alert
- Wells Fargo: Fraud Alert
- Bank of America: Account Alert
- Zoom: Meeting Invitation

**Landing Pages (19):**
- Platform Logins (12): Microsoft 365, Gmail, LinkedIn, PayPal, Slack, Stripe, Dropbox, DocuSign, Apple, Twitter, Instagram, Amazon
- Banking Logins (3): Chase, Wells Fargo, Bank of America
- 2FA Pages (2): OTP Code, Authenticator App
- Zoom: Meeting Join
- Password Reset: Generic

**BitB Templates (3):**
- Google OAuth
- Microsoft OAuth
- GitHub OAuth

---

## Contributing

### Adding New Templates

1. **Fork the repository**
2. **Create templates** following naming conventions
3. **Add to setup_templates.py**
4. **Run validation**: `python3 scripts/validate_templates.py`
5. **Test in Gophish** test instance
6. **Submit pull request** with:
   - Template files
   - Updated setup_templates.py
   - Screenshots of templates
   - Description of use case

### Template Guidelines

- Match real service design exactly
- Use current branding (check for recent redesigns)
- Include mobile responsiveness
- Follow security best practices
- Document any special requirements

---

## Troubleshooting

### Common Issues

**Issue:** Variables not replaced
- **Solution:** Ensure correct syntax `{{.VariableName}}`

**Issue:** Email displays incorrectly
- **Solution:** Use inline CSS and table-based layouts

**Issue:** Credentials not captured
- **Solution:** Verify form has `method="POST"` and named fields

**Issue:** Redirect doesn't work
- **Solution:** Check JavaScript console for errors

**Issue:** Template validation fails
- **Solution:** Run `python3 scripts/validate_templates.py` and fix reported issues

---

## Support

- **Documentation**: `/docs/`
- **Issue Tracker**: GitHub Issues
- **Validation Script**: `scripts/validate_templates.py`
- **Installation Script**: `scripts/setup_templates.py`

---

## License

This project is for educational and authorized security testing only. See LICENSE file for details.

**⚠️ WARNING:** Only use these templates for authorized security awareness training in controlled environments. Unauthorized use may be illegal.
