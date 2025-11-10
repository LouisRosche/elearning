#!/usr/bin/env python3
"""
Setup script for NGSS LTI Tool
Handles initial configuration and key generation
"""

import os
import secrets
import subprocess
import json
from pathlib import Path


def print_header(text):
    """Print formatted header"""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")


def generate_rsa_keys():
    """Generate RSA key pair for LTI 1.3"""
    print_header("🔐 Generating RSA Key Pair")
    
    configs_dir = Path("configs")
    configs_dir.mkdir(exist_ok=True)
    
    private_key = configs_dir / "private.key"
    public_key = configs_dir / "public.key"
    
    if private_key.exists() or public_key.exists():
        response = input("⚠️  Keys already exist. Regenerate? (y/N): ")
        if response.lower() != 'y':
            print("✓ Keeping existing keys")
            return
    
    # Generate private key
    print("Generating private key (2048 bit)...")
    subprocess.run([
        "openssl", "genrsa",
        "-out", str(private_key),
        "2048"
    ], check=True)
    
    # Generate public key
    print("Generating public key...")
    subprocess.run([
        "openssl", "rsa",
        "-in", str(private_key),
        "-pubout",
        "-out", str(public_key)
    ], check=True)
    
    # Set proper permissions
    os.chmod(private_key, 0o600)
    os.chmod(public_key, 0o644)
    
    print("✓ Keys generated successfully")
    print(f"  Private key: {private_key}")
    print(f"  Public key: {public_key}")
    print("\n⚠️  IMPORTANT: Keep private.key SECRET! Never commit to git.")


def create_env_file():
    """Create .env file with secure secret key"""
    print_header("🔑 Creating Environment File")
    
    env_file = Path(".env")
    
    if env_file.exists():
        response = input("⚠️  .env file exists. Overwrite? (y/N): ")
        if response.lower() != 'y':
            print("✓ Keeping existing .env file")
            return
    
    secret_key = secrets.token_hex(32)
    
    env_content = f"""# Flask Configuration
FLASK_SECRET_KEY={secret_key}
FLASK_ENV=development

# Cache Configuration (use redis in production)
CACHE_TYPE=simple

# Optional: Database URL (for production)
# DATABASE_URL=postgresql://user:pass@localhost/dbname

# Optional: Redis URL (for production caching)
# CACHE_REDIS_URL=redis://localhost:6379/0
"""
    
    with open(env_file, 'w') as f:
        f.write(env_content)
    
    os.chmod(env_file, 0o600)
    
    print("✓ .env file created with secure secret key")
    print("  File: .env")


def check_lti_config():
    """Check and guide LTI configuration"""
    print_header("⚙️  LTI Configuration")
    
    config_file = Path("configs/lti_config.json")
    
    if not config_file.exists():
        print("❌ configs/lti_config.json not found")
        print("\nPlease copy the template and configure:")
        print("  1. Copy configs/lti_config.json from template")
        print("  2. Add your LMS client_id and deployment_id")
        print("  3. Update auth URLs for your LMS instance")
        return False
    
    try:
        with open(config_file) as f:
            config = json.load(f)
        
        # Validate structure
        if not isinstance(config, dict):
            print("❌ Invalid config structure - must be a dictionary")
            return False
        
        if len(config) == 0:
            print("❌ No platforms configured")
            return False
        
        # Check for placeholder values
        needs_config = False
        configured_platforms = []
        
        for platform, settings in config.items():
            platform_ok = True
            
            # Required fields
            required = ['client_id', 'auth_login_url', 'auth_token_url', 
                       'key_set_url', 'deployment_ids']
            
            for field in required:
                if field not in settings:
                    print(f"❌ {platform}: missing required field '{field}'")
                    platform_ok = False
                    needs_config = True
            
            # Check for placeholder values
            if "YOUR_CLIENT_ID" in settings.get("client_id", ""):
                print(f"⚠️  {platform}: needs client_id (currently placeholder)")
                platform_ok = False
                needs_config = True
            
            deployment_ids = settings.get("deployment_ids", [])
            if isinstance(deployment_ids, list):
                if any("YOUR_DEPLOYMENT_ID" in str(did) for did in deployment_ids):
                    print(f"⚠️  {platform}: needs deployment_id (currently placeholder)")
                    platform_ok = False
                    needs_config = True
            
            # Check key files exist
            private_key = Path("configs") / settings.get("private_key_file", "private.key")
            public_key = Path("configs") / settings.get("public_key_file", "public.key")
            
            if not private_key.exists():
                print(f"⚠️  {platform}: private key not found - run setup.py")
                platform_ok = False
            
            if not public_key.exists():
                print(f"⚠️  {platform}: public key not found - run setup.py")
                platform_ok = False
            
            if platform_ok:
                configured_platforms.append(platform)
        
        if configured_platforms:
            print(f"\n✓ {len(configured_platforms)} platform(s) configured:")
            for p in configured_platforms:
                print(f"  • {p}")
        
        if needs_config:
            print("\n📝 To complete LTI configuration:")
            print("  1. Register tool in your LMS")
            print("  2. Copy client_id and deployment_id")
            print("  3. Update configs/lti_config.json")
            print("  4. See README.md for platform-specific guides")
            return False
        else:
            print("\n✓ LTI configuration complete!")
            return True
            
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in lti_config.json: {e}")
        return False
    except Exception as e:
        print(f"❌ Error reading config: {e}")
        return False


