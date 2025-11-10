# NGSS Assessment LTI 1.3 Tool

A production-ready Flask application implementing LTI 1.3 Advantage for delivering NGSS-aligned three-dimensional formative assessments with integrated analytics.

## 🎯 Features

### LTI 1.3 Advantage Compliance
- ✅ **LTI 1.3 Core** - OIDC authentication, JWT validation, secure launches
- ✅ **Assignment & Grade Services (AGS)** - Automatic grade passback to LMS
- ✅ **JWKS** endpoint for public key exchange
- ✅ **Multi-platform support** - Canvas, Moodle, Blackboard, D2L

### NGSS Three-Dimensional Assessment
Based on research from:
- National Research Council (2014): *Developing Assessments for the Next Generation Science Standards*
- IMS Global LTI 1.3 specifications
- Evidence-centered design principles

**Assesses across all three dimensions:**
- 🔬 **Science & Engineering Practices** (SEPs)
- 📚 **Disciplinary Core Ideas** (DCIs)  
- 🔗 **Crosscutting Concepts** (CCCs)

### Analytics Dashboard
- Real-time performance tracking
- Dimensional breakdown analysis
- Struggling student identification
- Evidence-based intervention recommendations
- Time-on-task metrics

## 📋 Prerequisites

- Python 3.9+
- pip
- Virtual environment tool (venv or virtualenv)
- LMS with LTI 1.3 support (Canvas, Moodle, etc.)
- SSL certificate (required for production)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Clone repository
git clone <your-repo-url>
cd ngss_lti_tool

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Generate RSA Key Pair

LTI 1.3 requires RSA key pairs for secure communication:

```bash
# Generate private key (keep this SECRET!)
openssl genrsa -out configs/private.key 2048

# Generate public key
openssl rsa -in configs/private.key -pubout -out configs/public.key
```

**⚠️ CRITICAL:** Never commit `private.key` to version control!

### 3. Configure LTI Settings

Edit `configs/lti_config.json`:

```json
{
    "https://canvas.instructure.com": {
        "client_id": "YOUR_CLIENT_ID",
        "auth_login_url": "https://canvas.instructure.com/api/lti/authorize_redirect",
        "auth_token_url": "https://canvas.instructure.com/login/oauth2/token",
        "key_set_url": "https://canvas.instructure.com/api/lti/security/jwks",
        "private_key_file": "private.key",
        "public_key_file": "public.key",
        "deployment_ids": ["YOUR_DEPLOYMENT_ID"]
    }
}
```

### 4. Set Environment Variables

```bash
# Create .env file
cat > .env << EOF
FLASK_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
FLASK_ENV=development
EOF
```

### 5. Run Development Server

```bash
python app.py
```

Application will be available at `http://localhost:9001`

## 🔗 LMS Integration

### Canvas Configuration

#### Step 1: Register LTI Tool in Canvas

1. Navigate to **Admin** → **Developer Keys** → **+ Developer Key** → **+ LTI Key**
2. Fill in:
   - **Key Name**: NGSS Assessment Tool
   - **Redirect URIs**: `https://your-domain.com/launch`
   - **Method**: Manual Entry
   - **Title**: NGSS Assessment
   - **Target Link URI**: `https://your-domain.com/launch`
   - **OpenID Connect Initiation Url**: `https://your-domain.com/login`
   - **JWK Method**: Public JWK URL
   - **Public JWK URL**: `https://your-domain.com/jwks`
   - **LTI Advantage Services**:
     - ✅ Can create and view assignment data in the gradebook
     - ✅ Can view assignment data in the gradebook
     - ✅ Can view submission data for assignments

3. **Save** and note the **Client ID**

#### Step 2: Deploy the Tool

1. Go to **Settings** → **Apps** → **View App Configurations** → **+ App**
2. Configuration Type: **By Client ID**
3. Enter the **Client ID** from Step 1
4. **Submit**

#### Step 3: Update Configuration

Copy the **Client ID** and **Deployment ID** to your `configs/lti_config.json`

### Moodle Configuration

1. **Site Administration** → **Plugins** → **Activity Modules** → **External Tool** → **Manage Tools**
2. **Configure a tool manually**
3. Fill in:
   - **Tool name**: NGSS Assessment
   - **Tool URL**: `https://your-domain.com/launch`
   - **LTI version**: LTI 1.3
   - **Public key type**: RSA key
   - **Public key**: Paste contents of `configs/public.key`
   - **Initiate login URL**: `https://your-domain.com/login`
   - **Redirection URI(s)**: `https://your-domain.com/launch`
   - Enable: **Supports Deep Linking**, **Grade sync**

4. **Save** and copy **Client ID** to config

## 📊 Assessment Content

### Current Assessment: Energy Transfer in Collisions

**NGSS Alignment:**
- Performance Expectation: MS-PS3-5
- Grade Level: 7-8
- Topic: Energy transfer and conservation

**Three-Dimensional Structure:**

**SEPs Assessed:**
- Constructing Explanations
- Developing and Using Models
- Analyzing and Interpreting Data
- Using Mathematics

**DCIs Addressed:**
- PS3.A: Definitions of Energy
- PS3.C: Relationship Between Energy and Forces

**CCCs Integrated:**
- Systems and System Models
- Energy and Matter
- Patterns

### Adding New Assessments

Edit `app.py` → `get_assessment()` function to add new assessment configurations:

```python
assessments = {
    'your_assessment_id': {
        'title': 'Your Assessment Title',
        'pe_alignment': 'MS-XX-X',
        'phenomenon': 'Description of anchoring phenomenon',
        'dimensions': {...},
        'questions': [...]
    }
}
```

## 🧪 Testing

### Local Testing with saLTIre

