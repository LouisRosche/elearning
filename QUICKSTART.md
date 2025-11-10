# 🚀 Quick Start Guide - 5 Minutes to Running

Get the NGSS LTI Tool running in 5 minutes for testing.

## Prerequisites Check

```bash
# Check Python version (need 3.9+)
python3 --version

# Check OpenSSL installed
openssl version
```

## Step 1: Install Dependencies (1 minute)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate  # Windows

# Install packages
pip install -r requirements.txt
```

## Step 2: Run Setup Script (1 minute)

```bash
# This generates keys and creates .env file
python3 setup.py
```

The setup script will:
- ✅ Generate RSA key pair
- ✅ Create secure .env file  
- ✅ Create necessary directories
- ✅ Check configuration

## Step 3: Start Server (30 seconds)

```bash
python app.py
```

You should see:
```
 * Running on http://0.0.0.0:9001
```

## Step 4: Test Endpoints (1 minute)

Open browser and test:

### 1. Landing Page
http://localhost:9001/

Should show welcome page ✅

### 2. Health Check
http://localhost:9001/health

Should return JSON:
```json
{
  "status": "healthy",
  "timestamp": "2024-...",
  "version": "1.0.0"
}
```

### 3. JWKS Endpoint
http://localhost:9001/jwks

Should return public key JSON ✅

### 4. Assessment API
http://localhost:9001/api/assessment/energy_collisions

Should return full assessment JSON ✅

## Step 5: Test with LTI Platform (2 minutes)

### Option A: Use saLTIre Test Platform (Easiest)

1. Go to https://saltire.lti.app/platform
2. Click "Add Tool"
3. Enter:
   - **Name**: NGSS Test
   - **OIDC Login URL**: `https://your-ngrok-url.ngrok.io/login`
   - **Redirect URL**: `https://your-ngrok-url.ngrok.io/launch`
   - **JWKS URL**: `https://your-ngrok-url.ngrok.io/jwks`

**Note**: You'll need ngrok for HTTPS:
```bash
# Install ngrok, then:
ngrok http 9001
# Use the https URL saLTIre gives you
```

### Option B: Canvas Free Account

1. Get free Canvas account: canvas.instructure.com
2. Admin → Developer Keys → + LTI Key
3. Follow Canvas setup in README.md

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Should see:
# test_health_check PASSED
# test_index_page PASSED
# test_jwks_endpoint PASSED
# test_get_assessment_valid PASSED
# etc.
```

## Troubleshooting

### "OpenSSL not found"
```bash
# Mac
brew install openssl

# Ubuntu
sudo apt-get install openssl
```

### "Module 'pylti1p3' not found"
```bash
pip install -r requirements.txt
```

### "Address already in use"
```bash
# Change port in app.py line 431:
app.run(host='0.0.0.0', port=9002, debug=True)  # Use 9002 instead
```

### Can't access from Canvas/Moodle
- Ensure you're using HTTPS (use ngrok or deploy to cloud)
- Check firewall allows incoming connections
- Verify CORS settings if needed

## What's Next?

### For Development
1. Modify assessment content in `app.py` → `get_assessment()`
2. Customize scoring logic in `score_assessment()`
3. Add new templates in `templates/`
4. Update analytics in `get_analytics()`

### For Production Deployment
See `README.md` section on Production Deployment:
- Get SSL certificate
- Use Gunicorn WSGI server
- Configure Redis for caching
- Set up PostgreSQL database
- Deploy to cloud (AWS, Heroku, etc.)

### For Testing in Real LMS
1. Deploy to internet-accessible server with HTTPS
2. Register tool in Canvas/Moodle/Blackboard
3. Add to course
4. Launch from course navigation

## File Structure Quick Reference

```
ngss_lti_tool/
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── setup.py                        # Setup script
├── README.md                       # Full documentation
├── PROJECT_OVERVIEW.md             # Detailed project info
├── configs/
│   ├── lti_config.json            # LTI platform configs
│   ├── private.key                # RSA private key (generated)
│   └── public.key                 # RSA public key (generated)
├── templates/
│   ├── index.html                 # Landing page
│   ├── student_assessment.html    # Student view
│   └── instructor_view.html       # Teacher dashboard
└── tests/
    └── test_app.py                # Unit tests
```

## Key URLs to Configure in LMS

When registering the tool, use these URLs:

| Endpoint | URL | Purpose |
|----------|-----|---------|
| OIDC Login | `https://your-domain.com/login` | Authentication start |
| Launch URL | `https://your-domain.com/launch` | Main entry point |
| JWKS | `https://your-domain.com/jwks` | Public key |
| Deep Link | `https://your-domain.com/launch` | Content selection |

## Common First-Time Issues

**Issue**: "Private key not found"
**Fix**: Run `python3 setup.py` to generate keys

**Issue**: "Invalid JWT signature"  
**Fix**: Ensure LMS has correct public key from `/jwks`

**Issue**: "No LTI session"
**Fix**: Must launch from LMS, not direct URL access

**Issue**: "CORS error"
**Fix**: LMS must be HTTPS, check `SESSION_COOKIE_SAMESITE` setting

## Need Help?

1. Check README.md for detailed docs
2. Check PROJECT_OVERVIEW.md for architecture
3. Review logs in terminal output
4. Check browser console for frontend errors

## Success Checklist

After quick start, you should have:
- ✅ Server running on localhost:9001
- ✅ All endpoints responding
- ✅ Keys generated in configs/
- ✅ Tests passing
- ✅ Landing page loading

Ready to integrate with LMS!

---

**Next**: Configure LTI in your LMS (see README.md Canvas/Moodle sections)
