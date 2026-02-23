# 📧 Gmail Setup Guide for Daftar OTP

## 🚨 Current Issue Resolution

You're getting an SMTP authentication error because Gmail requires specific security setup for app passwords. Here's how to fix it:

## ✅ Step-by-Step Gmail Setup

### Step 1: Verify 2-Factor Authentication
1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Make sure **2-Step Verification** is **ENABLED**
3. If not enabled, enable it first

### Step 2: Generate App Password
1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Click **2-Step Verification**
3. Scroll down to **App passwords**
4. Click **Select app** → Choose **Mail**
5. Click **Select device** → Choose **Other (custom name)**
6. Type: **Daftar Accounting**
7. Click **GENERATE**
8. **Copy the 16-character password** (like: `abcd efgh ijkl mnop`)

### Step 3: Update Configuration

I've created a `local.env` file with your credentials. To use it:

#### Option A: Copy to .env (Recommended)
```bash
# In your terminal:
copy local.env .env
```

#### Option B: Create .env manually
Create a new file called `.env` in the project root with:
```env
# Django Settings
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Configuration
USE_SQLITE=True

# Gmail SMTP Configuration
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=ghaith.kh.audi@gmail.com
EMAIL_HOST_PASSWORD=your-16-char-app-password
DEFAULT_FROM_EMAIL=Daftar <ghaith.kh.audi@gmail.com>

# Timezone
TIME_ZONE=Asia/Riyadh

# OTP Settings
OTP_EXPIRY_MINUTES=10
```

**Important**: Replace `your-16-char-app-password` with the actual 16-character password from Step 2.

## 🧪 Testing the Setup

### Test 1: Restart Server
```bash
# Stop current server (Ctrl+C)
python manage.py runserver
```

You should see:
```
📧 SMTP Email Backend Configured for: ghaith.kh.audi@gmail.com
```

### Test 2: Try Signup
1. Go to `http://localhost:8000/auth/signup/`
2. Fill in the form
3. Submit
4. **Check your email** for the OTP code
5. Enter the code and verify

### Test 3: Check Terminal
If emails aren't being sent, check the terminal for error messages.

## 🔧 Troubleshooting

### Error: "Username and Password not accepted"
- ✅ Make sure 2FA is enabled on your Google account
- ✅ Use the 16-character **App Password**, not your regular Gmail password
- ✅ Remove spaces from the app password
- ✅ Try generating a new app password

### Error: "Please log in via your web browser"
- ✅ Enable "Less secure app access" (if available)
- ✅ Or use App Passwords (recommended)

### Still Not Working?
Try this alternative setup:

#### Option C: Test with Console Backend First
Create `.env` with:
```env
# Leave EMAIL_HOST_USER and EMAIL_HOST_PASSWORD empty for console backend
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=

# Other settings...
SECRET_KEY=dev-secret-key
DEBUG=True
USE_SQLITE=True
```

This will use console backend (OTP prints to terminal) while you debug Gmail setup.

## 🎯 Quick Fix Command

Run this to copy the Gmail configuration:
```bash
copy local.env .env
```

Then update the `EMAIL_HOST_PASSWORD` in `.env` with your actual app password.

## 📞 Need Help?

If you're still having issues:
1. **Check Gmail Account Security**: Make sure 2FA is enabled
2. **Generate Fresh App Password**: Delete old ones and create new
3. **Test with Different Email**: Try with another Gmail account
4. **Use Console Backend**: Remove email credentials to fall back to console printing

## 🔒 Security Note

The `local.env` file I created contains your email credentials. Make sure:
- ✅ Never commit `.env` files to Git
- ✅ Keep your app password secure
- ✅ Regenerate app password if compromised