def check_dependencies():
    """Check if required dependencies are installed"""
    print_header("📦 Checking Dependencies")
    
    try:
        import flask
        import pylti1p3
        print("✓ Core dependencies installed")
        print(f"  Flask: {flask.__version__}")
        print(f"  PyLTI1p3: {pylti1p3.__version__}")
    except ImportError as e:
        print(f"❌ Missing dependencies: {e}")
        print("\nRun: pip install -r requirements.txt")
        return False
    
    return True


def create_directories():
    """Create necessary directories"""
    print_header("📁 Creating Directories")
    
    dirs = ["configs", "templates", "static", "logs"]
    
    for dir_name in dirs:
        Path(dir_name).mkdir(exist_ok=True)
        print(f"✓ {dir_name}/")


def print_next_steps():
    """Print next steps for user"""
    print_header("✨ Setup Complete!")
    
    config_complete = check_lti_config()
    
    print("\n" + "="*60)
    print("  NEXT STEPS")
    print("="*60)
    
    if not config_complete:
        print("\n⚠️  CONFIGURATION REQUIRED")
        print("\n1. Configure LTI Platform Settings:")
        print("   Edit: configs/lti_config.json")
        print("   ")
        print("   For Canvas:")
        print("   • Go to Admin → Developer Keys → + LTI Key")
        print("   • Get client_id and deployment_id")
        print("   • See README.md section 'Canvas Configuration'")
        print("   ")
        print("   For Moodle:")
        print("   • Site Admin → Plugins → External Tool → Manage Tools")
        print("   • Configure tool manually")
        print("   • See README.md section 'Moodle Configuration'")
        print("\n" + "-"*60)
    
    print("\n2. Start Development Server:")
    print("   $ python app.py")
    print("   ")
    print("   Server will run on: http://localhost:9001")
    
    print("\n3. Test Locally:")
    print("   • Landing page: http://localhost:9001")
    print("   • Health check: http://localhost:9001/health")
    print("   • JWKS endpoint: http://localhost:9001/jwks")
    print("   ")
    print("   Run tests:")
    print("   $ pytest tests/ -v")
    
    print("\n4. Test with LTI Platform:")
    print("   ")
    print("   Option A - Use saLTIre (LTI testing tool):")
    print("   • Visit: https://saltire.lti.app/platform")
    print("   • Note: Requires HTTPS (use ngrok for local dev)")
    print("   • $ ngrok http 9001")
    print("   ")
    print("   Option B - Canvas/Moodle Integration:")
    print("   • Deploy to cloud with HTTPS")
    print("   • Register tool in your LMS")
    print("   • Add to course and test launch")
    
    print("\n5. Production Deployment:")
    print("   ")
    print("   Required:")
    print("   • SSL certificate (HTTPS mandatory for LTI 1.3)")
    print("   • Production WSGI server: gunicorn")
    print("   • Redis for caching: recommended")
    print("   • PostgreSQL database: recommended")
    print("   ")
    print("   Quick Deploy:")
    print("   • Heroku: git push heroku main")
    print("   • AWS: See README.md deployment section")
    
    print("\n" + "="*60)
    print("  KEY URLS FOR LMS CONFIGURATION")
    print("="*60)
    print("\n  OIDC Login:  https://your-domain.com/login")
    print("  Launch URL:  https://your-domain.com/launch")
    print("  JWKS:        https://your-domain.com/jwks")
    
    print("\n" + "="*60)
    print("  DOCUMENTATION")
    print("="*60)
    print("\n  README.md           - Full setup & deployment guide")
    print("  QUICKSTART.md       - 5-minute quick start")
    print("  PROJECT_OVERVIEW.md - Architecture & research foundation")
    
    print("\n" + "="*60)
    print("  IMPORTANT REMINDERS")
    print("="*60)
    print("\n  ⚠️  NEVER commit private.key to version control!")
    print("  ⚠️  HTTPS is REQUIRED for LTI 1.3 in production")
    print("  ⚠️  Update FLASK_SECRET_KEY in production (.env file)")
    
    print("\n" + "="*60)
    
    if config_complete:
        print("\n✅ You're ready to start development!")
        print("   Run: python app.py")
    else:
        print("\n⚠️  Complete LTI configuration before launching")
        print("   Edit: configs/lti_config.json")
    
    print("\n")


def validate_environment():
    """Validate Python environment and dependencies"""
    print_header("🔍 Validating Environment")
    
    import sys
    
    # Check Python version
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print(f"❌ Python {version.major}.{version.minor} detected")
        print("   Requires Python 3.9 or higher")
        return False
    else:
        print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
    
    # Check virtual environment
    if hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    ):
        print("✓ Virtual environment active")
    else:
        print("⚠️  Not in virtual environment (recommended)")
        print("   Create with: python3 -m venv venv")
        print("   Activate with: source venv/bin/activate")
    
    return True


def main():
    """Main setup function"""
    print_header("🔬 NGSS LTI Tool Setup")
    
    # Check if openssl is available
    try:
        subprocess.run(["openssl", "version"], 
                      capture_output=True, 
                      check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ OpenSSL not found. Please install OpenSSL first.")
        print("   macOS: brew install openssl")
        print("   Ubuntu: sudo apt-get install openssl")
        return
    
    # Run setup steps
    create_directories()
    
    if not check_dependencies():
        print("\n❌ Please install dependencies first:")
        print("   pip install -r requirements.txt")
        return
    
    generate_rsa_keys()
    create_env_file()
    check_lti_config()
    print_next_steps()


if __name__ == "__main__":
    main()