Use the [saLTIre platform emulator](https://saltire.lti.app/) for testing:

1. Configure tool in saLTIre with your localhost URLs (use ngrok for HTTPS)
2. Test OIDC login flow
3. Verify launch data
4. Test AGS grade passback

### Running Tests

```bash
pytest tests/
```

## 📈 Analytics API

### Get Course Analytics

```bash
GET /api/analytics/<context_id>
```

Returns:
- Class performance metrics
- Dimensional breakdowns
- Identified learning gaps
- Recommended interventions

**Example Response:**
```json
{
    "total_submissions": 24,
    "completion_rate": 0.857,
    "class_average": {
        "overall": 23.5,
        "percentage": 83.9
    },
    "dimensional_performance": {
        "sep": {"average": 9.2, "max": 12},
        "dci": {"average": 6.8, "max": 8},
        "ccc": {"average": 7.5, "max": 8}
    }
}
```

## 🚢 Production Deployment

### Security Checklist

- [ ] Use production-grade secret key
- [ ] Enable HTTPS (required for LTI 1.3)
- [ ] Use Redis/Memcached for session storage
- [ ] Implement rate limiting
- [ ] Set up logging and monitoring
- [ ] Configure CORS appropriately
- [ ] Secure private key storage
- [ ] Enable CSRF protection
- [ ] Set secure cookie flags

### Recommended Stack

**Web Server:** Gunicorn + Nginx

```bash
# Install gunicorn
pip install gunicorn

# Run with gunicorn
gunicorn -w 4 -b 0.0.0.0:9001 app:app
```

**Nginx Configuration:**
```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://127.0.0.1:9001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**Cache:** Configure Redis for production

```python
# In app.py
cache = Cache(app, config={
    'CACHE_TYPE': 'redis',
    'CACHE_REDIS_URL': 'redis://localhost:6379/0',
    'CACHE_DEFAULT_TIMEOUT': 600
})
```

### Environment Variables (Production)

```bash
FLASK_SECRET_KEY=<64-character-hex-string>
FLASK_ENV=production
CACHE_TYPE=redis
CACHE_REDIS_URL=redis://localhost:6379/0
DATABASE_URL=postgresql://user:pass@localhost/dbname
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 9001

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:9001", "app:app"]
```

## 🔬 Research Foundation

This tool implements best practices from:

1. **National Research Council (2014)**. *Developing Assessments for the Next Generation Science Standards*. Key principles:
   - Three-dimensional assessment design
   - Evidence-centered design methodology
   - Multiple assessment components working together

2. **IMS Global (2019)**. *LTI 1.3 Core Specification*
   - OAuth2/OIDC security model
   - JWT-based message passing
   - Grade Services integration

3. **NGSS Lead States (2013)**. *Next Generation Science Standards*
   - Performance expectations structure
   - Three-dimensional learning integration
   - Phenomena-driven assessment

## 📝 API Documentation

### Authentication Endpoints

#### `POST /login`
Handles OIDC login initiation from LMS platform.

#### `POST /launch`
Processes LTI resource link launch after authentication.

### Assessment Endpoints

#### `GET /api/assessment/<assessment_id>`
Retrieves assessment content and structure.

#### `POST /api/submit`
Submits completed assessment, calculates score, and sends grade to LMS.

**Request Body:**
```json
{
    "assessment_id": "energy_collisions",
    "responses": {
        "q1": "Student response text...",
        "q3_calculation": 6.25
    },
    "time_spent": 1140
}
```

### Analytics Endpoints

#### `GET /api/analytics/<context_id>`
Returns aggregated course analytics (instructor only).

## 🛠️ Customization

### Scoring Logic

Modify `score_assessment()` function in `app.py`:

```python
def score_assessment(assessment_id, responses):
    # Implement custom rubric scoring
    # Consider using ML models for constructed responses
    # scikit-learn example in production
    pass
```

### Database Integration

Currently uses in-memory storage (demo). For production:

```python
from flask_sqlalchemy import SQLAlchemy

app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
db = SQLAlchemy(app)

class Submission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(255))
    assessment_id = db.Column(db.String(100))
    responses = db.Column(db.JSON)
    score = db.Column(db.Integer)
    # ... additional fields
```

## 🤝 Contributing

This MVP is designed to be extended. Key areas for contribution:

1. **Additional assessments** - More NGSS-aligned content
2. **ML scoring** - Automated rubric scoring for constructed responses
3. **Advanced analytics** - Predictive models for intervention
4. **Accessibility** - WCAG compliance enhancements
5. **Internationalization** - Multi-language support

## 📚 Additional Resources

- [LTI 1.3 Specification](https://www.imsglobal.org/spec/lti/v1p3)
- [PyLTI1p3 Documentation](https://github.com/dmitry-viskov/pylti1.3)
- [NGSS Hub](https://www.nextgenscience.org/)
- [Canvas LTI Documentation](https://canvas.instructure.com/doc/api/file.lti_dev_key_config.html)
- [Moodle LTI Guide](https://docs.moodle.org/dev/LTI_1.3_support)

## 📄 License

MIT License - See LICENSE file for details

## ⚠️ Important Notes

1. **Private Key Security**: Never commit `private.key` to version control
2. **HTTPS Required**: LTI 1.3 requires HTTPS in production
3. **Cookie Settings**: Set `SameSite=None; Secure` for cross-domain cookies
4. **Student Privacy**: Implement FERPA-compliant data handling
5. **Scalability**: Use Redis and database for production loads

## 📧 Support

For questions about:
- **LTI Integration**: Check IMS Global documentation
- **NGSS Content**: Refer to NGSS Hub resources
- **Technical Issues**: Review logs in `flask.log`

---

Built with ❤️ following educational research best practices and modern web security standards.
