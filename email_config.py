# Email Configuration for Event Engagement System
# 
# IMPORTANT: To enable real email sending, you need to:
# 1. Replace the values below with your actual email credentials
# 2. For Gmail: Enable 2-Factor Authentication and generate an App Password
# 3. For other providers: Use your SMTP settings

# Gmail Configuration (recommended)
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "your-email@gmail.com"  # Replace with your Gmail address
SENDER_PASSWORD = "your-app-password"  # Replace with your Gmail App Password

# Alternative SMTP providers:
# 
# Outlook/Hotmail:
# SMTP_SERVER = "smtp-mail.outlook.com"
# SMTP_PORT = 587
# 
# Yahoo:
# SMTP_SERVER = "smtp.mail.yahoo.com"
# SMTP_PORT = 587
# 
# Custom SMTP:
# SMTP_SERVER = "your-smtp-server.com"
# SMTP_PORT = 587  # or 465 for SSL

# Security Notes:
# - Never commit real passwords to version control
# - Use environment variables in production
# - For Gmail, use App Passwords, not your regular password

# How to get Gmail App Password:
# 1. Go to Google Account settings
# 2. Enable 2-Factor Authentication
# 3. Go to Security > App passwords
# 4. Generate a new app password for "Mail"
# 5. Use that 16-character password here