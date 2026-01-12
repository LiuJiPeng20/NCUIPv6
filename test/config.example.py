# Configuration Example File
# Copy this file to config.py and fill in your actual values

# Django Secret Key
SECRET_KEY = 'your-secret-key-here-replace-with-random-string'

# Database Configuration
DATABASE_CONFIG = {
    'ENGINE': 'django.db.backends.mysql',
    'NAME': 'your_database_name',
    'USER': 'your_database_user',
    'PASSWORD': 'your_database_password',
    'HOST': 'your_database_host',  # e.g., '127.0.0.1' or 'localhost'
    'PORT': '3306',
    'OPTIONS': {
        'charset': 'utf8mb4',
    }
}

# API Configuration
API_CONFIG = {
    # KEA DHCP API endpoint
    'KEA_API_URL': 'http://your-api-server:port/webhook/kea',
    
    # KEA ADD API endpoint  
    'KEA_ADD_API_URL': 'http://your-api-server:port/webhook/kea-add',
    
    # ACL API endpoint
    'ACL_API_URL': 'http://your-api-server:port/webhook/acl',
    
    # Callback URLs
    'KEA_CALLBACK_URL': 'http://your-server:port/api/kea/callback/',
    'CONFIG_CALLBACK_URL': 'http://your-server:port/api/ipv6/config/callback/',
    'ACL_CALLBACK_URL': 'http://your-server:port/api/acl/callback/',
    'DEVICE_OFFLINE_CALLBACK_URL': 'http://your-server:port/api/device/offline/callback/',
}

# IPv6 Crypto Algorithm Configuration
# Options: 'AES-FF1' or 'SM4-FPE'
# - AES-FF1: International standard (NIST SP 800-38G)
# - SM4-FPE: Chinese national standard (GB/T 32907-2016)
IPV6_CRYPTO_ALGORITHM = 'AES-FF1'

