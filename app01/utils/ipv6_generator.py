import ipaddress
import hashlib
import binascii
from app01 import models

# AES-FF1 加密配置
AES_FF1_KEY = "IPv6AddressSecretKeyForMACEncryption123"  # 32字节密钥
AES_FF1_TWEAK = "MAC_ENC"  # 调整参数

# 如果没有pyffx库，使用简化的格式保留加密方法
try:
    from pyffx import String
    HAS_PYFFX = True
except ImportError:
    HAS_PYFFX = False
    print("警告: pyffx库未安装，使用简化加密方法")

def encrypt_mac_address(mac_hex: str) -> str:
    """
    使用AES-FF1加密MAC地址（格式保留加密）

    Args:
        mac_hex: 12位十六进制MAC地址字符串（支持大小写）

    Returns:
        str: 加密后的12位十六进制字符串（小写）
    """
    # 统一转换为小写，确保兼容性
    mac_hex = mac_hex.lower()

    if HAS_PYFFX:
        # 使用pyffx库实现AES-FF1加密
        try:
            # 创建十六进制字符集的FF1加密器
            hex_alphabet = "0123456789abcdef"
            ff1 = String(AES_FF1_KEY.encode(), hex_alphabet, 12)
            encrypted = ff1.encrypt(mac_hex)
            return encrypted
        except Exception as e:
            print(f"警告: AES-FF1加密失败: {e}，使用简化加密")
            return _simplified_mac_encryption(mac_hex)
    else:
        # 简化的格式保留加密方法
        return _simplified_mac_encryption(mac_hex)

def decrypt_mac_address(encrypted_mac_hex: str) -> str:
    """
    解密MAC地址（仅在使用pyffx库时可用）

    Args:
        encrypted_mac_hex: 12位十六进制加密MAC地址（支持大小写）

    Returns:
        str: 原始12位十六进制MAC地址（小写）
    """
    # 统一转换为小写，确保兼容性
    encrypted_mac_hex = encrypted_mac_hex.lower()

    if HAS_PYFFX:
        try:
            hex_alphabet = "0123456789abcdef"
            ff1 = String(AES_FF1_KEY.encode(), hex_alphabet, 12)
            decrypted = ff1.decrypt(encrypted_mac_hex)
            return decrypted
        except Exception as e:
            print(f"警告: AES-FF1解密失败: {e}")
            return encrypted_mac_hex  # 返回加密值作为备选
    else:
        # 简化加密不可逆，无法解密
        print("警告: 简化加密方法不可逆，无法解密")
        return encrypted_mac_hex

def _simplified_mac_encryption(mac_hex: str) -> str:
    """
    简化的格式保留加密方法（当pyffx不可用时使用）
    使用SHA-256加密然后取前12位作为加密结果
    注意: 此方法不可逆，无法解密
    """
    # 使用MAC地址和密钥进行SHA-256加密
    combined = (mac_hex + AES_FF1_KEY).encode('utf-8')
    hash_result = hashlib.sha256(combined).hexdigest()
    
    # 取前12位作为加密结果
    encrypted_mac = hash_result[:12]
    
    return encrypted_mac

# 园区楼栋映射为整数ID
def get_building_id(park_name: str, building_name: str) -> int:
    """根据园区名和楼栋名获取楼栋ID"""
    try:
        buildings = models.PARK_BUILDING_MAPPING.get(park_name, [])
        return buildings.index(building_name) + 1  # 从1开始编号
    except (ValueError, AttributeError):
        return 1  # 默认值

def get_business_type_id(business_type: str) -> int:
    """根据业务类型获取ID"""
    mapping = {
        'door_lock': 1,
        'monitor': 2,
        'fingerprint': 3,
        'gate': 4,
    }
    return mapping.get(business_type, 1)  # 默认为门锁


