# How to Enable Real Email Sending

Follow these steps to send actual emails to participants:

## Step 1: Configure Your Email Credentials

Edit the `email_config.py` file and replace the placeholder values:

```python
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "your-actual-email@gmail.com"    # Replace with your email
SENDER_PASSWORD = "your-16-char-app-password"   # Replace with app password
```

## Step 2: For Gmail Users (Recommended)

1. **Enable 2-Factor Authentication**:
   - Go to your Google Account settings
   - Security > 2-Step Verification
   - Turn it on if not already enabled

2. **Generate App Password**:
   - Go to Security > App passwords
   - Select "Mail" as the app
   - Copy the 16-character password
   - Use this password in `email_config.py`

## Step 3: For Other Email Providers

### Outlook/Hotmail:
```python
SMTP_SERVER = "smtp-mail.outlook.com"
SMTP_PORT = 587
SENDER_EMAIL = "your-email@outlook.com"
SENDER_PASSWORD = "your-password"
```

### Yahoo:
```python
SMTP_SERVER = "smtp.mail.yahoo.com" 
SMTP_PORT = 587
SENDER_EMAIL = "your-email@yahoo.com"
SENDER_PASSWORD = "your-app-password"  # Generate in Yahoo account settings
```

## Step 4: Test Email Sending

1. Update your `email_config.py` with real credentials
2. Restart the Flask server
3. Register a participant with your own email address
4. Check if you receive the registration email

## Security Notes

- Never share your email credentials
- Use app passwords, not your regular password
- Consider using environment variables in production:

```python
import os
SENDER_EMAIL = os.getenv('EMAIL_ADDRESS')
SENDER_PASSWORD = os.getenv('EMAIL_PASSWORD')
```

## Troubleshooting

- **"Authentication failed"**: Check your email/password
- **"Connection refused"**: Check SMTP server and port
- **"Less secure app access"**: Enable it in your email settings or use app passwords
- **Gmail blocking**: Make sure you're using an app password, not your regular password

The system will automatically detect if real credentials are configured and switch between simulation mode and real email sending.