# Django DHCP IPv6 Management System

## 📖 Project Overview

A Django-based DHCP IPv6 address management system for managing IPv6 address allocation, device registration approval, and network configuration management.

## 🏛️ System Architecture

![系统框架图](png/框架图.png)

## 🎯 Main Features

- **Campus Management**: Manage different campus information
- **User Management**: System user and administrator management
- **Device Registration**: Device access application and approval process
- **IPv6 Address Management**: Automatic generation and binding of IPv6 addresses
- **Device Management**: Management and monitoring of connected devices
- **Network Configuration**: IPv6 network configuration management
- **Security Features**: MAC address encryption (AES-FF1 / SM4-FPE)

## 🏗️ Technology Stack

- **Framework**: Django 4.0+
- **Database**: MySQL 8.0+ / SQLite (development)
- **Encryption**: AES-FF1 / SM4-FPE format-preserving encryption
- **Frontend**: Bootstrap 3.4.1
- **JavaScript**: Native JS + jQuery 3.6.0

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/IPv6_AI.git
cd IPv6_AI

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements_sm4.txt  # For SM4-FPE encryption
# or
# pip install -r requirements_aes_ff1.txt  # For AES-FF1 encryption
```

### 2. Configuration

```bash
# Copy configuration example
cp config.example.py config.py

# Edit config.py with your settings:
# - SECRET_KEY: Django secret key
# - DATABASE_CONFIG: Database connection settings
# - API_CONFIG: External API endpoints
# - IPV6_CRYPTO_ALGORITHM: 'AES-FF1' or 'SM4-FPE'
```

### 3. Database Setup

```bash
# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser
```

### 4. Run Server

```bash
# Start development server
python manage.py runserver

# Access at http://127.0.0.1:8000/
```

## 🔐 Encryption Algorithm Switch

The system supports two encryption algorithms for MAC address encryption:

### AES-FF1
- **Standard**: NIST SP 800-38G (International)
- **Use Case**: General international projects

### SM4-FPE
- **Standard**: GB/T 32907-2016 (Chinese National)
- **Use Case**: Projects requiring compliance with Chinese cryptography standards

### How to Switch

Edit `config.py`:

```python
# For AES-FF1
IPV6_CRYPTO_ALGORITHM = 'AES-FF1'

# For SM4-FPE
IPV6_CRYPTO_ALGORITHM = 'SM4-FPE'
```

**Note**: After switching algorithms, new IPv6 addresses will use the new encryption algorithm. Existing addresses remain unchanged unless regenerated.

## 📋 IPv6 Configuration

### Automatic IPv6 Generation

The system automatically generates IPv6 addresses when device registration is approved:

1. Device registration request submitted
2. Administrator approves request
3. System generates IPv6 address with encrypted MAC
4. Address bound to device via KEA DHCP API

### Manual Configuration

Administrators can configure IPv6 network settings in the system:

- VLAN ID configuration
- Gateway address settings
- DHCP relay address configuration

## 📝 License

This project is licensed under the MIT License.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Contact

For questions or support, please open an issue on GitHub.