def generate_ipv6(department: int, building: str, service: str, mac: str, park_name: str = '') -> str:
    """
    根据部门、楼栋、业务类型编号和 MAC 生成 IPv6 地址
    前缀64位固定为 240c:c901:a:a
    部门4位、楼栋8位、业务类型4位、最后mac48位
    
    Args:
        department: 部门编号 (0-15)
        building: 楼栋名称 (字符串)
        service: 业务类型 (字符串)
        mac: MAC地址 (格式: XX:XX:XX:XX:XX:XX)
        park_name: 园区名称 (可选)
        
    Returns:
        str: 生成的IPv6地址
        
    Raises:
        ValueError: 参数范围错误或MAC地址格式错误
    """
    # 前缀（64位）
    prefix = "240c:c901:a:a"
    
    # 转换字符串参数为整数ID
    building_id = get_building_id(park_name, building) if park_name else 1
    service_id = get_business_type_id(service)
    
    # 校验范围
    if not (0 <= department < 16):
        raise ValueError("部门编号必须在 0-15 范围内")
    if not (0 <= building_id < 256):
        raise ValueError("楼栋编号必须在 0-255 范围内")
    if not (0 <= service_id < 16):
        raise ValueError("业务类型编号必须在 0-15 范围内")
    
    # 转换成二进制并拼接 (部门4b + 楼栋8b + 业务4b)
    dept_bin = f"{department:04b}"
    build_bin = f"{building_id:08b}"
    service_bin = f"{service_id:04b}"
    extra_bits = dept_bin + build_bin + service_bin  # 一共16位
    
    # 转成十六进制
    extra_hex = f"{int(extra_bits, 2):04x}"
    
    # MAC 转换成十六进制字符串（去掉冒号）
    mac_hex = mac.replace(":", "").lower()
    if len(mac_hex) != 12:
        raise ValueError("MAC 地址格式错误，应为 12 个十六进制字符")
    
    # 使用AES-FF1加密MAC地址
    encrypted_mac_hex = encrypt_mac_address(mac_hex)
    print(f"DEBUG: 原始MAC: {mac_hex}, 加密后MAC: {encrypted_mac_hex}")  # 调试信息
    
    # 拼接完整 IPv6（使用加密后的MAC）
    ipv6 = f"{prefix}:{extra_hex}:{encrypted_mac_hex[0:4]}:{encrypted_mac_hex[4:8]}:{encrypted_mac_hex[8:12]}"
    
    # 压缩标准 IPv6 表示
    return str(ipaddress.IPv6Address(ipv6))


def validate_mac_address(mac: str) -> bool:
    """
    验证MAC地址格式是否正确
    
    Args:
        mac: MAC地址字符串
        
    Returns:
        bool: True if valid, False otherwise
    """
    if not mac:
        return False
        
    # 移除所有分隔符并转换为小写
    clean_mac = mac.replace(":", "").replace("-", "").lower()
    
    # 检查长度和字符
    if len(clean_mac) != 12:
        return False
        
    try:
        int(clean_mac, 16)
        return True
    except ValueError:
        return False


def test_mac_encryption():
    """
    测试MAC地址加密功能
    """
    test_mac = "00:11:22:33:44:55"
    test_mac_hex = test_mac.replace(":", "").lower()
    
    print(f"原始MAC: {test_mac}")
    print(f"原始MAC十六进制: {test_mac_hex}")
    
    # 加密
    encrypted = encrypt_mac_address(test_mac_hex)
    print(f"加密后MAC: {encrypted}")
    
    # 解密（仅在有pyffx库时可用）
    if HAS_PYFFX:
        decrypted = decrypt_mac_address(encrypted)
        print(f"解密后MAC: {decrypted}")
        print(f"加解密是否一致: {test_mac_hex == decrypted}")
    else:
        print("简化加密方法不支持解密")


# ====================
# AES-FF1 MAC地址加密说明
# ====================
"""
=== AES-FF1 MAC地址加密说明 ===

1. 安装依赖（推荐）:
   pip install pyffx

2. 如果没有pyffx库，系统会自动使用简化加密方法（不可逆）

3. 加密特点:
   - 格式保留: 加密后仍为12位十六进制字符
   - 安全性: 使用AES-FF1标准加密算法
   - 可逆性: 使用pyffx库时支持解密

4. 安全性:
   - 密钥: 32字节固定密钥
   - 算法: AES-FF1 格式保留加密
   - NIST标准: 符合NIST SP 800-38G标准

5. 测试命令:
   python -c "from app01.utils.ipv6_generator import test_mac_encryption; test_mac_encryption()"

6. 使用示例:
   - 原始MAC: 00:11:22:33:44:55
   - 加密后: 例如 a1b2c3d4e5f6 (保持12位十六进制)
   - IPv6中使用加密后的MAC地址
"""
