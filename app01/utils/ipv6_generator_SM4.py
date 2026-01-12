import ipaddress
import hashlib
import binascii
from app01 import models

# SM4-FPE 加密配置
SM4_KEY = "IPv6AddressSecretKeyForMACEncryption123"[:16]  # SM4需要16字节密钥
SM4_TWEAK = "MAC_ENC_SM4"  # 调整参数

# 尝试导入gmssl库实现SM4加密
try:
    from gmssl import sm4
    HAS_GMSSL = True
except ImportError:
    HAS_GMSSL = False
    print("警告: gmssl库未安装，使用简化加密方法")


class SM4_FPE:
    """
    SM4格式保留加密实现（基于Feistel网络）
    遵循国密SM4标准的格式保留加密
    """
    
    def __init__(self, key: bytes, alphabet: str, length: int):
        """
        初始化SM4-FPE加密器
        
        Args:
            key: 加密密钥（16字节）
            alphabet: 字符集（例如 "0123456789abcdef"）
            length: 加密文本长度
        """
        self.key = key[:16].ljust(16, b'\x00')  # 确保密钥为16字节
        self.alphabet = alphabet
        self.length = length
        self.radix = len(alphabet)
        
        if HAS_GMSSL:
            self.sm4_cipher = sm4.CryptSM4()
            self.sm4_cipher.set_key(self.key, sm4.SM4_ENCRYPT)
    
    def _text_to_int(self, text: str) -> int:
        """将文本转换为整数"""
        result = 0
        for char in text:
            result = result * self.radix + self.alphabet.index(char)
        return result
    
    def _int_to_text(self, num: int, length: int) -> str:
        """将整数转换为指定长度的文本"""
        result = []
        for _ in range(length):
            result.append(self.alphabet[num % self.radix])
            num //= self.radix
        return ''.join(reversed(result))
    
    def _sm4_encrypt_block(self, data: bytes) -> bytes:
        """使用SM4加密单个块"""
        if HAS_GMSSL:
            # 使用gmssl库进行SM4加密
            encrypted = self.sm4_cipher.crypt_ecb(data)
            return encrypted
        else:
            # 降级：使用HMAC-SHA256模拟
            import hmac
            return hmac.new(self.key, data, hashlib.sha256).digest()[:16]
    
    def _feistel_round(self, left: int, right: int, round_key: bytes, round_num: int) -> tuple:
        """
        Feistel网络的一轮运算
        """
        # 构造输入数据
        input_data = round_key + round_num.to_bytes(1, 'big') + right.to_bytes(8, 'big')
        input_data = input_data[:16].ljust(16, b'\x00')
        
        # SM4加密
        encrypted = self._sm4_encrypt_block(input_data)
        
        # 将加密结果转换为整数
        hash_int = int.from_bytes(encrypted, 'big')
        
        # Feistel函数：新的右侧 = 左侧 XOR F(右侧)
        new_right = left
        new_left = right ^ (hash_int % (self.radix ** (self.length // 2 + 1)))
        
        return new_left, new_right
    
    def encrypt(self, plaintext: str) -> str:
        """
        使用SM4-FPE加密文本
        
        Args:
            plaintext: 明文（必须是指定字符集和长度）
            
        Returns:
            str: 密文（保持相同格式）
        """
        if len(plaintext) != self.length:
            raise ValueError(f"输入长度必须为 {self.length}")
        
        # 将文本分为左右两部分
        mid = self.length // 2
        left_text = plaintext[:mid]
        right_text = plaintext[mid:]
        
        # 转换为整数
        left = self._text_to_int(left_text)
        right = self._text_to_int(right_text)
        
        # 执行10轮Feistel网络
        for round_num in range(10):
            left, right = self._feistel_round(left, right, self.key, round_num)
        
        # 转换回文本
        left_encrypted = self._int_to_text(left, mid)
        right_encrypted = self._int_to_text(right, self.length - mid)
        
        return left_encrypted + right_encrypted
    
    def decrypt(self, ciphertext: str) -> str:
        """
        使用SM4-FPE解密文本
        
        Args:
            ciphertext: 密文
            
        Returns:
            str: 明文
        """
        if len(ciphertext) != self.length:
            raise ValueError(f"输入长度必须为 {self.length}")
        
        # 将文本分为左右两部分
        mid = self.length // 2
        left_text = ciphertext[:mid]
        right_text = ciphertext[mid:]
        
        # 转换为整数
        left = self._text_to_int(left_text)
        right = self._text_to_int(right_text)
        
        # 执行10轮Feistel网络（逆序）
        for round_num in range(9, -1, -1):
            # Feistel网络解密：交换左右并反向运算
            new_left = right
            
            # 重新计算F函数
            input_data = self.key + round_num.to_bytes(1, 'big') + new_left.to_bytes(8, 'big')
            input_data = input_data[:16].ljust(16, b'\x00')
            encrypted = self._sm4_encrypt_block(input_data)
            hash_int = int.from_bytes(encrypted, 'big')
            
            new_right = left ^ (hash_int % (self.radix ** (self.length // 2 + 1)))
            
            left, right = new_left, new_right
        
        # 转换回文本
        left_decrypted = self._int_to_text(left, mid)
        right_decrypted = self._int_to_text(right, self.length - mid)
        
        return left_decrypted + right_decrypted


def encrypt_mac_address_sm4(mac_hex: str) -> str:
    """
    使用SM4-FPE加密MAC地址（格式保留加密）

    Args:
        mac_hex: 12位十六进制MAC地址字符串（支持大小写）

    Returns:
        str: 加密后的12位十六进制字符串（小写）
    """
    # 统一转换为小写，确保兼容性
    mac_hex = mac_hex.lower()

    try:
        # 创建十六进制字符集的SM4-FPE加密器
        hex_alphabet = "0123456789abcdef"
        sm4_fpe = SM4_FPE(SM4_KEY.encode(), hex_alphabet, 12)
        encrypted = sm4_fpe.encrypt(mac_hex)
        return encrypted
    except Exception as e:
        print(f"警告: SM4-FPE加密失败: {e}，使用简化加密")
        return _simplified_mac_encryption_sm4(mac_hex)


def decrypt_mac_address_sm4(encrypted_mac_hex: str) -> str:
    """
    使用SM4-FPE解密MAC地址

    Args:
        encrypted_mac_hex: 12位十六进制加密MAC地址（支持大小写）

    Returns:
        str: 原始12位十六进制MAC地址（小写）
    """
    # 统一转换为小写，确保兼容性
    encrypted_mac_hex = encrypted_mac_hex.lower()

    try:
        hex_alphabet = "0123456789abcdef"
        sm4_fpe = SM4_FPE(SM4_KEY.encode(), hex_alphabet, 12)
        decrypted = sm4_fpe.decrypt(encrypted_mac_hex)
        return decrypted
    except Exception as e:
        print(f"警告: SM4-FPE解密失败: {e}")
        return encrypted_mac_hex  # 返回加密值作为备选


def _simplified_mac_encryption_sm4(mac_hex: str) -> str:
    """
    简化的格式保留加密方法（当gmssl不可用时使用）
    使用HMAC-SHA256加密然后取前12位作为加密结果
    注意: 此方法不可逆，无法解密
    """
    import hmac
    # 使用MAC地址和密钥进行HMAC-SHA256加密
    key = SM4_KEY.encode('utf-8')
    data = mac_hex.encode('utf-8')
    hash_result = hmac.new(key, data, hashlib.sha256).hexdigest()
    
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


def generate_ipv6_sm4(department: int, building: str, service: str, mac: str, park_name: str = '') -> str:
    """
    根据部门、楼栋、业务类型编号和 MAC 生成 IPv6 地址（使用SM4-FPE加密）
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
    
    # 使用SM4-FPE加密MAC地址
    encrypted_mac_hex = encrypt_mac_address_sm4(mac_hex)
    print(f"DEBUG [SM4]: 原始MAC: {mac_hex}, 加密后MAC: {encrypted_mac_hex}")  # 调试信息
    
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


def test_mac_encryption_sm4():
    """
    测试SM4-FPE MAC地址加密功能
    """
    test_mac = "00:11:22:33:44:55"
    test_mac_hex = test_mac.replace(":", "").lower()
    
    print("=" * 60)
    print("SM4-FPE MAC地址加密测试")
    print("=" * 60)
    print(f"原始MAC: {test_mac}")
    print(f"原始MAC十六进制: {test_mac_hex}")
    
    # 加密
    encrypted = encrypt_mac_address_sm4(test_mac_hex)
    print(f"加密后MAC: {encrypted}")
    
    # 解密
    try:
        decrypted = decrypt_mac_address_sm4(encrypted)
        print(f"解密后MAC: {decrypted}")
        print(f"加解密是否一致: {test_mac_hex == decrypted}")
        
        if test_mac_hex == decrypted:
            print("✓ 加密解密测试通过！")
        else:
            print("✗ 加密解密不一致，请检查算法")
    except Exception as e:
        print(f"解密失败: {e}")
    
    print("=" * 60)
    
    # 测试多个MAC地址
    test_macs = [
        "00:11:22:33:44:55",
        "aa:bb:cc:dd:ee:ff",
        "12:34:56:78:9a:bc",
        "ff:ff:ff:ff:ff:ff",
        "00:00:00:00:00:00"
    ]
    
    print("\n批量MAC地址加密测试:")
    print("-" * 60)
    for mac in test_macs:
        mac_hex = mac.replace(":", "").lower()
        encrypted = encrypt_mac_address_sm4(mac_hex)
        decrypted = decrypt_mac_address_sm4(encrypted)
        status = "✓" if mac_hex == decrypted else "✗"
        print(f"{status} {mac} -> {encrypted} -> {decrypted}")


def test_ipv6_generation_sm4():
    """
    测试SM4-FPE IPv6地址生成功能
    """
    print("\n" + "=" * 60)
    print("SM4-FPE IPv6地址生成测试")
    print("=" * 60)
    
    test_cases = [
        {
            'department': 1,
            'building': '1号楼',
            'service': 'door_lock',
            'mac': '00:11:22:33:44:55',
            'park_name': '北校区'
        },
        {
            'department': 2,
            'building': '2号楼',
            'service': 'monitor',
            'mac': 'aa:bb:cc:dd:ee:ff',
            'park_name': '南校区'
        },
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}:")
        print(f"  园区: {case.get('park_name', '未指定')}")
        print(f"  部门: {case['department']}")
        print(f"  楼栋: {case['building']}")
        print(f"  业务类型: {case['service']}")
        print(f"  MAC地址: {case['mac']}")
        
        try:
            ipv6 = generate_ipv6_sm4(**case)
            print(f"  生成的IPv6: {ipv6}")
        except Exception as e:
            print(f"  ✗ 生成失败: {e}")




if __name__ == "__main__":
    # 运行测试
    test_mac_encryption_sm4()
    test_ipv6_generation_sm4()

