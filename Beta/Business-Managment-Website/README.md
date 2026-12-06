# Business-Managment-Website
An AI-powered SaaS platform for small businesses to manage invoices, inventory, customers, credits, and sales in one place. Includes an AI business mentor that provides insights and recommendations to help businesses grow.

## Email verification setup

Signup sends a six-digit OTP through SMTP. Add these values to your local `.env` before running the app:

```env
MAIL_SERVER=smtp.example.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your-smtp-username
MAIL_PASSWORD=your-smtp-password
MAIL_DEFAULT_SENDER=your-verified-sender@example.com
```

For Gmail, use `MAIL_SERVER=smtp.gmail.com`, `MAIL_PORT=587`, `MAIL_USE_TLS=true`, your Gmail address for both `MAIL_USERNAME` and `MAIL_DEFAULT_SENDER`, and a [Google App Password](https://myaccount.google.com/apppasswords) for `MAIL_PASSWORD` (not your normal Gmail password).

Run `flask db upgrade` to create the `pending_signups` table. OTPs expire after 10 minutes, allow five incorrect attempts, and can be resent after 60 seconds; override those defaults with `OTP_EXPIRY_MINUTES`, `OTP_MAX_ATTEMPTS`, and `OTP_RESEND_COOLDOWN_SECONDS`.

### Local OTP testing without SMTP

For local development only, add the following to `.env` and restart Flask:

```env
OTP_DEBUG_MODE=true
```

The app will not send an email; it will show the OTP in a success message after signup and resend. Remove this setting (or set it to `false`) before deploying so codes are never exposed in the browser.
